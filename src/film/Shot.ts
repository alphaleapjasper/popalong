import type { PickTarget } from '../core/pick';

/** What a page made at the new standard has to be able to do. */
export interface Shot {
  /** Whether a scene is being played. */
  readonly isBusy: boolean;
  /** The reader has asked for things to move as little as possible. */
  calm: boolean;
  resize(width: number, height: number): void;
  update(dt: number, time: number): void;
  /** Draws the page over whatever is on the screen. `solid` is below 1 while it fades in. */
  render(solid?: number): void;
  /** Where everybody is on the screen. */
  targets(width: number, height: number): readonly PickTarget[];
  /** Somebody was tapped. Says whether they do something about it. */
  tap(id: string): boolean;
  /** Somebody nobody has tapped yet draws a little attention to themselves. */
  beckon(id: string): void;
  /** Everybody looks at a place on the screen, from -1 to 1 both ways. Null when there is nothing special to see. */
  look(at: readonly [number, number] | null): void;
  /** The page is put away. */
  dispose(): void;
}

export type Sounds = (name: string, how?: { readonly volume?: number; readonly delay?: number; readonly rate?: number; readonly length?: number }) => void;
