/** 24 to 36 seconds. The books live in a tablet, and will not stay in there. Tap, turn, and read along. */
import { cocoBook } from '../../src/data/books/coco.ts';
import { lionBook } from '../../src/data/books/lion.ts';
import { bookFormat } from '../../src/core/layout.ts';
import { World } from '../../src/scene/World.ts';
import { UNGRADE } from '../../src/scene/grade.ts';
import { MOODS } from '../../src/data/moods.ts';
import { INK, paintLabel, paintLetter, SPILL } from '../../src/ui/paint.ts';
import { art, bounceDown, clamp, cutTo, ease, filmProp, focus, H, lerp, onScreen, pen, ramp, renderer, say, SCALE, scene, smooth, sparkles, spring, stage, THREE, track, view, W } from '../core.js';
import { STUDIO } from '../looks.js';

const SIZE = 3.95;
/** Height of the glass above the middle of the tablet. */
const GLASS = 0.052 * SIZE;
const FLAT = { bend: 0, twist: 0 };
let rig;
let glass;
let hand;
let first;
let second;
const own = { uShelf: { value: null }, uGone: { value: 0 }, uTap: { value: new THREE.Vector3(0.5, 0.5, 0) }, uPress: { value: 0 } };

async function world(def) {
  const made = await World.create(def, bookFormat(1.7), art, 1, (root) => rig.add(root), () => true);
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
    const wide = paintLetter(canvas, ch, colours[i % colours.length], 130);
    return { canvas, wide };
  });
  bursts.push({ letters, when, person, total: letters.reduce((s, l) => s + l.wide + 3, 0) });
}

const words = [['Every', 32.5], ['word', 32.9], ['lights', 33.38], ['up', 33.78], ['as', 34.02], ['it', 34.14], ['is', 34.26], ['read.', 34.42]];
let label;
let layout;

export const tablet = {
  name: 'tablet',
  from: 24,
  to: 36,
  async build() {
    cutTo(STUDIO);
    rig = new THREE.Group();
    scene.add(rig);
    const body = await filmProp('tablet');
    body.scale.setScalar(SIZE);
    rig.add(body);
    const picture = await new THREE.TextureLoader().loadAsync('/film/stills/shelf.png');
    picture.colorSpace = THREE.SRGBColorSpace;
    picture.anisotropy = 8;
    own.uShelf.value = picture;
    const material = new THREE.MeshPhysicalMaterial({ map: picture, color: '#050505', roughness: 1, specularIntensity: 0, clearcoat: 0.7, clearcoatRoughness: 0.08, envMapIntensity: 0.55 });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, own);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${UNGRADE}\nuniform float uGone; uniform vec3 uTap; uniform float uPress;`).replace(
        '#include <emissivemap_fragment>',
        `vec2 q = vMapUv;
        // The book that is touched jumps up a little.
        vec2 away = (q - uTap.xy) * vec2(1.739, 1.0);
        float inside = step(abs(away.x), 0.142) * step(abs(away.y), 0.152);
        q = mix(q, uTap.xy + (q - uTap.xy) / (1.0 + 0.09 * uPress), inside);
        vec3 lit = ungraded(texture2D(map, q).rgb);
        float ring = exp(-pow((length(away) - uTap.z * 0.5) * 26.0, 2.0)) * (1.0 - uTap.z) * step(0.001, uTap.z);
        lit += ring * 0.7;
        totalEmissiveRadiance += mix(lit, vec3(1.5, 1.12, 0.62), uGone);`,
      );
    };
    glass = new THREE.Mesh(new THREE.PlaneGeometry(1.53 * SIZE, 0.88 * SIZE).rotateX(-Math.PI / 2), material);
    glass.position.y = GLASS;
    glass.receiveShadow = true;
    rig.add(glass);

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
    const cover = new THREE.Vector3((0.4985 - 0.5) * 1.53 * SIZE, GLASS, (0.45 - 0.5) * 0.88 * SIZE);
    own.uTap.value.set(0.4985, 0.55, 0);
    taps = [24.98, 26.02, 27.02, 31.0];
    const over = (v, y = 0.75) => [v.x + 0.25, v.y + y, v.z + 0.5];
    reach = track([
      [24, 5.5, 4.5, 5.5, 26], [24.72, ...over(cover, 0.9), 12], [24.98, cover.x, cover.y, cover.z + 0.05, 8], [25.12, cover.x, cover.y + 0.03, cover.z + 0.05, 8], [25.5, berry.x - 0.4, berry.y + 1.7, berry.z + 1.5, 16],
      [25.8, ...over(berry), 12], [26.02, berry.x, berry.y, berry.z, 8], [26.12, berry.x, berry.y, berry.z, 8], [26.5, 0.4, 2.7, 2.2, 14],
      [26.82, ...over(blue), 14], [27.02, blue.x, blue.y, blue.z, 10], [27.12, blue.x, blue.y, blue.z, 10], [27.7, 3.9, 2.3, 2.7, 22],
      [28.35, 3.5, 1.1, 2.0, 18], [28.6, 3.0, GLASS + 0.05, 1.7, 14], [29.3, -2.9, GLASS + 0.12, 1.5, -10], [29.75, -4.2, 2.4, 2.4, -20],
      [30.5, lion.x + 1.2, lion.y + 1.6, lion.z + 1.5, 12], [30.82, ...over(lion), 12], [31.0, lion.x, lion.y, lion.z, 8], [31.1, lion.x, lion.y, lion.z, 8], [31.9, 5.5, 4.5, 5, 26], [36, 6, 6, 7, 30],
    ]);
    shout('Red!', ['#f0483a', '#e2342c'], 26.06, who(first, 'strawberry'));
    shout('Blue!', ['#3f8ff0', '#2f74d8'], 27.06, who(first, 'blueberries'));
    shout('Ha ha!', ['#ff9a3c', '#e2402f', '#ffc93c'], 31.04, who(second, 'lion'));

    label = document.createElement('canvas');
    pen.font = '700 62px Andika, sans-serif';
    const gap = 21;
    let x = 74;
    layout = words.map(([text]) => {
      const width = pen.measureText(text).width + 16;
      const word = { text, x, y: 30, width, height: 84 };
      x += width + gap - 8;
      return word;
    });
    layout.width = x - gap + 8 + 74;
  },
  tick(t, dt, clock) {
    const is = (when) => t + 1e-6 >= when && t - dt + 1e-6 < when;
    // The tablet drops in, and the hand follows.
    const fall = bounceDown(t - 23.72, 7.5, 0.3);
    rig.position.y = 0.26 + fall;
    rig.rotation.x = 0.05 * Math.exp(-Math.max(0, t - 24) * 4) * Math.sin(t * 26);
    own.uTap.value.z = t >= taps[0] ? clamp((t - taps[0]) / 0.7) : 0;
    own.uPress.value = t >= taps[0] ? Math.sin(clamp((t - taps[0]) / 0.35) * Math.PI) : 0;
    own.uGone.value = smooth(ramp(t, 25.18, 25.42));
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
    focus.at = far - 0.5;
    focus.open = 13 + 26 * smooth(ramp(t, 32, 32.6)) * (1 - smooth(ramp(t, 35.3, 36)));
  },
  over(t) {
    pen.save();
    pen.scale(SCALE, SCALE);
    for (const { letters, when, person, total } of bursts) {
      const age = t - when;
      if (age <= 0 || age > 1.05) continue;
      const [cx, cy] = onScreen(at(person, 1.12));
      let left = cx - total / 2;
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
      paintLabel(label, layout.width, 146, '700 62px Andika, sans-serif', layout, lit, glow, '#e2602f');
      const k = Math.min(3, Math.max(1, window.devicePixelRatio));
      const [bw, bh] = [label.width / k, label.height / k];
      const size = lerp(1.2, 1.25, smooth(ramp(t, 32, 35)));
      pen.save();
      pen.translate(W / 2, 880 + (1 - up) * 330 + gone * 330);
      pen.scale(size, size);
      pen.drawImage(label, -bw / 2, -bh / 2, bw, bh);
      pen.restore();
    }
    pen.restore();
    say(t, [['Tap,', 24.6, '#ffe04a'], ['and', 25.24], ['they', 25.4], ['come', 25.56], ['alive.', 25.8]], { y: 1000, size: 84, out: 27.75 });
    say(t, [['Turn', 28.3, '#ffe04a'], ['the', 28.38], ['page…', 28.5], ['and', 29.17], ['a', 29.3], ['new', 29.46], ['world', 29.78], ['springs', 30.18], ['up!', 30.58]], { y: 1000, size: 84, out: 31.5 });
    void [INK, SPILL, H, renderer];
  },
};
const path = track([
  [24, -10, 46, 12.4, 0, 0.3, 0, 30], [24.7, -5, 48, 11.4, 0, 0.4, 0, 30], [25.2, -3, 44, 10.4, 0, 0.5, 0, 30], [26, -14, 21, 10.6, -0.2, 1.35, 0, 30],
  [27, 10, 22, 10.2, 0.2, 1.3, 0, 30], [28.3, 7, 30, 11.2, 0, 1.0, 0, 30], [29.2, -4, 30, 11.2, 0, 1.0, 0, 30], [30.6, -13, 17, 9.8, 0, 1.45, 0, 30],
  [31.7, -6, 18, 10.0, 0, 1.0, 0, 30], [33.5, 4, 16, 9.0, 0, 0.75, 0, 30], [35.45, 9, 15, 8.7, 0, 0.8, 0, 30], [36, 74, 17, 9.4, 3.2, 1.0, 0, 34],
]);
