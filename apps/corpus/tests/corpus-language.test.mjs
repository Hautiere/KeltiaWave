import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import ts from 'typescript';

function load(search = '', saved = null) {
  const exports = {};
  const storage = new Map(saved ? [['kw-corpus-audio-language', saved]] : []);
  const window = { location: { search, href: `http://localhost:4200/lire${search}` },
    history: { state: null, replaceState(_state, _title, url) { window.location.href = String(url); } } };
  const code = ts.transpileModule(readFileSync(new URL('../src/app/core/corpus-language.ts', import.meta.url), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText;
  vm.runInNewContext(code, { exports, window, URL, URLSearchParams,
    localStorage: { getItem: key => storage.get(key), setItem: (key, value) => storage.set(key, value) } });
  return { exports, window };
}

test('audio language is independent from interface language and accepts explicit links', () => {
  assert.equal(load('?lang=cy').exports.initialCorpusLanguage(), 'br');
  assert.equal(load('?lang=fr&audioLang=cy').exports.initialCorpusLanguage(), 'cy');
  assert.equal(load('?audioLang=br', 'cy').exports.initialCorpusLanguage(), 'br');
  assert.equal(load('', 'cy').exports.initialCorpusLanguage(), 'cy');
});

test('switching corpus removes the old phrase link and preserves interface language', () => {
  const { exports, window } = load('?phraseId=42&lang=en');
  exports.rememberCorpusLanguage('cy');
  const url = new URL(window.location.href);
  assert.equal(url.searchParams.get('audioLang'), 'cy');
  assert.equal(url.searchParams.get('lang'), 'en');
  assert.equal(url.searchParams.has('phraseId'), false);
});

test('tool navigation keeps Welsh when crossing between Speak and Listen domains', () => {
  const exports = {};
  const code = ts.transpileModule(readFileSync(new URL('../../shared/mobile-tools.ts', import.meta.url), 'utf8'),
    { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText;
  vm.runInNewContext(code, { exports, URLSearchParams,
    location: { hostname: 'komz.keltiawave.com', search: '?audioLang=cy', protocol: 'https:', port: '' },
    localStorage: { getItem: () => 'br' } });
  assert.equal(exports.mobileToolLinks().listen, 'https://voices.keltiawave.com/?audioLang=cy');
  assert.equal(exports.mobileToolLinks('br').komz, 'https://komz.keltiawave.com/lire?audioLang=br');
});
