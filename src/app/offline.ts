import { bookcaseArt } from '../data/bookcase';
import { LIBRARY } from '../data/library';
import { pictureFile, pictureSize, spreadArt, type PictureSize } from '../data/pictures';
import type { BookDef } from '../data/types';
import voices from '../data/voice.json';

const sound = (name: string): string => `./audio/${name}.mp3`;
const unique = (files: readonly string[]): string[] => [...new Set(files)];

/** Sounds and pictures that belong to the shelf rather than to one book. */
function sharedFiles(size: PictureSize): string[] {
  const words = Object.keys(voices).filter((name) => /^(word|say)-/.test(name));
  const effects = ['music-shelf', 'page-turn', 'pop', 'tap', 'whoosh', 'found-all', 'cheer'];
  return [...['grain', ...bookcaseArt()].map((name) => pictureFile(name, size)), ...[...words, ...effects].map(sound)];
}

/** Everything one book needs to be read without a connection. */
export function bookFiles(book: BookDef, size: PictureSize = pictureSize()): string[] {
  const puppets = book.spreads.flatMap((spread) => spread.puppets);
  const voicesUsed = [book.titleVoice ?? [], ...book.spreads.map((s) => s.voice ?? []), ...puppets.map((p) => p.say ?? [])].flat();
  return unique([
    ...[book.cover, book.ground, ...book.spreads.flatMap(spreadArt)].map((name) => pictureFile(name, size)),
    ...[book.music, ...voicesUsed, ...puppets.map((p) => p.sound)].map(sound),
    ...sharedFiles(size),
  ]);
}

export function libraryFiles(size: PictureSize = pictureSize()): string[] {
  return unique(LIBRARY.flatMap((book) => bookFiles(book, size)));
}

/** The page itself, with its code and lettering, which loaded before there was anything to save them. */
function appFiles(): string[] {
  const loaded = performance.getEntriesByType('resource').map((entry) => new URL(entry.name));
  const own = loaded.filter((url) => url.origin === location.origin && url.pathname.includes('/assets/'));
  return ['./', './manifest.webmanifest', './icon.svg', './icon-192.png', ...own.map((url) => url.href)];
}

interface Connection {
  readonly saveData?: boolean;
  readonly type?: string;
}

const connectionNow = (): Connection | undefined => (navigator as Navigator & { connection?: Connection }).connection;

/** Whether the reader has asked their browser to download as little as possible. */
export const isSavingData = (): boolean => connectionNow()?.saveData === true;

/** Fifteen books are a big download, so only take them all at once where that is clearly fine. */
function hasDataToSpare(): boolean {
  const connection = connectionNow();
  if (isSavingData()) return false;
  if (connection?.type) return connection.type === 'wifi' || connection.type === 'ethernet';
  // Browsers that do not say are treated as a computer if they have a mouse, and as a phone if not.
  return window.matchMedia('(pointer: fine)').matches;
}

async function keep(files: readonly string[]): Promise<void> {
  if (!('serviceWorker' in navigator)) return;
  const { active } = await navigator.serviceWorker.ready;
  active?.postMessage({ type: 'keep', files });
}

/** Lets the app itself open without a connection, and saves the whole library where data is plentiful. */
export async function startOffline(): Promise<void> {
  if (!('serviceWorker' in navigator)) return;
  await navigator.serviceWorker.register('./sw.js');
  await keep([...appFiles(), ...sharedFiles(pictureSize()), ...LIBRARY.map((book) => pictureFile(book.cover))]);
  if (hasDataToSpare()) await keep(libraryFiles());
}

/** Saves every page of a book that has been opened, including the ones not reached yet. */
export function keepBook(book: BookDef): void {
  if (import.meta.env.PROD) keep(bookFiles(book)).catch(() => undefined);
}
