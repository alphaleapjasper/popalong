/** 16 to 24 seconds. One book, four worlds, a page turned on every bar. */
import { busBook } from '../../src/data/books/bus.ts';
import { dinoBook } from '../../src/data/books/dino.ts';
import { seaBook } from '../../src/data/books/sea.ts';
import { spaceBook } from '../../src/data/books/space.ts';
import { sunBook } from '../../src/data/books/sun.ts';
import { MOODS } from '../../src/data/moods.ts';
import { Book } from '../../src/scene/Book.ts';
import { art, clayWord, cutTo, ease, focus, lerp, ramp, say, scene, smooth, sparkles, spring, stage, THREE, track, view } from '../core.js';

const START = 16;
let book;
let climb = 0;
/** When each world lands, the word it shouts, who says it, and what flies about. */
const ACTS = [
  { at: 16, spread: seaBook.spreads[0], mood: { ...MOODS.seaSurface, room: '#22a7d6' }, word: 'Splash!', colours: ['#ffffff', '#ffe04a', '#ff7a59', '#ffffff'], who: 'whale', dust: ['drop'], dustColours: ['#8fe0ff', '#d8f6ff', '#ffffff'], size: 2.05 },
  { at: 18, spread: dinoBook.spreads[0], mood: { ...MOODS.dinoDay, room: '#35b98f' }, word: 'Roar!', colours: ['#ffe04a', '#ff7a3c', '#ffffff', '#ff5a4a'], who: 'trex', dust: ['leaf'], dustColours: ['#7fdc6a', '#c4f08a'], size: 2.4 },
  { at: 20, spread: busBook.spreads[0], mood: { ...MOODS.townMorning, room: '#ffc02e' }, word: 'Beep beep!', colours: ['#e2402f', '#ffffff', '#1f9fd6'], who: 'bus', dust: ['star', 'bead'], dustColours: ['#ffffff', '#e2402f', '#1f9fd6'], size: 1.75 },
  { at: 22, spread: spaceBook.spreads[1], mood: { ...MOODS.launchCount, room: '#4b3bb0' }, word: 'Blast off!', colours: ['#ffe04a', '#ff7a59', '#8fe0ff', '#ffffff'], who: 'rocket', dust: ['star'], dustColours: ['#ffe04a', '#ff9a4d', '#ffffff'], size: 1.85 },
];

export const worlds = {
  name: 'worlds',
  from: 16,
  to: 24,
  early: 2.2,
  async build() {
    book = new Book({ ...sunBook, theme: { ...sunBook.theme, board: '#e2402f' }, spreads: ACTS.map((a) => a.spread) }, 1.7, art, 1);
    scene.add(book.root);
    await book.prepareCover();
    for (let i = 1; i <= ACTS.length; i += 1) await book.prepareSpread(i);
    book.turnTo(1);
    for (const act of ACTS) {
      act.clay = await clayWord(act.word, { size: act.size, colours: act.colours });
      act.clay.root.position.set(0, 3.15, -2.45);
      act.clay.root.visible = false;
      scene.add(act.clay.root);
    }
    cutTo(ACTS[0].mood);
  },
  tick(t, dt, clock) {
    ACTS.forEach((act, i) => {
      const is = (at) => t + 1e-6 >= at && t - dt + 1e-6 < at;
      // The page starts to turn half a second early, so that its world is up on the beat.
      if (i && is(act.at - 0.5)) {
        book.grab = 0.95;
        book.turnTo(i + 1);
        stage.setMood(act.mood);
      }
      const cast = book.spread(i + 1)?.puppets ?? [];
      const lead = cast.find((p) => p.def.id === act.who) ?? cast[0];
      if (is(act.at + 0.5)) {
        lead?.tap();
        sparkles.burst(lead.heart(), act.dust, act.dustColours, 60, 1.35);
      }
      if (is(act.at + 1)) cast.filter((p) => p !== lead).forEach((p) => p.tap());
      act.clay.root.visible = t > act.at + 0.34 && t < act.at + 1.95;
      act.clay.letters.forEach((letter, k) => {
        const up = spring(t - act.at - 0.36 - k * 0.035, 12, 0.46);
        const away = ease.in(ramp(t, act.at + 1.42 + k * 0.02, act.at + 1.72 + k * 0.02));
        const n = letter.home.x / 3.4;
        letter.root.position.set(letter.home.x, lerp(-3, 0, up) - n * n * 0.22 + away * 5, -Math.abs(n) * 0.1);
        letter.root.rotation.set(-0.1, 0, -n * 0.13 + Math.sin(clock * 9 + k) * 0.035 + (1 - up) * 0.8);
        letter.root.scale.setScalar(act.size * Math.max(0.001, up));
      });
    });
    const hurry = ACTS.some((a) => t > a.at - 0.5 && t < a.at + 0.45) ? 2.7 : 1;
    if (ACTS.some((a) => t > a.at - 0.35 && t < a.at + 0.1)) for (let i = 0; i < 4; i += 1) stage.update(dt, clock);
    // Small steps, so that the paper bends smoothly even in a hurry.
    for (let i = 0; i < 2; i += 1) book.update((dt * hurry) / 2, clock, 1);
    // The rocket has somewhere to be.
    const rocket = book.spread(4)?.puppets.find((p) => p.def.id === 'rocket');
    climb = rocket ? rocket.stage.position.y : 0;
    void START;
  },
  look(t) {
    const [yaw, pitch, far, x, y, z, fov] = path(t);
    Object.assign(view, { yaw, pitch, far, fov, roll: Math.sin((t - 16) * Math.PI * 0.5) * 1.6, breath: 0.8, shake: ACTS.reduce((s, a) => s + (t > a.at + 0.5 ? 0.05 * Math.exp(-(t - a.at - 0.5) * 9) : 0), 0) });
    view.at.set(x, y + (t > 22 ? Math.min(climb, 7) * 0.8 : 0), z);
    focus.at = far - 0.4;
    focus.open = 10;
  },
  over(t) {
    void [say, t, smooth, THREE];
  },
};
const path = track([
  [16, -10, 48, 11.6, 0, 1.1, 0, 34], [16.6, -16, 15, 9.6, 0, 1.75, 0, 34], [17.4, -10, 17, 9.2, 0, 1.75, 0, 34],
  [17.85, 0, 30, 10.4, 0, 1.4, 0, 34], [18.5, 16, 13, 9.4, 0.2, 1.8, 0, 34], [19.4, 10, 15, 9.0, 0.1, 1.8, 0, 34],
  [19.85, 0, 32, 10.4, 0, 1.4, 0, 34], [20.5, -17, 14, 9.5, 0, 1.75, 0, 34], [21.4, -9, 16, 9.0, 0, 1.75, 0, 34],
  [21.85, 0, 30, 10.4, 0, 1.4, 0, 34], [22.5, 12, 12, 9.4, 0, 1.9, 0, 34], [23.2, 5, 12, 9.2, 0, 1.95, 0, 34], [24, 0, 4, 8.6, 0, 2.1, 0, 40],
]);
