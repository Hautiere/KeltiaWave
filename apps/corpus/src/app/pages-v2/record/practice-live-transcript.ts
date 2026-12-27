/** Streams the recorder's existing mono samples; never opens another microphone. */
export class PracticeLiveTranscript {
  text = '';
  failed = false;
  private socket?: WebSocket;
  private ready = false;
  private finishing = false;
  private committed: string[] = [];
  private queued: ArrayBuffer[] = [];
  private queuedBytes = 0;
  private timer?: ReturnType<typeof setTimeout>;

  constructor(private readonly changed: () => void,
              private readonly connect: (url: string) => WebSocket = url => new WebSocket(url)) {}

  start(origin: string, rate: number, language: 'br' | 'cy'): void {
    this.reset();
    const url = new URL('/api/live/stream', origin);
    url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
    try {
      const socket = this.connect(url.href);
      this.socket = socket;
      this.timer = setTimeout(() => this.fail(socket), language === 'cy' ? 30000 : 15000);
      socket.onopen = () => {
        if (this.socket === socket) socket.send(JSON.stringify({ type: 'start', sample_rate: rate, language }));
      };
      socket.onmessage = event => {
        if (this.socket !== socket) return;
        try {
          const data = JSON.parse(String(event.data));
          if (data.type === 'ready') {
            this.clearTimer();
            this.ready = true;
            for (const pcm of this.queued) socket.send(pcm);
            this.queued = []; this.queuedBytes = 0;
            if (this.finishing) this.sendStop(socket);
          } else if (data.type === 'partial' || data.type === 'final') {
            const text = typeof data.text === 'string' ? data.text.trim() : '';
            if (data.type === 'final' && text) this.committed.push(text);
            this.text = [...this.committed, ...(data.type === 'partial' && text ? [text] : [])].join(' ');
            this.changed();
          } else if (data.type === 'error') this.fail(socket);
          else if (data.type === 'done') this.disconnect();
        } catch { this.fail(socket); }
      };
      socket.onerror = () => this.fail(socket);
      socket.onclose = () => { if (this.socket === socket) this.fail(socket); };
    } catch { this.failed = true; this.changed(); }
  }

  send(samples: Float32Array): void {
    const socket = this.socket;
    if (!socket || this.finishing) return;
    const pcm = new ArrayBuffer(samples.length * 2);
    const view = new DataView(pcm);
    samples.forEach((value, i) => {
      const sample = Math.max(-1, Math.min(1, value));
      view.setInt16(i * 2, sample < 0 ? sample * 32768 : sample * 32767, true);
    });
    if (!this.ready) {
      this.queuedBytes += pcm.byteLength;
      if (this.queuedBytes > 1024 * 1024) { this.fail(socket); return; }
      this.queued.push(pcm);
    } else {
      if (socket.readyState !== 1 || socket.bufferedAmount > 256000) { this.fail(socket); return; }
      try { socket.send(pcm); } catch { this.fail(socket); }
    }
  }

  finish(): void {
    this.finishing = true;
    if (this.socket && this.ready) this.sendStop(this.socket);
  }

  reset(): void {
    this.disconnect();
    this.text = ''; this.failed = false; this.committed = []; this.finishing = false;
    this.changed();
  }

  private sendStop(socket: WebSocket): void {
    try {
      socket.send(JSON.stringify({ type: 'stop' }));
      this.clearTimer();
      this.timer = setTimeout(() => this.fail(socket), 10000);
    } catch { this.fail(socket); }
  }

  private fail(socket: WebSocket): void {
    if (this.socket !== socket) return;
    this.failed = true;
    this.disconnect();
    this.changed();
  }

  private clearTimer(): void { if (this.timer !== undefined) clearTimeout(this.timer); this.timer = undefined; }
  private disconnect(): void {
    this.clearTimer();
    const socket = this.socket;
    this.socket = undefined; this.ready = false; this.queued = []; this.queuedBytes = 0;
    if (socket) {
      socket.onopen = socket.onmessage = socket.onerror = socket.onclose = null;
      socket.close();
    }
  }
}
