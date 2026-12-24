import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Loop } from '../../src/app/loop';
import { BRISK, STEADY } from '../../src/core/tempo';

/** A screen that shows a new picture so many times a second, and counts how often it was asked to. */
class FakeScreen {
  asked = 0;
  private waiting = new Map<number, FrameRequestCallback>();
  private tickets = 0;

  constructor(private readonly rate: number) {
    vi.stubGlobal('window', {
      requestAnimationFrame: (run: FrameRequestCallback) => ((this.asked += 1), this.waiting.set((this.tickets += 1), run), this.tickets),
      cancelAnimationFrame: (ticket: number) => this.waiting.delete(ticket),
      setTimeout: (run: () => void, wait: number) => setTimeout(run, wait),
      clearTimeout: (timer: number) => clearTimeout(timer),
    });
  }

  run(seconds: number): void {
    for (let i = 0; i < seconds * this.rate; i += 1) {
      vi.advanceTimersByTime(1000 / this.rate);
      const due = [...this.waiting.values()];
      this.waiting.clear();
      for (const draw of due) draw(performance.now());
    }
  }
}

describe('drawing one picture after another', () => {
  beforeEach(() => vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'performance'] }));
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  for (const rate of [60, 90, 120, 144])
    it(`draws no more than it is asked to on a screen of ${rate} hertz`, () => {
      const screen = new FakeScreen(rate);
      let gap = BRISK;
      let pictures = 0;
      const loop = new Loop(() => ((pictures += 1), gap));
      loop.start();
      screen.run(2);
      expect(pictures / 2).toBeGreaterThan(43);
      expect(pictures / 2).toBeLessThan(75);
      gap = STEADY;
      screen.run(0.1);
      [pictures, screen.asked] = [0, 0];
      screen.run(2);
      expect(pictures / 2).toBeGreaterThan(28);
      expect(pictures / 2).toBeLessThan(38);
      // It does not keep the browser awake in between, either.
      expect(screen.asked).toBeLessThan(pictures + 3);
    });

  it('does nothing at all when no picture is due, until it is woken', () => {
    const screen = new FakeScreen(60);
    const times: number[] = [];
    let next: number | null = null;
    const loop = new Loop((took) => (times.push(took), next));
    loop.start();
    screen.run(60);
    expect(times).toEqual([0]);
    expect(screen.asked).toBe(1);
    next = BRISK;
    loop.wake();
    screen.run(0.05);
    // The minute in between does not count.
    expect(times[1]).toBe(0);
    expect(times[2]).toBeCloseTo(1 / 60, 3);
  });

  it('draws at once when it is woken between two slow pictures', () => {
    const screen = new FakeScreen(60);
    let pictures = 0;
    const loop = new Loop(() => ((pictures += 1), 1));
    loop.start();
    screen.run(0.1);
    expect(pictures).toBe(1);
    loop.wake();
    screen.run(0.02);
    expect(pictures).toBe(2);
  });

  it('stays stopped, even if somebody tries to wake it', () => {
    const screen = new FakeScreen(60);
    let pictures = 0;
    const loop = new Loop(() => ((pictures += 1), BRISK));
    loop.start();
    screen.run(0.1);
    loop.stop();
    pictures = 0;
    loop.wake();
    screen.run(1);
    expect(pictures).toBe(0);
  });
});
