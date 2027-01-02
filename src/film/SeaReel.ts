import { isSavingData } from '../app/connection';
import { clamp, smoothstep } from '../core/spring';
import type { Cover } from './Breeze';
import { CutOut, type Painter } from './CutOut';
import { actsOf, filesOf, PHOTO, type Box, type Extra, type Look, type Swimmer, type Take, type Water } from './seaLayout';

/** Something that happens at a moment of a film, on the film's own clock. */
export interface Cue {
  readonly at: number;
  readonly run: () => void;
}

interface Strip {
  readonly take: Take;
  readonly video: HTMLVideoElement;
  readonly url: string;
  /** Where the film is seen instead, if it is not shown as it is. */
  readonly painter?: Painter;
}

/** For somebody whose film has to be painted in a way of its own. */
export type PainterOf = (take: Take, video: HTMLVideoElement) => Painter | undefined;

interface Call {
  readonly swimmer: Extra;
  readonly take: Take;
  readonly strip: Strip;
  readonly cues: Cue[];
  readonly cuesOf: (take: string) => readonly Cue[];
  /** Whether a tap has been answered with this one. */
  isClaimed: boolean;
  stalled: number;
  last: number;
  suspended: boolean;
  /** Seconds of what they do at rest until they are in the pose in which this begins. Not a number once it has begun. */
  until: number;
  /** It goes on in the very pose in which they are held until it has begun. */
  isMatched: boolean;
}

/** What goes on without anybody asking for it. */
interface Rest {
  /** Nobody in particular, for scenery. */
  readonly swimmer?: Swimmer;
  readonly strip: Strip;
  runs: boolean;
  solid: number;
  /** Seconds until it happens again. */
  peace: number;
}

/** Seconds in which a film melts into the photograph, at its beginning and at its end. */
const [MELT_IN, MELT_OUT] = [0.18, 0.18];
/** The same for a film that goes on exactly where somebody is, where a longer one would show them twice. */
const SWITCH = 0.06;
/** Pixels of the photograph across which a film melts into it, and across which the photograph melts into the sky and the sea floor. */
const [SEAM, HEM] = [30, 108];
/** The same where a film already has the colours of the sky: just enough to hide a line. */
const HAIR = 4;
/** Whoever is called finishes the movement they are in within about this many seconds, but never faster than this. */
const [HURRY, FASTEST] = [0.5, 4];
/** After this long without a new picture, it is not coming. */
const PATIENCE = 5;

/**
 * The films of a page. Each of them is a small piece of the photograph around one animal, and begins and ends as the photograph
 * does. Nothing else ever moves, so everything else is as sharp as the photograph.
 */
export class SeaReel {
  private readonly strips = new Map<string, Strip>();
  private readonly calls = new Map<string, Call>();
  private readonly rests: readonly Rest[];
  /** Films that have not been fetched yet, one after the other. */
  private waiting: Strip[] = [];
  /** Who was touched last while everybody was busy in a scene. */
  private afterScene: (() => void) | null = null;
  private started = false;
  private readonly savingData = isSavingData();

  constructor(private readonly land: HTMLElement, private readonly layout: Water, private readonly file: (part: string) => string, private readonly painterOf?: PainterOf) {
    const { cast, extras = [], scenery = [] } = layout;
    const idle = (take: Take): Omit<Rest, 'swimmer'> => ({ strip: this.strip(take, true), runs: false, solid: 0, peace: take.pause ?? 0 });
    this.rests = [...scenery.map(idle), ...cast.map((swimmer) => ({ swimmer, ...idle(swimmer.rest) }))];
    for (const take of [...cast, ...extras].flatMap(actsOf)) if (!this.strips.has(take.name)) this.strip(take, false);
  }

  /** Every side melts, except where the photograph ends as well. */
  private melt([l, t, r, b]: Box): Record<string, string> {
    const share = (pixels: number, whole: number): string => `${((100 * pixels) / whole).toFixed(2)}%`;
    return {
      '--melt-left': share(l === 0 ? 0 : SEAM, r - l),
      '--melt-right': share(r === PHOTO.width ? 0 : SEAM, r - l),
      '--melt-top': share(t !== 0 ? SEAM : this.layout.isSkyMatched ? HAIR : HEM, b - t),
      '--melt-bottom': share(b === PHOTO.height ? HEM : SEAM, b - t),
    };
  }

  private strip(take: Take, isRest: boolean): Strip {
    const video = document.createElement('video');
    video.muted = video.defaultMuted = video.playsInline = true;
    video.preload = 'auto';
    video.disablePictureInPicture = true;
    video.loop = isRest && take.pause === undefined;
    // Loading a film sets its speed back to the default one.
    video.defaultPlaybackRate = video.playbackRate = take.pace ?? 1;
    video.dataset.take = take.name;
    video.dataset.motion = isRest ? 'rest' : 'call';
    const painter = this.painterOf?.(take, video) ?? (take.isCutOut ? new CutOut(video, take.box) : undefined);
    const seen = painter?.canvas ?? video;
    if (painter) video.className = 'sea-source';
    seen.className = isRest ? 'sea-rest' : 'sea-call';
    seen.dataset.take = take.name;
    const [l, t, r, b] = take.box;
    Object.assign(seen.style, {
      left: `${(l / PHOTO.width) * 100}%`, top: `${(t / PHOTO.height) * 100}%`,
      width: `${((r - l) / PHOTO.width) * 100}%`, height: `${((b - t) / PHOTO.height) * 100}%`,
    });
    for (const [name, value] of Object.entries(this.melt(take.box))) seen.style.setProperty(name, value);
    const strip = { take, video, url: this.file(`${take.name}.mp4`), painter };
    this.strips.set(take.name, strip);
    return strip;
  }

  private place(strip: Strip): void {
    SeaReel.show(strip, 0);
    this.land.append(strip.video, ...(strip.painter ? [strip.painter.canvas] : []));
  }

  private static take({ video, painter }: Strip): void {
    video.remove();
    painter?.canvas.remove();
  }

  private static show({ video, painter }: Strip, solid: number): void {
    const opacity = String(solid);
    if (video.style.opacity !== opacity) {
      video.style.opacity = opacity;
      if (painter) painter.canvas.style.opacity = opacity;
    }
    if (solid > 0) painter?.paint();
  }

  private fetch({ video, url }: Strip): void {
    if (!video.hasAttribute('src') || video.error) video.src = url;
  }

  /** What moves by itself is fetched first, and then what answers a tap. */
  preload(): void {
    if (this.started) return;
    this.started = true;
    document.addEventListener('visibilitychange', this.visibility);
    for (const { strip } of this.rests) this.fetch(strip);
    if (!this.savingData) this.waiting = filesOf(this.layout).flatMap((file) => this.strips.get(file.replace('.mp4', '')) ?? []);
  }

  /** Whether somebody is performing. */
  get isBusy(): boolean {
    return this.calls.size > 0;
  }

  /** The film in which everybody is, while it plays. Nobody does anything else meanwhile. */
  private get scene(): Call | undefined {
    return [...this.calls.values()].find(({ take }) => take.isScene);
  }

  /** Where the camera goes in the scene, and how far it is. Nothing while there is none. */
  get view(): { readonly who: string; readonly path: readonly Look[]; readonly time: number; readonly top?: number } | null {
    const call = this.scene;
    if (!call?.take.path) return null;
    const { path, top } = call.take;
    return { who: call.swimmer.id, path, time: call.strip.video.currentTime, ...(top === undefined ? {} : { top }) };
  }

  /** Every film that lies on the photograph, and how solid it is. */
  get covers(): Cover[] {
    const seen = [...this.rests.filter(({ runs }) => runs).map(({ strip }) => strip), ...[...this.calls.values()].map(({ strip }) => strip)];
    return seen.map(({ take: { box }, video }) => ({ box, solid: Number(video.style.opacity) || 0 }));
  }

  /** Seconds since somebody began their performance. */
  timeOf(id: string): number | undefined {
    return this.calls.get(id)?.strip.video.currentTime;
  }

  /** A performance that nobody asked for can still be somebody's turn, once. */
  claim(id: string): boolean {
    const call = this.calls.get(id);
    if (!call || call.isClaimed) return false;
    call.isClaimed = true;
    return true;
  }

  /** `cues` are asked for by the name of a film, because one film can be followed by another. */
  play(swimmer: Extra, take: Take, cuesOf: (take: string) => readonly Cue[], isClaimed: boolean): boolean {
    const strip = this.strips.get(take.name);
    if (!strip || this.calls.has(swimmer.id)) return false;
    if (this.scene) {
      if (isClaimed) this.afterScene = () => void this.play(swimmer, take, cuesOf, isClaimed);
      return false;
    }
    const call: Call = { swimmer, take, strip, cues: [...cuesOf(take.name)], cuesOf, isClaimed, stalled: 0, last: 0, suspended: false, until: this.untilPose(swimmer, take), isMatched: false };
    this.calls.set(swimmer.id, call);
    this.fetch(strip);
    SeaReel.show(strip, 0);
    if (Number.isNaN(call.until)) this.begin(call);
    // Whoever is touched answers at once, even if they have a movement to finish.
    else if (isClaimed) call.cues.shift()?.run();
    return true;
  }

  private restOf({ id }: Extra): Rest | undefined {
    return this.rests.find(({ swimmer }) => swimmer?.id === id);
  }

  /** How much of their resting film is left until somebody is in the pose in which a film begins. */
  private untilPose(swimmer: Extra, { beside, isFromMiddle }: Take): number {
    const rest = this.restOf(swimmer);
    if (beside || !rest?.runs || rest.solid < 1 || rest.strip.take.pause !== undefined) return NaN;
    const { duration, currentTime } = rest.strip.video;
    if (!Number.isFinite(duration)) return NaN;
    const left = ((isFromMiddle ? duration / 2 : duration) - currentTime + duration) % duration;
    return left < 0.1 || duration - left < 0.15 ? NaN : left;
  }

  /** Lets somebody finish their movement, quickly, so that nobody ever jumps from one pose to another. */
  private finish(call: Call): void {
    const video = this.restOf(call.swimmer)?.strip.video;
    const left = this.untilPose(call.swimmer, call.take);
    // It is there, or has just gone past it.
    if (!video || Number.isNaN(left) || left > call.until + 0.2) {
      if (video) {
        video.playbackRate = video.defaultPlaybackRate;
        video.pause();
        call.isMatched = true;
      }
      call.until = NaN;
      this.begin(call);
      return;
    }
    if (video.playbackRate === video.defaultPlaybackRate) video.playbackRate = clamp(left / HURRY, 1.25, FASTEST);
    call.until = left;
  }

  private begin(call: Call): void {
    const { video } = call.strip;
    if (video.currentTime > 0) video.currentTime = 0;
    this.place(call.strip);
    this.roll(call);
  }

  private roll(call: Call): void {
    call.suspended = document.hidden;
    if (call.suspended) return;
    void call.strip.video.play().catch(() => {
      if (this.calls.get(call.swimmer.id) !== call || call.suspended || !call.strip.video.paused) return;
      // The browser would rather not.
      this.goOn(call);
    });
  }

  /** Whatever follows, follows even if a film could not be played. The child at least hears an answer. */
  private goOn(call: Call): void {
    const { video } = call.strip;
    const { then } = call.take;
    if (!video.ended && !video.currentTime && !then) call.cues[0]?.run();
    this.stop(call);
    if (then) this.play(call.swimmer, then, call.cuesOf, call.isClaimed);
  }

  private stop({ swimmer, strip }: Call): void {
    strip.video.pause();
    SeaReel.take(strip);
    this.calls.delete(swimmer.id);
  }

  private readonly visibility = (): void => {
    for (const call of this.calls.values()) {
      if (!Number.isNaN(call.until)) continue;
      if (document.hidden) {
        call.suspended = true;
        call.strip.video.pause();
      } else if (call.suspended) this.roll(call);
    }
    for (const { runs, strip: { video } } of this.rests) {
      if (runs && document.hidden) video.pause();
      // Whoever is held in a pose stays there. Everybody else is woken by the next picture.
    }
  };

  /** Fetches the next film once the one before has arrived. */
  private fetchAhead(): void {
    const [next] = this.waiting;
    if (!next) return;
    const isFetching = [...this.strips.values()].some(({ video }) => video.networkState === HTMLMediaElement.NETWORK_LOADING && video.readyState < 4);
    if (isFetching) return;
    this.waiting = this.waiting.slice(1);
    this.fetch(next);
  }

  update(dt: number): void {
    this.preload();
    this.fetchAhead();
    for (const call of [...this.calls.values()]) this.updateCall(call, dt);
    if (this.afterScene && !this.scene) {
      const answer = this.afterScene;
      this.afterScene = null;
      answer();
    }
    for (const rest of this.rests) this.updateRest(rest, dt);
  }

  private updateCall(call: Call, dt: number): void {
    if (call.suspended) return;
    if (!Number.isNaN(call.until)) {
      this.finish(call);
      return;
    }
    const { video } = call.strip;
    call.stalled = call.last === video.currentTime ? call.stalled + dt : 0;
    call.last = video.currentTime;
    if (video.ended || video.error || call.stalled > PATIENCE) {
      this.goOn(call);
      return;
    }
    if (video.readyState < 2 || video.seeking || !Number.isFinite(video.duration)) return;
    while (call.cues.length && call.cues[0]!.at <= video.currentTime) call.cues.shift()!.run();
    SeaReel.show(call.strip, smoothstep(0, call.isMatched ? SWITCH : MELT_IN, video.currentTime) * smoothstep(0, MELT_OUT, video.duration - video.currentTime));
    if (call.take.isScene && video.currentTime > MELT_IN) this.takeOver(call);
  }

  /** Whoever was in the middle of something is in the scene now. What happens in the landscape beside it comes to its own end: it would vanish at a stroke. */
  private takeOver(scene: Call): void {
    const [left, top, right, bottom] = scene.take.box;
    const isCovered = ({ swimmer, take: { box: [l, t, r, b] } }: Call): boolean => this.layout.cast.some(({ id }) => id === swimmer.id) || (l >= left && t >= top && r <= right && b <= bottom);
    for (const other of [...this.calls.values()]) if (other !== scene && isCovered(other)) this.stop(other);
  }

  /** Nobody rests and performs at the same time. One film melts away while the other appears, and is not decoded any more. */
  private updateRest(rest: Rest, dt: number): void {
    const { video, take } = rest.strip;
    const call = this.scene ?? (rest.swimmer && this.calls.get(rest.swimmer.id));
    const isWanted = !call || !!call.take.beside;
    if (!rest.runs) {
      if (isWanted && (rest.peace -= dt) <= 0) this.runRest(rest);
      return;
    }
    if (video.ended || (!isWanted && !rest.solid)) {
      this.pauseRest(rest);
      return;
    }
    // Somebody who was held, but whose performance never came, moves on.
    if (isWanted && video.paused && !document.hidden) void video.play().catch(() => undefined);
    // Not before there is something to see. Whoever leaves can do so from the very first picture.
    if (isWanted && (video.readyState < 2 || video.seeking || !video.currentTime)) return;
    // It stays until the performance has really begun.
    const goes = !isWanted && call.strip.video.style.opacity !== '0';
    rest.solid = clamp(rest.solid + (goes ? -dt / MELT_IN : isWanted ? dt / MELT_IN : 0));
    // What happens only now and then has to melt back into the photograph.
    const leaving = take.pause === undefined ? 1 : smoothstep(0, MELT_OUT, video.duration - video.currentTime);
    SeaReel.show(rest.strip, rest.solid * leaving);
  }

  private pauseRest(rest: Rest): void {
    const { video, take } = rest.strip;
    Object.assign(rest, { runs: false, solid: 0, peace: take.pause ?? 0 });
    video.pause();
    video.playbackRate = video.defaultPlaybackRate;
    SeaReel.take(rest.strip);
  }

  private runRest(rest: Rest): void {
    const { video } = rest.strip;
    rest.runs = true;
    this.fetch(rest.strip);
    if (video.currentTime > 0) video.currentTime = 0;
    this.place(rest.strip);
    if (!document.hidden) void video.play().catch(() => undefined);
  }

  hide(): void {
    this.started = false;
    this.afterScene = null;
    this.waiting = [];
    document.removeEventListener('visibilitychange', this.visibility);
    for (const call of [...this.calls.values()]) this.stop(call);
    for (const rest of this.rests) Object.assign(rest, { runs: false, solid: 0, peace: rest.strip.take.pause ?? 0 });
    // Other pages need the decoders, even while this one is remembered.
    for (const strip of this.strips.values()) {
      const { video } = strip;
      SeaReel.take(strip);
      if (!video.hasAttribute('src')) continue;
      video.pause();
      video.removeAttribute('src');
      video.load();
    }
  }
}
