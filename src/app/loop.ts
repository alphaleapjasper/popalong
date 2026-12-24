import { BRISK } from '../core/tempo';

/** A picture may be this much early, as a share of the gap. Screens only show new ones at moments of their own choosing. */
const EARLY = 0.78;

/** Draws one picture after another, no more often than it is asked to. When none is due, it does nothing whatsoever. */
export class Loop {
  private request = 0;
  private timer = 0;
  private last: number | null = null;
  private gap = 0;
  private stopped = true;

  /** `draw` gets the seconds since the last picture, or 0 if there was none just before. It returns the seconds until the next one is due, or null for none. */
  constructor(private readonly draw: (took: number) => number | null) {}

  start(): void {
    this.stopped = false;
    this.wake();
  }

  /** For taking over by hand. */
  stop(): void {
    this.stopped = true;
    this.last = null;
    window.clearTimeout(this.timer);
    window.cancelAnimationFrame(this.request);
    this.timer = this.request = 0;
  }

  /** Something has changed, so the next picture is due now. */
  wake(): void {
    if (this.stopped) return;
    this.gap = Math.min(this.gap, BRISK);
    window.clearTimeout(this.timer);
    this.timer = 0;
    this.ask();
  }

  private ask(): void {
    this.request ||= window.requestAnimationFrame((now) => this.frame(now));
  }

  private frame(now: number): void {
    this.request = 0;
    const took = this.last === null ? 0 : Math.max(0, now - this.last) / 1000;
    if (this.last !== null && took < this.gap * EARLY) return this.ask();
    this.last = now;
    // Anything that wakes the loop while it is drawing gets the next picture.
    const next = this.draw(took);
    if (this.stopped || this.request) return;
    if (next === null) {
      this.last = null;
      return;
    }
    this.gap = next;
    // While there is time to kill, the browser may sleep too, instead of asking for a picture at every flicker of the screen.
    const wait = next > BRISK ? next * EARLY * 1000 - (performance.now() - now) : 0;
    if (wait > 1) this.timer = window.setTimeout(() => ((this.timer = 0), this.ask()), wait);
    else this.ask();
  }
}
