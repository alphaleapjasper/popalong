import { clamp } from '../core/spring';

interface Speck {
  /** In shares of the photograph. */
  x: number;
  y: number;
  /** From 0, far away, to 1, right in front of the lens. */
  readonly near: number;
  readonly phase: number;
  readonly isBubble: boolean;
  vx: number;
  vy: number;
}

/** Specks in a page, and how many of them are bubbles on their way up. */
const [SPECKS, BUBBLES] = [46, 9];
/** How far around a finger the water moves, in shares of the width of the photograph. */
const REACH = 0.11;

/** One soft dot, and one bubble with a bright rim, drawn once. */
function stamp(isBubble: boolean): HTMLCanvasElement {
  const size = 48;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const paper = canvas.getContext('2d');
  if (!paper) return canvas;
  const [c, r] = [size / 2, size / 2 - 1];
  const glow = isBubble ? paper.createRadialGradient(c, c, r * 0.55, c, c, r) : paper.createRadialGradient(c, c, 0, c, c, r);
  if (isBubble) {
    glow.addColorStop(0, 'rgb(220 245 255 / 6%)');
    glow.addColorStop(0.75, 'rgb(225 247 255 / 55%)');
    glow.addColorStop(0.9, 'rgb(255 255 255 / 75%)');
  } else {
    glow.addColorStop(0, 'rgb(235 250 255 / 90%)');
    glow.addColorStop(0.35, 'rgb(225 246 255 / 40%)');
  }
  glow.addColorStop(1, 'rgb(255 255 255 / 0%)');
  paper.fillStyle = glow;
  paper.fillRect(0, 0, size, size);
  if (isBubble) {
    paper.fillStyle = 'rgb(255 255 255 / 90%)';
    paper.beginPath();
    paper.arc(c * 0.68, c * 0.62, r * 0.13, 0, Math.PI * 2);
    paper.fill();
  }
  return canvas;
}

/** What drifts in real sea water. It is drawn live, floats at its own depth, and makes way for a finger. */
export class SeaDust {
  readonly canvas = document.createElement('canvas');
  private readonly paper = this.canvas.getContext('2d');
  private readonly dot = stamp(false);
  private readonly bubble = stamp(true);
  private readonly specks: Speck[];
  /** Where the water was stirred, and for how many seconds it still is. */
  private finger: { readonly x: number; readonly y: number; left: number } | null = null;
  private shape = { width: 1, height: 1 };

  /** `surface` is how far down the water begins, in shares of the photograph. */
  constructor(private readonly surface: number) {
    this.canvas.className = 'sea-dust';
    this.specks = Array.from({ length: SPECKS }, (_, i) => this.speck(i < BUBBLES, surface + 0.05 + Math.random() * (0.95 - surface)));
  }

  private speck(isBubble: boolean, y: number): Speck {
    return { x: Math.random(), y, near: Math.random() ** 2.2, phase: Math.random() * 6.28, isBubble, vx: 0, vy: 0 };
  }

  resize(width: number, height: number): void {
    this.shape = { width, height };
    // Soft specks need no more pixels than this.
    this.canvas.width = Math.round(Math.min(1600, width));
    this.canvas.height = Math.round((this.canvas.width * height) / width);
  }

  /** Somebody touches the water, in shares of the photograph. */
  stir(x: number, y: number): void {
    this.finger = { x, y, left: 0.45 };
  }

  update(dt: number, time: number): void {
    const { paper, canvas, shape, finger, surface } = this;
    if (!paper) return;
    paper.clearRect(0, 0, canvas.width, canvas.height);
    const tall = shape.height / shape.width;
    if (finger && (finger.left -= dt) <= 0) this.finger = null;
    for (const speck of this.specks) {
      const { near, phase, isBubble } = speck;
      if (finger) {
        const [dx, dy] = [speck.x - finger.x, (speck.y - finger.y) * tall];
        const push = clamp(1 - Math.hypot(dx, dy) / REACH) ** 2 * dt * 0.9;
        speck.vx += Math.sign(dx || 1) * push;
        speck.vy += Math.sign(dy || 1) * push;
      }
      const calm = Math.exp(-2.4 * dt);
      speck.vx *= calm;
      speck.vy *= calm;
      const drift = 0.003 + near * 0.007;
      speck.x += (speck.vx + drift * Math.sin(time * 0.31 + phase)) * dt * (isBubble ? 2 : 1);
      speck.y += (speck.vy + (isBubble ? -(0.035 + near * 0.05) : drift * Math.cos(time * 0.23 + phase * 2))) * dt;
      // A bubble that has reached the surface is gone, and another one leaves the reef.
      if (speck.y < surface + 0.015) Object.assign(speck, { x: Math.random(), y: isBubble ? 0.86 + Math.random() * 0.12 : 1 });
      const depth = clamp((speck.y - surface) / 0.07) * clamp((1.02 - speck.y) / 0.06);
      const size = canvas.width * (isBubble ? 0.0026 + near * 0.0034 : 0.0016 + near * 0.0052);
      paper.globalAlpha = depth * (isBubble ? 0.55 : 0.2 + 0.34 * (1 - near)) * (0.8 + 0.2 * Math.sin(time * 0.9 + phase));
      paper.drawImage(isBubble ? this.bubble : this.dot, speck.x * canvas.width - size, speck.y * canvas.height - size, size * 2, size * 2);
    }
  }
}
