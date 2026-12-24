import {
  AdditiveBlending,
  Color,
  CustomToneMapping,
  DirectionalLight,
  HemisphereLight,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  PCFShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  Raycaster,
  Scene,
  ShaderMaterial,
  ShadowMaterial,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { fitView, spreadPoints, type BookFormat, type ClearMargins } from '../core/layout';
import { Pace, PLAINEST, type Finery } from '../core/pace';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import type { LightMood } from '../data/types';
import { drawing, toyUniforms } from './clay';
import { applyGrade } from './grade';
import { Lens } from './Lens';
import { studioReflections } from './studio';

const FOV = 28;
const WHITE = new Color('#ffffff');
const MOOD_SPEED = 2.4;
const LAMP_OFFSET = new Vector3(-3.9, 7.4, 5.2);
/** How far the camera swings round to look at the book from another side, in radians. */
const SWING = { side: 0.15, up: 0.055 };
/** Sharpest the picture is drawn, in screen pixels for each CSS pixel, and the most pixels in all, in millions, for each level of finery. */
const SHARPNESS: Readonly<Record<Finery, readonly [most: number, pixels: number]>> = { 0: [3, 3.4], 1: [2.5, 2.4], 2: [2, 1.9], 3: [2, 1.2] };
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

/** The painted wall behind everything: a pool of light that fades towards the corners. */
function makeBackcloth(): Mesh<PlaneGeometry, ShaderMaterial> {
  const material = new ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: { uRoom: { value: new Color() }, uNight: toyUniforms.uNight, uShape: { value: new Vector2(1, 1) } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy; gl_Position = vec4(position.xy, 1.0, 1.0); }',
    fragmentShader: /* glsl */ `
      uniform vec3 uRoom;
      uniform float uNight;
      uniform vec2 uShape;
      varying vec2 vAt;
      void main() {
        vec2 q = vAt * uShape;
        float pool = exp(-dot(q - vec2(-0.12, 0.3), q - vec2(-0.12, 0.3)) * 0.75);
        vec3 far = uRoom * mix(0.88, 0.62, uNight);
        vec3 near = mix(uRoom * 1.14, vec3(1.0), mix(0.34, 0.07, uNight));
        gl_FragColor = vec4(mix(far, near, pool), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const cloth = new Mesh(new PlaneGeometry(2, 2), material);
  cloth.frustumCulled = false;
  cloth.renderOrder = -10;
  return cloth;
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
    // Not marked as see-through, or it would be drawn after the book instead of behind it.
    depthTest: false,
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
  lights.renderOrder = -9;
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
  private readonly shade: Mesh<PlaneGeometry, ShadowMaterial>;
  private readonly lens: Lens;
  private readonly pace: Pace;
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

  constructor(canvas: HTMLCanvasElement, mood: LightMood) {
    drawing.byHand = !hasChip();
    this.renderer = new WebGLRenderer({ canvas, antialias: !drawing.byHand, powerPreference: 'high-performance' });
    drawing.knows = (material) => Boolean((this.renderer.properties.get(material) as { programs?: Map<string, unknown> }).programs?.size);
    applyGrade();
    this.renderer.toneMapping = CustomToneMapping;
    this.renderer.toneMappingExposure = 1;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.lens = new Lens(this.renderer);
    this.pace = new Pace(startingFinery(this.renderer));
    this.mood = toColours(mood);
    this.target = toColours(mood);

    this.scene.add(this.lamp.target);
    this.aimLamp(new Vector3());
    this.lamp.castShadow = true;
    const { shadow } = this.lamp;
    shadow.mapSize.setScalar(this.shadowSize);
    shadow.radius = 4.5;
    shadow.bias = -0.0005;
    shadow.normalBias = 0.022;
    shadow.intensity = 0.8;
    const reach = 5;
    Object.assign(shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 22 });

    this.shade = new Mesh(new PlaneGeometry(60, 60), new ShadowMaterial({ color: '#1f1430', opacity: 0.46 }));
    this.shade.rotation.x = -Math.PI / 2;
    this.shade.position.y = -0.006;
    this.shade.receiveShadow = true;
    this.scene.add(this.hemisphere, this.lamp, this.backcloth, this.lights, this.shade);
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

  /** Hangs the lamps that show up in every shiny thing. Needed again if the graphics chip is taken away. */
  dressSet(): void {
    this.scene.environment?.dispose();
    this.scene.environment = drawing.byHand ? null : studioReflections(this.renderer);
  }

  /** Moves the lamp so its shadows are sharpest around a point. The light always falls the same way. */
  aimLamp(at: Vector3): void {
    this.lamp.target.position.copy(at);
    this.lamp.position.copy(at).add(LAMP_OFFSET);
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
    this.setSharpness();
    const aspect = width / height;
    const view = fitView(spreadPoints(format), { fov: FOV, pitch: format.pitch, aspect }, clear);
    this.lensShift = view.shiftY;
    this.seat = { distance: view.distance, pitch: format.pitch };
    this.camera.aspect = aspect;
    this.lights.material.uniforms.uAspect!.value = aspect;
    this.camera.setViewOffset(width, height, 0, (view.shiftY * height) / 2, width, height);
    this.camera.updateProjectionMatrix();
    this.roaming = 0;
    this.placeCamera();
    // The middle of the page is what should be sharp.
    const middle = new Vector3(0, 0.7, 0).project(this.camera);
    this.lens.focus = clamp((middle.y + 1) / 2, 0.3, 0.7);
    this.backcloth.material.uniforms.uShape!.value.set(Math.min(1.25, Math.max(0.7, aspect * 0.8)), 1);
  }

  private setSharpness(): void {
    const [most, pixels] = SHARPNESS[this.finery];
    const affordable = Math.max(1, Math.sqrt((pixels * 1e6) / (this.width * this.height)));
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, drawing.byHand ? BY_HAND : Math.min(most, affordable)));
    this.renderer.setSize(this.width, this.height, false);
    this.lens.resize();
  }

  /** Height in pixels of something one unit tall, one unit away. Sizes the motes in the air. */
  get pixelsPerUnit(): number {
    return (this.height * this.renderer.getPixelRatio()) / (2 * Math.tan((FOV * Math.PI) / 360));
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
    this.applyMood();

    toyUniforms.uTime.value = this.calm ? 0 : time % 3600;
    toyUniforms.uBreeze.value = this.calm ? 0 : 1;
    toyUniforms.uTouch.value.z += dt;
    this.roaming = this.calm ? 0 : ease(this.roaming, this.freedom, 2.2, dt);
    this.lens.tilt = ease(this.lens.tilt, this.freedom, 3, dt);
    this.push = pull(this.push, 0, 5, 0.7, dt);
    this.quake *= Math.exp(-5.5 * dt);
    const drift = [Math.sin(time * 0.23) * 0.22, Math.sin(time * 0.31 + 1) * 0.2] as const;
    this.swung = [ease(this.swung[0], this.pointer[0] * 0.75 + drift[0], 2.6, dt), ease(this.swung[1], this.pointer[1] * 0.75 + drift[1], 2.6, dt)];
    this.placeCamera();
  }

  private placeCamera(): void {
    const { distance, pitch } = this.seat;
    const side = this.swung[0] * SWING.side * this.roaming;
    const up = clamp(pitch + this.swung[1] * SWING.up * this.roaming, 0.2, 1.3);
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

  /** `took` is how long the last frame lasted, in seconds. Returns true if the picture has just been made simpler or finer. */
  render(took: number): boolean {
    this.frames += 1;
    // Shadows are the dearest part, so simpler devices do not redraw them for every frame.
    this.renderer.shadowMap.autoUpdate = this.finery < PLAINEST;
    if (this.finery === PLAINEST && this.frames % (drawing.byHand ? 4 : 2) === 1) this.renderer.shadowMap.needsUpdate = true;
    if (this.finery < 2) this.lens.render(this.scene, this.camera);
    else {
      this.renderer.setRenderTarget(null);
      this.renderer.render(this.scene, this.camera);
    }
    if (!this.pace.note(took)) return false;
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
    const { room, sky, ground, key, ambient, keyPower } = this.mood;
    const night = smoothstep(0.24, 0.07, room.r * 0.2126 + room.g * 0.7152 + room.b * 0.0722);
    toyUniforms.uNight.value = night;
    this.backcloth.material.uniforms.uRoom!.value.copy(room);
    this.lights.material.uniforms.uRoom!.value.copy(room);
    this.lights.material.uniforms.uSeen!.value = this.roaming * (drawing.byHand ? 0 : 1);
    this.hemisphere.color.copy(sky);
    this.hemisphere.groundColor.copy(ground).lerp(room, 0.25);
    // Without reflections, the sky has to do all the filling in.
    this.hemisphere.intensity = ambient * (0.3 - night * 0.03) * (this.scene.environment ? 1 : 1.55);
    // Coloured light turns white wool yellow, so only some of its colour is let through.
    this.lamp.color.copy(key).lerp(WHITE, 0.4);
    this.lamp.intensity = keyPower * (1.42 - night * 0.2);
    this.scene.environmentIntensity = ambient * (0.21 - night * 0.05);
    toyUniforms.uRim.value.copy(sky).lerp(room, 0.35).multiplyScalar(0.62 + night * 0.35);
    this.lens.corner.copy(room).lerp(new Color('#ffffff'), 0.35).multiplyScalar(0.8);
  }
}

/** Asks, on a canvas of its own, whether there is a real graphics chip. It has to be known before the first real picture is set up. */
function hasChip(): boolean {
  if (new URLSearchParams(location.search).has('look')) return true;
  const gl = document.createElement('canvas').getContext('webgl2');
  const info = gl?.getExtension('WEBGL_debug_renderer_info');
  const chip = gl && info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
  gl?.getExtension('WEBGL_lose_context')?.loseContext();
  return !/swiftshader|llvmpipe|software|basic render/i.test(chip);
}

/** A computer that draws without a graphics chip should not be asked for the works. `?look=0` to `?look=3` overrides the guess. */
function startingFinery(renderer: WebGLRenderer): Finery {
  const asked = new URLSearchParams(location.search).get('look');
  if (asked && /^[0-3]$/.test(asked)) return Number(asked) as Finery;
  if (drawing.byHand) return PLAINEST;
  const gl = renderer.getContext();
  // Without these there is nothing to hold colours brighter than white, so there can be no glow.
  if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) return 2;
  const memory = (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8;
  return memory <= 3 ? 2 : 0;
}
