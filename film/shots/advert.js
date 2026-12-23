/** 36 to 40 seconds. Two unwelcome guests, and somebody to deal with them. */
import { dinoBook } from '../../src/data/books/dino.ts';
import { sunBook } from '../../src/data/books/sun.ts';
import { spaceBook } from '../../src/data/books/space.ts';
import { Book } from '../../src/scene/Book.ts';
import { actor, art, bounceDown, clamp, clayWord, cutTo, ease, filmProp, focus, lerp, pick, ramp, say, scene, SHAPE, smooth, sparkles, spring, TALL, THREE, track, view } from '../core.js';
import { SUNNY } from '../looks.js';

const STOMP = 37.02;
const SWAT = 38.3;
let sign;
let tag;
let rex;
const books = [];
/** Where the price tag hangs, how big it is, and how far apart the books land. */
const TAG = pick([2.75, 3.0, 1.7], [1.42, 3.95, 1.3]);
const APART = pick(2.35, 1.52);

export const advert = {
  name: 'advert',
  from: 36,
  to: 40,
  async build() {
    cutTo(SUNNY);
    sign = new THREE.Group();
    sign.add(await filmProp('billboard'));
    const ad = await clayWord('AD', { size: 0.92, colours: ['#4a4f5e'], mount: null });
    ad.root.position.set(0, 0.99, 0.1);
    ad.root.scale.z = 0.5;
    sign.add(ad.root);
    sign.scale.setScalar(1.75);
    scene.add(sign);
    tag = new THREE.Group();
    const body = await filmProp('pricetag');
    body.position.set(0, -0.4, 0);
    tag.add(body);
    const price = await clayWord('$9.99', { size: 0.42, colours: ['#4a4f5e'], mount: null });
    price.root.position.set(-0.12, 0, 0.1);
    price.root.scale.z = 0.5;
    tag.add(price.root);
    tag.scale.setScalar(TAG[2]);
    scene.add(tag);
    rex = await actor('trex', 3.1);
    scene.add(rex.root);
    for (const [def, x, turn] of [[sunBook, -APART, pick(0.3, 0.16)], [dinoBook, 0, 0], [spaceBook, APART, pick(-0.3, -0.16)]]) {
      const book = new Book(def, SHAPE, art, 1);
      await book.prepareCover();
      const holder = new THREE.Group();
      const scale = pick(0.62, 0.64);
      book.root.scale.setScalar(scale);
      book.root.rotation.x = Math.PI / 2 - 0.12;
      book.root.position.set((-book.format.pageWidth / 2) * scale, ((book.format.pageDepth + 0.2) / 2) * scale, 0);
      holder.add(book.root);
      holder.rotation.y = turn;
      scene.add(holder);
      books.push({ holder, x });
    }
  },
  tick(t, dt, clock) {
    const is = (when) => t + 1e-6 >= when && t - dt + 1e-6 < when;
    const flat = t > STOMP ? 1 : 0;
    const wobble = Math.exp(-Math.max(0, t - 36) * 5) * Math.sin((t - 36) * 24) * (t > 36 ? 0.09 : 0);
    sign.position.set(0, bounceDown(t - 35.72, 8, 0.28), 0);
    sign.rotation.set(0, -0.12, wobble);
    const gone = ease.in(ramp(t, 38.45, 38.7));
    sign.scale.set(1.75 * (1 + flat * 0.32), 1.75 * (flat ? 0.05 + 0.05 * Math.exp(-(t - STOMP) * 9) * Math.cos((t - STOMP) * 40) : 1), 1.75 * (1 + flat * 0.7));
    sign.visible = gone < 1;
    sign.position.x = gone * -12;
    // Down he comes.
    const fall = t < STOMP ? 9 * (1 - ((t - 36.62) / (STOMP - 36.62)) ** 2) : 0;
    const hop = t > 38.62 ? Math.max(0, Math.sin(clamp((t - 38.62) / 0.38) * Math.PI)) * 1.1 : 0;
    const back = smooth(ramp(t, 38.62, 39.0)) * -1.75;
    rex.root.visible = t > 36.6;
    rex.root.position.set(0, Math.max(0, fall) + hop + (t > STOMP && t < 38.6 ? 0.16 : 0), 0.1 + back);
    const land = t > STOMP ? Math.exp(-(t - STOMP) * 7) * Math.cos((t - STOMP) * 22) : 0;
    rex.root.scale.set(1 + land * 0.16, 1 - land * 0.26, 1 + land * 0.16);
    // One swing of the tail deals with the other one.
    const swing = ease.inOut(ramp(t, 38.1, 38.62));
    rex.root.rotation.y = -0.15 + swing * Math.PI * 2;
    if (is(STOMP)) {
      rex.toy.strike('b');
      sparkles.burst(new THREE.Vector3(-1, 0.3, 0.9), ['paper'], ['#ffffff', '#d5d8df', '#8f95a3'], 40, 1.5);
      sparkles.burst(new THREE.Vector3(1, 0.3, 0.9), ['star'], ['#ffffff', '#ff6f4e'], 30, 1.5);
    }
    if (is(37.7)) rex.toy.strike('a');
    if (is(39.1)) rex.toy.strike('b');
    rex.root.userData.doing = { rolling: 0, walking: 0, gaze: t > 37.45 && t < 38.2 ? [0.9, 0.7] : [0, 0], liveliness: 1 };
    rex.update(dt, clock);
    const drop = spring(t - 37.36, 9, 0.22);
    const hit = Math.max(0, t - SWAT);
    tag.position.set(TAG[0] + hit * 21, lerp(8.5, TAG[1], drop) + hit * 7 - hit * hit * 6, 0.9 + hit * 6);
    tag.rotation.set(hit * 9, -0.25 + hit * 14, Math.sin(clock * 5) * 0.1 * Math.exp(-Math.max(0, t - 37.5)) - 0.1 + hit * 11);
    tag.visible = t > 37.3 && t < 39.4;
    if (is(SWAT)) sparkles.burst(new THREE.Vector3(TAG[0] - 0.15, TAG[1] - 0.1, 1.2), ['star'], ['#ffffff', '#ff6f4e', '#fff2a8'], 36, 1.4);
    books.forEach(({ holder, x }, i) => {
      const since = t - [38.72, 38.84, 38.96][i];
      holder.position.set(x, bounceDown(since - 0.02, 8, 0.27), 0.9 - Math.abs(x) * 0.1);
      holder.visible = since > 0;
      if (since > 0.27 && since - dt <= 0.27) sparkles.burst(new THREE.Vector3(x, 0.2, 1.5), ['star', 'heart'], ['#ffffff', '#ff6f4e', '#5bc8f0'], 12, 0.9);
    });
  },
  look(t) {
    const [yaw, pitch, far, y] = path(t);
    Object.assign(view, { yaw, pitch, far, fov: pick(30, 44), roll: 0, breath: 0.8, shake: [36.0, STOMP, SWAT, 39.0].reduce((s, at, i) => s + (t > at ? [0.06, 0.24, 0.1, 0.06][i] * Math.exp(-(t - at) * 9) : 0), 0) });
    view.at.set(pick(-1.15, 0), y, 0);
    focus.at = far - 0.6;
    focus.open = 12;
  },
  over(t) {
    if (TALL) {
      const style = { size: 130, colour: '#3a2636', shade: null, out: 39.72 };
      say(t, [['No', 36.15], ['adverts.', 36.39]], { ...style, y: 350 });
      say(t, [['Nothing', 37.43], ['to', 37.75], ['buy.', 37.91]], { ...style, y: 500 });
      say(t, [['Just', 38.79, '#e2402f'], ['stories.', 39.19, '#e2402f']], { ...style, size: 152, y: 668 });
      return;
    }
    const style = { x: 130, size: 108, colour: '#3a2636', shade: null, align: 'left', out: 39.72 };
    say(t, [['No', 36.15], ['adverts.', 36.39]], { ...style, y: 220 });
    say(t, [['Nothing', 37.43], ['to', 37.75], ['buy.', 37.91]], { ...style, y: 345 });
    say(t, [['Just', 38.79, '#e2402f'], ['stories.', 39.19, '#e2402f']], { ...style, y: 470 });
  },
};
const path = track(pick(
  [[36, -58, 11, 12.4, 1.9], [36.34, 9, 9, 11.6, 1.9], [37, 6, 9, 11.2, 1.9], [37.3, 5, 7, 10.8, 1.95], [38.4, -4, 9, 11.4, 2.05], [39, -6, 10, 11.4, 1.9], [40, -8, 10, 10.6, 1.85]],
  [[36, -58, 11, 12.4, 2.75], [36.34, 8, 9, 11.2, 2.75], [37, 5, 9, 10.8, 2.75], [37.3, 4, 7, 10.5, 2.8], [38.4, -4, 9, 11.2, 2.9], [39, -5, 10, 11.6, 2.75], [40, -7, 10, 10.9, 2.65]],
));
