import { bookcaseModels, bookcaseVistas } from '../data/bookcase';
import { LIBRARY } from '../data/library';
import { FILM_NOISES, NOISES } from '../data/noises';
import { coverFile, fileSize, filmFiles, filmOf, modelFile, placeFiles, spreadModels, surfaceFile, type FileSize } from '../data/files';
import { pictured } from '../scene/surfaces';
import type { BookDef } from '../data/types';
import voices from '../data/voice.json';

const sound = (name: string): string => `./audio/${name}.mp3`;
const unique = (files: readonly string[]): string[] => [...new Set(files)];

/** Surfaces, sounds and models that belong to the shelf rather than to one book. */
function sharedFiles(size: FileSize): string[] {
  const words = Object.keys(voices).filter((name) => /^(word|say)-/.test(name));
  const effects = ['music-shelf', 'page-turn', 'pop', 'tap', 'whoosh', 'found-all', 'cheer'];
  return [...pictured.map((name) => surfaceFile(name, size)), ...bookcaseVistas().map((name) => coverFile(name, size)), ...bookcaseModels().map((name) => modelFile(name, size)), ...[...words, ...effects].map(sound)];
}

/** Everything one book needs to be read without a connection. */
export function bookFiles(book: BookDef, size: FileSize = fileSize()): string[] {
  const puppets = book.spreads.flatMap((spread) => spread.puppets);
  const voicesUsed = [book.titleVoice ?? [], ...book.spreads.map((s) => s.voice ?? []), ...puppets.map((p) => p.say ?? [])].flat();
  return unique([
    coverFile(book.cover, size),
    coverFile(`${book.cover}-tall`, size),
    ...book.spreads.flatMap(spreadModels).map((name) => modelFile(name, size)),
    // Phones are held upright. Turned on their side without a connection, they show the page on the table.
    ...book.spreads.flatMap(({ scenery }) => placeFiles(scenery, size === 'full' ? 'wide' : 'tall')),
    ...book.spreads.map(filmOf).flatMap((film) => (film ? [...filmFiles(film, size), ...FILM_NOISES[film].map(sound)] : [])),
    ...[book.music, ...voicesUsed, ...puppets.map((p) => p.sound), ...NOISES[book.id]].map(sound),
    ...sharedFiles(size),
  ]);
}

export function libraryFiles(size: FileSize = fileSize()): string[] {
  return unique(LIBRARY.flatMap((book) => bookFiles(book, size)));
}

/** The page itself, with its code and lettering, which loaded before there was anything to save them. */
function appFiles(): string[] {
  const loaded = performance.getEntriesByType('resource').map((entry) => new URL(entry.name));
  const own = loaded.filter((url) => url.origin === location.origin && url.pathname.includes('/assets/'));
  return ['./', './manifest.webmanifest', './icon-192.png', ...own.map((url) => url.href)];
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
  await keep([...appFiles(), ...sharedFiles(fileSize()), ...LIBRARY.flatMap((book) => [coverFile(book.cover), coverFile(`${book.cover}-tall`)])]);
  if (hasDataToSpare()) await keep(libraryFiles());
}

/** Saves every page of a book that has been opened, including the ones not reached yet. */
export function keepBook(book: BookDef): void {
  if (import.meta.env.PROD) keep(bookFiles(book)).catch(() => undefined);
}
