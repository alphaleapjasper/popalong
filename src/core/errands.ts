export interface Errand {
  readonly run: () => Promise<unknown>;
  /** How far down the list this is right now. The lowest goes first, and Infinity means not yet. */
  readonly rank: () => number;
}

/** Jobs that can wait, done a few at a time while nothing more important is going on. */
export class Errands {
  private waiting: readonly Errand[] = [];
  private running = 0;
  private paused = false;

  constructor(private readonly atOnce: number) {}

  /** Whether anything wanted right now is still on its way. */
  get busy(): boolean {
    return this.running > 0 || this.mostWanted() !== undefined;
  }

  add(errands: readonly Errand[]): void {
    this.waiting = [...this.waiting, ...errands];
    this.nudge();
  }

  /** Looks again at what is wanted, for when that has changed. */
  nudge(): void {
    while (!this.paused && this.running < this.atOnce) {
      const next = this.mostWanted();
      if (!next) return;
      this.waiting = this.waiting.filter((errand) => errand !== next);
      this.running += 1;
      const done = (): void => {
        this.running -= 1;
        this.nudge();
      };
      next.run().then(done, done);
    }
  }

  /** Anything already started is allowed to finish. */
  pause(): void {
    this.paused = true;
  }

  resume(): void {
    this.paused = false;
    this.nudge();
  }

  clear(): void {
    this.waiting = [];
  }

  private mostWanted(): Errand | undefined {
    const ranked = this.waiting.map((errand) => ({ errand, rank: errand.rank() }));
    const best = ranked.reduce((a, b) => (b.rank < a.rank ? b : a), { errand: undefined as Errand | undefined, rank: Infinity });
    return best.errand;
  }
}
