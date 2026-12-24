import * as THREE from 'three';
import '@fontsource/andika/latin-700.css';
import '@fontsource/lilita-one/latin-400.css';
import { PrintQueue } from '../src/core/print-queue.ts';
import { ArtLoader } from '../src/scene/art.ts';
import { toyMaterial, toyUniforms } from '../src/scene/matter.ts';
import { openModel } from '../src/scene/models.ts';
import { Sparkles } from '../src/scene/Sparkles.ts';
import { Stage } from '../src/scene/Stage.ts';
import { loadSurfaces } from '../src/scene/surfaces.ts';
import { IDLE, Toy } from '../src/scene/Toy.ts';
import widths from './models/widths.json';

export { THREE, toyMaterial, toyUniforms };
export const FPS = 60;
const query = new URLSearchParams(location.search);
/** The vertical film, for phones. The same story and the same actors, on a stage that is built upwards. */
export const TALL = query.has('tall');
export const pick = (wide, tall) => (TALL ? tall : wide);
export const [W, H] = pick([1920, 1080], [1080, 1920]);
/** The shape of screen the books are opened on. A phone gets narrower pages, with taller scenery. */
export const SHAPE = pick(1.7, 0.5);
export const SCALE = Number(query.get('scale') ?? 1);

// --- easing and springs ---------------------------------------------------------------------

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => ((t = clamp(t)), t * t * (3 - 2 * t));
export const ramp = (t, a, b) => clamp((t - a) / (b - a));
export const ease = {
  inOut: (t) => ((t = clamp(t)), t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2),
  out: (t) => 1 - (1 - clamp(t)) ** 4,
  in: (t) => clamp(t) ** 3,
  outExpo: (t) => ((t = clamp(t)), t === 1 ? 1 : 1 - 2 ** (-10 * t)),
};
/** A spring let go at t = 0. Rises from 0, sails past 1 and settles there. */
export const spring = (t, speed = 9, bounce = 0.35) => (t <= 0 ? 0 : 1 - Math.exp(-speed * (1 - bounce) * t) * Math.cos(speed * 1.6 * bounce * 2.2 * t));
/** Something falling from `high`, bouncing, and coming to rest at 0. */
export function bounceDown(t, high, seconds = 0.42) {
  if (t <= 0) return high;
  if (t < seconds) return high * (1 - (t / seconds) ** 2);
  let [left, h, d] = [t - seconds, high * 0.09, seconds * 0.62];
  for (let i = 0; i < 4; i += 1) {
    if (left < d) return 4 * h * (left / d) * (1 - left / d);
    left -= d;
    h *= 0.28;
    d *= 0.55;
  }
  return 0;
}

/** Smooth camera and value tracks: [[time, value...], ...] through every key, without a corner anywhere. */
export function track(keys) {
  const slope = (i, k) => {
    const [a, b] = [keys[Math.max(0, i - 1)], keys[Math.min(keys.length - 1, i + 1)]];
    if (i === 0 || i === keys.length - 1) return 0;
    return (b[k] - a[k]) / (b[0] - a[0]);
  };
  return (t) => {
    if (t <= keys[0][0]) return keys[0].slice(1);
    const last = keys[keys.length - 1];
    if (t >= last[0]) return last.slice(1);
    let i = 0;
    while (t > keys[i + 1][0]) i += 1;
    const [a, b] = [keys[i], keys[i + 1]];
    const d = b[0] - a[0];
    const u = (t - a[0]) / d;
    return a.slice(1).map((_, n) => {
      const k = n + 1;
      const [m0, m1] = [slope(i, k) * d, slope(i + 1, k) * d];
      return (2 * u ** 3 - 3 * u ** 2 + 1) * a[k] + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * b[k] + (u ** 3 - u ** 2) * m1;
    });
  };
}

// --- the studio -----------------------------------------------------------------------------

const canvas = document.createElement('canvas');
export const sheet = document.createElement('canvas');
[sheet.width, sheet.height] = [W * SCALE, H * SCALE];
document.body.append(sheet);
export const pen = sheet.getContext('2d', { willReadFrequently: true });

export const stage = new Stage(canvas, { room: '#d9d2c4', sky: '#fffaf0', ground: '#d8d0c4', key: '#fff6e4', ambient: 2, keyPower: 1.8 });
export const { renderer, camera, scene } = stage;
[stage.width, stage.height] = [W * SCALE, H * SCALE];
stage.pace.note = stage.pace.weigh = () => false;
stage.setSharpness = () => {
  renderer.setPixelRatio(1);
  renderer.setSize(W * SCALE, H * SCALE, false);
  stage.lens.resize();
};
stage.setSharpness();
stage.lamp.shadow.mapSize.setScalar(SCALE < 0.6 ? 2048 : 4096);
stage.lights.material.uniforms.uAspect.value = W / H;
stage.backcloth.material.uniforms.uShape.value.set(...pick([1.25, 1], [0.72, 1.05]));

const press = new PrintQueue({ print: (job) => job(), nextFrame: (run) => run(), working: () => true });
export const art = new ArtLoader(press, (texture) => renderer.initTexture(texture));
art.setAnisotropy(8);

export const sparkles = new Sparkles();
scene.add(sparkles.root);

// --- a cinema lens: things in front of and behind the subject fall out of focus ----------------

const FULL = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const LINEAR = 'uniform float uNear; uniform float uFar; float metres(float z) { return uNear * uFar / (uFar - z * (uFar - uNear)); }';
const pass = (fragmentShader, uniforms) =>
  new THREE.ShaderMaterial({ vertexShader: FULL, fragmentShader, depthTest: false, depthWrite: false, uniforms: Object.fromEntries(uniforms.map((u) => [u, { value: null }])) });
const gather = pass(
  `uniform sampler2D uSharp; uniform sampler2D uDepth; ${LINEAR} varying vec2 vUv;
  void main() { gl_FragColor = vec4(min(texture2D(uSharp, vUv).rgb, vec3(6.0)), metres(texture2D(uDepth, vUv).r)); }`,
  ['uSharp', 'uDepth', 'uNear', 'uFar'],
);
const COC = 'uniform float uFocus; uniform float uOpen; uniform float uMost; float blurOf(float d) { return d > 90.0 ? 0.0 : clamp(abs(d - uFocus) / max(d, 0.1) * uOpen, 0.0, uMost); }';
const blur = pass(
  `uniform sampler2D uFrom; uniform vec2 uPixel; ${COC} varying vec2 vUv;
  void main() {
    vec4 middle = texture2D(uFrom, vUv);
    float size = blurOf(middle.a);
    vec3 sum = middle.rgb; float total = 1.0; float near = 0.0;
    float spin = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(0.0671, 0.00584)))) * 6.283;
    for (int i = 1; i < 56; i++) {
      float r = sqrt(float(i) / 56.0) * uMost;
      float a = float(i) * 2.39996 + spin * 0.16;
      vec4 s = texture2D(uFrom, vUv + vec2(cos(a), sin(a)) * r * uPixel);
      float own = blurOf(s.a);
      // The backdrop is soft already. It only ever gives way to what is in front of it.
      if (s.a > 90.0) own = size;
      else if (s.a > middle.a + 0.05) own = min(own, size * 2.0);
      else if (s.a < middle.a - 0.05) near += smoothstep(r - 1.0, r + 1.0, own) * smoothstep(3.0, 7.0, own);
      float m = smoothstep(r - 0.75, r + 0.75, own) * (s.a < middle.a - 0.05 ? smoothstep(3.0, 7.0, own) : 1.0);
      sum += mix(sum / total, s.rgb, m);
      total += 1.0;
    }
    gl_FragColor = vec4(sum / total, clamp(max(smoothstep(0.6, 2.4, size), near / 18.0), 0.0, 1.0));
  }`,
  ['uFrom', 'uPixel', 'uFocus', 'uOpen', 'uMost'],
);
/** Takes out the last of the grain. */
const soften = pass(
  `uniform sampler2D uFrom; uniform vec2 uPixel; varying vec2 vUv;
  void main() {
    vec4 sum = vec4(0.0); float total = 0.0;
    for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) {
      float w = exp(-float(x * x + y * y) * 0.32);
      sum += texture2D(uFrom, vUv + vec2(float(x), float(y)) * uPixel) * w; total += w;
    }
    gl_FragColor = sum / total;
  }`,
  ['uFrom', 'uPixel'],
);
const join = pass(
  `uniform sampler2D uSharp; uniform sampler2D uBlur; varying vec2 vUv;
  void main() { vec4 b = texture2D(uBlur, vUv); gl_FragColor = vec4(mix(texture2D(uSharp, vUv).rgb, b.rgb, b.a), 1.0); }`,
  ['uSharp', 'uBlur'],
);
const target = (k) => new THREE.WebGLRenderTarget(Math.round((W * SCALE) / k), Math.round((H * SCALE) / k), { type: THREE.HalfFloatType, depthBuffer: false });
const [halfA, halfB, halfC, joined] = [target(2), target(2), target(2), target(1)];
/** `open` is how much of a blur a wide-open lens gives, in half-pixels at full size. 0 keeps everything sharp. */
export const focus = { at: 10, open: 0, most: 22 };
const { lens } = stage;
const run = lens.run.bind(lens);
lens.run = (material, values, to) => {
  if (material === lens.develop && focus.open > 0.01) {
    const film = lens.film;
    const range = { uNear: camera.near, uFar: camera.far };
    run(gather, { uSharp: film.texture, uDepth: film.depthTexture, ...range }, halfA);
    run(blur, { uFrom: halfA.texture, uPixel: new THREE.Vector2(1 / halfA.width, 1 / halfA.height), uFocus: focus.at, uOpen: focus.open * SCALE, uMost: focus.most * SCALE }, halfB);
    run(soften, { uFrom: halfB.texture, uPixel: new THREE.Vector2(1 / halfB.width, 1 / halfB.height) }, halfC);
    run(join, { uSharp: film.texture, uBlur: halfC.texture }, joined);
    values = { ...values, uSharp: joined.texture };
  }
  run(material, values, to);
};

// --- the camera operator ------------------------------------------------------------------------

/** Set by the shot for every frame. `yaw` and `pitch` are in degrees, seen from what it is looking at. */
export const view = { at: new THREE.Vector3(), yaw: 0, pitch: 30, far: 12, fov: 28, roll: 0, shake: 0, breath: 1 };
const RAD = Math.PI / 180;
export function placeCamera(time) {
  const life = view.breath * 0.35;
  const yaw = (view.yaw + Math.sin(time * 0.53) * life + Math.sin(time * 1.13 + 1) * life * 0.4) * RAD;
  const pitch = (view.pitch + Math.sin(time * 0.41 + 2) * life * 0.7) * RAD;
  camera.clearViewOffset();
  camera.fov = view.fov;
  camera.aspect = W / H;
  camera.near = 0.2;
  camera.far = 120;
  camera.position.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(view.far).add(view.at);
  const jolt = (n) => Math.sin(time * 61 + n * 7) * Math.sin(time * 37 + n * 3) * view.shake;
  camera.position.add(new THREE.Vector3(jolt(1), jolt(2), jolt(3)));
  camera.up.set(0, 1, 0);
  camera.lookAt(view.at);
  camera.rotateZ(view.roll * RAD);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

/** For scenes in mid-air: confetti falls out of the picture, instead of settling on a floor that is not there. */
export function noFloor() {
  stage.shade.visible = false;
  sparkles.root.position.y = -60;
  const burst = sparkles.burst.bind(sparkles);
  sparkles.burst = (at, ...rest) => burst(at.clone().add(new THREE.Vector3(0, 60, 0)), ...rest);
}

/** Jumps straight to a mood, without fading. */
export function cutTo(mood) {
  stage.setMood(mood);
  stage.update(20, 0);
}

// --- actors, letters and props --------------------------------------------------------------------

const cupboard = new Map();
export function filmModel(name) {
  if (!cupboard.has(name)) cupboard.set(name, fetch(`/film/models/${name}.glb`).then((r) => r.arrayBuffer()).then(openModel));
  return cupboard.get(name);
}
const paints = new Map();
export function paint(colour = '#ffffff') {
  if (!paints.has(colour)) {
    const material = toyMaterial({ color: colour });
    if (colour !== '#ffffff') {
      // The light that soaks in has to take on the tint as well, or coloured clay looks like chalk.
      const before = material.onBeforeCompile;
      material.onBeforeCompile = (shader, gl) => {
        before(shader, gl);
        shader.fragmentShader = shader.fragmentShader.replace('float roughnessFactor = ', 'clayColour *= diffuse;\nfloat roughnessFactor = ');
      };
      material.customProgramCacheKey = () => 'toy-tinted';
    }
    paints.set(colour, material);
  }
  return paints.get(colour);
}
export function solid(model, colour) {
  const mesh = new THREE.Mesh(model.mesh.geometry, paint(colour));
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}
export async function filmProp(name, colour) {
  return solid(await filmModel(name), colour);
}
/** Scenery from the books. */
export async function prop(name) {
  return solid(await art.borrowModel(name));
}
/** A character from the books, standing on y = 0 and `tall` units high. */
export async function actor(name, tall, pose = 'a') {
  const model = await art.borrowModel(name);
  const toy = new Toy(model, paint());
  const box = new THREE.Box3().setFromBufferAttribute(model.mesh.geometry.getAttribute('position'));
  const { default: facts } = await import('../src/data/models.json');
  const { low, high } = facts[name].a;
  const k = tall / (high[1] - low[1]);
  void box;
  const root = new THREE.Group();
  toy.root.scale.setScalar(k);
  toy.root.position.y = -low[1] * k;
  toy.root.rotation.y = ((facts[name].yaw ?? 0) * Math.PI) / 180;
  root.add(toy.root);
  toy.strike(pose, true);
  return { root, toy, tall, wide: (high[0] - low[0]) * k, name, doing: { ...IDLE }, update: (dt, time) => toy.update(dt, time, root.userData.doing ?? IDLE) };
}

/** A word in balloon letters. Every letter can be moved on its own. The middle of the word is at the origin, and capitals are `size` * 0.7 tall. */
export async function clayWord(text, { size = 1, colours, mount = '#fff8ea', tight = 0.035 }) {
  const root = new THREE.Group();
  const letters = [];
  const advance = (ch) => (ch === ' ' ? 0.24 : widths[ch] + tight);
  const total = [...text].reduce((sum, ch) => sum + advance(ch), 0);
  let x = -total / 2;
  let n = 0;
  for (const ch of text) {
    const wide = advance(ch);
    if (ch !== ' ') {
      const [face, rim] = await Promise.all([filmModel(`g-${ch.charCodeAt(0)}-face`), filmModel(`g-${ch.charCodeAt(0)}-mount`)]);
      const inner = new THREE.Group();
      for (const mesh of [solid(face, colours[n % colours.length]), ...(mount ? [solid(rim, mount)] : [])]) {
        mesh.position.set(-widths[ch] / 2, -0.35, 0);
        inner.add(mesh);
      }
      const holder = new THREE.Group();
      holder.add(inner);
      holder.scale.setScalar(size);
      root.add(holder);
      letters.push({ root: holder, inner, home: new THREE.Vector3((x + wide / 2) * size, 0, 0), size, i: n });
      holder.position.copy(letters[n].home);
      n += 1;
    }
    x += wide;
  }
  return { root, letters, width: total * size };
}

export function dispose(root) {
  root.removeFromParent();
}

// --- words on the picture ----------------------------------------------------------------------------

const DISPLAY = '"Lilita One"';
/**
 * Words that pop up one by one as they are spoken. `words` is [[text, time], ...], and `out` is when they leave.
 * Lines are broken with '/'.
 */
export function say(t, words, { x = W / 2, y = 900, size = 84, colour = '#ffffff', shade = 'rgba(30, 14, 50, 0.38)', out = 99, align = 'center', font = DISPLAY, leading = 1.12, edge = null }) {
  if (t < words[0][1] - 0.1 || t > out + 0.5) return;
  pen.save();
  pen.scale(SCALE, SCALE);
  pen.font = font === DISPLAY ? `${size}px ${font}` : font;
  pen.textBaseline = 'alphabetic';
  pen.textAlign = 'center';
  const gap = size * 0.27;
  const lines = [[]];
  for (const word of words) {
    if (word[0] === '/') lines.push([]);
    else lines[lines.length - 1].push({ text: word[0], at: word[1], colour: word[2], wide: pen.measureText(word[0]).width });
  }
  let n = 0;
  lines.forEach((line, row) => {
    const wide = line.reduce((sum, w) => sum + w.wide, 0) + gap * (line.length - 1);
    let left = align === 'left' ? x : align === 'right' ? x - wide : x - wide / 2;
    for (const word of line) {
      const age = t - word.at;
      const gone = ramp(t, out + n * 0.025, out + 0.22 + n * 0.025);
      n += 1;
      const middle = left + word.wide / 2;
      left += word.wide + gap;
      if (age <= 0 || gone >= 1) continue;
      const k = spring(age, 15, 0.42);
      const base = y + row * size * leading;
      pen.save();
      pen.globalAlpha = Math.min(1, age * 14) * (1 - gone);
      pen.translate(middle, base - size * 0.32 + (1 - Math.min(1, k)) * size * 0.5 - ease.in(gone) * size * 0.7);
      pen.scale(lerp(0.6, 1, k), lerp(0.6, 1, k));
      pen.rotate((1 - k) * 0.12 * (n % 2 ? 1 : -1));
      if (shade) {
        pen.shadowColor = shade;
        pen.shadowBlur = size * 0.28 * SCALE;
        pen.shadowOffsetY = size * 0.06 * SCALE;
      }
      if (edge) {
        // A thick outline, for when there is a lot going on behind.
        pen.lineJoin = 'round';
        pen.lineWidth = size * 0.2;
        pen.strokeStyle = edge;
        pen.strokeText(word.text, 0, size * 0.32);
        pen.shadowColor = 'transparent';
      }
      pen.fillStyle = word.colour ?? colour;
      pen.fillText(word.text, 0, size * 0.32);
      pen.restore();
    }
  });
  pen.restore();
}

/** Where something in the scene is on the picture, in pixels at full size. */
export function onScreen(point) {
  const p = point.clone().project(camera);
  return [((p.x + 1) / 2) * W, ((1 - p.y) / 2) * H];
}

// --- shooting ------------------------------------------------------------------------------------------

let clock = 0;
/** Lets a moment pass. `tick` moves the shot's own things. */
export function pass_time(dt, tick) {
  clock += dt;
  tick?.(dt, clock);
  sparkles.update(dt);
  stage.freedom = 1;
  stage.roaming = 1;
  stage.update(dt, clock);
  stage.lens.tilt = 0;
}
export function expose(time, over) {
  placeCamera(time);
  stage.render(0);
  pen.setTransform(1, 0, 0, 1, 0, 0);
  pen.globalAlpha = 1;
  pen.drawImage(canvas, 0, 0);
  over?.();
}
export function resetClock() {
  clock = 0;
}
await document.fonts.load(`40px ${DISPLAY}`, 'Popalong');
await document.fonts.load('700 40px Andika', 'Popalong');
await loadSurfaces(async (job) => job());
