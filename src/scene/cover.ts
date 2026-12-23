import { CanvasTexture, SRGBColorSpace } from 'three';
import type { BookDef } from '../data/types';

const WIDTH = 512;
const HEIGHT = 610;
const FONT = '"Londrina Solid"';

/** A cover with nothing on it but the title, for when the real one cannot be fetched. */
export async function plainCover(book: BookDef): Promise<CanvasTexture> {
  const canvas = document.createElement('canvas');
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const pen = canvas.getContext('2d');
  if (!pen) throw new Error('This browser cannot draw the book covers.');
  await document.fonts.load(`900 100px ${FONT}`, book.title).catch(() => undefined);
  pen.fillStyle = book.theme.table;
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  pen.textAlign = 'center';
  pen.textBaseline = 'middle';
  pen.lineJoin = 'round';
  book.titleLines.forEach((line, i) => {
    pen.font = `900 100px ${FONT}`;
    const size = Math.min(110, (100 * WIDTH * 0.62) / pen.measureText(line).width);
    pen.font = `900 ${size}px ${FONT}`;
    const y = HEIGHT / 2 + (i - (book.titleLines.length - 1) / 2) * 110;
    pen.lineWidth = size * 0.16;
    pen.strokeStyle = book.theme.board;
    pen.strokeText(line, WIDTH / 2, y);
    pen.fillStyle = '#fff8ea';
    pen.fillText(line, WIDTH / 2, y);
  });
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  return texture;
}
