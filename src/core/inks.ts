import type { BookDef } from '../data/types';

/** Cream letters would vanish against their own paper border. */
const isPale = (colour: string): boolean => /^#ff[ef]/i.test(colour);

/** The colours of a book that can be read on cream paper. */
export const readableInks = ({ theme }: BookDef): string[] => [theme.board, ...theme.letters].filter((c) => !isPale(c));
