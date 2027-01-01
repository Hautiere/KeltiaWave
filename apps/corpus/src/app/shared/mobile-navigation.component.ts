import { CommonModule } from '@angular/common';
import { Component, ElementRef, EventEmitter, HostListener, ViewChild } from '@angular/core';
import { MobileNavigationController } from '../../../../shared/mobile-navigation';
import type { MobileLocale } from '../../../../shared/mobile-tools';

// Resolve Angular locally while sharing the menu's behavior, template and styles.
@Component({
  selector:'kw-mobile-navigation', standalone:true, imports:[CommonModule],
  templateUrl:'../../../../shared/mobile-navigation.component.html',
  styleUrl:'../../../../shared/mobile-navigation.component.scss',
  inputs:['tool','assetBase','showAudioLanguage','showAccount','breakpoint','interfaceLanguages','language','interfaceLanguage','busy'],
  outputs:['languageChange','interfaceLanguageChange','menuOpened'],
  host:{ '[class.tablet-navigation]':'breakpoint > 700' },
})
export class MobileNavigationComponent extends MobileNavigationController {
  override languageChange = new EventEmitter<'br' | 'cy'>();
  override interfaceLanguageChange = new EventEmitter<MobileLocale>();
  override menuOpened = new EventEmitter<void>();
  @ViewChild('menu') set dialogElement(value: ElementRef<HTMLDialogElement>) { this.menu = value; }
  @HostListener('window:resize') handleResize() { this.onResize(); }
}
