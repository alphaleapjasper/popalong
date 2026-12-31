import { beforeEach, describe, expect, it, vi } from 'vitest';
import { SEA } from '../../src/film/seaLayout';

/** As much of a browser as the player of the films needs. */
class FakeVideo {
  readonly style: Record<string, unknown> = { setProperty: () => undefined };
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
  play(): Promise<void> { this.paused = false; return Promise.resolve(); }
  pause(): void { this.paused = true; }
  remove(): void { land.delete(this); }
  /** As a canvas, on a computer without a graphics chip. */
  getContext(kind: string): unknown { return kind === '2d' ? { drawImage: (...what: unknown[]) => this.drawn.push(what), clearRect: () => undefined } : null; }
  addEventListener(): void { /* Nothing ever happens to it. */ }
}

const land = new Set<FakeVideo>();
const page = { append: (...layers: FakeVideo[]) => layers.forEach((layer) => land.add(layer)) } as unknown as HTMLElement;

const run = (seconds: number, reel: { update(dt: number): void }): void => {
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
const film = (name: string): FakeVideo | undefined => [...land].find(({ dataset }) => dataset.take === name && dataset.motion);
/** Where a film is seen if it is cut out. */
const cut = (name: string): FakeVideo | undefined => [...land].find(({ dataset }) => dataset.take === name && !dataset.motion);

describe('the films of a page', () => {
  beforeEach(() => {
    land.clear();
    vi.stubGlobal('HTMLMediaElement', { NETWORK_LOADING: 2 });
    vi.stubGlobal('document', { hidden: false, createElement: () => new FakeVideo(), addEventListener: () => undefined, removeEventListener: () => undefined });
  });

  const open = async () => {
    const { SeaReel } = await import('../../src/film/SeaReel');
    const reel = new SeaReel(page, SEA[1], (part) => part);
    return { reel, whale: SEA[1].cast[0]!, clam: SEA[1].cast[2]! };
  };

  it('lets everybody move without being asked', async () => {
    const { reel } = await open();
    run(0.5, reel);
    for (const { rest } of SEA[1].cast) expect(film(rest.name)?.style.opacity).toBe('1');
  });

  it('lets the whale finish her stroke, quickly, before she swims off, and answers at once all the same', async () => {
    const { reel, whale } = await open();
    run(1, reel);
    const heard: string[] = [];
    reel.play(whale, whale.call, (name) => [{ at: 0, run: () => heard.push(name) }], true);
    expect(heard).toEqual(['whale-1']);
    run(0.1, reel);
    expect(film('whale-1')).toBeUndefined();
    expect(film('whale-1-rest')!.playbackRate).toBeGreaterThan(1);
    run(0.7, reel);
    // She was halfway through when she left.
    expect(film('whale-1')!.currentTime).toBeGreaterThan(0);
    run(0.5, reel);
    expect(film('whale-1-rest')).toBeUndefined();
  });

  it('holds her in her pose until the next film shows her in the same one, so that she is never seen twice', async () => {
    const { reel, whale } = await open();
    run(1, reel);
    reel.play(whale, whale.call, () => [], true);
    while (!film('whale-1')) run(1 / 60, reel);
    const rest = film('whale-1-rest')!;
    expect(rest.paused).toBe(true);
    expect(rest.currentTime).toBeGreaterThanOrEqual(rest.duration / 2 - 0.1);
    expect(rest.currentTime).toBeLessThan(rest.duration / 2 + 0.1);
    run(0.1, reel);
    expect(film('whale-1')!.style.opacity).toBe('1');
  });

  it('follows her swim with the blow, while she goes on swimming below it', async () => {
    const { reel, whale } = await open();
    run(1, reel);
    const heard: string[] = [];
    reel.play(whale, whale.call, (name) => [{ at: 0, run: () => heard.push(name) }], true);
    run(6, reel);
    expect(heard).toEqual(['whale-1', 'whale-blow']);
    expect(film('whale-blow')).toBeDefined();
    expect(film('whale-1-rest')?.style.opacity).toBe('1');
    expect(film('whale-1-rest')?.playbackRate).toBe(1);
    run(5, reel);
    expect(reel.isBusy).toBe(false);
  });

  it('puts a resting film away even if it was held at its very beginning', async () => {
    const { reel } = await open();
    const starfish = SEA[1].cast[1]!;
    run(1, reel);
    reel.play(starfish, starfish.call, () => [], true);
    while (!film('starfish')) run(1 / 60, reel);
    film('starfish-rest')!.currentTime = 0;
    run(0.4, reel);
    expect(film('starfish-rest')).toBeUndefined();
  });

  it('lets everybody move at their own pace, so that no two crabs or fish keep step', async () => {
    const { SeaReel } = await import('../../src/film/SeaReel');
    for (const [number, kind] of [[3, 'crab'], [4, 'jellyfish'], [5, 'fish']] as const) {
      land.clear();
      const reel = new SeaReel(page, SEA[number], (part) => part);
      const alike = SEA[number].cast.filter(({ id }) => id.startsWith(`${kind}-`));
      run(1, reel);
      const paces = alike.map(({ rest }) => film(rest.name)!.playbackRate);
      expect(new Set(paces).size).toBe(alike.length);
      for (const pace of paces) expect(Math.abs(pace - 1)).toBeLessThan(0.2);
      // After a hurried end and a performance, they are back at their own pace.
      const [first] = alike;
      reel.play(first!, first!.call, () => [], true);
      while (!film(first!.id)) run(1 / 60, reel);
      run(6, reel);
      expect(film(first!.rest.name)!.playbackRate).toBe(paces[0]);
    }
  });

  it('cuts the crabs out of their films, so that the waves go on behind their claws', async () => {
    const { SeaReel } = await import('../../src/film/SeaReel');
    const reel = new SeaReel(page, SEA[3], (part) => part);
    const crab = SEA[3].cast[0]!;
    run(0.5, reel);
    expect(cut('crab-1-rest')?.style.opacity).toBe('1');
    expect(cut('crab-1-rest')?.drawn.length).toBeGreaterThan(0);
    // Only the upper half of the film is a picture. The lower one is its outline.
    expect(cut('crab-1-rest')?.drawn[0]?.slice(1, 5)).toEqual([0, 0, 640, 512]);
    expect(film('crab-1-rest')?.className).toBe('sea-source');
    expect(cut('chest-rest')).toBeUndefined();
    reel.play(crab, crab.call, () => [], true);
    while (!film('crab-1')) run(1 / 60, reel);
    run(1, reel);
    expect(cut('crab-1')?.style.opacity).toBe('1');
    expect(film('crab-1-rest')).toBeUndefined();
    expect(cut('crab-1-rest')).toBeUndefined();
    run(4, reel);
    expect(cut('crab-1')).toBeUndefined();
  });

  it('goes on with what follows when a film cannot be played', async () => {
    const { reel, whale } = await open();
    run(2, reel);
    reel.play(whale, whale.call, () => [], true);
    run(0.7, reel);
    film('whale-1')!.error = new Error('not a film');
    run(0.1, reel);
    expect(film('whale-blow')).toBeDefined();
  });

  it('goes on with what follows when the browser refuses to play', async () => {
    const { reel, whale } = await open();
    run(1, reel);
    const play = vi.spyOn(FakeVideo.prototype, 'play').mockImplementation(function (this: FakeVideo) {
      if (this.dataset.take === 'whale-1') return Promise.reject(new Error('No such film'));
      this.paused = false;
      return Promise.resolve();
    });
    reel.play(whale, whale.call, () => [], true);
    run(0.8, reel);
    await Promise.resolve();
    await Promise.resolve();
    run(0.1, reel);
    expect(film('whale-1')).toBeUndefined();
    expect(film('whale-blow')).toBeDefined();
    play.mockRestore();
  });

  it('does not play somebody twice at the same time, and counts a performance once', async () => {
    const { reel, clam } = await open();
    run(0.02, reel);
    expect(reel.play(clam, clam.call, () => [], false)).toBe(true);
    expect(reel.play(clam, clam.call, () => [], false)).toBe(false);
    expect(reel.claim('clam')).toBe(true);
    expect(reel.claim('clam')).toBe(false);
  });

  it('puts everything away', async () => {
    const { reel } = await open();
    run(1, reel);
    reel.hide();
    expect(land.size).toBe(0);
    expect(reel.isBusy).toBe(false);
  });
});
