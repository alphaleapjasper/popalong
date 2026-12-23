import { describe, expect, it } from 'vitest';
import { Pace, PLAINEST } from '../../src/core/pace';

const run = (pace: Pace, seconds: number, frames: number): void => {
  for (let i = 0; i < frames; i += 1) pace.note(seconds);
};

describe('keeping up', () => {
  it('leaves a quick device with everything', () => {
    const pace = new Pace(0);
    run(pace, 1 / 60, 2000);
    expect(pace.finery).toBe(0);
  });

  it('is not fooled by a phone that saves its battery by drawing half as often', () => {
    const pace = new Pace(0);
    run(pace, 1 / 29, 4000);
    expect(pace.finery).toBe(0);
  });

  it('takes one thing away at a time until a slow device can cope', () => {
    const pace = new Pace(0);
    run(pace, 1 / 20, 40);
    expect(pace.finery).toBe(1);
    run(pace, 1 / 20, 400);
    expect(pace.finery).toBe(PLAINEST);
  });

  it('puts something back when there is plenty to spare', () => {
    const pace = new Pace(2);
    run(pace, 1 / 60, 400);
    expect(pace.finery).toBeLessThan(2);
  });

  it('does not keep changing its mind', () => {
    const pace = new Pace(0);
    run(pace, 1 / 20, 80);
    const settled = pace.finery;
    run(pace, 1 / 60, 3000);
    expect(pace.finery).toBe(settled);
  });

  it('ignores the pause when a tab was in the background', () => {
    const pace = new Pace(0);
    run(pace, 30, 500);
    expect(pace.finery).toBe(0);
  });

  it('can be told that something slow was only to be expected', () => {
    const pace = new Pace(0);
    run(pace, 1 / 20, 39);
    pace.forget();
    run(pace, 1 / 60, 39);
    expect(pace.finery).toBe(0);
  });
});
