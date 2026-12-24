import { describe, expect, it } from 'vitest';
import { Pace, PLAINEST, type Effort } from '../../src/core/pace';

const run = (pace: Pace, seconds: number, frames: number): void => {
  for (let i = 0; i < frames; i += 1) pace.note(seconds);
};

const weigh = (pace: Pace, effort: Effort, times: number): void => {
  for (let i = 0; i < times; i += 1) pace.weigh(effort);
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

describe('keeping cool', () => {
  it('takes something away when the chip works too hard, however smooth it looks', () => {
    const pace = new Pace(0);
    for (let i = 0; i < 12; i += 1) {
      pace.weigh('hard');
      run(pace, 1 / 30, 4);
    }
    expect(pace.finery).toBe(1);
  });

  it('never makes a smooth picture plainer than it has to be', () => {
    const pace = new Pace(0);
    weigh(pace, 'hard', 500);
    expect(pace.finery).toBe(2);
  });

  it('leaves things alone when the work is neither hard nor easy', () => {
    const pace = new Pace(1);
    weigh(pace, 'fair', 500);
    expect(pace.finery).toBe(1);
  });

  it('is not put out by a few hard pictures', () => {
    const pace = new Pace(1);
    for (let i = 0; i < 100; i += 1) pace.weigh(i % 3 ? 'fair' : 'hard');
    expect(pace.finery).toBe(1);
  });

  it('puts something back when there is plenty to spare', () => {
    const pace = new Pace(1);
    weigh(pace, 'easy', 100);
    expect(pace.finery).toBe(0);
  });

  it('does not keep changing its mind', () => {
    const pace = new Pace(0);
    weigh(pace, 'hard', 24);
    const settled = pace.finery;
    weigh(pace, 'easy', 3000);
    expect(pace.finery).toBe(settled);
  });
});
