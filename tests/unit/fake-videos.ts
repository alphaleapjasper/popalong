/** As much of a browser as the player of the films needs. */
export class FakeVideo {
  readonly style: Record<string, unknown> = { setProperty: (name: string, value: string) => void (this.style[name] = value) };
  readonly dataset: Record<string, string> = {};
  readonly drawn: unknown[][] = [];
  className = '';
  videoHeight = 1024;
  videoWidth = 640;
  currentTime = 0;
  duration = 4;
  playbackRate = 1;
  defaultPlaybackRate = 1;
  readyState = 4;
  networkState = 1;
  paused = true;
  ended = false;
  seeking = false;
  loop = false;
  error: unknown = null;
  src = '';
  hasAttribute(): boolean { return this.src !== ''; }
  removeAttribute(): void { this.src = ''; }
  load(): void { /* Nothing to fetch. */ }
  play(): Promise<void> { Object.assign(this, { paused: false, ended: false }); return Promise.resolve(); }
  pause(): void { this.paused = true; }
  remove(): void { land.delete(this); }
  /** As a canvas, on a computer without a graphics chip. */
  getContext(kind: string): unknown { return kind === '2d' ? { drawImage: (...what: unknown[]) => this.drawn.push(what), clearRect: () => undefined } : null; }
  addEventListener(): void { /* Nothing ever happens to it. */ }
}

export const land = new Set<FakeVideo>();
export const page = { append: (...layers: FakeVideo[]) => layers.forEach((layer) => land.add(layer)) } as unknown as HTMLElement;

export const run = (seconds: number, reel: { update(dt: number): void }): void => {
  for (let left = seconds; left > 0.001; left -= 1 / 60) {
    for (const video of land) {
      if (video.paused) continue;
      video.currentTime += video.playbackRate / 60;
      if (video.currentTime < video.duration) continue;
      if (video.loop) video.currentTime -= video.duration;
      else Object.assign(video, { currentTime: video.duration, ended: true, paused: true });
    }
    reel.update(1 / 60);
  }
};
export const film = (name: string): FakeVideo | undefined => [...land].find(({ dataset }) => dataset.take === name && dataset.motion);
