import type { PickTarget, Point } from '../core/pick';
import { clamp, pull, smoothstep, still } from '../core/spring';
import { Breeze } from './Breeze';
import { Pollen } from './Pollen';
import { SeaDust } from './SeaDust';
import { SeaLight } from './SeaLight';
import type { BookId, SpreadDef } from '../data/types';
import { SeaReel, type Cue, type PainterOf } from './SeaReel';
import { picture } from './picture';
import { closeTo, closeUp, lookAlong, PHOTO, seaFraming, TALL, whereabouts, type Box, type Look, type Swimmer, type Water } from './seaLayout';
import type { NativeShot, Sounds } from './Shot';
import './sea.css';

const HIGH = 2 * Math.tan((19 * Math.PI) / 180);
/** Seconds in which the camera comes up from the reef to the surface, and how close it is at first. */
const RISE = 4.4;
const CLOSE_BY = 0.56;
/** The storyteller begins on the way, so that the sky opens when the whale blows. */
const VOICE_IN = 1.5;
const TOLD = 0.55;
/** Seconds that somebody counts as busy when nothing may move. */
const CALM_ANSWER = 0.85;
const BUBBLES = 9;
/** From the middle of the screen to just below its upper edge, in shares of its height. */
const HEADROOM = 0.47;

function layer(name: string): HTMLDivElement {
  const element = document.createElement('div');
  element.className = `sea-${name}`;
  return element;
}

interface Aim {
  readonly x: number;
  readonly y: number;
  readonly zoom: number;
  /** This high up has to stay in the picture. */
  readonly top?: number;
  /** For as long as this one performs. */
  readonly who?: string;
  /** In seconds. */
  left: number;
}

/** Something that somebody on the page wears, and can change. */
export interface Dress {
  /** What is needed to change it. */
  readonly pictures: readonly HTMLImageElement[];
  /** Lies on the photograph, below all films. */
  readonly canvas: HTMLCanvasElement;
  readonly painterOf: PainterOf;
  /** Somebody has been touched, or the story has come to them. `atOnce` if nothing may move. */
  wear(id: string, atOnce: boolean): void;
  update(dt: number): void;
  /** Puts it on a printed photograph, whose upper left corner and size are given. */
  print(paper: CanvasRenderingContext2D, left: number, top: number, scale: number): void;
  reset(): void;
  /** The page is put away. */
  dispose(): void;
}

/** What makes one page different from another. */
export interface Content {
  readonly book: BookId;
  readonly number: number;
  readonly dress?: (plate: HTMLImageElement) => Dress;
  readonly layout: Water;
  readonly spread: SpreadDef;
  /** What is heard in a film, and when. */
  readonly cues: (sounds: Sounds, take: string, level?: number) => Cue[];
}

/** A page that is a photograph, in which every animal has a small film of its own. */
export class PhotoPage implements NativeShot {
  readonly native = true;
  calm = false;
  private readonly root = layer('shot');
  private readonly view = layer('view');
  private readonly land = layer('land');
  private readonly tall: HTMLImageElement;
  private readonly plate: HTMLImageElement;
  private readonly dress?: Dress;
  private readonly reel: SeaReel;
  private readonly light: SeaLight | null;
  private readonly dust: SeaDust | Pollen | null;
  private readonly supple: HTMLImageElement | null;
  private readonly breeze: Breeze | null;
  private readonly sayings: ReadonlyMap<string, string>;
  private readonly answering = new Map<string, number>();
  private frame = seaFraming(1);
  private scale = still(1);
  private x = still(0);
  private y = still(0);
  private aim: Aim | null = null;
  private lastWord = -1;
  private finaleIn = Infinity;
  private timeOnPage = 0;

  /** Once the photographs can be seen. The films may still be on their way. */
  protected static async ready<Page extends PhotoPage>(page: Page): Promise<Page> {
    try {
      await Promise.all(page.pictures.map((image) => image.decode()));
      return page;
    } catch (error) {
      page.dispose();
      throw error;
    }
  }

  protected constructor(private readonly content: Content, private readonly behind: HTMLElement, file: (part: string) => string, private readonly sounds: Sounds) {
    this.root.setAttribute('aria-hidden', 'true');
    Object.assign(this.root.dataset, { page: String(content.number), book: content.book });
    this.tall = picture('sea-tall', file('tall.webp'), true);
    this.plate = picture('sea-plate', file('plate.webp'), true);
    const surround = layer('surround');
    surround.style.backgroundImage = `url("${this.plate.src}")`;
    this.dress = content.dress?.(this.plate);
    this.supple = content.layout.hasWind ? picture('sea-supple', file('supple.webp'), true) : null;
    this.breeze = this.supple && new Breeze(this.plate, this.supple);
    this.land.append(this.tall, this.plate, ...(this.breeze ? [this.breeze.canvas] : []), ...(this.dress ? [this.dress.canvas] : []));
    this.view.append(surround, this.land);
    // The dark corners belong to the screen, and stay there when the camera moves.
    this.root.append(this.view, layer('grade'));
    this.reel = new SeaReel(this.land, content.layout, file, this.dress?.painterOf);
    const { hasPollen, sun, surface } = content.layout;
    this.light = sun ? new SeaLight(surface, sun) : null;
    this.dust = sun ? new SeaDust(surface) : hasPollen ? new Pollen() : null;
    for (const living of [this.light, this.dust]) if (living) this.land.append(living.canvas);
    this.sayings = new Map(content.spread.puppets.map(({ id, sound }) => [id, sound]));
  }

  /** What has to be there before the page can be seen. */
  private get pictures(): readonly HTMLImageElement[] {
    return [this.plate, this.tall, ...(this.supple ? [this.supple] : []), ...(this.dress?.pictures ?? [])];
  }

  private swimmerOf(id: string): Swimmer | undefined {
    return this.content.layout.cast.find((one) => one.id === id);
  }

  get isBusy(): boolean {
    return this.answering.size > 0 || this.reel.isBusy;
  }

  /** The storyteller lets the page begin by itself. */
  get isOpening(): boolean {
    return !this.calm && this.content.layout.dive !== undefined && this.timeOnPage < VOICE_IN;
  }

  get isMoving(): boolean {
    return !!this.aim || this.scale.at !== 1 || this.y.at !== 0 || (!this.calm && this.content.layout.dive !== undefined && this.timeOnPage < RISE);
  }

  preload(): void {
    if (!this.calm) this.reel.preload();
  }

  /** The page as it is printed in the book, across both sides of the gutter. */
  print(paper: CanvasRenderingContext2D): void {
    const { width, height } = paper.canvas;
    const tall = (width * TALL.height) / TALL.width;
    paper.drawImage(this.tall, 0, (height - tall) / 2, width, tall);
    // The tall picture has the same photograph in its middle, but smaller. Its edges are melted in already.
    const sharp = this.plate;
    if (!sharp.complete || !sharp.naturalWidth) return;
    const page = (width * PHOTO.height) / PHOTO.width;
    const [from, share] = [0.12, 0.76];
    paper.drawImage(sharp, 0, sharp.naturalHeight * from, sharp.naturalWidth, sharp.naturalHeight * share, 0, (height - page) / 2 + page * from, width, page * share);
    this.dress?.print(paper, 0, (height - page) / 2, width / PHOTO.width);
  }

  resize(width: number, height: number): void {
    this.frame = seaFraming(width / height, this.content.layout.middle, this.content.layout.reach);
    const { frame } = this;
    const pixel = height / HIGH;
    Object.assign(this.land.style, {
      left: `${width / 2 + frame.left * pixel}px`, top: `${height / 2 - frame.top * pixel}px`,
      width: `${frame.width * pixel}px`, height: `${frame.height * pixel}px`,
    });
    this.view.style.setProperty('--pixel', `${pixel}px`);
    this.dust?.resize(frame.width * pixel, frame.height * pixel);
    this.breeze?.resize(frame.width * pixel);
    this.steady();
  }

  private steady(): void {
    this.aim = null;
    this.scale = still(1);
    this.x = this.y = still(0);
  }

  /** What is acted out along with the story is never counted, and never drowns out the storyteller. */
  narrate(word: number): void {
    if (this.lastWord === word) return;
    this.lastWord = word;
    const names = this.content.layout.told[word];
    if (!names) return;
    // A colour can change without anything moving.
    for (const id of names) this.dress?.wear(id, this.calm);
    if (!this.calm) this.perform(names, TOLD);
  }

  /** Everybody has been found. */
  celebrate(): void {
    if (this.calm) this.wearOwn();
    else this.finaleIn = 0.35;
  }

  /** In the end everybody wears their own. */
  private wearOwn(): void {
    const { gaze } = this.content.layout;
    if (gaze) this.dress?.wear(gaze, this.calm);
  }

  private perform(names: readonly string[], level: number): void {
    for (const id of names) {
      const swimmer = this.swimmerOf(id);
      if (swimmer) this.reel.play(swimmer, swimmer.told ?? swimmer.call, (take) => this.content.cues(this.sounds, take, level), false);
    }
    const [first] = names;
    if (names.length === 1 && first) this.lookUp(first);
  }

  tap(id: string): boolean {
    const swimmer = this.swimmerOf(id);
    const sound = this.sayings.get(id);
    if (!swimmer || !sound || this.answering.has(id)) return false;
    this.dress?.wear(id, this.calm);
    if (this.calm) {
      this.answering.set(id, CALM_ANSWER);
      this.sounds(sound, { volume: 0.86 });
      return true;
    }
    if (this.reel.timeOf(id) !== undefined) {
      // Already at it, for the storyteller or with everybody else. That can be somebody's turn as well.
      if (!this.reel.claim(id)) return false;
      this.sounds(sound, { volume: 0.8 });
    } else this.reel.play(swimmer, swimmer.call, (take) => this.content.cues(this.sounds, take), true);
    this.rustle(swimmer);
    // Whoever swims right across the page needs all of it.
    if (swimmer.call.box[2] - swimmer.call.box[0] === PHOTO.width) this.lookUp(id);
    else this.focus(swimmer, 2.1);
    return true;
  }

  /** In a garden, whoever moves stirs up the pollen. */
  private rustle({ hit: [l, t, r, b] }: Swimmer): void {
    if (this.content.layout.hasPollen) this.dust?.stir((l + r) / 2 / PHOTO.width, (t + (b - t) * 0.3) / PHOTO.height);
  }

  /** Comes a little closer, and closer still on a small screen. */
  private focus(swimmer: Swimmer, seconds: number): void {
    const { cast, gaze } = this.content.layout;
    const { at, zoom } = closeUp(swimmer, cast, gaze, this.frame.width < HIGH);
    const [x, y] = this.spot(...at);
    const { top } = swimmer.call;
    this.aim = { x, y, zoom, left: seconds, ...(top === undefined ? {} : { top: this.spot(0, top)[1], who: swimmer.id }) };
  }

  /** For somebody who goes up into the sky while the story is told. */
  private lookUp(id: string): void {
    const top = this.swimmerOf(id)?.call.top;
    if (top !== undefined) this.aim = { x: 0, y: 0, zoom: 1, top: this.spot(0, top)[1], who: id, left: 0 };
  }

  /** A place in the photograph, on the plane of the screen. */
  private spot(x: number, y: number): [x: number, y: number] {
    const { left, top, width, height } = this.frame;
    return [left + (width * x) / PHOTO.width, top - (height * y) / PHOTO.height];
  }

  private where = (swimmer: Swimmer): Box => whereabouts(swimmer, this.reel.timeOf(swimmer.id) !== undefined);

  beckon(id: string): void {
    const swimmer = this.swimmerOf(id);
    if (this.calm || this.isBusy || !swimmer) return;
    const [l, t, r, b] = swimmer.hit;
    this.fizz((l + r) / 2 / PHOTO.width, (t + (b - t) * 0.3) / PHOTO.height);
    this.focus(swimmer, 1.2);
  }

  private pathAt(path: readonly Look[], time: number): Pick<Aim, 'x' | 'y' | 'zoom'> {
    const look = lookAlong(path, time) ?? { x: PHOTO.width / 2, y: PHOTO.height / 2, zoom: 1 };
    const [x, y] = this.spot(look.x, look.y);
    return { x, y, zoom: look.zoom };
  }

  /** A place on the screen, from -1 to 1 both ways, in shares of the photograph. */
  private under(at: readonly [number, number]): readonly [u: number, v: number] {
    const [x, y] = [((at[0] * innerWidth) / innerHeight) * (HIGH / 2), (at[1] * HIGH) / 2];
    const { left, top, width, height } = this.frame;
    return [((x - this.x.at) / this.scale.at - left) / width, (top - (y + this.y.at) / this.scale.at) / height];
  }

  /** There is nobody at that place, but water and grass always answer, and so does whatever lives in the landscape. */
  look(at: readonly [number, number] | null): void {
    if (this.calm || !at) return;
    const [u, v] = this.under(at);
    const [x, y] = [u * PHOTO.width, v * PHOTO.height];
    const extra = this.content.layout.extras?.find(({ hit: [l, t, r, b] }) => x >= l && x <= r && y >= t && y <= b);
    if (extra && this.reel.play(extra, extra.call, (take) => this.content.cues(this.sounds, take), true)) {
      const { at: middle, zoom } = closeTo(extra.call.box, this.frame.width < HIGH);
      const [across, down] = this.spot(...middle);
      this.aim = { x: across, y: down, zoom, top: this.spot(0, extra.call.box[1])[1], who: extra.id, left: 0 };
    }
    this.fizz(u, v);
  }

  /** Bubbles rise from a place under water, up to the surface and no further. */
  private fizz(u: number, v: number): void {
    const { surface } = this.content.layout;
    this.dust?.stir(u, v);
    const room = this.frame.height * (v - surface);
    if (room < 0.03) return;
    for (let i = 0; i < BUBBLES; i += 1) {
      const bubble = document.createElement('i');
      const size = 0.35 + Math.random() ** 2 * 1.1;
      bubble.className = 'sea-bubble';
      Object.assign(bubble.style, { left: `${(u + (Math.random() - 0.5) * 0.03) * 100}%`, top: `${v * 100}%` });
      bubble.style.setProperty('--size', `${size.toFixed(2)}em`);
      bubble.style.setProperty('--rise', `${(-100 * Math.min(room, 0.12 + Math.random() * 0.2)).toFixed(1)}`);
      bubble.style.setProperty('--sway', `${((Math.random() - 0.5) * 2.4).toFixed(2)}em`);
      // Big ones are faster.
      bubble.style.animationDuration = `${(1.9 - size * 0.45 + Math.random() * 0.3).toFixed(2)}s`;
      bubble.style.animationDelay = `${(i * 0.045).toFixed(3)}s`;
      bubble.addEventListener('animationend', () => bubble.remove());
      this.land.append(bubble);
    }
  }

  update(dt: number, time: number): void {
    this.timeOnPage += dt;
    for (const [id, left] of this.answering) {
      if (left <= dt) this.answering.delete(id);
      else this.answering.set(id, left - dt);
    }
    this.dress?.update(dt);
    if (!this.calm) {
      this.updateFilms(dt);
      this.light?.update(time);
      this.dust?.update(dt, time);
      this.breeze?.update(dt, time, this.reel.covers);
    }
    this.updateCamera(dt);
  }

  private updateFilms(dt: number): void {
    this.reel.update(dt);
    if (this.finaleIn < Infinity && !this.reel.isBusy && (this.finaleIn -= dt) <= 0) {
      this.finaleIn = Infinity;
      this.wearOwn();
      this.perform(this.content.layout.finale, 0.7);
    }
  }

  private updateCamera(dt: number): void {
    if (this.aim) this.aim.left -= dt;
    if (this.aim && this.aim.left <= 0 && (!this.aim.who || this.reel.timeOf(this.aim.who) === undefined)) this.aim = null;
    // In a scene it goes along, whoever has begun it.
    const { view } = this.reel;
    if (view) this.aim = { ...this.pathAt(view.path, view.time), who: view.who, left: 0, ...(view.top === undefined ? {} : { top: this.spot(0, view.top)[1] }) };
    const { aim } = this;
    const zoom = aim?.zoom ?? 1;
    const rate = aim ? 5.2 : 4.4;
    this.scale = pull(this.scale, zoom, rate, 1, dt);
    this.x = pull(this.x, (aim?.x ?? 0) * (1 - zoom), rate, 1, dt);
    const down = (aim?.y ?? 0) * (zoom - 1);
    this.y = pull(this.y, aim?.top === undefined ? down : Math.max(down, aim.top * zoom - HEADROOM * HIGH), rate, 1, dt);
    // Too little to see, but the browser would go on resampling every picture.
    const drift = Math.max(Math.abs(this.scale.at - 1) * Math.max(innerWidth, innerHeight), (Math.abs(this.y.at) / HIGH) * innerHeight);
    if (!aim && drift > 0 && drift < 0.45) this.steady();
  }

  /** Down by the reef at first, with nothing but water above. Then up, and back, until the sky opens. */
  private dive(): { readonly scale: number; readonly y: number } {
    const { dive } = this.content.layout;
    const depth = dive === undefined || this.calm ? 0 : 1 - smoothstep(0.1, RISE, this.timeOnPage);
    if (!depth) return { scale: 1, y: 0 };
    const scale = 1 + CLOSE_BY * depth;
    const { width, top, height } = this.frame;
    const floor = top - height / 2 - (width * TALL.height) / TALL.width / 2;
    // Never past the end of the sea floor, on whatever shape of screen.
    const wanted = (top - (height * dive!) / PHOTO.height) * scale - HIGH / 2;
    return { scale, y: clamp(wanted, floor * scale + HIGH / 2, 0) };
  }

  render(solid = 1): void {
    if (!this.root.isConnected) {
      this.behind.after(this.root);
    }
    const opacity = String(solid);
    if (this.root.style.opacity !== opacity) this.root.style.opacity = opacity;
    const { scale, y } = this.dive();
    const transform = `translate(calc(var(--pixel) * ${this.x.at.toFixed(5)}), calc(var(--pixel) * ${(this.y.at + y).toFixed(5)})) scale(${(this.scale.at * scale).toFixed(5)})`;
    if (this.view.style.transform !== transform) this.view.style.transform = transform;
  }

  /** Uncovers the page below, where there is no 3D book to turn. */
  fold(fraction: number, forward: boolean): void {
    const edge = `${(100 * fraction).toFixed(2)}%`;
    this.root.style.clipPath = fraction <= 0 ? '' : forward ? `inset(0 ${edge} 0 0)` : `inset(0 0 0 ${edge})`;
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const pixel = height / HIGH;
    const dive = this.dive();
    const scale = this.scale.at * dive.scale;
    const place = (x: number, y: number): Point => {
      const [u, v] = this.spot(x, y);
      return { x: width / 2 + pixel * (u * scale + this.x.at), y: height / 2 + pixel * (this.y.at + dive.y - v * scale) };
    };
    return this.content.layout.cast.map((swimmer) => {
      const [l, t, r, b] = this.where(swimmer);
      const [from, to] = [place(l, t), place(r, b)];
      // A fish in the air leaps past the dolphin. Whoever is busy lets the others go first.
      // So does the one in the middle, whose place on the page is the largest.
      const depth = (this.reel.timeOf(swimmer.id) === undefined ? 1 : 2) + (swimmer.id === this.content.layout.gaze ? 0.5 : 0);
      return { id: swimmer.id, depth, isSolid: () => true, bounds: { left: from.x, top: from.y, right: to.x, bottom: to.y } };
    });
  }

  hide(): void {
    this.root.remove();
    this.root.style.clipPath = '';
    this.reel.hide();
    for (const bubble of this.land.querySelectorAll('.sea-bubble')) bubble.remove();
    this.dress?.reset();
    this.steady();
    this.answering.clear();
    this.lastWord = -1;
    this.finaleIn = Infinity;
    this.timeOnPage = 0;
  }

  dispose(): void {
    this.hide();
    this.light?.dispose();
    this.breeze?.dispose();
    this.dress?.dispose();
  }
}
