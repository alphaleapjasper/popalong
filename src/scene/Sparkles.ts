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

/** What bursts out when something is tapped. */
export type Sparkle = 'star' | 'heart' | 'drop' | 'leaf' | 'bead' | 'paper';

interface Scrap {
  readonly velocity: Vector3;
  readonly spin: Vector3;
  readonly position: Vector3;
  readonly rotation: Vector3;
  readonly colour: Color;
  readonly size: number;
  readonly life: number;
  age: number;
}

const LIMIT = 90;
const HABITS: Readonly<Record<Sparkle, { readonly gravity: number; readonly drag: number; readonly size: number }>> = {
  star: { gravity: -4.2, drag: 1.5, size: 1 },
  heart: { gravity: -1.1, drag: 2.1, size: 1.05 },
  drop: { gravity: -7.5, drag: 0.5, size: 0.8 },
  leaf: { gravity: -2.2, drag: 2.6, size: 1 },
  bead: { gravity: -6, drag: 1, size: 0.8 },
  paper: { gravity: -3.2, drag: 2.2, size: 0.95 },
};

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
  if (kind === 'drop') return new CapsuleGeometry(0.022, 0.03, 4, 8);
  const thin = kind === 'paper' || kind === 'leaf';
  return new ExtrudeGeometry(outline(kind), { depth: thin ? 0.003 : 0.014, bevelEnabled: true, bevelThickness: thin ? 0.003 : 0.01, bevelSize: thin ? 0.002 : 0.008, bevelSegments: thin ? 1 : 2, curveSegments: 6 }).center();
}

class Handful {
  readonly mesh: InstancedMesh;
  private readonly helper = new Object3D();
  private scraps: Scrap[] = [];

  constructor(private readonly kind: Sparkle) {
    const material = new MeshStandardMaterial({ roughness: kind === 'drop' ? 0.1 : 0.35, emissive: '#ffffff', emissiveIntensity: 0 });
    this.mesh = new InstancedMesh(makeShape(kind), material, LIMIT);
    this.mesh.frustumCulled = false;
    this.mesh.count = 0;
    this.mesh.visible = false;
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
        colour: new Color(colours[i % colours.length] ?? '#ffffff'),
        size: (0.75 + Math.random() * 0.9) * size,
        life: 1 + Math.random() * 0.8,
        age: 0,
      };
    });
    this.scraps = [...this.scraps, ...fresh].slice(-LIMIT);
  }

  update(dt: number): void {
    if (!this.scraps.length && !this.mesh.count) return;
    const { gravity, drag } = HABITS[this.kind];
    this.scraps = this.scraps.filter((s) => s.age < s.life);
    this.scraps.forEach((scrap, i) => {
      scrap.age += dt;
      scrap.velocity.multiplyScalar(Math.exp(-drag * dt));
      scrap.velocity.y += gravity * dt;
      scrap.position.addScaledVector(scrap.velocity, dt);
      if (scrap.position.y < 0.24 && scrap.velocity.y < 0) {
        // One little bounce, then it lies still.
        scrap.position.y = 0.24;
        const bounces = Math.abs(scrap.velocity.y) > 1;
        scrap.velocity.set(scrap.velocity.x * 0.4, bounces ? -scrap.velocity.y * 0.35 : 0, scrap.velocity.z * 0.4);
        if (!bounces) scrap.spin.set(0, 0, 0);
      }
      scrap.rotation.addScaledVector(scrap.spin, dt);
      this.helper.position.copy(scrap.position);
      this.helper.rotation.set(scrap.rotation.x, scrap.rotation.y, scrap.rotation.z);
      this.helper.scale.setScalar(scrap.size * Math.min(1, scrap.age * 14) * Math.min(1, (scrap.life - scrap.age) * 4));
      this.helper.updateMatrix();
      this.mesh.setMatrixAt(i, this.helper.matrix);
      this.mesh.setColorAt(i, scrap.colour);
    });
    this.mesh.count = this.scraps.length;
    this.mesh.visible = this.scraps.length > 0;
    this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }

  clear(): void {
    this.scraps = [];
    this.mesh.count = 0;
    this.mesh.visible = false;
  }
}

/** Stars, hearts, drops and leaves that fly out of whatever is tapped. */
export class Sparkles {
  readonly root = new Group();
  private readonly handfuls = new Map<Sparkle, Handful>();

  burst(at: Vector3, kinds: readonly Sparkle[], colours: readonly string[], amount: number, power = 1): void {
    const each = Math.max(1, Math.round(amount / kinds.length));
    for (const kind of kinds) this.handful(kind).throw(at, colours, each, power);
  }

  private handful(kind: Sparkle): Handful {
    const known = this.handfuls.get(kind);
    if (known) return known;
    const made = new Handful(kind);
    this.handfuls.set(kind, made);
    this.root.add(made.mesh);
    return made;
  }

  update(dt: number): void {
    for (const handful of this.handfuls.values()) handful.update(dt);
  }

  clear(): void {
    for (const handful of this.handfuls.values()) handful.clear();
  }
}
