/**
 * 23.4 to 36 seconds, on its own clock. The books live in a tablet (or, on a phone, in a phone), and will not stay in there.
 * It comes out of the rocket's smoke. Then tap, turn, and read along.
 */
import { cocoBook } from '../../src/data/books/coco.ts';
import { lionBook } from '../../src/data/books/lion.ts';
import { bookFormat } from '../../src/core/layout.ts';
import { World } from '../../src/scene/World.ts';
import { UNGRADE } from '../../src/scene/grade.ts';
import { MOODS } from '../../src/data/moods.ts';
import { INK, paintLabel, paintLetter, SPILL } from '../../src/ui/paint.ts';
import { art, camera, clamp, cutTo, ease, filmProp, focus, H, lerp, onScreen, pen, pick, placeCamera, ramp, renderer, say, SCALE, scene, SHAPE, smooth, sparkles, spring, stage, TALL, THREE, track, view, W } from '../core.js';
import { STUDIO } from '../looks.js';
import { FULL, hangCurtain, LATE, moveCurtain, NEAR } from '../smoke.js';

const SIZE = pick(3.95, 5.1);
/** The glass, across and down. The phone is the same toy, turned upright. */
const PANE = pick([1.53 * SIZE, 0.88 * SIZE], [0.88 * SIZE, 1.53 * SIZE]);
/** How far up the glass a book opens. A phone keeps room for the words underneath. */
const BACK = pick(0, -0.75);
/** Where Coco's book is on the bookcase, measured from the bottom left, and half its size. */
const COCO = pick({ at: [0.4985, 0.55], half: [0.142, 0.152] }, { at: [0.268, 0.1], half: [0.136, 0.082] });
/** The button that turns the page. */
const NEXT = { at: [0.897, 0.064], half: [0.055, 0.052] };
/** Height of the glass above the middle of the tablet. */
const GLASS = 0.052 * SIZE;
const FLAT = { bend: 0, twist: 0 };
let rig;
let curtain;
let away = 0;
const line = new THREE.Vector3();
let glass;
let hand;
let first;
let second;
const own = { uShelf: { value: null }, uPageOne: { value: null }, uPageTwo: { value: null }, uSecond: { value: 0 }, uWordless: { value: 0 }, uScreens: { value: TALL ? 1 : 0 }, uGone: { value: 0 }, uTap: { value: new THREE.Vector3(0.5, 0.5, 0) }, uPane: { value: new THREE.Vector4(PANE[0] / PANE[1], 1, ...COCO.half) }, uPress: { value: 0 } };

async function world(def) {
  const made = await World.create(def, bookFormat(SHAPE), art, 1, (root) => rig.add(root), () => true);
  made.foldTo(Math.PI, 0, GLASS + 0.004, FLAT, FLAT);
  made.root.visible = true;
  return made;
}
/** Runs a world, which is out from `from` until `to`. It spreads out of the glass, and folds back into it. */
function run(w, t, from, to, dt, clock, speed) {
  const out = t >= from && t < to - 0.34;
  const was = w.rise.value;
  w.space = t >= from ? 1 : 0;
  w.update(dt, clock, 1);
  w.rise.value = out ? Math.min(1, w.rise.value + (dt / 1.35) * (speed - 1)) : Math.max(0, was - dt * 3.4);
  const plate = ease.out(ramp(t, from, from + 0.3)) * (1 - ease.in(ramp(t, to - 0.2, to)));
  w.root.scale.set(Math.max(0.001, plate), Math.max(0.001, plate), Math.max(0.001, plate));
  w.root.position.y = GLASS * (1 - plate);
  w.root.position.z = BACK;
  w.root.visible = plate > 0.01;
}
const who = (w, id) => w.puppets.find((p) => p.def.id === id);
const at = (p, y = 0.62) => p.root.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, p.fit.height * y + p.lift, p.fit.width * 0.3));

/** Where the tip of the finger is: [time, x, y, z, turn]. Set once everybody is standing in their place. */
let reach;
let taps;
const bursts = [];

/** The very words the app throws up, in the very same paint. */
function shout(text, colours, when, person) {
  const letters = [...text].map((ch, i) => {
    if (ch === ' ') return { wide: 30 };
    const canvas = document.createElement('canvas');
    const wide = paintLetter(canvas, ch, colours[i % colours.length], pick(130, 160));
    return { canvas, wide };
  });
  bursts.push({ letters, when, person, total: letters.reduce((s, l) => s + l.wide + 3, 0) });
}

const words = [['Every', 32.5], ['word', 32.9], ['lights', 33.38], ['up', 33.78], ['as', 34.02], ['it', 34.14], ['is', 34.26], ['read.', 34.42]];
let label;
let layout;

export const tablet = {
  name: 'tablet',
  from: FULL - LATE,
  to: 36,
  async build() {
    cutTo(STUDIO);
    rig = new THREE.Group();
    scene.add(rig);
    const body = await filmProp('tablet');
    body.scale.setScalar(SIZE);
    if (TALL) {
      body.rotation.y = Math.PI / 2;
      const { shadow } = stage.lamp;
      Object.assign(shadow.camera, { left: -7, right: 7, top: 7, bottom: -7 });
      shadow.camera.updateProjectionMatrix();
    }
    rig.add(body);
    const load = async (path) => {
      const picture = await new THREE.TextureLoader().loadAsync(path);
      picture.colorSpace = THREE.SRGBColorSpace;
      picture.anisotropy = 8;
      return picture;
    };
    const picture = await load(pick('/film/stills/shelf.png', '/film/stills/tall/shelf.png'));
    if (TALL) [own.uPageOne.value, own.uPageTwo.value] = await Promise.all(['coco-2', 'lion-3'].map((name) => load(`/film/stills/tall/screen-${name}.png`)));
    own.uShelf.value = picture;
    const material = new THREE.MeshPhysicalMaterial({ map: picture, color: '#050505', roughness: 1, specularIntensity: 0, clearcoat: 0.7, clearcoatRoughness: 0.08, envMapIntensity: 0.55 });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, own);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${UNGRADE}\nuniform float uGone; uniform vec3 uTap; uniform vec4 uPane; uniform float uPress;\nuniform sampler2D uPageOne; uniform sampler2D uPageTwo; uniform float uSecond; uniform float uWordless; uniform float uScreens;`).replace(
        '#include <emissivemap_fragment>',
        `vec2 q = vMapUv;
        // The book that is touched jumps up a little.
        vec2 away = (q - uTap.xy) * uPane.xy;
        float inside = step(abs(away.x), uPane.z) * step(abs(away.y), uPane.w);
        q = mix(q, uTap.xy + (q - uTap.xy) / (1.0 + 0.09 * uPress), inside);
        vec3 lit = ungraded(texture2D(map, q).rgb);
        float ring = exp(-pow((length(away) - uTap.z * 0.5) * 26.0, 2.0)) * (1.0 - uTap.z) * step(0.001, uTap.z);
        // Behind the book: on a phone, the very words and buttons of the app.
        vec3 behind = vec3(1.5, 1.12, 0.62);
        if (uScreens > 0.5) {
          vec2 above = vec2(q.x, 0.31 + q.y * 0.2);
          vec3 one = ungraded(texture2D(uPageOne, q).rgb);
          vec3 two = mix(ungraded(texture2D(uPageTwo, q).rgb), ungraded(texture2D(uPageTwo, above).rgb), uWordless * step(q.y, 0.31));
          behind = mix(one, two, uSecond);
        }
        totalEmissiveRadiance += mix(lit, behind, uGone) + ring * mix(0.7, uScreens * 0.22, uGone);`,
      );
    };
    glass = new THREE.Mesh(new THREE.PlaneGeometry(...PANE).rotateX(-Math.PI / 2), material);
    glass.position.y = GLASS;
    glass.receiveShadow = true;
    rig.add(glass);

    curtain = await hangCurtain();
    hand = new THREE.Group();
    const glove = await filmProp('hand');
    glove.scale.setScalar(1.32);
    hand.add(glove);
    scene.add(hand);

    first = await world({ ...cocoBook.spreads[1], mood: MOODS.jungleGarden });
    second = await world(lionBook.spreads[2]);
    // Everybody stands up once, off camera, so that the hand knows where to find them.
    for (let i = 0; i < 200; i += 1) for (const w of [first, second]) run(w, 10, 0, 99, 1 / 60, i / 60, 2);
    const [berry, blue, lion] = [at(who(first, 'strawberry')), at(who(first, 'blueberries')), at(who(second, 'lion'), 0.5)];
    for (const w of [first, second]) {
      w.rise.value = 0;
      for (const p of w.puppets) p.size = { at: 0, speed: 0 };
    }
    const cover = new THREE.Vector3((COCO.at[0] - 0.5) * PANE[0], GLASS, (0.5 - COCO.at[1]) * PANE[1]);
    own.uTap.value.set(...COCO.at, 0);
    taps = [24.98, 26.02, 27.02, 31.0];
    const next = new THREE.Vector3((NEXT.at[0] - 0.5) * PANE[0], GLASS, (0.5 - NEXT.at[1]) * PANE[1]);
    const over = (v, y = 0.75) => [v.x + 0.25, v.y + y, v.z + 0.5];
    reach = track([
      [24, 5.5, 4.5, 5.5, 26], [24.72, ...over(cover, 0.9), 12], [24.98, cover.x, cover.y, cover.z + 0.05, 8], [25.12, cover.x, cover.y + 0.03, cover.z + 0.05, 8], [25.5, berry.x - 0.4, berry.y + 1.7, berry.z + 1.5, 16],
      [25.8, ...over(berry), 12], [26.02, berry.x, berry.y, berry.z, 8], [26.12, berry.x, berry.y, berry.z, 8], [26.5, 0.4, 2.7, 2.2, 14],
      [26.82, ...over(blue), 14], [27.02, blue.x, blue.y, blue.z, 10], [27.12, blue.x, blue.y, blue.z, 10], [27.7, 3.9, 2.3, 2.7, 22],
      ...pick(
        [[28.35, 3.5, 1.1, 2.0, 18], [28.6, 3.0, GLASS + 0.05, 1.7, 14], [29.3, -2.9, GLASS + 0.12, 1.5, -10], [29.75, -4.2, 2.4, 2.4, -20]],
        [[28.3, ...over(next, 0.9), 12], [28.55, next.x, next.y, next.z + 0.05, 8], [28.7, next.x, next.y + 0.03, next.z + 0.05, 8], [29.4, 3.3, 2.6, 4.4, 20]],
      ),
      [30.5, lion.x + 1.2, lion.y + 1.6, lion.z + 1.5, 12], [30.82, ...over(lion), 12], [31.0, lion.x, lion.y, lion.z, 8], [31.1, lion.x, lion.y, lion.z, 8], [31.9, 5.5, 4.5, 5, 26], [36, 6, 6, 7, 30],
    ]);
    shout('Red!', ['#f0483a', '#e2342c'], 26.06, who(first, 'strawberry'));
    shout('Blue!', ['#3f8ff0', '#2f74d8'], 27.06, who(first, 'blueberries'));
    shout('Ha ha!', ['#ff9a3c', '#e2402f', '#ffc93c'], 31.04, who(second, 'lion'));

    label = document.createElement('canvas');
    pen.font = '700 62px Andika, sans-serif';
    const gap = 21;
    let x = 74;
    let y = 30;
    let widest = 0;
    layout = words.map(([text]) => {
      const width = pen.measureText(text).width + 16;
      // On a phone the line breaks in the middle.
      if (TALL && text === 'up') [x, y] = [74, 128];
      const word = { text, x, y, width, height: 84 };
      x += width + gap - 8;
      widest = Math.max(widest, x - gap + 8);
      return word;
    });
    for (const row of [30, 128]) {
      const line = layout.filter((w) => w.y === row);
      const last = line[line.length - 1];
      const spare = last ? (widest - last.x - last.width) / 2 : 0;
      for (const w of line) w.x += spare;
    }
    layout.width = widest + 74;
    layout.height = y + 84 + 32;
  },
  tick(t, dt, clock) {
    const is = (when) => t + 1e-6 >= when && t - dt + 1e-6 < when;
    // It flies at us from a long way behind the smoke, and stops with a bump, on the beat.
    const u = ramp(t, FULL - LATE, 24);
    const bump = Math.exp(-Math.max(0, t - 24) * 5.5) * Math.sin(Math.max(0, t - 24) * 19) * -1.1;
    away = 34 * (1 - u) ** 1.75 + bump;
    rig.rotation.set(0.05 * Math.exp(-Math.max(0, t - 24) * 4) * Math.sin(t * 26) * (t > 24 ? 1 : 0), (1 - u) ** 1.4 * -1.3, (1 - u) ** 1.4 * 0.55);
    own.uTap.value.z = t >= taps[0] ? clamp((t - taps[0]) / 0.7) : 0;
    own.uPress.value = t >= taps[0] ? Math.sin(clamp((t - taps[0]) / 0.35) * Math.PI) : 0;
    own.uGone.value = smooth(ramp(t, 25.18, 25.42));
    if (TALL && t > 28) {
      if (is(28.55)) {
        own.uTap.value.set(...NEXT.at, 0);
        own.uPane.value.set(PANE[0] / PANE[1], 1, ...NEXT.half);
      }
      own.uTap.value.z = t >= 28.55 ? clamp((t - 28.55) / 0.7) : 0;
      own.uPress.value = t >= 28.55 ? -1.6 * Math.sin(clamp((t - 28.55) / 0.3) * Math.PI) : 0;
      own.uSecond.value = smooth(ramp(t, 28.75, 28.98));
      own.uWordless.value = smooth(ramp(t, 31.75, 32.05));
    }
    run(first, t, 25.2, 28.92, dt, clock, 2.3);
    run(second, t, 28.92, 99, dt, clock, 2.2);
    if (is(25.3)) {
      stage.setMood({ ...MOODS.jungleGarden, room: '#ff7f9c' });
      sparkles.burst(new THREE.Vector3(0, 0.7, 0), ['star', 'heart', 'paper'], ['#ffe04a', '#ffffff', '#ff6f8c', '#7fdc6a'], 80, 1.6);
    }
    const coco = who(first, 'coco');
    if (is(taps[1])) {
      who(first, 'strawberry').tap();
      coco.wear('#e2342c');
      sparkles.burst(at(who(first, 'strawberry')), ['leaf', 'heart'], ['#e2342c', '#ff8a7a', '#ffffff'], 26, 1);
    }
    if (is(taps[1] + 0.2)) coco.beckon();
    if (is(taps[2])) {
      who(first, 'blueberries').tap();
      coco.wear('#3f8ff0');
      sparkles.burst(at(who(first, 'blueberries')), ['leaf', 'heart'], ['#3f8ff0', '#9fd0ff', '#ffffff'], 26, 1);
    }
    if (is(taps[2] + 0.2)) coco.beckon();
    if (is(28.7)) stage.setMood({ ...MOODS.savannahNoon, room: '#2aa7dc' });
    if (t > 28.7 && t < 29.0) for (let i = 0; i < 5; i += 1) stage.update(dt, clock);
    if (is(29.0)) sparkles.burst(new THREE.Vector3(0, 0.7, 0), ['leaf', 'paper'], ['#ffe04a', '#ffffff', '#ff9a3c'], 60, 1.4);
    if (is(taps[3])) {
      who(second, 'lion').tap();
      sparkles.burst(at(who(second, 'lion')), ['heart', 'star'], ['#ffe04a', '#ff6f4e', '#ffffff'], 30, 1.1);
    }
    if (is(33)) who(second, 'mouse').tap();
    if (is(34.5)) for (const p of second.puppets) p.tap();
    const [x, y, z, turn] = reach(t);
    hand.position.set(x, y, z);
    hand.rotation.set(0.5, 0.12, (-turn * Math.PI) / 180 - 0.24);
    hand.visible = t < 32;
  },
  look(t) {
    const [yaw, pitch, far, x, y, z, fov] = path(t);
    Object.assign(view, { yaw, pitch, far, fov, roll: 0, breath: 0.9, shake: t > 24 ? 0.09 * Math.exp(-(t - 24.02) * 9) * (t > 24.02 ? 1 : 0) : 0 });
    view.at.set(x, y, z);
    // From the smoke to what is behind it.
    const clear = smooth(ramp(t, FULL - LATE + 0.05, 23.95));
    focus.at = lerp(NEAR, far - 0.5, clear);
    focus.open = lerp(11, pick(13, 11), clear) + 26 * smooth(ramp(t, 32, 32.6)) * (1 - smooth(ramp(t, 35.3, 36)));
    placeCamera(t);
    // Straight away from the lens, so that it does nothing but grow.
    camera.getWorldDirection(line);
    rig.position.set(0, 0.26, 0).addScaledVector(line, away);
    // There is no floor to throw a shadow on until it has landed.
    stage.shade.visible = t >= 24;
    stage.shade.material.opacity = 0.46 * smooth(ramp(t, 24, 24.25));
    if (t < 25.4) moveCurtain(curtain, t + LATE);
    else for (const { mesh } of curtain) mesh.visible = false;
  },
  over(t) {
    pen.save();
    pen.scale(SCALE, SCALE);
    for (const { letters, when, person, total } of bursts) {
      const age = t - when;
      if (age <= 0 || age > 1.05) continue;
      const [cx, cy] = onScreen(at(person, 1.12));
      let left = clamp(cx - total / 2, 40, W - 40 - total);
      letters.forEach(({ canvas, wide }, i) => {
        if (canvas) {
          const k = spring(age - i * 0.03, 15, 0.45);
          const box = [canvas.width, canvas.height].map((v) => v / Math.min(3, Math.max(1, window.devicePixelRatio)));
          pen.save();
          pen.globalAlpha = 1 - ramp(age, 0.82, 1.02);
          pen.translate(left + wide / 2, cy - 70 - age * 26);
          pen.rotate([-0.1, 0.07, -0.05, 0.12, -0.08, 0.05][i % 6]);
          pen.scale(Math.max(0, k), Math.max(0, k));
          pen.drawImage(canvas, -box[0] / 2, -box[1] / 2, box[0], box[1]);
          pen.restore();
        }
        left += wide + 3;
      });
    }
    // The label, lighting up in time with the voice, exactly as it does in the books.
    if (t > 31.8) {
      const up = spring(t - 31.95, 9, 0.35);
      const gone = ease.in(ramp(t, 35.25, 35.6));
      let lit = -1;
      words.forEach(([, when], i) => t >= when && (lit = i));
      if (t > 35.0) lit = -1;
      const glow = lit >= 0 ? clamp((t - words[lit][1]) / 0.12) : 0;
      paintLabel(label, layout.width, layout.height, '700 62px Andika, sans-serif', layout, lit, glow, '#e2602f');
      const k = Math.min(3, Math.max(1, window.devicePixelRatio));
      const [bw, bh] = [label.width / k, label.height / k];
      const size = pick(1, 1.18) * lerp(1.2, 1.25, smooth(ramp(t, 32, 35)));
      pen.save();
      pen.translate(W / 2, pick(880, 1330) + ((1 - up) + gone) * pick(330, 760));
      pen.scale(size, size);
      pen.drawImage(label, -bw / 2, -bh / 2, bw, bh);
      pen.restore();
    }
    pen.restore();
    if (TALL) {
      const style = { size: 132, y: 330, edge: '#3a2040' };
      say(t, [['Tap,', 24.6, '#ffe04a'], ['and', 25.24], ['they', 25.4], ['/'], ['come', 25.56], ['alive.', 25.8]], { ...style, out: 27.75 });
      say(t, [['Turn', 28.3, '#ffe04a'], ['the', 28.38], ['page…', 28.5]], { ...style, out: 29.02 });
      say(t, [['and', 29.17], ['a', 29.3], ['new', 29.46], ['world', 29.78], ['/'], ['springs', 30.18], ['up!', 30.58]], { ...style, size: 116, out: 31.5 });
      return;
    }
    say(t, [['Tap,', 24.6, '#ffe04a'], ['and', 25.24], ['they', 25.4], ['come', 25.56], ['alive.', 25.8]], { y: 1000, size: 84, out: 27.75 });
    say(t, [['Turn', 28.3, '#ffe04a'], ['the', 28.38], ['page…', 28.5], ['and', 29.17], ['a', 29.3], ['new', 29.46], ['world', 29.78], ['springs', 30.18], ['up!', 30.58]], { y: 1000, size: 84, out: 31.5 });
    void [INK, SPILL, H, renderer];
  },
};
const path = track(pick([
  [24, -10, 46, 12.4, 0, 0.3, 0, 30], [24.7, -5, 48, 11.4, 0, 0.4, 0, 30], [25.2, -3, 44, 10.4, 0, 0.5, 0, 30], [26, -14, 21, 10.6, -0.2, 1.35, 0, 30],
  [27, 10, 22, 10.2, 0.2, 1.3, 0, 30], [28.3, 7, 30, 11.2, 0, 1.0, 0, 30], [29.2, -4, 30, 11.2, 0, 1.0, 0, 30], [30.6, -13, 17, 9.8, 0, 1.45, 0, 30],
  [31.7, -6, 18, 10.0, 0, 1.0, 0, 30], [33.5, 4, 16, 9.0, 0, 0.75, 0, 30], [35.45, 9, 15, 8.7, 0, 0.8, 0, 30], [36, 74, 17, 9.4, 3.2, 1.0, 0, 34],
], [
  [24, -9, 52, 16.2, 0, 0.3, 0.2, 44], [24.7, -5, 54, 14.8, 0, 0.3, 0.2, 44], [25.2, -3, 50, 13.8, 0, 0.5, 0, 44], [26, -11, 31, 12.4, 0, 1.2, 0.2, 44],
  [27, 8, 32, 12.2, 0, 1.2, 0.2, 44], [28.4, 5, 38, 13.2, 0.45, 0.8, 0.3, 44], [29.2, -4, 37, 12.8, 0, 0.9, 0.2, 44], [30.6, -10, 28, 11.8, 0, 1.4, 0, 44],
  [31.7, -5, 27, 11.6, 0, 1.2, 0, 44], [33.5, 4, 22, 10.2, 0, 0.9, -0.2, 44], [35.45, 8, 21, 9.9, 0, 0.9, -0.2, 44], [36, 74, 20, 11, 2.6, 1.2, 0, 48],
]));
