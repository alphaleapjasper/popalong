import { busBook } from './books/bus';
import { cocoBook } from './books/coco';
import { dinoBook } from './books/dino';
import { feelBook } from './books/feel';
import { fireBook } from './books/fire';
import { grapesBook } from './books/grapes';
import { hareBook } from './books/hare';
import { lionBook } from './books/lion';
import { nightBook } from './books/night';
import { seaBook } from './books/sea';
import { seedBook } from './books/seed';
import { spaceBook } from './books/space';
import { sunBook } from './books/sun';
import { windBook } from './books/wind';
import { wolfBook } from './books/wolf';
import type { BookDef, BookId } from './types';

/** In the order they stand on the bookcase: first books, then old fables, then finding out. */
export const LIBRARY: readonly BookDef[] = [
  sunBook, seaBook, cocoBook, busBook, nightBook,
  hareBook, grapesBook, wolfBook, lionBook, windBook,
  dinoBook, fireBook, spaceBook, seedBook, feelBook,
];

export function findBook(id: string): BookDef | undefined {
  return LIBRARY.find((book) => book.id === (id as BookId));
}
