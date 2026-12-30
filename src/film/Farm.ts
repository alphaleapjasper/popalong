import type { PickTarget, Point } from '../core/pick';
import { ease, pull, smoothstep, still } from '../core/spring';
import { Daybreak } from './Daybreak';
import { FarmTake } from './FarmTake';
import { farmCues, horseAt, touchBox } from './farmActions';
import { FIELDS, framing, spreadOf, type Animal, type Morning } from './farmLayout';
import type { Maker } from './Projector';
import type { NativeShot, Sounds } from './Shot';
import './farm.css';

const { sin, PI } = Math;
const HIGH = 2 * Math.tan(19 * PI / 180);

function element(name: string): HTMLDivElement {
  const e = document.createElement('div');
  e.className = 'farm-' + name;
  return e;
}

interface Aim { x: number; y: number; zoom: number; left: number }

/** A native film on the same projector as the space book. No lighting pass is required on the device. */
export class Farm implements NativeShot {
  readonly native = true;
  private readonly root = element('shot');
  private readonly view = element('view');
  private readonly land = element('land');
  private readonly warmth = element('warmth');
  private readonly sky = new Image();
  private readonly ground = new Image();
  private readonly dawn: Daybreak;
  private readonly take: FarmTake;
  private readonly calls = new Map<string, string>();
  private readonly active = new Map<string, number>();
  private frame: ReturnType<typeof framing>;
  private scale = still(1);
  private x = still(0);
  private y = still(0);
  private aim: Aim | null = null;
  private lastWord = -1;
  private greeting = Infinity;
  private lift = 0;
  private peek = 0;
  private gaze = 0;
  private timeOnPage = 0;
  private reply: { id: Animal; left: number } | null = null;
  private following = 0;
  calm = false;

  static load(page: Morning): Maker {
    return (renderer, file, sounds) => Farm.open(page, renderer.domElement, file, sounds);
  }

  static async open(page: Morning, behind: HTMLElement, file: (part: string) => string, sounds: Sounds): Promise<Farm> {
    const plate = new Image();
    // Some addresses forward media elsewhere. Without this the browser will not print the picture onto the pages.
    plate.crossOrigin = 'anonymous';
    plate.fetchPriority = 'high';
    plate.src = file('plate.webp');
    const film = new Farm(page, behind, plate, file, sounds);
    try {
      await plate.decode();
      return film;
    } catch (error) {
      film.dispose();
      throw error;
    }
  }

  private constructor(private readonly page: Morning, private readonly behind: HTMLElement, private readonly plate: HTMLImageElement, file: (part: string) => string, private readonly sounds: Sounds) {
    this.frame = framing(page, 1, 1);
    this.dawn = new Daybreak(page);
    this.root.setAttribute('aria-hidden', 'true');
    this.root.dataset.page = String(page);
    this.root.style.setProperty('--dusk', String((5 - page) / 4));
    this.take = new FarmTake(this.land, FIELDS[page].cast, file, page === 1);
    this.sky.className = 'farm-sky';
    this.ground.className = 'farm-ground';
    this.ground.fetchPriority = this.sky.fetchPriority = 'low';
    this.ground.crossOrigin = this.sky.crossOrigin = 'anonymous';
    this.ground.src = this.sky.src = file('extend.webp');
    const surround = element('surround');
    surround.style.backgroundImage = 'url("' + plate.src + '")';
    plate.className = 'farm-plate';
    this.land.append(this.sky, this.ground, plate);
    this.view.append(surround, this.land, element('grade'), this.warmth, this.dawn.root);
    this.root.append(this.view);
    for (const actor of spreadOf(page).puppets) this.calls.set(actor.id, actor.sound);
  }

  get isBusy(): boolean { return this.active.size > 0 || this.take.runTime !== undefined; }

  preload(): void {
    if (!this.calm) this.take.preload();
  }

  /** One print for both sides of the gutter, made from the already decoded still. */
  print(paper: CanvasRenderingContext2D): void {
    const { width, height } = paper.canvas;
    const { sun, join } = FIELDS[this.page];
    const h = width * this.plate.naturalHeight / this.plate.naturalWidth;
    const y = (height - h) / 2;
    paper.fillStyle = '#fffae8';
    paper.fillRect(0, 0, width, height);
    if (this.sky.complete && this.sky.naturalWidth) {
      const tall = width * this.sky.naturalHeight / this.sky.naturalWidth;
      paper.drawImage(this.sky, 0, height / 2 - join * tall, width, tall);
    }
    paper.drawImage(this.plate, 0, y, width, h);
    this.dawn.print(paper, width * sun[0], y + h * sun[1], h * 0.083);
  }

  resize(width: number, height: number): void {
    const { page } = this;
    const f = this.frame = framing(page, width / height, height);
    const px = height / HIGH;
    Object.assign(this.land.style, {
      left: width / 2 + f.left * px + 'px', top: height / 2 - f.top * px + 'px',
      width: f.width * px + 'px', height: f.height * px + 'px',
    });
    // The two extra strips share the photograph's pixel scale at the join. Only
    // the distant sky and out-of-focus ground need extending on tall screens.
    const { join } = FIELDS[page];
    this.sky.style.height = 100 / f.above + '%';
    this.sky.style.top = (0.1582 - join) * 100 / f.above + '%';
    this.ground.style.height = 100 / f.below + '%';
    this.ground.style.top = 100 - (0.1582 + join) * 100 / f.below + '%';
    this.dawn.place(width / 2 + f.sunX * px, height / 2 - f.sunY * px, f.radius * px);
    this.view.style.setProperty('--pixel', px + 'px');
    this.aim = null;
    this.x = this.y = still(0);
    this.scale = still(1);
  }

  /** Responses to the storyteller never collect an animal, move the camera or play another voice. */
  narrate(word: number): void {
    if (this.lastWord === word || this.calm) return;
    this.lastWord = word;
    if (this.isBusy || word < 0) return;
    switch (this.page) {
      case 1:
        if (word === 6) this.greet(); // The sun is still asleep.
        break;
      case 2:
        if (word === 2) this.take.call('rooster');
        if (word === 5) this.greet();
        break;
      case 3:
        if (word === 2) this.take.call('cow');
        if (word === 6) this.greet();
        break;
      case 4:
        if (word === 2) this.take.call('pig');
        break;
      case 5:
        if (word === 3) this.greet(); // All together!
    }
  }

  private greet(tapped = false): void {
    if (this.calm || (!tapped && this.greeting < 2.5)) return;
    this.greeting = 0;
    if (this.page === 5) for (const { id } of FIELDS[5].cast) this.take.call(id);
  }

  private focus(id: string, zoom: number, left: number): void {
    const f = this.frame;
    const actor = FIELDS[this.page].cast.find((a) => a.id === id);
    let x = f.sunX, y = f.sunY;
    if (actor) {
      const [l, t, r, b] = touchBox(actor, this.take.actionTime(actor.id));
      x = f.left + f.width * (l + r) / 2;
      y = f.top - f.height * (t * 0.62 + b * 0.38);
    }
    this.aim = { x, y, zoom, left };
  }

  /** Undo the live camera move so feet, treats and the ground all follow a finger. */
  playAt(point: Point): string | undefined {
    if (this.calm || this.take.runTime !== undefined) return;
    const f = this.frame;
    const pixel = innerHeight / HIGH;
    const x = ((point.x - innerWidth / 2) / pixel - this.x.at) / this.scale.at;
    const y = ((innerHeight / 2 - point.y) / pixel + this.y.at) / this.scale.at;
    const u = (x - f.left) / f.width * 1672, v = (f.top - y) / f.height * 941;
    for (const { id, action } of FIELDS[this.page].cast) {
      if (!action) continue;
      const [l, t, r, b] = action.ground;
      if (u >= l && u <= r && v >= t && v <= b) return id;
    }
  }

  tap(id: string, onGround = false): boolean | string {
    const sound = this.calls.get(id);
    if (!sound) return false;
    if (id === 'horse' && this.take.runTime !== undefined) {
      if (this.following > 0.65) return false;
      this.following = 1.35;
      return 'Clip-clop!';
    }
    const actor = FIELDS[this.page].cast.find((a) => a.id === id);
    if (this.active.has(id) && (this.calm || id === 'sun' || this.take.calling(id))) {
      // A small finger following the chick can ask for another cheep without
      // making it jump back to the starting mark or repeating a contact sound.
      if (!this.calm && actor?.id === 'chick' && this.take.actionTime('chick') !== undefined && (this.aim?.left ?? 0) < 1.18 && this.aim?.zoom !== 1.23) {
        this.focus(id, 1.23, 0.85);
        this.sounds(sound, { volume: 0.5, rate: 1.12 });
        return true;
      }
      return false;
    }
    this.reply = null;
    const duration = this.calm ? 0.85 : id === 'sun' ? 2.63 : this.page === 1 ? 3.07 : 2.36;
    this.active.set(id, duration);
    if (!actor) {
      this.aim = null;
      this.peek = 1;
      this.greet(true);
      this.sounds(sound, { volume: 0.82 });
      return true;
    }
    if (this.calm) {
      this.sounds(sound, { volume: 0.86 });
      return true;
    }
    if (this.take.runTime !== undefined) {
      // The sheep and piglet already turn to watch in the wide shot.
      this.following = 0;
      this.focus(id, 1.085, 0.92);
      this.sounds(sound, { volume: 0.74 });
      return true;
    }
    const take = this.take.call(id, (name) => farmCues(this.sounds, actor, sound, name), onGround ? 'ground' : 'tap');
    if (take === 'horse-run') {
      this.aim = null;
      return true;
    }

    const zoom = this.frame.width < HIGH ? 1.2 : 1.05 + 0.115 * (1 - actor.hit[3] + actor.hit[1]);
    this.focus(id, zoom, duration - 0.42);
    // The chick answers after the long crow. A new touch takes priority.
    if (this.page === 2 && id === 'rooster') this.reply = { id: 'chick', left: 2.39 };
    if (this.page === 1) this.take.notice(id === 'cat' ? 'hen' : 'cat', id === 'cat' ? 0.38 : 0.14);
    if (this.page === 2 && id !== 'rooster') this.take.notice(id === 'chick' ? 'hen' : 'chick', 0.3);
    if (this.page === 3) this.take.notice(id === 'dog' ? 'duck' : 'dog', 0.28);
    if (this.page === 4) this.take.notice(id === 'sheep' ? 'pig' : 'sheep', 0.25);
    if (this.page === 5 && (id === 'sheep' || id === 'pig')) this.take.notice(id === 'pig' ? 'sheep' : 'pig', 0.22);
    return take === 'cat-wash' ? 'Purr!' : true;
  }

  beckon(id: string): void {
    if (this.calm || this.isBusy) return;
    const actor = FIELDS[this.page].cast.find((a) => a.id === id);
    if (actor) this.take.notice(actor.id, 0);
    else if (this.page < 5) this.greet();
  }

  look(at: readonly [number, number] | null): void {
    if (this.calm || this.isBusy) return;
    this.aim = at ? { x: at[0] * this.frame.width / 2, y: at[1] * HIGH / 2, zoom: 1.045, left: 1.15 } : null;
  }

  update(dt: number, time: number): void {
    this.timeOnPage += dt;
    for (const [id, left] of this.active) {
      if (left <= dt && !this.take.calling(id)) this.active.delete(id);
      else this.active.set(id, Math.max(0, left - dt));
    }
    if (this.reply && (this.reply.left -= dt) <= 0) {
      const { id } = this.reply;
      this.reply = null;
      if (!this.take.calling(id) && !this.calm) {
        this.take.call(id, () => [{ at: 0.12, run: () => this.sounds(this.calls.get(id)!, { volume: 0.47 }) }], 'answer');
        this.focus(id, 1.08, 1.25);
      }
    }
    if (!this.calm) this.take.update(dt);
    if (this.aim && (this.aim.left -= dt) <= 0) this.aim = null;
    const run = this.take.runTime;
    if (run !== undefined && this.following > 0) {
      this.following = Math.max(0, this.following - dt);
      const f = this.frame, [l, t, r, b] = horseAt(run);
      this.aim = { x: f.left + f.width * (l + r) / 2, y: f.top - f.height * (t + b) / 2, zoom: 1.17, left: 0.08 };
    } else if (run === undefined) this.following = 0;
    const { aim } = this;
    const zoom = aim?.zoom ?? 1;
    // Settle before the last page's group greeting. A lingering camera
    // transform makes a software compositor resample all five films at once.
    const rate = aim ? 5.7 : this.page === 5 ? 6.4 : 4.8;
    this.scale = pull(this.scale, zoom, rate, 1, dt);
    this.x = pull(this.x, (aim?.x ?? 0) * (1 - zoom), rate, 1, dt);
    this.y = pull(this.y, (aim?.y ?? 0) * (zoom - 1), rate, 1, dt);
    if (!aim && this.scale.at !== 1 && Math.abs(this.scale.at - 1) * Math.max(innerWidth, innerHeight) < 0.45) {
      this.scale = still(1);
      this.x = this.y = still(0);
    }

    const { page } = this;
    this.greeting += dt;
    const t = Math.min(1, this.greeting / 2.48);
    const arc = sin(PI * t) ** 2;
    const tilt = page === 3 ? 0.86 : 0.14;
    const roll = page === 5 ? 0 : tilt * sin(2 * PI * t) * arc;
    const ifAsleep = this.calm ? 0 : 0.055 * (1 + sin(time * 1.8));
    const breath = page < 5 ? arc + (1 - arc) * ifAsleep : 0;
    if (page === 5 && this.greeting < 2.6) this.lift = Math.max(this.lift, 0.45 * smoothstep(0, 2.35, this.greeting));
    if (page === 4) {
      const opens = (this.lastWord < 0 && this.timeOnPage > 1.6) || this.lastWord >= 7 || this.active.has('sun');
      this.peek = this.calm ? 1 : ease(this.peek, opens ? 1 : 0, 6.4, dt);
    }
    const wake = page === 5 ? 2 : page === 4 ? this.peek * (1 - arc) : 0;
    const blinkTime = this.timeOnPage % 11.7;
    const close = Math.min(Math.abs(blinkTime - 3.8), Math.abs(blinkTime - 8.9));
    const blink = this.calm || !wake ? 0 : 1 - smoothstep(0.025, 0.146, close);
    const look = run !== undefined ? Math.tanh((horseAt(run)[0] + horseAt(run)[2] - 0.868) * 4)
      : wake && aim ? Math.tanh((aim.x - this.frame.sunX) * 9) : 0;
    this.gaze = ease(this.gaze, look, 11, dt);
    const warmth = (this.lift + arc * 0.5).toFixed(3);
    if (this.warmth.style.opacity !== warmth) this.warmth.style.opacity = warmth;
    this.dawn.draw(this.lift + breath * 0.07, roll, wake, page === 5 ? arc * 0.45 : breath, blink, this.gaze);
  }

  render(solid = 1): void {
    if (!this.root.isConnected) this.behind.after(this.root);
    const value = String(solid);
    if (this.root.style.opacity !== value) this.root.style.opacity = value;
    const transform = 'translate(calc(var(--pixel) * ' + this.x.at.toFixed(5) + '), calc(var(--pixel) * ' + this.y.at.toFixed(5) + ')) scale(' + this.scale.at.toFixed(5) + ')';
    if (this.view.style.transform !== transform) this.view.style.transform = transform;
  }

  /** Reveal the next photograph underneath when there is no 3D book to turn. */
  fold(fraction: number, forward: boolean): void {
    const edge = (100 * fraction).toFixed(2) + '%';
    this.root.style.clipPath = fraction <= 0 ? '' : forward ? 'inset(0 ' + edge + ' 0 0)' : 'inset(0 0 0 ' + edge + ')';
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { left, top, width: w, height: h, sunX, sunY, radius } = this.frame;
    const scale = height / HIGH;
    const x = (u: number) => width / 2 + scale * (u * this.scale.at + this.x.at);
    const y = (v: number) => height / 2 + scale * (this.y.at - v * this.scale.at);
    const run = this.take.runTime;
    const box = (id: string, l: number, t: number, r: number, b: number): PickTarget => ({
      id, isSolid: () => true, depth: id === 'sun' ? 2 : id === 'horse' && run !== undefined ? 1.5 : 1,
      bounds: { left: x(l), right: x(r), top: y(t), bottom: y(b) },
    });
    const centre = sunY + radius * this.lift;
    return [box('sun', sunX - radius, centre + radius, sunX + radius, centre - radius),
      ...FIELDS[this.page].cast.map((actor) => {
        const { id } = actor;
        const [l, t, a, b] = touchBox(actor, this.take.actionTime(id));
        return box(id, left + w * l, top - h * t, left + w * a, top - h * b);
      })];
  }

  hide(): void {
    this.root.remove();
    this.root.style.clipPath = '';
    this.take.hide();
    this.aim = this.reply = null;
    this.lastWord = -1;
    this.timeOnPage = this.peek = this.lift = this.gaze = this.following = 0;
    this.greeting = Infinity;
    this.active.clear();
    this.scale = still(1);
    this.x = this.y = still(0);
  }

  dispose(): void {
    this.root.remove();
    this.take.dispose();
  }
}
