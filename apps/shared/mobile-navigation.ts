import { mobileLabel, mobileToolLinks, type MobileLocale } from './mobile-tools';

const COPY = {
  fr: { tools:'Outils', title:'Tous vos outils', intro:'Choisissez ce que vous souhaitez faire.', practice:'Pratiquer', create:'Créer et transcrire', current:'Vous êtes ici', portal:'Retour au portail', record:'Enregistrer sa voix', live:'Suivre une parole en direct', transcribe:'Un fichier audio vers du texte', subtitles:'Créer des sous-titres', speak:'Parler et progresser', listen:'Écouter les voix', play:'Apprendre en jouant' },
  en: { tools:'Tools', title:'All your tools', intro:'Choose what you would like to do.', practice:'Practise', create:'Create and transcribe', current:'You are here', portal:'Back to the portal', record:'Record your voice', live:'Follow speech live', transcribe:'Turn an audio file into text', subtitles:'Create subtitles', speak:'Speak and improve', listen:'Listen to voices', play:'Learn through play' },
  br: { tools:'Ostilhoù', title:'Hoc’h ostilhoù', intro:'Dibabit ar pezh a fell deoc’h ober.', practice:'Pleustriñ', create:'Krouiñ ha treuzskrivañ', current:'Amañ emaoc’h', portal:'Distreiñ d’ar porched', record:'Enrollañ ho mouezh', live:'Heuliañ ar gomz war-eeun', transcribe:'Un audio da destenn', subtitles:'Krouiñ istitloù', speak:'Komz ha mont war-raok', listen:'Selaou ar mouezhioù', play:'Deskiñ en ur c’hoari' },
  cy: { tools:'Offer', title:'Eich holl offer', intro:'Dewiswch beth hoffech ei wneud.', practice:'Ymarfer', create:'Creu a thrawsgrifio', current:'Rydych chi yma', portal:'Yn ôl i’r porth', record:'Recordio eich llais', live:'Dilyn lleferydd yn fyw', transcribe:'Troi ffeil sain yn destun', subtitles:'Creu isdeitlau', speak:'Siarad a gwella', listen:'Gwrando ar leisiau', play:'Dysgu drwy chwarae' },
};
type ToolKey = 'speak' | 'listen' | 'play' | 'record' | 'live' | 'transcribe' | 'subtitles';
type ToolGroup = { key:'practice' | 'create'; items:Array<{ key:ToolKey; link:keyof ReturnType<typeof mobileToolLinks>; name:string; icon:string }> };

export class MobileNavigationController {
  tool: ToolKey = 'record';
  assetBase = '/assets/';
  showAudioLanguage = true;
  showAccount = true;
  breakpoint: 700 | 900 = 700;
  interfaceLanguages: readonly MobileLocale[] = ['fr','en','br','cy'];
  language: 'br' | 'cy' = 'br';
  interfaceLanguage: string = 'fr';
  busy = false;
  languageChange!: { emit(value:'br' | 'cy'):void };
  interfaceLanguageChange!: { emit(value:MobileLocale):void };
  menuOpened!: { emit():void };
  menu!: { nativeElement:HTMLDialogElement };
  menuOpen = false;
  get locale(): MobileLocale { return ['fr','en','br','cy'].includes(this.interfaceLanguage) ? this.interfaceLanguage as MobileLocale : 'fr'; }
  get copy() { return COPY[this.locale]; }
  get isMobile() { return window.innerWidth <= this.breakpoint; }
  get title() { return this.groups.flatMap(group => group.items).find(item => item.key === this.tool)?.name || 'KeltiaWave'; }
  get dialogId() { return `kw-tools-${this.tool}`; }
  readonly languageNames = {fr:'Français',en:'English',br:'Brezhoneg',cy:'Cymraeg'};
  get links() { return mobileToolLinks(this.language); }
  label(key: string) { return mobileLabel(key, this.locale); }
  readonly groups: ToolGroup[] = [
    { key:'practice' as const, items:[
      { key:'speak' as const, link:'komz' as const, name:'Speak', icon:'M8 10v4a4 4 0 0 0 8 0v-4M12 18v4M8 22h8M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0Z' },
      { key:'listen' as const, link:'listen' as const, name:'Listen', icon:'M4 13v-2a8 8 0 0 1 16 0v2M4 12h3v8H4a2 2 0 0 1-2-2v-4a2 2 0 0 1 2-2ZM20 12h-3v8h3a2 2 0 0 0 2-2v-4a2 2 0 0 0-2-2Z' },
      { key:'play' as const, link:'play' as const, name:'Play', icon:'M9 5v14l11-7ZM3 5v14' },
    ] },
    { key:'create' as const, items:[
      { key:'record' as const, link:'record' as const, name:'Record', icon:'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z' },
      { key:'live' as const, link:'live' as const, name:'Live', icon:'M3 10v4M7 6v12M12 3v18M17 7v10M21 10v4' },
      { key:'transcribe' as const, link:'transcribe' as const, name:'Transcribe', icon:'M6 3h8l4 4v14H6ZM14 3v5h5M9 12h6M9 16h6' },
      { key:'subtitles' as const, link:'subtitles' as const, name:'Subtitles', icon:'M3 5h18v14H3ZM6 12h4M6 15h6M14 12h4M15 15h3' },
    ] },
  ];
  openMenu() { this.menuOpened.emit(); this.menu.nativeElement.showModal(); this.menuOpen = true; }
  closeMenu() { this.menu.nativeElement.close(); }
  onResize() {
    if (!this.isMobile && this.menu?.nativeElement.open) this.closeMenu();
  }
  follow(event: Event) { if (this.busy) event.preventDefault(); else this.closeMenu(); }
  dismissBackdrop(event: MouseEvent) {
    const dialog = this.menu.nativeElement;
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) this.closeMenu();
  }
}
