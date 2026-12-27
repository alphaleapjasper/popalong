import type { WebGLRenderer } from 'three';
import { filmFile, type FilmName } from '../data/files';
import type { Shot, Sounds } from './Shot';

/** Seconds that a film takes to fade in over the book, and out again. */
const [FADE_IN, FADE_OUT] = [1.15, 0.5];

export type Maker = (renderer: WebGLRenderer, file: (part: string) => string, sounds: Sounds) => Promise<Shot>;
/** Films are only fetched by those who get to see them. */
export type Makers = Readonly<Record<FilmName, () => Promise<Maker>>>;
export const MAKERS: Makers = {
  'bus-1': async () => (await import('./BusStop')).BusStop.load,
  'bus-2': async () => (await import('./RiverSide')).RiverSide.load,
  'bus-3': async () => (await import('./Digging')).Digging.load,
  'bus-4': async () => (await import('./OnItsWay')).OnItsWay.load,
  'bus-5': async () => (await import('./Goodbye')).Goodbye.load,
  'hare-1': async () => (await import('./StartingLine')).StartingLine.load,
  'hare-2': async () => (await import('./FarAhead')).FarAhead.load,
  'hare-3': async () => (await import('./Nap')).Nap.load,
  'hare-4': async () => (await import('./PastHare')).PastHare.load,
  'hare-5': async () => (await import('./Winner')).Winner.load,
  'lion-1': async () => (await import('./LionNap')).LionNap.load,
  'lion-2': async () => (await import('./LionRoar')).LionRoar.load,
  'lion-3': async () => (await import('./LionLaugh')).LionLaugh.load,
  'lion-4': async () => (await import('./LionNet')).LionNet.load,
  'lion-5': async () => (await import('./BestFriends')).BestFriends.load,
  'coco-1': async () => (await import('./HelloCoco')).HelloCoco.load,
  'coco-2': async () => (await import('./CocoTastes')).RedYellowBlue.load,
  'coco-3': async () => (await import('./CocoTastes')).OrangeGreenPurple.load,
  'coco-4': async () => (await import('./CocoMatches')).CocoMatches.load,
  'coco-5': async () => (await import('./RainbowCoco')).RainbowCoco.load,
  'fire-1': async () => (await import('./StationHall')).StationHall.load,
  'fire-2': async () => (await import('./StationStreet')).StationStreet.load,
  'fire-3': async () => (await import('./StationYard')).StationYard.load,
  'fire-4': async () => (await import('./HighUp')).HighUp.load,
  'fire-5': async () => (await import('./AllGone')).AllGone.load,
  'grapes-1': async () => (await import('./HungryFox')).HungryFox.load,
  'grapes-2': async () => (await import('./TooHigh')).TooHigh.load,
  'grapes-3': async () => (await import('./DownHeGoes')).DownHeGoes.load,
  'grapes-4': async () => (await import('./SourGrapes')).SourGrapes.load,
  'grapes-5': async () => (await import('./SweetGrapes')).SweetGrapes.load,
  'space-1': async () => (await import('./Launch')).Launch.load,
  'space-3': async () => (await import('./Orbit')).Orbit.load,
  'space-4': async () => (await import('./MoonWalk')).MoonWalk.load,
  'space-2': async () => (await import('./Countdown')).Countdown.load,
  'space-5': async () => (await import('./Homeward')).Homeward.load,
};

/** Shows the pages that are made like a film: over the book, and then instead of it. */
export class Projector {
  private readonly loading = new Map<FilmName, Promise<Shot | null>>();
  private readonly shots = new Map<FilmName, Shot>();
  private showing: Shot | null = null;
  private wanted: Shot | null = null;
  private shape = { width: 1, height: 1 };
  /** How much of the film there is to see: 0 is only the book, and 1 only the film. */
  private fade = 0;
  calm = false;

  constructor(private readonly renderer: WebGLRenderer, private readonly sounds: Sounds, private readonly makers: Makers = MAKERS) {}

  /** Gets a film ready. Fails if its files cannot be fetched, and can then be asked again. */
  prepare(name: FilmName): Promise<Shot | null> {
    const started = this.loading.get(name);
    if (started) return started;
    const work: Promise<Shot | null> = this.makers[name]()
      .then((make) => make(this.renderer, (part) => filmFile(name, part), this.sounds))
      .then((shot) => {
        // Nobody was waiting for it any more.
        if (this.loading.get(name) !== work) {
          shot.dispose();
          return null;
        }
        shot.calm = this.calm;
        shot.resize(this.shape.width, this.shape.height);
        this.shots.set(name, shot);
        return shot;
      });
    this.loading.set(name, work);
    work.catch(() => this.loading.get(name) === work && this.loading.delete(name));
    return work;
  }

  /** The film of a page, once it is ready. */
  film(name: FilmName | null): Shot | null {
    return (name && this.shots.get(name)) ?? null;
  }

  /** What there should be to see: a film, or the book. */
  show(shot: Shot | null): void {
    this.wanted = shot;
    if (shot && !this.showing) this.showing = shot;
  }

  /** From 0 to 1, and gentle at both ends. */
  get solid(): number {
    return this.showing ? this.fade * this.fade * (3 - 2 * this.fade) : 0;
  }

  /** Whether the film is changing places with the book. */
  get isFading(): boolean {
    return this.showing !== this.wanted || (this.showing !== null && this.fade < 1);
  }

  /** Puts away every film but the ones that are named. */
  keepOnly(names: readonly FilmName[]): void {
    for (const name of [...this.loading.keys()]) {
      if (names.includes(name)) continue;
      const shot = this.shots.get(name);
      this.loading.delete(name);
      this.shots.delete(name);
      if (!shot) continue;
      if (this.wanted === shot) this.wanted = null;
      if (this.showing === shot) [this.showing, this.fade] = [null, 0];
      shot.dispose();
    }
  }

  resize(width: number, height: number): void {
    this.shape = { width, height };
    for (const shot of this.shots.values()) shot.resize(width, height);
  }

  update(dt: number, time: number): void {
    const { showing } = this;
    if (!showing) return;
    this.fade = showing === this.wanted ? Math.min(1, this.fade + dt / FADE_IN) : Math.max(0, this.fade - dt / FADE_OUT);
    if (this.fade === 0 && showing !== this.wanted) this.showing = this.wanted;
    showing.update(dt, time);
  }

  render(): void {
    this.showing?.render(this.solid);
  }
}
