import type { Effort } from '../core/pace';

/** A picture that keeps the graphics chip busy for longer than this, in milliseconds, makes a laptop hot, however smooth it looks. */
const HARD = 12;
/** One that is done this soon leaves plenty to spare. */
const EASY = 4.5;
/** One picture in so many is timed. */
const EVERY = 4;

/** Finds out how hard the graphics chip has to work. It leaves a flag at the end of a picture, and looks a little later whether the chip has reached it. */
export class Strain {
  private pictures = 0;
  private waiting = false;

  constructor(private readonly gl: WebGL2RenderingContext, private readonly tell: (effort: Effort) => void) {}

  /** Call when a picture has just been handed over. */
  watch(): void {
    this.pictures += 1;
    if (this.waiting || this.pictures % EVERY) return;
    const { gl } = this;
    const flag = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!flag) return;
    gl.flush();
    this.waiting = true;
    const reached = (): boolean => gl.getSyncParameter(flag, gl.SYNC_STATUS) === gl.SIGNALED;
    const done = (effort: Effort | null): void => {
      this.waiting = false;
      gl.deleteSync(flag);
      if (effort && !gl.isContextLost()) this.tell(effort);
    };
    window.setTimeout(() => {
      if (reached()) return done('easy');
      window.setTimeout(() => done(reached() ? 'fair' : 'hard'), HARD - EASY);
    }, EASY);
  }
}
