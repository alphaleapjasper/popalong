import type { PickTarget, Point } from '../core/pick';

/** What a page made at the new standard has to be able to do. */
export interface Shot {
  /** Presented independently of the WebGL canvas. */
  readonly native?: boolean;
  /** Whether a scene is being played. */
  readonly isBusy: boolean;
  /** The reader has asked for things to move as little as possible. */
  calm: boolean;
  resize(width: number, height: number): void;
  update(dt: number, time: number): void;
  /** Optional work while a book is in view on the shelf. */
  preload?(): void;
  /** The still picture on the paper exposed during a physical page turn. */
  print?(paper: CanvasRenderingContext2D): void;
  /** The highlighted word, or -1 in a pause. Never counts as a reader's tap. */
  narrate?(word: number): void;
  /** The last frame has faded out. Stop any native playback until the next visit. */
  hide?(): void;
  /** Draws the page over whatever is on the screen. `solid` is below 1 while it fades in. */
  render(solid?: number): void;
  /** Where everybody is on the screen. */
  targets(width: number, height: number): readonly PickTarget[];
  /** False if busy, true for the usual call, or the word for a different response. */
  tap(id: string, onGround?: boolean): boolean | string;
  /** The animal that can play with something at this spot, such as a grain of corn. */
  playAt?(point: Point): string | undefined;
  /** Somebody nobody has tapped yet draws a little attention to themselves. */
  beckon(id: string): void;
  /** Everybody looks at a place on the screen, from -1 to 1 both ways. Null when there is nothing special to see. */
  look(at: readonly [number, number] | null): void;
  /** The page is put away. */
  dispose(): void;
}

export type Sounds = (name: string, how?: { readonly volume?: number; readonly delay?: number; readonly rate?: number; readonly length?: number }) => void;
