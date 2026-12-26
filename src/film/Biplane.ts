import { CatmullRomCurve3, Color, DoubleSide, Group, Mesh, MeshPhysicalMaterial, NormalBlending, PlaneGeometry, ShaderMaterial, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { tame } from './look';
import { CLOSE } from './Pip';

const { atan, atan2, cos, exp, max, min, PI, sin } = Math;
const G = 9.81;
const RAD = PI / 180;
/** The numbers are in studio/shots/biplane.py: the propeller, how large it is, a wheel, and how far its nose points up while its tail is on the ground. */
const [HUB, REACH, ROUND, SQUATS] = [new Vector3(0, 1.38, 1.86), 1.24, 0.36, 11.2 * RAD];
/** What it turns about in the air: where its weight is. */
const HEART = 1.42;

export interface Way {
  /** How fast it wants to go, in metres a second, after this share of the way. */
  readonly pace: (share: number) => number;
  readonly speedsUp: number;
  readonly brakes: number;
  /** Its tail stays down, as after a landing. */
  readonly low?: boolean;
}

/** What is left of a propeller that turns: two soft shadows that chase each other, and the sun in them. */
function whirl(light: Color): Mesh<PlaneGeometry, ShaderMaterial> {
  const mesh = new Mesh(new PlaneGeometry(2 * REACH, 2 * REACH), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: NormalBlending, toneMapped: false, side: DoubleSide, uniforms: { uTurn: { value: 0 }, uFast: { value: 0 }, uLight: { value: light } },
    vertexShader: 'varying vec2 vAt; void main() { vAt = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: /* glsl */ `
      uniform float uTurn, uFast; uniform vec3 uLight; varying vec2 vAt;
      void main() {
        float r = length(vAt);
        if (r > 1.0) discard;
        // How long ago a blade was here, as a share of the time until the next one comes.
        float ago = fract((atan(vAt.y, vAt.x) - uTurn) * 0.3183099);
        float smear = mix(0.17, 0.62, uFast);
        float blade = smoothstep(0.0, 0.05, ago) * (1.0 - smoothstep(smear * 0.45, smear, ago));
        // It is widest in the middle, and thin at its ends.
        float wide = smoothstep(0.05, 0.16, r) * (1.0 - smoothstep(0.93, 1.0, r)) * mix(1.0, 0.62, r);
        float tip = smoothstep(0.86, 0.875, r) * (1.0 - smoothstep(0.945, 0.96, r));
        float solid = (0.045 + mix(0.50, 0.20, uFast) * blade) * wide;
        float shine = pow(max(0.0, cos(atan(vAt.y, vAt.x) * 2.0 - 0.9)), 26.0) * smoothstep(0.15, 0.5, r) * (1.0 - smoothstep(0.8, 1.0, r));
        vec3 colour = mix(vec3(0.15, 0.062, 0.022), vec3(0.40, 0.25, 0.05), tip * 0.7) * uLight * 0.42 + uLight * shine * 0.35;
        gl_FragColor = vec4(colour, min(0.85, solid + shine * 0.07));
      }`,
  }));
  mesh.position.copy(HUB);
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return mesh;
}

/**
 * A small plane with two wings. On the ground it rolls on two wheels with its tail down. In the air it goes where its wings pull it: to fly a bend it
 * has to lean into it, exactly as far as its speed asks for, and its flaps move before it does.
 */
export class Biplane {
  readonly root = new Group();
  readonly body = new Group();
  readonly tall = 2.9;
  /** For whoever sits in it. */
  readonly pushes = { ahead: 0 };
  speed = 0;
  /** How hard its engine works: 0 is ticking over, and 1 is everything it has. */
  power = 0;
  /** How strongly it rocks its wings to say goodbye. */
  rocks = 0;
  private readonly parts: Readonly<Record<'left' | 'right' | 'tilt' | 'steer', Object3D>>;
  private readonly wheels: readonly Object3D[];
  private readonly prop: Mesh<PlaneGeometry, ShaderMaterial>;
  private yaw = 0;
  private pitch: Spring = still(-SQUATS);
  private roll: Spring = still(0);
  private readonly goal = { pitch: -SQUATS, roll: 0 };
  private bounce: Spring = still(0);
  private readonly flaps = { roll: 0, pitch: 0, yaw: 0 };
  private flying = 0;
  private rolled = 0;
  private turned = 0;
  private works = 0;
  private rocked = 0;
  private turns = 0;

  constructor({ scene }: GLTF, sunlight: Color) {
    const find = (name: string): Object3D => { const o = scene.getObjectByName(name); if (!o) throw new Error(`The plane has no ${name}`); return o; };
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = true;
      part.frustumCulled = false;
      const from = part.material as MeshStandardMaterial;
      if (from.name.startsWith('glass')) {
        part.material = Object.assign(new MeshPhysicalMaterial(), { name: 'glass', color: new Color(0.02, 0.03, 0.03), roughness: 0.03, metalness: 0, transparent: true, opacity: 0.16, depthWrite: false, envMapIntensity: 1.4, side: DoubleSide });
        part.castShadow = false;
        part.renderOrder = 3;
        part.layers.set(CLOSE);
        return;
      }
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      from.envMapIntensity = 1.15;
      tame(from, 8);
    });
    this.parts = { left: find('flap-left'), right: find('flap-right'), tilt: find('tilt-joint'), steer: find('steer-joint') };
    this.wheels = [find('wheel-left'), find('wheel-right')];
    this.prop = whirl(sunlight);
    this.body.add(scene, this.prop);
    this.body.rotation.order = 'YXZ';
    this.root.add(this.body);
  }

  get place(): Vector3 { return this.root.position; }
  get facing(): number { return this.yaw; }
  get tilt(): number { return this.roll.at; }
  /** Whether its wheels are off the ground. */
  get isUp(): boolean { return this.root.position.y > 0.05; }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.yaw = yaw;
    [this.speed, this.power, this.rocks, this.flying, this.turns] = [0, 0, 0, 0, 0];
    [this.pitch, this.roll] = [still(-SQUATS), still(0)];
    Object.assign(this.goal, { pitch: -SQUATS, roll: 0 });
  }

  /** Something on it, where it is now. As it would be if it lay level on its wheels at the origin. */
  on(x: number, y: number, z: number): Vector3 {
    return this.body.localToWorld(new Vector3(x, y, z));
  }

  /** Along a line, on the ground and through the air. It keeps whatever speed it has at the end. */
  *go(points: readonly Vector3[], { pace, speedsUp, brakes, low = false }: Way, isFirst = false): Script {
    const line = new CatmullRomCurve3(isFirst ? [...points] : [this.root.position.clone(), ...points], false, 'centripetal');
    line.arcLengthDivisions = 500;
    const total = line.getLength();
    const way = (s: number): Vector3 => line.getTangentAt(clamp(s / total));
    const turn = (a: Vector3, b: Vector3): number => { const d = atan2(b.x, b.z) - atan2(a.x, a.z); return atan2(sin(d), cos(d)); };
    if (isFirst) { const first = way(0); this.yaw = atan2(first.x, first.z); }
    for (let s = 0; s < total - 0.01; ) {
      const dt: number = yield;
      const share = s / total;
      const push = clamp((pace(share) - this.speed) * 3, -brakes, speedsUp);
      this.speed = max(0.12, this.speed + push * dt);
      this.pushes.ahead = ease(this.pushes.ahead, push, 5, dt);
      s = min(total, s + this.speed * dt);
      this.root.position.copy(line.getPointAt(s / total));
      if (this.root.position.y < 0.02) this.root.position.y = 0;
      const now = way(s);
      this.yaw = atan2(now.x, now.z);
      this.rolled += (this.speed * dt) / ROUND;
      // The pilot looks ahead: the plane begins to lean before the bend begins.
      const [here, soon] = [s + this.speed * 0.28, s + this.speed * 0.28 + 3];
      const bend = soon < total ? turn(way(here), way(soon)) / 3 : 0;
      this.turns = ease(this.turns, bend * this.speed, 6, dt);
      const climb = atan2(now.y, Math.hypot(now.x, now.z));
      if (this.isUp) {
        // Slow wings have to meet the air at a steeper angle to carry as much.
        const lift = clamp(2.2 * (24 / max(12, this.speed)) ** 2, 1.5, 9.5) * RAD;
        this.goal.roll = -clamp(atan((this.speed * this.speed * bend) / G), -1.05, 1.05);
        // Just above the ground it lifts its nose, and lets itself down on all three wheels.
        const flare = low ? 6.5 * RAD * (1 - smoothstep(0.4, 2.6, this.root.position.y)) : 0;
        this.goal.pitch = -(climb + lift * (1 + 0.6 * (1 - cos(this.goal.roll))) + flare);
      } else {
        this.goal.roll = clamp((this.speed * this.speed * bend) / G, -0.5, 0.5) * 0.10;
        this.goal.pitch = -SQUATS * (low ? 1 - 0.25 * smoothstep(9, 15, this.speed) : 1 - 0.86 * smoothstep(7, 11.5, this.speed));
      }
    }
  }

  /** What the ground does to it when it comes down on it. */
  bump(strong: number): void {
    this.bounce = { at: this.bounce.at, speed: this.bounce.speed - strong };
  }

  update(dt: number, time: number): void {
    const { root, body, goal, flaps, parts, speed } = this;
    this.flying = ease(this.flying, this.isUp ? 1 : 0, this.isUp ? 3.5 : 9, dt);
    this.works = ease(this.works, this.power, 2.4, dt);
    const { flying, works } = this;
    // Its wings swing to and fro, and the air holds them back.
    this.rocked = ease(this.rocked, this.rocks, 3, dt);
    const rock = this.rocked * 0.50 * sin(time * 4.4);
    const [wasRoll, wasPitch] = [this.roll, this.pitch];
    this.roll = pull(this.roll, goal.roll + rock, flying > 0.5 ? 4.6 : 7, 0.85, dt);
    this.pitch = pull(this.pitch, goal.pitch, flying > 0.5 ? 4.2 : 5.5, 0.8, dt);
    this.bounce = pull(this.bounce, 0, 17, 0.28, dt);
    // Grass is never quite even, and air is not either.
    const rough = (1 - flying) * min(1, speed / 7);
    const jolt = rough * (0.012 * sin(root.position.x * 2.1 + root.position.z * 1.3) + 0.008 * sin(root.position.x * 5.3 - root.position.z * 3.1));
    const shiver = 0.0016 * (1 + works * 1.4);
    body.rotation.set(this.pitch.at + jolt * 0.7 + shiver * 0.4 * sin(time * 53) + flying * 0.010 * sin(time * 1.3), this.yaw + flying * 0.014 * sin(time * 0.9 + 1), this.roll.at + rough * 0.010 * sin(root.position.x * 3.7 + root.position.z * 2.2) + shiver * sin(time * 47 + 1) + flying * 0.016 * sin(time * 1.7 + 2));
    // On the ground it stands on its wheels. In the air it turns about its own weight.
    body.position.set(0, HEART * flying + jolt + max(-0.10, this.bounce.at), 0).sub(new Vector3(0, HEART * flying, 0).applyEuler(body.rotation));
    root.updateMatrixWorld(true);
    // Its flaps push first, and then it turns.
    flaps.roll = ease(flaps.roll, clamp((goal.roll + rock - wasRoll.at) * 1.5 + (this.roll.speed - wasRoll.speed) * 0.02, -0.42, 0.42), 11, dt);
    flaps.pitch = ease(flaps.pitch, clamp((goal.pitch - wasPitch.at) * 1.9 - (flying < 0.5 && speed < 9 ? 0.26 : 0) - flying * 0.10 * (1 - cos(this.roll.at)) * 4, -0.42, 0.36), 10, dt);
    flaps.yaw = ease(flaps.yaw, clamp(this.turns * (flying > 0.5 ? 0.35 : 0.9), -0.45, 0.45), 8, dt);
    parts.left.rotation.x = flaps.roll;
    parts.right.rotation.x = -flaps.roll;
    parts.tilt.rotation.x = -flaps.pitch;
    parts.steer.rotation.y = -flaps.yaw;
    for (const wheel of this.wheels) wheel.rotation.x = this.rolled % (PI * 2);
    // In a film, something that turns this quickly seems to creep.
    this.turned = (this.turned + dt * (3.1 + 9 * works)) % (PI * 200);
    const { uTurn, uFast } = this.prop.material.uniforms as { uTurn: { value: number }; uFast: { value: number } };
    uTurn.value = this.turned;
    uFast.value = 1 - exp(-0.35 - works * 2.4);
    if (!speed) this.pushes.ahead = ease(this.pushes.ahead, 0, 4, dt);
  }
}
