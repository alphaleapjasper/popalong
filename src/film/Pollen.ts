import { clamp } from '../core/spring';

type Spot = Readonly<Record<'x' | 'y', number>>;

/** One mote of pollen. Places and speeds are in shares of the photograph. */
export interface Mote extends Spot {
  readonly vx: number;
  readonly vy: number;
  /** From 0, far away, to 1, right in front of the lens. */
  readonly near: number;
  readonly phase: number;
  /** Seconds until it is gone. Most of them never are. */
  readonly left?: number;
}

export interface Air {
  readonly time: number;
  /** How high the photograph is for its width. */
  readonly tall: number;
  readonly finger: Spot | null;
}

const MOTES = 42;
const CLOUD = 14;
/** How long a cloud can be seen, in seconds, and for how long a finger stirs the air. */
const [LINGERS, STIRS] = [3.4, 0.5];
/** How far around a finger the air moves, in shares of the width of the photograph. */
const REACH = 0.13;
/** So far outside the picture nobody sees one come or go. */
const EDGE = 0.02;

const around = (place: number): number => (place > 1 + EDGE ? place - 1 - 2 * EDGE : place < -EDGE ? place + 1 + 2 * EDGE : place);

/** Where a mote is a moment later, or null if it is gone. */
export function blown(mote: Mote, dt: number, { time, tall, finger }: Air): Mote | null {
  const left = mote.left === undefined ? undefined : mote.left - dt;
  if (left !== undefined && left <= 0) return null;
  const calm = Math.exp(-1.9 * dt);
  let [vx, vy] = [mote.vx * calm, mote.vy * calm];
  if (finger) {
    const [dx, dy] = [mote.x - finger.x, (mote.y - finger.y) * tall];
    const distance = Math.hypot(dx, dy);
    const push = (clamp(1 - distance / REACH) ** 2 * dt * 0.75) / (distance || 1);
    // Away from the finger, and round it.
    vx += (dx - dy * 0.8) * push;
    vy += ((dy + dx * 0.8) * push) / tall;
  }
  const drift = 0.004 + mote.near * 0.009;
  return {
    ...mote,
    vx, vy,
    x: around(mote.x + (vx + drift * (0.35 + Math.sin(time * 0.27 + mote.phase))) * dt),
    y: around(mote.y + (vy + drift * (Math.cos(time * 0.21 + mote.phase * 2) - 0.25)) * dt),
    ...(left === undefined ? {} : { left }),
  };
}

/** A little cloud that rises where somebody touches the garden. */
export const puff = ({ x, y }: Spot, count: number = CLOUD, chance: () => number = Math.random): Mote[] =>
  Array.from({ length: count }, (_, i) => {
    const angle = (i / count) * Math.PI * 2 + chance();
    const speed = 0.02 + chance() * 0.07;
    return { x: x + Math.cos(angle) * 0.008, y: y + Math.sin(angle) * 0.012, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed - 0.05, near: 0.15 + chance() * 0.6, phase: angle, left: LINGERS * (0.55 + 0.45 * chance()) };
  });

/** A soft golden dot, drawn once. */
function stamp(): HTMLCanvasElement {
  const size = 40;
  const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size });
  const paper = canvas.getContext('2d');
  if (!paper) return canvas;
  const glow = paper.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  glow.addColorStop(0, 'rgb(255 248 220 / 95%)');
  glow.addColorStop(0.36, 'rgb(255 236 176 / 62%)');
  glow.addColorStop(1, 'rgb(255 226 150 / 0%)');
  paper.fillStyle = glow;
  paper.fillRect(0, 0, size, size);
  return canvas;
}

/** Pollen in the sunlight of a garden. It is drawn live and takes no space, and it swirls round a finger. */
export class Pollen {
  readonly canvas = document.createElement('canvas');
  private readonly paper = this.canvas.getContext('2d');
  private readonly dot = stamp();
  private motes: readonly Mote[] = Array.from({ length: MOTES }, () => ({ x: Math.random(), y: Math.random(), vx: 0, vy: 0, near: Math.random() ** 2, phase: Math.random() * 6.28 }));
  private finger: (Spot & { readonly left: number }) | null = null;
  private tall = 9 / 16;

  constructor() {
    this.canvas.className = 'sea-dust';
  }

  resize(width: number, height: number): void {
    this.tall = height / width;
    // Soft motes need no more pixels than this.
    this.canvas.width = Math.round(Math.min(1600, width));
    this.canvas.height = Math.round(this.canvas.width * this.tall);
  }

  /** Somebody touches the garden, in shares of the photograph. */
  stir(x: number, y: number): void {
    this.finger = { x, y, left: STIRS };
    // However often somebody taps, there is never a sandstorm.
    if (this.motes.length <= MOTES + CLOUD * 2) this.motes = [...this.motes, ...puff({ x, y })];
  }

  update(dt: number, time: number): void {
    const { finger, tall } = this;
    this.motes = this.motes.flatMap((mote) => blown(mote, dt, { time, tall, finger }) ?? []);
    this.finger = finger && finger.left > dt ? { ...finger, left: finger.left - dt } : null;
    this.paint(time);
  }

  private paint(time: number): void {
    const { paper, canvas: { width, height }, dot, motes } = this;
    if (!paper) return;
    paper.clearRect(0, 0, width, height);
    for (const { x, y, near, phase, left = LINGERS } of motes) {
      // They fade towards the edges, where a much taller photograph goes on.
      const seen = clamp(y / 0.08) * clamp((1 - y) / 0.08) * clamp(left / 1.2);
      // Those right in front of the lens are large and faint, those further away small and bright.
      const size = width * (0.0036 + near * 0.0105);
      paper.globalAlpha = seen * (1 - 0.6 * near) * (0.62 + 0.38 * Math.sin(time * 0.8 + phase * 3));
      paper.drawImage(dot, x * width - size, y * height - size, size * 2, size * 2);
    }
  }
}
