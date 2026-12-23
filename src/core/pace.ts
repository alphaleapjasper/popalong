/** How much finery the device can manage. 0 is everything, and each step down leaves something out. */
export type Finery = 0 | 1 | 2 | 3;

export const PLAINEST: Finery = 3;
/** Frames slower than this, in seconds, look jerky. Phones that are saving their battery draw 30 a second on purpose, which must not count. */
const TOO_SLOW = 1 / 25;
/** Frames this quick leave room to spare. */
const EASY = 1 / 50;
const FRAMES_TO_JUDGE = 40;
/** After stepping down this many times, stop trying to go back up. */
const LEARNS_AFTER = 2;

/** Watches how long frames take, and settles on the best look the device can keep up with. */
export class Pace {
  private spent = 0;
  private frames = 0;
  private easyRuns = 0;
  private stepsDown = 0;

  constructor(private current: Finery = 0) {}

  get finery(): Finery {
    return this.current;
  }

  /** Returns true when the finery has just changed. */
  note(seconds: number): boolean {
    // A tab that was in the background says nothing about the device.
    if (seconds <= 0 || seconds > 0.6) return false;
    this.spent += seconds;
    this.frames += 1;
    if (this.frames < FRAMES_TO_JUDGE) return false;
    const usual = this.spent / this.frames;
    this.forget();
    if (usual > TOO_SLOW) return this.stepDown();
    this.easyRuns = usual < EASY ? this.easyRuns + 1 : 0;
    if (this.easyRuns < 6 || this.current === 0 || this.stepsDown >= LEARNS_AFTER) return false;
    this.easyRuns = 0;
    this.current = (this.current - 1) as Finery;
    return true;
  }

  /** Start judging afresh, for example after something that was bound to be slow. */
  forget(): void {
    this.spent = 0;
    this.frames = 0;
  }

  private stepDown(): boolean {
    this.easyRuns = 0;
    if (this.current === PLAINEST) return false;
    this.current = (this.current + 1) as Finery;
    this.stepsDown += 1;
    return true;
  }
}
