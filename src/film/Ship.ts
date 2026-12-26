import { AdditiveBlending, Color, DoubleSide, Group, Mesh, MeshStandardMaterial, PlaneGeometry, Quaternion, ShaderMaterial, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { ease, smoothstep } from '../core/spring';
import { tame } from './look';

const { exp, max, min, random, sin } = Math;
const UP = new Vector3(0, 1, 0);

/** A place on the way of the rocket, when it is there, and how hard its engines push from then on. */
export interface Stop {
  readonly at: Vector3;
  readonly when: number;
  readonly push: number;
  /** Small jets at its nose hold it back. */
  readonly brakes?: boolean;
}

/** Fire where there is no air: nothing holds it together, so it opens up like a flower and fades. Near the engine it is so hot that it is blue. */
function plume(long: number, wide: number, colour: Color, power: number): Mesh<PlaneGeometry, ShaderMaterial> {
  const mesh = new Mesh(new PlaneGeometry(1, 1, 1, 24), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, side: DoubleSide, toneMapped: false,
    uniforms: { uTime: { value: 0 }, uOn: { value: 0 }, uAxis: { value: new Vector3(0, -1, 0) }, uColour: { value: colour }, uSeed: { value: random() * 40 } },
    defines: { LONG: long.toFixed(3), WIDE: wide.toFixed(3), POWER: power.toFixed(3) },
    vertexShader: /* glsl */ `
      uniform float uOn; uniform vec3 uAxis; varying vec2 vAt; varying float vEdge;
      void main() {
        float down = 0.5 - position.y, size = length(modelMatrix[0].xyz);
        vec4 nozzle = modelMatrix * vec4(0.0, 0.0, 0.0, 1.0);
        vec3 way = normalize(uAxis), toEye = normalize(cameraPosition - nozzle.xyz), across = normalize(cross(way, toEye));
        float spread = 0.55 + 2.7 * pow(down, 0.72);
        vec3 at = nozzle.xyz + (way * down * LONG * (0.22 + 0.78 * uOn) + across * position.x * WIDE * spread * 2.0) * size;
        // Seen from behind, all of it is in one place.
        vEdge = length(cross(way, toEye));
        vAt = vec2(position.x * 2.0, down); gl_Position = projectionMatrix * viewMatrix * vec4(at, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform float uTime, uOn, uSeed; uniform vec3 uColour; varying vec2 vAt; varying float vEdge;
      float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float soft(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        float down = vAt.y, side = abs(vAt.x), run = soft(vec2(vAt.x * 3.0 + uSeed, down * 9.0 - uTime * 16.0));
        float veil = pow(max(0.0, 1.0 - side), 2.6) * pow(1.0 - down, 2.4) * 1.3 * (0.72 + 0.4 * run);
        float core = exp(-pow(side * (1.0 + 2.7 * pow(down, 0.72)) / 0.42, 2.0)) * exp(-down * 5.5);
        // Where the jets of the engines meet, there are bright knots.
        float knots = core * pow(0.5 + 0.5 * cos(down * 62.0), 5.0) * exp(-down * 7.0);
        vec3 light = uColour * veil * 0.34 + mix(vec3(0.60, 0.74, 1.0), uColour, down * 2.0) * core * 1.9 + vec3(1.0, 0.86, 0.72) * knots * 3.4;
        gl_FragColor = vec4(light * POWER * uOn * (0.9 + 0.2 * dice(vec2(floor(uTime * 50.0), uSeed))) * smoothstep(0.0, 0.02, down) * mix(0.35, 1.0, vEdge), 1.0);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 3;
  return mesh;
}

/** The glow of the engines, which can be seen from very far away. */
function glow(colour: Color): Mesh<PlaneGeometry, ShaderMaterial> {
  const mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uOn: { value: 0 }, uColour: { value: colour }, uWide: { value: 1 } },
    vertexShader: 'uniform float uWide; varying vec2 vAt; void main() { vAt = position.xy * 2.0; vec4 at = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); at.xy += position.xy * uWide; gl_Position = projectionMatrix * at; }',
    fragmentShader: 'uniform float uOn; uniform vec3 uColour; varying vec2 vAt; void main() { float d = length(vAt); float rays = pow(max(0.0, 1.0 - abs(vAt.x * vAt.y) * 26.0), 3.0) * exp(-d * 4.5); gl_FragColor = vec4((uColour * exp(-d * d * 22.0) * 2.4 + vec3(1.0, 0.95, 0.9) * exp(-d * d * 190.0) * 9.0 + uColour * rays * 0.7) * uOn * smoothstep(1.0, 0.8, d), 1.0); }',
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 4;
  return mesh;
}

/** The rocket in space. It has been on its way for a while. */
export class Ship {
  readonly root = new Group();
  private readonly fire = plume(52, 6.0, new Color(0.46, 0.50, 1.0), 6);
  private readonly star = glow(new Color(0.62, 0.70, 1.0));
  private readonly jets: Mesh<PlaneGeometry, ShaderMaterial>[] = [];
  private readonly home = { at: new Vector3(), turn: new Quaternion() };
  private readonly axis = new Vector3(0, 1, 0);
  /** How hard its engines push, and how hard they should. */
  private push = 0;
  private wanted = IDLE;
  private brake = 0;
  private braking = 0;
  private roll = 0;
  private size = 1;
  isAway = false;
  readonly long = 98;

  constructor({ scene }: GLTF) {
    scene.position.y -= this.long / 2;
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      if (material.roughnessMap) material.aoMap = material.roughnessMap;
      if (material.name === 'window') { material.emissive = new Color(1, 0.62, 0.26); material.emissiveIntensity = 7; }
      tame(material, 5);
    });
    this.root.add(scene, this.fire, this.star);
    this.fire.position.y = -0.4 - this.long / 2;
    this.star.position.y = -4 - this.long / 2;
    for (const way of [-1, 1]) {
      const jet = plume(17, 0.8, new Color(0.75, 0.86, 1.0), 1.5);
      jet.position.set(way * 2.9, 27, 0);
      this.jets.push(jet);
      this.root.add(jet);
    }
  }

  /** Where it stays while nothing happens: from its tail to its nose. */
  stand(tail: Vector3, nose: Vector3, roll: number): void {
    const { home, root } = this;
    home.at.copy(tail).add(nose).multiplyScalar(0.5);
    home.turn.setFromUnitVectors(UP, nose.clone().sub(tail).normalize()).multiply(new Quaternion().setFromAxisAngle(UP, roll));
    this.size = tail.distanceTo(nose) / this.long;
    root.scale.setScalar(this.size);
    root.position.copy(home.at);
    root.quaternion.copy(home.turn);
  }

  get rest(): Vector3 {
    return this.home.at.clone();
  }

  /** Which way its nose points while nothing happens. */
  get ahead(): Vector3 {
    return UP.clone().applyQuaternion(this.home.turn);
  }

  /** Its engines cough, only to say hello. */
  *cough(): Script {
    for (const [push, seconds] of [[0.95, 0.35], [IDLE, 0.3], [0.8, 0.3], [IDLE, 0.4]] as const) {
      this.wanted = push;
      for (let t = 0; t < seconds; ) t += yield;
    }
  }

  /** Flies past every stop on its way, and comes to rest at the last one. Its nose points wherever it is going. */
  *fly(stops: readonly Stop[], turns = 1): Script {
    this.isAway = true;
    const slope = stops.map(({ at, when }, i) => {
      const [before, next] = [stops[i - 1], stops[i + 1]];
      if (!before || !next) return new Vector3();
      const [a, b] = [when - before.when, next.when - when];
      // The shorter part counts for more. Then it never swings out on the wrong side.
      const way = at.clone().sub(before.at).multiplyScalar(b / a / (a + b)).add(next.at.clone().sub(at).multiplyScalar(a / b / (a + b)));
      // And never faster than twice the slower part, or it would shoot past where it wants to be.
      return way.clampLength(0, 2.1 * min(at.distanceTo(before.at) / a, next.at.distanceTo(at) / b));
    });
    const last = stops[stops.length - 1] as Stop;
    const { root, home } = this;
    const [from, goal, speed, twist] = [root.quaternion.clone(), new Quaternion(), new Vector3(), new Quaternion()];
    for (let t = 0, i = 0; t < last.when; ) {
      const dt: number = yield;
      t = min(last.when, t + dt);
      while (i < stops.length - 2 && t > (stops[i + 1] as Stop).when) i += 1;
      const [a, b, va, vb] = [stops[i] as Stop, stops[i + 1] as Stop, slope[i] as Vector3, slope[i + 1] as Vector3];
      const long = b.when - a.when;
      const u = (t - a.when) / long;
      const [u2, u3] = [u * u, u * u * u];
      root.position.copy(a.at).multiplyScalar(2 * u3 - 3 * u2 + 1).addScaledVector(va, (u3 - 2 * u2 + u) * long).addScaledVector(b.at, 3 * u2 - 2 * u3).addScaledVector(vb, (u3 - u2) * long);
      speed.copy(a.at).multiplyScalar((6 * u2 - 6 * u) / long).addScaledVector(va, 3 * u2 - 4 * u + 1).addScaledVector(b.at, (6 * u - 6 * u2) / long).addScaledVector(vb, 3 * u2 - 2 * u);
      [this.wanted, this.brake] = [a.push, a.brakes ? 1 : 0];
      if (speed.length() > 0.02 * root.position.length()) this.axis.copy(speed).normalize();
      else this.axis.copy(this.ahead);
      // It turns as something that heavy does, and lies in its bends. At both ends it is as it was.
      goal.setFromUnitVectors(this.ahead, this.axis).multiply(home.turn);
      const own = min(smoothstep(0, 1.4, t), 1 - smoothstep(last.when - 1.5, last.when - 0.2, t));
      this.roll = smoothstep(0.1, 0.9, t / last.when) * Math.PI * 2 * turns;
      goal.slerp(home.turn, 1 - own).multiply(twist.setFromAxisAngle(UP, this.roll));
      from.slerp(goal, 1 - exp(-9 * dt));
      root.quaternion.copy(from);
    }
    [this.wanted, this.brake, this.isAway, this.roll] = [IDLE, 0, false, 0];
    root.position.copy(home.at);
    root.scale.setScalar(this.size);
  }

  update(dt: number, time: number, eye: Vector3): void {
    const { root, home, fire, star, jets } = this;
    if (!this.isAway) {
      // Even when it only drifts, it is never quite still.
      const s = root.scale.x * this.long;
      root.position.copy(home.at).add(new Vector3(sin(time * 0.43) * 0.006, sin(time * 0.61 + 1) * 0.008, sin(time * 0.37 + 2) * 0.006).multiplyScalar(s));
      root.quaternion.slerp(new Quaternion().setFromAxisAngle(UP, 0).premultiply(home.turn).multiply(new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), 0.012 * sin(time * 0.5))).multiply(new Quaternion().setFromAxisAngle(UP, 0.08 * sin(time * 0.21))), 1 - exp(-3 * dt));
    }
    this.push = ease(this.push, this.wanted, this.wanted > this.push ? 6 : 3, dt);
    this.braking = ease(this.braking, this.brake * (sin(time * 23) > -0.3 ? 1 : 0.15), 18, dt);
    const nose = UP.clone().applyQuaternion(root.quaternion);
    const set = ({ material: { uniforms: u } }: Mesh<PlaneGeometry, ShaderMaterial>, on: number, way: Vector3): void => {
      (u.uTime as { value: number }).value = time;
      (u.uOn as { value: number }).value = on;
      (u.uAxis as { value: Vector3 }).value.copy(way);
    };
    set(fire, this.push, nose.clone().negate());
    const aside = new Vector3(1, 0, 0).applyQuaternion(root.quaternion);
    jets.forEach((jet, i) => { jet.visible = this.braking > 0.02; set(jet, this.braking, nose.clone().multiplyScalar(0.9).addScaledVector(aside, i ? 0.42 : -0.42).normalize()); });
    // Far away it is drawn larger than it is, or nobody could tell that it is a rocket.
    const far = root.position.distanceTo(eye);
    if (this.isAway) root.scale.setScalar(this.size * (1 + 4.2 * smoothstep(70, 900, far)));
    (star.material.uniforms.uOn as { value: number }).value = this.push * min(1, 0.35 + far / 400);
    (star.material.uniforms.uWide as { value: number }).value = max(root.scale.x * 15, far * 0.03);
  }

  /** How loud it is, from 0 to 1, for whoever is at a place. */
  shakes(eye: Vector3): number {
    return this.isAway ? this.push * exp(-max(0, this.root.position.distanceTo(eye) - 9) / 9) : 0;
  }
}

/** Enough to keep it going. */
const IDLE = 0.55;
