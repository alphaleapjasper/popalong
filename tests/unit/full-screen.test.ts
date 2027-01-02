import { describe, expect, it, vi } from 'vitest';
import { FullScreen, type Screenful } from '../../src/app/FullScreen';

/** A browser that can fill the screen, with today's names or with those of old iPads. */
function browser(old = false): { page: Screenful; change: () => void } {
  const listeners: (() => void)[] = [];
  const state: { full: unknown } = { full: null };
  const change = (): void => listeners.forEach((tell) => tell());
  const enter = vi.fn(() => { state.full = root; change(); });
  const leave = vi.fn(() => { state.full = null; change(); });
  const root = old ? { webkitRequestFullscreen: enter } : { requestFullscreen: async () => enter() };
  const page = {
    documentElement: root,
    ...(old ? { webkitFullscreenEnabled: true, webkitExitFullscreen: leave } : { fullscreenEnabled: true, exitFullscreen: async () => leave() }),
    get [old ? 'webkitFullscreenElement' : 'fullscreenElement']() { return state.full; },
    addEventListener: (_: string, tell: () => void) => void listeners.push(tell),
  };
  return { page: page as unknown as Screenful, change };
}

describe('filling the whole screen', () => {
  it.each([false, true])('goes there and back, also on old iPads (%s)', async (old) => {
    const seen: boolean[] = [];
    const full = new FullScreen(browser(old).page, (isFull) => seen.push(isFull));
    expect(full.isPossible).toBe(true);
    expect(await full.toggle()).toBe(true);
    expect(full.isFull).toBe(true);
    expect(await full.toggle()).toBe(true);
    expect(full.isFull).toBe(false);
    expect(seen.at(0)).toBe(true);
    expect(seen.at(-1)).toBe(false);
  });

  it('is not offered where the browser cannot do it, as on an iPhone', async () => {
    const full = new FullScreen({ documentElement: {}, addEventListener: () => undefined } as unknown as Screenful, () => undefined);
    expect(full.isPossible).toBe(false);
    expect(await full.toggle()).toBe(false);
  });

  it('says so when the browser refuses', async () => {
    const { page } = browser();
    const refusing = { ...page, documentElement: { requestFullscreen: () => Promise.reject(new TypeError('no')) } } as unknown as Screenful;
    expect(await new FullScreen(refusing, () => undefined).toggle()).toBe(false);
  });
});
