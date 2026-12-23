/** 0 to 12 seconds. A pencil drawing on a flat page, until it isn't. */
import { SETS } from '../../src/data/sets/index.ts';
import { sunBook } from '../../src/data/books/sun.ts';
import { SKY } from '../looks.js';
import { Book } from '../../src/scene/Book.ts';
import { art, clamp, clayWord, cutTo, ease, focus, H, lerp, pick, ramp, renderer, SCALE, say, scene, SHAPE, smooth, sparkles, spring, stage, TALL, THREE, track, view, W, placeCamera, camera, pass_time } from '../core.js';

void SETS;
const POP = 8;
const PAPER = { room: '#cdbfa6', sky: '#fff9ee', ground: '#d9cdb8', key: '#fff3dc', ambient: 1.7, keyPower: 2.1 };
let book;
let world;
let page;
let marks;
let pop;
const hero = pick({ yaw: -6, pitch: 58, far: 10.4, at: new THREE.Vector3(0, 0.25, 0.1), fov: 28 }, { yaw: -6, pitch: 60, far: 11.4, at: new THREE.Vector3(0, 0.25, 0.1), fov: 44 });
const LETTER = pick(2.7, 2.3);

/** Turns a finished picture into a pencil drawing of itself. */
const PENCIL = `
uniform sampler2D uPicture; uniform sampler2D uDepth; uniform vec2 uPixel; uniform float uNear; uniform float uFar; varying vec2 vUv;
float metres(vec2 uv) { float z = texture2D(uDepth, uv).r; return uNear * uFar / (uFar - z * (uFar - uNear)); }
float light(vec2 uv) { return dot(sqrt(clamp(texture2D(uPicture, uv).rgb, 0.0, 1.0)), vec3(0.3, 0.59, 0.11)); }
vec3 hue(vec2 uv) { vec3 c = sqrt(clamp(texture2D(uPicture, uv).rgb, 0.0, 1.0)); return c / (dot(c, vec3(0.34)) + 0.12); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
void main() {
  // A hand is never perfectly steady.
  vec2 uv = vUv + (vec2(noise(vUv * 90.0), noise(vUv * 90.0 + 7.0)) - 0.5) * uPixel * 3.0;
  float d = metres(uv);
  float edge = 0.0;
  for (int i = 0; i < 4; i++) {
    float a = float(i) * 0.785398;
    vec2 o = vec2(cos(a), sin(a)) * uPixel * 1.9;
    float bend = abs(metres(uv + o) + metres(uv - o) - 2.0 * d) / d;
    edge = max(edge, smoothstep(0.003, 0.009, bend));
    edge = max(edge, smoothstep(0.12, 0.3, length(hue(uv + o) - hue(uv - o))) * 0.9);
    edge = max(edge, smoothstep(0.07, 0.17, abs(light(uv + o) - light(uv - o))) * 0.8);
  }
  float dark = 1.0 - light(uv);
  vec2 q = vUv / uPixel;
  float stroke = abs(fract((q.x + q.y * 0.9 + noise(vUv * 40.0) * 5.0) / 8.0) - 0.5) * 2.0;
  float cross = abs(fract((q.x - q.y * 1.1 + noise(vUv * 30.0) * 5.0) / 9.0) - 0.5) * 2.0;
  float hatch = smoothstep(0.55, 0.9, stroke) * smoothstep(0.34, 0.6, dark) * 0.62 + smoothstep(0.6, 0.95, cross) * smoothstep(0.55, 0.8, dark) * 0.55;
  float grain = 0.62 + 0.38 * noise(q * 0.55);
  gl_FragColor = vec4(vec3(clamp(max(edge * (0.7 + 0.3 * noise(vUv * 160.0)), hatch) * grain, 0.0, 1.0)), 1.0);
}`;

async function draw() {
  // Everybody takes their places, and sits for a portrait.
  cutTo(SKY);
  for (let i = 0; i < 260; i += 1) pass_time(1 / 60, (dt, clock) => book.update(dt, clock, 1));
  world.root.visible = true;
  // Nobody draws every blade of grass.
  const lawns = [];
  world.root.traverse((o) => o.isInstancedMesh && o.count > 60 && lawns.push(o));
  for (const lawn of lawns) lawn.visible = false;
  Object.assign(view, hero, { at: hero.at.clone(), roll: 0, shake: 0, breath: 0 });
  placeCamera(0);
  marks = { value: null };
  const matrix = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  stage.render(0);
  const { film } = stage.lens;
  const to = new THREE.WebGLRenderTarget(W, H, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false });
  to.texture.anisotropy = 8;
  const quad = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.ShaderMaterial({
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: PENCIL,
      uniforms: { uPicture: { value: film.texture }, uDepth: { value: film.depthTexture }, uPixel: { value: new THREE.Vector2(1 / W, 1 / H) }, uNear: { value: camera.near }, uFar: { value: camera.far } },
      depthTest: false,
    }),
  );
  quad.frustumCulled = false;
  renderer.setRenderTarget(to);
  renderer.render(quad, new THREE.Camera());
  renderer.setRenderTarget(null);
  for (const lawn of lawns) lawn.visible = true;
  return { picture: to.texture, matrix };
}

/** The sheet the drawing is on. It can swell from underneath, and burst. */
function makePage(picture, matrix, format) {
  const [w, d] = [format.pageWidth * 2 - 0.06, format.pageDepth - 0.06];
  const geometry = new THREE.PlaneGeometry(w, d, 220, 130).rotateX(-Math.PI / 2);
  const own = {
    uInk: { value: picture },
    uHero: { value: matrix },
    uDrawn: { value: 0 },
    uHole: { value: 0 },
    uSwell: { value: 0 },
    uBeat: { value: 0 },
    uHalf: { value: new THREE.Vector2(w / 2, d / 2) },
  };
  const material = new THREE.MeshStandardMaterial({ color: '#fbf3e2', roughness: 0.95, side: THREE.DoubleSide });
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, own);
    const head = `uniform float uSwell; uniform float uBeat; uniform float uHole; varying vec3 vFlat;
      float lump(vec2 p) {
        float r = length(p * vec2(0.8, 1.0));
        float a = uSwell * exp(-r * r * 3.2) + uSwell * 0.16 * exp(-r * r * 9.0) * sin(uBeat * 40.0);
        float lip = uHole > 0.0 ? 0.5 * exp(-pow((r - uHole) * 3.4, 2.0)) : 0.0;
        return a + lip;
      }`;
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${head}`)
      .replace('#include <beginnormal_vertex>', `
        vec2 e = vec2(0.02, 0.0);
        vec3 objectNormal = normalize(vec3(lump(position.xz - e.xy) - lump(position.xz + e.xy), 0.04, lump(position.xz - e.yx) - lump(position.xz + e.yx)));`)
      .replace('#include <begin_vertex>', 'vec3 transformed = position + vec3(0.0, lump(position.xz), 0.0); vFlat = position;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D uInk; uniform mat4 uHero; uniform float uDrawn; uniform float uHole; uniform vec2 uHalf; varying vec3 vFlat;
        float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec2 corner = max(abs(vFlat.xz) - (uHalf - 0.16), 0.0);
        if (length(corner) > 0.16) discard;
        float reach = length(vFlat.xz * vec2(0.8, 1.0));
        float torn = uHole + (noise(vFlat.xz * 7.0) - 0.5) * 0.34 * min(1.0, uHole * 2.0);
        if (uHole > 0.0 && reach < torn) discard;
        vec4 seen = uHero * vec4(vFlat.x, ${'0.13'}, vFlat.z, 1.0);
        vec2 at = seen.xy / seen.w * 0.5 + 0.5;
        // It is drawn in from the middle, a scribble at a time.
        float order = reach * 0.34 + noise(vFlat.xz * 3.0) * 0.3 + noise(vFlat.xz * 13.0) * 0.1;
        float ink = texture2D(uInk, at).r * smoothstep(order - 0.02, order + 0.05, uDrawn * 1.5);
        float margin = smoothstep(0.0, 0.05, min(uHalf.x - 0.14 - abs(vFlat.x), uHalf.y - 0.14 - abs(vFlat.z)));
        float fibre = 0.965 + 0.05 * noise(vFlat.xz * vec2(60.0, 9.0)) + 0.03 * noise(vFlat.xz * 140.0);
        diffuseColor.rgb = mix(diffuseColor.rgb * fibre, vec3(0.03, 0.022, 0.035), min(1.0, ink * 1.45) * margin);`);
  };
  const mesh = new THREE.Mesh(geometry, material);
  mesh.receiveShadow = true;
  mesh.castShadow = true;
  return { mesh, own };
}

const pitch = track(pick(
  [[0, 60], [1.2, 58], [3.1, 24], [4.6, 15], [6.4, 36], [7.9, 21], [8.12, 20], [8.7, 12], [9.6, 19], [10.8, 19], [11.5, 17], [12, 2]],
  [[2, 66], [2.9, 60], [4.2, 34], [5.0, 8], [5.5, 9], [6.5, 38], [7.9, 23], [8.12, 22], [8.7, 13], [9.6, 19], [10.8, 19], [11.5, 17], [12, 2]],
));
const yaw = track(pick(
  [[0, -14], [1.2, -6], [3.1, 26], [4.6, 40], [6.4, 6], [7.9, -4], [8.12, -8], [9.2, -30], [10.8, 4], [11.5, 8], [12, 9]],
  [[2, -20], [2.9, -8], [4.2, 12], [5.0, 20], [5.5, 18], [6.5, 5], [7.9, -4], [8.12, -8], [9.2, -26], [10.8, 4], [11.5, 8], [12, 9]],
));
const far = track(pick(
  [[0, 3.6], [1.2, 9.4], [2.2, 9.6], [4.6, 7.2], [6.4, 7.8], [7.9, 7.6], [8.12, 5.4], [8.8, 8.4], [9.8, 10.2], [10.9, 9.2], [11.5, 8.8], [12, 9.4]],
  [[2, 5.0], [2.9, 10.6], [4.2, 10.4], [5.0, 9.8], [5.5, 9.8], [6.5, 10.4], [7.9, 9.8], [8.12, 6.8], [8.8, 10.6], [9.8, 11.8], [10.9, 11.0], [11.5, 10.8], [12, 11.2]],
));
const fov = track(pick([[0, 28], [7.9, 28], [8.12, 52], [9.2, 38], [10.4, 30], [12, 30]], [[2, 44], [7.9, 44], [8.12, 68], [9.2, 52], [10.4, 45], [12, 44]]));
const aim = track(pick(
  [[0, 1.15, 0.2, 0.2], [1.2, 0.1, 0.2, 0.1], [4.6, 0, 0.1, 0.3], [6.4, 0, 0.1, 0.1], [7.9, 0, 0.35, 0], [8.12, 0, 0.8, 0], [8.8, 0, 1.45, 0], [9.6, 0, 1.4, 0], [10.9, 0, 1.1, 0], [11.52, 0, 1.25, 0], [12, 0, 8.6, -1]],
  [[2, 0.5, 0.2, -0.5], [2.9, 0, 0.2, -1.0], [4.2, 0, 0.5, -0.9], [5.0, 0, 1.0, 0], [5.5, 0, 1.0, 0], [6.5, 0, 0.6, -0.6], [7.9, 0, 0.9, 0], [8.12, 0, 1.3, 0], [8.8, 0, 1.75, 0], [9.6, 0, 1.1, 0], [10.9, 0, 0.7, 0], [11.52, 0, 0.9, 0], [12, 0, 11.5, -1]],
));

export const flat = {
  name: 'flat',
  from: pick(0, 2),
  to: 12,
  async build() {
    book = new Book({ ...sunBook, spreads: [sunBook.spreads[4]] }, SHAPE, art, 1);
    scene.add(book.root);
    await book.prepareCover();
    await book.prepareSpread(1);
    book.turnTo(1);
    world = book.spread(1);
    const { picture, matrix } = await draw();
    page = makePage(picture, matrix, book.format);
    page.mesh.position.y = world.frames.middle.matrix.elements[13] + 0.012;
    scene.add(page.mesh);
    // Back into the page, everybody.
    world.rise.value = 0;
    for (const p of world.puppets) {
      p.size = { at: 0, speed: 0 };
      p.root.visible = false;
    }
    cutTo(PAPER);
    pop = await clayWord('POP!', { size: LETTER, colours: ['#e2402f', '#ffb520', '#1fa9c2', '#8a55c8'] });
    pop.root.position.set(...pick([0.1, 2.75, -2.5], [0.35, 4.5, -2.2]));
    pop.root.visible = false;
    scene.add(pop.root);
  },
  tick(t, dt, clock) {
    if (t < POP) {
      world.root.visible = false;
      page.own.uDrawn.value = 0.24 + 0.76 * smooth(ramp(t, ...pick([-0.2, 2.2], [1.2, 3.5])));
      page.own.uSwell.value = 0.05 * smooth(ramp(t, 5.2, 5.5)) * Math.exp(-(t - 5.5) * 3) + 0.09 * smooth(ramp(t, 6.1, 6.35)) * Math.exp(-Math.max(0, t - 6.35) * 2.4) + 1.25 * ramp(t, 6.75, 8) ** 2;
      page.own.uBeat.value = t > 6.9 ? t : 0;
      return;
    }
    if (t - dt < POP) {
      world.root.visible = true;
      stage.setMood(SKY);
      sparkles.burst(new THREE.Vector3(0, 0.7, 0.2), ['paper', 'star', 'heart'], ['#fffaf0', '#ffd23f', '#ff6f4e', '#5bc8f0', '#7fdc6a'], 90, 1.9);
      world.puppets.forEach((p, i) => (p.delay = [0.1, 0.16, 0.22, 0.28, 0.34, 0.06][i] ?? 0.2));
    }
    // The light changes as fast as the page.
    if (t < POP + 0.3) for (let i = 0; i < 5; i += 1) stage.update(dt, clock);
    pop.root.visible = t < 9.95;
    pop.letters.forEach((letter, i) => {
      const up = spring(t - POP - 0.05 - i * 0.055, 11, 0.5);
      const down = ease.in(ramp(t, 9.45 + i * 0.05, 9.75 + i * 0.05));
      letter.root.position.set(letter.home.x * (0.9 + 0.1 * up), lerp(-3.4, 0, up) - down * 5, 0);
      letter.root.scale.setScalar(LETTER * Math.max(0.001, up));
      letter.root.rotation.z = [0.14, -0.1, 0.08, -0.12][i] + (1 - up) * 0.9;
    });
    page.own.uSwell.value = 0;
    page.own.uHole.value = 0.02 + ease.out(ramp(t, POP, POP + 0.55)) * 4.4;
    page.mesh.position.y = world.frames.middle.matrix.elements[13] + 0.125;
    page.mesh.visible = page.own.uHole.value < 4.3;
    // It comes up more than twice as fast as it would for a child.
    world.rise.value = Math.min(1, world.rise.value + dt * 0.9);
    book.update(dt, clock, 1);
    // On every beat, somebody shows off.
    const beats = [9.5, 10, 10.5, 11, 11.25, 11.5];
    beats.forEach((b, i) => {
      if (t >= b && t - dt < b) world.puppets[[5, 0, 3, 1, 2, 4][i] % world.puppets.length]?.tap();
    });
    if (t >= 9.5 && t - dt < 9.5) sparkles.burst(new THREE.Vector3(-0.3, 2.3, -0.8), ['star'], ['#ffd23f', '#ffb03c'], 30, 1.1);
  },
  look(t) {
    [view.pitch] = pitch(t);
    [view.yaw] = yaw(t);
    [view.far] = far(t);
    view.at.set(...aim(t));
    [view.fov] = fov(t);
    view.roll = lerp(0, -3, smooth(ramp(t, 3, 5))) * (1 - smooth(ramp(t, 5.4, 6.6)));
    view.shake = t > POP ? 0.13 * Math.exp(-(t - POP) * 6) : 0.012 * smooth(ramp(t, 6.9, 8));
    view.breath = 1;
    focus.at = view.far;
    focus.open = t < POP ? lerp(95, 34, smooth(ramp(t, ...pick([0.4, 1.6], [2.1, 2.8])))) + 40 * smooth(ramp(t, 2.6, 4.4)) * (1 - smooth(ramp(t, 5.4, 6.4))) : lerp(30, 14, smooth(ramp(t, 8, 9)));
  },
  over(t) {
    const ink = { colour: '#3a2636', shade: null };
    if (TALL) {
      say(t, [['Once', 2.19], ['upon', 2.51], ['/'], ['a', 2.83], ['time,', 2.99]], { ...ink, y: 330, size: 148, out: 5.36 });
      say(t, [['stories', 3.86], ['lay', 4.5], ['/'], ['flat.', 4.82]], { ...ink, y: 662, size: 148, out: 5.4 });
      say(t, [['Until', 5.52], ['one', 5.98], ['/'], ['of', 6.24], ['them', 6.38]], { ...ink, y: 400, size: 140, out: 6.86 });
      say(t, [['went…', 6.98]], { ...ink, y: 470, size: 170, out: 7.78 });
      say(t, [['Whole', 8.55], ['worlds,', 9.03], ['/'], ['that', 9.83], ['grow', 9.99], ['right', 10.39], ['/'], ['out', 10.63], ['of', 10.75], ['the', 10.87], ['page!', 11.03, '#ffe04a']], { y: 1385, size: 112, leading: 1.06, edge: '#1f78c8', out: 11.62 });
      return;
    }
    say(t, [['Whole', 8.55], ['worlds,', 9.03], ['that', 9.83], ['grow', 9.99], ['right', 10.39], ['out', 10.63], ['of', 10.75], ['the', 10.87], ['page!', 11.03, '#ffe04a']], { y: 1010, size: 78, out: 11.62 });
    say(t, [['Once', 1.0], ['upon', 1.32], ['a', 1.64], ['time,', 1.8]], { ...ink, x: 150, y: 190, size: 92, align: 'left', out: 4.5 });
    say(t, [['stories', 2.92], ['lay', 3.56], ['flat.', 3.88]], { ...ink, x: 150, y: 300, size: 92, align: 'left', out: 4.53 });
    say(t, [['Until', 4.98], ['one', 5.44], ['of', 5.7], ['them', 5.84]], { ...ink, y: 170, size: 80, out: 6.62 });
    say(t, [['went…', 7.02]], { ...ink, y: 170, size: 80, out: 7.72 });
  },
};
void [clamp, SCALE, spring];
