import type { Icon } from './icons';

/**
 * Buttons, words and labels are painted on canvases instead of being styled with CSS. Dark modes and reading
 * extensions repaint a page's colours, and not always all of them, which can leave dark words on a dark label.
 * They leave pictures alone.
 */

export interface Tones {
  readonly face: string;
  readonly side: string;
}

export const INK = '#3a2636';
const CREAM: Tones = { face: '#fffaf0', side: '#e6cda2' };
const SHADOW = 'rgba(38, 18, 58, 0.32)';
/** Room round a button or a label for its side and its shadow, in pixels. */
export const SPILL = 26;
/** Thickness of a button or a label, in pixels. */
const THICK = 6;

const sharpness = (): number => Math.min(3, Math.max(1, window.devicePixelRatio || 1));

/** Wipes a canvas and makes it this big. Everything is then drawn in CSS pixels. */
function prepare(canvas: HTMLCanvasElement, width: number, height: number): CanvasRenderingContext2D | null {
  const scale = sharpness();
  const [w, h] = [Math.ceil(width * scale), Math.ceil(height * scale)];
  if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
  const pen = canvas.getContext('2d');
  pen?.setTransform(scale, 0, 0, scale, 0, 0);
  pen?.clearRect(0, 0, width, height);
  return pen;
}

function mix(a: string, b: string, amount: number): string {
  const parts = (hex: string): number[] => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const [from, to] = [parts(a), parts(b)];
  return `rgb(${from.map((v, i) => Math.round(v + ((to[i] ?? 0) - v) * amount)).join(', ')})`;
}

/** A thick slab of clay: shadow, side, face, and the light rolling over its edges. */
function slab(pen: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number, { face, side }: Tones, shine: number): void {
  const shape = (inset = 0, dy = 0): Path2D => {
    const path = new Path2D();
    path.roundRect(x + inset, y + inset + dy, w - inset * 2, h - inset * 2, Math.max(0, r - inset));
    return path;
  };
  pen.save();
  pen.shadowColor = SHADOW;
  pen.shadowBlur = 16 * sharpness();
  pen.shadowOffsetY = 9 * sharpness();
  pen.fillStyle = side;
  pen.fill(shape(0, THICK));
  pen.restore();
  const flank = pen.createLinearGradient(0, y + h * 0.5, 0, y + h + THICK);
  flank.addColorStop(0, side);
  flank.addColorStop(1, mix(side, '#5a2a30', 0.22));
  pen.fillStyle = flank;
  pen.fill(shape(0, THICK));
  const top = pen.createLinearGradient(0, y, 0, y + h);
  top.addColorStop(0, mix(face, '#ffffff', 0.55));
  top.addColorStop(0.45, face);
  top.addColorStop(1, mix(face, side, 0.42));
  pen.fillStyle = top;
  pen.fill(shape());
  // Light along the top edge, and shade where the face rolls away at the bottom.
  pen.save();
  pen.clip(shape());
  pen.lineWidth = shine;
  pen.filter = 'none';
  const rim = pen.createLinearGradient(0, y, 0, y + h);
  rim.addColorStop(0, 'rgba(255, 255, 255, 0.95)');
  rim.addColorStop(0.35, 'rgba(255, 255, 255, 0.15)');
  rim.addColorStop(0.7, 'rgba(255, 255, 255, 0)');
  pen.strokeStyle = rim;
  pen.stroke(shape(shine * 0.35));
  pen.restore();
}

export function paintButton(canvas: HTMLCanvasElement, size: number, tones: Tones, icon: Icon): void {
  const pen = prepare(canvas, size + SPILL * 2, size + SPILL * 2);
  if (!pen) return;
  slab(pen, SPILL, SPILL, size, size, size / 2, tones, size * 0.05);
  // A soft window of light on the shoulder.
  pen.save();
  pen.translate(SPILL + size * 0.34, SPILL + size * 0.2);
  pen.rotate(-0.5);
  const glint = pen.createRadialGradient(0, 0, 0, 0, 0, size * 0.2);
  glint.addColorStop(0, 'rgba(255, 255, 255, 0.9)');
  glint.addColorStop(1, 'rgba(255, 255, 255, 0)');
  pen.scale(1, 0.5);
  pen.fillStyle = glint;
  pen.fillRect(-size * 0.2, -size * 0.2, size * 0.4, size * 0.4);
  pen.restore();

  const scale = (size * 0.6) / 48;
  pen.translate(SPILL + size * 0.2, SPILL + size * 0.2);
  pen.scale(scale, scale);
  pen.lineCap = pen.lineJoin = 'round';
  for (const [colour, dy] of [['rgba(255, 255, 255, 0.55)', 1.8], [INK, 0]] as const) {
    pen.save();
    pen.translate(0, dy);
    pen.fillStyle = pen.strokeStyle = colour;
    if (icon.solid) pen.fill(new Path2D(icon.solid));
    if (icon.line) {
      pen.lineWidth = icon.solid ? 4.6 : 8.5;
      pen.stroke(new Path2D(icon.line));
    }
    pen.restore();
  }
}

export interface Word {
  readonly text: string;
  /** Its box, measured from the corner of the label. */
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

/** The label under the page. `lit` is the word being read, and `glow` how brightly it is lit, from 0 to 1. */
export function paintLabel(canvas: HTMLCanvasElement, width: number, height: number, font: string, words: readonly Word[], lit: number, glow: number, colour: string): void {
  const pen = prepare(canvas, width + SPILL * 2, height + SPILL * 2);
  if (!pen) return;
  pen.translate(SPILL, SPILL);
  slab(pen, 0, 0, width, height, Math.min(26, height * 0.36), CREAM, 5);
  pen.font = font;
  pen.textBaseline = 'alphabetic';
  pen.textAlign = 'center';
  const { fontBoundingBoxAscent: up, fontBoundingBoxDescent: down } = pen.measureText('Hg');
  words.forEach((word, i) => {
    const [x, y] = [word.x + word.width / 2, word.y + word.height / 2 + (up - down) / 2];
    pen.save();
    if (i === lit) {
      const grown = 1 + 0.07 * glow;
      pen.translate(x, word.y + word.height / 2);
      pen.scale(grown, grown);
      pen.translate(-x, -(word.y + word.height / 2));
      pen.globalAlpha = glow;
      pen.fillStyle = colour;
      pen.beginPath();
      pen.roundRect(word.x - 2, word.y + word.height * 0.08, word.width + 4, word.height * 0.86, word.height * 0.26);
      pen.fill();
      pen.globalAlpha = 1;
    }
    pen.fillStyle = i === lit && glow > 0.5 ? '#ffffff' : INK;
    pen.fillText(word.text, x, y);
    pen.restore();
  });
}

export const LETTER_FONT = '"Lilita One", Andika, sans-serif';
/** Room round a letter for its mount and shadow, as a share of the font size. */
export const LETTER_SPILL = 0.3;

/** One plump letter on a pale mount. Returns how wide it is, without the spill. */
export function paintLetter(canvas: HTMLCanvasElement, letter: string, colour: string, size: number): number {
  const measure = canvas.getContext('2d');
  if (!measure) return 0;
  const font = `${size}px ${LETTER_FONT}`;
  measure.font = font;
  const wide = measure.measureText(letter).width;
  const spill = size * LETTER_SPILL;
  const pen = prepare(canvas, wide + spill * 2, size * 1.1 + spill * 2);
  if (!pen) return wide;
  canvas.style.width = `${wide + spill * 2}px`;
  canvas.style.height = `${size * 1.1 + spill * 2}px`;
  canvas.style.margin = `${-spill}px`;
  pen.font = font;
  pen.lineJoin = 'round';
  const [x, y] = [spill, spill + size * 0.9];
  pen.save();
  pen.shadowColor = SHADOW;
  pen.shadowBlur = size * 0.1 * sharpness();
  pen.shadowOffsetY = size * 0.07 * sharpness();
  pen.lineWidth = size * 0.2;
  pen.strokeStyle = '#e3c795';
  pen.strokeText(letter, x, y + size * 0.05);
  pen.restore();
  pen.lineWidth = size * 0.2;
  pen.strokeStyle = '#fffaf0';
  pen.strokeText(letter, x, y);
  const face = pen.createLinearGradient(0, y - size * 0.75, 0, y);
  face.addColorStop(0, mix(colour, '#ffffff', 0.34));
  face.addColorStop(0.42, colour);
  face.addColorStop(1, mix(colour, '#3a0a3a', 0.26));
  pen.fillStyle = face;
  pen.fillText(letter, x, y);
  return wide;
}
