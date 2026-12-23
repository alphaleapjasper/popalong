/** 48 to 61 seconds. Goodnight, everyone. Then one last pop. */
import { nightBook } from '../../src/data/books/night.ts';
import { MOODS } from '../../src/data/moods.ts';
import { Book } from '../../src/scene/Book.ts';
import { sowGrass } from '../../src/scene/grass.ts';
import { actor, art, clayWord, cutTo, ease, focus, H, lerp, pen, pick, prop, ramp, say, SCALE, scene, SHAPE, smooth, sparkles, spring, stage, TALL, THREE, toyMaterial, track, view, W } from '../core.js';
import { TITLE_COLOURS } from '../looks.js';

const DARK = { ...MOODS.forestDeepNight, room: '#27327a' };
let book;

export const night = {
  name: 'night',
  from: 48,
  to: 55.5,
  early: 3,
  async build() {
    book = new Book({ ...nightBook, spreads: [nightBook.spreads[4]] }, SHAPE, art, 1);
    scene.add(book.root);
    await book.prepareCover();
    await book.prepareSpread(1);
    book.turnTo(1);
    cutTo(DARK);
  },
  tick(t, dt, clock) {
    if (t + 1e-6 >= 53.1 && t - dt + 1e-6 < 53.1) book.turnTo(0);
    // Slowly, so as not to wake anybody.
    book.update(t > 53.1 ? dt * 0.8 : dt, clock, 1);
    const cover = (book.leaves.leaves[0]?.angle ?? 0) / Math.PI;
    book.root.position.x = (-book.format.pageWidth / 2) * (1 - cover);
    if (t > 48.8 && t - dt <= 48.8) for (const p of book.spread(1).puppets) if (p.def.id !== 'moon') p.tap();
    if (t > 50.9 && t - dt <= 50.9) book.spread(1).puppets.find((p) => p.def.id === 'moon')?.tap();
  },
  look(t) {
    const [yaw, pitch, far, x, y, z] = path(t);
    Object.assign(view, { yaw, pitch, far, fov: pick(28, 44), roll: 0, breath: 1, shake: 0 });
    view.at.set(x, y, z);
    focus.at = far - 0.2;
    focus.open = 24;
  },
  over(t) {
    const style = { size: 86, colour: '#ffffff', edge: '#10153f' };
    if (TALL) {
      say(t, [['And', 49.2], ['when', 49.36], ['the', 49.52], ['/'], ['day', 49.68], ['is', 49.84], ['done…', 50.08]], { ...style, size: 124, y: 1420, out: 50.95 });
      say(t, [['goodnight,', 51.17, '#ffe9a8'], ['/'], ['everyone.', 51.5, '#ffe9a8']], { ...style, size: 144, y: 1420, out: 53.0 });
    } else {
      say(t, [['And', 49.2], ['when', 49.36], ['the', 49.52], ['day', 49.68], ['is', 49.84], ['done…', 50.08]], { ...style, y: 985, out: 50.95 });
      say(t, [['goodnight,', 51.17, '#ffe9a8'], ['everyone.', 51.5, '#ffe9a8']], { ...style, y: 985, size: 96, out: 53.0 });
    }
    const fade = Math.max(1 - t / 0.35 + 48 / 0.35, 0, smooth(ramp(t, 54.95, 55.5)));
    if (fade > 0) {
      pen.save();
      pen.globalAlpha = Math.min(1, fade);
      pen.fillStyle = '#141a4a';
      pen.fillRect(0, 0, W * SCALE, H * SCALE);
      pen.restore();
    }
  },
};
const path = track(pick(
  [[48, 14, 14, 7.4, 0.6, 1.0, 0], [50.5, 3, 17, 8.8, 0.1, 1.15, 0], [52.8, -6, 20, 10.2, 0, 1.0, 0], [54.2, -3, 40, 9.0, 0, 0.3, 0], [55.5, 0, 54, 7.4, 0, 0.2, 0]],
  [[48, 12, 14, 9.4, 0.3, 1.2, 0], [50.5, 3, 18, 10.5, 0, 0.85, 0], [52.8, -5, 22, 11.0, 0, 0.7, 0], [54.2, -3, 44, 8.6, 0, 0.3, 0], [55.5, 0, 58, 6.6, 0, 0.2, 0]],
));

// --- the last page ---------------------------------------------------------------------------------

const POP = 58;
let card;
let owl;
let word;
let cover;
const twinkles = [];
/** The last picture. On a phone it is a poster: the name, the address, and the book standing at the foot of it. */
const BOOK = pick({ x: -4.3, scale: 1.18, turn: 0.24 }, { x: 0, scale: 1.2, turn: 0.2 });
const NAME = pick({ size: 2.05, at: [2.75, 5.75, 0] }, { size: 1.52, at: [0, 11.0, 0] });
const RISE = pick([1.6, 3.55], [2.0, 3.85]);
const TALE = pick({ x: 1240, tag: 580, size: 80, url: 698, font: 46, note: 806, small: 40 }, { x: 540, tag: 588, size: 116, url: 838, font: 52, note: 952, small: 46 });
export const end = {
  name: 'end',
  from: 55.5,
  to: 61,
  early: 0.5,
  async build() {
    cutTo({ ...MOODS.forestNight, room: '#2a3a92', ambient: 2.0, keyPower: 1.9 });
    const terrain = { halfWidth: 14, halfDepth: 4.2, height: (x) => 0.05 * Math.sin(x * 0.7), wetness: () => 0 };
    const meadow = toyMaterial({ instanced: true });
    const land = new THREE.Mesh(new THREE.PlaneGeometry(60, 9).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#27566e', roughness: 1 }));
    land.receiveShadow = true;
    land.position.y = -0.02;
    scene.add(land);
    for (const side of ['left', 'right']) scene.add(sowGrass({ kind: 'night', terrain, side, seed: 9, density: 0.55, paint: meadow, room: () => 1.7 }));
    for (const [name, x, z, tall] of [['mushroom-glow', -6.9, 1.4, 0.8], ['mushroom-glow', -1.6, 2.0, 0.62], ['mushroom-glow', 6.8, 1.2, 0.7], ['bluebell', -5.9, 2.3, 0.75], ['bluebell', 1.1, 2.4, 0.7], ['bluebell', 4.6, 1.9, 0.75], ['bluebell', 7.6, 2.2, 0.7], ...pick([['tree-pine', -9.8, -2.6, 5.4], ['tree-pine', 11.2, -2.4, 6.2], ['tree-pine', 12.6, 0.4, 5.0]], [['tree-pine', -3.9, -2.8, 5.0], ['tree-pine', 3.9, -2.6, 4.4], ['tree-pine', 5.4, -3.4, 6.0], ['tree-pine', -5.6, -3.4, 6.2], ['mushroom-glow', -2.7, 1.5, 0.75], ['mushroom-glow', 2.6, 1.7, 0.85], ['bluebell', 2.0, 2.4, 0.7], ['bluebell', -3.3, 2.1, 0.75]])]) {
      const thing = await prop(name);
      thing.geometry.computeBoundingBox();
      const { min, max } = thing.geometry.boundingBox;
      thing.scale.setScalar(tall / (max.y - min.y));
      thing.position.set(x, -min.y * thing.scale.y - 0.03, z);
      scene.add(thing);
    }
    for (const [x, y, size] of pick([[-8.6, 7.4, 0.34], [-1.7, 8.0, 0.26], [1.7, 7.7, 0.2], [5.4, 8.1, 0.3], [8.8, 6.9, 0.24], [-6.4, 8.3, 0.2]], [[-4.2, 13.9, 0.3], [-1.2, 14.9, 0.22], [2.6, 14.2, 0.32], [4.6, 11.0, 0.2], [-4.9, 9.4, 0.22], [4.4, 6.4, 0.26], [-4.4, 6.0, 0.18]])) {
      const star = await prop('star');
      star.position.set(x, y, -5);
      star.scale.setScalar(size * 2.2);
      scene.add(star);
      twinkles.push({ star, size: size * 2.2, x });
    }
    card = new Book(nightBook, SHAPE, art, 1);
    await card.prepareCover();
    cover = new THREE.Group();
    const { scale } = BOOK;
    card.root.scale.setScalar(scale);
    card.root.rotation.x = Math.PI / 2 - 0.13;
    card.root.position.set((-card.format.pageWidth / 2) * scale, ((card.format.pageDepth + 0.2) / 2) * scale, 0);
    cover.add(card.root);
    cover.position.set(BOOK.x, 0, 0);
    cover.rotation.y = BOOK.turn;
    scene.add(cover);
    owl = await actor('rooster', 2.5);
    owl.root.position.set(BOOK.x, 0, -0.75);
    owl.root.rotation.y = 0.12;
    scene.add(owl.root);
    word = await clayWord('Popalong', { size: NAME.size, colours: TITLE_COLOURS, tight: 0.045 });
    word.root.position.set(...NAME.at);
    scene.add(word.root);
  },
  tick(t, dt, clock) {
    const since = t - POP;
    const shiver = Math.exp(-Math.max(0, since) * 5) * (since > 0 ? Math.sin(since * 32) * 0.09 : smooth(ramp(t, 57.3, 58)) * Math.sin(t * 46) * 0.02);
    cover.rotation.z = shiver;
    const up = spring(since, 11, 0.5);
    owl.root.visible = since > 0;
    owl.root.position.y = lerp(...RISE, up);
    owl.root.scale.set(1 + (1 - up) * 0.2, Math.max(0.01, 0.6 + 0.4 * up), 1);
    if (since >= 0 && since - dt < 0) {
      owl.toy.strike('b');
      sparkles.burst(new THREE.Vector3(BOOK.x, RISE[1] + 1.05, 0.4), ['star', 'heart', 'paper'], ['#ffe04a', '#ffffff', '#ff7a59', '#8fe0ff', '#7fdc6a'], 90, 1.9);
    }
    if (since >= 1.3 && since - dt < 1.3) owl.toy.strike('a');
    if (TALL && since >= 1.75 && since - dt < 1.75) owl.toy.strike('b');
    if (TALL && since >= 2.3 && since - dt < 2.3) owl.toy.strike('a');
    owl.update(dt, clock);
    word.letters.forEach((letter, i) => {
      const k = spring(t - 55.95 - i * 0.055, 10, 0.4);
      const jump = Math.max(0, Math.sin(Math.min(1, Math.max(0, (since - i * 0.04) / 0.5)) * Math.PI)) * 0.42;
      letter.root.position.set(letter.home.x, letter.home.y + jump + (1 - k) * -1.2, 0);
      letter.root.scale.setScalar(NAME.size * Math.max(0.001, k));
      letter.root.rotation.set(-0.06, Math.sin(clock * 1.2 + i) * 0.06, [-0.09, 0.06, -0.05, 0.1, -0.07, 0.05, 0.08, -0.06][i]);
    });
    for (const { star, size, x } of twinkles) star.scale.setScalar(size * (0.88 + 0.14 * Math.sin(clock * 2 + x)));
    void stage;
  },
  look(t) {
    Object.assign(view, { yaw: lerp(-2.5, 2, smooth(ramp(t, 55.5, 61))), pitch: 3.2, far: lerp(18.6, 17.4, ease.out(ramp(t, 55.5, 61))), fov: pick(30, 44), roll: 0, breath: 0.7, shake: t > POP ? 0.06 * Math.exp(-(t - POP) * 9) : 0 });
    view.at.set(0, pick(4.05, 6.7), 0);
    focus.at = view.far;
    focus.open = 13;
  },
  over(t) {
    say(t, [['Pick', 56.44], ['a', 56.52], ['book.', 56.6], ...(TALL ? [['/']] : []), ['Watch', 57.32], ['it', 57.64], ['pop!', 58.0, '#ffe04a']], { x: TALE.x, y: TALE.tag, size: TALE.size, colour: '#ffffff' });
    // The address needs longer on a phone, where nobody can press it.
    const k = spring(t - pick(58.45, 57.0), 9, 0.35);
    if (k > 0.01) {
      pen.save();
      pen.scale(SCALE, SCALE);
      pen.translate(TALE.x, TALE.url);
      pen.globalAlpha = Math.min(1, k);
      pen.scale(lerp(0.8, 1, k), lerp(0.8, 1, k));
      pen.font = `${TALE.font}px "Lilita One"`;
      const text = 'alphaleapjasper.github.io/popalong';
      const wide = pen.measureText(text).width + 84;
      pen.shadowColor = 'rgba(10, 8, 40, 0.45)';
      pen.shadowBlur = 26 * SCALE;
      pen.shadowOffsetY = 10 * SCALE;
      pen.fillStyle = '#fff8ea';
      pen.beginPath();
      pen.roundRect(-wide / 2, -TALE.font, wide, TALE.font * 2, TALE.font);
      pen.fill();
      pen.shadowColor = 'transparent';
      pen.fillStyle = '#3a2636';
      pen.textAlign = 'center';
      pen.textBaseline = 'middle';
      pen.fillText(text, 0, 3);
      pen.restore();
    }
    say(t, [['Free', 58.8], ['to', 58.86], ['read,', 58.92], ['right', 58.98], ['in', 59.04], ['your', 59.1], ['browser', 59.16]], { x: TALE.x, y: TALE.note, size: TALE.small, colour: '#dfe4ff', font: `700 ${TALE.small}px Andika` });
    const fade = 1 - smooth(ramp(t, 55.5, 56.05));
    if (fade > 0) {
      pen.save();
      pen.globalAlpha = fade;
      pen.fillStyle = '#141a4a';
      pen.fillRect(0, 0, W * SCALE, H * SCALE);
      pen.restore();
    }
  },
};
