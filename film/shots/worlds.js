/** 16 to 25.4 seconds. One book, four worlds, a page turned on every bar. The last one leaves in a cloud of smoke. */
import { busBook } from '../../src/data/books/bus.ts';
import { dinoBook } from '../../src/data/books/dino.ts';
import { seaBook } from '../../src/data/books/sea.ts';
import { spaceBook } from '../../src/data/books/space.ts';
import { sunBook } from '../../src/data/books/sun.ts';
import { MOODS } from '../../src/data/moods.ts';
import { Book } from '../../src/scene/Book.ts';
import { art, camera, clayWord, cutTo, ease, filmProp, focus, lerp, pick, placeCamera, ramp, scene, SHAPE, smooth, sparkles, spring, stage, TALL, THREE, track, view } from '../core.js';
import { STUDIO } from '../looks.js';
import { FULL, hangCurtain, lightEngines, moveCurtain, NEAR } from '../smoke.js';

const LIFT = 23;
let book;
let curtain;
let smoke;
let jet;
/** Where the rocket has got to, from the pad: straight up, then right over our heads. */
const flight = track(pick(
  [[22.98, 0, 0, 0], [23.3, 0, 0.3, 0], [23.65, 0, 1.25, 0], [24.0, 0.05, 2.9, 0.2], [24.3, 0.2, 4.0, 2.2], [24.56, 0.8, 4.5, 6.2], [24.8, 2.2, 5.3, 12.6]],
  [[22.98, 0, 0, 0], [23.3, 0, 0.3, 0], [23.65, 0, 1.35, 0], [24.0, 0, 3.3, 0.2], [24.3, -0.02, 4.9, 2.2], [24.56, -0.15, 5.9, 6.2], [24.8, -0.35, 7.4, 13]],
));
/** When each world lands, the word it shouts, who says it, and what flies about. */
const ACTS = [
  { at: 16, spread: seaBook.spreads[0], mood: { ...MOODS.seaSurface, room: '#22a7d6' }, word: 'Splash!', colours: ['#ffffff', '#ffe04a', '#ff7a59', '#ffffff'], who: 'whale', dust: ['drop'], dustColours: ['#8fe0ff', '#d8f6ff', '#ffffff'], size: pick(2.05, 1.42) },
  { at: 18, spread: dinoBook.spreads[0], mood: { ...MOODS.dinoDay, room: '#35b98f' }, word: 'Roar!', colours: ['#ffe04a', '#ff7a3c', '#ffffff', '#ff5a4a'], who: 'trex', dust: ['leaf'], dustColours: ['#7fdc6a', '#c4f08a'], size: pick(2.4, 1.86) },
  { at: 20, spread: busBook.spreads[0], mood: { ...MOODS.townMorning, room: '#ffc02e' }, word: pick('Beep beep!', 'Beep/beep!'), colours: ['#e2402f', '#ffffff', '#1f9fd6'], who: 'bus', dust: ['star', 'bead'], dustColours: ['#ffffff', '#e2402f', '#1f9fd6'], size: pick(1.75, 1.72) },
  { at: 22, spread: spaceBook.spreads[1], mood: { ...MOODS.launchCount, room: '#4b3bb0' }, word: pick('Blast off!', 'Blast/off!'), colours: ['#ffe04a', '#ff7a59', '#8fe0ff', '#ffffff'], who: 'rocket', dust: ['star'], dustColours: ['#ffe04a', '#ff9a4d', '#ffffff'], size: pick(1.85, 1.82) },
];

export const worlds = {
  name: 'worlds',
  from: 16,
  to: FULL,
  early: 2.2,
  async build() {
    book = new Book({ ...sunBook, theme: { ...sunBook.theme, board: '#e2402f' }, spreads: ACTS.map((a) => a.spread) }, SHAPE, art, 1);
    scene.add(book.root);
    await book.prepareCover();
    for (let i = 1; i <= ACTS.length; i += 1) await book.prepareSpread(i);
    book.turnTo(1);
    for (const act of ACTS) {
      act.root = new THREE.Group();
      act.letters = [];
      const lines = act.word.split('/');
      for (const [n, line] of lines.entries()) {
        const word = await clayWord(line, { size: act.size, colours: act.colours });
        act.root.add(word.root);
        act.letters.push(...word.letters.map((letter) => ({ ...letter, y: ((lines.length - 1) / 2 - n) * act.size * 0.88 })));
      }
      act.root.position.set(...pick([0, 3.15, -2.45], [0, lines.length > 1 ? 4.95 : 4.6, -2.2]));
      act.root.visible = false;
      scene.add(act.root);
    }
    curtain = await hangCurtain();
    // Everybody stands still on the last page for a moment, to see where the rocket is.
    const pad = new THREE.Vector3(0, 0.12, 0.35);
    jet = await filmProp('jet');
    jet.castShadow = jet.receiveShadow = false;
    smoke = await lightEngines(pad, (t) => {
      const [x, y, z] = flight(t);
      return new THREE.Vector3(pad.x + x, pad.y + 0.15 + y, pad.z + z);
    });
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
      if (act.who === 'rocket') {
        // Five, four, three, two, one.
        const lights = cast.filter((p) => p !== lead).sort((a, b) => a.home.x - b.home.x);
        lights.forEach((p, k) => is(act.at + 0.42 + k * 0.115) && p.tap());
        if (is(act.at + 0.42)) lead.toy.strike('b');
        if (is(LIFT)) sparkles.burst(lead.heart(), act.dust, act.dustColours, 80, 1.7);
      } else {
        if (is(act.at + 0.5)) {
          lead?.tap();
          sparkles.burst(lead.heart(), act.dust, act.dustColours, 60, 1.35);
        }
        if (is(act.at + 1)) cast.filter((p) => p !== lead).forEach((p) => p.tap());
      }
      if (TALL) {
        // There is no room to spare at the sides, so the words swing round with the camera.
        const yaw = (path(t)[0] * Math.PI) / 180;
        act.root.position.x = act.root.position.z * Math.tan(yaw);
        act.root.rotation.y = yaw * 0.7;
      }
      act.root.visible = t > act.at + 0.34 && t < act.at + 1.95;
      act.letters.forEach((letter, k) => {
        // Two lines leave no room to bounce about, so there the letters glide into place and only swell.
        const two = letter.y !== 0;
        const since = t - act.at - 0.36 - k * 0.035;
        const up = spring(since, 12, two ? 0.3 : 0.46);
        const rise = two ? ease.out(ramp(since, 0, 0.32)) : up;
        // The lower line of two is in the rocket's way.
        const go = act.at + 1.42 + k * 0.02 - (letter.y < 0 && act.who === 'rocket' ? 0.24 : 0);
        const away = ease.in(ramp(t, go, go + 0.3));
        const n = letter.home.x / pick(3.4, 2.7);
        letter.root.position.set(letter.home.x, letter.y + lerp(letter.y < 0 ? -1.2 : -3, 0, rise) - n * n * 0.22 + away * (act.who === 'rocket' ? 9 : 5), -Math.abs(n) * 0.1);
        letter.root.rotation.set(-0.1, 0, -n * 0.13 + Math.sin(clock * 9 + k) * 0.035 + (1 - up) * 0.8);
        letter.root.scale.setScalar(act.size * Math.max(0.001, up));
      });
    });
    const hurry = ACTS.some((a) => t > a.at - 0.5 && t < a.at + 0.45) ? 2.7 : 1;
    if (ACTS.some((a) => t > a.at - 0.35 && t < a.at + 0.1)) for (let i = 0; i < 4; i += 1) stage.update(dt, clock);
    // Small steps, so that the paper bends smoothly even in a hurry.
    for (let i = 0; i < 2; i += 1) book.update((dt * hurry) / 2, clock, 1);
    const rocket = book.spread(4)?.puppets.find((p) => p.def.id === 'rocket');
    if (rocket && t > 22.4) fly(rocket, t, clock);
    smoke(t);
    // Behind the smoke, the lamps are changed for the next scene.
    if (t >= 24.98 && t - dt < 24.98) stage.setMood(STUDIO);
    if (t > 24.98) for (let i = 0; i < 9; i += 1) stage.update(dt, clock);
  },
  look(t) {
    const [yaw, pitch, far, x, y, z, fov] = path(t);
    Object.assign(view, { yaw, pitch, far, fov, roll: Math.sin((t - 16) * Math.PI * 0.5) * 1.6, breath: 0.8, shake: ACTS.reduce((s, a) => s + (t > a.at + 0.5 ? 0.05 * Math.exp(-(t - a.at - 0.5) * 9) : 0), 0) });
    view.at.set(x, y, z);
    // The whole pad shakes, and more so as the rocket goes by.
    if (t > 22.4) view.shake += 0.018 * smooth(ramp(t, 22.4, 22.95)) * (1 - smooth(ramp(t, 24.9, 25.2))) + 0.05 * Math.exp(-(((t - 24.62) / 0.16) ** 2));
    if (t > 23.6) view.roll *= 1 - smooth(ramp(t, 23.6, 24.6));
    const smoky = smooth(ramp(t, 24.45, 25.1));
    focus.open = lerp(10, 11, smoky);
    placeCamera(t);
    // The rocket stays sharp all the way over our heads.
    const [rx, ry, rz] = flight(t);
    const near = Math.max(1.6, -new THREE.Vector3(rx, ry + 1.2, rz + 0.35).applyMatrix4(camera.matrixWorldInverse).z - 0.3);
    focus.at = lerp(lerp(far - 0.4, near, smooth(ramp(t, 23.7, 24.1)) * (1 - smooth(ramp(t, 24.56, 24.72)))), NEAR, smoky);
    moveCurtain(curtain, t);
  },
};
/** Shakes on the pad, climbs, then leans over towards us on its way out. */
function fly(rocket, t, clock) {
  const [x, y, z] = flight(t);
  const ready = smooth(ramp(t, 22.42, 22.95)) * (1 - smooth(ramp(t, 23.0, 23.5)));
  const lean = smooth(ramp(t, 23.85, 24.5)) * 0.85;
  rocket.stage.position.x += x + Math.sin(clock * 71) * 0.022 * ready;
  rocket.stage.position.y += y;
  rocket.stage.position.z += z;
  rocket.stage.rotation.x += lean;
  rocket.stage.rotation.z += Math.sin(t * 7) * 0.05 * smooth(ramp(t, 23.2, 23.6)) - x * 0.12;
  // It crouches, then stretches as it goes.
  const stretch = 1 - 0.1 * ready + 0.12 * smooth(ramp(t, 23.05, 23.5));
  rocket.stage.scale.y *= stretch;
  rocket.stage.scale.x /= Math.sqrt(stretch);
  rocket.stage.scale.z /= Math.sqrt(stretch);
  rocket.shade.material.opacity *= Math.exp(-y * 1.5);
  const bones = rocket.toy.named;
  // Its own puffs stay behind, now that there is real smoke, and the flame grows.
  bones.get('smoke')?.bone.scale.multiplyScalar(Math.max(0.0001, 1 - smooth(ramp(t, 22.9, 23.15))));
  bones.get('fire')?.bone.scale.setScalar(0.0001);
  const body = bones.get('body')?.bone;
  if (body && jet.parent !== body) body.add(jet);
  const roar = smooth(ramp(t, 22.9, 23.3));
  const wide = 0.8 * (0.25 + 0.75 * roar) * (1 + Math.sin(clock * 61) * 0.06);
  // It hangs from the nozzle.
  jet.position.copy(bones.get('fire').home).y += 0.02;
  jet.rotation.y = clock * 9;
  jet.scale.set(wide, (0.15 + 0.7 * roar) * (1 + Math.sin(clock * 47) * 0.09 + Math.sin(clock * 83) * 0.05), wide);
}

const path = track(pick([
  [16, -10, 48, 11.6, 0, 1.1, 0, 34], [16.6, -16, 15, 9.6, 0, 1.75, 0, 34], [17.4, -10, 17, 9.2, 0, 1.75, 0, 34],
  [17.85, 0, 30, 10.4, 0, 1.4, 0, 34], [18.5, 16, 13, 9.4, 0.2, 1.8, 0, 34], [19.4, 10, 15, 9.0, 0.1, 1.8, 0, 34],
  [19.85, 0, 32, 10.4, 0, 1.4, 0, 34], [20.5, -17, 14, 9.5, 0, 1.75, 0, 34], [21.4, -9, 16, 9.0, 0, 1.75, 0, 34],
  [21.85, 0, 30, 10.4, 0, 1.4, 0, 34], [22.5, 11, 12, 9.4, 0, 1.9, 0, 34], [23.0, 7, 12, 9.3, 0, 1.9, 0, 34], [23.6, 1, 9, 10.2, 0, 2.3, 0, 38], [24.0, -3, 5, 10.8, 0, 3.0, 0, 42],
  [24.45, -5, 3, 11.0, 0, 3.5, 0, 42], [24.85, -7, 10, 11.2, 0, 3.0, 0, 38], [FULL, -10, 46, 12.4, 0, 0.3, 0, 30],
], [
  [16, -10, 48, 13.6, 0, 1.4, 0, 44], [16.6, -15, 16, 11.4, 0, 2.35, 0, 44], [17.4, -9, 17, 11.0, 0, 2.35, 0, 44],
  [17.85, 0, 30, 12.2, 0, 1.9, 0, 44], [18.5, 15, 14, 11.2, 0.1, 2.4, 0, 44], [19.4, 9, 16, 10.8, 0, 2.4, 0, 44],
  [19.85, 0, 32, 12.2, 0, 1.9, 0, 44], [20.5, -15, 15, 11.4, 0, 2.45, 0, 44], [21.4, -8, 17, 11.0, 0, 2.45, 0, 44],
  [21.85, 0, 30, 12.2, 0, 1.9, 0, 44], [22.5, 11, 13, 11.4, 0, 2.5, 0, 44], [23.0, 8, 13, 11.2, 0, 2.5, 0, 44], [23.6, 3, 9, 11.4, 0, 3.0, 0, 46], [24.0, 0, 5, 11.8, 0, 3.9, 0, 50],
  [24.45, -2, 2, 12.0, 0, 4.6, 0, 50], [24.85, -4, 9, 12.4, 0, 4.0, 0, 48], [FULL, -9, 52, 16.2, 0, 0.3, 0.2, 44],
]));
