import { Vector3 } from 'three';
import type { AudioEngine } from '../audio/AudioEngine';
import { readableInks } from '../core/inks';
import { pickTarget, type Bounds, type Point } from '../core/pick';
import { startSpread, tapPuppet, type PlayState, type TapResult } from '../core/play';
import { sentenceStart } from '../core/sentences';
import { COLOUR_INKS, type Lesson, type SpreadDef } from '../data/types';
import type { Book } from '../scene/Book';
import type { Confetti } from '../scene/Confetti';
import type { Puppet } from '../scene/Puppet';
import type { Stage } from '../scene/Stage';
import type { Hud } from '../ui/Hud';

/** How far outside a puppet a tap still counts, in pixels. */
const TAP_SLOP = 34;
const HINT_AFTER = 7;
const OPEN_ENOUGH = 0.93;
/** Here the child does the talking, so an interrupted story stays interrupted. */
const COUNTING: readonly Lesson[] = ['counting', 'countdown'];

interface Parts {
  readonly stage: Stage;
  readonly audio: AudioEngine;
  readonly hud: Hud;
  readonly confetti: Confetti;
  readonly calm: boolean;
}

/** Runs the page that is open: reading it aloud and answering taps. */
export class Reader {
  private readonly parts: Parts;
  private readonly book: Book;
  private page = 0;
  private play: PlayState = { found: [] };
  private hasRisen = false;
  private quietFor = 0;
  private spokenPage = 0;
  /** The word to carry on from, when a tap has interrupted the story. */
  private pickUpAt: number | null = null;
  private hasPickedUp = false;

  constructor(book: Book, parts: Parts) {
    this.book = book;
    this.parts = parts;
  }

  private get spreadDef(): SpreadDef | undefined {
    return this.book.def.spreads[this.page - 1];
  }

  /** Call when the book is heading to another page. */
  showPage(page: number): void {
    if (page === this.page) return;
    // The title is still being said when the first page opens. Let it finish.
    if (this.page !== 0) this.parts.audio.hush();
    this.page = page;
    this.hasRisen = false;
    this.quietFor = 0;
    this.spokenPage = 0;
    this.pickUpAt = null;
    this.hasPickedUp = false;
    const def = this.spreadDef;
    if (!def) return;
    this.play = startSpread(def);
    this.parts.hud.setPage(this.book.def, def, page);
    this.parts.stage.setMood(def.mood);
    this.parts.audio.preload([...(def.voice ? [def.voice] : []), ...def.puppets.map((p) => p.sound), 'page-turn', 'pop', 'found-all']);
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

  update(dt: number): void {
    const def = this.spreadDef;
    if (!def) return;
    if (!this.hasRisen && this.book.openAmount > OPEN_ENOUGH && this.book.spread(this.page)) this.rise();
    this.parts.hud.setSpokenWord(def.voice && this.spokenPage === this.page ? this.parts.audio.wordAt(def.voice) : -1);
    this.quietFor += dt;
    if (this.hasRisen && this.quietFor > HINT_AFTER) this.hint();
  }

  private rise(): void {
    this.hasRisen = true;
    if (!this.play.found.length) for (const puppet of this.book.spread(this.page)?.puppets ?? []) puppet.reset();
    void this.parts.audio.effect('pop', { volume: 0.7 });
    if (this.spokenPage !== this.page) void this.readWhenQuiet();
    this.placeButtons();
  }

  /** Lines the keyboard buttons up with the puppets. */
  placeButtons(): void {
    const { stage, hud } = this.parts;
    for (const puppet of this.book.spread(this.page)?.puppets ?? [])
      hud.placePuppet(puppet.def.id, puppet.target(stage.camera, stage.width, stage.height).bounds);
  }

  tapAt(point: Point): void {
    const spread = this.book.spread(this.page);
    if (!spread || this.book.openAmount < 0.6) return;
    const { stage } = this.parts;
    const targets = spread.puppets.map((p) => p.target(stage.camera, stage.width, stage.height));
    const id = pickTarget(point, targets, TAP_SLOP);
    if (id) this.tap(id);
    else this.tapPaper(point);
  }

  tap(id: string): void {
    const def = this.spreadDef;
    const puppet = this.book.spread(this.page)?.puppets.find((p) => p.def.id === id);
    if (!def || !puppet) return;
    this.quietFor = 0;
    const before = this.play;
    const result = tapPuppet(before, this.book.def.lesson, def, id);
    this.play = result.state;
    const { stage } = this.parts;
    const { bounds } = puppet.target(stage.camera, stage.width, stage.height);
    puppet.tap();
    this.respond(def, puppet, result, bounds);
  }

  private respond(def: SpreadDef, puppet: Puppet, result: TapResult, bounds: Bounds): void {
    const { audio, hud, stage } = this.parts;
    if (result.sound) void audio.effect(result.sound, { rate: 0.97 + Math.random() * 0.06 });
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
    if (def.moodAfter) stage.setMoodBetween(def.mood, def.moodAfter, result.state.found.length / def.puppets.length);
    this.sprinkle(puppet, result.foundAll);
    if (result.foundAll) this.celebrate();
  }

  private dressCoco(colour: string): void {
    const coco = this.book.spread(this.page)?.puppets.find((p) => p.def.art === 'coco');
    if (coco) coco.wear(`coco-${colour}`);
  }

  private sprinkle(puppet: Puppet, big: boolean): void {
    if (this.parts.calm) return;
    const at = puppet.root.getWorldPosition(new Vector3());
    at.y += puppet.def.h * 0.5 + (puppet.def.lift ?? 0);
    at.z -= 0.2;
    this.parts.confetti.burst(at, this.book.def.theme.letters, big ? 60 : 12, big ? 1.25 : 0.7);
  }

  private celebrate(): void {
    const { audio, hud } = this.parts;
    const bedtime = this.book.def.lesson === 'bedtime';
    const last = this.page === this.book.pageCount;
    void audio.effect('found-all', { delay: 0.9, volume: bedtime ? 0.4 : 0.8 });
    if (last && !bedtime) void audio.effect('cheer', { delay: 1.3, volume: 0.7 });
    hud.setNextReady(true);
  }

  /** A tap on bare paper still gets an answer. */
  private tapPaper(point: Point): void {
    const { stage, audio, confetti, calm } = this.parts;
    void audio.effect('tap', { rate: 0.8 + Math.random() * 0.5, volume: 0.5 });
    if (calm) return;
    const ray = new Vector3((point.x / stage.width) * 2 - 1, 1 - (point.y / stage.height) * 2, 0.5).unproject(stage.camera);
    const direction = ray.sub(stage.camera.position).normalize();
    const reach = (0.2 - stage.camera.position.y) / direction.y;
    if (reach > 0) confetti.burst(stage.camera.position.clone().addScaledVector(direction, reach), this.book.def.theme.letters, 6, 0.5);
  }

  /** After a quiet moment, something nobody has tapped yet gives a little wave. */
  private hint(): void {
    this.quietFor = HINT_AFTER - 4.5;
    const spread = this.book.spread(this.page);
    const waiting = spread?.puppets.filter((p) => !this.play.found.includes(p.def.id) && !p.isBusy) ?? [];
    waiting[Math.floor(Math.random() * waiting.length)]?.beckon();
  }
}
