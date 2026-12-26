import { BufferGeometry, CatmullRomCurve3, Color, CylinderGeometry, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, NormalBlending, ShaderMaterial, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { Glow } from './Glow';
import { tame } from './look';
import { CLOSE } from './Pip';

const { atan2, cos, max, min, PI, sin, sqrt } = Math;
const G = 9.81;
/** The numbers are in studio/shots/copter.py: the middle of both rotors, the arm that the winch hangs on, the door, and the seat of the pilot. */
const [HEAD, TAIL] = [new Vector3(0, 2.76, 0), new Vector3(0.43, 2.38, -6.53)];
const [WINCH, DOOR] = [new Vector3(-1.02, 1.88, 0.92), new Vector3(-0.50, 0.95, 0.92)];
/** Turns a second, and how large they are. */
const [ROTOR, WHIRL] = [{ turns: 5.4, radius: 5.6, blades: 4 }, { turns: 26, radius: 1.08, blades: 4 }];

/** What is left of blades that go round five times a second: a veil, that is thicker where a blade has just been. */
function veil({ radius, blades }: { readonly radius: number; readonly blades: number }, light: Color, cone: number): Mesh<BufferGeometry, ShaderMaterial> {
  const [n, at, uv, faces]: [number, number[], number[], number[]] = [72, [], [], []];
  for (let i = 0; i <= n; i += 1) for (const r of [0.13, 1]) { const a = (i / n) * PI * 2; at.push(sin(a) * r * radius, r * radius * cone, cos(a) * r * radius); uv.push(r, a); }
  for (let i = 0; i < n; i += 1) { const k = i * 2; faces.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); }
  const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2));
  shape.setIndex(faces);
  const mesh = new Mesh(shape, new ShaderMaterial({
    transparent: true, depthWrite: false, blending: NormalBlending, toneMapped: false, side: DoubleSide, uniforms: { uTurn: { value: 0 }, uLight: { value: light } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      uniform float uTurn; uniform vec3 uLight; varying vec2 vAt;
      void main() {
        // How long ago a blade was here, as a share of the time until the next one comes.
        float ago = fract((vAt.y - uTurn) * ${(blades / (PI * 2)).toFixed(5)});
        float seen = 0.05 + 0.24 * (1.0 - smoothstep(0.38, 0.46, ago)) * smoothstep(0.0, 0.07, ago);
        float tip = smoothstep(0.925, 0.935, vAt.x) * (1.0 - smoothstep(0.975, 0.985, vAt.x));
        float solid = seen * smoothstep(0.13, 0.22, vAt.x) * (1.0 - smoothstep(0.985, 1.0, vAt.x)) * mix(1.0, 0.72, vAt.x);
        gl_FragColor = vec4(mix(vec3(0.035, 0.035, 0.040), vec3(0.32, 0.17, 0.02), tip) * uLight, solid * (1.0 - 0.25 * tip));
      }`,
  }));
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return mesh;
}

export interface Flight {
  readonly pace: number;
  readonly speedsUp: number;
  readonly brakes: number;
}

/**
 * The rescue helicopter. It hangs on its rotor, and can only go somewhere by leaning that way: forwards to get faster, back to stop, and to the
 * side in a bend. From its winch hangs a cable, and whoever hangs on that swings.
 */
export class Copter {
  readonly root = new Group();
  readonly body = new Group();
  readonly tall = 3.2;
  private readonly head: Object3D;
  private readonly tail: Object3D;
  private readonly veils: readonly Mesh<BufferGeometry, ShaderMaterial>[];
  private readonly cable: Mesh;
  private readonly lamps: readonly [Glow, Glow, Glow];
  private yaw: Spring = still(0);
  private face = 0;
  private lean: readonly [Spring, Spring] = [still(0), still(0)];
  /** Where it would be if the air were quite still. */
  private readonly at = new Vector3();
  private readonly was = new Vector3();
  private readonly speed = new Vector3();
  private readonly push = new Vector3();
  private turned = 0;
  /** How much cable is out, in metres, and what hangs at the end of it. */
  out = 0.45;
  private wasOut = 0.45;
  readonly hook = new Vector3();
  private readonly swings = new Vector3();
  /** The end of the cable is held by somebody who stands on the ground at this height. */
  ground: number | null = null;

  constructor({ scene }: GLTF, sunlight: Color) {
    const find = (name: string): Object3D => { const o = scene.getObjectByName(name); if (!o) throw new Error(`The helicopter has no ${name}`); return o; };
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (from.name.startsWith('glass')) {
        part.material = Object.assign(new MeshPhysicalMaterial(), { name: 'glass', color: new Color(0.02, 0.03, 0.03), roughness: 0.03, metalness: 0, transparent: true, opacity: 0.30, depthWrite: false, envMapIntensity: 1.4, side: DoubleSide });
        part.castShadow = false;
        part.renderOrder = 3;
        part.layers.set(CLOSE);
        return;
      }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      from.side = DoubleSide;
      tame(from, 8);
    });
    this.head = find('head-joint');
    this.tail = find('tail-joint');
    // It hangs on its rotor, so that is what it leans about.
    scene.position.copy(HEAD).negate();
    this.body.add(scene);
    this.body.position.copy(HEAD);
    this.veils = [veil(ROTOR, sunlight, 0.045), veil(WHIRL, sunlight, 0)];
    this.veils[0]!.position.set(0, 0.10, 0);
    this.veils[1]!.position.copy(TAIL).sub(HEAD);
    this.veils[1]!.rotation.z = -PI / 2;
    this.lamps = [[RED_, -0.60, 0.99, -1.40], [GREEN, 0.60, 0.99, -1.40], [WHITE, 0, 0.60, 2.98]].map(([colour, x, y, z]) => { const glow = new Glow(colour as Color, colour === WHITE ? 3.2 : 1.6, 0.6); glow.mesh.position.set(x as number, y as number, z as number).sub(HEAD); this.body.add(glow.mesh); return glow; }) as unknown as [Glow, Glow, Glow];
    this.body.add(...this.veils);
    this.root.add(this.body);
    this.root.rotation.order = 'YXZ';
    this.cable = new Mesh(new CylinderGeometry(0.011, 0.011, 1, 6, 1).translate(0, -0.5, 0), Object.assign(new MeshStandardMaterial(), { name: 'cable', color: new Color(0.30, 0.30, 0.31), roughness: 0.35, metalness: 0.8 }));
    this.cable.castShadow = true;
    this.cable.frustumCulled = false;
  }

  /** The cable is not part of it: it hangs in the world. */
  get rope(): Mesh {
    return this.cable;
  }

  get place(): Vector3 {
    return this.at;
  }

  get facing(): number {
    return this.yaw.at;
  }

  /** How fast it goes, and how far it leans: forwards, and to its left. */
  get leaning(): readonly [number, number] {
    return [this.lean[0].at, -this.lean[1].at];
  }

  stand(at: Vector3, yaw: number): void {
    this.at.copy(at);
    this.was.copy(at);
    this.speed.set(0, 0, 0);
    this.push.set(0, 0, 0);
    [this.yaw, this.face] = [still(yaw), yaw];
    this.lean = [still(0), still(0)];
    this.pose(0);
    this.hook.copy(this.winch).y -= this.out;
    this.wasOut = this.out;
    this.swings.set(0, 0, 0);
  }

  /** Something on it, where it is now. As it would be if it stood on its wheels at the origin. */
  on(x: number, y: number, z: number): Vector3 {
    return this.body.localToWorld(new Vector3(x, y, z).sub(HEAD));
  }

  get winch(): Vector3 { return this.on(...WINCH.toArray()); }
  get door(): Vector3 { return this.on(...DOOR.toArray()); }

  /** Turns to look another way, wherever it is. */
  turn(yaw: number): void {
    this.face = this.yaw.at + atan2(sin(yaw - this.yaw.at), cos(yaw - this.yaw.at));
  }

  /** Along a line through the air. It speeds up and slows down as gently as somebody who has a passenger on a rope. */
  *fly(points: readonly Vector3[], { pace, speedsUp, brakes }: Flight, looks?: (share: number) => number): Script {
    const line = new CatmullRomCurve3([this.at.clone(), ...points], false, 'centripetal');
    line.arcLengthDivisions = 300;
    const total = line.getLength();
    let [s, speed, push] = [0, 0, 0];
    while (s < total - 0.01) {
      const dt: number = yield;
      const left = total - s;
      const goal = min(pace, sqrt(2 * brakes * left) * 0.96 + 0.02);
      // It cannot lean at once, so it cannot push at once either.
      push = ease(push, clamp((goal - speed) * 3, -brakes * 1.3, speedsUp), 2.6, dt);
      speed = max(0.03, speed + push * dt);
      if (speed > goal) speed = max(goal, speed - brakes * 0.9 * dt);
      s = min(total, s + speed * dt);
      this.at.copy(line.getPointAt(s / total));
      if (looks) this.turn(looks(s / total));
    }
  }

  private pose(time: number): void {
    const { root, body, at, yaw, lean } = this;
    // Nothing hangs quite still in the air.
    root.position.set(at.x + 0.10 * sin(time * 0.73) + 0.04 * sin(time * 1.9), at.y + 0.09 * sin(time * 0.91 + 1), at.z + 0.10 * sin(time * 0.57 + 2));
    root.rotation.set(0, yaw.at + 0.018 * sin(time * 0.67), 0);
    body.rotation.set(lean[0].at + 0.010 * sin(time * 1.1), 0, lean[1].at + 0.013 * sin(time * 0.83 + 1));
    root.updateMatrixWorld(true);
  }

  update(dt: number, time: number): void {
    const { at, was, speed, push } = this;
    // What pushes it is the change of its speed, and the wind of its own flight.
    const now = at.clone().sub(was).divideScalar(max(dt, 1e-4)).clampLength(0, 40);
    was.copy(at);
    push.lerp(now.clone().sub(speed).divideScalar(max(dt, 1e-3)).clampLength(0, 9), 1 - Math.exp(-5 * dt));
    speed.copy(now);
    this.yaw = pull(this.yaw, this.face, 1.9, 0.9, dt);
    const up = push.clone().addScaledVector(speed, 0.16).add(new Vector3(0, G, 0)).applyAxisAngle(new Vector3(0, 1, 0), -this.yaw.at);
    this.lean = [pull(this.lean[0], clamp(atan2(up.z, up.y), -0.42, 0.42), 3.4, 0.75, dt), pull(this.lean[1], clamp(-atan2(up.x, up.y), -0.5, 0.5), 3.4, 0.75, dt)];
    this.pose(time);
    this.turned = (this.turned + dt) % 1000;
    [ROTOR, WHIRL].forEach(({ turns }, i) => ((this.veils[i] as Mesh<BufferGeometry, ShaderMaterial>).material.uniforms.uTurn as { value: number }).value = (this.turned * turns * PI * 2) % (PI * 2));
    this.head.rotation.y = this.turned * ROTOR.turns * PI * 2;
    this.tail.rotation.x = -this.turned * WHIRL.turns * PI * 2;
    const [red, green, white] = this.lamps;
    red.strength = green.strength = 0.32;
    // A lamp under its nose blinks once a second, as they do.
    white.strength = this.turned % 1.1 < 0.07 ? 1.1 : 0;
    this.hang(dt);
  }

  /** The end of the cable: it falls, the wind of the rotor pushes it about, and the cable never gets longer than it is. */
  private hang(dt: number): void {
    const { hook, swings, out, wasOut, cable } = this;
    const top = this.winch;
    // How fast the winch lets it out just now.
    const pays = (out - wasOut) / max(dt, 1e-4);
    this.wasOut = out;
    for (let left = dt; left > 0; left -= 1 / 240) {
      const step = min(left, 1 / 240);
      swings.y -= G * step;
      swings.multiplyScalar(1 - 0.22 * step);
      hook.addScaledVector(swings, step);
      const line = hook.clone().sub(top);
      const long = line.length();
      const most = out - pays * (left - step);
      if (long > most) {
        line.divideScalar(long);
        hook.copy(top).addScaledVector(line, most);
        // It is reeled in, or let out, along the cable, and swings across it.
        const along = swings.dot(line);
        if (along > pays) swings.addScaledVector(line, pays - along);
      }
      if (this.ground !== null && hook.y < this.ground) {
        hook.y = this.ground;
        swings.set(swings.x * (1 - 12 * step), max(0, swings.y), swings.z * (1 - 12 * step));
      }
    }
    const line = hook.clone().sub(top);
    cable.position.copy(top);
    cable.scale.set(1, max(0.01, line.length()), 1);
    cable.quaternion.setFromUnitVectors(new Vector3(0, -1, 0), line.normalize());
  }

  /** What hangs at its cable moves this fast. */
  get swinging(): Vector3 {
    return this.swings;
  }
}
const [RED_, GREEN, WHITE] = [new Color(1, 0.04, 0.02), new Color(0.04, 1, 0.25), new Color(1, 0.97, 0.90)];
