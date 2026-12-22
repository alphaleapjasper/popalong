import { Quaternion, Vector3 } from 'three';
import { AudioEngine } from '../audio/AudioEngine';
import { readableInks } from '../core/inks';
import type { TurnDirection } from '../core/leaves';
import type { Bounds, Point } from '../core/pick';
import { roleOf } from '../data/bookcase';
import { findBook, LIBRARY } from '../data/library';
import type { BookId, LightMood } from '../data/types';
import { ArtLoader } from '../scene/art';
import { Book } from '../scene/Book';
import { Confetti } from '../scene/Confetti';
import { Shelf } from '../scene/Shelf';
import { Stage } from '../scene/Stage';
import { Hud } from '../ui/Hud';
import { Flight, type Landing } from './flight';
import { watchGestures, type Gestures } from './gestures';
import { keepBook } from './offline';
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
  /** Whether the current page has its paper. */
  readonly ready: boolean;
  readonly spreadsInBook: number;
  readonly textures: number;
  /** The clip being spoken. */
  readonly saying: string | null;
}

const SHELF_MOOD: LightMood = {
  room: '#8fd3ea',
  sky: '#fffaf0',
  ground: '#d9d2c4',
  key: '#fff4dc',
  ambient: 2.1,
  keyPower: 1.7,
};
/** By the bottom of the bookcase it is nearly bedtime. */
const BEDTIME_MOOD: LightMood = {
  room: '#2b2958',
  sky: '#efe9ff',
  ground: '#b3a6d6',
  key: '#ffe9cf',
  ambient: 1.95,
  keyPower: 1.45,
};
const FLIGHT_SECONDS = 0.95;
const CURTAIN_SECONDS = 0.45;
/** The book swoops this share of the way towards the reader, which keeps it in front of the wall. */
const SWOOP = 0.27;
/** On the way home the wall drops back in once the book has come far enough forward. */
const WALL_RETURNS_AT = 0.46;
/** A page must be at least this far open before it can be turned again. */
const TURNABLE = 0.35;
const MAX_FRAME = 0.05;
const RESIZE_PAUSE_MS = 160;
const TABLE = new Vector3();
const NO_CONNECTION = 'The pictures could not be loaded. Check the connection.';

const ignore = (): void => undefined;

/** The whole experience: a shelf of books, and one book open on the table. */
export class App {
  private readonly art = new ArtLoader();
  private readonly audio = new AudioEngine();
  private readonly confetti = new Confetti();
  private readonly calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  private readonly stage: Stage;
  private readonly hud: Hud;
  private readonly gestures: Gestures;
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
  private lastFrame = 0;
  private time = 0;

  constructor(canvas: HTMLCanvasElement, host: HTMLElement) {
    this.stage = new Stage(canvas, SHELF_MOOD);
    this.art.setAnisotropy(Math.min(8, this.stage.renderer.capabilities.getMaxAnisotropy()));
    this.stage.scene.add(this.confetti.mesh);
    this.hud = new Hud(host, LIBRARY, {
      openBook: (id) => void this.openBook(id),
      previewBook: (id) => this.shelf?.excite(id),
      tapWall: (point) => this.tapWall(point),
      home: () => this.leave(),
      next: () => this.turn(1),
      back: () => this.turn(-1),
      readAgain: () => this.open?.reader.readAloud(),
      toggleSound: () => this.toggleSound(),
      tapPuppet: (id) => this.open?.reader.tap(id),
    });
    this.hud.setMuted(this.audio.muted);
    this.gestures = watchGestures(canvas, {
      tap: (point) => this.open?.reader.tapAt(point),
      canDrag: () => this.scene === 'reading',
      drag: (direction, progress) => this.dragPage(direction, progress),
      release: (speed) => this.open?.book.release(speed),
    });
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
      ready: book?.spread(book.current) !== undefined,
      spreadsInBook: book?.loadedSpreads ?? 0,
      textures: this.stage.renderer.info.memory.textures,
      saying: this.audio.saying,
    };
  }

  /** Resolves when the shelf is ready to be used. */
  async start(): Promise<void> {
    void this.audio.playMusic('music-shelf');
    this.art.borrow('grain').then((grain) => this.stage.dressTable(grain), ignore); // Plain colour is fine too.
    const wanted = this.bookInAddress();
    await this.layOut(wanted);
    this.lastFrame = performance.now();
    this.stage.renderer.setAnimationLoop((now) => this.frame(now));
    if (wanted) void this.openBook(wanted);
  }

  private listen(): void {
    const unlock = (): void => this.audio.unlock();
    for (const type of ['pointerup', 'keydown'] as const) window.addEventListener(type, unlock, { capture: true });
    document.addEventListener('visibilitychange', () => this.audio.setAsleep(document.hidden));
    window.addEventListener('popstate', () => this.followAddress());
    window.addEventListener('keydown', (event) => {
      if (!this.visit) {
        this.scrollByKey(event);
        return;
      }
      if (event.key === 'ArrowRight') this.turn(1);
      else if (event.key === 'ArrowLeft') this.turn(-1);
      else if (event.key === 'Escape') this.leave();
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
    const books = LIBRARY.map((def) => new Book(def, width / height, this.art));
    const format = books[0]?.format;
    if (!format) return;
    this.stage.resize(width, height, format, this.hud.clearMargins(height));
    const shelf = new Shelf(this.art.folder(), { width, height }, this.calm.matches);
    await shelf.build(books, this.stage.camera, this.stage.lensShift, this.hud.heroHeight);
    // The books in view have to look right straight away. The others can dry while nobody is looking.
    const scroll = showing ? shelf.scrollFor(showing) : 0;
    const inView = (book: Book): boolean => Math.abs(shelf.scrollFor(book.def.id) - scroll) < height * 0.75;
    await Promise.all(books.filter(inView).map((book) => book.prepareCover()));
    for (const book of books) if (!inView(book)) book.prepareCover().catch(ignore);

    // Only now swap the new things in, so the screen is never empty.
    for (const book of this.books) book.dispose();
    this.shelf?.dispose();
    this.books = books;
    this.shelf = shelf;
    this.stage.scene.add(shelf.root);
    shelf.lift(this.curtain);
    this.hud.placeBooks(shelf.measureBooks((book, at) => this.outlineOf(book, at)), shelf.height);
    this.hud.scrollTo(scroll);
    this.followScroll();
  }

  /** Rebuilds for a new screen shape, then carries on from the same page. */
  private async relayOut(): Promise<void> {
    if (this.laidOutFor === `${window.innerWidth}x${window.innerHeight}`) return;
    this.rebuilding = true;
    this.changePlans();
    this.audio.hush();
    const showing = this.visit?.id ?? (this.hud.scrolled > 0 ? this.shelf?.nearest : undefined);
    this.open = null;
    this.travelling = null;
    this.confetti.clear();
    try {
      await this.layOut(showing);
    } finally {
      this.rebuilding = false;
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

  /** The characters around the bookcase like to be tapped too. */
  private tapWall(point: Point): void {
    if (this.scene !== 'shelf') return;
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
    this.scene = 'opening';
    this.visit = { id, page: 1 };
    this.travelling = book;
    this.hud.hideShelf();
    this.hud.showTravelling();
    void this.audio.playMusic(book.def.music);
    void this.audio.speak(book.def.titleVoice, 0.1);
    if (this.bookInAddress() !== id) history.pushState({ book: id }, '', `#${id}`);

    this.stage.scene.attach(book.root);
    this.stage.setMood(book.def.spreads[0]?.mood ?? SHELF_MOOD);
    // The page can only pop up once its paper has arrived.
    const paper = Promise.all([book.prepareGround(), book.prepareSpread(1)]);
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
    const { stage, audio, hud, confetti } = this;
    this.open = { book, reader: new Reader(book, { stage, audio, hud, confetti, calm: this.calm.matches }) };
    book.prepareGround().catch(ignore); // Plain paper will do until the picture can be fetched.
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
    this.hud.hideReader();
    this.stage.setMoodBetween(SHELF_MOOD, BEDTIME_MOOD, this.shelf?.day ?? 0);
    void this.audio.playMusic('music-shelf');
    if (this.rebuilding) return; // The new shelf will notice that nobody is reading any more.
    if (this.open) {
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

  private dragPage(direction: TurnDirection, progress: number): void {
    const book = this.open?.book;
    if (!book || this.scene !== 'reading') return;
    if (direction === 'forward' && book.current >= book.pageCount) return;
    book.prepareSpread(book.current + (direction === 'forward' ? 1 : -1)).catch(ignore);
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
    open.book.prepareSpread(page).then(
      () => {
        if (!stillHere()) return;
        this.hud.clearNote();
        open.book.forgetFarFrom(page);
        for (const near of [page + 1, page - 1]) open.book.prepareSpread(near).catch(ignore);
      },
      () => {
        if (stillHere()) this.hud.note(NO_CONNECTION, { label: 'Try again', run: () => this.fetchPage(open, page) });
      },
    );
  }

  private toggleSound(): void {
    this.audio.unlock();
    this.audio.setMuted(!this.audio.muted);
    this.hud.setMuted(this.audio.muted);
  }

  // --- every frame ----------------------------------------------------------------------------

  private frame(now: number): void {
    const dt = Math.min(MAX_FRAME, Math.max(0, (now - this.lastFrame) / 1000));
    this.lastFrame = now;
    this.time += dt;
    if (this.flight?.path.update(dt)) {
      const { land } = this.flight;
      this.flight = null;
      land();
    }
    if (!this.rebuilding) this.followScroll();
    this.drawCurtain(dt);
    if (this.open) this.updateOpenBook(this.open, dt);
    this.shelf?.update(dt, this.time);
    this.confetti.update(dt);
    this.stage.update(dt);
    this.stage.render();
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
    reader.update(dt);
  }
}
