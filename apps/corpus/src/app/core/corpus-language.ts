export type CorpusLanguage = 'br' | 'cy';

export function initialCorpusLanguage(): CorpusLanguage {
  const explicit = new URLSearchParams(window.location.search).get('audioLang');
  if (explicit === 'br' || explicit === 'cy') {
    try { localStorage.setItem('kw-corpus-audio-language', explicit); } catch { /* Optional persistence. */ }
    return explicit;
  }
  try { return localStorage.getItem('kw-corpus-audio-language') === 'cy' ? 'cy' : 'br'; }
  catch { return 'br'; }
}

export function rememberCorpusLanguage(language: CorpusLanguage): void {
  try { localStorage.setItem('kw-corpus-audio-language', language); } catch { /* URL remains available. */ }
  const url = new URL(window.location.href);
  url.searchParams.set('audioLang', language);
  url.searchParams.delete('phraseId');
  window.history.replaceState(window.history.state, '', url);
}
