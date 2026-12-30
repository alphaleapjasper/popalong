import { describe, expect, it } from 'vitest';
import { BRISK, STEADY, Tempo, type Goings } from '../../src/core/tempo';

const IDLE: Goings = { busy: false, quick: false, patience: 20 };

/** Lets time pass as the app does: each picture is as late as the one before it asked for. Returns the gaps between them. */
function pass(tempo: Tempo, seconds: number, goings: Partial<Goings> = {}): number[] {
  const gaps: number[] = [];
  let dt = BRISK;
  for (let t = 0; t < seconds; t += dt) {
    const next = tempo.next(dt, { ...IDLE, ...goings });
    if (next === null) return gaps;
    gaps.push(next);
    dt = next;
  }
  return gaps;
}

describe('when the next picture is due', () => {
  it('draws half as often once nothing is moving fast', () => {
    const tempo = new Tempo();
    const gaps = pass(tempo, 5);
    expect(gaps[0]).toBe(BRISK);
    expect(gaps.at(-1)).toBe(STEADY);
  });

  it('draws briskly for as long as something is moving fast', () => {
    const tempo = new Tempo();
    expect(new Set(pass(tempo, 10, { quick: true }))).toEqual(new Set([BRISK]));
  });

  it('stops drawing altogether when nobody has touched anything for a while', () => {
    const tempo = new Tempo();
    const pictures = pass(tempo, 3600).length;
    expect(tempo.resting).toBe(true);
    expect(tempo.pulse).toBe(0);
    // An hour, but only the first 22 seconds of it were drawn.
    expect(pictures).toBeLessThan(22 / STEADY + 60);
  });

  it('comes to a standstill gently', () => {
    const tempo = new Tempo();
    pass(tempo, 20.2);
    let last = tempo.pulse;
    for (let i = 0; i < 100 && !tempo.resting; i += 1) {
      tempo.next(STEADY, IDLE);
      expect(tempo.pulse).toBeLessThanOrEqual(last);
      expect(last - tempo.pulse).toBeLessThan(0.05);
      last = tempo.pulse;
    }
    expect(last).toBe(0);
  });

  it('sees a story through to its end, and a little longer', () => {
    const tempo = new Tempo();
    pass(tempo, 40, { busy: true });
    expect(tempo.pulse).toBe(1);
    pass(tempo, 3);
    expect(tempo.pulse).toBe(1);
    pass(tempo, 4);
    expect(tempo.resting).toBe(true);
  });

  it('does not wait for ever for something that never ends', () => {
    const tempo = new Tempo();
    pass(tempo, 100, { busy: true });
    expect(tempo.resting).toBe(true);
  });

  it('keeps a foreground film moving at the gentle rate and rests when it loses focus', () => {
    const tempo = new Tempo();
    expect(pass(tempo, 120, { watching: true }).at(-1)).toBe(STEADY);
    expect(tempo.resting).toBe(false);
    pass(tempo, 25);
    expect(tempo.resting).toBe(true);
  });

  it('gets going again at a touch', () => {
    const tempo = new Tempo();
    pass(tempo, 100);
    tempo.touch(true);
    expect(tempo.next(BRISK, IDLE)).toBe(BRISK);
    pass(tempo, 0.4);
    expect(tempo.pulse).toBe(1);
  });

  it('is in no hurry when only the mouse has moved', () => {
    const tempo = new Tempo();
    pass(tempo, 100);
    tempo.touch(false);
    expect(tempo.next(BRISK, IDLE)).toBe(STEADY);
  });

  it('begins nothing new shortly before coming to rest', () => {
    const tempo = new Tempo();
    pass(tempo, 15);
    expect(tempo.drowsy).toBe(false);
    pass(tempo, 3);
    expect(tempo.drowsy).toBe(true);
    tempo.touch(false);
    expect(tempo.drowsy).toBe(false);
  });
});
