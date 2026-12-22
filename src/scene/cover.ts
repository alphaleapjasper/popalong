import { CanvasTexture, SRGBColorSpace } from 'three';
import type { BookDef } from '../data/types';
import { loadPicture } from './art';

const WIDTH = 768;
const HEIGHT = 960;
const FONT = '"Londrina Solid"';
/** Each letter is a separate scrap of paper, so none of them sit quite straight. */
const TILTS = [-0.06, 0.04, -0.025, 0.07, -0.045, 0.02, 0.055, -0.035];

/** Paints a book cover: the illustration with its title in cut-paper letters. */
export async function paintCover(book: BookDef, visibleFraction: number): Promise<CanvasTexture> {
  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('This browser cannot draw the book covers.');
  // A plain cover with a title is still a book, so neither download is allowed to stop it.
  const [picture] = await Promise.allSettled([
    loadPicture(book.cover),
    document.fonts.load(`900 200px ${FONT}`, book.title),
  ]);
  context.fillStyle = book.theme.table;
  context.fillRect(0, 0, WIDTH, HEIGHT);
  if (picture.status === 'fulfilled') context.drawImage(picture.value, 0, 0, WIDTH, HEIGHT);
  drawTitle(context, book, WIDTH * visibleFraction * 0.86);

  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

function drawTitle(context: CanvasRenderingContext2D, book: BookDef, room: number): void {
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.lineJoin = 'round';
  let y = HEIGHT * 0.04;
  let count = 0;
  for (const line of book.titleLines) {
    context.font = `900 100px ${FONT}`;
    const size = Math.min(HEIGHT * 0.153, (100 * room) / (context.measureText(line).width * 1.06));
    context.font = `900 ${size}px ${FONT}`;
    y += size * 0.46;
    const spacing = size * 0.028;
    const letters = [...line].map((letter) => ({ letter, width: context.measureText(letter).width + spacing }));
    let x = WIDTH / 2 - letters.reduce((sum, l) => sum + l.width, 0) / 2;
    for (const { letter, width } of letters) {
      if (letter !== ' ') {
        const colour = book.theme.letters[count % book.theme.letters.length] ?? '#fff6df';
        drawLetter(context, letter, x + width / 2, y, size, TILTS[count % TILTS.length] ?? 0, colour, book.theme.board);
        count += 1;
      }
      x += width;
    }
    y += size * 0.47;
  }
}

function drawLetter(
  context: CanvasRenderingContext2D,
  letter: string,
  x: number,
  y: number,
  size: number,
  tilt: number,
  colour: string,
  board: string,
): void {
  context.save();
  context.translate(x, y);
  context.rotate(tilt);
  context.shadowColor = 'rgba(40, 24, 30, 0.42)';
  context.shadowBlur = size * 0.05;
  context.shadowOffsetX = size * 0.02;
  context.shadowOffsetY = size * 0.045;
  context.lineWidth = size * 0.13;
  // Pale letters get a dark mount so they stand out from the paper border.
  context.strokeStyle = colour === '#fff6df' || colour === '#fff4d6' ? board : '#fff8ea';
  context.strokeText(letter, 0, 0);
  context.shadowColor = 'transparent';
  context.fillStyle = colour;
  context.fillText(letter, 0, 0);
  context.restore();
}
