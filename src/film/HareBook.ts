import { scoreOn } from './hareCues';
import { PAGES, spreadOf, type Page } from './hareLayout';
import { PhotoPage } from './PhotoPage';
import type { Maker } from './Projector';
import type { Sounds } from './Shot';

/** The pages of The Tortoise and the Hare, as photographs. */
export class HareBook extends PhotoPage {
  static load(page: Page): Maker {
    return (renderer, file, sounds) => HareBook.open(page, renderer.domElement, file, sounds);
  }

  static open(page: Page, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<HareBook> {
    return HareBook.ready(new HareBook({ book: 'hare', number: page, layout: PAGES[page], spread: spreadOf(page), cues: scoreOn(page).cues }, behind, file, sounds));
  }
}
