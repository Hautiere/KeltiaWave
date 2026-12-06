import { HttpClient, HttpErrorResponse, HttpEvent, HttpEventType, HttpRequest } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, filter, map, of, switchMap, timer, exhaustMap, takeWhile, retry, tap } from 'rxjs';

export type TranscribeLanguage = 'br' | 'cy';
export type TranscribeMode = 'fast' | 'quality';
export interface TranscribeResult {
  filename: string;
  text: string;
  segments?: Array<{ id: number; start: number; end: number; text: string }>;
  metrics?: Record<string, unknown>;
}
export interface TranscribeProgress { progress: number; result?: TranscribeResult; }
export interface TranscriptionEstimate {
  estimated_seconds: number;
  real_time_factor: number;
  sample_count: number;
  source: 'server-calibration' | 'server-default';
}

@Injectable({ providedIn: 'root' })
export class TranscribeApiService {
  private readonly base = '';
  constructor(private readonly http: HttpClient) {}

  uploadLimits(): Observable<{ max_file_size_mb: number }> {
    return this.http.get<{ max_file_size_mb: number }>(`${this.base}/api/upload-limits`);
  }

  estimate(language: TranscribeLanguage, mode: TranscribeMode, durationSeconds: number): Observable<TranscriptionEstimate> {
    const params = new URLSearchParams({
      lang: language,
      mode,
      duration_seconds: String(durationSeconds),
    });
    return this.http.get<TranscriptionEstimate>(`${this.base}/api/transcribe/estimate?${params}`);
  }

  transcribe(file: File, language: TranscribeLanguage, mode: TranscribeMode): Observable<TranscribeProgress> {
    if (mode === 'quality') return this.whisperJob(file, language);
    const endpoint = language === 'cy'
      ? '/api/transcribe/transcribe_w2v_wel_metrics'
      : '/api/transcribe/transcribe_vosk_bre_metrics_v2?clean=false&include_words=false';
    const form = new FormData();
    form.append('audio_file', file, file.name);
    const request = new HttpRequest('POST', `${this.base}${endpoint}`, form, { reportProgress: true });
    return this.http.request<TranscribeResult>(request).pipe(
      filter((event: HttpEvent<TranscribeResult>) => event.type === HttpEventType.UploadProgress || event.type === HttpEventType.Response),
      map(event => event.type === HttpEventType.UploadProgress
        ? { progress: event.total ? Math.round(event.loaded * 100 / event.total) : 0 }
        : { progress: 100, result: event.body || undefined }),
    );
  }

  private whisperJob(file: File, language: TranscribeLanguage): Observable<TranscribeProgress> {
    const storageKey = 'keltiawave-whisper-job';
    const fingerprint = JSON.stringify([file.name, file.size, file.lastModified, language]);
    let saved: { fingerprint: string; job_id: string } | null = null;
    try { saved = JSON.parse(sessionStorage.getItem(storageKey) || 'null'); } catch { /* Invalid saved state. */ }
    const poll = (jobId: string): Observable<TranscribeProgress> => timer(0, 3000).pipe(
      exhaustMap(() => this.http.get<{ status: string; result?: TranscribeResult; error?: string }>(
        `/api/transcribe/jobs/${jobId}`).pipe(retry({ count: 3, delay: 2000 }))),
      tap(job => {
        if (job.status === 'failed') {
          sessionStorage.removeItem(storageKey);
          throw new Error(job.error || 'Whisper transcription failed.');
        }
        if (job.status === 'completed') sessionStorage.removeItem(storageKey);
      }),
      takeWhile(job => job.status !== 'completed', true),
      map(job => ({ progress: 100, result: job.result })),
    );
    if (saved?.fingerprint === fingerprint) return poll(saved.job_id);
    const form = new FormData();
    form.append('audio_file', file, file.name);
    return this.http.request<{ job_id: string }>(new HttpRequest('POST',
      `/api/transcribe/jobs?lang=${language}`, form, { reportProgress: true })).pipe(
      filter(event => event.type === HttpEventType.UploadProgress || event.type === HttpEventType.Response),
      switchMap(event => {
        if (event.type === HttpEventType.UploadProgress) {
          return of({ progress: event.total ? Math.round(event.loaded * 100 / event.total) : 0 });
        }
        if (event.type !== HttpEventType.Response || !event.body) throw new Error('Missing transcription job.');
        sessionStorage.setItem(storageKey, JSON.stringify({ fingerprint, job_id: event.body.job_id }));
        return poll(event.body.job_id);
      }),
    );
  }

  formatError(error: unknown): string {
    const http = error as HttpErrorResponse;
    return String(http?.error?.detail || http?.message || 'Le service Transcribe est indisponible.');
  }
}
