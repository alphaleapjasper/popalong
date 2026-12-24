import { Color, Group, Vector3, type MeshStandardMaterial, type PerspectiveCamera } from 'three';
import { bookcase, type Bookcase, type Screen } from '../core/bookcase';
import { dressingFor, PEEKERS, type FriendDef } from '../data/bookcase';
import { fitToy } from '../data/toys';
import type { BookId } from '../data/types';
import type { ArtFolder } from './art';
import type { Book } from './Book';
import { toyMaterial } from './matter';
import { Friend } from './Friend';
import { makeRuler, type Ruler } from './ruler';
import { Title } from './Title';
import { IDLE, Toy } from './Toy';
import { Wall, type Chore } from './Wall';

/** Share of the way to the table. Close enough that the wall never cuts through it. */
const NEARNESS = 0.5;
const BOOK_LEAN = 0.1;
/** Each book is turned a little, so that its spine shows. */
const BOOK_TURN = 0.13;
/** The boards stick out this far past the pages. */
const BOARDS = { across: 0.07, down: 0.14 };
/** How far the books stand out from the wall, as a share of their height. */
const STANDOFF = 0.1;

/** How brightly a cover shows in light of this colour. Never so dim that the title cannot be read. */
function daylight(light: string): number {
  const { r, g, b } = new Color(light);
  return Math.min(1.28, 0.68 + 0.62 * Math.sqrt(r * 0.21 + g * 0.72 + b * 0.07));
}
const PEEK_SECONDS = 1.6;
const PEEK_EVERY = 2.8;
/** Shelves further off the screen than this are not drawn. */
const OUT_OF_SIGHT = 0.35;
const X_AXIS = new Vector3(1, 0, 0);

interface Slot {
  readonly book: Book;
  readonly holder: Group;
  /** Stands behind the book. Empty until its model has arrived. */
  readonly peeker: Group;
  readonly peekFrom: number;
  readonly peekTo: number;
  /** Middle of the book, in pixels down the page. */
  readonly middle: number;
  /** 0 hidden, 1 fully up. */
  peek: number;
  excited: number;
  toy: Toy | null;
}

/** The bookcase. It hangs in front of the camera, scrolls past, and lifts away like a stage curtain. */
export class Shelf {
  readonly root = new Group();
  /** Carries the shelves up past the reader. */
  private readonly rail = new Group();
  private readonly art: ArtFolder;
  private readonly calm: boolean;
  private readonly screen: Screen;
  private readonly paint: MeshStandardMaterial = toyMaterial();
  private plan: Bookcase | null = null;
  private ruler: Ruler | null = null;
  private wall: Wall | null = null;
  private slots: Slot[] = [];
  private pictures: Chore[] = [];
  private friends: Friend[] = [];
  private title: Title | null = null;
  private titleInset = 0;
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
    const wall = new Wall(this.art, ruler, this.screen, this.paint);
    [this.plan, this.ruler, this.wall] = [plan, ruler, wall];

    const dressing = dressingFor(plan.columns);
    wall.build(plan, dressing);
    this.rail.add(...wall.bands.map((band) => band.group));
    books.forEach((book, i) => {
      const spot = plan.books[i];
      const band = spot && wall.bands[spot.shelf];
      if (!band) return;
      book.daylight = daylight((dressing.views[spot.shelf] ?? dressing.floor).light);
      const at = new Vector3(ruler.x(spot.x), ruler.y(spot.foot), plan.bookHeight * ruler.unit * STANDOFF);
      this.slots.push(this.stand(book, at, (plan.bookHeight * ruler.unit) / down, spot.foot - plan.bookHeight / 2, band.group));
      const [top, bottom] = [spot.foot - plan.bookHeight, spot.foot];
      this.pictures.push({ top, bottom, essential: true, run: () => book.prepareCover() });
    });
    for (const def of dressing.friends) this.pictures.push(this.invite(def, plan, ruler, wall, hero));
  }

  /** Puts the name of the library over the top shelf. Resolves once it is there. */
  async raiseTitle(room: { readonly middle: number; readonly height: number; readonly share: number }): Promise<void> {
    const { ruler, wall } = this;
    const band = wall?.bands[0];
    if (!ruler || !band) return;
    const { width } = this.screen;
    const title = await Title.make({ width: width * room.share, middle: room.middle, height: room.height }, { ...ruler, x: (pixels) => ruler.x(pixels + (width * (1 - room.share)) / 2) }, this.art, this.paint);
    if (this.wall !== wall) return;
    this.title = title;
    this.titleInset = (width * (1 - room.share)) / 2;
    band.group.add(title.root);
  }

  /** Whether a tap was on one of the letters of the title. */
  tapTitle(x: number, y: number): boolean {
    return this.title?.tap(x - this.titleInset, y) ?? false;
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
      const friend = await Friend.make(def, { x: def.x * this.screen.width, foot, height, hangs }, ruler.unit, this.art, this.paint);
      if (!band || this.wall !== wall) {
        friend.dispose();
        return;
      }
      friend.root.position.set(ruler.x(def.x * this.screen.width), ruler.y(foot), depth * (shelf ? 0.24 : hangs ? 0.16 : 0.3));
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
    holder.rotation.y = BOOK_TURN;
    this.seat(book, scale, holder);

    const name = PEEKERS[book.def.id];
    const wanted = fitToy(name, height * 0.52);
    const shrink = Math.min(1, (pageWidth * scale * 0.8) / wanted.width);
    const tall = wanted.height * shrink;
    const peeker = new Group();
    const peekFrom = height - tall * 1.02;
    peeker.position.set(0, peekFrom, -height * 0.09 - wanted.width * shrink * 0.12);
    peeker.visible = false;
    holder.add(peeker);
    into.add(holder);
    const slot: Slot = { book, holder, peeker, peekFrom, peekTo: height - tall * 0.42, middle, peek: 0, excited: 0, toy: null };
    // Nobody peeks until they have arrived. The shelf does not wait for them.
    const { wall } = this;
    const run = async (): Promise<void> => {
      const model = await this.art.model(name);
      if (this.wall !== wall) return;
      const toy = new Toy(model, this.paint);
      toy.root.scale.setScalar(wanted.scale * shrink);
      toy.root.position.y = wanted.foot * shrink;
      toy.root.rotation.y = 0.2;
      toy.airborne = true;
      peeker.add(toy.root);
      slot.toy = toy;
    };
    this.pictures.push({ top: middle, bottom: middle, essential: false, run });
    return slot;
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

  /** Somebody is peeking over a book, or has just been tapped. */
  get isBusy(): boolean {
    return this.slots.some(({ peek, excited }) => excited > 0 || peek > 0.02) || this.friends.some((friend) => friend.isBusy);
  }

  /** `sociable` if somebody may look to see who is there. */
  update(dt: number, time: number, sociable = true): void {
    if (!this.root.visible) return;
    this.nextPeek -= dt;
    if (this.nextPeek < 0 && sociable && !this.calm) this.peekSomewhere();
    if (this.wall?.bands[0]?.group.visible) this.title?.update(dt, time, this.calm);
    for (const friend of this.friends) if (friend.root.parent?.visible) friend.update(dt, time, this.calm);
    for (const slot of this.slots) {
      slot.excited = Math.max(0, slot.excited - dt);
      const wanted = slot.excited > 0 ? 1 : 0;
      slot.peek += (wanted - slot.peek) * (1 - Math.exp(-9 * dt));
      slot.peeker.visible = slot.peek > 0.02 && slot.toy !== null;
      if (slot.peeker.visible) {
        slot.peeker.position.y = slot.peekFrom + (slot.peekTo - slot.peekFrom) * slot.peek;
        slot.peeker.rotation.z = Math.sin(time * 7) * 0.06 * slot.peek;
        slot.toy?.strike(slot.excited > 0.25 && slot.peek > 0.5 ? 'b' : 'a');
        slot.toy?.update(dt, time, IDLE);
      }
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
    for (const slot of this.slots) slot.toy?.dispose();
    this.paint.dispose();
    this.slots = [];
    this.pictures = [];
    this.art.close();
  }
}
