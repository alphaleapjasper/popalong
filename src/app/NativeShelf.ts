import { AudioEngine } from '../audio/AudioEngine';
import { clamp, smoothstep } from '../core/spring';
import { BRISK, Tempo } from '../core/tempo';
import { coverFile, filmFile, filmOf, isNativeBook, type NativeBook } from '../data/files';
import { LIBRARY } from '../data/library';
import type { BookDef } from '../data/types';
import { OPENERS } from '../film/openers';
import type { NativeShot } from '../film/Shot';
import { Hud } from '../ui/Hud';
import type { Snapshot } from './App';
import { fullScreenFor, NO_FULL_SCREEN, type FullScreen } from './FullScreen';
import { watchGestures } from './gestures';
import { Loop } from './loop';
import { isSavingData } from './connection';
import { Reader } from './Reader';
import './nativeShelf.css';

interface Preview { to: number; film?: NativeShot; progress: number }

const BOOKS = LIBRARY.filter(({ id }) => isNativeBook(id));
const coverOf = ({ cover }: BookDef): string => new URL(coverFile(cover), document.baseURI).href;

/**
 * Some browsers have WebGL completely disabled, even in software. The books that are made of photographs and films can still
 * be read there, with the same reader, gestures, sounds and buttons. Only those are on this shelf.
 */
export class NativeShelf {
  private readonly audio = new AudioEngine();
  private readonly calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private readonly hud: Hud;
  private readonly fullScreen: FullScreen;
  private reader: Reader;
  private book: BookDef = BOOKS[0]!;
  private readonly projector = { showing: null as NativeShot | null, solid: 0, isFading: false, film: (): NativeShot | null => this.projector.showing };
  private readonly pages = new Map<number, Promise<NativeShot>>();
  private readonly loop = new Loop((dt) => this.draw(dt || BRISK));
  private readonly tempo = new Tempo();
  private readonly leaf = document.createElement('div');
  private page = 0;
  private requested = 0;
  private time = 0;
  private pictures = 0;
  private drag = 0;
  private ahead = 0;
  private preview: Preview | null = null;
  private turn: { progress: number; from: number; to: number; film: NativeShot; previous: NativeShot | null } | null = null;

  constructor(private readonly canvas: HTMLCanvasElement, host: HTMLElement) {
    host.classList.add('native-shelf');
    this.leaf.className = 'native-leaf';
    this.leaf.hidden = true;
    canvas.after(this.leaf);
    this.hud = new Hud(host, BOOKS, {
      openBook: (id) => this.open(id), home: () => this.home(),
      tapPuppet: (id) => this.reader.tap(id), readAgain: () => this.reader.readAloud(),
      back: () => this.go(-1), next: () => this.go(1),
      toggleSound: () => { this.audio.setMuted(!this.audio.muted); this.hud.setMuted(this.audio.muted); },
      toggleFullScreen: () => void this.fullScreen.toggle().then((isDone) => { if (!isDone) this.hud.note(NO_FULL_SCREEN); }),
      tapWall: () => {}, previewBook: () => {},
    });
    this.hud.setMuted(this.audio.muted);
    this.fullScreen = fullScreenFor(this.hud);
    // The address of a cover is worked out here, before the styles in assets/ make something else of it.
    for (const book of BOOKS) host.querySelector<HTMLElement>(`[data-book="${book.id}"]`)?.style.setProperty('--cover', `url("${coverOf(book)}")`);
    this.reader = this.readerOf(this.book);
    watchGestures(canvas, {
      tap: (point) => { if (this.ready) this.reader.tapAt(point); },
      canDrag: () => this.ready,
      drag: (direction, progress) => this.pullPage(direction === 'forward' ? 1 : -1, progress),
      release: (speed) => {
        const by = this.drag < 0 ? -1 : 1;
        if (this.drag && Math.abs(this.drag) + speed * 0.12 > 0.28) this.go(by);
        this.drag = 0;
      },
    });
    const stir = (): void => { this.tempo.touch(true); this.loop.wake(); };
    window.addEventListener('focus', stir);
    for (const event of ['pointerup', 'keydown']) window.addEventListener(event, () => { this.audio.unlock(); stir(); }, { capture: true });
    window.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.fullScreen.isFull) this.home();
      if (e.key === 'ArrowRight') this.go(1);
      if (e.key === 'ArrowLeft') this.go(-1);
    });
    window.addEventListener('resize', () => {
      this.projector.showing?.resize(innerWidth, innerHeight);
      this.preview?.film?.resize(innerWidth, innerHeight);
      if (this.turn) {
        this.turn.film.resize(innerWidth, innerHeight);
        this.turn.previous?.resize(innerWidth, innerHeight);
      }
      this.hud.fitCaption();
      this.reader.placeButtons();
      stir();
    });
    window.addEventListener('popstate', () => this.followAddress());
    document.addEventListener('visibilitychange', () => {
      this.audio.setAsleep(document.hidden);
      if (document.hidden) this.loop.stop();
      else if (this.page) { this.tempo.touch(true); this.loop.start(); }
    });
  }

  private get ready(): boolean { return !!this.page && !this.turn && this.requested === this.page; }

  get snapshot(): Snapshot {
    return {
      scene: this.page ? 'reading' : this.requested ? 'opening' : 'shelf',
      ready: this.ready, open: this.page ? 1 : 0, page: this.page, settled: !this.turn,
      arriving: false, spreadsInBook: this.pages.size, textures: 0, shapes: 0, finery: 0,
      resting: this.tempo.resting, saying: this.audio.saying, pictures: this.pictures,
    };
  }

  async start(): Promise<void> {
    this.followAddress();
  }

  /** Shows what the address says: a book, or the shelf. */
  private followAddress(): void {
    const id = location.hash.slice(1);
    if (this.requested && id === this.book.id) return;
    const isBook = BOOKS.some((book) => book.id === id);
    if (this.requested || !isBook) this.close();
    if (isBook) this.open(id);
  }

  private readerOf(def: BookDef): Reader {
    return new Reader({ def, pageCount: def.spreads.length, spread: () => undefined, openAmount: 1 },
      { audio: this.audio, hud: this.hud, projector: this.projector, calm: this.calm });
  }

  private open(id: string): void {
    const book = BOOKS.find((one) => one.id === id);
    if (this.requested || !book) return;
    if (book !== this.book) {
      this.book = book;
      this.reader = this.readerOf(book);
    }
    if (location.hash !== `#${id}`) history.pushState({ book: id }, '', `#${id}`);
    this.hud.hideShelf();
    this.hud.showTravelling();
    void this.audio.playMusic(book.music);
    if (book.titleVoice) void this.audio.speak(book.titleVoice, 0.1);
    void this.request(1);
    this.audio.warm();
  }

  private home(): void {
    if (!this.requested) return;
    if (history.state?.book === this.book.id) history.back();
    else {
      history.replaceState(null, '', location.pathname + location.search);
      this.close();
    }
  }

  private close(): void {
    this.loop.stop();
    this.endPreview();
    this.turn = null;
    this.drag = this.page = this.requested = 0;
    this.leaf.hidden = true;
    this.hud.clearNote();
    this.reader.showPage(0);
    this.projector.showing = null;
    this.projector.solid = 0;
    this.keepNear(0);
    this.audio.hush();
    void this.audio.playMusic('music-shelf');
    this.hud.hideReader();
    this.hud.showShelf(this.book.id);
  }

  private go(by: 1 | -1): void {
    if (!this.ready) return;
    const next = this.page + by;
    if (next < 1 || next > this.book.spreads.length) this.home();
    else void this.request(next);
  }

  /** Uncover the actual next page under a finger. Keep the voice and buttons
   * on the current page until the reader lets go and commits to the turn. */
  private pullPage(by: 1 | -1, progress: number): void {
    if (!this.ready) return;
    this.drag = by * clamp(progress);
    const to = this.page + by;
    if (this.calm || to < 1 || to > this.book.spreads.length) return;
    if (this.preview?.to !== to) {
      this.endPreview();
      const preview: Preview = { to, progress: 0 };
      this.preview = preview;
      void this.load(to).then((film) => {
        if (this.preview !== preview || this.requested !== this.page) return;
        preview.film = film;
        film.resize(innerWidth, innerHeight);
        film.render();
        this.curl(preview.progress, by);
      }, () => { if (this.preview === preview) this.endPreview(); });
    }
    this.preview.progress = Math.abs(this.drag) * 0.65;
    this.curl(this.preview.film ? this.preview.progress : Math.min(0.07, this.preview.progress), by);
  }

  private endPreview(): void {
    if (!this.preview) return;
    this.preview.film?.hide();
    this.preview = null;
    this.projector.showing?.fold(0, true);
    this.leaf.hidden = true;
  }

  private load(page: number): Promise<NativeShot> {
    const cached = this.pages.get(page);
    if (cached) return cached;
    const name = filmOf(this.book.spreads[page - 1]!)!;
    const work = OPENERS[this.book.id as NativeBook](page, this.canvas, (part) => filmFile(name, part), (name, how) => void this.audio.effect(name, how));
    this.pages.set(page, work);
    work.catch(() => { if (this.pages.get(page) === work) this.pages.delete(page); });
    return work;
  }

  private keepNear(page: number): void {
    for (const [n, work] of this.pages) {
      if (page && Math.abs(page - n) < 2) continue;
      this.pages.delete(n);
      void work.then((film) => film.dispose(), () => {});
    }
    // Let the films on this page get a head start before competing for bandwidth.
    window.clearTimeout(this.ahead);
    if (page && page < this.book.spreads.length && !isSavingData()) {
      const prepareNext = (): void => {
        if (this.page !== page || this.requested !== page) return;
        if (this.projector.showing?.isBusy) this.ahead = window.setTimeout(prepareNext, 900);
        else void this.load(page + 1);
      };
      this.ahead = window.setTimeout(prepareNext, 3250);
    }
  }

  private async request(to: number): Promise<void> {
    if (!this.drag || this.preview?.to !== to) this.endPreview();
    const progress = this.preview?.film ? this.preview.progress : 0;
    this.requested = to;
    this.hud.clearNote();
    const work = this.load(to);
    try {
      const film = await work;
      if (this.pages.get(to) !== work || this.requested !== to) return;
      const previous = this.projector.showing;
      this.preview = null;
      film.calm = this.calm;
      film.resize(innerWidth, innerHeight);
      if (previous) {
        void this.audio.effect('page-turn');
        // Inserting after the stage places the incoming page *below* the current one.
        film.render();
      }
      this.turn = { progress, to, from: this.page, film, previous };
      this.tempo.touch(true);
      this.loop.start();
    } catch {
      if (this.requested !== to || (this.pages.has(to) && this.pages.get(to) !== work)) return;
      this.endPreview();
      this.leaf.hidden = true;
      this.requested = this.page || to;
      this.hud.note('The pictures could not be loaded. Check the connection.', { label: 'Try again', run: () => void this.request(to) });
    }
  }

  private curl(progress: number, direction: number): void {
    if (this.calm) return;
    this.leaf.hidden = progress >= 1 || progress <= 0;
    const fold = smoothstep(0, 1, progress);
    const side = direction > 0 ? 1 : -1;
    const edge = (side > 0 ? 1 - fold : fold) * innerWidth;
    const amount = Math.sin(Math.PI * progress);
    this.leaf.style.transform = 'translateX(' + edge + 'px) scaleX(' + side * amount + ')';
    this.leaf.style.opacity = String(Math.min(1, 4 * amount));
    const front = this.turn?.previous ?? (this.preview?.film && this.projector.showing);
    front?.fold(fold, side > 0);
  }

  private draw(dt: number): number | null {
    dt = Math.min(dt, 0.1);
    const { projector, turn } = this;
    this.time += dt;
    if (this.preview && !this.drag && this.requested === this.page) {
      this.preview.progress = Math.max(0, this.preview.progress - dt * 1.6);
      this.curl(this.preview.progress, this.preview.to - this.page);
      if (!this.preview.progress) this.endPreview();
    }
    if (turn) {
      turn.progress = clamp(turn.progress + dt / (this.calm ? 0.12 : turn.from ? 0.85 : 0.42));
      const t = turn.progress;
      if (turn.previous) {
        this.curl(t, turn.to - turn.from);
        if (this.page !== turn.to) turn.film.update(dt, this.time);
      }
      if ((!turn.from || t >= 0.5) && this.page !== turn.to) {
        this.page = turn.to;
        projector.showing = turn.film;
        this.reader.showPage(turn.to);
        this.hud.showReader();
        this.keepNear(turn.to);
      }
      projector.solid = turn.previous ? 1 : smoothstep(0, 1, t);
      if (t >= 1) {
        turn.previous?.hide();
        this.turn = null;
      }
    }
    projector.isFading = !!this.turn;
    projector.showing?.update(dt, this.time);
    this.reader.update(dt);
    projector.showing?.render(projector.solid);
    this.pictures++;
    return this.tempo.next(dt, {
      busy: !!this.audio.saying || this.reader.isBusy, quick: !!this.turn || !!this.preview || this.reader.isBusy || !!projector.showing?.isMoving,
      watching: !this.calm && document.hasFocus(), patience: document.hasFocus() ? 30 : 5,
    });
  }
}
