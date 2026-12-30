import type { AudioEngine } from '../audio/AudioEngine';
import { readableInks } from '../core/inks';
import { pickTarget, type Bounds, type PickTarget, type Point } from '../core/pick';
import { startSpread, tapPuppet, type PlayState, type TapResult } from '../core/play';
import { sentenceStart } from '../core/sentences';
import { filmOf } from '../data/files';
import type { Projector } from '../film/Projector';
import type { Shot } from '../film/Shot';
import { FILM_NOISES, NOISES } from '../data/noises';
import { COLOUR_INKS, type BookId, type ColourName, type Lesson, type SpreadDef } from '../data/types';
import type { Actor } from '../scene/Actor';
import type { Book } from '../scene/Book';
import type { Show, ShowParts } from '../scene/Show';
import type { Sparkle, Sparkles } from '../scene/Sparkles';
import type { Stage } from '../scene/Stage';
import type { Hud } from '../ui/Hud';

/** How far outside a puppet a tap still counts, in pixels. */
const TAP_SLOP = 34;
const HINT_AFTER = 7;
const OPEN_ENOUGH = 0.93;
/** What flies out of things in each book. */
const SPARKLES: Readonly<Record<BookId, readonly Sparkle[]>> = {
  sun: ['star', 'heart'],
  sea: ['drop', 'bead'],
  coco: ['leaf', 'heart'],
  bus: ['star', 'bead'],
  night: ['star'],
  hare: ['leaf', 'star'],
  grapes: ['leaf', 'bead'],
  wolf: ['leaf', 'star'],
  lion: ['heart', 'star'],
  wind: ['leaf'],
  dino: ['leaf', 'bead'],
  fire: ['drop', 'star'],
  space: ['star', 'bead'],
  seed: ['leaf', 'star'],
  feel: ['heart'],
};
const WATER_COLOURS = ['#8fe0ff', '#d8f6ff', '#5cc0f0'];
/** The words over a page are lined up again this often, because the camera wanders. */
const TIDY_EVERY = 0.8;
/** Here the child does the talking, so an interrupted story stays interrupted. */
const COUNTING: readonly Lesson[] = ['counting', 'countdown'];

type Parts = {
  readonly audio: AudioEngine;
  readonly hud: Hud;
  readonly projector: Pick<Projector, 'solid' | 'isFading' | 'film'>;
  readonly calm: boolean;
} & ({
  stage: Stage;
  sparkles: Sparkles;
  show: (world: Show['world'], index: number, shout: ShowParts['shout']) => Show;
} | { stage?: never; sparkles?: never });

type ReadingBook = Pick<Book, 'def' | 'openAmount' | 'pageCount' | 'spread'>;

/** Runs the page that is open: reading it aloud and answering taps. */
export class Reader {
  private readonly parts: Parts;
  private readonly book: ReadingBook;
  private page = 0;
  private play: PlayState = { found: [] };
  private hasRisen = false;
  /** The page is up, but it begins without words. */
  private isWaiting = false;
  private quietFor = 0;
  private spokenPage = 0;
  /** The word to carry on from, when a tap has interrupted the story. */
  private pickUpAt: number | null = null;
  private hasPickedUp = false;
  private tidyIn = 0;
  /** The scenes being played on this page. */
  private show: Show | null = null;
  private isWatching = false;

  constructor(book: ReadingBook, parts: Parts) {
    this.book = book;
    this.parts = parts;
  }

  private get spreadDef(): SpreadDef | undefined {
    return this.book.def.spreads[this.page - 1];
  }

  /** The film of this page, if it has one. Everybody on the page is then in the film, and not in the book. */
  private get film(): Shot | null {
    const def = this.spreadDef;
    return def ? this.parts.projector.film(filmOf(def)) : null;
  }

  private get isUp(): boolean {
    return this.film ? this.parts.projector.solid > 0.5 : (this.book.spread(this.page)?.isUp ?? false);
  }

  /** Where everybody is on the screen. */
  private targets(): readonly PickTarget[] {
    const { stage } = this.parts;
    const film = this.film;
    if (film) return film.targets(stage?.width ?? window.innerWidth, stage?.height ?? window.innerHeight);
    return stage ? this.book.spread(this.page)?.puppets.map((p) => p.target(stage.camera, stage.width, stage.height)) ?? [] : [];
  }

  /** Call when the book is heading to another page. */
  showPage(page: number): void {
    if (page === this.page) return;
    // The title is still being said when the first page opens. Let it finish.
    if (this.page !== 0) this.parts.audio.hush();
    this.stopShow();
    this.page = page;
    this.hasRisen = this.isWaiting = false;
    this.quietFor = 0;
    this.spokenPage = 0;
    this.pickUpAt = null;
    this.hasPickedUp = false;
    const def = this.spreadDef;
    if (!def) return;
    this.play = startSpread(def);
    this.parts.hud.setPage(this.book.def, def, page);
    this.parts.stage?.setMood(def.mood);
    const film = filmOf(def);
    this.parts.audio.preload([...(film ? FILM_NOISES[film] : []), ...(def.voice ? [def.voice] : []), ...def.puppets.map((p) => p.sound), ...NOISES[this.book.def.id], 'page-turn', 'pop', 'found-all']);
  }

  /** Everybody goes back to their places. Call it before the page moves. */
  stopShow(): void {
    this.show?.stop();
    this.show = null;
  }

  /** Acts out what somebody does in the story. Says no if they have no scene of their own, or cannot do it just now. */
  private act(id: string): boolean {
    const { calm, stage } = this.parts;
    const world = this.book.spread(this.page);
    if (calm || !world || !stage) return false;
    if (this.show?.world !== world) {
      this.stopShow();
      this.show = this.parts.show(world, this.page - 1, (text, actor) => this.shout(text, actor));
    }
    return this.show.play(id);
  }

  private shout(text: string, actor: Actor): void {
    const { stage, hud } = this.parts;
    if (!stage) return;
    const { bounds } = actor.target(stage.camera, stage.width, stage.height);
    hud.burst(text, (bounds.left + bounds.right) / 2, bounds.top - 6, readableInks(this.book.def));
  }

  readAloud(): void {
    const def = this.spreadDef;
    if (!def) return;
    this.spokenPage = this.page;
    this.pickUpAt = null;
    if (def.voice) void this.parts.audio.speak(def.voice, 0.15);
  }

  private async readWhenQuiet(): Promise<void> {
    const { page } = this;
    await this.parts.audio.untilQuiet();
    if (page === this.page && this.spokenPage !== page) this.readAloud();
  }

  /** Says a word the child tapped, then goes back to the start of the sentence it cut off. */
  private async interject(def: SpreadDef, name: string): Promise<void> {
    const { audio } = this.parts;
    const { voice } = def;
    if (voice && audio.saying === voice && !this.hasPickedUp && !COUNTING.includes(this.book.def.lesson))
      this.pickUpAt = sentenceStart(def.text, audio.wordAt(voice));
    const heard = await audio.speak(name, 0.35);
    if (!heard || !voice || this.pickUpAt === null || this.spreadDef !== def) return;
    const from = audio.timeOfWord(voice, this.pickUpAt);
    this.pickUpAt = null;
    this.hasPickedUp = true;
    void audio.speak(voice, 0.25, from);
  }

  /** Somebody is still in the middle of something. */
  get isBusy(): boolean {
    return !this.hasRisen || (this.show?.isPlaying ?? false) || (this.film?.isBusy ?? false) || this.parts.projector.isFading || (this.book.spread(this.page)?.puppets.some((puppet) => puppet.isMoving) ?? false);
  }

  /** `sociable` if somebody may wave to the reader. */
  update(dt: number, sociable = true): void {
    const def = this.spreadDef;
    if (!def) return;
    if (this.show && this.book.openAmount < OPEN_ENOUGH) this.stopShow();
    this.show?.update(dt);
    this.watch();
    if (!this.hasRisen && this.book.openAmount > OPEN_ENOUGH && this.isUp) this.rise();
    if (this.isWaiting && !this.film?.isOpening) {
      this.isWaiting = false;
      void this.readWhenQuiet();
    }
    const word = def.voice && this.spokenPage === this.page ? this.parts.audio.wordAt(def.voice) : -1;
    this.parts.hud.setSpokenWord(word);
    this.film?.narrate?.(word);
    this.quietFor += dt;
    if (sociable && this.hasRisen && this.quietFor > HINT_AFTER) this.hint();
    this.tidyIn -= dt;
    if (this.hasRisen && this.tidyIn < 0) this.placeButtons();
  }

  /** Everybody who is not in the scene looks at whoever is. */
  private watch(): void {
    const star = this.show?.star ?? null;
    if (!star && !this.isWatching) return;
    this.isWatching = star !== null;
    for (const puppet of this.book.spread(this.page)?.puppets ?? []) if (!this.show?.performs(puppet.def.id)) puppet.lookAt(star);
  }

  private rise(): void {
    this.hasRisen = true;
    if (!this.play.found.length) for (const puppet of this.book.spread(this.page)?.puppets ?? []) puppet.reset();
    if (!this.film) void this.parts.audio.effect('pop', { volume: 0.7 });
    this.isWaiting = this.film?.isOpening ?? false;
    if (this.spokenPage !== this.page && !this.isWaiting) void this.readWhenQuiet();
    this.placeButtons();
  }

  /** Lines the keyboard buttons up with the puppets. */
  placeButtons(): void {
    // Native scenes track travelling actors and can pan across the cast in one tap.
    // Keep the focus and accessibility rectangles on the same frame as hit testing.
    this.tidyIn = this.film?.native ? 0 : TIDY_EVERY;
    for (const { id, bounds } of this.targets()) this.parts.hud.placePuppet(id, bounds);
  }

  tapAt(point: Point): void {
    if (!this.isUp || this.book.openAmount < 0.6) return;
    const play = this.film?.playAt?.(point);
    const id = play ?? pickTarget(point, this.targets(), TAP_SLOP);
    if (id) this.tap(id, !!play);
    else this.tapPaper(point);
  }

  tap(id: string, onGround = false): void {
    const def = this.spreadDef;
    if (this.film) {
      this.tapFilm(this.film, id, onGround);
      return;
    }
    const puppet = this.book.spread(this.page)?.puppets.find((p) => p.def.id === id);
    if (!def || !puppet || !this.parts.stage) return;
    this.quietFor = 0;
    const result = tapPuppet(this.play, this.book.def.lesson, def, id);
    this.play = result.state;
    const { stage } = this.parts;
    const { bounds } = puppet.target(stage.camera, stage.width, stage.height);
    if (!this.act(id)) puppet.tap();
    // Everybody turns to see what happened.
    const at = puppet.heart();
    for (const other of this.book.spread(this.page)?.puppets ?? []) other.lookAt(other === puppet ? null : at);
    stage.pat(at, 0.7);
    if (result.sound) void this.parts.audio.effect(result.sound, { rate: 0.97 + Math.random() * 0.06 });
    this.respond(def, puppet, result, bounds);
    this.sprinkle(puppet, result.foundAll);
  }

  private tapFilm(film: Shot, id: string, onGround: boolean): void {
    const def = this.spreadDef;
    const star = def?.puppets.find((p) => p.id === id);
    const target = this.targets().find((t) => t.id === id);
    if (!def || !star || !target) return;
    this.quietFor = 0;
    // In the middle of a scene, nobody starts another one. In a film, whoever makes a sound sees to it themselves.
    const call = film.tap(id, onGround);
    if (!call) {
      void this.parts.audio.effect('tap', { volume: 0.4 });
      return;
    }
    const { sound: _, ...result } = tapPuppet(this.play, this.book.def.lesson, def, id);
    this.play = result.state;
    this.respond(def, { def: star, stretch: 1 }, typeof call === 'string' ? { ...result, label: call } : result, target.bounds);
  }

  private respond(def: SpreadDef, puppet: Pick<Actor, 'def' | 'stretch'>, result: Omit<TapResult, 'sound'>, bounds: Bounds): void {
    const { hud, stage } = this.parts;
    if (result.say) void this.interject(def, result.say);
    if (result.state.colour) this.dressCoco(result.state.colour);
    if (result.label) {
      // Some puppets grow when tapped, so leave room for the size they are about to be.
      const above = bounds.bottom - (bounds.bottom - bounds.top) * Math.max(1, puppet.stretch) * 1.26;
      // The word "Purple!" has to be purple, or the lesson makes no sense.
      const inks = puppet.def.colour ? COLOUR_INKS[puppet.def.colour] : readableInks(this.book.def);
      hud.burst(result.label, (bounds.left + bounds.right) / 2, above, inks);
      hud.announce(`${puppet.def.name}: ${result.label}`);
    }
    if (def.moodAfter) stage?.setMoodBetween(def.mood, def.moodAfter, result.state.found.length / def.puppets.length);
    if (result.foundAll) this.celebrate();
  }

  private dressCoco(colour: ColourName): void {
    const coco = this.book.spread(this.page)?.puppets.find((p) => p.def.art === 'coco');
    if (coco && colour !== 'rainbow') coco.wear(COLOUR_INKS[colour][0] ?? '#ffffff');
  }

  private sprinkle(puppet: Actor, big: boolean): void {
    const { calm, sparkles, stage } = this.parts;
    // Nothing flies out of real things.
    if (calm || !stage || this.book.spread(this.page)?.place) return;
    const { id, theme } = this.book.def;
    const kinds = SPARKLES[id];
    const colours = kinds.includes('drop') ? [...WATER_COLOURS, ...theme.letters] : theme.letters;
    sparkles.burst(puppet.heart(), kinds, colours, big ? 90 : 16, big ? 1.25 : 0.75);
    stage.leanIn(big ? 0.5 : 0.12);
  }

  private celebrate(): void {
    const { audio, hud } = this.parts;
    const bedtime = this.book.def.lesson === 'bedtime';
    const last = this.page === this.book.pageCount;
    void audio.effect('found-all', { delay: 0.9, volume: bedtime ? 0.4 : 0.8 });
    if (last && !bedtime) void audio.effect('cheer', { delay: 1.3, volume: 0.7 });
    hud.setNextReady(true);
    this.film?.celebrate?.();
  }

  /** A tap on the grass still gets an answer: the flowers jump, and everybody looks. */
  private tapPaper(point: Point): void {
    const { stage, audio, sparkles, calm } = this.parts;
    void audio.effect('tap', { rate: 0.8 + Math.random() * 0.5, volume: 0.5 });
    if (this.film) {
      this.film.look([(point.x / (stage?.width ?? window.innerWidth)) * 2 - 1, 1 - (point.y / (stage?.height ?? window.innerHeight)) * 2]);
      return;
    }
    if (!stage) return;
    const at = stage.pointOnPage(point.x, point.y);
    if (!at) return;
    for (const puppet of this.book.spread(this.page)?.puppets ?? []) puppet.lookAt(at);
    if (calm) return;
    stage.pat(at, 1);
    if (!this.book.spread(this.page)?.place) sparkles.burst(at, SPARKLES[this.book.def.id], this.book.def.theme.letters, 8, 0.55);
  }

  /** After a quiet moment, something nobody has tapped yet gives a little wave. */
  private hint(): void {
    this.quietFor = HINT_AFTER - 4.5;
    const { film } = this;
    if (film) {
      const waiting = this.spreadDef?.puppets.filter(({ id }) => !this.play.found.includes(id)) ?? [];
      const next = waiting[Math.floor(Math.random() * waiting.length)];
      if (!film.isBusy && next) film.beckon(next.id);
      return;
    }
    const spread = this.book.spread(this.page);
    const waiting = spread?.puppets.filter((p) => !this.play.found.includes(p.def.id) && !p.isBusy && (!spread.place || p.isAlive)) ?? [];
    waiting[Math.floor(Math.random() * waiting.length)]?.beckon();
    for (const puppet of spread?.puppets ?? []) puppet.lookAt(null);
  }
}
