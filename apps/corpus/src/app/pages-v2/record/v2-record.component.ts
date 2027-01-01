import { PracticeLiveTranscript } from './practice-live-transcript';
import { PracticeTranscript } from './practice-transcript';
import { MobileNavigationComponent } from '../../shared/mobile-navigation.component';
import { initialCorpusLanguage, rememberCorpusLanguage, type CorpusLanguage } from '../../core/corpus-language';
import { KomzExplorerComponent } from './explorer/komz-explorer.component';
import { ExplorerState, initialExplorerState, komzInterface, filterExplorerPhrases } from './explorer/komz-explorer.model';
import { mobileLabel } from '../../../../../shared/mobile-tools';
import { selectReferenceAudios } from '../../core/reference-audios';
import { audioAttribution } from '../../core/audio-attribution';
import { CommonModule } from '@angular/common';
import { ChangeDetectorRef, Component, ElementRef, NgZone, OnDestroy, OnInit, ViewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { firstValueFrom, forkJoin } from 'rxjs';
import { ApiService, AudioRead, Phrase } from '../../core/api.service';
import { WavRecorderService } from './wav-recorder.service';
import { AuthService } from '../../core/auth.service';
import { I18nService, type AppLanguage } from '../../core/i18n.service';
import { TranslatePipe } from '../../core/translate.pipe';
import { V2SessionActionComponent } from '../shared/v2-session-action.component';
import { DOMAIN_OPTIONS, canonicalDomain, type DomainOption } from '../../core/domains';
import { audioFileUrl } from '../../core/constants';
import { canonicalSubdomain, subdomainsFor, subdomainLabel } from '../../core/subdomains';

@Component({
  selector: 'app-v2-record',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslatePipe, V2SessionActionComponent, KomzExplorerComponent, MobileNavigationComponent],
  templateUrl: './v2-record.component.html',
  styleUrls: ['./v2-record.component.scss'],
})
export class V2RecordComponent implements OnInit, OnDestroy {
  mobileLabel(key: string): string { return mobileLabel(key, this.i18n.language()); }

  modernInterface = true;
  corpusLanguage: CorpusLanguage = initialCorpusLanguage();

  setCorpusLanguage(language: CorpusLanguage): void {
    if (this.isRecording || this.submitting || this.assessing) return;
    this.currentPhrase = null;
    this.stage = 'themes';
    this.referenceTranscripts.clear();
    this.corpusLanguage = language;
    rememberCorpusLanguage(language);
    this.explorerState = initialExplorerState();
    this.selectedTheme = '';
    this.selectedLevel = 'all';
    this.selectedSubdomain = '';
    void this.loadPhrase();
  }

  explorerState = initialExplorerState();

  get interfaceSwitchLabel(): string {
    const labels = { fr: ['↶ Interface classique', '✦ Nouvelle interface Komz'], en: ['↶ Classic interface', '✦ New Komz interface'], br: ['↶ Etrefas klasel', '✦ Etrefas Komz nevez'], cy: ['↶ Rhyngwyneb clasurol', '✦ Rhyngwyneb Komz newydd'] };
    return labels[this.i18n.language()][this.modernInterface ? 0 : 1];
  }

  setInterface(modern: boolean): void {
    if (this.isRecording || this.submitting || this.assessing) return;
    if (modern && this.selectedTheme) this.explorerState = { ...this.explorerState, theme: this.selectedTheme, level: this.selectedLevel, subdomain: this.selectedSubdomain, onlyWithAudio: this.onlyWithAudio };
    if (!modern && this.selectedLevel === 'unrated') this.selectedLevel = 'all';
    this.modernInterface = modern;
    const mode = modern ? 'modern' : 'classic';
    try { localStorage.setItem('kw-komz-interface', mode); } catch { /* URL fallback remains available. */ }
    const url = new URL(window.location.href);
    url.searchParams.set('interface', mode);
    window.history.replaceState(window.history.state, '', url);
    this.cdr.markForCheck();
  }

  updateExplorerState(state: ExplorerState): void {
    this.explorerState = { ...state };
    this.selectedTheme = state.theme;
    this.selectedLevel = state.level;
    this.selectedSubdomain = state.subdomain;
    this.onlyWithAudio = state.onlyWithAudio;
    this.stage = 'phrases';
  }

  practiceFromExplorer(phrase: Phrase): void {
    this.updateExplorerState({ ...this.explorerState, theme: canonicalDomain(phrase.theme) });
    this.selectPhrase(phrase);
  }

  retryExplorerLoad(): void { this.loadPhrase(); }

  readonly audioAttribution = audioAttribution;
  @ViewChild('recordedPreview') private recordedPreview?: ElementRef<HTMLAudioElement>;
  phrases: Phrase[] = [];
  currentPhrase: Phrase | null = null;
  loading = true;
  submitting = false;
  error: string | null = null;
  success: string | null = null;
  submittedRecording = false;

  durationSec = 0;
  blobUrl: string | null = null;
  lastBlob: Blob | null = null;
  assessing = false;
  score: number | null = null;
  rhythmAssessment: { rhythm: number; emphasis: number; pace: number; pauses: number } | null = null;
  hfSimilarity: number | null = null;
  overallScore: number | null = null;
  readonly transcript = new PracticeTranscript(
    async (blob, language) => (await firstValueFrom(this.api.transcribePractice(blob, 'komz-recording.wav', language))).text,
    () => this.zone.run(() => this.cdr.markForCheck()),
  );
  readonly liveTranscript = new PracticeLiveTranscript(() => this.zone.run(() => this.cdr.markForCheck()));
  get displayedTranscript(): string { return this.recognizedText || this.liveTranscript.text; }

  get recognizedText(): string { return this.transcript.text; }

  get transcriptCopy() {
    const labels = {
      fr: { title: 'Ce que vous dites', ready: 'Votre transcription apparaîtra ici pendant l’enregistrement.', listening: 'Parlez : les mots reconnus apparaissent ici…', fallback: 'Le direct est indisponible. La transcription sera calculée à l’arrêt du micro.', engine: 'Reconnaissance Vosk', loading: 'Transcription en cours…', empty: 'Aucun mot reconnu. Réessayez dans un endroit calme.', error: 'La transcription est indisponible pour le moment.', retry: 'Réessayer la transcription', help: 'Le texte reconnu peut contenir des erreurs.' },
      en: { title: 'What you are saying', ready: 'Your transcript will appear here while you record.', listening: 'Speak: recognized words appear here…', fallback: 'Live recognition is unavailable. Your recording will be transcribed when you stop.', engine: 'Vosk recognition', loading: 'Transcribing…', empty: 'No words recognized. Try again in a quiet place.', error: 'Transcription is currently unavailable.', retry: 'Retry transcription', help: 'The recognized text may contain errors.' },
      br: { title: 'Ar pezh a lavarit', ready: 'An treuzskrivadur a vo diskouezet amañ e-pad an enrollañ.', listening: 'Komzit : ar gerioù anavezet a vo diskouezet amañ…', fallback: 'N’eo ket hegerz ar mod war-eeun. Treuzskrivet e vo goude an enrollañ.', engine: 'Anavezout gant Vosk', loading: 'O treuzskrivañ…', empty: 'Ger ebet anavezet. Klaskit en-dro en ul lec’h sioul.', error: 'N’eo ket hegerz an treuzskrivadur evit poent.', retry: 'Klask treuzskrivañ en-dro', help: 'Fazioù a c’hall bezañ en destenn anavezet.' },
      cy: { title: 'Yr hyn rydych yn ei ddweud', ready: 'Bydd eich trawsgrifiad yn ymddangos yma wrth recordio.', listening: 'Siaradwch: bydd geiriau a adnabuwyd yn ymddangos yma…', fallback: 'Nid yw adnabod byw ar gael. Caiff y recordiad ei drawsgrifio ar ôl stopio.', engine: 'Adnabod Vosk', loading: 'Yn trawsgrifio…', empty: 'Ni adnabuwyd geiriau. Rhowch gynnig arall mewn lle tawel.', error: 'Nid yw trawsgrifio ar gael ar hyn o bryd.', retry: 'Ailgynnig trawsgrifio', help: 'Gall y testun a adnabuwyd gynnwys gwallau.' },
    };
    return labels[this.i18n.language()];
  }

  retryTranscription(): void {
    if (this.lastBlob && !this.transcript.loading) void this.transcript.recognize(this.lastBlob, this.corpusLanguage);
  }
  assessmentMessage = '';
  speakerRegion = '';
  speakerLevel = '';
  stage: 'themes' | 'phrases' | 'practice' = 'themes';
  selectedTheme = '';
  selectedLevel = 'all';
  selectedSubdomain = '';
  readonly unclassifiedSubdomain = '__unclassified__';
  onlyWithAudio = true;
  approvedAudios: AudioRead[] = [];
  readonly domains = DOMAIN_OPTIONS.filter((domain) => !!domain.value);
  private readonly themeImages: Record<string, string> = {
    rencontres: '01_meeting-people.jpg',
    'maison-quotidien': '02_home-daily-life.jpg',
    'famille-relations': '03_family-relationships.jpg',
    'alimentation-achats': '04_food-cooking-shopping.jpg',
    deplacements: '05_travel-transport.jpg',
    'nature-meteo': '06_nature-environment.jpg',
    'travail-etudes': '07_work-studies.jpg',
    'sante-bien-etre': '08_health-well-being.jpg',
    'culture-fetes': '09_everyday-situations.jpg',
    'loisirs-sport': '10_leisure-sport.jpg',
    'histoire-patrimoine': '11_culture-society.jpg',
    'demarches-services': '12_practical-information.jpg',
    'numerique-technologies': '13_digital-life-technology.jpg',
  };
  private readonly referenceTranscripts = new Map<number, string>();

  private readonly completedPhraseIds = new Set<number>();

  private timer?: ReturnType<typeof setInterval>;
  private recordingVersion = 0;

  constructor(
    readonly auth: AuthService,
    readonly i18n: I18nService,
    private readonly api: ApiService,
    private readonly route: ActivatedRoute,
    private readonly recorder: WavRecorderService,
    private readonly zone: NgZone,
    private readonly cdr: ChangeDetectorRef,
  ) {}

  ngOnInit(): void {
    let saved: string | null = null;
    try { saved = localStorage.getItem('kw-komz-interface'); } catch { /* Private browsing may block storage. */ }
    this.modernInterface = komzInterface(window.location.search, saved) === 'modern';
    document.title = 'KeltiaWave Komz';
    this.loadPhrase();
  }

  ngOnDestroy(): void {
    this.recordingVersion += 1;
    this.transcript.reset();
    this.liveTranscript.reset();
    this.clearTimer();
    this.recorder.dispose();
    this.revokeBlobUrl();
  }

  get isRecording(): boolean {
    return this.recorder.isRecording;
  }

  get phrasePosition(): string {
    if (!this.currentPhrase || !this.filteredPhrases.length) return `0 / ${this.filteredPhrases.length}`;
    const index = this.filteredPhrases.findIndex((phrase) => phrase.id === this.currentPhrase?.id);
    return `${Math.max(index, 0) + 1} / ${this.filteredPhrases.length}`;
  }

  get filteredPhrases(): Phrase[] {
    if (this.modernInterface) return filterExplorerPhrases(this.phrases, new Set(this.approvedAudios.map(a => a.phrase_id)), { ...this.explorerState, theme: this.selectedTheme });
    return this.phrases.filter((phrase) => canonicalDomain(phrase.theme) === this.selectedTheme
      && (this.selectedLevel === 'all' || (phrase.niveau || '').toUpperCase() === this.selectedLevel)
      && this.matchesSubdomain(phrase)
      && (!this.onlyWithAudio || this.hasReference(phrase)));
  }

  trackSubdomain(_index: number, option: { value: string }): string { return option.value; }

  get subdomainOptions() {
    return subdomainsFor(this.selectedTheme, this.i18n.language(), this.corpusLanguage);
  }

  get subdomainCopy() {
    const labels = {
      fr: { level: 'Niveau', label: 'Sous-domaine', all: 'Tous les sous-domaines', unclassified: 'Non classées', empty: 'Aucune phrase ne correspond à ces filtres.', reset: 'Réinitialiser les filtres' },
      en: { level: 'Level', label: 'Subdomain', all: 'All subdomains', unclassified: 'Unclassified', empty: 'No phrases match these filters.', reset: 'Reset filters' },
      br: { level: 'Live', label: 'Is-tem', all: 'An holl is-temoù', unclassified: 'Disrannet ebet', empty: 'Frazenn ebet o klotañ gant ar siloù-mañ.', reset: 'Adderaouekaat ar siloù' },
      cy: { level: 'Lefel', label: 'Is thema', all: 'Pob is thema', unclassified: 'Heb eu dosbarthu', empty: 'Nid oes brawddegau sy’n cyfateb i’r hidlwyr.', reset: 'Ailosod hidlwyr' },
    };
    return labels[this.i18n.language()] || labels.fr;
  }

  levelCount(level: string): number {
    return this.themePhrases.filter((phrase) => (level === 'all' || (phrase.niveau || '').toUpperCase() === level)
      && (!this.onlyWithAudio || this.hasReference(phrase))).length;
  }

  subdomainCount(value: string): number {
    return this.themePhrases.filter((phrase) => canonicalSubdomain(phrase.subdomain) === value
      && (!this.onlyWithAudio || this.hasReference(phrase))).length;
  }

  get unclassifiedCount(): number {
    return this.themePhrases.filter((phrase) => !phrase.subdomain
      && (!this.onlyWithAudio || this.hasReference(phrase))).length;
  }

  phraseSubdomain(phrase: Phrase): string | null {
    return subdomainLabel(this.selectedTheme, phrase.subdomain, this.i18n.language());
  }

  phraseTranslation(phrase: Phrase): string | null {
    if (this.i18n.language() === 'cy') return phrase.traduction_cy || null;
    if (this.i18n.language() === 'br' && this.corpusLanguage === 'cy') return phrase.traduction_br || null;
    if (this.i18n.language() === 'en') return phrase.traduction_en || null;
    return phrase.traduction_fr || null;
  }

  resetPhraseFilters(): void {
    this.selectedLevel = 'all';
    this.selectedSubdomain = '';
  }

  private matchesSubdomain(phrase: Phrase): boolean {
    if (!this.selectedSubdomain) return true;
    if (this.selectedSubdomain === this.unclassifiedSubdomain) return !phrase.subdomain;
    return canonicalSubdomain(phrase.subdomain) === this.selectedSubdomain;
  }

  get themePhrases(): Phrase[] {
    return this.phrases.filter((phrase) => canonicalDomain(phrase.theme) === this.selectedTheme);
  }

  get availableDomains(): DomainOption[] {
    return this.domains.filter((domain) => this.phrases.some((phrase) => canonicalDomain(phrase.theme) === domain.value));
  }

  get selectedDomain(): DomainOption | undefined {
    return this.domains.find((domain) => domain.value === this.selectedTheme);
  }

  get referenceAudio(): AudioRead | undefined {
    return this.approvedAudios.find((audio) => audio.phrase_id === this.currentPhrase?.id);
  }

  hasReference(phrase: Phrase): boolean {
    return this.approvedAudios.some((audio) => audio.phrase_id === phrase.id);
  }

  get copy() {
    const labels = {
      fr: { choose: 'Komz : entraînez votre prononciation', intro: 'Choisissez un thème et une phrase. Enregistrez-vous et obtenez votre score avant d’écouter la voix de référence.', referenceAfterScore: 'La voix de référence sera disponible après l’analyse de votre enregistrement.', themes: 'Thèmes', backThemes: '← Tous les thèmes', backPhrases: '← Toutes les phrases', nextPhrase: 'Phrase suivante →', sent: 'Enregistrement envoyé. Il est dans la file de validation.', phrases: 'phrases', practice: 'Pratiquer →', listen: 'Voix de référence', referenceHelp: 'Écoutez la phrase d’origine pour comprendre votre score et comparer la prononciation, le rythme et les pauses.', record: 'Enregistrez votre voix', compare: 'Écoutez et comparez', noAudio: 'Aucun audio de référence pour cette phrase', all: 'Tous', empty: 'Aucune phrase pour ce niveau', tip: 'Parlez à votre rythme, puis écoutez votre enregistrement.', showWithoutAudio: 'Inclure les phrases sans audio', assess: 'Comparer mon rythme et mes mots', assessing: 'Analyse en cours…', scoreLabel: 'Correspondance des mots reconnus · estimation', scoreHelp: 'La hauteur naturelle de votre voix n’est pas notée.', overallLabel: 'Score total · expérimental', wordsLabel: 'Mots reconnus · Vosk', hfLabel: 'Prosodie · modèle HF', hfHelp: 'La similarité HF est brute et n’est pas une note d’accentuation syllabique.', overallHelp: 'Mots 40 % · rythme 30 % · modèle HF 30 %. Score non validé par des spécialistes.', rhythmLabel: 'Rythme et pauses · estimation', emphasisLabel: 'Relief des accents', paceLabel: 'Débit', pauseLabel: 'Pauses', rhythmHelp: 'Comparaison acoustique indicative : elle ne vérifie pas la place exacte des accents toniques.', recognized: 'Reconnu', referenceUncertain: 'La comparaison des mots est indisponible : la référence est mal reconnue.', notRecognized: 'Aucun mot reconnu. Réessayez dans un endroit calme.', assessmentError: 'Analyse du rythme ou des mots indisponible pour le moment.' },
      en: { choose: 'Komz: practise your pronunciation', intro: 'Choose a theme and phrase. Record yourself and get your score before listening to the reference voice.', referenceAfterScore: 'The reference voice will be available after your recording is assessed.', themes: 'Themes', backThemes: '← Back to themes', backPhrases: '← Back to phrases', nextPhrase: 'Next phrase →', sent: 'Recording sent. It is now awaiting review.', phrases: 'phrases', practice: 'Practice →', listen: 'Reference voice', referenceHelp: 'Listen to the original phrase to understand your score and compare pronunciation, rhythm and pauses.', record: 'Record your voice', compare: 'Listen and compare', noAudio: 'No reference audio for this phrase', all: 'All', empty: 'No phrases at this level', tip: 'Speak at your own pace, then listen to your recording.', showWithoutAudio: 'Include phrases without audio', assess: 'Compare my rhythm and words', assessing: 'Analyzing…', scoreLabel: 'Recognized word match · estimate', scoreHelp: 'Your natural voice pitch is not scored.', overallLabel: 'Total score · experimental', wordsLabel: 'Recognized words · Vosk', hfLabel: 'Prosody · HF model', hfHelp: 'HF similarity is raw and is not a syllable stress grade.', overallHelp: 'Words 40% · rhythm 30% · HF model 30%. Not validated by pronunciation experts.', rhythmLabel: 'Rhythm and pauses · estimate', emphasisLabel: 'Stress prominence', paceLabel: 'Pace', pauseLabel: 'Pauses', rhythmHelp: 'Indicative acoustic comparison: it does not verify the exact position of word stress.', recognized: 'Recognized', referenceUncertain: 'Word comparison is unavailable because the reference is not recognized clearly.', notRecognized: 'No words recognized. Try again in a quiet place.', assessmentError: 'Rhythm or word analysis is unavailable right now.' },
      br: { choose: 'Komz : pleustrit war an distagadur', intro: 'Dibabit un tem hag ur frazenn. Enrollit ho mouezh ha resevit ho merk a-raok selaou ar vouezh orin.', referenceAfterScore: 'Gellout a reot selaou ar vouezh orin goude dielfennadur hoc’h enrolladenn.', themes: 'Temoù', backThemes: '← An holl demoù', backPhrases: '← An holl frazennoù', nextPhrase: 'Frazenn da-heul →', sent: 'Kaset eo bet an enrolladenn. Emañ o c’hortoz bezañ gwiriet.', phrases: 'frazennoù', practice: 'Pleustriñ →', listen: 'Mouezh dave', referenceHelp: 'Selaouit ar frazenn orin evit kompren ho merk ha keñveriañ an distagadur, al lusk hag ar paouezioù.', record: 'Enrollit ho mouezh', compare: 'Selaouit ha keñveriit', noAudio: 'N’eus ket a enrolladenn evit ar frazenn-mañ', all: 'An holl', empty: 'Frazenn ebet evit al live-mañ', tip: 'Komzit diouzh ho lusk, ha selaouit hoc’h enrolladenn.', showWithoutAudio: 'Diskouez ivez ar frazennoù hep son', assess: 'Keñveriañ ma lusk ha ma gerioù', assessing: 'O tielfennañ…', scoreLabel: 'Klotañ ar gerioù anavezet · istimadur', scoreHelp: 'N’eo ket priziet uhelder naturel ho mouezh.', overallLabel: 'Merk hollek · arnodel', wordsLabel: 'Gerioù anavezet · Vosk', hfLabel: 'Doare-komz · patrom HF', hfHelp: 'N’eo ket ar c’hlotadur HF ur merk taol-mouezh dre silabenn.', overallHelp: 'Gerioù 40 % · lusk 30 % · patrom HF 30 %. N’eo ket ur merk distagadur gwiriet.', rhythmLabel: 'Lusk ha paouezioù · istimadur', emphasisLabel: 'Kreñvder an taolioù-mouezh', paceLabel: 'Tizh', pauseLabel: 'Paouezioù', rhythmHelp: 'Keñveriadur sonel istimet : ne wiriek ket lec’h resis an taolioù-mouezh.', recognized: 'Anavezet', referenceUncertain: 'N’hall ket ar patrom anavezout ar vouezh dave a-walc’h evit reiñ ur merk fizius.', notRecognized: 'Ger ebet anavezet. Klaskit en-dro en ul lec’h sioul.', assessmentError: 'N’eo ket hegerz an dielfennadur evit poent.' },
      cy: { choose: 'Komz: ymarferwch eich ynganiad', intro: 'Dewiswch thema a brawddeg. Recordiwch eich llais a chael eich sgôr cyn gwrando ar y llais cyfeirio.', referenceAfterScore: 'Bydd y llais cyfeirio ar gael ar ôl asesu eich recordiad.', themes: 'Themâu', backThemes: '← Pob thema', backPhrases: '← Pob brawddeg', nextPhrase: 'Brawddeg nesaf →', sent: 'Anfonwyd y recordiad. Mae’n aros am adolygiad.', phrases: 'brawddeg', practice: 'Ymarfer →', listen: 'Llais cyfeirio', referenceHelp: 'Gwrandewch ar y frawddeg wreiddiol i ddeall eich sgôr a chymharu ynganiad, rhythm a seibiau.', record: 'Recordiwch eich llais', compare: 'Gwrandewch a chymharwch', noAudio: 'Dim sain cyfeirio ar gyfer y frawddeg hon', all: 'Pob un', empty: 'Dim brawddegau ar y lefel hon', tip: 'Siaradwch ar eich cyflymder eich hun, yna gwrandewch ar eich recordiad.', showWithoutAudio: 'Cynnwys brawddegau heb sain', assess: 'Cymharu fy rhythm a geiriau', assessing: 'Yn dadansoddi…', scoreLabel: 'Cyfatebiaeth geiriau a adnabuwyd · amcangyfrif', scoreHelp: 'Ni chaiff traw naturiol eich llais ei sgorio.', overallLabel: 'Cyfanswm sgôr · arbrofol', wordsLabel: 'Geiriau a adnabuwyd · Vosk', hfLabel: 'Prosodi · model HF', hfHelp: 'Nid yw tebygrwydd HF yn radd pwyslais sillafau.', overallHelp: 'Geiriau 40% · rhythm 30% · model HF 30%. Nid yw hwn yn radd ynganu wedi’i dilysu.', rhythmLabel: 'Rhythm a seibiau · amcangyfrif', emphasisLabel: 'Pwyslais', paceLabel: 'Cyflymder', pauseLabel: 'Seibiau', rhythmHelp: 'Cymhariaeth sain fras: nid yw’n gwirio union leoliad y pwyslais.', recognized: 'Adnabuwyd', referenceUncertain: 'Ni all y model adnabod y cyfeirnod yn ddigon da i roi sgôr ddibynadwy.', notRecognized: 'Ni adnabuwyd geiriau. Rhowch gynnig arall mewn lle tawel.', assessmentError: 'Nid yw’r dadansoddiad ar gael ar hyn o bryd.' },
    };
    const copy = labels[this.i18n.language()] || labels.fr;
    return { ...copy, wordsLabel: this.corpusLanguage === 'cy' ? copy.wordsLabel.replace('Vosk', 'W2V') : copy.wordsLabel };
  }

  domainCount(value: string): number {
    return this.phrases.filter((phrase) => canonicalDomain(phrase.theme) === value && this.hasReference(phrase)).length;
  }

  themeImage(value: string): string {
    const filename = this.themeImages[value];
    const version = value === 'numerique-technologies' ? '20261004-digital' : '20261004';
    return filename ? `/assets/themes/${filename}?v=${version}` : '/assets/coast-brittany.jpg';
  }

  selectDomain(value: string): void {
    this.selectedTheme = value;
    this.selectedLevel = 'all';
    this.selectedSubdomain = '';
    this.onlyWithAudio = true;
    this.currentPhrase = null;
    this.stage = 'phrases';
    this.resetRecording();
  }

  selectPhrase(phrase: Phrase): void {
    if (this.isRecording || this.submitting) return;
    this.resetRecording();
    this.currentPhrase = phrase;
    this.stage = 'practice';
  }

  backToPhrases(): void {
    if (this.isRecording || this.submitting) return;
    this.resetRecording();
    this.stage = 'phrases';
  }

  backToThemes(): void {
    if (this.isRecording || this.submitting) return;
    this.resetRecording();
    this.stage = 'themes';
  }

  get completionPosition(): string {
    return `${this.completedCount} / ${this.phrases.length}`;
  }

  get progressPercent(): number {
    if (!this.phrases.length) return 0;
    return Math.round((this.completedCount / this.phrases.length) * 100);
  }

  private get completedCount(): number {
    return this.phrases.reduce((count, phrase) => count + Number(this.completedPhraseIds.has(phrase.id)), 0);
  }

  get classLabel(): string {
    const user = this.auth.user();
    if (!user) return this.i18n.translate('v2.classNotConnected');
    const organization = (user.school || user.organization)?.trim();
    if (!organization) return this.i18n.translate('v2.classNotMember');
    return organization;
  }

  get hasClassContext(): boolean {
    const user = this.auth.user();
    return !!user?.organization?.trim() || !!user?.school?.trim();
  }

  get classHelp(): string {
    const user = this.auth.user();
    if (!user) return this.i18n.translate('v2.classLoginHelp');
    const organization = (user.school || user.organization)?.trim();
    if (!organization) return this.i18n.translate('v2.classMemberHelp');
    return this.i18n.translate('v2.classOpenHelp');
  }

  setLanguage(value: string): void {
    if (value === 'fr' || value === 'br' || value === 'en' || value === 'cy') {
      this.i18n.setLanguage(value as AppLanguage);
      if (!this.modernInterface) void this.loadPhrase();
      this.cdr.markForCheck();
    }
  }

  async startRecording(): Promise<void> {
    if (!this.currentPhrase || this.submitting || this.assessing) return;
    this.recordingVersion += 1;
    this.error = null;
    this.success = null;
    this.submittedRecording = false;
    this.revokeBlobUrl();
    this.lastBlob = null;
    this.durationSec = 0;
    this.score = null;
    this.rhythmAssessment = null;
    this.hfSimilarity = null;
    this.overallScore = null;
    this.transcript.reset();
    this.liveTranscript.reset();
    this.assessmentMessage = '';

    try {
      await this.recorder.init();
      this.liveTranscript.start(window.location.origin, this.recorder.sampleRate, this.corpusLanguage);
      this.recorder.start(samples => this.liveTranscript.send(samples));
      this.clearTimer();
      this.timer = setInterval(() => {
        this.zone.run(() => {
          this.durationSec += 1;
          this.cdr.markForCheck();
        });
      }, 1000);
    } catch {
      this.error = 'Acces au micro impossible. Verifie les permissions du navigateur.';
    }
  }

  async stopRecording(): Promise<void> {
    const phrase = this.currentPhrase;
    const version = this.recordingVersion;
    try {
      const blob = await this.recorder.stop();
      this.liveTranscript.finish();
      this.clearTimer();
      if (this.currentPhrase !== phrase || version !== this.recordingVersion) return;
      if (!blob.size) {
        this.zone.run(() => { this.error = 'L’enregistrement est vide. Réessaie après avoir vérifié le micro.'; });
        return;
      }
      this.zone.run(() => {
        this.lastBlob = blob;
        this.blobUrl = URL.createObjectURL(blob);
        this.cdr.detectChanges();
        const player = this.recordedPreview?.nativeElement;
        if (player && this.blobUrl) {
          player.src = this.blobUrl;
          player.load();
        }
      });
      void this.transcript.recognize(blob, this.corpusLanguage);
    } catch {
      this.clearTimer();
      this.zone.run(() => { this.error = 'Arrêt de l’enregistrement impossible.'; });
    }
  }

  async playRecorded(): Promise<void> {
    const player = this.recordedPreview?.nativeElement;
    if (!player || !this.blobUrl) return;
    if (!player.paused) {
      player.pause();
      return;
    }
    try {
      await player.play();
    } catch {
      this.error = 'Lecture de votre enregistrement impossible dans ce navigateur.';
    }
  }

  onRecordedAudioError(): void {
    if (this.blobUrl) this.error = 'Le navigateur ne parvient pas à lire cet enregistrement. Réessaie avec un autre navigateur ou micro.';
  }

  async assessPronunciation(): Promise<void> {
    const phrase = this.currentPhrase;
    const reference = this.referenceAudio;
    const recording = this.lastBlob;
    if (!phrase || !reference || !recording || this.assessing) return;
    const language = this.corpusLanguage;
    const transcript = this.transcript.recognize(recording, language);
    this.assessing = true;
    this.score = null;
    this.rhythmAssessment = null;
    this.hfSimilarity = null;
    this.overallScore = null;
    this.assessmentMessage = '';
    try {
      const response = await fetch(audioFileUrl(reference.id));
      if (!response.ok) throw new Error('Reference audio unavailable');
      const audio = await response.blob();
      const rhythmResult = await firstValueFrom(this.api.compareRhythm(recording, audio, reference.id));
      if (this.lastBlob !== recording || this.currentPhrase !== phrase) return;
      this.rhythmAssessment = {
        rhythm: rhythmResult.comparison.rhythm_score,
        emphasis: rhythmResult.comparison.emphasis_score,
        pace: rhythmResult.comparison.pace_score,
        pauses: rhythmResult.comparison.pause_score,
      };
      this.hfSimilarity = rhythmResult.hf_prosody
        ? Math.round(Math.max(0, Math.min(1, rhythmResult.hf_prosody.cosine_similarity)) * 100)
        : null;
      let referenceText = this.referenceTranscripts.get(reference.id);
      if (!referenceText) {
        const result = await firstValueFrom(this.api.transcribePractice(audio, `reference-${reference.id}.mp3`, this.corpusLanguage));
        referenceText = result.text;
        this.referenceTranscripts.set(reference.id, referenceText);
      }
      if (this.lastBlob !== recording || this.currentPhrase !== phrase) return;
      if (this.textSimilarity(phrase.texte, referenceText) < 0.6) {
        this.assessmentMessage = this.copy.referenceUncertain;
        return;
      }
      const recognized = await transcript;
      if (this.lastBlob !== recording || this.currentPhrase !== phrase) return;
      if (recognized === null) {
        this.assessmentMessage = this.copy.assessmentError;
        return;
      }
      if (!this.recognizedText) {
        this.assessmentMessage = this.copy.notRecognized;
        return;
      }
      this.score = Math.round(this.textSimilarity(phrase.texte, this.recognizedText) * 100);
      if (this.hfSimilarity !== null) {
        this.overallScore = Math.round(0.4 * this.score + 0.3 * this.rhythmAssessment.rhythm + 0.3 * this.hfSimilarity);
      }
    } catch {
      if (this.lastBlob === recording && this.currentPhrase === phrase) this.assessmentMessage = this.copy.assessmentError;
    } finally {
      if (this.lastBlob === recording && this.currentPhrase === phrase) this.assessing = false;
      this.cdr.markForCheck();
    }
  }

  private textSimilarity(expected: string, spoken: string): number {
    const normalize = (value: string) => value.toLowerCase().normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '').replace(/[’']/g, '')
      .replace(/[^a-z0-9]+/g, ' ').trim();
    const left = normalize(expected);
    const right = normalize(spoken);
    if (!left || !right) return 0;
    const distance = (a: string[], b: string[]) => {
      let previous = Array.from({ length: b.length + 1 }, (_, index) => index);
      for (let i = 1; i <= a.length; i += 1) {
        const current = [i];
        for (let j = 1; j <= b.length; j += 1) {
          current[j] = Math.min(current[j - 1]! + 1, previous[j]! + 1,
            previous[j - 1]! + Number(a[i - 1] !== b[j - 1]));
        }
        previous = current;
      }
      return previous[b.length]!;
    };
    const chars = 1 - distance([...left], [...right]) / Math.max(left.length, right.length);
    const wordsLeft = left.split(' ');
    const wordsRight = right.split(' ');
    const words = 1 - distance(wordsLeft, wordsRight) / Math.max(wordsLeft.length, wordsRight.length);
    return Math.max(0, Math.min(1, 0.6 * words + 0.4 * chars));
  }

  resetRecording(): void {
    this.recordingVersion += 1;
    this.assessing = false;
    this.clearTimer();
    this.recorder.dispose();
    this.revokeBlobUrl();
    this.lastBlob = null;
    this.durationSec = 0;
    this.error = null;
    this.success = null;
    this.submittedRecording = false;
    this.score = null;
    this.rhythmAssessment = null;
    this.hfSimilarity = null;
    this.overallScore = null;
    this.transcript.reset();
    this.liveTranscript.reset();
    this.assessmentMessage = '';
  }

  previousPhrase(): void {
    this.selectRelativePhrase(-1);
  }

  nextPhrase(): void {
    this.selectRelativePhrase(1);
  }

  continueAfterSubmit(): void {
    if (!this.submittedRecording) return;
    if (this.filteredPhrases.length < 2) {
      this.backToPhrases();
      return;
    }
    this.resetRecording();
    this.moveToNextPhrase();
  }

  async submitRecording(): Promise<void> {
    if (!this.currentPhrase || !this.lastBlob || this.submitting || this.assessing || this.submittedRecording) return;
    this.submitting = true;
    this.error = null;
    this.success = null;

    try {
      const recordedPhraseId = this.currentPhrase.id;
      await firstValueFrom(this.api.uploadAudio(
        this.currentPhrase.id,
        this.lastBlob,
        `phrase-${this.currentPhrase.id}.wav`,
        {
          phraseSource: 'suggested',
          domain: this.currentPhrase.theme || undefined,
          speakerRegion: this.speakerRegion || undefined,
          speakerLevel: this.speakerLevel || undefined,
        },
      ));
      this.completedPhraseIds.add(recordedPhraseId);
      this.submittedRecording = true;
      this.success = this.copy.sent;
    } catch (err: any) {
      this.error = err?.error?.detail || err?.message || 'Upload impossible pour le moment.';
    } finally {
      this.submitting = false;
      this.cdr.markForCheck();
    }
  }

  mmss(seconds: number): string {
    const minutes = Math.floor(seconds / 60).toString().padStart(2, '0');
    const rest = Math.floor(seconds % 60).toString().padStart(2, '0');
    return `${minutes}:${rest}`;
  }

  private async loadPhrase(): Promise<void> {
    this.loading = true;
    this.error = null;

    try {
      const phraseId = Number(this.route.snapshot.queryParamMap.get('phraseId') || this.currentPhrase?.id || 0);
      const phrasesRequest = this.api.getPhrases(this.corpusLanguage);
      const userEmail = this.auth.user()?.email?.trim().toLowerCase();
      let phrases: Phrase[];
      let audios: AudioRead[] = [];

      if (userEmail) {
        const result = await firstValueFrom(forkJoin({
          phrases: phrasesRequest,
          approved: this.api.listAudios('approved'),
          pending: this.api.listAudios('pending'),
          rejected: this.api.listAudios('rejected'),
        }));
        phrases = result.phrases;
        audios = [...result.approved, ...result.pending, ...result.rejected];
      } else {
        const result = await firstValueFrom(forkJoin({
          phrases: phrasesRequest,
          approved: this.api.listAudios('approved'),
        }));
        phrases = result.phrases;
        audios = result.approved;
      }

      this.phrases = this.uniquePhrases(phrases);
      this.approvedAudios = selectReferenceAudios(audios);
      this.completedPhraseIds.clear();
      audios
        .filter((audio) => audio.contributor_email?.trim().toLowerCase() === userEmail)
        .forEach((audio) => this.completedPhraseIds.add(audio.phrase_id));

      const directPhrase = this.phrases.find((phrase) => phrase.id === phraseId);
      if (directPhrase) {
        this.selectedTheme = canonicalDomain(directPhrase.theme);
        this.selectedLevel = (directPhrase.niveau || '').toUpperCase() || 'all';
        this.currentPhrase = directPhrase;
        this.explorerState = { ...this.explorerState, theme: this.selectedTheme, level: this.selectedLevel };
        this.stage = 'practice';
      }
      if (!this.phrases.length) {
        this.error = this.corpusLanguage === 'cy' ? 'Aucune phrase galloise disponible pour l’enregistrement.' : 'Aucune phrase bretonne disponible pour l’enregistrement.';
      }
    } catch (err: any) {
      this.error = err?.error?.detail || err?.message || 'Chargement de la phrase impossible.';
    } finally {
      this.loading = false;
      this.cdr.markForCheck();
    }
  }

  private clearTimer(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = undefined;
    }
  }

  private revokeBlobUrl(): void {
    if (this.blobUrl) {
      URL.revokeObjectURL(this.blobUrl);
      this.blobUrl = null;
    }
  }

  private moveToNextPhrase(): void {
    const phrases = this.filteredPhrases;
    if (!this.currentPhrase || !phrases.length) return;
    const index = phrases.findIndex((phrase) => phrase.id === this.currentPhrase?.id);
    for (let offset = 1; offset <= phrases.length; offset += 1) {
      const candidate = phrases[(Math.max(index, 0) + offset) % phrases.length];
      if (!this.completedPhraseIds.has(candidate.id)) {
        this.currentPhrase = candidate;
        return;
      }
    }
    this.currentPhrase = phrases[(Math.max(index, 0) + 1) % phrases.length];
  }

  private selectRelativePhrase(offset: -1 | 1): void {
    const phrases = this.filteredPhrases;
    if (!this.currentPhrase || phrases.length < 2 || this.isRecording || this.submitting) return;
    const index = phrases.findIndex((phrase) => phrase.id === this.currentPhrase?.id);
    const nextIndex = (Math.max(index, 0) + offset + phrases.length) % phrases.length;
    this.resetRecording();
    this.currentPhrase = phrases[nextIndex];
  }

  private uniquePhrases(phrases: Phrase[]): Phrase[] {
    const seen = new Set<string>();
    return phrases.filter((phrase) => {
      const key = phrase.texte.trim().toLowerCase().replace(/\s+/g, ' ');
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
}
