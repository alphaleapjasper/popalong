/** How much finery the device can manage. 0 is everything, and each step down leaves something out. */
export type Finery = 0 | 1 | 2 | 3;
/** How hard the graphics chip had to work on a picture. */
export type Effort = 'easy' | 'fair' | 'hard';

export const PLAINEST: Finery = 3;
/** Frames slower than this, in seconds, look jerky. Most of the time 30 a second are drawn on purpose, which must not count. */
const TOO_SLOW = 1 / 25;
const FRAMES_TO_JUDGE = 40;
/** How many pictures are timed before deciding whether the chip works too hard, and how many of them have to agree. */
const EFFORTS_TO_JUDGE = 12;
const AGREED = 9;
/** Hard work alone never takes away more than this. Only a picture that cannot keep up does. */
const PLAIN_ENOUGH: Finery = 2;
/** So many easy verdicts in a row before anything is put back. */
const EASY_RUNS = 4;
/** After stepping down this many times, stop trying to go back up. */
const LEARNS_AFTER = 2;

/** Settles on the best look the device can draw without getting jerky, or hot. */
export class Pace {
  private spent = 0;
  private frames = 0;
  private efforts: Effort[] = [];
  private easyRuns = 0;
  private stepsDown = 0;

  constructor(private current: Finery = 0) {}

  get finery(): Finery {
    return this.current;
  }

  /** Takes in how long the last frame lasted. Returns true when the finery has just changed. */
  note(seconds: number): boolean {
    // A tab that was in the background says nothing about the device.
    if (seconds <= 0 || seconds > 0.6) return false;
    this.spent += seconds;
    this.frames += 1;
    if (this.frames < FRAMES_TO_JUDGE) return false;
    const usual = this.spent / this.frames;
    this.spent = this.frames = 0;
    return usual > TOO_SLOW && this.stepDown(PLAINEST);
  }

  /** Takes in how hard a picture was to draw. A laptop can be perfectly smooth and still run hot. Returns true when the finery has just changed. */
  weigh(effort: Effort): boolean {
    this.efforts.push(effort);
    if (this.efforts.length < EFFORTS_TO_JUDGE) return false;
    const share = (kind: Effort): number => this.efforts.filter((e) => e === kind).length;
    const [hard, easy] = [share('hard'), share('easy')];
    this.efforts = [];
    if (hard >= AGREED) return this.stepDown(PLAIN_ENOUGH);
    this.easyRuns = easy >= AGREED ? this.easyRuns + 1 : 0;
    if (this.easyRuns < EASY_RUNS || this.current === 0 || this.stepsDown >= LEARNS_AFTER) return false;
    this.easyRuns = 0;
    this.current = (this.current - 1) as Finery;
    return true;
  }

  /** Start judging afresh, for example after something that was bound to be slow. */
  forget(): void {
    this.spent = 0;
    this.frames = 0;
    this.efforts = [];
  }

  private stepDown(lowest: Finery): boolean {
    this.easyRuns = 0;
    if (this.current >= lowest) return false;
    this.current = (this.current + 1) as Finery;
    this.stepsDown += 1;
    this.forget();
    return true;
  }
}
