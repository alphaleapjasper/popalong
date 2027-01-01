import { scoreOn } from './lionCues';
import { PAGES, spreadOf, type Page } from './lionLayout';
import { PhotoPage } from './PhotoPage';
import type { Maker } from './Projector';
import type { Sounds } from './Shot';

/** The pages of The Lion and the Mouse, as photographs. */
export class LionBook extends PhotoPage {
  static load(page: Page): Maker {
    return (renderer, file, sounds) => LionBook.open(page, renderer.domElement, file, sounds);
  }

  static open(page: Page, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<LionBook> {
    return LionBook.ready(new LionBook({ book: 'lion', number: page, layout: PAGES[page], spread: spreadOf(page), cues: scoreOn(page).cues }, behind, file, sounds));
  }
}
