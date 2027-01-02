import type { NativeBook } from '../data/files';
import type { Page as HarePage } from './hareLayout';
import type { Page as LionPage } from './lionLayout';
import type { Garden } from './cocoLayout';
import type { Depth } from './seaLayout';
import type { Morning } from './farmLayout';
import type { NativeShot, Sounds } from './Shot';

type Opener = (page: number, behind: HTMLElement, file: (part: string) => string, sounds: Sounds) => Promise<NativeShot>;

/** Opens a page of a book that needs no graphics chip. Its code is only fetched by those who read it. */
export const OPENERS: Readonly<Record<NativeBook, Opener>> = {
  hare: async (page, ...rest) => (await import('./HareBook')).HareBook.open(page as HarePage, ...rest),
  lion: async (page, ...rest) => (await import('./LionBook')).LionBook.open(page as LionPage, ...rest),
  sun: async (page, ...rest) => (await import('./Farm')).Farm.open(page as Morning, ...rest),
  sea: async (page, ...rest) => (await import('./Sea')).Sea.open(page as Depth, ...rest),
  coco: async (page, ...rest) => (await import('./Coco')).Coco.open(page as Garden, ...rest),
};
