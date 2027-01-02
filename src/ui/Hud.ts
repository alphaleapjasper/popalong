import type { Bounds, Point } from '../core/pick';
import { sentencesOf } from '../core/sentences';
import { isNativeBook } from '../data/files';
import type { BookDef, BookId, SpreadDef } from '../data/types';
import { ICONS, type Icon } from './icons';
import { paintButton, paintLabel, paintLetter, type Tones, type Word } from './paint';

export interface HudEvents {
  readonly openBook: (id: BookId) => void;
  readonly previewBook: (id: BookId) => void;
  /** A tap on the bookcase, but not on a book. Measured from the top of the page. */
  readonly tapWall: (point: Point) => void;
  readonly home: () => void;
  readonly next: () => void;
  readonly back: () => void;
  readonly readAgain: () => void;
  readonly toggleSound: () => void;
  readonly toggleFullScreen: () => void;
  readonly tapPuppet: (id: string) => void;
}

const TITLE = 'Popalong';
const TITLE_COLOURS = ['#d8402f', '#f2a92b', '#1f9fb5', '#7b4fb0', '#4f9d4a', '#f2a92b', '#d8402f', '#34407f'];
const TILTS = [-6, 4, -3, 7, -5, 3, 6, -4];
const TONES = {
  next: { face: '#e2b23c', side: '#9a6a14' },
  ready: { face: '#7cb060', side: '#3c6c2c' },
  back: { face: '#8fb8cc', side: '#3c6c88' },
  home: { face: '#d08a74', side: '#8c4434' },
  sound: { face: '#e4dcc4', side: '#a89468' },
  full: { face: '#e4dcc4', side: '#a89468' },
} as const satisfies Record<string, Tones>;
/** How long a word takes to light up. */
const LIGHT_UP_MS = 130;

function make<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className: string,
  attributes: Readonly<Record<string, string>> = {},
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  element.className = className;
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  return element;
}

function cutLetters(text: string, colours: readonly string[]): DocumentFragment {
  const fragment = document.createDocumentFragment();
  let count = 0;
  for (const letter of text) {
    const span = make('span', letter === ' ' ? 'gap' : 'letter');
    span.textContent = letter === ' ' ? '\u00a0' : letter;
    if (letter !== ' ') {
      span.style.setProperty('--ink', colours[count % colours.length] ?? '#d8402f');
      span.style.setProperty('--tilt', `${TILTS[count % TILTS.length]}deg`);
      span.style.setProperty('--order', String(count));
      count += 1;
    }
    fragment.append(span);
  }
  return fragment;
}

/** Like `cutLetters`, but every letter is a little painting. */
function paintLetters(text: string, colours: readonly string[], size: number): DocumentFragment {
  const fragment = document.createDocumentFragment();
  [...text].forEach((letter, i) => {
    const span = make('span', letter === ' ' ? 'gap' : 'painted');
    if (letter !== ' ') {
      const canvas = document.createElement('canvas');
      paintLetter(canvas, letter, colours[i % colours.length] ?? '#d8402f', size);
      span.style.setProperty('--tilt', `${TILTS[i % TILTS.length]}deg`);
      span.style.setProperty('--order', String(i));
      span.append(canvas);
    }
    fragment.append(span);
  });
  return fragment;
}

interface Disc {
  readonly button: HTMLButtonElement;
  readonly canvas: HTMLCanvasElement;
  icon: Icon;
  tones: Tones;
}

function place(element: HTMLElement, { left, top, right, bottom }: Bounds): void {
  element.style.transform = `translate(${left}px, ${top}px)`;
  element.style.width = `${right - left}px`;
  element.style.height = `${bottom - top}px`;
}

/** Everything drawn in HTML: titles, words and buttons. */
export class Hud {
  readonly root: HTMLElement;
  private readonly masthead = make('header', 'masthead');
  private readonly shelf = make('nav', 'shelf', { 'aria-label': 'Books' });
  private readonly reader = make('section', 'reader', { hidden: '' });
  private readonly touchables = make('div', 'touchables', { role: 'group', 'aria-label': 'Things to tap' });
  /** As tall as the whole bookcase, so the browser does the scrolling. */
  private readonly wall = make('div', 'wall');
  private readonly bar = make('footer', 'bar');
  private readonly caption = make('button', 'caption', { type: 'button', title: 'Read it again' });
  private readonly bursts = make('div', 'bursts', { 'aria-hidden': 'true' });
  private readonly notice = make('div', 'note', { role: 'alert', hidden: '' });
  private readonly status = make('p', 'visually-hidden', { role: 'status' });
  private readonly sound: HTMLButtonElement;
  private readonly full: HTMLButtonElement;
  private readonly next: HTMLButtonElement;
  private readonly back: HTMLButtonElement;
  private noteTimer = 0;
  private readonly events: HudEvents;
  private words: HTMLElement[] = [];
  private spokenWord = -1;
  private readonly label = document.createElement('canvas');
  private readonly script = make('span', 'script');
  private readonly discs = new Map<string, Disc>();
  private labelColour = '#d8402f';
  private litSince = 0;
  private repaint = 0;
  private readonly longestText: string;

  constructor(host: HTMLElement, books: readonly BookDef[], events: HudEvents) {
    this.root = host;
    this.events = events;
    this.longestText = books.flatMap((b) => b.spreads.map((p) => p.text)).reduce((a, b) => (b.length > a.length ? b : a), '');
    const heading = make('h1', 'title', { 'aria-label': TITLE });
    heading.append(cutLetters(TITLE, TITLE_COLOURS));
    this.masthead.append(heading);

    for (const book of books) {
      const button = make('button', 'book', { type: 'button', 'data-book': book.id, 'aria-label': book.title });
      button.addEventListener('click', () => events.openBook(book.id));
      button.addEventListener('pointerenter', () => events.previewBook(book.id));
      button.addEventListener('focus', () => events.previewBook(book.id));
      this.wall.append(button);
    }

    this.shelf.append(this.wall);
    this.shelf.addEventListener('click', (event) => {
      if (!(event.target as Element).closest('button'))
        events.tapWall({ x: event.clientX, y: event.clientY + this.shelf.scrollTop });
    });

    this.back = this.disc('back', 'Turn back', ICONS.back, events.back);
    this.next = this.disc('next', 'Next page', ICONS.next, events.next);
    this.caption.addEventListener('click', events.readAgain);
    this.label.className = 'label';
    this.caption.append(this.label, this.script);
    this.bar.append(this.back, this.caption, this.next);
    this.reader.append(this.disc('home', 'Back to the books', ICONS.home, events.home), this.touchables, this.bar);
    this.sound = this.disc('sound', 'Sound', ICONS.soundOn, events.toggleSound);
    this.full = this.disc('full', 'Full screen', ICONS.fill, events.toggleFullScreen);
    this.full.hidden = true;
    host.append(this.masthead, this.shelf, this.reader, this.full, this.sound, this.bursts, this.notice, this.status);
    const watch = new ResizeObserver(() => this.paintAll());
    for (const { button } of this.discs.values()) watch.observe(button);
    watch.observe(this.caption);
    void document.fonts.ready.then(() => this.paintAll());
  }

  private disc(name: keyof typeof TONES, label: string, icon: Icon, action: () => void): HTMLButtonElement {
    const button = make('button', `disc ${name}`, { type: 'button', 'aria-label': label });
    const canvas = document.createElement('canvas');
    canvas.className = 'face';
    button.append(canvas);
    button.addEventListener('click', action);
    this.discs.set(name, { button, canvas, icon, tones: TONES[name] });
    return button;
  }

  private redraw(name: string, change: Partial<Pick<Disc, 'icon' | 'tones'>> = {}): void {
    const disc = this.discs.get(name);
    if (!disc) return;
    Object.assign(disc, change);
    if (disc.button.offsetWidth) paintButton(disc.canvas, disc.button.offsetWidth, disc.tones, disc.icon);
  }

  private paintAll(): void {
    for (const name of this.discs.keys()) this.redraw(name);
    this.paintCaption();
  }

  /** Paints the label, and keeps painting for the moment it takes a word to light up. */
  private paintCaption(): void {
    window.cancelAnimationFrame(this.repaint);
    const { offsetWidth: width, offsetHeight: height } = this.caption;
    if (!width) return;
    const corner = this.caption.getBoundingClientRect();
    const words: Word[] = this.words.map((element) => {
      const box = element.getBoundingClientRect();
      return { text: element.textContent ?? '', x: box.left - corner.left, y: box.top - corner.top, width: box.width, height: box.height };
    });
    const { fontWeight, fontSize, fontFamily } = getComputedStyle(this.caption);
    const glow = Math.min(1, (performance.now() - this.litSince) / LIGHT_UP_MS);
    paintLabel(this.label, width, height, `${fontWeight} ${fontSize} ${fontFamily}`, words, this.spokenWord, glow, this.labelColour);
    if (glow < 1 && this.spokenWord >= 0) this.repaint = window.requestAnimationFrame(() => this.paintCaption());
  }

  /** `from` is the book that was just put back, so keyboard users carry on where they were. */
  showShelf(from?: BookId): void {
    this.reader.hidden = true;
    this.shelf.inert = false;
    this.masthead.classList.remove('away');
    if (from) this.shelf.querySelector<HTMLElement>(`[data-book="${from}"]`)?.focus({ preventScroll: true });
  }

  /** Out of reach, but not out of the page, or it would forget how far down it was scrolled. */
  hideShelf(): void {
    this.shelf.inert = true;
    this.masthead.classList.add('away');
  }

  /** While a book is still flying to the table there is only a way back. */
  showTravelling(): void {
    this.clearNote();
    this.reader.hidden = false;
    this.bar.hidden = true;
    this.touchables.replaceChildren();
    this.reader.querySelector<HTMLElement>('.home')?.focus({ preventScroll: true });
  }

  showReader(): void {
    this.reader.hidden = false;
    this.bar.hidden = false;
    this.next.focus({ preventScroll: true });
    this.fitCaption();
  }

  hideReader(): void {
    this.reader.hidden = true;
    this.clearNote();
  }

  /** Lines the buttons up with the books, on a page as tall as the bookcase. */
  placeBooks(spots: ReadonlyMap<BookId, Bounds>, height: number): void {
    this.wall.style.height = `${height}px`;
    for (const button of this.wall.querySelectorAll<HTMLElement>('.book')) {
      const bounds = spots.get(button.dataset.book as BookId);
      if (bounds) place(button, bounds);
    }
  }

  /** How far down the bookcase the reader has scrolled, in pixels. */
  get scrolled(): number {
    return this.shelf.scrollTop;
  }

  scrollTo(pixels: number, gently = false): void {
    this.shelf.scrollTo({ top: pixels, behavior: gently ? 'smooth' : 'instant' });
  }

  /** The title is part of the bookcase, so it moves in the very same frame. */
  moveTitle(scrolled: number): void {
    this.masthead.style.translate = `0 ${-scrolled}px`;
  }

  setPage(book: BookDef, spread: SpreadDef, number: number): void {
    this.bursts.classList.toggle('film-calls', isNativeBook(book.id));
    this.bar.classList.toggle('film-bar', isNativeBook(book.id));
    // Whole sentences stay together, so a line only breaks where a reader would pause.
    const sentences = sentencesOf(spread.text).map((sentence) => {
      const line = make('span', 'sentence');
      for (const word of sentence.split(/\s+/)) {
        const span = make('span', 'word');
        span.textContent = word;
        line.append(span, ' ');
      }
      return line;
    });
    this.words = sentences.flatMap((line) => [...line.querySelectorAll<HTMLElement>('.word')]);
    this.spokenWord = -1;
    this.script.replaceChildren(...sentences.flatMap((line) => [line, ' ']));
    // White letters need a darker ground than the yellow farm cover.
    this.labelColour = book.id === 'sun' ? '#3a2f86' : book.theme.board;
    this.fitCaption();
    this.caption.setAttribute('aria-label', `${spread.text} Read it again.`);
    const last = number === book.spreads.length;
    this.next.setAttribute('aria-label', last ? 'The end. Back to the books' : 'Next page');
    this.redraw('next', { icon: last ? ICONS.home : ICONS.next });
    this.setNextReady(false);
    // The button being focused is about to go, so move on to the one that always stays.
    if (this.touchables.contains(document.activeElement)) this.next.focus({ preventScroll: true });
    this.touchables.replaceChildren(
      ...spread.puppets.map((puppet) => {
        const button = make('button', 'touchable', { type: 'button', 'data-puppet': puppet.id, 'aria-label': puppet.name });
        button.addEventListener('click', () => this.events.tapPuppet(puppet.id));
        return button;
      }),
    );
  }

  /** Trims the paper to the width of its widest line. */
  fitCaption(): void {
    this.caption.style.width = '';
    if (!this.script.childElementCount || this.reader.hidden) return;
    const lines = [...this.script.children].map((line) => line.getBoundingClientRect());
    const rows = new Map<number, { left: number; right: number }>();
    for (const { left, right, bottom } of lines) {
      const row = Math.round(bottom / 8);
      const seen = rows.get(row);
      rows.set(row, { left: Math.min(left, seen?.left ?? left), right: Math.max(right, seen?.right ?? right) });
    }
    if (rows.size < 2) return this.paintAll();
    const widest = Math.max(...[...rows.values()].map((r) => r.right - r.left));
    const { paddingLeft, paddingRight } = getComputedStyle(this.caption);
    this.caption.style.width = `${Math.ceil(widest + parseFloat(paddingLeft) + parseFloat(paddingRight) + 2)}px`;
    this.paintAll();
  }

  placePuppet(id: string, bounds: Bounds): void {
    const button = this.touchables.querySelector<HTMLElement>(`[data-puppet="${CSS.escape(id)}"]`);
    if (button) place(button, bounds);
  }

  /** Lights up the word being read. */
  setSpokenWord(index: number): void {
    if (index === this.spokenWord) return;
    this.spokenWord = index;
    this.litSince = performance.now();
    this.paintCaption();
  }

  /** Makes the next-page button bounce once the page has been explored. */
  setNextReady(ready: boolean): void {
    this.next.classList.toggle('ready', ready);
    this.redraw('next', { tones: ready ? TONES.ready : TONES.next });
  }

  setMuted(muted: boolean): void {
    this.redraw('sound', { icon: muted ? ICONS.soundOff : ICONS.soundOn });
    this.sound.setAttribute('aria-label', muted ? 'Turn sound on' : 'Turn sound off');
  }

  /** Only where the browser can do it. */
  offerFullScreen(): void {
    this.full.hidden = false;
  }

  setFullScreen(isFull: boolean): void {
    this.redraw('full', { icon: isFull ? ICONS.shrink : ICONS.fill });
    this.full.setAttribute('aria-label', isFull ? 'Leave full screen' : 'Full screen');
  }

  burst(text: string, x: number, y: number, colours: readonly string[]): void {
    const burst = make('div', text.length <= 1 ? 'burst number' : 'burst');
    burst.style.setProperty('--length', String(text.length));
    // Read aloud by the browser's own voice if anybody asks, and looked for by the tests.
    const plain = make('span', 'plain');
    plain.textContent = text;
    this.bursts.append(burst);
    burst.append(plain, paintLetters(text, colours, parseFloat(getComputedStyle(burst).fontSize)));
    const room = this.bursts.classList.contains('film-calls') && y < burst.offsetHeight + 100
      ? window.innerWidth - (this.full.hidden ? this.sound : this.full).getBoundingClientRect().left + 10 : 12;
    const half = Math.min(window.innerWidth / 2, burst.offsetWidth / 2 + room);
    const left = Math.min(Math.max(x, half), window.innerWidth - half);
    burst.style.left = `${left}px`;
    burst.style.top = `${Math.max(y, burst.offsetHeight + 8)}px`;
    window.setTimeout(() => burst.remove(), 1700);
    while (this.bursts.childElementCount > 4) this.bursts.firstElementChild?.remove();
  }

  announce(message: string): void {
    // Clearing first makes screen readers repeat a message that has not changed.
    this.status.textContent = '';
    window.requestAnimationFrame(() => (this.status.textContent = message));
  }

  /** A message for the grown-up, with a way to put things right where there is one. */
  note(message: string, action?: { readonly label: string; readonly run: () => void }): void {
    this.clearNote();
    const text = make('p', '');
    text.textContent = message;
    this.notice.append(text);
    if (action) {
      const button = make('button', 'note-action', { type: 'button' });
      button.textContent = action.label;
      button.addEventListener('click', () => {
        this.clearNote();
        action.run();
      });
      this.notice.append(button);
    } else {
      this.noteTimer = window.setTimeout(() => this.clearNote(), 6000);
    }
    this.notice.hidden = false;
  }

  clearNote(): void {
    window.clearTimeout(this.noteTimer);
    this.notice.hidden = true;
    this.notice.replaceChildren();
  }

  /** Shares of the screen the book must stay clear of. */
  clearMargins(height: number): { top: number; bottom: number; side: number } {
    const wasHidden = [this.reader.hidden, this.bar.hidden] as const;
    this.reader.hidden = false;
    this.bar.hidden = false;
    const shown = [...this.script.childNodes];
    this.caption.style.width = '';
    this.script.textContent = this.longestText;
    const bar = this.bar.getBoundingClientRect();
    this.script.replaceChildren(...shown);
    [this.reader.hidden, this.bar.hidden] = wasHidden;
    return { top: 0.035, bottom: Math.min(0.42, (height - bar.top) / height + 0.012), side: 0.012 };
  }

  /** Where the title goes, in pixels down the page, and how much of the screen's width it may use. */
  get titleRoom(): { readonly middle: number; readonly height: number; readonly share: number } {
    const heading = this.masthead.querySelector('.title') as HTMLElement;
    return { middle: heading.offsetTop + heading.offsetHeight * 0.54, height: heading.offsetHeight * 1.02, share: heading.offsetWidth / window.innerWidth * 1.04 };
  }

  /** Nothing on the page may move by itself while the picture is at rest, or the whole screen would have to be put together again and again. */
  setResting(resting: boolean): void {
    this.next.classList.toggle('still', resting);
  }

  /** Hides the printed title once the wooden one is up. It still holds the space, and screen readers still read it. */
  setTitleSculpted(sculpted: boolean): void {
    this.masthead.classList.toggle('sculpted', sculpted);
  }

  /** Height of the title and the space around it, in pixels. */
  get heroHeight(): number {
    return this.masthead.offsetHeight;
  }
}
