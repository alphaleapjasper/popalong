import { BufferGeometry, HalfFloatType, Mesh, NoToneMapping, PCFShadowMap, PerspectiveCamera, PlaneGeometry, Scene, ShaderMaterial, Texture, Plane, Vector3, Vector4, WebGLRenderTarget, type DirectionalLight, type WebGLRenderer } from 'three';
import { fileSize } from '../data/files';
import type { PickTarget } from '../core/pick';
import { wait, type Script } from '../core/script';
import { ease, pull, still, type Spring } from '../core/spring';
import { Darkroom } from './Darkroom';
import { CLOSE } from './Pip';
import { room, type Plate } from './Plate';
import type { Shot, Sounds } from './Shot';

const { atan, atan2, exp, max, min, PI, sin, tan } = Math;
export const RAD = PI / 180;

/** What somebody does only to be friendly, or to show the way. It never keeps a scene waiting. */
const SMALL_TALK = ['look', 'wave', 'hello'];

/** Where the camera looks, in degrees, and how eagerly it goes there. `soft` is how far everything behind the one it looks at is out of focus. */
export interface Aim {
  readonly yaw: number;
  readonly pitch: number;
  readonly fov: number;
  readonly eager: number;
  readonly soft?: number;
}

/** What stays in view while nothing happens. */
export interface Rest {
  /** One number, or two: for a wide screen, and for an upright one. */
  readonly yaw: number | readonly [number, number];
  /** Degrees above and below the horizon. */
  readonly top: number;
  readonly bottom: number;
  /** At least so many degrees from left to right: on a wide screen, and on an upright one. */
  readonly across: readonly [number, number];
  /** An upright screen shows more above and below than anybody needs. So many degrees it looks further up. */
  readonly lift?: number;
  /** It never looks past the upper or lower end of its picture, however tall the screen is. */
  readonly whole?: boolean;
}

interface Contact {
  readonly at: Vector3;
  readonly yaw: number;
  /** How high above the ground it is. */
  readonly up: number;
  /** Where the ground itself is, if that is not at zero. */
  readonly ground?: number;
}

/** What every page made at the new standard has in common: a camera held by hand, people who mind their own business, and the way a picture is put together. */
export abstract class Film implements Shot {
  protected readonly dark: Darkroom;
  protected readonly camera = new PerspectiveCamera(38, 1, 0.1, 60);
  protected readonly farther = new PerspectiveCamera(38, 1, 30, 6000);
  /** Whoever is right in front of us, and whatever is a long way off. */
  protected readonly near = new Scene();
  protected readonly far = new Scene();
  protected plate: Plate | null = null;
  protected readonly mirror = new WebGLRenderTarget(8, 8, { type: HalfFloatType, samples: 4 });
  private readonly below = [new PerspectiveCamera(), new PerspectiveCamera()] as const;
  /** Whether anything on the ground shows a reflection. Where it is dry, nobody has to be drawn twice. */
  protected hasWater = true;
  /** How high the water stands. The ground is at 0. */
  protected level = 0;
  /** How many pictures there were since the last change of its shape, and whether the shadows are made again for this one. */
  private drawn = 0;
  private isFresh = true;
  /** Whether somebody with a shadow is not in the mirror, because nobody would see them there (see `CLOSE`). */
  protected isPicky = false;
  /** Things that only darken the ground, and are not there as far as a mirror is concerned. */
  protected readonly shades: Mesh[] = [];
  private readonly contacts: { readonly mesh: Mesh<BufferGeometry, ShaderMaterial>; readonly where: () => Contact }[] = [];
  private readonly throwaway: { dispose(): void }[] = [];
  private scripts: { readonly id: string; readonly script: Script }[] = [];
  protected view = { yaw: still(0) as Spring, pitch: still(2.1) as Spring, fov: still(38.8) as Spring, soft: still(0) as Spring };
  protected aim: Aim | null = null;
  protected rest = { yaw: 0, pitch: 2.1, fov: 38.8 };
  protected shake = 0;
  protected flash = 0;
  protected time = 0;
  protected shape = { wide: 1, high: 1 };
  protected isPortrait = false;
  calm = false;

  protected constructor(protected readonly renderer: WebGLRenderer, protected readonly sounds: Sounds, protected readonly eye: Vector3, private readonly quiet: Rest, look?: { exposure?: number; contrast?: number }) {
    this.dark = new Darkroom(renderer, look);
    this.camera.layers.enable(CLOSE);
  }

  // --- what a page has to say for itself ----------------------------------------------------------------

  /** What somebody does when they are tapped. */
  protected abstract does(id: string): Script | null;
  /** What somebody does to be noticed. */
  protected abstract greets(id: string): { readonly id: 'look' | 'wave' | 'hello'; readonly script: Script } | null;
  /** Everybody looks at a place. */
  protected abstract watch(at: Vector3): void;
  /** Everybody goes back to looking at the reader. */
  protected abstract settle(): void;
  /** Everything that moves by itself. */
  protected abstract live(dt: number, time: number): void;
  /** Puts everybody where they belong. That depends on how wide the picture is. */
  protected abstract place(): void;
  abstract targets(width: number, height: number): readonly PickTarget[];
  protected canStart(_id: string): boolean {
    return true;
  }
  /** Whether this scene has the page to itself. */
  protected isSolo(_id: string): boolean {
    return false;
  }
  /** Whoever was in the middle of small talk breaks it off. */
  protected hush(): void {}

  // --- getting ready --------------------------------------------------------------------------------------

  /** Hands everything to the graphics chip a little at a time, while the book is still opening. */
  protected async warmUp(pictures: readonly Texture[]): Promise<void> {
    const { renderer } = this;
    const breathe = (): Promise<void> => new Promise((go) => setTimeout(go, 12));
    for (const picture of pictures) { renderer.initTexture(picture); await breathe(); }
    for (const scene of [this.near, this.far]) {
      const all = new Set<Texture>();
      scene.traverse((o) => { if (o instanceof Mesh) for (const material of [o.material].flat()) for (const value of Object.values(material as object)) if (value instanceof Texture) all.add(value); });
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

  /** Something that has to be thrown away with the page. */
  protected keep<T extends { dispose(): void }>(thing: T): T {
    this.throwaway.push(thing);
    return thing;
  }

  /** A lamp whose light people stand in the way of. */
  protected shadowed(light: DirectionalLight, at: Vector3, box: { readonly left: number; readonly right: number; readonly bottom: number; readonly top: number }, sharp = 2048): void {
    light.castShadow = true;
    light.shadow.mapSize.setScalar(fileSize() === 'small' ? sharp / 2 : sharp);
    light.shadow.radius = 3;
    light.shadow.bias = -0.0004;
    light.shadow.normalBias = 0.012;
    light.target.position.copy(at);
    Object.assign(light.shadow.camera, { ...box, near: 1, far: 26 });
  }

  /** The dark line where something touches the ground. */
  protected touch(where: () => Contact, wide: number, long: number, dark = 1): void {
    const mesh = new Mesh<BufferGeometry, ShaderMaterial>(new PlaneGeometry(wide * 3.4, long * 3.4), new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, uniforms: { uSolid: { value: 1 } }, defines: { DARK: dark.toFixed(3) },
      vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy / vec2(' + (wide * 1.7).toFixed(3) + ', ' + (long * 1.7).toFixed(3) + '); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform float uSolid; varying vec2 vAt; void main() { float d = length(vAt); gl_FragColor = vec4(0.02, 0.018, 0.03, DARK * uSolid * (0.62 * exp(-d * d * 9.0) + 0.32 * exp(-d * d * 3.0)) * smoothstep(1.0, 0.7, d)); }',
    }));
    mesh.rotation.order = 'YXZ';
    mesh.rotation.x = -PI / 2;
    mesh.renderOrder = -1;
    this.contacts.push({ mesh, where });
    this.shades.push(mesh);
    this.near.add(mesh);
  }

  get isBusy(): boolean {
    return this.scripts.length > 0;
  }

  resize(width: number, height: number): void {
    this.shape = { wide: width, high: height };
    this.drawn = 0;
    const shape = width / height;
    const portrait = shape < 0.95;
    if (portrait !== this.isPortrait) { this.isPortrait = portrait; if (!this.isBusy) this.place(); }
    // Everybody has to be in it: at least so many degrees across, and at least so many up and down.
    const { quiet } = this;
    const upright = 2 * atan(tan((quiet.across[portrait ? 1 : 0] / 2) * RAD) / shape) / RAD;
    const least = quiet.top - quiet.bottom;
    const { top, bottom } = quiet.whole && this.plate ? this.plate.frame : { top: 180, bottom: -180 };
    const fov = Math.min(max(portrait ? least * 0.933 : least, upright), top - bottom - 1);
    this.rest = { yaw: typeof quiet.yaw === 'number' ? quiet.yaw : quiet.yaw[portrait ? 1 : 0], pitch: (quiet.top + quiet.bottom) / 2 + (portrait ? (quiet.lift ?? 0) - 3.5 - (fov - 38) * 0.06 : (fov - least - 0.2) * 0.1), fov };
    this.rest.pitch = this.inside(this.rest.pitch, fov);
    this.view = { yaw: still(this.rest.yaw), pitch: still(this.rest.pitch), fov: still(fov), soft: still(0) };
    this.dark.resize();
    this.mirror.setSize(Math.ceil(this.dark.film.width / 2), Math.ceil(this.dark.film.height / 2));
  }

  // --- scenes -----------------------------------------------------------------------------------------

  tap(id: string): boolean {
    if (this.scripts.some((s) => s.id === id || this.isSolo(s.id))) return false;
    if (!this.canStart(id) || (this.isSolo(id) && this.scripts.some((s) => !SMALL_TALK.includes(s.id)))) return false;
    const script = this.does(id);
    if (!script) return false;
    // Whoever was only looking at something, or saying hello, stops doing so. Or it would go on underneath, and turn their heads away.
    this.scripts = this.scripts.filter((s) => s.id !== 'look' && s.id !== 'wave');
    this.hush();
    this.scripts.push({ id, script });
    return true;
  }

  beckon(id: string): void {
    if (this.isBusy) return;
    const hello = this.greets(id);
    if (hello) this.scripts.push(hello);
  }

  /** Starts something that nobody tapped for. */
  protected start(id: string, script: Script): void {
    this.scripts.push({ id, script });
  }

  /** Everybody looks round at something, and back again. */
  protected *lookRound(at: Vector3, seconds = 2.2): Script {
    this.watch(at);
    yield* wait(seconds);
    this.settle();
  }

  look(at: readonly [number, number] | null): void {
    if (this.isBusy) return;
    if (!at) {
      this.settle();
      return;
    }
    const way = new Vector3(at[0], at[1], 0.5).unproject(this.camera).sub(this.eye).normalize();
    // Something on the ground is where the ground is, and something in the sky is far away.
    const far = way.y < -0.02 && this.eye.y > 0 ? Math.min(60, this.eye.y / -way.y) : 60;
    this.scripts.push({ id: 'look', script: this.lookRound(this.eye.clone().addScaledVector(way, far), 1.75) });
  }

  /** The camera goes closer to somebody who stands at a place, until what is between two heights fills the picture. */
  protected closer({ x, z }: { readonly x: number; readonly z: number }, from: number, to: number, soft: number, eager = 1.7, across = 19.2): void {
    const [dx, dz] = [x - this.eye.x, z - this.eye.z];
    const far = Math.hypot(dx, dz);
    const [a, b] = [atan((from - this.eye.y) / far) / RAD, atan((to - this.eye.y) / far) / RAD];
    const least = 2 * atan(tan((across / 2) * RAD) * (this.shape.high / this.shape.wide)) / RAD;
    this.aim = { yaw: atan2(dx, -dz) / RAD + (this.isPortrait ? 0 : 1.6), pitch: (a + b) / 2, fov: max(b - a, least), eager, soft };
  }

  // --- every picture ----------------------------------------------------------------------------------

  update(dt: number, time: number): void {
    this.time = time;
    // A scene may start another one. That one has to be there afterwards as well.
    const running = this.scripts;
    this.scripts = [];
    const left = running.filter(({ script }) => !script.next(dt).done);
    this.scripts = [...left, ...this.scripts];
    this.live(dt, time);
    for (const { mesh, where } of this.contacts) {
      const { at, yaw, up, ground = 0 } = where();
      mesh.position.set(at.x, ground + 0.004, at.z);
      mesh.rotation.y = yaw;
      (mesh.material.uniforms.uSolid as { value: number }).value = exp(-up * 14);
    }
    this.flash = ease(this.flash, 0, 1.6, dt);
    this.aimCamera(dt, time);
    this.plate?.see(this.camera, time);
  }

  /** Whether the aim is so important that even readers who asked for less movement have to follow it. */
  protected get mustFollow(): boolean {
    return false;
  }

  /** As far up or down as the picture goes. */
  private inside(pitch: number, fov: number): number {
    if (!this.plate || !this.quiet.whole) return pitch;
    const { top, bottom } = this.plate.frame;
    const [low, high] = [bottom + fov / 2 + 0.5, top - fov / 2 - 0.5];
    return low > high ? (low + high) / 2 : max(low, min(high, pitch));
  }

  protected aimCamera(dt: number, time: number): void {
    // Readers who asked for less movement watch from where they are.
    const aim = this.calm && !this.mustFollow ? null : this.aim;
    const goal: Aim = aim ?? { ...this.rest, eager: 0.8 };
    const { view } = this;
    // It never turns so far that the picture of the place ends. On a very wide screen, that is sooner than on others.
    const [left, right] = this.plate ? room(this.plate.frame, view.pitch.at, max(view.fov.at, goal.fov), this.shape.wide / this.shape.high) : [-1e3, 1e3];
    view.yaw = pull(view.yaw, max(left, min(right, goal.yaw)), goal.eager * 1.7, 0.95, dt);
    view.pitch = pull(view.pitch, this.inside(goal.pitch, view.fov.at), goal.eager * 1.7, 0.95, dt);
    view.fov = pull(view.fov, goal.fov, goal.eager * 1.5, 1, dt);
    view.soft = pull(view.soft, goal.soft ?? 0, goal.eager * 1.5, 1, dt);
    // Held by hand, and shaken by thunder.
    const alive = this.calm ? 0 : 1;
    const sway = [(sin(time * 0.61) * 0.10 + sin(time * 1.37 + 1) * 0.045) * alive, (sin(time * 0.47 + 2) * 0.08 + sin(time * 1.13) * 0.04) * alive] as const;
    const s = this.shake * (view.fov.at / 38) * alive;
    const rattle = [(sin(time * 61) + sin(time * 47.3 + 2) + sin(time * 83.1)) * 0.075 * s, (sin(time * 57.7 + 1) + sin(time * 71.9) + sin(time * 91.3)) * 0.095 * s] as const;
    for (const camera of [this.camera, this.farther]) {
      camera.position.copy(this.eye);
      camera.rotation.set((view.pitch.at + sway[1] + rattle[1]) * RAD, -(view.yaw.at + sway[0] + rattle[0]) * RAD, 0, 'YXZ');
      camera.fov = view.fov.at;
      camera.aspect = this.shape.wide / this.shape.high;
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
    }
  }

  render(solid = 1): void {
    const { renderer, dark } = this;
    const [tone, auto, shadows, kind] = [renderer.toneMapping, renderer.autoClear, renderer.shadowMap.autoUpdate, renderer.shadowMap.type];
    renderer.toneMapping = NoToneMapping;
    renderer.shadowMap.enabled = true;
    // While they only breathe, their shadows hardly move. Every third picture is often enough for those.
    this.isFresh = this.isBusy || this.drawn % 3 === 0;
    this.drawn += 1;
    renderer.shadowMap.autoUpdate = this.isFresh;
    renderer.shadowMap.type = PCFShadowMap;
    renderer.autoClear = false;
    this.reflect();
    renderer.setRenderTarget(dark.film);
    renderer.clear();
    this.paint();
    dark.develop(this.time, solid, this.flash);
    [renderer.toneMapping, renderer.autoClear, renderer.shadowMap.autoUpdate, renderer.shadowMap.type] = [tone, auto, shadows, kind];
  }

  /** From the back to the front. */
  protected paint(): void {
    const { renderer, dark, plate } = this;
    plate?.drawBack(renderer);
    renderer.render(this.far, this.farther);
    plate?.drawFront(renderer);
    dark.soften(this.view.soft.at);
    renderer.setRenderTarget(dark.film);
    renderer.clearDepth();
    renderer.render(this.near, this.camera);
  }

  /** Looks at everybody from under the ground, for the water that lies on it. */
  private reflect(): void {
    const { renderer, mirror, below, shades, view, plate } = this;
    if (!plate) return;
    // Looking up, there is no ground to see.
    const wet = this.hasWater && view.pitch.at < 24;
    plate.isMirroring = wet;
    if (!wet) return;
    [this.farther, this.camera].forEach((camera, i) => {
      const other = below[i] as PerspectiveCamera;
      other.copy(camera, false);
      other.layers.set(0);
      other.position.y = 2 * this.level - camera.position.y;
      other.rotation.set(-camera.rotation.x, camera.rotation.y, 0, 'YXZ');
      other.updateMatrixWorld();
      if (this.level) this.cutAtWater(other);
    });
    // Whoever is not in the mirror still needs a shadow: those are made with the picture itself.
    const apart = this.level !== 0 || this.isPicky;
    if (apart) renderer.shadowMap.autoUpdate = false;
    renderer.setRenderTarget(mirror);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(this.far, below[0]);
    renderer.clearDepth();
    for (const shade of shades) shade.visible = false;
    renderer.render(this.near, below[1]);
    // The shadows are the same from above.
    renderer.shadowMap.autoUpdate = apart && this.isFresh;
    for (const shade of shades) shade.visible = true;
  }

  /** The part of a boat that is under water is not in the mirror. After Eric Lengyel, as three.js does it for its own mirrors. */
  private cutAtWater(camera: PerspectiveCamera): void {
    const surface = new Plane().setFromNormalAndCoplanarPoint(new Vector3(0, 1, 0), new Vector3(0, this.level, 0)).applyMatrix4(camera.matrixWorldInverse);
    const cut = new Vector4(surface.normal.x, surface.normal.y, surface.normal.z, surface.constant);
    const e = camera.projectionMatrix.elements as unknown as number[] & Record<number, number>;
    const at = (i: number): number => e[i] as number;
    const q = new Vector4((Math.sign(cut.x) + at(8)) / at(0), (Math.sign(cut.y) + at(9)) / at(5), -1, (1 + at(10)) / at(14));
    cut.multiplyScalar(2 / cut.dot(q));
    [e[2], e[6], e[10], e[14]] = [cut.x, cut.y, cut.z + 1, cut.w];
  }

  /** Where something of a height is on the screen, for whoever wants to tap it. */
  protected box(id: string, low: Vector3, tall: number, wide: number, camera: PerspectiveCamera = this.camera, width: number = this.shape.wide, height: number = this.shape.high): PickTarget {
    const [a, b] = [low.clone().project(camera), low.clone().setY(low.y + tall).project(camera)];
    const [x, top, bottom] = [((a.x + 1) / 2) * width, ((1 - b.y) / 2) * height, ((1 - a.y) / 2) * height];
    const half = ((bottom - top) * wide) / tall / 2;
    return { id, bounds: { left: x - half, right: x + half, top, bottom }, depth: low.distanceTo(this.eye), isSolid: () => true };
  }

  dispose(): void {
    this.dark.dispose();
    this.mirror.dispose();
    this.plate?.dispose();
    for (const thing of this.throwaway) thing.dispose();
    for (const scene of [this.near, this.far]) scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      (o.geometry as BufferGeometry).dispose();
      for (const material of [o.material].flat()) { for (const value of Object.values(material as object)) if (value instanceof Texture) value.dispose(); (material as ShaderMaterial).dispose(); }
    });
  }
}
