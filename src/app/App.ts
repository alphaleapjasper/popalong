import { Quaternion, Vector3 } from 'three';
import { ACTS } from '../acts';
import { AudioEngine } from '../audio/AudioEngine';
import { Errands, type Errand } from '../core/errands';
import { readableInks } from '../core/inks';
import { bookFormat } from '../core/layout';
import type { TurnDirection } from '../core/leaves';
import type { Bounds, Point } from '../core/pick';
import { PrintQueue } from '../core/print-queue';
import { BRISK, Tempo } from '../core/tempo';
import { roleOf } from '../data/bookcase';
import { findBook, LIBRARY } from '../data/library';
import { castModels, filmFiles, filmOf, isNative, isNativeBook, placeFiles, spreadModels, type FilmName } from '../data/files';
import { Projector } from '../film/Projector';
import type { BookDef, BookId, LightMood } from '../data/types';
import { ArtLoader } from '../scene/art';
import { Book } from '../scene/Book';
import { Shelf } from '../scene/Shelf';
import { Show } from '../scene/Show';
import { Sparkles } from '../scene/Sparkles';
import { drawing } from '../scene/matter';
import { Stage } from '../scene/Stage';
import { loadSurfaces } from '../scene/surfaces';
import type { Chore } from '../scene/Wall';
import { Hud } from '../ui/Hud';
import { fullScreenFor, NO_FULL_SCREEN, type FullScreen } from './FullScreen';
import { Flight, type Landing } from './flight';
import { watchGestures, type Gestures } from './gestures';
import { Loop } from './loop';
import { isSavingData, keepBook } from './offline';
import { Reader } from './Reader';

type Scene = 'shelf' | 'opening' | 'reading' | 'closing' | 'returning';

/** What the child is reading. Everything on screen can be rebuilt from this. */
interface Visit {
  readonly id: BookId;
  readonly page: number;
}

interface OpenBook {
  readonly book: Book;
  readonly reader: Reader;
}

export interface Snapshot {
  readonly scene: Scene;
  readonly page: number;
  readonly open: number;
  readonly settled: boolean;
  /** Whether everybody on the current page is up and about. */
  readonly ready: boolean;
  /** Whether pictures for the bookcase are still being fetched. */
  readonly arriving: boolean;
  readonly spreadsInBook: number;
  /** What the graphics chip is holding. */
  readonly textures: number;
  readonly shapes: number;
  /** How much finery the device is managing, from 0 (everything) to 3. */
  readonly finery: number;
  /** Whether everything has come to rest, and nothing is being drawn. */
  readonly resting: boolean;
  /** Pictures drawn so far. */
  readonly pictures: number;
  /** The clip being spoken. */
  readonly saying: string | null;
}

const SHELF_MOOD: LightMood = { room: '#e2dccc', sky: '#7ca6d2', ground: '#6c5a44', key: '#ffeacc', ambient: 1.05, keyPower: 3.3 };
/** By the bottom of the bookcase it is nearly bedtime. */
const BEDTIME_MOOD: LightMood = { room: '#4c4a62', sky: '#2c3658', ground: '#3c2c22', key: '#ffc890', ambient: 1.1, keyPower: 1.9 };
const FLIGHT_SECONDS = 0.95;
const CURTAIN_SECONDS = 0.45;
/** The book swoops this share of the way towards the reader, which keeps it in front of the wall. */
const SWOOP = 0.27;
/** On the way home the wall drops back in once the book has come far enough forward. */
const WALL_RETURNS_AT = 0.46;
/** A page must be at least this far open before it can be turned again. */
const TURNABLE = 0.35;
/** Springs stay steady as long as time moves in steps no bigger than this. */
const MAX_STEP = 0.05;
/** However slow the computer is, no more than this much time passes between two pictures. */
const MAX_FRAME = 0.3;
/** A page lies this far open before its film begins. */
const FILM_FROM = 0.55;
const RESIZE_PAUSE_MS = 160;
/** Pictures fetched at once for parts of the bookcase nobody is looking at yet. */
const ERRANDS_AT_ONCE = 3;
/** Once the bookcase has been still this long, the reader is probably choosing a book. */
const CHOOSING_AFTER = 0.5;
/** Seconds without anybody touching anything before the picture comes to rest: at the bookcase, and in a book. */
const PATIENCE = { shelf: 15, reading: 30 };
/** The same, for readers who prefer less movement, and while the reader is busy with another window. */
const CALM_PATIENCE = { shelf: 4, reading: 12 };
const PATIENCE_ELSEWHERE = 5;
/** Once everything has been at rest for this long, the music stops too. A laptop cannot go to sleep while it is playing. */
const DOZE_AFTER_MS = 60_000;
const TABLE = new Vector3();
const NO_CONNECTION = 'The pictures could not be loaded. Check the connection.';

const ignore = (): void => undefined;

/** The whole experience: a shelf of books, and one book open on the table. */
export class App {
  private readonly errands = new Errands(ERRANDS_AT_ONCE);
  private readonly press: PrintQueue<() => void>;
  private readonly art: ArtLoader;
  private readonly audio = new AudioEngine();
  private readonly sparkles = new Sparkles();
  private readonly calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  private readonly stage: Stage;
  private readonly projector: Projector;
  private readonly hud: Hud;
  private readonly fullScreen: FullScreen;
  private readonly gestures: Gestures;
  private readonly tempo = new Tempo();
  /** Draws the pictures, and stops when there is nothing new to see. */
  readonly loop: Loop;
  private pictures = 0;
  private dozeTimer = 0;
  /** Surfaces are still being fetched, and everything looks better with them. */
  private dressing = false;
  private shelf: Shelf | null = null;
  private books: readonly Book[] = [];

  private scene: Scene = 'shelf';
  private visit: Visit | null = null;
  private open: OpenBook | null = null;
  /** A book that is off the shelf but not open, on its way out or home. */
  private travelling: Book | null = null;
  private flight: { readonly path: Flight; readonly land: () => void } | null = null;
  /** Goes up whenever plans change, so anything still waiting knows to give up. */
  private journey = 0;

  private layouts: Promise<void> = Promise.resolve();
  private rebuilding = false;
  private laidOutFor = '';
  private resizeTimer = 0;
  private leaving = false;
  /** The book is coming home because its pictures would not load. */
  private bringsBadNews = false;
  private shownPage = 0;
  /** 0 shows the shelf, 1 has it fully lifted away. */
  private curtain = 0;
  /** Seconds between pictures, lately. */
  private usualFrame = 0.016;
  private time = 0;
  private lastScroll = -1;
  private stillFor = 0;

  constructor(canvas: HTMLCanvasElement, host: HTMLElement) {
    this.stage = new Stage(canvas, SHELF_MOOD);
    const { renderer } = this.stage;
    this.press = new PrintQueue({
      print: (job) => job(),
      nextFrame: (run) => window.requestAnimationFrame(run),
      working: () => !renderer.getContext().isContextLost(),
    });
    this.art = new ArtLoader(this.press, (texture) => renderer.initTexture(texture));
    // Bark, brick and everything else things are made of. Until a surface arrives, it is smooth.
    if (!drawing.byHand) {
      this.dressing = true;
      void loadSurfaces((job) => this.press.add(job), ['wood', 'paper', 'cloth', 'leaf', 'bark', 'fur']).finally(() => {
        this.dressing = false;
        this.stir();
      });
    }
    this.art.setAnisotropy(Math.min(8, renderer.capabilities.getMaxAnisotropy()));
    canvas.addEventListener('webglcontextlost', () => this.art.lose());
    canvas.addEventListener('webglcontextrestored', () => {
      this.stage.dressSet();
      this.art.reprint();
      this.projector.resetGraphics();
      if (this.open && this.scene === 'reading') this.fetchPage(this.open, this.open.book.current);
      this.stir();
    });
    this.stage.calm = this.calm.matches;
    this.projector = new Projector(renderer, (name, how) => void this.audio.effect(name, how));
    this.projector.calm = this.calm.matches;
    this.stage.film = this.projector;
    this.stage.scene.add(this.sparkles.root);
    this.hud = new Hud(host, LIBRARY, {
      openBook: (id) => void this.openBook(id),
      previewBook: (id) => this.previewBook(id),
      tapWall: (point) => this.tapWall(point),
      home: () => this.leave(),
      next: () => this.turn(1),
      back: () => this.turn(-1),
      readAgain: () => this.open?.reader.readAloud(),
      toggleSound: () => this.toggleSound(),
      toggleFullScreen: () => void this.toggleFullScreen(),
      tapPuppet: (id) => this.open?.reader.tap(id),
    });
    this.hud.setMuted(this.audio.muted);
    this.fullScreen = fullScreenFor(this.hud);
    this.gestures = watchGestures(canvas, {
      tap: (point) => this.open?.reader.tapAt(point),
      canDrag: () => this.scene === 'reading',
      drag: (direction, progress, from) => this.dragPage(direction, progress, from),
      release: (speed) => this.open?.book.release(speed),
    });
    this.loop = new Loop((took) => this.frame(took));
    this.listen();
  }

  /** The state of play, for tests. */
  get snapshot(): Snapshot {
    const book = this.open?.book;
    return {
      scene: this.rebuilding ? 'opening' : this.scene,
      page: book?.current ?? 0,
      open: book?.openAmount ?? 0,
      settled: book?.settled ?? true,
      ready: (book && this.filmOf(book, book.current) ? this.projector.solid === 1 && !this.projector.isFading : book?.spread(book.current)?.isUp) ?? false,
      arriving: this.errands.busy,
      spreadsInBook: book?.loadedSpreads ?? 0,
      textures: this.stage.renderer.info.memory.textures,
      shapes: this.stage.renderer.info.memory.geometries,
      finery: this.stage.finery,
      saying: this.audio.saying,
      resting: this.tempo.resting,
      pictures: this.pictures,
    };
  }

  /** Resolves when the shelf is ready to be used. */
  async start(): Promise<void> {
    void this.audio.playMusic('music-shelf');
    const wanted = this.bookInAddress();
    await this.layOut(wanted);
    this.press.takeTurns();
    this.loop.start();
    if (wanted) void this.openBook(wanted);
  }

  private listen(): void {
    const unlock = (): void => this.audio.unlock();
    for (const type of ['pointerup', 'keydown'] as const) window.addEventListener(type, unlock, { capture: true });
    document.addEventListener('visibilitychange', () => {
      this.audio.setAsleep(document.hidden);
      if (!document.hidden) this.stir();
    });
    // Anything the reader does wakes everybody up. Moving the mouse only turns heads, so there is no hurry about it.
    for (const type of ['pointerdown', 'pointerup', 'click', 'wheel', 'touchmove', 'keydown', 'scroll', 'focus', 'resize', 'popstate'] as const) window.addEventListener(type, () => this.stir(), { capture: true, passive: true });
    window.addEventListener('pointermove', () => this.stir(false), { capture: true, passive: true });
    window.addEventListener('popstate', () => this.followAddress());
    window.addEventListener('keydown', (event) => {
      if (!this.visit) {
        this.scrollByKey(event);
        return;
      }
      if (event.key === 'ArrowRight') this.turn(1);
      else if (event.key === 'ArrowLeft') this.turn(-1);
      else if (event.key === 'Escape' && !this.fullScreen.isFull) this.leave();
    });
    window.addEventListener('resize', () => {
      window.clearTimeout(this.resizeTimer);
      this.resizeTimer = window.setTimeout(() => {
        // One at a time: a tablet turned twice must not rebuild the shelf twice at once.
        this.layouts = this.layouts.then(() => this.relayOut()).catch(() => this.hud.note(NO_CONNECTION));
      }, RESIZE_PAUSE_MS);
    });
  }

  // --- the address bar ------------------------------------------------------------------------

  private bookInAddress(): BookId | undefined {
    return findBook(location.hash.slice(1))?.id;
  }

  private followAddress(): void {
    this.leaving = false;
    const wanted = this.bookInAddress();
    if (!wanted) this.closeBook();
    else if (!this.visit) void this.openBook(wanted);
  }

  /** Puts the book away by going back, so visits never pile up in the browser history. */
  private leave(): void {
    if (this.leaving || !this.visit) return;
    if ((history.state as { book?: string } | null)?.book) {
      this.leaving = true;
      history.back();
      return;
    }
    history.replaceState(null, '', location.pathname + location.search);
    this.closeBook();
  }

  // --- layout ---------------------------------------------------------------------------------

  /** `showing` is the book to have in view. */
  private async layOut(showing?: BookId): Promise<void> {
    const { innerWidth: width, innerHeight: height } = window;
    this.laidOutFor = `${width}x${height}`;
    const books = LIBRARY.map((def) => new Book(def, width / height, this.art, this.stage.detail));
    const format = books[0]?.format;
    if (!format) return;
    this.stage.resize(width, height, format, this.hud.clearMargins(height));
    const shelf = new Shelf(this.art.folder(), { width, height }, this.calm.matches);
    shelf.build(books, this.stage.camera, this.stage.lensShift, this.hud.heroHeight);
    // What is in view has to look right straight away. The rest can wait its turn.
    const scroll = showing ? shelf.scrollFor(showing) : 0;
    const { chores } = shelf;
    const isUrgent = ({ essential, top, bottom }: Chore): boolean => essential && bottom > scroll && top < scroll + height;
    await Promise.all(chores.filter(isUrgent).map((chore) => chore.run()));

    // Only now swap the new things in, so the screen is never empty.
    for (const book of this.books) book.dispose();
    this.shelf?.dispose();
    this.books = books;
    this.shelf = shelf;
    this.stage.scene.add(shelf.root);
    shelf.lift(this.curtain);
    this.sculptTitle(shelf);
    this.hud.placeBooks(shelf.measureBooks((book, at) => this.outlineOf(book, at)), shelf.height);
    this.hud.scrollTo(scroll);
    this.followScroll();
    this.errands.clear();
    this.errands.add([
      ...chores.filter((chore) => !isUrgent(chore)).map((chore) => ({ run: chore.run, rank: () => this.awayFrom(chore) })),
      ...books.map(({ def }) => this.firstPageErrand(def, shelf)),
    ]);
  }

  /** Printed letters stand in for the title until the wooden ones are ready. */
  private sculptTitle(shelf: Shelf): void {
    this.hud.setTitleSculpted(false);
    shelf.raiseTitle(this.hud.titleRoom).then(() => {
      if (this.shelf === shelf) this.hud.setTitleSculpted(true);
      this.stir();
    }, ignore);
  }

  /** How far a part of the bookcase is from where the reader is looking, in pixels. */
  private awayFrom({ top, bottom, essential }: Chore): number {
    const looking = this.hud.scrolled + this.stage.height / 2;
    return Math.max(0, top - looking, looking - bottom) + (essential ? 0 : this.stage.height / 2);
  }

  /** Has the first page of a book waiting by the time it is tapped. Only for books the reader has stopped to look at. */
  private firstPageErrand(def: BookDef, shelf: Shelf): Errand {
    const rank = (): number => {
      const away = Math.abs(shelf.scrollFor(def.id) - this.hud.scrolled);
      const isChoosing = this.scene === 'shelf' && this.stillFor > CHOOSING_AFTER && !isSavingData();
      return isChoosing && away < this.stage.height / 2 ? away + this.stage.height : Infinity;
    };
    return { run: () => this.fetchFirstPage(def), rank };
  }

  private async fetchFirstPage({ spreads: [first] }: BookDef): Promise<void> {
    if (!first) return;
    const film = this.filmFor(first);
    if (film && isNative(film)) {
      // Keep the decoded photograph and the same local movie URLs for opening.
      // This also works when the connection disappears after choosing a book.
      const shot = await this.projector.prepare(film);
      shot?.preload?.();
      return;
    }
    if (film) {
      await Promise.all(filmFiles(film).map((url) => fetch(url).then((response) => response.blob()).catch(() => undefined)));
      return;
    }
    const place = drawing.byHand ? [] : placeFiles(first.scenery, bookFormat(this.stage.width / this.stage.height).name);
    // The browser keeps the picture of the place for when it is asked for.
    const looks = place.map((url) => fetch(url).then((response) => response.blob()).catch(() => undefined));
    await Promise.all([this.art.fetchAhead(place.length ? castModels(first) : spreadModels(first)), ...looks]);
  }

  /** Rebuilds for a new screen shape, then carries on from the same page. */
  private async relayOut(): Promise<void> {
    if (this.laidOutFor === `${window.innerWidth}x${window.innerHeight}`) return;
    this.rebuilding = true;
    this.changePlans();
    this.audio.hush();
    const showing = this.visit?.id ?? (this.hud.scrolled > 0 ? this.shelf?.nearest : undefined);
    this.open = null;
    this.stage.visit(null);
    this.travelling = null;
    this.sparkles.clear();
    try {
      await this.layOut(showing);
    } finally {
      this.rebuilding = false;
      this.stir();
    }
    const { visit } = this;
    const book = this.books.find((b) => b.def.id === visit?.id);
    this.curtain = book ? 1 : 0;
    if (!visit || !book) {
      this.arriveHome();
      return;
    }
    this.stage.scene.attach(book.root);
    const spot = this.tableSpot(book);
    book.root.position.copy(spot.position);
    book.root.quaternion.copy(spot.turn);
    book.root.scale.setScalar(spot.scale);
    this.startReading(book, visit.page);
  }

  // --- the bookcase ---------------------------------------------------------------------------

  /** Keeps the paper bookcase in step with the page the browser is scrolling. */
  private followScroll(): void {
    const { shelf } = this;
    if (!shelf) return;
    const { scrolled } = this.hud;
    shelf.scrollTo(scrolled);
    this.hud.moveTitle(scrolled);
    if (this.scene === 'shelf') this.stage.setMoodBetween(SHELF_MOOD, BEDTIME_MOOD, shelf.day);
  }

  private scrollByKey(event: KeyboardEvent): void {
    const steps: Readonly<Record<string, number>> = { ArrowDown: 0.4, ArrowUp: -0.4, PageDown: 0.85, PageUp: -0.85, Home: -99, End: 99 };
    const step = steps[event.key];
    if (step === undefined || this.scene !== 'shelf') return;
    event.preventDefault();
    this.hud.scrollTo(this.hud.scrolled + step * window.innerHeight, !this.calm.matches);
  }

  /** Notices when the reader stops scrolling, which is when they start choosing. */
  private watchForChoosing(dt: number): void {
    const { scrolled } = this.hud;
    const before = this.stillFor;
    this.stillFor = scrolled === this.lastScroll ? before + dt : 0;
    this.lastScroll = scrolled;
    if (before <= CHOOSING_AFTER && this.stillFor > CHOOSING_AFTER) this.errands.nudge();
  }

  private previewBook(id: BookId): void {
    this.shelf?.excite(id);
    const def = findBook(id);
    if (def && !isSavingData()) this.fetchFirstPage(def).catch(ignore);
  }

  /** The characters around the bookcase like to be tapped too. */
  private tapWall(point: Point): void {
    if (this.scene !== 'shelf') return;
    if (this.shelf?.tapTitle(point.x, point.y)) {
      void this.audio.effect('pop', { rate: 0.85 + (point.x / this.stage.width) * 0.6 });
      return;
    }
    const friend = this.shelf?.tapFriend(point.x, point.y);
    if (!friend) return;
    const role = roleOf(friend.art);
    void this.audio.effect(role?.puppet.sound ?? 'tap');
    if (role) this.hud.burst(role.puppet.word, point.x, point.y - this.hud.scrolled - 40, readableInks(role.book));
  }

  /** Where a closed book is on the page, when the page is scrolled down by so many pixels. */
  private outlineOf(book: Book, scroll: number): Bounds {
    const { camera, width, height } = this.stage;
    const { pageWidth, pageDepth } = book.format;
    const corner = new Vector3();
    const points = [0, pageWidth + 0.07].flatMap((x) =>
      [-1, 1].map((side) => {
        corner.set(x, book.thickness, (side * (pageDepth + 0.14)) / 2);
        book.root.localToWorld(corner).project(camera);
        return { x: ((corner.x + 1) / 2) * width, y: ((1 - corner.y) / 2) * height };
      }),
    );
    const xs = points.map((p) => p.x);
    const ys = points.map((p) => p.y);
    return { left: Math.min(...xs), right: Math.max(...xs), top: Math.min(...ys) + scroll, bottom: Math.max(...ys) + scroll };
  }

  // --- opening --------------------------------------------------------------------------------

  /** Abandons whatever was in progress and returns a ticket for the new plan. */
  private changePlans(): number {
    this.gestures.cancel();
    this.flight = null;
    this.journey += 1;
    return this.journey;
  }

  private async openBook(id: BookId): Promise<void> {
    await this.layouts;
    const book = this.books.find((b) => b.def.id === id);
    if (this.scene !== 'shelf' || this.visit || !book) return;
    const journey = this.changePlans();
    this.errands.pause(); // The book gets the whole connection to itself.
    this.scene = 'opening';
    this.visit = { id, page: 1 };
    this.travelling = book;
    this.hud.hideShelf();
    this.hud.showTravelling();
    void this.audio.playMusic(book.def.music);
    if (book.def.titleVoice) void this.audio.speak(book.def.titleVoice, 0.1);
    if (this.bookInAddress() !== id) history.pushState({ book: id }, '', `#${id}`);

    this.stage.scene.attach(book.root);
    this.stage.setMood(book.def.spreads[0]?.mood ?? SHELF_MOOD);
    // The page can only pop up once everybody on it has arrived.
    const paper = this.prepare(book, 1);
    if (isNativeBook(id)) this.audio.warm();
    const [delivery] = await Promise.allSettled([paper, this.fly(book, this.tableSpot(book))]);
    if (journey !== this.journey) return;
    if (delivery.status === 'rejected') {
      this.bringsBadNews = true;
      this.leave();
      return;
    }
    this.startReading(book, 1);
  }

  /** Glides a book through the air. Resolves when it lands, however long the frames take. */
  private fly(book: Book, to: Landing): Promise<void> {
    return new Promise((land) => {
      const swoop = this.stage.camera.position.clone().multiplyScalar(SWOOP);
      this.flight = { path: new Flight(book.root, to, FLIGHT_SECONDS, swoop), land };
    });
  }

  /** The middle of a closed book sits where the gutter of the open one will be. */
  private tableSpot(book: Book): Landing {
    return { position: new Vector3(-book.format.pageWidth / 2, 0, 0), turn: new Quaternion(), scale: 1 };
  }

  private startReading(book: Book, page: number): void {
    this.scene = 'reading';
    this.travelling = null;
    const { stage, audio, hud, sparkles } = this;
    const reader = new Reader(book, {
      stage, audio, hud, sparkles, projector: this.projector, calm: this.calm.matches,
      show: (world, index, shout) => new Show(world, ACTS[book.def.id][index] ?? {}, { stage, audio, sparkles, shout }),
    });
    this.open = { book, reader };
    if (!this.calm.matches) sparkles.warmUp();
    book.setScale(stage.pixelsPerUnit);
    book.turnTo(page);
    keepBook(book.def);
    this.shownPage = page;
    hud.hideShelf();
    hud.showReader();
    this.arriveAt(page);
    void audio.effect('page-turn');
  }

  // --- closing --------------------------------------------------------------------------------

  private closeBook(): void {
    if (!this.visit) return;
    this.visit = null;
    this.gestures.cancel();
    this.audio.hush();
    this.stage.visit(null);
    this.hud.hideReader();
    this.stage.setMoodBetween(SHELF_MOOD, BEDTIME_MOOD, this.shelf?.day ?? 0);
    void this.audio.playMusic('music-shelf');
    if (this.rebuilding) return; // The new shelf will notice that nobody is reading any more.
    if (this.open) {
      this.open.reader.stopShow();
      this.scene = 'closing';
      this.open.book.turnTo(0);
      void this.audio.effect('page-turn');
    } else if (this.travelling) {
      this.sendHome(this.travelling);
    }
  }

  private sendHome(book: Book): void {
    const journey = this.changePlans();
    this.scene = 'returning';
    this.open = null;
    this.travelling = book;
    const landing = this.seatOf(book);
    if (!landing) {
      this.arriveHome();
      return;
    }
    void this.fly(book, landing).then(() => {
      if (journey !== this.journey) return;
      book.putAway();
      this.shelf?.reseat(book);
      this.arriveHome(book.def.id);
    });
  }

  /** Tries the book in its place on the shelf to find out where it has to fly to. */
  private seatOf(book: Book): Landing | null {
    const { shelf } = this;
    if (!shelf?.holderOf(book)) return null;
    const { root } = book;
    const from = { position: root.position.clone(), turn: root.quaternion.clone(), scale: root.scale.clone() };
    shelf.lift(0);
    shelf.reseat(book);
    shelf.root.updateMatrixWorld(true);
    const landing = {
      position: root.getWorldPosition(new Vector3()),
      turn: root.getWorldQuaternion(new Quaternion()),
      scale: root.scale.x,
    };
    this.stage.scene.add(root);
    root.position.copy(from.position);
    root.quaternion.copy(from.turn);
    root.scale.copy(from.scale);
    this.drawCurtain(0);
    return landing;
  }

  private arriveHome(from?: BookId): void {
    this.scene = 'shelf';
    this.errands.resume();
    this.travelling = null;
    this.hud.hideReader();
    this.hud.showShelf(from);
    if (this.bringsBadNews) this.hud.note(NO_CONNECTION);
    this.bringsBadNews = false;
  }

  // --- turning pages --------------------------------------------------------------------------

  private turn(by: 1 | -1): void {
    const book = this.open?.book;
    // Lets a hurried child skip ahead, but only once the page being turned is on its way.
    if (this.scene !== 'reading' || !book || book.openAmount < TURNABLE) return;
    this.gestures.cancel();
    const page = book.current + by;
    if (page < 1 || page > book.pageCount) this.leave();
    else book.turnTo(page);
  }

  private dragPage(direction: TurnDirection, progress: number, from: Point): void {
    const book = this.open?.book;
    if (!book || this.scene !== 'reading') return;
    if (direction === 'forward' && book.current >= book.pageCount) return;
    this.prepare(book, book.current + (direction === 'forward' ? 1 : -1)).catch(ignore);
    const held = this.stage.pointOnPage(from.x, from.y);
    if (held) book.grab = Math.max(-1, Math.min(1, held.z / (book.format.pageDepth / 2)));
    book.drag(direction, progress);
  }

  /** Runs whenever the book heads for another page, however it got there. */
  private arriveAt(page: number): void {
    const { open } = this;
    if (!open) return;
    this.visit = { id: open.book.def.id, page };
    this.hud.clearNote();
    open.reader.showPage(page);
    this.fetchPage(open, page);
  }

  private fetchPage(open: OpenBook, page: number): void {
    const stillHere = (): boolean => this.open === open && open.book.current === page;
    this.prepare(open.book, page).then(
      () => {
        if (!stillHere()) return;
        this.stir();
        this.hud.clearNote();
        // Behind a film there is nothing to see, so the last place can stay until the next one.
        if (!this.filmOf(open.book, page)) this.stage.visit(open.book.spread(page)?.place ?? null);
        open.book.forgetFarFrom(page);
        const near = [page + 1, page - 1];
        this.projector.keepOnly([page, ...near].flatMap((number) => this.filmOf(open.book, number) ?? []));
        for (const number of near) this.prepare(open.book, number).catch(ignore);
      },
      () => {
        if (stillHere()) this.hud.note(NO_CONNECTION, { label: 'Try again', run: () => this.fetchPage(open, page) });
      },
    );
  }

  /** The film of a page, if it has one and this device can show it. */
  private filmOf(book: Book, number: number): FilmName | null {
    const def = book.def.spreads[number - 1];
    return def ? this.filmFor(def) : null;
  }

  private filmFor(spread: { scenery: string }): FilmName | null {
    const film = filmOf(spread);
    return this.stage.canFilm || isNative(film) ? film : null;
  }

  /** Has a page waiting: as a pop-up, or as a film. */
  private async prepare(book: Book, number: number): Promise<void> {
    const film = this.filmOf(book, number);
    if (!film) return book.prepareSpread(number);
    const shot = await this.projector.prepare(film);
    if (shot?.print && this.visit?.id === book.def.id) book.print(number, (paper) => shot.print!(paper));
  }

  private async toggleFullScreen(): Promise<void> {
    if (!(await this.fullScreen.toggle())) this.hud.note(NO_FULL_SCREEN);
  }

  private toggleSound(): void {
    this.audio.unlock();
    this.audio.setMuted(!this.audio.muted);
    this.hud.setMuted(this.audio.muted);
  }

  // --- every frame ----------------------------------------------------------------------------

  /** Wakes everybody up. `quick` if it might set something off. */
  private stir(quick = true): void {
    window.clearTimeout(this.dozeTimer);
    this.audio.rouse();
    const wasResting = this.tempo.resting;
    this.tempo.touch(quick);
    this.hud.setResting(false);
    if (quick || wasResting) this.loop.wake();
  }

  private comeToRest(): void {
    this.hud.setResting(true);
    window.clearTimeout(this.dozeTimer);
    this.dozeTimer = window.setTimeout(() => this.audio.doze(), DOZE_AFTER_MS);
  }

  /** Something that nobody would want to see stop half way. */
  private get isBusy(): boolean {
    const { open, shelf } = this;
    if (this.rebuilding || this.dressing || this.audio.saying !== null) return true;
    if (this.scene === 'shelf') return this.curtain > 0 || this.errands.busy || (shelf?.isBusy ?? false);
    return this.scene !== 'reading' || !open?.book.settled || open.reader.isBusy;
  }

  /** Something is flying past, where every picture counts. */
  private get isQuick(): boolean {
    if (this.scene === 'shelf') return this.curtain > 0 || this.stillFor === 0;
    return this.scene !== 'reading' || !this.open?.book.settled || this.projector.isMoving;
  }

  private get patience(): number {
    const where = this.scene === 'shelf' ? 'shelf' : 'reading';
    const patience = this.calm.matches ? CALM_PATIENCE[where] : PATIENCE[where];
    return document.hasFocus() ? patience : Math.min(patience, PATIENCE_ELSEWHERE);
  }

  /** Draws one picture. Returns how many seconds later the next one is due, or null once everything is at rest. */
  private frame(waited: number): number | null {
    // After a rest, everything carries on from where it was.
    const took = waited || BRISK;
    const watching = isNativeBook(this.visit?.id ?? '') && this.scene === 'reading' && !this.calm.matches && document.hasFocus();
    const next = this.tempo.next(Math.min(took, MAX_FRAME), { busy: this.isBusy, quick: this.isQuick, patience: this.patience, watching });
    this.usualFrame += (Math.min(MAX_FRAME, took) - this.usualFrame) * 0.12;
    // After a single hiccup everything carries on from where it was. On a computer that is always slow, the story keeps its speed instead.
    const passed = Math.min(took, Math.max(MAX_STEP, this.usualFrame * 1.3));
    const steps = Math.max(1, Math.ceil(passed / MAX_STEP));
    for (let i = 0; i < steps; i += 1) this.step((passed / steps) * this.tempo.pulse);
    // Unpacking is hard work, and says nothing about how well the device can draw.
    if (this.errands.busy || this.scene === 'opening') this.stage.excuseSlowness();
    // Shadows can lag a picture behind while everybody stands still, but not when somebody jumps, and not in the last picture of all.
    if (this.stage.render(waited, next === null || next <= BRISK || this.isBusy)) this.open?.book.setScale(this.stage.pixelsPerUnit);
    this.pictures += 1;
    if (next === null) this.comeToRest();
    return next;
  }

  private step(dt: number): void {
    this.time += dt;
    if (this.flight?.path.update(dt)) {
      const { land } = this.flight;
      this.flight = null;
      land();
    }
    if (!this.rebuilding) this.followScroll();
    if (this.scene === 'shelf') this.watchForChoosing(dt);
    this.drawCurtain(dt);
    if (this.open) this.updateOpenBook(this.open, dt);
    this.showFilm();
    this.projector.update(dt, this.time);
    this.shelf?.update(dt, this.time, !this.tempo.drowsy);
    this.sparkles.update(dt);
    this.stage.freedom = this.scene === 'reading' ? 1 : 0;
    this.stage.update(dt, this.time);
  }

  /** A film takes over from the book as soon as its page lies open, and gives way when the page begins to turn. */
  private showFilm(): void {
    const book = this.scene === 'reading' ? this.open?.book : undefined;
    this.projector.show(book && book.openAmount > FILM_FROM ? this.projector.film(this.filmOf(book, book.current)) : null);
  }

  private drawCurtain(dt: number): void {
    const homeward = this.scene === 'returning' && (this.flight?.path.progress ?? 1) > WALL_RETURNS_AT;
    const goal = this.scene === 'shelf' || homeward ? 0 : 1;
    const step = dt / CURTAIN_SECONDS;
    this.curtain = goal > this.curtain ? Math.min(goal, this.curtain + step) : Math.max(goal, this.curtain - step);
    if (!this.shelf) return;
    this.shelf.lift(this.curtain * this.curtain * (3 - 2 * this.curtain));
    this.stage.aimLamp(this.curtain > 0.5 ? TABLE : this.shelf.centre);
  }

  private updateOpenBook({ book, reader }: OpenBook, dt: number): void {
    book.update(dt, this.time, this.calm.matches ? 0 : 1);
    // The closed book slides so that it stays centred as the cover swings open.
    const coverOpen = (book.leaves.leaves[0]?.angle ?? 0) / Math.PI;
    book.root.position.x = (-book.format.pageWidth / 2) * (1 - coverOpen);

    if (this.scene === 'closing') {
      if (book.settled) this.sendHome(book);
      return;
    }
    if (book.current < 1) {
      this.leave();
      return;
    }
    if (book.current !== this.shownPage) {
      this.shownPage = book.current;
      void this.audio.effect('page-turn');
      this.arriveAt(book.current);
    }
    reader.update(dt, !this.tempo.drowsy);
  }
}
