import { CommonModule } from '@angular/common';
import { Component, EventEmitter, HostListener, Input, OnChanges, OnDestroy, Output, SimpleChanges } from '@angular/core';
import { LessonCoverMetadata } from './learning-api.service';

@Component({
  selector: 'app-lesson-cover',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './lesson-cover.component.html',
  styleUrl: './lesson-cover.component.scss',
})
export class LessonCoverComponent implements OnChanges, OnDestroy {
  @Input() title = '';
  @Input() level = '';
  @Input() description = '';
  @Input() image = '';
  @Input() metadata: LessonCoverMetadata | null = null;
  @Input() sourceUrl = '';
  @Input() sourceLabel = '';
  @Input() language: 'fr' | 'br' | 'en' = 'fr';
  @Input() creditsOnly = false;
  @Output() start = new EventEmitter<void>();
  @Output() sourceOpened = new EventEmitter<void>();
  remaining = 5;
  paused = false;
  private timer?: ReturnType<typeof setTimeout>;

  readonly labels = {
    fr: { credits: 'Source et crédits', start: 'Commencer la leçon', pause: 'Pause', resume: 'Reprendre', source: 'Source originale', adapted: 'Adapté par KeltiaWave', author: 'Auteur', reporter: 'Journaliste', contributors: 'Contributions', countdown: 'Début dans' },
    br: { credits: 'Mammenn ha kreditoù', start: 'Kregiñ gant ar gentel', pause: 'Ehanañ', resume: 'Kenderc’hel', source: 'Mammenn orin', adapted: 'Azaset gant KeltiaWave', author: 'Aozer', reporter: 'Kazetenner', contributors: 'Kenlabourerien', countdown: 'Kregiñ a-benn' },
    en: { credits: 'Source & Credits', start: 'Start lesson', pause: 'Pause', resume: 'Resume', source: 'Original source', adapted: 'Adapted by KeltiaWave', author: 'Author', reporter: 'Reporter', contributors: 'Contributors', countdown: 'Starting in' },
  };
  get copy() { return this.labels[this.language]; }
  get sourceType(): string {
    const kinds = {
      podcast: ['Extrait de podcast', 'Tamm podkast', 'Podcast extract'], radio: ['Extrait radio', 'Tamm radio', 'Radio extract'],
      video: ['Extrait vidéo', 'Tamm video', 'Video extract'], documentary: ['Documentaire', 'Teulfilm', 'Documentary'],
      interview_extract: ['Extrait d’entretien', 'Tamm atersadenn', 'Interview extract'], original_content: ['Contenu original', 'Endalc’had orin', 'Original content'],
    };
    return this.metadata?.source_type ? kinds[this.metadata.source_type][{ fr: 0, br: 1, en: 2 }[this.language]] : '';
  }
  get safeSourceUrl(): string { return /^https?:\/\//i.test(this.sourceUrl) ? this.sourceUrl : ''; }
  get hasCredits(): boolean {
    const m = this.metadata;
    return !!(this.safeSourceUrl || m?.source_type || m?.publisher || m?.programme || m?.publication_date || m?.publication_time || m?.author || m?.reporter || m?.contributors);
  }
  ngOnChanges(changes: SimpleChanges): void {
    if (!['metadata', 'title', 'creditsOnly'].some(key => key in changes)) return;
    this.clearTimer();
    this.paused = false;
    this.remaining = this.metadata?.intro_enabled === false ? 0 : (this.metadata?.intro_duration_seconds ?? 5);
    if (!this.creditsOnly) this.tick();
  }
  pause(): void { this.paused = true; }
  togglePause(): void { this.paused = !this.paused; }
  openSource(): void { this.pause(); this.sourceOpened.emit(); }
  startNow(): void { this.clearTimer(); this.start.emit(); }
  @HostListener('document:visibilitychange') visibilityChanged(): void { if (document.hidden) this.pause(); }
  @HostListener('window:blur') windowBlurred(): void { this.pause(); }
  private tick(): void {
    this.timer = setTimeout(() => {
      if (!this.paused && !document.hidden) {
        if (this.remaining <= 0) { this.startNow(); return; }
        this.remaining--;
        if (this.remaining <= 0) { this.startNow(); return; }
      }
      this.tick();
    }, this.remaining <= 0 ? 0 : 1000);
  }
  private clearTimer(): void { if (this.timer !== undefined) clearTimeout(this.timer); this.timer = undefined; }
  ngOnDestroy(): void { this.clearTimer(); }
}
