import { graphics } from './graphics';
import {
  AdditiveBlending,
  Color,
  ExtrudeGeometry,
  Group,
  CustomToneMapping,
  DirectionalLight,
  HemisphereLight,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  PMREMGenerator,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  Raycaster,
  Scene,
  ShaderMaterial,
  Shape,
  Vector2,
  Vector3,
  WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { fitView, spreadPoints, zoomView, type BookFormat, type ClearMargins } from '../core/layout';
import { Pace, PLAINEST, type Finery } from '../core/pace';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import type { LightMood } from '../data/types';
import { furThickness, furUniforms } from './Fur';
import { applyGrade } from './grade';
import { Lens } from './Lens';
import { drawing, madeOf, toyMaterial, toyUniforms } from './matter';
import type { Place } from './Place';
import { Sky } from './sky';
import { Strain } from './strain';

const FOV = 28;
const WHITE = new Color('#ffffff');
const MOOD_SPEED = 2.4;
const LAMP_OFFSET = new Vector3(-5.6, 6.6, 4.1);
/** Share of the hairs drawn at each level of finery. */
const FUR: Readonly<Record<Finery, number>> = { 0: 1, 1: 0.75, 2: 0.4, 3: 0 };
/** The sky is photographed again when its light has changed by this much. It is a lot of work, so not for every little change. */
const SKY_STEP = 0.07;
/** Once the light has come to rest, much less is enough. */
const SKY_REST = 0.004;
/** How far the camera swings round to look at the book from another side, in radians. */
const SWING = { side: 0.15, up: 0.055 };
/** Sharpest the picture is drawn, in screen pixels for each CSS pixel, and the most pixels in all, in millions, for each level of finery. */
const SHARPNESS: Readonly<Record<Finery, readonly [most: number, pixels: number]>> = { 0: [2.5, 2.6], 1: [2, 2], 2: [2, 1.4], 3: [2, 1.1] };
/** On a very big screen the picture is drawn smaller and stretched, but never by more than this. */
const LEAST_SHARP = 0.5;
/** The same, for a computer without a graphics chip. */
const BY_HAND = 0.6;

interface MoodColours {
  readonly room: Color;
  readonly sky: Color;
  readonly ground: Color;
  readonly key: Color;
  ambient: number;
  keyPower: number;
}

const toColours = (mood: LightMood): MoodColours => ({
  room: new Color(mood.room),
  sky: new Color(mood.sky),
  ground: new Color(mood.ground),
  key: new Color(mood.key),
  ambient: mood.ambient,
  keyPower: mood.keyPower,
});

/** Whatever is behind the book is drawn after it, so that nothing is painted only to be covered up. */
const BEHIND = { table: 1, cloth: 2, lights: 3 };

/** What is behind the table, far out of focus: a stretch of country under the sky. */
function makeBackcloth(): Mesh<PlaneGeometry, ShaderMaterial> {
  const material = new ShaderMaterial({
    depthWrite: false,
    uniforms: { uRoom: { value: new Color() }, uSky: { value: new Color() }, uLand: { value: new Color() }, uNight: toyUniforms.uNight, uTime: toyUniforms.uTime, uShape: { value: new Vector2(1, 1) }, uEdge: { value: 0.3 } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }',
    fragmentShader: /* glsl */ `
      uniform vec3 uRoom;
      uniform vec3 uSky;
      uniform vec3 uLand;
      uniform float uNight;
      uniform float uTime;
      uniform float uEdge;
      uniform vec2 uShape;
      varying vec2 vAt;
      float soft(vec2 p) {
        vec2 i = floor(p), f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        #define DICE(o) fract(sin(dot(i + o, vec2(127.1, 311.7))) * 43758.5453)
        return mix(mix(DICE(vec2(0.0)), DICE(vec2(1.0, 0.0)), f.x), mix(DICE(vec2(0.0, 1.0)), DICE(vec2(1.0)), f.x), f.y);
      }
      void main() {
        vec2 q = vAt * vec2(uShape.x * 1.6, 1.0);
        float up = (vAt.y - uEdge) / max(1.0 - uEdge, 0.05);
        // Tree tops and hills, so blurred that only their weight is left.
        float ridge = 0.34 + 0.2 * soft(vec2(q.x * 1.7 + 3.0, 1.0)) + 0.1 * soft(vec2(q.x * 4.1, 7.0));
        float cloud = soft(vec2(q.x * 1.3 + uTime * 0.004, q.y * 3.2)) * 0.6 + soft(vec2(q.x * 3.1 - uTime * 0.006, q.y * 6.0)) * 0.4;
        vec3 sky = mix(uRoom * 1.12, uSky, smoothstep(0.25, 1.5, up));
        sky = mix(sky, mix(uRoom, vec3(1.0), 0.4) * 1.1, smoothstep(0.45, 0.85, cloud) * 0.5 * (1.0 - uNight));
        float leafy = soft(q * vec2(5.0, 6.0) + 11.0) * 0.6 + soft(q * vec2(11.0, 13.0)) * 0.4;
        vec3 land = mix(uLand, uRoom, 0.32) * mix(0.42, 1.0, leafy);
        gl_FragColor = vec4(mix(land, sky, smoothstep(-0.16, 0.2, up - ridge)), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const cloth = new Mesh(new PlaneGeometry(2, 2), material);
  cloth.frustumCulled = false;
  cloth.renderOrder = BEHIND.cloth;
  return cloth;
}

/** How far the table reaches behind the middle of the book. */
const TABLE_BACK = 3.15;

/** An old oak table, made of planks that have moved a little over the years. */
function makeTable(): Group {
  const table = new Group();
  const wood = toyMaterial({ grain: 0.44 });
  const [wide, deep, thick] = [34, 1.32, 0.42];
  const tones = ['#7c6248', '#866b4e', '#6f5742', '#82684d', '#765f48'];
  for (let i = 0; i < 9; i += 1) {
    const round = 0.022;
    const side = new Shape();
    side.moveTo(round, 0);
    side.lineTo(deep - 0.012 - round, 0);
    side.quadraticCurveTo(deep - 0.012, 0, deep - 0.012, -round);
    side.lineTo(deep - 0.012, -thick);
    side.lineTo(0, -thick);
    side.lineTo(0, -round);
    side.quadraticCurveTo(0, 0, round, 0);
    const plank = new ExtrudeGeometry(side, { depth: wide, bevelEnabled: false, curveSegments: 4 });
    plank.rotateY(Math.PI / 2);
    // Every plank comes from a different part of the tree, so its place is set before the grain is worked out.
    plank.translate(-wide / 2 + i * 0.37, 0, deep);
    const drop = -0.006 - Math.abs(Math.sin(i * 7.3)) * 0.012;
    plank.translate(0, drop, -TABLE_BACK + i * deep);
    const mesh = new Mesh(madeOf(plank, { colour: tones[i % tones.length] ?? '#8a6443', surface: 'wood', rough: 0.5, along: 'x' }), wood);
    mesh.receiveShadow = true;
    mesh.renderOrder = BEHIND.table;
    table.add(mesh);
  }
  return table;
}

/** Soft round lights, far out of focus, drifting behind the book. */
function makeLights(): Mesh<InstancedBufferGeometry, ShaderMaterial> {
  const count = 22;
  const geometry = new InstancedBufferGeometry();
  const quad = new PlaneGeometry(2, 2);
  geometry.setAttribute('position', quad.getAttribute('position'));
  geometry.setIndex(quad.index);
  geometry.instanceCount = count;
  const spots = Float32Array.from({ length: count * 4 }, (_, i) => {
    const n = Math.floor(i / 4) + 1;
    const spread = (step: number): number => (n * step) % 1;
    return [spread(0.6180339) * 2 - 1, spread(0.7548776) * 2 - 0.9, 0.06 + spread(0.5698402) ** 2 * 0.2, n * 1.7][i % 4] ?? 0;
  });
  geometry.setAttribute('aSpot', new InstancedBufferAttribute(spots, 4));
  const material = new ShaderMaterial({
    // Not marked as see-through, or it would be drawn over the mist and the sparkles.
    depthWrite: false,
    blending: AdditiveBlending,
    uniforms: { uRoom: { value: new Color() }, uNight: toyUniforms.uNight, uTime: toyUniforms.uTime, uSeen: { value: 0 }, uAspect: { value: 1 } },
    vertexShader: /* glsl */ `
      attribute vec4 aSpot;
      uniform float uTime;
      uniform float uAspect;
      varying vec2 vAt;
      varying float vBright;
      void main() {
        vAt = position.xy;
        vec2 at = aSpot.xy + vec2(sin(uTime * 0.11 + aSpot.w), cos(uTime * 0.09 + aSpot.w * 1.3)) * 0.05;
        vBright = 0.55 + 0.45 * sin(uTime * 0.5 + aSpot.w * 2.0);
        gl_Position = vec4(at + position.xy * aSpot.z * (uAspect < 1.0 ? vec2(1.0, uAspect) : vec2(1.0 / uAspect, 1.0)), 1.0, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 uRoom;
      uniform float uNight;
      uniform float uSeen;
      varying vec2 vAt;
      varying float vBright;
      void main() {
        float r = length(vAt);
        float disc = smoothstep(1.0, 0.86, r) * (0.55 + 0.45 * smoothstep(0.4, 0.95, r));
        vec3 light = mix(uRoom + 0.25, uRoom * 1.6 + vec3(0.09, 0.08, 0.05), uNight);
        gl_FragColor = vec4(light * disc * vBright * uSeen * mix(0.13, 0.4, uNight), 1.0);
      }`,
  });
  const lights = new Mesh(geometry, material);
  lights.frustumCulled = false;
  lights.renderOrder = BEHIND.lights;
  return lights;
}

/** The studio: a table, lamps, a camera and its lens. */
export class Stage {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera(FOV, 1, 0.5, 60);
  readonly renderer: WebGLRenderer;
  width = 1;
  height = 1;
  /** How far the lens is shifted to centre the book, from -1 to 1. */
  lensShift = 0;
  /** How much the camera may wander: 0 on the bookcase, 1 when a book is open. */
  freedom = 0;
  calm = false;

  private readonly hemisphere = new HemisphereLight();
  private readonly lamp = new DirectionalLight();
  private readonly backcloth = makeBackcloth();
  private readonly lights = makeLights();
  private readonly table = makeTable();
  private sky: Sky | null;
  /** The light the sky was last photographed in. */
  private developed: MoodColours | null = null;
  private readonly lens: Lens;
  private readonly pace: Pace;
  private readonly strain: Strain;
  /** The graphics chip has too much to do, or time to spare. */
  private hasNewLook = false;
  /** This device has nowhere to keep colours brighter than white, so everything is drawn straight onto the screen. */
  private readonly straight: boolean;
  private readonly mood: MoodColours;
  private target: MoodColours;
  private roaming = 0;
  private pointer: [number, number] = [0, 0];
  private swung: [number, number] = [0, 0];
  private push: Spring = still(0);
  /** How hard the table is shaking. */
  private quake = 0;
  private seat = { distance: 10, pitch: 0.5 };
  private frames = 0;
  /** Whether the book is open in a real place, rather than on its table. */
  get isRealPlace(): boolean {
    return this.place !== null;
  }

  /** A page that is made like a film, drawn over the book. Once it is solid, the book is not drawn at all. */
  film: { readonly solid: number; readonly native?: boolean; render(): void; resize(width: number, height: number): void } | null = null;
  /** Whether this device can show films: they need a graphics chip that can work with very bright light. */
  readonly canFilm: boolean;

  /** The real place the book is open in, if there is one, and the light in it. */
  private place: { readonly place: Place; light: WebGLRenderTarget | null } | null = null;
  private shape: { readonly format: BookFormat; readonly clear: ClearMargins } | null = null;
  private fov = FOV;
  /** Where the lamp stands, seen from whatever it lights. */
  private lampStands = LAMP_OFFSET;

  constructor(canvas: HTMLCanvasElement, mood: LightMood) {
    const { chip, film } = graphics()!;
    drawing.byHand = !chip;
    this.straight = !chip || !film;
    this.canFilm = !this.straight;
    // The film has smooth edges already. In a laptop with two graphics chips, the small one will do: the big one is for games, and gets hot.
    this.renderer = new WebGLRenderer({ canvas, antialias: chip && !film, depth: this.straight, powerPreference: 'low-power' });
    drawing.knows = (material) => Boolean((this.renderer.properties.get(material) as { programs?: Map<string, unknown> }).programs?.size);
    applyGrade();
    this.renderer.toneMapping = CustomToneMapping;
    this.renderer.toneMappingExposure = 1;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false;
    this.lens = new Lens(this.renderer);
    this.pace = new Pace(startingFinery(film));
    this.strain = new Strain(this.renderer.getContext() as WebGL2RenderingContext, (effort) => (this.hasNewLook = this.pace.weigh(effort) || this.hasNewLook));
    this.mood = toColours(mood);
    this.target = toColours(mood);

    this.scene.add(this.lamp.target);
    this.aimLamp(new Vector3());
    this.lamp.castShadow = true;
    const { shadow } = this.lamp;
    shadow.mapSize.setScalar(this.shadowSize);
    shadow.radius = 2.6;
    shadow.bias = -0.0006;
    shadow.normalBias = 0.02;
    shadow.intensity = 0.97;
    const reach = 5;
    Object.assign(shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 22 });

    this.scene.add(this.hemisphere, this.lamp, this.backcloth, this.lights, this.table);
    // The sky's reflection map needs the same floating-point targets as the lens.
    this.sky = this.straight ? null : new Sky(this.renderer, LAMP_OFFSET);
    canvas.addEventListener('webglcontextlost', () => {
      // Release targets against their original context before the browser replaces it.
      this.sky?.dispose();
      this.sky = null;
      if (this.place) {
        this.place.light?.dispose();
        this.place.light = null;
      }
      this.scene.environment = null;
      this.lens.dispose();
      this.lamp.shadow.map?.dispose();
      this.lamp.shadow.map = null;
    });
    canvas.addEventListener('webglcontextrestored', () => {
      if (!this.straight) this.sky = new Sky(this.renderer, LAMP_OFFSET);
      if (this.place) this.place.light = this.reflections(this.place.place);
    });
    this.dressSet();
    this.applyMood();
    window.addEventListener('pointermove', (event) => {
      // Fingers are for turning pages. Only a mouse looks round the book.
      if (event.pointerType === 'mouse') this.pointer = [(event.clientX / window.innerWidth) * 2 - 1, (event.clientY / window.innerHeight) * 2 - 1];
    });
  }

  get finery(): Finery {
    return this.pace.finery;
  }

  private get shadowSize(): number {
    return drawing.byHand ? 512 : this.finery < 2 ? 2048 : 1024;
  }

  /** Detail for ground and other shapes made on the spot, as a share of the best. */
  get detail(): number {
    return this.finery < 2 ? 1 : 0.7;
  }

  /** Forgets what the sky looked like, so that it is photographed again. Needed if the graphics chip is taken away. */
  dressSet(): void {
    this.developed = null;
  }

  /** Moves the lamp so its shadows are sharpest around a point. The light always falls the same way. */
  aimLamp(at: Vector3): void {
    this.lamp.target.position.copy(at);
    this.lamp.position.copy(at).add(this.lampStands);
  }

  setMood(mood: LightMood): void {
    this.target = toColours(mood);
  }

  /** Part way between two moods, for pages that brighten or darken as they are explored. */
  setMoodBetween(from: LightMood, to: LightMood, amount: number): void {
    const a = toColours(from);
    const b = toColours(to);
    this.target = {
      room: a.room.lerp(b.room, amount),
      sky: a.sky.lerp(b.sky, amount),
      ground: a.ground.lerp(b.ground, amount),
      key: a.key.lerp(b.key, amount),
      ambient: a.ambient + (b.ambient - a.ambient) * amount,
      keyPower: a.keyPower + (b.keyPower - a.keyPower) * amount,
    };
  }

  resize(width: number, height: number, format: BookFormat, clear: ClearMargins): void {
    this.width = width;
    this.height = height;
    this.shape = { format, clear };
    const aspect = width / height;
    const { place } = this.place ?? {};
    let view: { distance: number; shiftY: number };
    if (place) {
      const { pitch, far, frame } = place.def;
      const zoom = zoomView(format.name, spreadPoints({ ...format, sceneryHeight: 1.7 }), { pitch: (pitch * Math.PI) / 180, aspect, far }, clear, frame);
      this.fov = zoom.fov;
      view = { distance: far, shiftY: zoom.shiftY };
      this.seat = { distance: far, pitch: (pitch * Math.PI) / 180 };
    } else {
      this.fov = FOV;
      view = fitView(spreadPoints(format), { fov: FOV, pitch: format.pitch, aspect }, clear);
      this.seat = { distance: view.distance, pitch: format.pitch };
    }
    this.lensShift = view.shiftY;
    this.camera.fov = this.fov;
    this.setSharpness();
    this.camera.aspect = aspect;
    this.lights.material.uniforms.uAspect!.value = aspect;
    this.camera.setViewOffset(width, height, 0, (view.shiftY * height) / 2, width, height);
    this.camera.updateProjectionMatrix();
    this.roaming = 0;
    this.placeCamera();
    this.lens.focus.x = view.distance - 0.35;
    // The country begins where the table ends.
    this.backcloth.material.uniforms.uEdge!.value = new Vector3(0, 0, -TABLE_BACK).project(this.camera).y;
    furUniforms.uPixel.value = (2 * Math.tan((this.fov * Math.PI) / 360)) / (height * this.renderer.getPixelRatio());
    this.backcloth.material.uniforms.uShape!.value.set(Math.min(1.25, Math.max(0.7, aspect * 0.8)), 1);
  }

  private reflections(place: Place): WebGLRenderTarget | null {
    if (!graphics()?.film) return null;
    const maker = new PMREMGenerator(this.renderer);
    const light = maker.fromEquirectangular(place.around);
    maker.dispose();
    return light;
  }

  /** Opens the book in a real place, or back on the table. */
  visit(place: Place | null): void {
    if (place === (this.place?.place ?? null)) return;
    if (this.roaming > 0.01 || place) this.lens.linger();
    this.place?.place.root.removeFromParent();
    this.place?.light?.dispose();
    this.place = null;
    if (place) {
      this.place = { place, light: this.reflections(place) };
      this.scene.add(place.root);
    }
    for (const thing of [this.table, this.backcloth, this.lights]) thing.visible = !place;
    const { at } = place?.def.sun ?? {};
    this.lampStands = at ? new Vector3(...at) : LAMP_OFFSET;
    this.dressSet();
    if (this.shape) this.resize(this.width, this.height, this.shape.format, this.shape.clear);
  }

  private setSharpness(): void {
    const [most, pixels] = SHARPNESS[this.finery];
    const affordable = Math.max(LEAST_SHARP, Math.sqrt((pixels * 1e6) / (this.width * this.height)));
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, drawing.byHand ? BY_HAND : Math.min(most, affordable)));
    this.renderer.setSize(this.width, this.height, false);
    this.lens.resize();
    this.film?.resize(this.width, this.height);
    furThickness.value = FUR[this.finery];
    furUniforms.uPixel.value = (2 * Math.tan((this.fov * Math.PI) / 360)) / (this.height * this.renderer.getPixelRatio());
  }

  /** Height in pixels of something one unit tall, one unit away. Sizes the motes in the air. */
  get pixelsPerUnit(): number {
    return (this.height * this.renderer.getPixelRatio()) / (2 * Math.tan((this.fov * Math.PI) / 360));
  }

  /** Leans in for a moment, when something delightful happens. */
  leanIn(amount: number): void {
    if (!this.calm) this.push = { at: this.push.at, speed: this.push.speed + amount };
  }

  /** Shakes the table, when something heavy lands. */
  jolt(power: number): void {
    if (!this.calm) this.quake = Math.min(1, Math.max(this.quake, power));
  }

  /** Makes the scenery near a point jump, as if the table had been patted. */
  pat(at: Vector3, strength: number): void {
    if (!this.calm) toyUniforms.uTouch.value.set(at.x, at.z, 0, strength);
  }

  /** Where a point on the screen meets the page. */
  pointOnPage(x: number, y: number, height = 0.2): Vector3 | null {
    const ray = new Raycaster();
    ray.setFromCamera(new Vector2((x / this.width) * 2 - 1, 1 - (y / this.height) * 2), this.camera);
    const { origin, direction } = ray.ray;
    const reach = (height - origin.y) / direction.y;
    return reach > 0 ? origin.clone().addScaledVector(direction, reach) : null;
  }

  update(dt: number, time: number): void {
    const amount = 1 - Math.exp(-MOOD_SPEED * dt);
    for (const key of ['room', 'sky', 'ground', 'key'] as const) this.mood[key].lerp(this.target[key], amount);
    for (const key of ['ambient', 'keyPower'] as const) this.mood[key] += (this.target[key] - this.mood[key]) * amount;
    if (!this.film?.native || this.film.solid < 1) this.applyMood();

    toyUniforms.uTime.value = this.calm ? 0 : time % 3600;
    toyUniforms.uBreeze.value = this.calm ? 0 : 1;
    toyUniforms.uTouch.value.z += dt;
    this.roaming = this.calm ? 0 : ease(this.roaming, this.freedom, 2.2, dt);
    this.lens.pass(dt);
    // Whatever is out of focus in a real place was so when it was photographed.
    this.lens.tilt = this.place ? 0 : ease(this.lens.tilt, this.freedom, 3, dt);
    this.push = pull(this.push, 0, 5, 0.7, dt);
    this.quake *= Math.exp(-5.5 * dt);
    const drift = [Math.sin(time * 0.23) * 0.22, Math.sin(time * 0.31 + 1) * 0.2] as const;
    this.swung = [ease(this.swung[0], this.pointer[0] * 0.75 + drift[0], 2.6, dt), ease(this.swung[1], this.pointer[1] * 0.75 + drift[1], 2.6, dt)];
    this.placeCamera();
  }

  private placeCamera(): void {
    const { distance, pitch } = this.seat;
    // A place looks right from where it was photographed, so there the reader only leans a little.
    const share = this.place ? 0.26 : 1;
    const side = this.swung[0] * SWING.side * this.roaming * share;
    const up = clamp(pitch + this.swung[1] * SWING.up * this.roaming * share, this.place ? 0.12 : 0.2, 1.3);
    const far = distance * (1 - clamp(this.push.at, -0.05, 0.09));
    this.camera.position.set(Math.sin(side) * Math.cos(up) * far, Math.sin(up) * far, Math.cos(side) * Math.cos(up) * far);
    this.camera.lookAt(0, 0, 0);
    if (this.quake > 0.002) {
      const t = this.frames * 1.7;
      this.camera.position.x += Math.sin(t * 1.9) * this.quake * 0.05;
      this.camera.position.y += Math.sin(t * 2.7 + 1) * this.quake * 0.07;
    }
    this.camera.updateMatrixWorld();
  }

  /**
   * `took` is how long the last frame lasted, in seconds, and `fresh` says that shadows must be exactly in step.
   * Returns true if the picture has just been made simpler or finer.
   */
  render(took: number, fresh = true): boolean {
    this.frames += 1;
    // Do not send even a timing fence to a canvas covered by a native film.
    if (this.film?.native && this.film.solid === 1) {
      this.film.render();
      return false;
    }
    if (this.renderer.getContext().isContextLost()) return false;
    // Everything is drawn twice where there are shadows, so they are only drawn afresh for every other picture if nobody will notice.
    const every = drawing.byHand ? 4 : fresh && this.finery < PLAINEST ? 1 : 2;
    this.renderer.shadowMap.needsUpdate = this.frames % every === 0 || !this.lamp.shadow.map;
    const solid = this.film?.solid ?? 0;
    if (solid === 1) this.film?.render();
    else if (this.straight) {
      this.renderer.setRenderTarget(null);
      this.renderer.render(this.scene, this.camera);
    } else this.lens.render(this.scene, this.camera, this.finery >= 2);
    if (solid > 0 && solid < 1) this.film?.render();
    if (!drawing.byHand) this.strain.watch();
    this.hasNewLook = this.pace.note(took) || this.hasNewLook;
    if (!this.hasNewLook) return false;
    this.hasNewLook = false;
    this.lamp.shadow.mapSize.setScalar(this.shadowSize);
    this.lamp.shadow.map?.dispose();
    this.lamp.shadow.map = null;
    this.setSharpness();
    return true;
  }

  /** Something slow is about to happen that says nothing about the device. */
  excuseSlowness(): void {
    this.pace.forget();
  }

  private applyMood(): void {
    if (this.place) {
      const { sun, sky, night } = this.place.place.def;
      this.scene.environment = this.place.light?.texture ?? null;
      this.scene.environmentIntensity = sky;
      this.hemisphere.intensity = this.place.light ? 0 : sky * 1.9;
      if (!this.place.light) {
        this.hemisphere.color.copy(this.mood.sky).lerp(WHITE, 0.45);
        this.hemisphere.groundColor.copy(this.mood.ground);
      }
      this.lamp.color.set(sun.colour);
      this.lamp.intensity = sun.power;
      toyUniforms.uNight.value = night ?? 0;
      toyUniforms.uRim.value.setScalar(0.12 * sky);
      return;
    }
    const { room, sky, ground, key, ambient, keyPower } = this.mood;
    const night = smoothstep(0.2, 0.05, room.r * 0.2126 + room.g * 0.7152 + room.b * 0.0722);
    toyUniforms.uNight.value = night;
    const { uRoom, uSky, uLand } = this.backcloth.material.uniforms;
    uRoom?.value.copy(room);
    uSky?.value.copy(sky);
    uLand?.value.copy(ground);
    this.lights.material.uniforms.uRoom!.value.copy(room);
    this.lights.material.uniforms.uSeen!.value = this.roaming * (drawing.byHand ? 0 : 1);
    this.lamp.color.copy(key);
    this.lamp.intensity = keyPower;
    toyUniforms.uRim.value.copy(room).multiplyScalar(ambient);
    if (!this.sky) {
      // Without a photograph of the sky, two flat colours have to do.
      this.scene.environment = null;
      this.hemisphere.color.copy(sky).lerp(WHITE, 0.45);
      this.hemisphere.groundColor.copy(ground);
      this.hemisphere.intensity = ambient * 1.9;
      return;
    }
    this.hemisphere.intensity = 0;
    const atRest = !hasMoved(this.mood, this.target, SKY_REST);
    if (this.developed && !hasMoved(this.developed, this.mood, atRest ? SKY_REST : SKY_STEP)) {
      // Until the next photograph, the last one gets brighter or darker along with the light.
      this.scene.environmentIntensity = (ambient * brightness(this.mood)) / brightness(this.developed);
      return;
    }
    this.scene.environmentIntensity = ambient;
    this.developed = { ...this.mood, room: room.clone(), sky: sky.clone(), ground: ground.clone(), key: key.clone() };
    this.scene.environment = this.sky.photograph({ zenith: sky, horizon: room, ground, sun: key.clone().multiplyScalar(keyPower), night });
  }
}

/** Whether the light has changed enough to see. */
function hasMoved(from: MoodColours, to: MoodColours, step: number): boolean {
  const far = (a: Color, b: Color): number => Math.max(Math.abs(a.r - b.r), Math.abs(a.g - b.g), Math.abs(a.b - b.b));
  return Math.max(far(from.room, to.room), far(from.sky, to.sky), far(from.ground, to.ground), far(from.key, to.key), Math.abs(from.keyPower - to.keyPower) * 0.2) > step;
}

const brightness = ({ room, sky }: MoodColours): number => 0.02 + (room.r + sky.r) * 0.21 + (room.g + sky.g) * 0.72 + (room.b + sky.b) * 0.07;

/** A computer that draws without a graphics chip should not be asked for the works. `?look=0` to `?look=3` overrides the guess. */
function startingFinery(film: boolean): Finery {
  const asked = new URLSearchParams(location.search).get('look');
  if (asked && /^[0-3]$/.test(asked)) return Number(asked) as Finery;
  if (drawing.byHand) return PLAINEST;
  // Without film there can be no glow.
  if (!film) return 2;
  const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8;
  // Not everything at once: the finest look is only for a chip that finds this one easy.
  return memory <= 3 ? 2 : 1;
}
