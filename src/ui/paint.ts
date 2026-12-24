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

export const INK = '#2b211b';
const CARD: Tones = { face: '#f5eedd', side: '#cdbb95' };
const SHADOW = 'rgba(30, 18, 10, 0.42)';
/** Room round a button or a label for its side and its shadow, in pixels. */
export const SPILL = 26;
/** Thickness of a button or a label, in pixels. */
const THICK = 3;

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

/** Specks and fibres, drawn once and used everywhere. */
let fibres: HTMLCanvasElement | null = null;

function grain(pen: CanvasRenderingContext2D): CanvasPattern | null {
  if (!fibres) {
    fibres = document.createElement('canvas');
    fibres.width = fibres.height = 160;
    const dots = fibres.getContext('2d');
    if (!dots) return null;
    let seed = 5;
    const random = (): number => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 2600; i += 1) {
      dots.fillStyle = random() < 0.5 ? `rgba(90, 64, 36, ${0.05 * random()})` : `rgba(255, 255, 255, ${0.16 * random()})`;
      dots.fillRect(random() * 160, random() * 160, 1 + random() * 1.4, 1 + random());
    }
    dots.lineWidth = 0.6;
    for (let i = 0; i < 60; i += 1) {
      dots.strokeStyle = `rgba(96, 70, 44, ${0.05 + 0.09 * random()})`;
      const [x, y, a] = [random() * 160, random() * 160, random() * 6.3];
      dots.beginPath();
      dots.moveTo(x, y);
      dots.quadraticCurveTo(x + Math.cos(a) * 5, y + Math.sin(a) * 5, x + Math.cos(a + 0.5) * 10, y + Math.sin(a + 0.5) * 10);
      dots.stroke();
    }
  }
  return pen.createPattern(fibres, 'repeat');
}

/** A shadow on the table, soft at the edges because the window is wide. */
function lift(pen: CanvasRenderingContext2D, shape: Path2D, fill: string): void {
  pen.save();
  pen.shadowColor = SHADOW;
  pen.shadowBlur = 15 * sharpness();
  pen.shadowOffsetX = 2 * sharpness();
  pen.shadowOffsetY = 8 * sharpness();
  pen.fillStyle = fill;
  pen.fill(shape);
  pen.restore();
}

/** Thick cotton paper, cut to size: you can see its edge, and the fibres in its face. */
function card(pen: CanvasRenderingContext2D, w: number, h: number, r: number, { face, side }: Tones): void {
  const shape = (inset = 0, dy = 0): Path2D => {
    const path = new Path2D();
    path.roundRect(inset, inset + dy, w - inset * 2, h - inset * 2, Math.max(0, r - inset));
    return path;
  };
  lift(pen, shape(0, THICK), side);
  pen.fillStyle = side;
  pen.fill(shape(0, THICK));
  const light = pen.createLinearGradient(0, 0, w, h);
  light.addColorStop(0, mix(face, '#ffffff', 0.35));
  light.addColorStop(1, mix(face, side, 0.2));
  pen.fillStyle = light;
  pen.fill(shape());
  const paper = grain(pen);
  if (paper) {
    pen.fillStyle = paper;
    pen.fill(shape());
  }
  pen.lineWidth = 1;
  pen.strokeStyle = 'rgba(255, 255, 255, 0.65)';
  pen.stroke(shape(0.5));
}

/** A glazed button set in a ring of brass. */
export function paintButton(canvas: HTMLCanvasElement, size: number, tones: Tones, icon: Icon): void {
  const pen = prepare(canvas, size + SPILL * 2, size + SPILL * 2);
  if (!pen) return;
  const middle = SPILL + size / 2;
  const round = (r: number, dy = 0): Path2D => {
    const path = new Path2D();
    path.arc(middle, middle + dy, r, 0, Math.PI * 2);
    return path;
  };
  lift(pen, round(size / 2, THICK), '#6b4c22');
  const brass = pen.createConicGradient(-2.2, middle, middle);
  for (const [at, colour] of [[0, '#fff0c4'], [0.12, '#d0a044'], [0.3, '#8a6224'], [0.46, '#c89a48'], [0.56, '#f0d494'], [0.7, '#9c7230'], [0.88, '#d8ac58'], [1, '#fff0c4']] as const) brass.addColorStop(at, colour);
  pen.fillStyle = brass;
  pen.fill(round(size / 2));
  pen.fillStyle = 'rgba(40, 24, 8, 0.55)';
  pen.fill(round(size * 0.452));
  const glaze = pen.createRadialGradient(middle - size * 0.12, middle - size * 0.18, size * 0.04, middle, middle, size * 0.46);
  glaze.addColorStop(0, mix(tones.face, '#ffffff', 0.4));
  glaze.addColorStop(0.55, tones.face);
  glaze.addColorStop(1, mix(tones.face, tones.side, 0.75));
  pen.fillStyle = glaze;
  pen.fill(round(size * 0.44));
  // The window, reflected in the glaze.
  pen.save();
  pen.clip(round(size * 0.44));
  const sheen = pen.createLinearGradient(0, middle - size * 0.44, 0, middle - size * 0.04);
  sheen.addColorStop(0, 'rgba(255, 255, 255, 0.62)');
  sheen.addColorStop(1, 'rgba(255, 255, 255, 0.04)');
  pen.fillStyle = sheen;
  pen.beginPath();
  pen.ellipse(middle, middle - size * 0.27, size * 0.34, size * 0.2, 0, 0, Math.PI * 2);
  pen.fill();
  pen.restore();

  const scale = (size * 0.6) / 48;
  pen.translate(SPILL + size * 0.2, SPILL + size * 0.2);
  pen.scale(scale, scale);
  pen.lineCap = pen.lineJoin = 'round';
  for (const [colour, dy] of [['rgba(255, 255, 255, 0.5)', 1.5], [INK, 0]] as const) {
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
  card(pen, width, height, Math.min(12, height * 0.18), CARD);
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

export const LETTER_FONT = '"Londrina Solid", Andika, sans-serif';
/** Room round a letter for its mount and shadow, as a share of the font size. */
export const LETTER_SPILL = 0.3;

/** One letter cut out of coloured paper, on a pale mount. Returns how wide it is, without the spill. */
export function paintLetter(canvas: HTMLCanvasElement, letter: string, colour: string, size: number): number {
  const measure = canvas.getContext('2d');
  if (!measure) return 0;
  const font = `900 ${size}px ${LETTER_FONT}`;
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
  pen.shadowColor = 'rgba(30, 18, 10, 0.5)';
  pen.shadowBlur = size * 0.06 * sharpness();
  pen.shadowOffsetY = size * 0.05 * sharpness();
  pen.lineWidth = size * 0.16;
  pen.strokeStyle = CARD.face;
  pen.strokeText(letter, x, y);
  pen.restore();
  pen.fillStyle = colour;
  pen.fillText(letter, x, y);
  return wide;
}
