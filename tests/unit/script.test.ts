import { describe, expect, it } from 'vitest';
import { after, all, always, curves, during, every, over, times, wait, type Script } from '../../src/core/script';

/** Runs a script at 50 frames a second and says how long it took. */
function run(script: Script, limit = 20): number {
  const dt = 0.02;
  let frames = 0;
  while (!script.next(dt).done) {
    frames += 1;
    if (frames * dt > limit) throw new Error('This never ends.');
  }
  return frames * dt;
}

describe('scripts', () => {
  it('waits for as long as it is told to', () => {
    expect(run(wait(1))).toBeCloseTo(1, 1);
  });

  it('draws every frame, and always finishes exactly at the end', () => {
    const seen: number[] = [];
    run(over(0.5, (t) => seen.push(t)));
    expect(seen.length).toBeGreaterThan(20);
    expect(seen.at(-1)).toBe(1);
    expect(seen).toEqual([...seen].sort((a, b) => a - b));
  });

  it('gets to the end however slow the frames are', () => {
    let last = 0;
    const script = over(0.3, (t) => (last = t));
    while (!script.next(5).done);
    expect(last).toBe(1);
  });

  it('plays things side by side until the longest is done', () => {
    let ended = 0;
    const note = function* (seconds: number): Script {
      yield* wait(seconds);
      ended += 1;
    };
    expect(run(all(note(0.2), note(0.6), note(0.4)))).toBeCloseTo(0.6, 1);
    expect(ended).toBe(3);
  });

  it('stops the others when the main thing is over', () => {
    let beats = 0;
    let frames = 0;
    expect(run(during(wait(1), every(0.25, () => (beats += 1)), always(() => (frames += 1))))).toBeCloseTo(1, 1);
    expect(beats).toBeGreaterThanOrEqual(4);
    expect(beats).toBeLessThanOrEqual(5);
    expect(frames).toBeGreaterThan(40);
  });

  it('starts late, and repeats', () => {
    const told: number[] = [];
    run(after(0.3, () => told.push(-1)));
    run(times(3, function* (i) {
      told.push(i);
      yield* wait(0.05);
    }));
    expect(told).toEqual([-1, 0, 1, 2]);
  });

  it('can be broken off in the middle', () => {
    let tidied = false;
    const script = (function* (): Script {
      try {
        yield* all(wait(5), wait(6));
      } finally {
        tidied = true;
      }
    })();
    script.next(0);
    script.next(0.1);
    script.return();
    expect(tidied).toBe(true);
    expect(script.next(0.1).done).toBe(true);
  });

  it('has curves that begin at the beginning and end at the end', () => {
    for (const curve of Object.values(curves)) {
      expect(curve(0)).toBeCloseTo(0, 6);
      expect(curve(1)).toBeCloseTo(1, 6);
    }
  });
});
