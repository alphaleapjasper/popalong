import { Euler, Quaternion, type Bone } from 'three';
import { clamp, ease } from '../core/spring';
import { effort, flapAt, linkAt, riseAt, ROUND, squeezeAt, strokeOf, type Stroke } from '../core/strokes';

const { cos, sin } = Math;
const euler = new Euler();
const turn = new Quaternion();

/** Moves an animal through the water by its own strength. */
export class Swimmer {
  private round = Math.random();
  /** Body lengths a second. */
  private pace = 0;
  private turning = 0;
  private wasFacing: number | null = null;
  private readonly links: readonly string[];

  static for(named: ReadonlyMap<string, { readonly bone: Bone }>, name: unknown, turns: (name: string, by: Quaternion) => void): Swimmer | null {
    const stroke = strokeOf(name);
    return stroke ? new Swimmer(named, stroke, name === 'plesiosaur', turns) : null;
  }

  private constructor(private readonly named: ReadonlyMap<string, { readonly bone: Bone }>, private readonly stroke: Stroke, private readonly hasFour: boolean, private readonly turns: (name: string, by: Quaternion) => void) {
    this.links = Array.from({ length: 8 }, (_, i) => `tail${i + 1}`).filter((link) => named.has(link));
  }

  update(dt: number, pace: number, facing: number | null): void {
    this.pace = ease(this.pace, pace, 3.5, dt);
    if (facing !== null && this.wasFacing !== null && dt > 0) this.turning = ease(this.turning, Math.atan2(sin(facing - this.wasFacing), cos(facing - this.wasFacing)) / dt, 6, dt);
    this.wasFacing = facing;
    this.round += (this.stroke.idle + this.stroke.quick * Math.min(2.4, this.pace)) * dt;
  }

  private bend(name: string, x: number, y: number, z: number): void {
    this.turns(name, turn.setFromEuler(euler.set(x, y, z)));
  }

  apply(t: number, alive: number): void {
    const { stroke, round, links, named } = this;
    const hard = effort(this.pace);
    const much = (stroke.small + (stroke.large - stroke.small) * hard) * alive;
    const into = clamp(this.turning * 0.16, -0.5, 0.5);
    const body = named.get('body')?.bone;
    if (!body) return;
    const a = ROUND * round;
    const both = (run: (side: 'L' | 'R', sign: 1 | -1) => void): void => {
      run('L', 1);
      run('R', -1);
    };
    switch (stroke.kind) {
      case 'tail':
        links.forEach((link, i) => this.bend(link, 0, linkAt(round, i, links.length, much * 1.5) + into / links.length, 0));
        // The head gives way to the other side, a little.
        this.bend('body', 0, -0.16 * much * sin(a + 0.5), 0.05 * much * sin(a));
        this.bend('head', 0, 0.1 * much * sin(a + 0.9) - into * 0.3, 0);
        break;
      case 'fluke':
        links.forEach((link, i) => this.bend(link, linkAt(round, i, links.length, much * 1.35), into / links.length, 0));
        this.bend('body', -0.11 * much * sin(a + 0.6), 0, 0);
        body.position.y += 0.05 * much * sin(a + 0.2);
        this.bend('head', 0.09 * much * sin(a + 1.1), -into * 0.2, 0);
        both((side, sign) => this.bend(`arm${side}`, 0.05 * sin(a * 0.5), 0, sign * (0.06 * sin(a * 0.5 + 0.4) - into * 0.3 * sign) * alive));
        break;
      case 'flippers': {
        const [flap, back] = [flapAt(round), flapAt(round + 0.5)];
        both((side, sign) => {
          // Leading edge down on the way down, and up on the way up: it pushes back both ways.
          this.bend(`arm${side}`, cos(a) * 0.5 * much, sign * cos(a) * 0.32 * much, sign * flap * much + into * 0.4);
          if (this.hasFour) this.bend(`leg${side}`, -sin(a) * 0.5 * much, sign * -sin(a) * 0.3 * much, sign * back * much * 0.9);
          else this.bend(`leg${side}`, 0.12 * sin(a - 1), sign * (0.1 * sin(a - 1) * much + into * 0.7), 0);
        });
        body.position.y -= cos(a) * 0.03 * much;
        this.bend('body', 0.06 * much * sin(a + 0.8), 0, -into * 0.35);
        this.bend('neck', -0.05 * much * sin(a + 0.8), into * 0.4, 0);
        links.forEach((link, i) => this.bend(link, 0, linkAt(round * 0.5, i, links.length, 0.24) + into * 0.4, 0));
        break;
      }
      case 'arms': {
        const jet = squeezeAt(round);
        const mantle = named.get('torso')?.bone;
        if (mantle) mantle.scale.set(mantle.scale.x * (1 - 0.07 * jet * alive), mantle.scale.y * (1 - 0.07 * jet * alive), mantle.scale.z * (1 + 0.04 * jet * alive));
        body.position.z += riseAt(round) * 0.03 * alive;
        links.forEach((link, i) => this.bend(link, linkAt(round * 0.6, i, links.length, much * 1.6) - 0.08 * jet, linkAt(round * 0.43 + 0.3, i, links.length, much * 1.4) + into / links.length, 0));
        break;
      }
      case 'bell': {
        const drawn = squeezeAt(round) * much;
        const bell = named.get('torso')?.bone;
        bell?.scale.set(bell.scale.x * (1 - 0.17 * drawn), bell.scale.y * (1 + 0.1 * drawn), bell.scale.z * (1 - 0.17 * drawn));
        body.position.y += riseAt(round) * 0.035 * much;
        this.bend('body', 0.07 * sin(t * 0.5) * alive, 0, 0.07 * sin(t * 0.37 + 1) * alive);
        for (let i = 0; named.has(`leg${i}`); i += 1) {
          // Its tentacles come after it, every one in its own time.
          const late = squeezeAt(round - 0.16 - (i % 3) * 0.05) * much;
          this.bend(`leg${i}`, 0.1 * sin(t * 0.9 + i * 1.7) * alive, 0, 0.1 * sin(t * 0.73 + i * 2.3) * alive);
          const { bone } = named.get(`leg${i}`) as { readonly bone: Bone };
          bone.scale.set(bone.scale.x * (1 - 0.14 * late), bone.scale.y * (1 + 0.1 * late), bone.scale.z * (1 - 0.14 * late));
        }
        break;
      }
      case 'fins':
        both((side, sign) => this.bend(`arm${side}`, 0.2 * cos(a) * much, sign * 0.7 * sin(a) * much, sign * 0.4 * sin(a + 0.8) * much));
        links.forEach((link, i) => this.bend(link, 0, linkAt(t * (0.7 + this.pace), i, links.length, 0.26 + 0.3 * hard) + into / links.length, 0));
        this.bend('body', 0.03 * sin(t * 1.1) * alive, 0, 0.05 * sin(t * 0.8) * alive);
        break;
      case 'curl':
        // It stands in the water, leans the way it goes, and curls and uncurls its tail.
        this.bend('body', 0.16 * hard + 0.05 * sin(a), 0, 0.05 * sin(a * 0.7 + 1) * alive);
        this.bend('head', 0.06 * sin(a + 0.8) * alive, 0, 0);
        links.forEach((link, i) => this.bend(link, linkAt(round, i, links.length, much * 1.5), 0, 0));
        break;
    }
  }
}
