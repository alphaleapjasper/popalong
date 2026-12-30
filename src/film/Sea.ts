import type { PickTarget, Point } from '../core/pick';
import { clamp, pull, smoothstep, still } from '../core/spring';
import type { Maker } from './Projector';
import { SeaDust } from './SeaDust';
import { SeaLight } from './SeaLight';
import { SeaReel } from './SeaReel';
import { seaCues } from './seaCues';
import { PHOTO, SEA, seaFraming, spreadAt, swimmerOf, TALL, whereabouts, type Box, type Depth, type Swimmer } from './seaLayout';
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

function picture(className: string, src: string, urgent = false): HTMLImageElement {
  const image = new Image();
  // Some addresses forward media elsewhere. Without this the browser will not print the picture onto the pages.
  image.crossOrigin = 'anonymous';
  image.fetchPriority = urgent ? 'high' : 'low';
  image.className = className;
  image.src = src;
  return image;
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

/** The pages of the counting book: photographs of the sea in which every animal has a small film of its own. */
export class Sea implements NativeShot {
  readonly native = true;
  calm = false;
  private readonly root = layer('shot');
  private readonly view = layer('view');
  private readonly land = layer('land');
  private readonly tall: HTMLImageElement;
  private readonly plate: HTMLImageElement;
  private readonly reel: SeaReel;
  private readonly light: SeaLight | null;
  private readonly dust: SeaDust | null;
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

  static load(page: Depth): Maker {
    return (renderer, file, sounds) => Sea.open(page, renderer.domElement, file, sounds);
  }

  static async open(page: Depth, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<Sea> {
    const sea = new Sea(page, behind, file, sounds);
    try {
      await Promise.all([sea.plate.decode(), sea.tall.decode()]);
      return sea;
    } catch (error) {
      sea.dispose();
      throw error;
    }
  }

  private constructor(private readonly page: Depth, private readonly behind: HTMLElement, file: (part: string) => string, private readonly sounds: Sounds) {
    this.root.setAttribute('aria-hidden', 'true');
    this.root.dataset.page = String(page);
    this.tall = picture('sea-tall', file('tall.webp'), true);
    this.plate = picture('sea-plate', file('plate.webp'), true);
    const surround = layer('surround');
    surround.style.backgroundImage = `url("${this.plate.src}")`;
    this.land.append(this.tall, this.plate);
    this.view.append(surround, this.land);
    // The dark corners belong to the screen, and stay there when the camera moves.
    this.root.append(this.view, layer('grade'));
    this.reel = new SeaReel(this.land, page, file);
    const { sun, surface } = SEA[page];
    this.light = sun ? new SeaLight(surface, sun) : null;
    this.dust = sun ? new SeaDust(surface) : null;
    for (const living of [this.light, this.dust]) if (living) this.land.append(living.canvas);
    this.sayings = new Map(spreadAt(page).puppets.map(({ id, sound }) => [id, sound]));
  }

  get isBusy(): boolean {
    return this.answering.size > 0 || this.reel.isBusy;
  }

  /** The storyteller lets the page begin by itself. */
  get isOpening(): boolean {
    return !this.calm && SEA[this.page].dive !== undefined && this.timeOnPage < VOICE_IN;
  }

  get isMoving(): boolean {
    return !!this.aim || this.scale.at !== 1 || this.y.at !== 0 || (!this.calm && SEA[this.page].dive !== undefined && this.timeOnPage < RISE);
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
  }

  resize(width: number, height: number): void {
    this.frame = seaFraming(width / height);
    const { frame } = this;
    const pixel = height / HIGH;
    Object.assign(this.land.style, {
      left: `${width / 2 + frame.left * pixel}px`, top: `${height / 2 - frame.top * pixel}px`,
      width: `${frame.width * pixel}px`, height: `${frame.height * pixel}px`,
    });
    this.view.style.setProperty('--pixel', `${pixel}px`);
    this.dust?.resize(frame.width * pixel, frame.height * pixel);
    this.steady();
  }

  private steady(): void {
    this.aim = null;
    this.scale = still(1);
    this.x = this.y = still(0);
  }

  /** What is acted out along with the story is never counted, and never drowns out the storyteller. */
  narrate(word: number): void {
    if (this.lastWord === word || this.calm) return;
    this.lastWord = word;
    const names = SEA[this.page].told[word];
    if (names) this.perform(names, TOLD);
  }

  /** Everybody has been found. */
  celebrate(): void {
    if (!this.calm) this.finaleIn = 0.35;
  }

  private perform(names: readonly string[], level: number): void {
    for (const id of names) {
      const swimmer = swimmerOf(this.page, id);
      if (swimmer) this.reel.play(swimmer, swimmer.told ?? swimmer.call, (take) => seaCues(this.sounds, take, level), false);
    }
    const [first] = names;
    if (names.length === 1 && first) this.lookUp(first);
  }

  tap(id: string): boolean {
    const swimmer = swimmerOf(this.page, id);
    const sound = this.sayings.get(id);
    if (!swimmer || !sound || this.answering.has(id)) return false;
    if (this.calm) {
      this.answering.set(id, CALM_ANSWER);
      this.sounds(sound, { volume: 0.86 });
      return true;
    }
    if (this.reel.timeOf(id) !== undefined) {
      // Already at it, for the storyteller or with everybody else. That can be somebody's turn as well.
      if (!this.reel.claim(id)) return false;
      this.sounds(sound, { volume: 0.8 });
    } else this.reel.play(swimmer, swimmer.call, (take) => seaCues(this.sounds, take), true);
    // Whoever swims right across the page needs all of it.
    if (swimmer.call.box[2] - swimmer.call.box[0] === PHOTO.width) this.lookUp(id);
    else this.focus(swimmer, 2.1);
    return true;
  }

  /** Comes a little closer, and closer still on a small screen. */
  private focus(swimmer: Swimmer, seconds: number): void {
    const [l, t, r, b] = swimmer.hit;
    const upright = this.frame.width < HIGH;
    const [x, y] = this.spot((l + r) / 2, (t + b) / 2);
    const zoom = upright ? 1.2 : 1.03 + 0.09 * (1 - (r - l) / PHOTO.width);
    const { top } = swimmer.call;
    this.aim = { x, y, zoom, left: seconds, ...(top === undefined ? {} : { top: this.spot(0, top)[1], who: swimmer.id }) };
  }

  /** For somebody who goes up into the sky while the story is told. */
  private lookUp(id: string): void {
    const top = swimmerOf(this.page, id)?.call.top;
    if (top !== undefined) this.aim = { x: 0, y: 0, zoom: 1, top: this.spot(0, top)[1], who: id, left: 0 };
  }

  /** A place in the photograph, on the plane of the screen. */
  private spot(x: number, y: number): [x: number, y: number] {
    const { left, top, width, height } = this.frame;
    return [left + (width * x) / PHOTO.width, top - (height * y) / PHOTO.height];
  }

  private where = (swimmer: Swimmer): Box => whereabouts(swimmer, this.reel.timeOf(swimmer.id) !== undefined);

  beckon(id: string): void {
    const swimmer = swimmerOf(this.page, id);
    if (this.calm || this.isBusy || !swimmer) return;
    const [l, t, r, b] = swimmer.hit;
    this.fizz((l + r) / 2 / PHOTO.width, (t + (b - t) * 0.3) / PHOTO.height);
    this.focus(swimmer, 1.2);
  }

  /** There is nobody at that place, but water always answers. */
  look(at: readonly [number, number] | null): void {
    if (this.calm || !at) return;
    const [x, y] = [((at[0] * innerWidth) / innerHeight) * (HIGH / 2), (at[1] * HIGH) / 2];
    const { left, top, width, height } = this.frame;
    this.fizz(((x - this.x.at) / this.scale.at - left) / width, (top - (y + this.y.at) / this.scale.at) / height);
  }

  /** Bubbles rise from a place under water, up to the surface and no further. */
  private fizz(u: number, v: number): void {
    const { surface } = SEA[this.page];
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
    if (!this.calm) {
      this.updateFilms(dt);
      this.light?.update(time);
      this.dust?.update(dt, time);
    }
    this.updateCamera(dt);
  }

  private updateFilms(dt: number): void {
    this.reel.update(dt);
    if (this.finaleIn < Infinity && !this.reel.isBusy && (this.finaleIn -= dt) <= 0) {
      this.finaleIn = Infinity;
      this.perform(SEA[this.page].finale, 0.7);
    }
  }

  private updateCamera(dt: number): void {
    if (this.aim) this.aim.left -= dt;
    if (this.aim && this.aim.left <= 0 && (!this.aim.who || this.reel.timeOf(this.aim.who) === undefined)) this.aim = null;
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
    const { dive } = SEA[this.page];
    const depth = dive === undefined || this.calm ? 0 : 1 - smoothstep(0.1, RISE, this.timeOnPage);
    if (!depth) return { scale: 1, y: 0 };
    const scale = 1 + CLOSE_BY * depth;
    const { left, top, height } = this.frame;
    const floor = top - height / 2 - (-left * 2 * TALL.height) / TALL.width / 2;
    // Never past the end of the sea floor, on whatever shape of screen.
    const wanted = (top - (height * dive!) / PHOTO.height) * scale - HIGH / 2;
    return { scale, y: clamp(wanted, floor * scale + HIGH / 2, 0) };
  }

  render(solid = 1): void {
    if (!this.root.isConnected) this.behind.after(this.root);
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
    return SEA[this.page].cast.map((swimmer) => {
      const [l, t, r, b] = this.where(swimmer);
      const [from, to] = [place(l, t), place(r, b)];
      // A fish in the air leaps past the dolphin. Whoever is busy lets the others go first.
      const depth = this.reel.timeOf(swimmer.id) === undefined ? 1 : 2;
      return { id: swimmer.id, depth, isSolid: () => true, bounds: { left: from.x, top: from.y, right: to.x, bottom: to.y } };
    });
  }

  hide(): void {
    this.root.remove();
    this.root.style.clipPath = '';
    this.reel.hide();
    for (const bubble of this.land.querySelectorAll('.sea-bubble')) bubble.remove();
    this.steady();
    this.answering.clear();
    this.lastWord = -1;
    this.finaleIn = Infinity;
    this.timeOnPage = 0;
  }

  dispose(): void {
    this.hide();
    this.light?.dispose();
  }
}
