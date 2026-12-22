/** Sizes in pixels, measured from the top left of a page that may be much taller than the screen. */
export interface Screen {
  readonly width: number;
  readonly height: number;
}

export interface BookSpot {
  /** Middle of the foot of the book. */
  readonly x: number;
  readonly foot: number;
  readonly shelf: number;
}

export interface ShelfSpot {
  readonly top: number;
  /** Where the books stand. */
  readonly ledge: number;
}

export interface Bookcase {
  readonly columns: number;
  readonly bookWidth: number;
  readonly bookHeight: number;
  readonly books: readonly BookSpot[];
  readonly shelves: readonly ShelfSpot[];
  /** Where the last shelf ends and the floor begins. */
  readonly floor: number;
  readonly height: number;
}

const GAP = 0.13;
/** Room above each book, for whoever is peeking over it. */
const HEADROOM = 0.3;
/** The ledge and its paper trim. */
const FOOT = 0.16;
const TALLEST_BOOK = 0.5;

function plan(aspect: number): { columns: number; side: number } {
  if (aspect > 1.2) return { columns: 5, side: 0.085 };
  if (aspect > 0.62) return { columns: 3, side: 0.075 };
  return { columns: 2, side: 0.06 };
}

/** Shares the books out over as many shelves as the screen needs. `ratio` is the height of a book over its width. */
export function bookcase({ width, height }: Screen, count: number, hero: number, ratio: number): Bookcase {
  const { columns, side } = plan(width / height);
  const roomy = (width * (1 - side * 2)) / (columns + (columns - 1) * GAP);
  const bookWidth = Math.min(roomy, (height * TALLEST_BOOK) / ratio);
  const bookHeight = bookWidth * ratio;
  const pitch = bookHeight * (HEADROOM + 1 + FOOT);
  const shelves = Array.from({ length: Math.ceil(count / columns) }, (_, i) => {
    const top = hero + i * pitch;
    return { top, ledge: top + bookHeight * (HEADROOM + 1) };
  });
  const books = Array.from({ length: count }, (_, i) => {
    const shelf = Math.floor(i / columns);
    const across = (i % columns) - (columns - 1) / 2;
    return { x: width / 2 + across * bookWidth * (1 + GAP), foot: shelves[shelf]?.ledge ?? hero, shelf };
  });
  const floor = hero + shelves.length * pitch;
  return { columns, bookWidth, bookHeight, books, shelves, floor, height: floor + Math.min(height * 0.4, width * 0.42) };
}
