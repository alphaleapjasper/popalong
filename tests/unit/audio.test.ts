import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AudioEngine } from '../../src/audio/AudioEngine';

/** Every sound that was started, in order, so a test can let it finish. */
let sources: FakeSource[] = [];

class FakeSource {
  onended: (() => void) | null = null;
  buffer: unknown = null;
  playbackRate = { value: 1 };
  stopped = false;
  from = 0;
  connect = <T>(to: T): T => to;
  start = (_when = 0, from = 0): void => {
    this.from = from;
    sources.push(this);
  };
  stop = (): void => {
    this.stopped = true;
    this.onended?.();
  };
}

const fakeGain = (): object => ({
  gain: { value: 0, setTargetAtTime: vi.fn() },
  connect: <T>(to: T): T => to,
});

const settle = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 0));

describe('speaking', () => {
  let audio: AudioEngine;

  beforeEach(() => {
    sources = [];
    vi.stubGlobal('localStorage', { getItem: () => null, setItem: vi.fn() });
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, arrayBuffer: () => Promise.resolve(new ArrayBuffer(0)) })));
    vi.stubGlobal(
      'AudioContext',
      class {
        state = 'running';
        currentTime = 0;
        destination = {};
        suspend = async (): Promise<void> => { this.state = 'suspended'; };
        resume = async (): Promise<void> => { this.state = 'running'; };
        createGain = fakeGain;
        createBufferSource = (): FakeSource => new FakeSource();
        decodeAudioData = (): Promise<object> => Promise.resolve({ duration: 2 });
      },
    );
    audio = new AudioEngine();
    audio.unlock();
  });

  afterEach(() => vi.unstubAllGlobals());

  it('decodes the first animal in advance but stays silent until a gesture', async () => {
    const direct = new AudioEngine();
    direct.warm();
    direct.preload(['cat']);
    await settle();
    expect(direct.ready).toBe(false);
    expect(sources).toHaveLength(0);
    expect(fetch).toHaveBeenCalledTimes(1);
    direct.unlock();
    await direct.effect('cat');
    expect(direct.ready).toBe(true);
    expect(sources).toHaveLength(1);
    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it('waits for the title to finish before anything else is read', async () => {
    void audio.speak('title');
    let quiet = false;
    void audio.untilQuiet().then(() => (quiet = true));
    await settle();
    expect(quiet).toBe(false);
    sources[0]!.onended!();
    await settle();
    expect(quiet).toBe(true);
    expect(sources[0]!.stopped).toBe(false);
  });

  it('keeps waiting when something else is said first', async () => {
    void audio.speak('title');
    await settle();
    let quiet = false;
    void audio.untilQuiet().then(() => (quiet = true));
    void audio.speak('name');
    await settle();
    expect(quiet).toBe(false);
    sources[1]!.onended!();
    await settle();
    expect(quiet).toBe(true);
  });

  it('is quiet at once when nothing is being said', async () => {
    await expect(audio.untilQuiet()).resolves.toBeUndefined();
  });

  it('can carry on from the middle of a clip', async () => {
    void audio.speak('page', 0, 1.25);
    await settle();
    expect(sources[0]!.from).toBe(1.25);
  });

  it('cuts a sound off when only the beginning is wanted', async () => {
    const engine = new AudioEngine();
    engine.unlock();
    await engine.effect('steps', { length: 0.2 });
    await engine.effect('steps');
    expect(sources.map((source) => source.stopped)).toEqual([true, false]);
  });
});
