import type { PickTarget } from '../core/pick';

/** What a page made at the new standard has to be able to do. */
export interface Shot {
  /** Whether everything has arrived. */
  readonly isReady: boolean;
  /** Whether a scene is being played. */
  readonly isBusy: boolean;
  resize(width: number, height: number): void;
  update(dt: number, time: number): void;
  /** Draws the page over whatever is on the screen. `solid` is below 1 while it fades in. */
  render(solid?: number): void;
  /** Where everybody is on the screen. */
  targets(width: number, height: number): readonly PickTarget[];
  /** Somebody was tapped. Says whether they do something about it. */
  tap(id: string): boolean;
  /** The page is put away. */
  dispose(): void;
}

export type Sounds = (name: string, how?: { readonly volume?: number; readonly delay?: number; readonly rate?: number; readonly length?: number }) => void;
