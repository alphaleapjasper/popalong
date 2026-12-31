import type { ColourName } from '../data/types';

/** Coco's own pearl colour is nobody's in particular. */
export type Coat = ColourName | null;

/** Seconds that a colour needs from the nose to the tail. */
const SECONDS = 1.3;
/** How much faster it goes if the next one is waiting. */
const HURRY = 3.2;

/** Which colour Coco wears, and how far the new one has come. A real chameleon does not change all at once either. */
export class Wardrobe {
  private worn: Coat = null;
  private wanted: Coat = null;
  private waiting: Coat = null;
  private came = 1;
  private isFresh = false;

  get was(): Coat {
    return this.worn;
  }

  get will(): Coat {
    return this.wanted;
  }

  /** From 0, when nothing has changed yet, to 1. */
  get front(): number {
    return this.came;
  }

  /** `atOnce` is for readers who have asked for things to move as little as possible. */
  wear(coat: Coat, atOnce = false): void {
    if (atOnce) {
      this.waiting = null;
      // Somebody can ask twice before the first time has been painted.
      this.isFresh ||= this.wanted !== coat || this.came < 1;
      this.wanted = coat;
      this.came = 1;
      return;
    }
    // One colour after the other. Of all that are asked for in the meantime only the last one counts.
    if (this.came < 1) this.waiting = coat === this.wanted ? null : coat;
    else if (coat !== this.wanted) this.begin(coat);
  }

  private begin(coat: Coat): void {
    this.worn = this.wanted;
    this.wanted = coat;
    this.waiting = null;
    this.came = 0;
  }

  /** Whether there is something new to paint. */
  update(dt: number): boolean {
    if (this.came >= 1) {
      const { isFresh } = this;
      this.isFresh = false;
      return isFresh;
    }
    this.came = Math.min(1, this.came + (dt / SECONDS) * (this.waiting ? HURRY : 1));
    if (this.came >= 1 && this.waiting) this.begin(this.waiting);
    return true;
  }
}
