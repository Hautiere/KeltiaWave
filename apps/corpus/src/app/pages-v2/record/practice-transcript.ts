/** Recognition for one recording, shared by preview and assessment. */
export class PracticeTranscript {
  text = '';
  loading = false;
  failed = false;
  private version = 0;
  private current?: { blob: Blob; language: string; promise: Promise<string | null> };

  constructor(
    private readonly request: (blob: Blob, language: 'br' | 'cy') => Promise<string>,
    private readonly changed: () => void,
  ) {}

  reset(): void {
    this.version += 1;
    this.current = undefined;
    this.text = '';
    this.loading = false;
    this.failed = false;
    this.changed();
  }

  recognize(blob: Blob, language: 'br' | 'cy'): Promise<string | null> {
    if (this.current?.blob === blob && this.current.language === language) return this.current.promise;
    const version = ++this.version;
    this.loading = true;
    this.failed = false;
    this.text = '';
    this.changed();
    const promise = Promise.resolve().then(() => this.request(blob, language)).then(text => {
      if (version !== this.version) return null;
      this.text = text.trim();
      return this.text;
    }).catch(() => {
      if (version === this.version) {
        this.failed = true;
        this.current = undefined; // Allow an explicit retry after a network error.
      }
      return null;
    }).finally(() => {
      if (version === this.version) {
        this.loading = false;
        this.changed();
      }
    });
    this.current = { blob, language, promise };
    return promise;
  }
}
