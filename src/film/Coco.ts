import { scoreOn } from './cocoCues';
import { CocoDress } from './CocoDress';
import { GARDEN, spreadOf, type Garden } from './cocoLayout';
import { PhotoPage } from './PhotoPage';
import type { Maker } from './Projector';
import type { Sounds } from './Shot';

/** The pages of the book about colours, in a garden in the rain forest. */
export class Coco extends PhotoPage {
  static load(page: Garden): Maker {
    return (renderer, file, sounds) => Coco.open(page, renderer.domElement, file, sounds);
  }

  static open(page: Garden, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<Coco> {
    const layout = GARDEN[page];
    const dress = (plate: HTMLImageElement): CocoDress => new CocoDress(layout.coco, plate, file);
    return Coco.ready(new Coco({ book: 'coco', number: page, layout, spread: spreadOf(page), cues: scoreOn(page).cues, dress }, behind, file, sounds));
  }
}
