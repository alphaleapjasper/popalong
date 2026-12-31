import { PhotoPage } from './PhotoPage';
import type { Maker } from './Projector';
import { seaCues } from './seaCues';
import { SEA, spreadAt, type Depth } from './seaLayout';
import type { Sounds } from './Shot';

/** The pages of the counting book, under and above the sea. */
export class Sea extends PhotoPage {
  static load(page: Depth): Maker {
    return (renderer, file, sounds) => Sea.open(page, renderer.domElement, file, sounds);
  }

  static open(page: Depth, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<Sea> {
    return Sea.ready(new Sea({ book: 'sea', number: page, layout: SEA[page], spread: spreadAt(page), cues: seaCues }, behind, file, sounds));
  }
}
