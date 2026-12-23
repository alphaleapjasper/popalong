import { CanvasTexture, SRGBColorSpace } from 'three';
import type { BookDef } from '../data/types';

const WIDTH = 512;
const HEIGHT = 610;
export const TITLE_FONT = '"Londrina Solid"';
/** The mount every letter is stuck on, and the pale letters that would get lost on it. */
const PAPER = '#fff8ea';
const PALE: ReadonlySet<string> = new Set(['#fff6df', '#fff4d6']);
/** Each letter is a separate scrap of paper, so none of them sit quite straight. */
const TILTS = [-0.06, 0.04, -0.025, 0.07, -0.045, 0.02, 0.055, -0.035];

/** Sticks the title on, in cut-paper letters. `top` is where it starts, `room` how wide it may be, and `most` the biggest a letter may be. */
export function stickTitle(pen: CanvasRenderingContext2D, { titleLines, theme }: BookDef, middle: number, top: number, room: number, most: number): void {
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.lineJoin = 'round';
  let y = top;
  let count = 0;
  for (const line of titleLines) {
    pen.font = `900 100px ${TITLE_FONT}`;
    const size = Math.min(most, (100 * room) / (pen.measureText(line).width * 1.06));
    pen.font = `900 ${size}px ${TITLE_FONT}`;
    y += size * 0.46;
    const letters = [...line].map((letter) => ({ letter, width: pen.measureText(letter).width + size * 0.028 }));
    let x = middle - letters.reduce((sum, l) => sum + l.width, 0) / 2;
    for (const { letter, width } of letters) {
      if (letter !== ' ') {
        const colour = theme.letters[count % theme.letters.length] ?? '#fff6df';
        stickLetter(pen, letter, x + width / 2, y, size, TILTS[count % TILTS.length] ?? 0, colour, PALE.has(colour) ? theme.board : PAPER);
        count += 1;
      }
      x += width;
    }
    y += size * 0.47;
  }
}

function stickLetter(pen: CanvasRenderingContext2D, letter: string, x: number, y: number, size: number, tilt: number, colour: string, mount: string): void {
  pen.save();
  pen.translate(x, y);
  pen.rotate(tilt);
  pen.shadowColor = 'rgba(40, 24, 30, 0.42)';
  pen.shadowBlur = size * 0.05;
  pen.shadowOffsetX = size * 0.02;
  pen.shadowOffsetY = size * 0.045;
  pen.lineWidth = size * 0.13;
  pen.strokeStyle = mount;
  pen.strokeText(letter, 0, 0);
  pen.shadowColor = 'transparent';
  pen.fillStyle = colour;
  pen.fillText(letter, 0, 0);
  pen.restore();
}

/** A cover with nothing on it but the title, for when the real one cannot be fetched. */
export async function plainCover(book: BookDef): Promise<CanvasTexture> {
  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const pen = canvas.getContext('2d');
  if (!pen) throw new Error('This browser cannot draw the book covers.');
  await document.fonts.load(`900 100px ${TITLE_FONT}`, book.title).catch(() => undefined);
  pen.fillStyle = book.theme.table;
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  stickTitle(pen, book, WIDTH / 2, HEIGHT * 0.3, WIDTH * 0.62, HEIGHT * 0.18);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  return texture;
}
