import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { LessonCoverMetadata } from './learning-api.service';

@Component({
  selector: 'app-lesson-cover',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './lesson-cover.component.html',
  styleUrl: './lesson-cover.component.scss',
})
export class LessonCoverComponent {
  @Input() title = '';
  @Input() level = '';
  @Input() description = '';
  @Input() image = '';
  @Input() metadata: LessonCoverMetadata | null = null;
  @Input() sourceUrl = '';
  @Input() sourceLabel = '';
  @Input() language: 'fr' | 'br' | 'en' = 'fr';
  @Input() creditsOnly = false;
  @Input() previewOnly = false;
  @Output() start = new EventEmitter<void>();
  @Output() sourceOpened = new EventEmitter<void>();

  readonly copy = {
    credits: 'Source & Credits', start: 'Start', source: 'Original source',
    extract: 'Extract', from: 'start', to: 'end', author: 'Source',
  };
  get sourceType(): string {
    const kinds = {
      podcast: 'Podcast extract', radio: 'Radio extract', video: 'Video extract',
      documentary: 'Documentary', interview_extract: 'Interview extract', original_content: 'Original content',
    };
    return this.metadata?.source_type ? kinds[this.metadata.source_type] : '';
  }
  formatTimestamp(seconds: number | null | undefined): string {
    if (seconds == null || !Number.isFinite(seconds) || seconds < 0) return '';
    const total = Math.floor(seconds);
    return `${Math.floor(total / 60).toString().padStart(2, '0')}:${(total % 60).toString().padStart(2, '0')}`;
  }
  get extractStart(): string { return this.formatTimestamp(this.metadata?.extract_start_seconds); }
  get extractEnd(): string { return this.formatTimestamp(this.metadata?.extract_end_seconds); }
  get panelOpacity(): number { return this.bounded(this.metadata?.panel_opacity, .88, .2, 1); }
  get panelScale(): number { return this.bounded(this.metadata?.panel_scale, 100, 70, 150) / 100; }
  get panelWidth(): string { return `min(${80 * this.panelScale}%, ${16.8 * this.panelScale}rem)`; }
  private bounded(value: number | null | undefined, fallback: number, min: number, max: number): number {
    return typeof value === 'number' && Number.isFinite(value) ? Math.min(max, Math.max(min, value)) : fallback;
  }
  get safeSourceUrl(): string { return /^https?:\/\//i.test(this.sourceUrl) ? this.sourceUrl : ''; }
  get hasCredits(): boolean {
    const m = this.metadata;
    return !!(this.safeSourceUrl || this.extractStart || this.extractEnd || m?.source_type || m?.publisher || m?.programme || m?.publication_date || m?.publication_time || m?.author);
  }
  openSource(): void { this.sourceOpened.emit(); }
  startNow(): void { this.start.emit(); }
}
