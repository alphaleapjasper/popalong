import type { Bounds, Point } from '../core/pick';
import { sentencesOf } from '../core/sentences';
import type { BookDef, BookId, SpreadDef } from '../data/types';
import { ICONS } from './icons';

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
  readonly tapPuppet: (id: string) => void;
}

const TITLE = 'Popalong';
const TITLE_COLOURS = ['#d8402f', '#f2a92b', '#1f9fb5', '#7b4fb0', '#4f9d4a', '#f2a92b', '#d8402f', '#34407f'];
const TILTS = [-6, 4, -3, 7, -5, 3, 6, -4];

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
    // Repeated on top, as a highlight.
    span.dataset.letter = letter;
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
  private readonly next: HTMLButtonElement;
  private readonly back: HTMLButtonElement;
  private noteTimer = 0;
  private readonly events: HudEvents;
  private words: HTMLElement[] = [];
  private spokenWord = -1;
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
    this.bar.append(this.back, this.caption, this.next);
    this.reader.append(this.disc('home', 'Back to the books', ICONS.home, events.home), this.touchables, this.bar);
    this.sound = this.disc('sound', 'Sound', ICONS.soundOn, events.toggleSound);
    host.append(this.masthead, this.shelf, this.reader, this.sound, this.bursts, this.notice, this.status);
  }

  private disc(name: string, label: string, icon: string, action: () => void): HTMLButtonElement {
    const button = make('button', `disc ${name}`, { type: 'button', 'aria-label': label });
    button.innerHTML = icon;
    button.addEventListener('click', action);
    return button;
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
    this.caption.replaceChildren(...sentences.flatMap((line) => [line, ' ']));
    this.fitCaption();
    this.caption.style.setProperty('--ink', book.theme.board);
    this.caption.setAttribute('aria-label', `${spread.text} Read it again.`);
    const last = number === book.spreads.length;
    this.next.setAttribute('aria-label', last ? 'The end. Back to the books' : 'Next page');
    this.next.innerHTML = last ? ICONS.home : ICONS.next;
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
    if (!this.caption.childElementCount || this.reader.hidden) return;
    const lines = [...this.caption.children].map((line) => line.getBoundingClientRect());
    const rows = new Map<number, { left: number; right: number }>();
    for (const { left, right, bottom } of lines) {
      const row = Math.round(bottom / 8);
      const seen = rows.get(row);
      rows.set(row, { left: Math.min(left, seen?.left ?? left), right: Math.max(right, seen?.right ?? right) });
    }
    if (rows.size < 2) return;
    const widest = Math.max(...[...rows.values()].map((r) => r.right - r.left));
    const { paddingLeft, paddingRight } = getComputedStyle(this.caption);
    this.caption.style.width = `${Math.ceil(widest + parseFloat(paddingLeft) + parseFloat(paddingRight) + 2)}px`;
  }

  placePuppet(id: string, bounds: Bounds): void {
    const button = this.touchables.querySelector<HTMLElement>(`[data-puppet="${CSS.escape(id)}"]`);
    if (button) place(button, bounds);
  }

  /** Lights up the word being read. */
  setSpokenWord(index: number): void {
    if (index === this.spokenWord) return;
    this.words[this.spokenWord]?.classList.remove('spoken');
    this.words[index]?.classList.add('spoken');
    this.spokenWord = index;
  }

  /** Makes the next-page button bounce once the page has been explored. */
  setNextReady(ready: boolean): void {
    this.next.classList.toggle('ready', ready);
  }

  setMuted(muted: boolean): void {
    this.sound.innerHTML = muted ? ICONS.soundOff : ICONS.soundOn;
    this.sound.setAttribute('aria-label', muted ? 'Turn sound on' : 'Turn sound off');
  }

  burst(text: string, x: number, y: number, colours: readonly string[]): void {
    const burst = make('div', text.length <= 1 ? 'burst number' : 'burst');
    burst.style.setProperty('--length', String(text.length));
    burst.append(cutLetters(text, colours));
    this.bursts.append(burst);
    const half = burst.offsetWidth / 2 + 12;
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
    const shown = [...this.caption.childNodes];
    this.caption.style.width = '';
    this.caption.textContent = this.longestText;
    const bar = this.bar.getBoundingClientRect();
    this.caption.replaceChildren(...shown);
    [this.reader.hidden, this.bar.hidden] = wasHidden;
    return { top: 0.035, bottom: Math.min(0.42, (height - bar.top) / height + 0.012), side: 0.012 };
  }

  /** Where the title goes, in pixels down the page, and how much of the screen's width it may use. */
  get titleRoom(): { readonly middle: number; readonly height: number; readonly share: number } {
    const heading = this.masthead.querySelector('.title') as HTMLElement;
    return { middle: heading.offsetTop + heading.offsetHeight * 0.54, height: heading.offsetHeight * 1.02, share: heading.offsetWidth / window.innerWidth * 1.04 };
  }

  /** Hides the printed title once the clay one is up. It still holds the space, and screen readers still read it. */
  setTitleSculpted(sculpted: boolean): void {
    this.masthead.classList.toggle('sculpted', sculpted);
  }

  /** Height of the title and the space around it, in pixels. */
  get heroHeight(): number {
    return this.masthead.offsetHeight;
  }
}
