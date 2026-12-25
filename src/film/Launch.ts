import { AmbientLight, BufferGeometry, ClampToEdgeWrapping, Color, DirectionalLight, EquirectangularReflectionMapping, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, NoToneMapping, PCFShadowMap, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial, ShadowMaterial, Texture, Vector2, Vector3, WebGLRenderTarget, type WebGLRenderer } from 'three';
import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { fileSize } from '../data/files';
import type { PickTarget } from '../core/pick';
import { after, all, wait, type Script } from '../core/script';
import { ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { Bot } from './Bot';
import { Darkroom, sheetOf, type Sheet } from './Darkroom';
import { UNLOG } from './look';
import { CLOSE, Pip } from './Pip';
import { Rocket } from './Rocket';
import type { Shot, Sounds } from './Shot';
import { Smoke } from './Smoke';

const { atan, atan2, exp, max, PI, sin, tan } = Math;
const RAD = PI / 180;
/** How much of what is round the camera is in the picture, in degrees: the same numbers are in studio/shots/launch.py. */
const PLATE = { left: -54, right: 54, bottom: -35, top: 27 };
const SKY = { left: -62, right: 62, bottom: 18, top: 88 };
const EYE = new Vector3(0, 0.95, 0);
const PAD = new Vector3(23, 25.6, -385);
/** The sun is behind them to the right, six degrees above the horizon. */
const SUN = new Vector3(sin(52 * RAD) * Math.cos(6 * RAD), sin(6 * RAD), -Math.cos(52 * RAD) * Math.cos(6 * RAD));
const HAZE_COLOUR = new Color(0.42, 0.30, 0.31);
/** What stays in view while nothing happens, in degrees above and below the horizon. */
const REST = { top: 18.4, bottom: -20.2 };

/** What somebody does only to be friendly, or to show the way. It never keeps a scene waiting. */
const SMALL_TALK = ['look', 'wave', 'hello'];

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);

async function picture(url: string, soft = true): Promise<Texture> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${response.status} for ${url}`);
  const texture = new Texture(await createImageBitmap(await response.blob(), { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }));
  texture.minFilter = soft ? LinearMipmapLinearFilter : LinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = soft;
  texture.wrapS = texture.wrapT = ClampToEdgeWrapping;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}

/** All the light there is, from every side. It was written down as a picture, with the sun as bright as it really is. */
function lightOf(renderer: WebGLRenderer, around: Texture): WebGLRenderTarget {
  const { width, height } = around.image as ImageBitmap;
  const open = new WebGLRenderTarget(width, height, { type: HalfFloatType, depthBuffer: false });
  open.texture.mapping = EquirectangularReflectionMapping;
  const reader = sheetOf('uniform sampler2D uFrom; varying vec2 vUv; void main() { gl_FragColor = vec4((exp2(texture2D(uFrom, vUv).rgb * 11.6444) - 1.0) / 16.0, 1.0); }', { uFrom: { value: around } });
  const before = renderer.getRenderTarget();
  renderer.setRenderTarget(open);
  reader.draw(renderer);
  renderer.setRenderTarget(before);
  const maker = new PMREMGenerator(renderer);
  const light = maker.fromEquirectangular(open.texture);
  maker.dispose();
  open.dispose();
  around.dispose();
  reader.material.dispose();
  return light;
}

/** Looks up what was drawn in the direction of every point of the screen. The camera only ever turns, so it is exactly right from wherever it looks. */
const VIEW = /* glsl */ `
  ${UNLOG}
  uniform sampler2D uPlate, uFirePlate, uHighPlate, uSkyPlate, uMirror; uniform float uWet, uTime; uniform mat4 uUnproject, uTurn; uniform float uFire, uHigh; uniform vec4 uFrame, uSkyFrame; varying vec2 vUv;
  vec2 lonlat() {
    vec4 far = uUnproject * vec4(vUv * 2.0 - 1.0, 1.0, 1.0);
    vec3 way = normalize((uTurn * vec4(far.xyz / far.w, 0.0)).xyz);
    return vec2(atan(way.x, -way.z), asin(clamp(way.y, -1.0, 1.0)));
  }
  vec2 inside(vec2 at, vec4 frame) { return (at - frame.xy) / (frame.zw - frame.xy); }
  /** Water that stands on the ground shows whatever is alive as well: that was drawn from below, by a camera on the other side of the mirror. */
  vec3 mirrored(vec3 light, float pool, vec2 at) {
    if (uWet * pool < 0.01 || at.y > 0.0) return light;
    float d = 0.95 / tan(-at.y);
    vec2 ripple = vec2(sin(d * 31.0 + uTime * 1.7) + sin(d * 53.0 - uTime * 2.3 + at.x * 60.0), sin(d * 23.0 - uTime * 1.3 + at.x * 40.0)) * vec2(0.00016, 0.0006);
    vec4 seen = texture2D(uMirror, vec2(vUv.x, 1.0 - vUv.y) + ripple);
    float shine = 0.03 + 0.97 * pow(1.0 - sin(-at.y), 5.0);
    return light * (1.0 - min(seen.a, 1.0) * pool) + seen.rgb * pool * shine;
  }
`;

interface Files {
  readonly plate: Texture;
  readonly fire: Texture;
  readonly high: Texture;
  readonly sky: Texture;
  readonly around: Texture;
  readonly smokeA: Texture;
  readonly smokeB: Texture;
  readonly pip: GLTF;
  readonly bot: GLTF;
  readonly rocket: GLTF;
}

/** The first page of the space book: an astronaut, her robot, and a rocket that really takes off. */
export class Launch implements Shot {
  private readonly dark: Darkroom;
  private readonly camera = new PerspectiveCamera(38, 1, 0.1, 60);
  private readonly farther = new PerspectiveCamera(38, 1, 30, 6000);
  private readonly near = new Scene();
  private readonly far = new Scene();
  private readonly back: Sheet;
  private readonly front: Sheet;
  private readonly pip: Pip;
  private readonly bot: Bot;
  private readonly rocket: Rocket;
  private readonly smoke: Smoke;
  private readonly light: WebGLRenderTarget;
  private readonly mirror = new WebGLRenderTarget(8, 8, { type: HalfFloatType, samples: 4 });
  private readonly below = [new PerspectiveCamera(), new PerspectiveCamera()] as const;
  /** Things that only darken the ground, and are not there as far as a mirror is concerned. */
  private readonly shades: Mesh[] = [];
  private readonly sun = new DirectionalLight('#ffffff', 17);
  private readonly blaze = new DirectionalLight('#ffffff', 0);
  private readonly farSun = new DirectionalLight('#ffffff', 17);
  private readonly bounce = new AmbientLight('#ff8a3a', 0);
  /** The lamps round the pad shine on the rocket for as long as it stands there. */
  private readonly floods = [new DirectionalLight('#fff7ee', 3.4), new DirectionalLight('#fff3e2', 5)] as const;
  private readonly contacts: { readonly mesh: Mesh<BufferGeometry, ShaderMaterial>; readonly where: () => { readonly at: Vector3; readonly yaw: number; readonly up: number } }[] = [];
  private readonly firelight = new Color();
  private scripts: { readonly id: string; readonly script: Script }[] = [];
  private view = { yaw: still(0) as Spring, pitch: still(2.1) as Spring, fov: still(38.8) as Spring, soft: still(0) as Spring };
  private aim: { yaw: number; pitch: number; fov: number; eager: number; soft?: number } | null = null;
  private shake = 0;
  private flash = 0;
  private time = 0;
  private shape = { wide: 1, high: 1 };
  private rest = { yaw: 0, pitch: 2.1, fov: 38.8 };
  private isPortrait = false;
  calm = false;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Launch> {
    const [plate, fire, high, sky, around, smokeA, smokeB, pip, bot, rocket] = await Promise.all([
      picture(at('plate.webp')), picture(at('fire.webp')), picture(at('high.webp')), picture(at('sky.webp')), picture(at('around.webp'), false),
      picture(at('smoke-a.webp')), picture(at('smoke-b.webp')), loader.loadAsync(at('pip.glb')), loader.loadAsync(at('bot.glb')), loader.loadAsync(at('rocket.glb')),
    ]);
    const launch = new Launch(renderer, { plate, fire, high, sky, around, smokeA, smokeB, pip, bot, rocket }, sounds);
    await launch.warmUp([plate, fire, high, sky, smokeA, smokeB]);
    return launch;
  }

  /** Hands everything to the graphics chip a little at a time, while the book is still opening. */
  private async warmUp(pictures: readonly Texture[]): Promise<void> {
    const { renderer } = this;
    const breathe = (): Promise<void> => new Promise((go) => setTimeout(go, 12));
    for (const picture of pictures) { renderer.initTexture(picture); await breathe(); }
    for (const scene of [this.near, this.far]) {
      const all = new Set<Texture>();
      scene.traverse((o) => { if (o instanceof Mesh) for (const value of Object.values(o.material as object)) if (value instanceof Texture) all.add(value); });
      for (const texture of all) { if (texture.image) renderer.initTexture(texture); await breathe(); }
    }
    // It learns how to draw things for the film as it is, not for the screen.
    const tone = renderer.toneMapping;
    renderer.toneMapping = NoToneMapping;
    renderer.setRenderTarget(this.dark.film);
    const ready = [renderer.compileAsync(this.near, this.camera), renderer.compileAsync(this.far, this.farther)];
    renderer.setRenderTarget(null);
    renderer.toneMapping = tone;
    await Promise.all(ready);
  }

  private constructor(private readonly renderer: WebGLRenderer, files: Files, private readonly sounds: Sounds) {
    this.dark = new Darkroom(renderer);
    this.light = lightOf(renderer, files.around);
    const [haze, distance] = [{ value: HAZE_COLOUR }, { value: 2600 }];
    const frame = ({ left, right, bottom, top }: typeof PLATE): Vector2[] => [new Vector2(left * RAD, bottom * RAD), new Vector2(right * RAD, top * RAD)];
    const four = (f: typeof PLATE): number[] => frame(f).flatMap((v) => [v.x, v.y]);
    const uniforms = {
      uPlate: { value: files.plate }, uFirePlate: { value: files.fire }, uHighPlate: { value: files.high }, uSkyPlate: { value: files.sky }, uUnproject: { value: new Matrix4() }, uTurn: { value: new Matrix4() },
      uFire: { value: 0 }, uHigh: { value: 0 }, uFrame: { value: four(PLATE) }, uSkyFrame: { value: four(SKY) }, uMirror: { value: this.mirror.texture }, uWet: { value: 0 }, uTime: { value: 0 },
    };
    this.back = sheetOf(/* glsl */ `
      ${VIEW}
      void main() {
        vec2 at = lonlat(), uv = inside(at, uFrame), high = inside(at, uSkyFrame);
        vec3 sky = unlogged(texture2D(uSkyPlate, high).rgb);
        vec3 light = unlogged(texture2D(uPlate, uv).rgb) + unlogged(texture2D(uFirePlate, uv).rgb) * uFire + unlogged(texture2D(uHighPlate, uv).rgb) * uHigh;
        light = mix(light, sky, smoothstep(0.985, 0.999, uv.y));
        gl_FragColor = vec4(light, 1.0);
      }`, uniforms);
    this.front = sheetOf(/* glsl */ `
      ${VIEW}
      void main() {
        vec2 at = lonlat(), uv = inside(at, uFrame);
        vec4 plate = texture2D(uPlate, uv), fire = texture2D(uFirePlate, uv);
        if (uv.y > 0.6 || plate.a < 0.01) discard;
        vec3 light = unlogged(plate.rgb) + unlogged(fire.rgb) * uFire + unlogged(texture2D(uHighPlate, uv).rgb) * uHigh;
        gl_FragColor = vec4(mirrored(light, fire.a, at), plate.a);
      }`, uniforms, 'over');

    // The rocket and its smoke, a long way off.
    this.far.environment = this.light.texture;
    this.farSun.color.setRGB(1, 0.5, 0.2);
    this.farSun.position.copy(SUN).multiplyScalar(1000);
    this.floods[0].position.set(-0.55, 0.16, 1);
    this.floods[1].position.set(1, 0.1, 0.55);
    this.far.add(this.farSun, this.farSun.target, ...this.floods.flatMap((l) => [l, l.target]));
    this.rocket = new Rocket(files.rocket, PAD, 66 * RAD, haze, distance);
    this.far.add(this.rocket.root);
    this.smoke = new Smoke(files.smokeA, files.smokeB, { sun: SUN, sunlight: new Color(17, 9.2, 4.6).multiplyScalar(0.34), sky: new Color(0.60, 0.56, 0.80), ground: new Color(0.42, 0.32, 0.34), fire: this.rocket.fire, firelight: this.firelight }, haze, distance);
    this.smoke.floor = 0;
    this.far.add(this.smoke.mesh);
    this.rocket.root.traverse((o) => (o.renderOrder = o instanceof Mesh && o.material instanceof ShaderMaterial ? 1 : 0));
    this.smoke.mesh.renderOrder = 2;

    // Pip and her robot, right in front of us.
    this.near.environment = this.light.texture;
    this.sun.color.setRGB(1, 0.5, 0.2);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.setScalar(fileSize() === 'small' ? 1024 : 2048);
    this.sun.shadow.radius = 3;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.012;
    this.sun.target.position.set(0, 0.6, -4.2);
    this.sun.position.copy(SUN).multiplyScalar(9).add(this.sun.target.position);
    Object.assign(this.sun.shadow.camera, { left: -4.2, right: 4.2, bottom: -1.6, top: 1.9, near: 1, far: 26 });
    this.blaze.color.setRGB(1, 0.5, 0.17);
    this.near.add(this.sun, this.sun.target, this.blaze, this.blaze.target, this.bounce);
    this.pip = new Pip(files.pip);
    this.pip.measure();
    this.camera.layers.enable(CLOSE);
    this.bot = new Bot(files.bot);
    this.near.add(this.pip.root, this.bot.root);
    // Light from the sky does not reach the ground right under them, and the sun does not reach where they stand in its way.
    const shade = new Mesh(new PlaneGeometry(40, 16), new ShadowMaterial({ color: new Color(0.085, 0.095, 0.15), opacity: 0.55, depthWrite: false }));
    shade.rotation.x = -PI / 2;
    shade.position.set(0, 0.002, -4);
    shade.receiveShadow = true;
    shade.renderOrder = -2;
    this.near.add(shade);
    this.shades.push(shade);
    this.touch(() => this.pip.foot('L'), 0.17, 0.24);
    this.touch(() => this.pip.foot('R'), 0.17, 0.24);
    this.touch(() => ({ at: this.bot.place, yaw: 0, up: 0 }), 0.2, 0.24);
    this.place();
  }

  /** The dark line where something touches the ground. */
  private touch(where: () => { readonly at: Vector3; readonly yaw: number; readonly up: number }, wide: number, long: number): void {
    const mesh = new Mesh<BufferGeometry, ShaderMaterial>(new PlaneGeometry(wide * 3.4, long * 3.4), new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, uniforms: { uSolid: { value: 1 } },
      vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy / vec2(' + (wide * 1.7).toFixed(3) + ', ' + (long * 1.7).toFixed(3) + '); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float uSolid; varying vec2 vAt; void main() { float d = length(vAt); gl_FragColor = vec4(0.02, 0.018, 0.03, uSolid * (0.62 * exp(-d * d * 9.0) + 0.32 * exp(-d * d * 3.0)) * smoothstep(1.0, 0.7, d)); }',
    }));
    mesh.rotation.order = 'YXZ';
    mesh.rotation.x = -PI / 2;
    mesh.renderOrder = -1;
    this.contacts.push({ mesh, where });
    this.shades.push(mesh);
    this.near.add(mesh);
  }

  /** Where they stand depends on how wide the picture is. */
  private place(): void {
    const { isPortrait } = this;
    if (isPortrait) { this.pip.stand(-0.6, -4.25, 0.12); this.bot.stand(0.57, -3.95, -0.24); }
    else { this.pip.stand(-0.98, -3.72, 0.22); this.bot.stand(1.2, -3.6, -0.36); }
  }

  get isBusy(): boolean {
    return this.scripts.length > 0;
  }

  resize(width: number, height: number): void {
    this.shape = { wide: width, high: height };
    const shape = width / height;
    const portrait = shape < 0.95;
    if (portrait !== this.isPortrait) { this.isPortrait = portrait; if (!this.isBusy) this.place(); }
    // Everybody has to be in it: at least so many degrees across, and at least so many up and down.
    const across = portrait ? 28.5 : 47;
    const upright = 2 * atan(tan((across / 2) * RAD) / shape) / RAD;
    const fov = max(portrait ? 36 : REST.top - REST.bottom, upright);
    const middle = (REST.top + REST.bottom) / 2;
    this.rest = { yaw: 0.8, pitch: middle + (portrait ? -3.5 - (fov - 38) * 0.06 : (fov - 38.8) * 0.1), fov };
    this.view = { yaw: still(this.rest.yaw), pitch: still(this.rest.pitch), fov: still(fov), soft: still(0) };
    this.dark.resize();
    this.mirror.setSize(Math.ceil(this.dark.film.width / 2), Math.ceil(this.dark.film.height / 2));
  }

  // --- scenes -----------------------------------------------------------------------------------------

  tap(id: string): boolean {
    if (this.scripts.some((s) => s.id === id || s.id === 'rocket')) return false;
    const script = id === 'pip' ? this.pipDoes() : id === 'robot' ? this.botDoes() : id === 'rocket' ? this.lift() : null;
    if (!script || (id === 'rocket' && (this.scripts.some((s) => !SMALL_TALK.includes(s.id)) || this.rocket.clock >= 0))) return false;
    // Whoever was only looking at something, or saying hello, stops doing so. Or it would go on underneath, and turn their heads away.
    this.scripts = this.scripts.filter((s) => s.id !== 'look' && s.id !== 'wave');
    if (this.pip.isActing) this.pip.stop();
    this.scripts.push({ id, script });
    return true;
  }

  beckon(id: string): void {
    if (this.isBusy) return;
    if (id === 'robot') this.scripts.push({ id: 'hello', script: this.bot.wave('L', 1.2) });
    else if (id === 'pip') this.scripts.push({ id: 'wave', script: this.pip.act('wave', 1) });
    // When it is the rocket's turn, they both look round at it.
    else this.scripts.push({ id: 'look', script: this.lookRound() });
  }

  private *lookRound(): Script {
    const at = PAD.clone().setY(PAD.y + 45);
    this.pip.watch(at);
    yield* wait(0.5);
    this.bot.watch(at);
    yield* wait(1.9);
    this.settle();
  }

  look(at: readonly [number, number] | null): void {
    if (this.isBusy) return;
    if (!at) {
      this.settle();
      return;
    }
    const way = new Vector3(at[0], at[1], 0.5).unproject(this.camera).sub(EYE).normalize();
    // Something on the ground is where the ground is, and something in the sky is far away.
    const far = way.y < -0.02 ? Math.min(60, EYE.y / -way.y) : 60;
    const there = EYE.clone().addScaledVector(way, far);
    this.scripts.push({ id: 'look', script: (function* (shot: Launch): Script { shot.pip.watch(there); yield* wait(0.15); shot.bot.watch(there); yield* wait(1.6); shot.settle(); })(this) });
  }

  private *pipDoes(): Script {
    const { pip, bot } = this;
    bot.watch(new Vector3(this.pip.root.position.x, 1.5, this.pip.root.position.z));
    const { x, z } = pip.root.position;
    // Close enough to see her eyes. What is behind her goes out of focus.
    const closer = (from: number, to: number, soft: number, eager = 1.7): void => { const far = Math.hypot(x, z); const [a, b] = [atan((from - EYE.y) / far) / RAD, atan((to - EYE.y) / far) / RAD]; const across = 2 * atan(tan(9.6 * RAD) * (this.shape.high / this.shape.wide)) / RAD; this.aim = { yaw: atan2(x, -z) / RAD + (this.isPortrait ? 0 : 1.6), pitch: (a + b) / 2, fov: max(b - a, across), eager, soft }; };
    if (pip.helmetIsOn) {
      closer(0.98, 1.92, 0.0075);
      pip.watch(EYE);
      yield* wait(0.35);
    } else {
      closer(1.02, 1.80, 0.0095);
      const smiles = after(1.55, () => closer(1.20, 1.80, 0.013, 1.9));
      yield* all(smiles, pip.putOn({ camera: EYE, rise: () => closer(0.96, 2.16, 0.0065, 2.3), click: () => { this.sounds('helmet', { volume: 0.7 }); closer(0.98, 1.92, 0.0075); } }));
    }
    yield* all(pip.thumbsUp(), after(0.4, () => bot.blink()));
    this.aim = null;
    yield* wait(0.3);
    this.settle();
  }

  private *botDoes(): Script {
    const { bot, pip } = this;
    const { x, z } = bot.place.clone();
    bot.blink();
    bot.watch(EYE);
    this.sounds('robot', { volume: 0.8 });
    yield* wait(0.35);
    const follow = (function* (): Script { for (;;) { pip.watch(bot.place.clone().setY(0.8)); yield; } })();
    // Off, out to the front, round behind Pip, and back. It leans into every bend.
    const p = pip.root.position;
    const way = this.isPortrait
      ? [[x - 0.35, z + 0.6], [p.x + 0.25, p.z + 1.0], [p.x - 0.55, p.z + 0.5], [p.x - 0.35, p.z - 1.05], [p.x + 0.65, p.z - 1.15], [x + 0.15, z - 0.75]]
      : [[x - 0.8, z + 0.55], [p.x + 0.35, p.z + 0.85], [p.x - 0.8, p.z + 0.4], [p.x - 0.75, p.z - 1.1], [p.x + 0.9, p.z - 1.5], [x - 0.1, z - 1.1], [x + 0.55, z - 0.25]];
    bot.watch(new Vector3(0, 1, -2));
    this.sounds('whirr', { volume: 0.5, delay: 0.1 });
    const drive = bot.drive([...way.map(([a, b]) => new Vector3(a, 0, b)), new Vector3(x, 0, z)], 2.5);
    for (let dt = 0; !drive.next(dt).done; dt = yield) follow.next(dt);
    yield* all(bot.face(-0.34, 0.8), after(0.1, () => { bot.watch(EYE); pip.watch(EYE); }));
    yield* bot.wave('L', 1.7);
    this.settle();
  }

  /** Lift-off. */
  private *lift(): Script {
    const { pip, bot, rocket, rest } = this;
    const at = (h: number): Vector3 => rocket.root.position.clone().setY(rocket.root.position.y + h);
    const bearing = atan2(PAD.x, -PAD.z) / RAD;
    this.sounds('alarm', { volume: 0.35, length: 1.6 });
    bot.watch(at(40));
    pip.watch(at(40));
    pip.show({ smile: 0.4, brows: 0.8, wide: 0.4 });
    this.aim = { yaw: bearing - 3.2, pitch: 7.6, fov: rest.fov * 0.72, eager: 1.25 };
    const turn = all(pip.turnTo(PI - 0.32, 5, 0.36), bot.face(PI + 0.2, 1.2));
    yield* all(turn, after(0.45, () => { rocket.light(); this.sounds('liftoff', { volume: 1 }); }));
    // Until the boosters light, there is only thunder. Then it goes, all at once.
    while (!rocket.isAway) yield;
    this.flash = this.calm ? 0 : 0.16;
    for (let t = 0; rocket.height < 590 && t < 11.2; ) {
      const dt: number = yield;
      t += dt;
      const { x, y, z } = rocket.heart;
      const up = atan2(y - EYE.y, Math.hypot(x, z)) / RAD;
      const across = atan2(x, -z) / RAD;
      // The camera lets it get ahead a little, like somebody who cannot believe their eyes.
      const high = smoothstep(20, 260, rocket.height);
      this.aim = { yaw: bearing - 3.2 * (1 - high) + (across - bearing) * 0.95, pitch: max(7.6, up - 0.5 - 2.6 * high), fov: rest.fov * (0.72 - 0.10 * smoothstep(0, 60, rocket.height) - 0.16 * smoothstep(200, 700, rocket.height)), eager: 3 };
      pip.watch(rocket.heart);
      bot.watch(rocket.heart);
    }
    // Back down to earth, where the smoke is still rolling.
    this.aim = { ...rest, eager: 1.15 };
    yield* wait(0.9);
    // By now it is far away. The next one waits in the smoke, and comes out as that drifts off.
    rocket.reset();
    pip.show({ smile: 1.4, brows: 0.6, wide: 0.1, jaw: 0.14 });
    yield* all(pip.turnTo(0.2, 5, 0.36), after(0.3, () => pip.watch(EYE)), after(0.2, () => bot.watch(EYE)), bot.face(-0.34, 1.2), after(0.5, bot.cheer(1.9)), after(0.85, pip.act('cheer', 1.12)));
    this.aim = null;
    this.settle();
  }

  private settle(): void {
    this.pip.watch(EYE);
    this.pip.show({ smile: 0.5, brows: 0, wide: 0, jaw: 0 });
    this.bot.watch(EYE);
  }

  // --- every picture ----------------------------------------------------------------------------------

  update(dt: number, time: number): void {
    this.time = time;
    this.scripts = this.scripts.filter(({ script }) => !script.next(dt).done);
    const { rocket, smoke, pip, bot } = this;
    rocket.update(dt, time, smoke, this.farther);
    smoke.update(dt, this.farther);
    pip.update(dt, time);
    bot.update(dt, time);
    for (const { mesh, where } of this.contacts) {
      const { at, yaw, up } = where();
      mesh.position.set(at.x, 0.004, at.z);
      mesh.rotation.y = yaw;
      (mesh.material.uniforms.uSolid as { value: number }).value = exp(-up * 14);
    }
    // Fire flickers, and so does everything it shines on.
    const flicker = 0.93 + 0.05 * sin(time * 47) + 0.04 * sin(time * 71 + 1) + 0.03 * sin(time * 113);
    const blaze = rocket.blaze * flicker;
    const { height } = rocket;
    const [low, high] = [blaze * exp(-height / 95), blaze * (1 - exp(-height / 95)) / (1 + (height / 420) ** 2)];
    (this.back.material.uniforms.uFire as { value: number }).value = low;
    (this.back.material.uniforms.uHigh as { value: number }).value = high;
    this.firelight.setRGB(1, 0.5, 0.17).multiplyScalar(blaze * 20);
    this.blaze.position.copy(rocket.fire);
    this.blaze.target.position.set(0, 1, -4.5);
    this.blaze.intensity = 26 * (low + high * 1.1);
    this.floods[0].intensity = 3.4 * exp(-height / 60);
    this.floods[1].intensity = 5 * exp(-height / 60);
    this.bounce.intensity = 1.1 * (low + high * 0.6);
    this.shake = ease(this.shake, blaze * (0.4 + 0.6 * exp(-height / 300)), 4, dt);
    this.flash = ease(this.flash, 0, 1.6, dt);
    this.aimCamera(dt, time);
  }

  private aimCamera(dt: number, time: number): void {
    // Readers who asked for less movement watch from where they are, except that they would miss the rocket.
    const aim = this.calm && !this.rocket.isAway ? null : this.aim;
    const goal: NonNullable<typeof this.aim> = aim ?? { ...this.rest, eager: 0.8 };
    const { view } = this;
    view.yaw = pull(view.yaw, goal.yaw, goal.eager * 1.7, 0.95, dt);
    view.pitch = pull(view.pitch, goal.pitch, goal.eager * 1.7, 0.95, dt);
    view.fov = pull(view.fov, goal.fov, goal.eager * 1.5, 1, dt);
    view.soft = pull(view.soft, goal.soft ?? 0, goal.eager * 1.5, 1, dt);
    // Held by hand, and shaken by thunder.
    const alive = this.calm ? 0 : 1;
    const sway = [(sin(time * 0.61) * 0.10 + sin(time * 1.37 + 1) * 0.045) * alive, (sin(time * 0.47 + 2) * 0.08 + sin(time * 1.13) * 0.04) * alive] as const;
    const s = this.shake * (view.fov.at / 38) * alive;
    const rattle = [(sin(time * 61) + sin(time * 47.3 + 2) + sin(time * 83.1)) * 0.075 * s, (sin(time * 57.7 + 1) + sin(time * 71.9) + sin(time * 91.3)) * 0.095 * s] as const;
    for (const camera of [this.camera, this.farther]) {
      camera.position.copy(EYE);
      camera.rotation.set((view.pitch.at + sway[1] + rattle[1]) * RAD, -(view.yaw.at + sway[0] + rattle[0]) * RAD, 0, 'YXZ');
      camera.fov = view.fov.at;
      camera.aspect = this.shape.wide / this.shape.high;
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
    }
    const { uniforms } = this.back.material;
    (uniforms.uUnproject as { value: Matrix4 }).value.copy(this.camera.projectionMatrixInverse);
    (uniforms.uTurn as { value: Matrix4 }).value.extractRotation(this.camera.matrixWorld);
  }

  render(solid = 1): void {
    const { renderer, dark } = this;
    const [tone, auto, shadows, kind] = [renderer.toneMapping, renderer.autoClear, renderer.shadowMap.autoUpdate, renderer.shadowMap.type];
    renderer.toneMapping = NoToneMapping;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = true;
    renderer.shadowMap.type = PCFShadowMap;
    renderer.autoClear = false;
    this.reflect();
    renderer.setRenderTarget(dark.film);
    renderer.clear();
    this.back.draw(renderer);
    renderer.render(this.far, this.farther);
    this.front.draw(renderer);
    dark.soften(this.view.soft.at);
    renderer.setRenderTarget(dark.film);
    renderer.clearDepth();
    renderer.render(this.near, this.camera);
    dark.develop(this.time, solid, this.flash);
    [renderer.toneMapping, renderer.autoClear, renderer.shadowMap.autoUpdate, renderer.shadowMap.type] = [tone, auto, shadows, kind];
  }

  /** Looks at everybody from under the ground, for the water that lies on it. */
  private reflect(): void {
    const { renderer, mirror, below, shades, view } = this;
    (this.front.material.uniforms.uTime as { value: number }).value = this.time % 97;
    // Looking up, there is no ground to see.
    const wet = view.pitch.at < 24 ? 1 : 0;
    (this.front.material.uniforms.uWet as { value: number }).value = wet;
    if (!wet) return;
    [this.farther, this.camera].forEach((camera, i) => {
      const other = below[i] as PerspectiveCamera;
      other.copy(camera, false);
      other.layers.set(0);
      other.position.y = -camera.position.y;
      other.rotation.set(-camera.rotation.x, camera.rotation.y, 0, 'YXZ');
      other.updateMatrixWorld();
    });
    renderer.setRenderTarget(mirror);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(this.far, below[0]);
    renderer.clearDepth();
    for (const shade of shades) shade.visible = false;
    renderer.render(this.near, below[1]);
    // The shadows are the same from above.
    renderer.shadowMap.autoUpdate = false;
    for (const shade of shades) shade.visible = true;
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const box = (id: string, low: Vector3, tall: number, wide: number, camera: PerspectiveCamera): PickTarget => {
      const [a, b] = [low.clone().project(camera), low.clone().setY(low.y + tall).project(camera)];
      const [x, top, bottom] = [((a.x + 1) / 2) * width, ((1 - b.y) / 2) * height, ((1 - a.y) / 2) * height];
      const half = ((bottom - top) * wide) / tall / 2;
      return { id, bounds: { left: x - half, right: x + half, top, bottom }, depth: low.distanceTo(EYE), isSolid: () => true };
    };
    const out = [box('pip', this.pip.root.position.clone(), this.pip.tall, 0.72, this.camera), box('robot', this.bot.place.clone(), this.bot.tall, 0.9, this.camera)];
    if (this.rocket.clock < 0) out.push(box('rocket', PAD.clone(), this.rocket.tall, 34, this.farther));
    return out;
  }

  dispose(): void {
    this.dark.dispose();
    this.light.dispose();
    this.mirror.dispose();
    for (const scene of [this.near, this.far]) scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      (o.geometry as BufferGeometry).dispose();
      for (const material of [o.material].flat()) { for (const value of Object.values(material as object)) if (value instanceof Texture) value.dispose(); (material as ShaderMaterial).dispose(); }
    });
  }
}
