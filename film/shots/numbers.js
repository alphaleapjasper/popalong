/** 40 to 48 seconds. Fifteen, seventy-five, two hundred and fifty-three. */
import { LIBRARY } from '../../src/data/library.ts';
import { Book } from '../../src/scene/Book.ts';
import { openModel } from '../../src/scene/models.ts';
import { UNGRADE } from '../../src/scene/grade.ts';
import { IDLE, Toy } from '../../src/scene/Toy.ts';
import { sowGrass } from '../../src/scene/grass.ts';
import facts from '../../src/data/models.json';
import { art, bounceDown, clamp, clayWord, cutTo, ease, focus, lerp, noFloor, paint, pick, prop, ramp, say, scene, SHAPE, smooth, sparkles, spring, TALL, THREE, toyMaterial, track, view } from '../core.js';
import { GRAPE, SKY } from '../looks.js';

const NUMBERS = ['#ffe04a', '#ff7a59', '#ffffff'];
function shake(t, hits) {
  return hits.reduce((s, [at, power]) => s + (t > at ? power * Math.exp(-(t - at) * 9) : 0), 0);
}
/** Clay numbers that slam into place, one after the other. */
function slam(word, t, when, size, gone = 99) {
  word.letters.forEach((letter, i) => {
    const since = t - when - i * 0.12;
    const k = since <= 0 ? 0 : 1 + 2.6 * Math.exp(-since * 13) - Math.exp(-since * 9) * Math.sin(since * 26) * 0.18;
    const leave = ease.in(ramp(t, gone + i * 0.04, gone + 0.3 + i * 0.04));
    letter.root.visible = since > 0;
    letter.root.scale.setScalar(size * k * (1 - leave));
    letter.root.rotation.z = [0.06, -0.05, 0.05][i % 3] + Math.exp(-Math.max(0, since) * 6) * 0.3;
  });
}

// --- fifteen stories ---------------------------------------------------------------------------

let fifteen;
const shelf = [];
export const stories = {
  name: 'stories',
  from: 40,
  to: 42,
  async build() {
    noFloor();
    cutTo({ ...GRAPE, ambient: 1.8, keyPower: 1.9 });
    fifteen = await clayWord('15', { size: 5.6, colours: NUMBERS });
    scene.add(fifteen.root);
    for (const def of LIBRARY) {
      const book = new Book(def, SHAPE, art, 0.7);
      await book.prepareCover();
      const holder = new THREE.Group();
      book.root.rotation.x = Math.PI / 2;
      book.root.position.set(-book.format.pageWidth / 2, 0, 0);
      holder.add(book.root);
      scene.add(holder);
      shelf.push(holder);
    }
  },
  tick(t, dt) {
    slam(fifteen, t, 40.02, 5.6);
    fifteen.root.position.set(0, 0.35, 4.6);
    const turn = (t - 40) * 0.75 + 2.2 * (1 - Math.exp(-(t - 40) * 2.4));
    shelf.forEach((holder, i) => {
      const out = spring(t - 40.0 - (i % 5) * 0.02, 7, 0.32);
      const a = (i / 15) * Math.PI * 2 + turn;
      // A wide ring for a wide picture, and a tall tower for a tall one.
      const row = pick((i % 3) - 1, (i % 5) - 2);
      const wide = lerp(0.4, pick(8.4 + (i % 2) * 0.9, 4.3 + (i % 2) * 0.5), out);
      holder.position.set(Math.cos(a) * wide, Math.sin(a) * wide * 0.13 + row * pick(3.15, 3.7) * out, Math.sin(a) * wide * pick(0.55, 0.7) - 3.4);
      holder.rotation.set(Math.sin(a * 2) * 0.08, -Math.cos(a) * 0.55 + (1 - Math.min(1, out)) * 5, Math.sin(a + i) * 0.1);
      holder.scale.setScalar(pick(0.74, 0.86) * Math.max(0.01, Math.min(1.1, out)));
    });
    if (t - dt < 40) sparkles.burst(new THREE.Vector3(0, 0, 2), ['star', 'paper'], ['#ffe04a', '#ffffff', '#ff7a59', '#8fe0ff'], 90, 2.4);
  },
  look(t) {
    Object.assign(view, { yaw: lerp(-10, 12, smooth(ramp(t, 40, 42))), pitch: 4, far: lerp(...pick([21.5, 18.4], [23.5, 20.4]), ease.out(ramp(t, 40, 42))), fov: pick(32, 44), roll: lerp(-3, 2, smooth(ramp(t, 40, 42))), breath: 1, shake: shake(t, [[40.1, 0.2], [40.24, 0.15]]) });
    view.at.set(0, 0.25, 0);
    focus.at = view.far - 3.5;
    focus.open = 15;
  },
  over(t) {
    say(t, [['stories', 40.84]], { y: pick(985, 1420), size: pick(132, 190), colour: '#ffe04a', edge: '#2c1650', out: 41.75 });
  },
};

// --- seventy-five worlds --------------------------------------------------------------------------

let seventy;
const BIG = pick(7.4, 8.2);
const tiles = [];
const COLUMNS = 15;
/** On a phone the wall is seven columns, like bricks: still seventy-five. */
const STACKS = [11, 10, 11, 11, 11, 10, 11].flatMap((high, c) => Array.from({ length: high }, (_, r) => ({ c: c - 3, r: (high - 1) / 2 - r })));
export const wall = {
  name: 'wall',
  from: 42,
  to: 44.5,
  async build() {
    noFloor();
    cutTo({ ...GRAPE, room: '#1d1846', ambient: 1.8, keyPower: 1.9 });
    const loader = new THREE.TextureLoader();
    const shape = new THREE.Shape();
    const [w, h, r] = pick([1.5, 0.94, 0.12], [0.96, 1.2, 0.1]);
    shape.moveTo(-w + r, -h);
    shape.lineTo(w - r, -h).quadraticCurveTo(w, -h, w, -h + r).lineTo(w, h - r).quadraticCurveTo(w, h, w - r, h).lineTo(-w + r, h).quadraticCurveTo(-w, h, -w, h - r).lineTo(-w, -h + r).quadraticCurveTo(-w, -h, -w + r, -h);
    const front = new THREE.ShapeGeometry(shape, 6);
    const at = front.getAttribute('position');
    const uv = front.getAttribute('uv');
    for (let i = 0; i < at.count; i += 1) uv.setXY(i, (at.getX(i) / w + 1) / 2, lerp(pick(0, 0.297), 1, (at.getY(i) / h + 1) / 2));
    const board = new THREE.ExtrudeGeometry(shape, { depth: 0.1, bevelEnabled: true, bevelSize: 0.07, bevelThickness: 0.05, bevelSegments: 4 });
    const card = new THREE.MeshStandardMaterial({ color: '#fff8ea', roughness: 0.6 });
    // The middle one of all is the one we start on.
    const order = LIBRARY.flatMap((b) => [1, 2, 3, 4, 5].map((p) => `${b.id}-${p}`));
    const middle = 37;
    const first = order.indexOf('sea-1');
    [order[middle], order[first]] = [order[first], order[middle]];
    await Promise.all(order.map(async (name, i) => {
      const map = await loader.loadAsync(`/film/stills/${pick('', 'tall/')}${name}.jpg`);
      map.colorSpace = THREE.SRGBColorSpace;
      map.anisotropy = 8;
      const material = new THREE.MeshBasicMaterial({ map });
      material.onBeforeCompile = (shader) => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${UNGRADE}`).replace('#include <map_fragment>', 'diffuseColor.rgb = ungraded(texture2D(map, vMapUv).rgb);');
      };
      const holder = new THREE.Group();
      const picture = new THREE.Mesh(front, material);
      picture.position.z = 0.17;
      const back = new THREE.Mesh(board, card);
      back.castShadow = true;
      holder.add(picture, back);
      scene.add(holder);
      tiles[i] = { holder, ...pick({ c: (i % COLUMNS) - 7, r: 2 - Math.floor(i / COLUMNS) }, STACKS[i]) };
    }));
    seventy = await clayWord('75', { size: BIG, colours: NUMBERS });
    scene.add(seventy.root);
  },
  tick(t, dt, clock) {
    for (const { holder, c, r } of tiles) {
      const far = Math.hypot(c * 1.0, r * 1.4);
      // A curved wall, and a ripple that runs out from the middle when the number lands.
      const a = c * pick(0.128, 0.086);
      const radius = 26;
      const s = t - 43.0 - far * 0.045;
      const ripple = s > 0 ? Math.exp(-s * 4.5) * Math.sin(s * 15) * 1.5 : 0;
      holder.position.set(Math.sin(a) * (radius + ripple), r * pick(2.18, 2.72), radius - Math.cos(a) * radius - ripple - 0.4);
      holder.position.z = radius * (1 - Math.cos(a)) + ripple;
      holder.rotation.set(Math.sin(clock * 0.9 + c + r) * 0.02, -a, 0);
    }
    slam(seventy, t, 42.98, BIG);
    seventy.root.position.set(0, 0.4, 4.6);
    if (t + 1e-6 >= 43.02 && t - dt + 1e-6 < 43.02) sparkles.burst(new THREE.Vector3(0, 0, 6), ['star', 'paper'], ['#ffe04a', '#ffffff', '#ff7a59', '#8fe0ff'], 90, 2.6);
  },
  look(t) {
    const out = ease.inOut(ramp(t, 42.02, 43.0));
    Object.assign(view, { yaw: lerp(-3, 11, smooth(ramp(t, 42, 44.5))), pitch: lerp(0, -4, out), far: lerp(...pick([3.5, 24.5], [3.9, 32.5]), out) + (t > 43 ? (t - 43) * 0.7 : 0), fov: pick(36, 44), roll: lerp(5, -2, smooth(ramp(t, 42, 44.5))), breath: 0.6, shake: shake(t, [[43.02, 0.22], [43.14, 0.16]]) });
    view.at.set(0, lerp(0, 0.1, out), 0.2);
    focus.at = lerp(...pick([3.4, 21], [3.8, 29]), out);
    focus.open = 12;
  },
  over(t) {
    say(t, [['pop-up', 43.16], ['worlds', 43.64]], { y: pick(985, 1390), size: pick(132, 134), colour: '#ffe04a', edge: '#2c1650', out: 44.32 });
  },
};

// --- two hundred and fifty-three friends ------------------------------------------------------------

const crowd = [];
const DEEP = pick(4, 7.5);
/** How big the number is, and where it stands. */
const COUNT = pick([7.6, 0, 7.15, -8.4], [6.4, 0, 10.6, -13.5]);
let many;
export const friends = {
  name: 'friends',
  from: 44.5,
  to: 48,
  early: 0.8,
  async build() {
    cutTo({ ...SKY, ambient: 1.85, keyPower: 2.0 });
    const hill = pick(
      (x, z) => -0.012 * x * x - 0.02 * z * z * (z > 0 ? 1.6 : 0.4) + (z < 0 ? -z * 0.36 : -z * 0.05),
      (x, z) => -0.02 * x * x - 0.012 * z * z * (z > 0 ? 2.4 : 0.5) + (z < 0 ? -z * 0.52 : -z * 0.12),
    );
    const ground = new THREE.PlaneGeometry(44, pick(26, 34), 90, 80).rotateX(-Math.PI / 2);
    const at = ground.getAttribute('position');
    for (let i = 0; i < at.count; i += 1) at.setY(i, hill(at.getX(i), at.getZ(i) - DEEP));
    ground.computeVertexNormals();
    const land = new THREE.Mesh(ground, new THREE.MeshStandardMaterial({ color: '#5fae3e', roughness: 1 }));
    land.position.z = -DEEP;
    land.receiveShadow = true;
    scene.add(land);
    const meadow = toyMaterial({ instanced: true });
    for (const side of ['left', 'right']) {
      const terrain = { halfWidth: pick(12, 9), halfDepth: pick(6.5, 10), height: (x, z) => hill(x, z - pick(1.5, 4.5)), wetness: () => 0 };
      const lawn = sowGrass({ kind: 'grass', terrain, side, seed: 5, density: 0.42, paint: meadow, room: () => 1.25 });
      lawn.position.z = -pick(1.5, 4.5);
      scene.add(lawn);
    }
    // Everybody who can be tapped, once each, small ones at the front.
    const names = [...new Set(LIBRARY.flatMap((b) => b.spreads.flatMap((s) => s.puppets.map((p) => p.art))))];
    const skip = /^(fire-station|ladder-truck|engine-tank|bridge|pole|lion-net|wind|sun-|moon|earth|mars|saturn|cloud|balloon|plane|helicopter|rocket-fly|satellite|flame|hose|count-light|soil|rain|grape-bunch|hammock|seed$|stage|storm|night-light|coat|robe|dark)/;
    const big = /(bus|truck|engine|digger|mixer|brachio|whale|trex|elephant|car|volcano|lion|bear|cow|horse|rocket|train)/;
    const cast = names.filter((n) => !skip.test(n) && facts[n]?.kind === 'toy').slice(0, 104);
    cast.sort((a, b) => (big.test(a) ? 1 : 0) - (big.test(b) ? 1 : 0) || a.localeCompare(b) * (a.length % 2 ? 1 : -1));
    let i = 0;
    const rows = pick([13, 14, 15, 15, 16, 16, 15], [6, 7, 6, 7, 8, 7, 8, 7, 8, 7, 8, 8, 8, 9]);
    await Promise.all(rows.flatMap((count, row) => Array.from({ length: count }, async (_, c) => {
      const name = cast[i];
      i += 1;
      if (!name) return;
      const model = await openModel(await (await fetch(row < pick(2, 4) ? `/models/${name}.glb` : `/models/small/${name}.glb`)).arrayBuffer());
      if (!model.bones) return;
      const toy = new Toy(model, paint());
      const { low, high } = facts[name].a;
      const tall = (row < 2 ? 1.25 : 1.5) + row * pick(0.1, 0.035) + (big.test(name) ? 0.55 : 0);
      const k = Math.min(tall / (high[1] - low[1]), 1.65 / (high[0] - low[0]));
      const root = new THREE.Group();
      toy.root.scale.setScalar(k);
      toy.root.position.y = -low[1] * k;
      toy.root.rotation.y = ((facts[name].yaw ?? 0) * Math.PI) / 180 * 0.4;
      const x = (c - (count - 1) / 2) * (pick(1.42, 1.5) + row * pick(0.1, 0.02)) + (Math.sin(row * 7 + c * 3) * 0.16);
      const z = pick(3.0, 3.6) - row * pick(1.55, 1.3) + Math.sin(c * 5 + row) * 0.2;
      root.position.set(x, hill(x, z), z);
      root.add(toy.root);
      scene.add(root);
      crowd.push({ root, toy, x, z, base: hill(x, z), row, order: Math.hypot(x, z - 2) });
    })));
    for (const [x, y, z, size] of [[-13, 9.4, -16, 3.6], [12, 10.4, -18, 4], [-3, 12.4, -22, 3.4], [20, 6.5, -20, 3.2], [-21, 6.2, -20, 3.4]]) {
      const cloud = await prop('cloud');
      cloud.position.set(x, y, z);
      cloud.scale.setScalar(size);
      scene.add(cloud);
    }
    many = await clayWord('253', { size: COUNT[0], colours: NUMBERS });
    scene.add(many.root);
  },
  tick(t, dt, clock) {
    many.root.position.set(...COUNT.slice(1));
    slam(many, t, 44.98, COUNT[0]);
    crowd.forEach((who, i) => {
      const up = spring(t - 44.35 - who.order * 0.022, 9, 0.4);
      // A wave runs through them, then everybody bounces on the beat.
      const wave = Math.max(0, Math.sin(clamp((t - 45.5 - (who.x + 12) * 0.035) / 0.4) * Math.PI)) * 0.75;
      const beat = t > 46.5 ? Math.abs(Math.sin((t - 46.5) * Math.PI * 2)) * 0.42 * smooth(ramp(t, 46.5, 46.8)) : 0;
      const last = Math.sin(clamp((t - 47.62) / 0.7) * Math.PI) * 0.9;
      who.root.position.y = who.base + wave + beat * (t < 47.5 ? 1 : 0) + last;
      who.root.scale.setScalar(Math.max(0.001, up));
      who.root.visible = up > 0.01;
      who.root.rotation.z = Math.sin(clock * 6 + i) * 0.05 * smooth(ramp(t, 46.5, 47));
      const wants = t > 46.4 + (i % 8) * 0.0625 ? 'b' : 'a';
      who.toy.strike(wants);
      who.toy.update(dt, clock, IDLE);
    });
    const is = (when) => t + 1e-6 >= when && t - dt + 1e-6 < when;
    if (is(45.0)) sparkles.burst(new THREE.Vector3(0, COUNT[2] - 0.5, COUNT[3] + 2.4), ['star', 'paper'], ['#ffe04a', '#ffffff', '#ff7a59', '#8fe0ff'], 90, 2.4);
    if (is(47.5)) for (const x of pick([-6, 0, 6], [-3, 0, 3])) sparkles.burst(new THREE.Vector3(x, 3.2, 1), ['star', 'heart', 'paper'], ['#ffe04a', '#ffffff', '#ff7a59', '#8fe0ff', '#7fdc6a'], 80, 2.7);
    void [bounceDown, i0];
  },
  look(t) {
    const [yaw, pitch, far, y, z] = sweep(t);
    Object.assign(view, { yaw, pitch, far, fov: pick(34, 44), roll: 0, breath: 0.9, shake: shake(t, [[45.0, 0.2], [45.12, 0.16], [45.24, 0.16], [47.6, 0.06]]) });
    view.at.set(0, y, z);
    focus.at = far - 2;
    focus.open = 13;
  },
  over(t) {
    if (TALL) say(t, [['friends', 46.76], ['/'], ['to', 47.16], ['find!', 47.32]], { y: 1290, size: 180, leading: 1.02, colour: '#ffe04a', edge: '#2c1650', out: 48.5 });
    else say(t, [['friends', 46.76], ['to', 47.16], ['find!', 47.32]], { y: 1000, size: 132, colour: '#ffe04a', edge: '#2c1650', out: 48.5 });
  },
};
const i0 = 0;
const sweep = track(pick(
  [[44.5, -24, 7, 9, 1.4, 2.5], [45.2, -10, 10, 20.5, 3.9, -0.4], [46.6, 2, 12, 22.8, 4.0, -0.8], [48, 12, 13, 23.5, 4.1, -1]],
  [[44.5, -20, 7, 9, 1.6, 2.5], [45.2, -9, 12, 23, 5.0, -4], [46.6, 2, 14, 24.5, 5.0, -4], [48, 10, 15, 25.5, 5.0, -4]],
));
