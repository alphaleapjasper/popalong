import { AudioEngine } from '../audio/AudioEngine';
import { clamp, smoothstep } from '../core/spring';
import { BRISK, Tempo } from '../core/tempo';
import { sunBook } from '../data/books/sun';
import { coverFile, filmFile, filmOf } from '../data/files';
import { Farm } from '../film/Farm';
import type { Morning } from '../film/farmLayout';
import { Hud } from '../ui/Hud';
import type { Snapshot } from './App';
import { watchGestures } from './gestures';
import { Loop } from './loop';
import { isSavingData } from './connection';
import { Reader } from './Reader';
import './nativeFarm.css';

interface Preview { to: number; film?: Farm; progress: number }

/**
 * Some browsers have WebGL completely disabled, even in software. Keep the farm
 * available there with the same reader, gesture recogniser, sound, controls and film.
 * The only shelf item here is the book that can run entirely without a 3D stage.
 */
export class NativeFarm {
  private readonly audio = new AudioEngine();
  private readonly calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private readonly hud: Hud;
  private readonly reader: Reader;
  private readonly projector = { showing: null as Farm | null, solid: 0, isFading: false, film: (): Farm | null => this.projector.showing };
  private readonly pages = new Map<number, Promise<Farm>>();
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
  private turn: { progress: number; from: number; to: number; film: Farm; previous: Farm | null } | null = null;

  constructor(private readonly canvas: HTMLCanvasElement, host: HTMLElement) {
    host.classList.add('native-shelf');
    // Resolve here, before the CSS in assets/ interprets a relative URL.
    const cover = new URL(coverFile(sunBook.cover), document.baseURI);
    host.style.setProperty('--cover', 'url("' + cover.href + '")');
    this.leaf.className = 'native-leaf';
    this.leaf.hidden = true;
    canvas.after(this.leaf);
    this.hud = new Hud(host, [sunBook], {
      openBook: () => this.open(), home: () => this.home(),
      tapPuppet: (id) => this.reader.tap(id), readAgain: () => this.reader.readAloud(),
      back: () => this.go(-1), next: () => this.go(1),
      toggleSound: () => { this.audio.setMuted(!this.audio.muted); this.hud.setMuted(this.audio.muted); },
      tapWall: () => {}, previewBook: () => {},
    });
    this.hud.setMuted(this.audio.muted);
    this.reader = new Reader({ def: sunBook, pageCount: sunBook.spreads.length, spread: () => undefined, openAmount: 1 },
      { audio: this.audio, hud: this.hud, projector: this.projector, calm: this.calm });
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
      if (e.key === 'Escape') this.home();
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
    window.addEventListener('popstate', () => location.hash === '#sun' ? this.open() : this.close());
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
    if (location.hash === '#sun') this.open();
    else this.close();
  }

  private open(): void {
    if (this.requested) return;
    if (location.hash !== '#sun') history.pushState({ book: 'sun' }, '', '#sun');
    this.hud.hideShelf();
    this.hud.showTravelling();
    void this.audio.playMusic(sunBook.music);
    if (sunBook.titleVoice) void this.audio.speak(sunBook.titleVoice, 0.1);
    void this.request(1);
    this.audio.warm();
  }

  private home(): void {
    if (!this.requested) return;
    if (history.state?.book === 'sun') history.back();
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
    this.hud.showShelf('sun');
  }

  private go(by: 1 | -1): void {
    if (!this.ready) return;
    const next = this.page + by;
    if (next < 1 || next > sunBook.spreads.length) this.home();
    else void this.request(next);
  }

  /** Uncover the actual next page under a finger. Keep the voice and buttons
   * on the current page until the reader lets go and commits to the turn. */
  private pullPage(by: 1 | -1, progress: number): void {
    if (!this.ready) return;
    this.drag = by * clamp(progress);
    const to = this.page + by;
    if (this.calm || to < 1 || to > sunBook.spreads.length) return;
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

  private load(page: number): Promise<Farm> {
    const cached = this.pages.get(page);
    if (cached) return cached;
    const name = filmOf(sunBook.spreads[page - 1]!)!;
    const work = Farm.open(page as Morning, this.canvas, (part) => filmFile(name, part), (name, how) => void this.audio.effect(name, how));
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
    if (page && page < sunBook.spreads.length && !isSavingData()) {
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
      busy: !!this.audio.saying || this.reader.isBusy, quick: !!this.turn || !!this.preview || this.reader.isBusy,
      watching: !this.calm && document.hasFocus(), patience: document.hasFocus() ? 30 : 5,
    });
  }
}
