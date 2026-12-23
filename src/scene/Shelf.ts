import { Group, Mesh, PlaneGeometry, Vector3, type BufferGeometry, type Material, type PerspectiveCamera } from 'three';
import { bookcase, type Bookcase, type Screen } from '../core/bookcase';
import { dressingFor, type FriendDef } from '../data/bookcase';
import type { BookId } from '../data/types';
import { spriteInfo, type ArtFolder } from './art';
import type { Book } from './Book';
import { Friend } from './Friend';
import { cutoutFront } from './paper';
import { makeRuler, type Ruler } from './ruler';
import { Wall, type Chore } from './Wall';

/** Who peeks over the top of each book. */
const PEEKERS: Record<BookId, string> = {
  sun: 'rooster',
  sea: 'whale',
  coco: 'coco-green',
  bus: 'bear-scooter',
  night: 'owl',
  hare: 'tortoise-ready',
  grapes: 'fox-happy',
  wolf: 'lamb',
  lion: 'mouse-run',
  wind: 'sun-awake',
  dino: 'trex',
  fire: 'dalmatian',
  space: 'robot',
  seed: 'bee',
  feel: 'elephant-happy',
};

/** Share of the way to the table. Close enough that the wall never cuts through it. */
const NEARNESS = 0.5;
const BOOK_LEAN = 0.1;
/** The boards stick out this far past the pages. */
const BOARDS = { across: 0.07, down: 0.14 };
/** How far the books stand out from the wall, as a share of their height. */
const STANDOFF = 0.1;
const PEEK_SECONDS = 1.6;
const PEEK_EVERY = 2.8;
/** Shelves further off the screen than this are not drawn. */
const OUT_OF_SIGHT = 0.35;
const X_AXIS = new Vector3(1, 0, 0);

interface Slot {
  readonly book: Book;
  readonly holder: Group;
  readonly peeker: Mesh;
  readonly peekFrom: number;
  readonly peekTo: number;
  /** Middle of the book, in pixels down the page. */
  readonly middle: number;
  /** 0 hidden, 1 fully up. */
  peek: number;
  excited: number;
}

/** The bookcase. It hangs in front of the camera, scrolls past, and lifts away like a stage curtain. */
export class Shelf {
  readonly root = new Group();
  /** Carries the shelves up past the reader. */
  private readonly rail = new Group();
  private readonly art: ArtFolder;
  private readonly calm: boolean;
  private readonly screen: Screen;
  private readonly geometries: BufferGeometry[] = [];
  private readonly materials: Material[] = [];
  private plan: Bookcase | null = null;
  private ruler: Ruler | null = null;
  private wall: Wall | null = null;
  private slots: Slot[] = [];
  private pictures: Chore[] = [];
  private friends: Friend[] = [];
  private scroll = 0;
  private nextPeek = PEEK_EVERY;
  private home = new Vector3();
  private up = new Vector3(0, 1, 0);
  private travel = 1;

  constructor(art: ArtFolder, screen: Screen, calm: boolean) {
    this.art = art;
    this.screen = screen;
    this.calm = calm;
    this.root.add(this.rail);
  }

  /** Every picture still to be put up. */
  get chores(): readonly Chore[] {
    return [...(this.wall?.chores ?? []), ...this.pictures];
  }

  /** Builds the shelves and stands the books on them. `hero` is the height of the sky above the first one, in pixels. */
  build(books: readonly Book[], camera: PerspectiveCamera, shiftY: number, hero: number): void {
    const format = books[0]?.format;
    if (!format) return;
    const distance = camera.position.length() * NEARNESS;
    const slope = Math.tan((camera.fov * Math.PI) / 360);
    this.travel = slope * distance * 2.6;
    this.root.quaternion.copy(camera.quaternion);
    this.root.position.set(0, 0, -distance).applyMatrix4(camera.matrixWorld);
    this.home = this.root.position.clone();
    this.up = new Vector3(0, 1, 0).applyQuaternion(camera.quaternion);

    const [across, down] = [format.pageWidth + BOARDS.across, format.pageDepth + BOARDS.down];
    const plan = bookcase(this.screen, books.length, hero, down / across);
    const reach = plan.bookHeight * (STANDOFF + (books[0]?.thickness ?? 0) / down);
    const ruler = makeRuler(this.screen, { distance, slope, shiftY }, reach);
    const wall = new Wall(this.art, ruler, this.screen);
    [this.plan, this.ruler, this.wall] = [plan, ruler, wall];
    this.root.add(wall.sky);

    const dressing = dressingFor(plan.columns);
    wall.build(plan, dressing);
    this.rail.add(...wall.bands.map((band) => band.group));
    books.forEach((book, i) => {
      const spot = plan.books[i];
      const band = spot && wall.bands[spot.shelf];
      if (!band) return;
      const at = new Vector3(ruler.x(spot.x), ruler.y(spot.foot), plan.bookHeight * ruler.unit * STANDOFF);
      this.slots.push(this.stand(book, at, (plan.bookHeight * ruler.unit) / down, spot.foot - plan.bookHeight / 2, band.group));
      const [top, bottom] = [spot.foot - plan.bookHeight, spot.foot];
      this.pictures.push({ top, bottom, essential: true, run: () => book.prepareCover() });
    });
    for (const def of dressing.friends) this.pictures.push(this.invite(def, plan, ruler, wall, hero));
  }

  /** Nobody waits for the friends. They turn up when their pictures arrive. */
  private invite(def: FriendDef, plan: Bookcase, ruler: Ruler, wall: Wall, hero: number): Chore {
    const height = plan.bookHeight * def.size;
    const along = def.y ?? 0;
    const hangs = def.on === 'sky' || along > 0.5;
    const shelf = typeof def.on === 'number' ? plan.shelves[def.on] : undefined;
    const middle = hero * along;
    const foot = shelf ? shelf.ledge : def.on === 'sky' ? middle + height / 2 : plan.height - (plan.height - plan.floor) * along;
    const band = wall.bands[def.on === 'sky' ? 0 : def.on === 'floor' ? plan.shelves.length : def.on];
    const depth = plan.bookHeight * ruler.unit;
    const run = async (): Promise<void> => {
      const friend = await Friend.make(def, { x: def.x * this.screen.width, foot, height, hangs }, ruler.unit, this.art);
      if (!band || this.wall !== wall) {
        friend.dispose();
        return;
      }
      friend.root.position.set(ruler.x(def.x * this.screen.width), ruler.y(foot), depth * (shelf ? 0.25 : hangs ? 0.04 : 0.12));
      if (hangs) wall.addThread(friend.root, height * 0.94 * ruler.unit, (def.on === 'sky' ? this.screen.height * 1.5 : foot - height - plan.floor + plan.bookHeight * 0.1) * ruler.unit);
      band.group.add(friend.root);
      this.friends.push(friend);
    };
    return { top: foot - height, bottom: foot, essential: false, run };
  }

  private stand(book: Book, at: Vector3, scale: number, middle: number, into: Group): Slot {
    const { pageWidth, pageDepth } = book.format;
    const height = (pageDepth + BOARDS.down) * scale;
    const holder = new Group();
    holder.position.copy(at);
    this.seat(book, scale, holder);

    const name = `${PEEKERS[book.def.id]}-a`;
    const info = spriteInfo(name);
    const width = Math.min((height * 0.5 * info.w) / info.h, pageWidth * scale * 0.86);
    const tall = (width * info.h) / info.w;
    const geometry = new PlaneGeometry(width, tall);
    this.geometries.push(geometry);
    const peeker = new Mesh(geometry);
    peeker.castShadow = true;
    peeker.visible = false;
    const peekFrom = height - tall * 0.62;
    peeker.position.set(0, peekFrom, -height * 0.075);
    // Nobody peeks until their picture has arrived. The shelf does not wait for them.
    const { wall } = this;
    const run = async (): Promise<void> => {
      const map = await this.art.load(name);
      if (this.wall !== wall) return;
      const material = cutoutFront(map);
      this.materials.push(material);
      peeker.material = material;
      peeker.visible = true;
    };
    this.pictures.push({ top: middle, bottom: middle, essential: false, run });
    holder.add(peeker);
    into.add(holder);
    return { book, holder, peeker, peekFrom, peekTo: height + tall * 0.06, middle, peek: 0, excited: 0 };
  }

  /** Stands a closed book upright, cover to the room, leaning back a little. */
  private seat(book: Book, scale: number, holder: Group): void {
    const { pageWidth, pageDepth } = book.format;
    const angle = Math.PI / 2 - BOOK_LEAN;
    holder.add(book.root);
    book.root.scale.setScalar(scale);
    book.root.quaternion.setFromAxisAngle(X_AXIS, angle);
    book.root.position.set((-pageWidth / 2) * scale, ((pageDepth + BOARDS.down) / 2) * scale * Math.sin(angle), 0);
    book.root.userData.seatScale = scale;
  }

  /** Middle of the wall, for aiming the lamp. */
  get centre(): Vector3 {
    return this.root.position;
  }

  /** Height of the whole page, in pixels. */
  get height(): number {
    return this.plan?.height ?? this.screen.height;
  }

  /** 0 at the top of the bookcase, 1 at the very bottom. */
  get day(): number {
    const furthest = this.height - this.screen.height;
    return furthest > 0 ? Math.min(1, Math.max(0, this.scroll / furthest)) : 0;
  }

  holderOf(book: Book): Group | undefined {
    return this.slots.find((s) => s.book === book)?.holder;
  }

  /** Puts a book back in its place. */
  reseat(book: Book): void {
    const holder = this.holderOf(book);
    if (holder) this.seat(book, book.root.userData.seatScale as number, holder);
  }

  excite(id: BookId): void {
    const slot = this.slots.find((s) => s.book.def.id === id);
    if (slot) slot.excited = PEEK_SECONDS;
  }

  /** Moves the bookcase to match a page scrolled down by so many pixels. */
  scrollTo(pixels: number): void {
    this.scroll = pixels;
    const up = pixels * (this.ruler?.unit ?? 0);
    this.rail.position.y = up;
    const spare = this.screen.height * OUT_OF_SIGHT;
    for (const { group, top, bottom } of this.wall?.bands ?? [])
      group.visible = bottom > pixels - spare && top < pixels + this.screen.height + spare;
    this.wall?.show(this.day, up);
  }

  /** How far to scroll to bring a book to the middle of the screen. */
  scrollFor(id: BookId): number {
    const middle = this.slots.find((s) => s.book.def.id === id)?.middle ?? 0;
    return Math.min(this.height - this.screen.height, Math.max(0, middle - this.screen.height / 2));
  }

  /** The book nearest the middle of the screen. */
  get nearest(): BookId | undefined {
    const middle = this.scroll + this.screen.height / 2;
    const away = (slot: Slot): number => Math.abs(slot.middle - middle);
    return this.slots.reduce<Slot | undefined>((best, slot) => (!best || away(slot) < away(best) ? slot : best), undefined)?.book.def.id;
  }

  /** Runs `measure` with each book in turn brought to the middle, then puts the bookcase back. */
  measureBooks<T>(measure: (book: Book, scroll: number) => T): Map<BookId, T> {
    const { scroll } = this;
    const results = new Map<BookId, T>();
    for (const { book, middle } of this.slots) {
      const at = middle - this.screen.height / 2;
      this.scrollTo(at);
      this.root.updateMatrixWorld(true);
      results.set(book.def.id, measure(book, at));
    }
    this.scrollTo(scroll);
    this.root.updateMatrixWorld(true);
    return results;
  }

  /** Wakes the friend at a point on the page, if there is one. */
  tapFriend(x: number, y: number): FriendDef | null {
    const friend = this.friends.find((f) => f.isAt(x, y));
    friend?.tap();
    return friend?.def ?? null;
  }

  /** `amount` runs from 0 (in front of the reader) to 1 (lifted out of sight). */
  lift(amount: number): void {
    this.root.position.copy(this.home).addScaledVector(this.up, this.travel * amount);
    this.root.visible = amount < 0.999;
  }

  update(dt: number, time: number): void {
    if (!this.root.visible) return;
    this.nextPeek -= dt;
    if (this.nextPeek < 0 && !this.calm) this.peekSomewhere();
    for (const friend of this.friends) if (friend.root.parent?.visible) friend.update(dt, time, this.calm);
    for (const slot of this.slots) {
      slot.excited = Math.max(0, slot.excited - dt);
      const wanted = slot.excited > 0 ? 1 : 0;
      slot.peek += (wanted - slot.peek) * (1 - Math.exp(-9 * dt));
      slot.peeker.position.y = slot.peekFrom + (slot.peekTo - slot.peekFrom) * slot.peek;
      slot.peeker.rotation.z = Math.sin(time * 9) * 0.07 * slot.peek;
      slot.holder.rotation.z = Math.sin(time * 11) * 0.022 * slot.peek;
    }
  }

  /** Every so often someone looks over the top of a book, to see who is there. */
  private peekSomewhere(): void {
    this.nextPeek = PEEK_EVERY * (0.7 + Math.random() * 0.7);
    const { height } = this.screen;
    const inView = this.slots.filter(({ middle, excited }) => !excited && middle > this.scroll + height * 0.1 && middle < this.scroll + height);
    const slot = inView[Math.floor(Math.random() * inView.length)];
    if (slot) slot.excited = PEEK_SECONDS;
  }

  dispose(): void {
    this.root.removeFromParent();
    this.rail.clear();
    this.wall?.dispose();
    this.wall = null;
    for (const friend of this.friends.splice(0)) friend.dispose();
    for (const geometry of this.geometries.splice(0)) geometry.dispose();
    for (const material of this.materials.splice(0)) material.dispose();
    this.slots = [];
    this.pictures = [];
    this.art.close();
  }
}
