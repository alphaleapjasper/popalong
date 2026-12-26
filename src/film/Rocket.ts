import { AdditiveBlending, Color, DoubleSide, Group, Mesh, PlaneGeometry, Quaternion, ShaderMaterial, Vector3, type MeshStandardMaterial, type PerspectiveCamera } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { ease, smoothstep } from '../core/spring';
import { HAZE } from './look';
import type { Smoke } from './Smoke';

const { cos, exp, max, min, random, sin } = Math;
const UP = new Vector3(0, 1, 0);

/** One tongue of fire: a sheet that always shows the reader its broad side, with gas racing down it. */
function flame(long: number, wide: number, colour: Color, power: number): Mesh<PlaneGeometry, ShaderMaterial> {
  const mesh = new Mesh(new PlaneGeometry(1, 1, 1, 24), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide, toneMapped: false,
    uniforms: { uTime: { value: 0 }, uOn: { value: 0 }, uLong: { value: long }, uWide: { value: wide }, uColour: { value: colour }, uPower: { value: power }, uCut: { value: -1e4 }, uSeed: { value: random() * 50 }, uAxis: { value: new Vector3(0, -1, 0) }, uHaze: { value: new Color(0, 0, 0) }, uHazeFar: { value: 9e9 } },
    vertexShader: /* glsl */ `
      uniform float uLong, uWide, uOn; uniform vec3 uAxis; varying vec2 vAt; varying float vWorld;
      void main() {
        float down = 0.5 - position.y;
        vec4 nozzle = modelMatrix * vec4(0.0, 0.0, 0.0, 1.0);
        vec3 toEye = normalize(cameraPosition - nozzle.xyz), across = normalize(cross(uAxis, toEye));
        float spread = 0.42 + 1.5 * pow(down, 0.8);
        vec3 at = nozzle.xyz + uAxis * down * uLong * (0.35 + 0.65 * uOn) + across * position.x * uWide * spread * 2.0;
        vAt = vec2(position.x * 2.0, down); vWorld = at.y;
        gl_Position = projectionMatrix * viewMatrix * vec4(at, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      ${HAZE}
      uniform float uTime, uOn, uPower, uCut, uSeed, uLong; uniform vec3 uColour; varying vec2 vAt; varying float vWorld;
      float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float soft(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y); }
      float boil(vec2 p) { return soft(p) * 0.5 + soft(p * 2.1 + 7.0) * 0.28 + soft(p * 4.3 + 3.0) * 0.15 + soft(p * 8.7) * 0.07; }
      void main() {
        float down = vAt.y, side = abs(vAt.x);
        vec2 p = vec2(vAt.x * (1.6 + down * 2.0) + uSeed, down * uLong * 0.085 - uTime * 7.5);
        float n = boil(p), m = boil(p * vec2(2.3, 1.4) + vec2(4.0, -uTime * 5.0));
        float edge = side + (n - 0.5) * (0.25 + 1.0 * down) + (m - 0.5) * 0.35 * down;
        float body = smoothstep(0.92, 0.18, edge) * smoothstep(1.0, 0.42, down + (n - 0.5) * 0.55) * smoothstep(0.0, 0.012, down);
        float core = smoothstep(0.55, 0.0, edge) * smoothstep(0.62, 0.0, down);
        vec3 light = uColour * (body * body * 0.55 + core * 2.6) + vec3(1.0, 0.78, 0.5) * core * core * 3.2;
        light *= uPower * uOn * (0.86 + 0.28 * soft(vec2(uTime * 23.0, uSeed))) * smoothstep(uCut - 1.0, uCut + 3.0, vWorld);
        // Fire hides nothing: it is only as solid as it is bright.
        float solid = clamp(max(light.r, max(light.g, light.b)), 0.001, 1.0);
        gl_FragColor = vec4(light / solid, solid);
      }`,
  }));
  mesh.frustumCulled = false;
  return mesh;
}

/** A rocket that is flown by its engines: how high it is comes from how hard they push, and nothing else. */
export class Rocket {
  readonly root = new Group();
  private readonly body = new Group();
  private readonly flames: Mesh<PlaneGeometry, ShaderMaterial>[] = [];
  readonly speed = new Vector3();
  private readonly axis = new Vector3(0, 1, 0);
  private readonly turned = new Quaternion();
  /** Seconds since the first engines were lit, or below 0. */
  clock = -1;
  private flying = false;
  private flown = 0;
  /** From 0 to 1: the engines in the middle, and the boosters. */
  middle = 0;
  sides = 0;
  private due = 0;
  private trail = 0;
  private veil = 0;
  private breath = 0;
  private readonly paint: MeshStandardMaterial[] = [];
  /** 1 when it is all there. A new one comes out of the smoke. */
  private there = 1;
  /** Where most of its light comes from. */
  readonly fire = new Vector3();
  readonly tall = 98;

  constructor({ scene }: GLTF, readonly pad: Vector3, yaw: number, haze: { readonly value: Color }, far: { readonly value: number }) {
    scene.rotation.y = yaw;
    this.body.add(scene);
    this.root.add(this.body);
    this.root.position.copy(pad);
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      material.aoMap = material.roughnessMap;
      this.paint.push(material);
      material.onBeforeCompile = (shader) => {
        Object.assign(shader.uniforms, { uHaze: haze, uHazeFar: far });
        shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${HAZE}`).replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = hazed(gl_FragColor.rgb, length(vViewPosition));');
      };
    });
    // Its boosters stand on either side, the engines in the middle between them.
    const side = new Vector3(0, 0, 1).applyAxisAngle(UP, yaw);
    const orange = new Color(1, 0.42, 0.1);
    for (const [at, long, wide, colour, power] of [[side.clone().multiplyScalar(6.6), 86, 6.4, orange, 15], [side.clone().multiplyScalar(-6.6), 86, 6.4, orange, 15], [new Vector3(), 42, 5.2, new Color(1, 0.62, 0.42), 6]] as const) {
      const tongue = flame(long, wide, colour, power);
      tongue.position.copy(at).setY(0.6);
      this.flames.push(tongue);
      this.body.add(tongue);
    }
    this.fire.copy(pad);
  }

  /** The middle of it, for the camera. */
  get heart(): Vector3 {
    return this.root.position.clone().addScaledVector(this.axis, this.tall * 0.42);
  }

  get height(): number {
    return this.root.position.y - this.pad.y;
  }

  get isAway(): boolean {
    return this.flying;
  }

  light(): void {
    this.clock = 0;
  }

  /** All the light it gives, from 0 to about 1. */
  get blaze(): number {
    return this.middle * 0.16 + this.sides * 0.84;
  }

  /** Another one stands on the pad. Nobody sees it being put there. */
  reset(): void {
    this.there = 0;
    this.clock = -1;
    this.flying = false;
    this.flown = this.middle = this.sides = this.due = this.trail = this.veil = 0;
    this.speed.set(0, 0, 0);
    this.axis.copy(UP);
    this.root.position.copy(this.pad);
    this.root.quaternion.identity();
    this.root.visible = true;
  }

  update(dt: number, time: number, smoke: Smoke, camera: PerspectiveCamera): void {
    if (this.clock >= 0) this.clock += dt;
    if (this.there < 1) {
      this.there = min(1, this.there + dt / 3);
      for (const paint of this.paint) {
        const isWhole = this.there === 1;
        if (paint.transparent === isWhole) [paint.transparent, paint.needsUpdate] = [!isWhole, true];
        paint.opacity = this.there;
      }
    }
    const { clock } = this;
    // First the engines in the middle, and when they run well, the boosters. Nothing can stop those.
    this.middle = clock < 0 ? 0 : smoothstep(0, 0.9, clock);
    this.sides = clock < 2.1 ? 0 : ease(this.sides, 1, 9, dt);
    if (clock > 2.25) this.flying = true;
    if (this.flying) this.fly(dt);
    const on = [this.sides, this.sides, this.middle];
    this.flames.forEach(({ material: { uniforms } }, i) => {
      const u = uniforms as Record<string, { value: unknown }>;
      (u.uTime as { value: number }).value = time;
      (u.uOn as { value: number }).value = on[i] as number;
      (u.uAxis as { value: Vector3 }).value.copy(this.axis).negate();
      // On the pad the fire goes down a hole, and comes out again a long way off.
      (u.uCut as { value: number }).value = this.height < 70 ? this.pad.y - 1.5 : -1e4;
    });
    this.fire.copy(this.root.position).addScaledVector(this.axis, -26 - min(20, this.height * 0.2));
    if (this.height < 25) this.fire.set(this.pad.x + 6, 9, this.pad.z + 96 - this.height * 2);
    this.exhaust(dt, smoke);
    if (this.clock < 0) this.vent(dt, smoke);
    void camera;
  }

  private fly(dt: number): void {
    this.flown += dt;
    const t = this.flown;
    // It gets lighter all the time, so the same push speeds it up more and more.
    const push = 2.8 + 1.2 * t;
    // Straight up until it is clear of the tower. Then it leans over, a little more every second, and its weight does the rest.
    const lean = 0.0165 * max(0, t - 5.2) ** 1.55;
    const goal = new Vector3(sin(min(lean, 0.62)) * 0.82, cos(min(lean, 0.62)), -sin(min(lean, 0.62)) * 0.57).normalize();
    this.axis.lerp(goal, 1 - exp(-1.6 * dt)).normalize();
    const shiver = 0.0016 * exp(-t * 0.4);
    this.axis.x += sin(t * 9) * shiver;
    this.speed.addScaledVector(this.axis, push * dt);
    // The faster it goes, the harder the air pushes against its side, so it cannot slide: it flies where its nose points.
    const along = this.speed.dot(this.axis);
    this.speed.addScaledVector(this.axis, -along).multiplyScalar(exp(-0.012 * this.speed.length() * dt - 0.35 * dt)).addScaledVector(this.axis, along);
    this.root.position.addScaledVector(this.speed, dt);
    this.root.quaternion.setFromUnitVectors(UP, this.axis).multiply(this.turned.setFromAxisAngle(UP, 0.045 * max(0, t - 5) ** 1.2));
  }

  /** What comes out at the bottom. On the pad it is turned aside by the trench: steam and smoke race out over the ground on both sides. */
  private exhaust(dt: number, smoke: Smoke): void {
    const { pad, height } = this;
    if (this.clock < 0) return;
    const near = exp(-height / 55);
    const rate = (this.middle * 9 + this.sides * 46) * near;
    this.due += rate * dt;
    while (this.due > 1) {
      this.due -= 1;
      const way = random() < 0.5 ? -1 : 1;
      const jet = random();
      const strong = 0.35 + 0.65 * this.sides;
      if (jet < 0.3) {
        // Out of the mouth of the trench, low over the water, so that the fire stays in sight.
        smoke.add({ at: new Vector3(pad.x + 6 + (random() < 0.5 ? -1 : 1) * (12 + random() * 14), 5 + random() * 4, pad.z + 92), speed: new Vector3((random() - 0.5) * 92, 2 + random() * 6, (58 + random() * 38) * strong), from: 10, to: 38 + random() * 20, life: 11 + random() * 6, heat: 0.95 * this.sides + 0.3, drag: 0.92, rises: 2.2, dense: 0.92 });
      } else {
        // And along the ground to the left and the right.
        const side = 26 + random() * 20;
        smoke.add({ at: new Vector3(pad.x + way * side, 10 + random() * 9, pad.z + (random() - 0.55) * 70), speed: new Vector3(way * (52 + random() * 56) * strong, 3 + random() * 19, (random() - 0.45) * 34), from: 12, to: 62 + random() * 44, life: 14 + random() * 7, heat: (0.8 * random() + 0.12) * this.sides, drag: 0.74, rises: 5.2, dense: 0.95 });
      }
    }
    if (!this.flying) return;
    // Under it the pad disappears in what is left behind.
    this.veil += (height > 45 && height < 420 ? 17 : 0) * dt;
    while (this.veil > 1) {
      this.veil -= 1;
      smoke.add({ at: new Vector3(pad.x + (random() - 0.5) * 46, pad.y - 8 + random() * min(112, height - 40), pad.z + 14 + random() * 26), speed: new Vector3((random() - 0.5) * 7, 1 + random() * 3, 2 + random() * 4), from: 22, to: 50 + random() * 22, life: 11.5 + random() * 5, heat: 0.4 * exp(-height / 160), drag: 0.8, rises: 0.7, dense: 0.9 });
    }
    // The trail that it leaves in the sky.
    this.trail += (this.speed.length() / 5.5 + 5) * this.sides * dt * min(1, height / 20);
    while (this.trail > 1) {
      this.trail -= 1;
      const back = this.axis.clone().negate();
      smoke.add({
        at: this.root.position.clone().addScaledVector(back, 62 + random() * 26).add(new Vector3((random() - 0.5) * 7, 0, (random() - 0.5) * 7)),
        speed: back.multiplyScalar(30 + random() * 16).add(new Vector3((random() - 0.5) * 7, 0, (random() - 0.5) * 7)), from: 17 + random() * 5, to: 46 + random() * 26, life: 9 + random() * 7, heat: 0.7, drag: 1.5, rises: 0.4, dense: 0.62,
      });
    }
  }

  /** While it waits, cold gas boils off and rolls down its sides. */
  private vent(dt: number, smoke: Smoke): void {
    this.breath += dt;
    if (this.breath < 0.34) return;
    this.breath = 0;
    const high = random() < 0.55 ? 62 : 30;
    smoke.add({ at: new Vector3(this.pad.x - 4.5, this.pad.y + high + random() * 4, this.pad.z + 5), speed: new Vector3(-4.5 - random() * 2, -1.5, 1), from: 2.2, to: 11 + random() * 6, life: 3.2 + random() * 1.6, drag: 0.7, rises: -0.6, dense: 0.34 });
  }
}
