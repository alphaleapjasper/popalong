/** Seconds between pictures while something is following a finger or flying past. */
export const BRISK = 1 / 60;
/** Seconds between pictures while everybody is only breathing and looking about. */
export const STEADY = 1 / 30;
/** Seconds it takes for everything to come to a standstill, and to get going again. */
const SETTLING = 1.4;
const STIRRING = 0.22;
/** Whatever the reader sets off is drawn briskly for this long. */
const LINGER = 0.9;
/** After something has finished, everybody stays up for at least this long. */
const GRACE = 4;
/** Nothing keeps the picture moving for longer than this if nobody is there. A download could be stuck, for instance. */
const LIMIT = 90;
/** Nothing new is begun this shortly before coming to rest. */
const DROWSY = 3;

/** What is happening on the screen. */
export interface Goings {
  /** The foreground page has a continuous performance, even between touches. */
  readonly watching?: boolean;
  /** Something is going on that has to be seen through to its end. */
  readonly busy: boolean;
  /** Something is moving fast. */
  readonly quick: boolean;
  /** Seconds after the reader last did something before everything comes to rest. */
  readonly patience: number;
}

/**
 * Decides when the next picture is due. Each one costs power, and a laptop that draws as fast as it can gets hot. So
 * nothing is drawn more often than it has to be, and once nobody has touched the book for a while, nothing is drawn at all.
 */
export class Tempo {
  private sinceTouch = 0;
  private sinceBusy = 0;
  private hurry = LINGER;
  private speed = 1;
  private patience = Infinity;

  /** How fast time passes in the picture: 1 as usual, 0 standing still. */
  get pulse(): number {
    return this.speed * this.speed * (3 - 2 * this.speed);
  }

  get resting(): boolean {
    return this.speed === 0;
  }

  /** Everything is about to come to rest, or has done so already. */
  get drowsy(): boolean {
    return this.sinceTouch > this.patience - DROWSY;
  }

  /** The reader did something. `quick` if it could set something off. */
  touch(quick: boolean): void {
    this.sinceTouch = 0;
    if (quick) this.hurry = LINGER;
  }

  /** Lets `dt` seconds go by. Returns how many seconds later the next picture is due, or null if this is the last one. */
  next(dt: number, { busy, quick, patience, watching }: Goings): number | null {
    this.patience = patience;
    this.sinceTouch = watching ? 0 : this.sinceTouch + dt;
    this.sinceBusy = busy ? 0 : this.sinceBusy + dt;
    this.hurry = quick ? LINGER : Math.max(0, this.hurry - dt);
    const isQuiet = (this.sinceTouch > patience && this.sinceBusy > Math.min(GRACE, patience)) || this.sinceTouch > LIMIT;
    this.speed = isQuiet ? Math.max(0, this.speed - dt / SETTLING) : Math.min(1, this.speed + dt / STIRRING);
    if (this.resting) return null;
    return this.hurry > 0 ? BRISK : STEADY;
  }
}
