import {
  BufferGeometry,
  CapsuleGeometry,
  Color,
  ExtrudeGeometry,
  Group,
  InstancedMesh,
  MeshStandardMaterial,
  Object3D,
  Shape,
  SphereGeometry,
  Vector3,
} from 'three';
import { Jet } from './Jet';
import { drawing } from './matter';
import { LooseMist } from './Puffs';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

/** What bursts out when something is tapped. */
export type Sparkle = 'star' | 'heart' | 'drop' | 'leaf' | 'bead' | 'paper' | 'puff' | 'note' | 'zed' | 'bubble' | 'coin';

/** How a scene wants its bits and pieces to fly. Anything left out is up to the kind of thing they are. */
export interface Throw {
  readonly colours?: readonly string[];
  readonly count?: number;
  /** Which way they go, in world units a second. */
  readonly way?: Vector3;
  /** How far they stray from that, and from where they start. */
  readonly stray?: number;
  readonly from?: number;
  readonly size?: number;
  readonly life?: number;
  readonly gravity?: number;
}

interface Scrap {
  readonly velocity: Vector3;
  readonly spin: Vector3;
  readonly position: Vector3;
  readonly rotation: Vector3;
  readonly colour: Color;
  readonly size: number;
  readonly life: number;
  readonly gravity: number;
  age: number;
}

const LIMIT = 130;
interface Habit {
  readonly gravity: number;
  readonly drag: number;
  readonly size: number;
  /** Never touches the ground. */
  readonly floats?: boolean;
  /** Swells as it goes, like smoke. */
  readonly swells?: boolean;
  /** Always faces the reader, so that it can be read. */
  readonly faces?: boolean;
  readonly gloss?: number;
}

/** How fast something has to leave to get `far` in `life` seconds, when the air slows it down. */
export function speedFor(kind: Sparkle, far: number, life: number): number {
  const { drag } = HABITS[kind];
  return (far * drag) / (1 - Math.exp(-drag * life));
}

const HABITS: Readonly<Record<Sparkle, Habit>> = {
  star: { gravity: -4.2, drag: 1.5, size: 1 },
  heart: { gravity: -1.1, drag: 2.1, size: 1.05 },
  drop: { gravity: -7.5, drag: 0.5, size: 0.62, gloss: 0.04 },
  leaf: { gravity: -2.2, drag: 2.6, size: 1 },
  bead: { gravity: -6, drag: 1, size: 0.8 },
  paper: { gravity: -3.2, drag: 2.2, size: 0.95 },
  puff: { gravity: 0.35, drag: 2.2, size: 1, floats: true, swells: true, gloss: 1 },
  note: { gravity: 0.5, drag: 1.6, size: 1, floats: true, faces: true },
  zed: { gravity: 0.35, drag: 1.4, size: 1, floats: true, faces: true },
  bubble: { gravity: 0.7, drag: 1.8, size: 1, floats: true, gloss: 0.05 },
  coin: { gravity: -6, drag: 0.6, size: 1, gloss: 0.2 },
};

/** Water and soap film: clear in the middle, and shiny round the edge, where they reflect the room. */
function clear(material: MeshStandardMaterial, kind: 'drop' | 'bubble'): void {
  material.transparent = true;
  material.depthWrite = false;
  material.envMapIntensity = 1.5;
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <opaque_fragment>',
      `float edge = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), ${kind === 'drop' ? '1.6' : '2.6'});
      ${kind === 'bubble' ? 'outgoingLight *= 0.8 + 0.3 * cos(6.283 * (edge * 1.7 + normal.y * 0.4 + vec3(0.0, 0.33, 0.67)));' : ''}
      float glint = smoothstep(0.7, 1.6, max(outgoingLight.r, max(outgoingLight.g, outgoingLight.b)));
      diffuseColor.a = clamp(mix(${kind === 'drop' ? '0.42, 0.95' : '0.05, 0.8'}, edge) + glint, 0.0, 1.0);
      #include <opaque_fragment>`,
    );
  };
  material.customProgramCacheKey = () => kind;
}

function outline(kind: Sparkle): Shape {
  const shape = new Shape();
  if (kind === 'star') {
    for (let i = 0; i < 10; i += 1) {
      const [a, r] = [(i * Math.PI) / 5 + Math.PI / 2, i % 2 ? 0.026 : 0.054];
      if (i) shape.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      else shape.moveTo(Math.cos(a) * r, Math.sin(a) * r);
    }
  } else if (kind === 'heart') {
    shape.moveTo(0, -0.05);
    shape.bezierCurveTo(-0.09, 0.0, -0.05, 0.07, 0, 0.03);
    shape.bezierCurveTo(0.05, 0.07, 0.09, 0.0, 0, -0.05);
  } else if (kind === 'zed') {
    [[-0.05, 0.06], [0.05, 0.06], [0.05, 0.035], [-0.012, -0.035], [0.05, -0.035], [0.05, -0.06], [-0.05, -0.06], [-0.05, -0.035], [0.012, 0.035], [-0.05, 0.035]].forEach(([x = 0, y = 0], i) => (i ? shape.lineTo(x, y) : shape.moveTo(x, y)));
  } else if (kind === 'note') {
    // A quaver: a stem with a tail, and a round head added afterwards.
    [[0.022, -0.05], [0.036, -0.05], [0.036, 0.05], [0.075, 0.025], [0.075, 0.05], [0.036, 0.085], [0.022, 0.085]].forEach(([x = 0, y = 0], i) => (i ? shape.lineTo(x, y) : shape.moveTo(x, y)));
  } else if (kind === 'coin') {
    shape.absarc(0, 0, 0.05, 0, Math.PI * 2);
  } else if (kind === 'leaf') {
    shape.moveTo(0, -0.06);
    shape.quadraticCurveTo(0.05, 0, 0, 0.06);
    shape.quadraticCurveTo(-0.05, 0, 0, -0.06);
  } else {
    shape.moveTo(-0.035, -0.024);
    shape.lineTo(0.035, -0.024);
    shape.lineTo(0.035, 0.024);
    shape.lineTo(-0.035, 0.024);
  }
  shape.closePath();
  return shape;
}

function makeShape(kind: Sparkle): BufferGeometry {
  if (kind === 'bead') return new SphereGeometry(0.036, 10, 8);
  if (kind === 'drop') return new CapsuleGeometry(0.022, 0.012, 5, 10);
  if (kind === 'bubble') return new SphereGeometry(0.05, 14, 10);
  if (kind === 'puff') {
    // A handful of soft lumps, so that smoke has some shape to it.
    const lumps = [[0, 0, 0, 0.075], [0.06, 0.02, 0.01, 0.052], [-0.055, 0.025, 0.02, 0.055], [0.01, 0.062, -0.01, 0.054], [0.0, -0.04, 0.045, 0.05], [-0.02, 0.01, -0.06, 0.05]] as const;
    return mergeGeometries(lumps.map(([x, y, z, r]) => new SphereGeometry(r, 8, 6).translate(x, y, z)));
  }
  const thin = kind === 'paper' || kind === 'leaf';
  const cut = new ExtrudeGeometry(outline(kind), { depth: thin ? 0.003 : 0.014, bevelEnabled: true, bevelThickness: thin ? 0.003 : 0.01, bevelSize: thin ? 0.002 : 0.008, bevelSegments: thin ? 1 : 2, curveSegments: 6 });
  if (kind !== 'note') return cut.center();
  const head = new SphereGeometry(0.034, 10, 8).scale(1.15, 0.85, 0.7).translate(0.004, -0.05, 0.007).toNonIndexed();
  return mergeGeometries([cut, head]).center();
}

class Handful {
  readonly mesh: InstancedMesh;
  private readonly helper = new Object3D();
  private readonly mist: LooseMist | null = null;
  private scraps: Scrap[] = [];

  constructor(private readonly kind: Sparkle) {
    const material = new MeshStandardMaterial({ roughness: HABITS[kind].gloss ?? 0.5 });
    if (kind === 'drop' || kind === 'bubble') clear(material, kind);
    this.mesh = new InstancedMesh(makeShape(kind), material, LIMIT);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.visible = false;
    if (kind === 'puff' && !drawing.byHand) this.mist = new LooseMist(LIMIT);
  }

  get root(): Object3D {
    return this.mist?.mesh ?? this.mesh;
  }

  /** Water is hardly coloured at all. */
  private tint(colour: string): Color {
    const tint = new Color(colour);
    return this.kind === 'drop' ? tint.lerp(new Color('#dfe9ec'), 0.8) : tint;
  }

  throw(at: Vector3, colours: readonly string[], amount: number, power: number): void {
    const { size } = HABITS[this.kind];
    const fresh = Array.from({ length: amount }, (_, i): Scrap => {
      const angle = Math.random() * Math.PI * 2;
      const speed = (0.5 + Math.random() * 1.5) * power;
      return {
        position: at.clone().add(new Vector3(Math.cos(angle) * 0.12, Math.random() * 0.15, Math.sin(angle) * 0.12)),
        velocity: new Vector3(Math.cos(angle) * speed, (1.9 + Math.random() * 2.1) * power, Math.sin(angle) * speed * 0.6 + 0.25),
        rotation: new Vector3(Math.random() * 6, Math.random() * 6, Math.random() * 6),
        spin: new Vector3(Math.random() * 8 - 4, Math.random() * 8 - 4, Math.random() * 8 - 4),
        colour: this.tint(colours[i % colours.length] ?? '#ffffff'),
        size: (0.75 + Math.random() * 0.9) * size,
        life: 1 + Math.random() * 0.8,
        gravity: HABITS[this.kind].gravity,
        age: 0,
      };
    });
    this.scraps = [...this.scraps, ...fresh].slice(-LIMIT);
  }

  /** Lets some go in a given direction, instead of in all of them. */
  emit(at: Vector3, { colours = ['#ffffff'], count = 1, way = new Vector3(0, 0.6, 0), stray = 0.3, from = 0.05, size = 1, life = 1.2, gravity }: Throw): void {
    const habit = HABITS[this.kind];
    const dice = (): number => Math.random() * 2 - 1;
    const fresh = Array.from({ length: count }, (): Scrap => ({
      position: at.clone().add(new Vector3(dice(), dice(), dice()).multiplyScalar(from)),
      velocity: way.clone().add(new Vector3(dice(), dice(), dice()).multiplyScalar(stray)),
      rotation: habit.faces ? new Vector3(0, 0, dice() * 0.3) : new Vector3(Math.random() * 6, Math.random() * 6, Math.random() * 6),
      spin: habit.faces ? new Vector3(0, 0, dice() * 0.6) : new Vector3(dice(), dice(), dice()).multiplyScalar(habit.floats ? 1 : 5),
      colour: this.tint(colours[Math.floor(Math.random() * colours.length)] ?? '#ffffff'),
      size: size * habit.size * (0.8 + Math.random() * 0.45),
      life: life * (0.85 + Math.random() * 0.35),
      gravity: gravity ?? habit.gravity,
      age: 0,
    }));
    this.scraps = [...this.scraps, ...fresh].slice(-LIMIT);
  }

  update(dt: number): void {
    const { mist } = this;
    if (!this.scraps.length && !this.mesh.count && !mist?.mesh.visible) return;
    const { drag, floats, swells } = HABITS[this.kind];
    this.scraps = this.scraps.filter((s) => s.age < s.life);
    this.scraps.forEach((scrap, i) => {
      scrap.age += dt;
      scrap.velocity.multiplyScalar(Math.exp(-drag * dt));
      scrap.velocity.y += scrap.gravity * dt;
      scrap.position.addScaledVector(scrap.velocity, dt);
      if (!floats && scrap.position.y < 0.24 && scrap.velocity.y < 0) {
        // One little bounce, then it lies still.
        scrap.position.y = 0.24;
        const bounces = Math.abs(scrap.velocity.y) > 1;
        scrap.velocity.set(scrap.velocity.x * 0.4, bounces ? -scrap.velocity.y * 0.35 : 0, scrap.velocity.z * 0.4);
        if (!bounces) scrap.spin.set(0, 0, 0);
      }
      scrap.rotation.addScaledVector(scrap.spin, dt);
      if (mist) {
        // Smoke spreads out until it is too thin to see.
        const old = Math.min(1, scrap.age / scrap.life);
        mist.set(i, scrap.position, scrap.rotation.z, scrap.size * 0.17 * (0.5 + 1.25 * Math.sqrt(old)), scrap.colour, Math.min(1, scrap.age * 12) * (1 - old) ** 1.4 * 1.15);
        return;
      }
      this.helper.position.copy(scrap.position);
      this.helper.rotation.set(scrap.rotation.x, scrap.rotation.y, scrap.rotation.z);
      const old = Math.min(1, scrap.age / scrap.life);
      const shown = swells ? (0.45 + 1.1 * Math.sqrt(old)) * Math.min(1, (1 - old) * 2.6) : Math.min(1, (scrap.life - scrap.age) * 4);
      this.helper.scale.setScalar(scrap.size * Math.min(1, scrap.age * 14) * shown);
      this.helper.updateMatrix();
      this.mesh.setMatrixAt(i, this.helper.matrix);
      this.mesh.setColorAt(i, scrap.colour);
    });
    if (mist) return mist.show(this.scraps.length);
    this.mesh.count = this.scraps.length;
    this.mesh.visible = this.scraps.length > 0;
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }

  clear(): void {
    this.scraps = [];
    this.mist?.show(0);
    this.mesh.count = 0;
    this.mesh.visible = false;
  }
}

/** Stars, hearts, drops and leaves that fly out of whatever is tapped. */
export class Sparkles {
  readonly root = new Group();
  private readonly handfuls = new Map<Sparkle, Handful>();
  private readonly jets: Jet[] = [];
  private dripping: Jet | null = null;

  burst(at: Vector3, kinds: readonly Sparkle[], colours: readonly string[], amount: number, power = 1): void {
    const each = Math.max(1, Math.round(amount / kinds.length));
    for (const kind of kinds) this.handful(kind).throw(at, colours, each, power);
  }

  /** Shows the graphics chip one tiny bit of everything, out of sight, so that nothing has to be got ready in the middle of a scene. */
  warmUp(): void {
    const under = new Vector3(0, -4, 0);
    for (const kind of Object.keys(HABITS) as Sparkle[]) this.emit(kind, under, { size: 0.01, life: 0.3, way: new Vector3(), stray: 0, gravity: 0 });
    const jet = this.jet();
    jet.from.copy(under);
    jet.to.copy(under).x += 0.1;
    jet.wide = 0.001;
    jet.on = true;
    // One frame is enough. After that it runs dry.
    this.dripping = jet;
  }

  /** A stream of water that nobody is using. Turn it `on`, then off again, and it runs dry by itself. */
  jet(): Jet {
    const free = this.jets.find((jet) => !jet.isRunning);
    if (free) return free;
    const jet = new Jet();
    this.jets.push(jet);
    this.root.add(jet.mesh);
    return jet;
  }

  emit(kind: Sparkle, at: Vector3, how: Throw = {}): void {
    this.handful(kind).emit(at, how);
  }

  private handful(kind: Sparkle): Handful {
    const known = this.handfuls.get(kind);
    if (known) return known;
    const made = new Handful(kind);
    this.handfuls.set(kind, made);
    this.root.add(made.root);
    return made;
  }

  update(dt: number): void {
    for (const handful of this.handfuls.values()) handful.update(dt);
    for (const jet of this.jets) if (jet.isRunning) jet.update(dt);
    if (this.dripping?.reached) {
      this.dripping.on = false;
      this.dripping = null;
    }
  }

  clear(): void {
    for (const handful of this.handfuls.values()) handful.clear();
    for (const jet of this.jets) jet.on = false;
  }
}
