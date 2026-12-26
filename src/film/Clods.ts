import { DynamicDrawUsage, Euler, IcosahedronGeometry, InstancedMesh, Matrix4, Quaternion, Vector3, type MeshStandardMaterial } from 'three';

const { abs, cos, hypot, max, min, PI, random, sin } = Math;
const G = 9.81;

/** Something that clods fall on: how high it is at a place, or nothing where it is not, and what it does with them. */
export interface Catcher {
  height(at: Vector3): number | null;
  /** Cubic metres land there. If it keeps them, the clod is gone. */
  take?(at: Vector3, much: number): boolean;
}

interface Clod {
  readonly at: Vector3;
  readonly speed: Vector3;
  readonly turn: Quaternion;
  readonly spin: Vector3;
  size: number;
  /** Cubic metres that it stands for: more than it is itself, for all the crumbs round it. */
  much: number;
  /** Seconds that it has lain still. Below 0 it is in the air. */
  rests: number;
  life: number;
}

/** A broken lump of clay: a ball that has been cut flat here and there. */
function lump(): IcosahedronGeometry {
  const shape = new IcosahedronGeometry(1, 1);
  const at = shape.getAttribute('position');
  const cuts = Array.from({ length: 10 }, (_, i) => { const [a, b] = [i * 2.399, Math.acos(1 - (2 * (i + 0.5)) / 10)]; return { way: new Vector3(sin(b) * cos(a), cos(b), sin(b) * sin(a)), far: 0.58 + 0.32 * abs(sin(i * 7.3 + 1)) }; });
  const v = new Vector3();
  for (let i = 0; i < at.count; i += 1) {
    v.fromBufferAttribute(at, i);
    let k = 1;
    for (const { way, far } of cuts) { const d = v.dot(way); if (d > far) k = min(k, far / d); }
    v.multiplyScalar(k * (1 + 0.05 * sin(v.x * 13) * sin(v.z * 11 + v.y * 7)));
    at.setXYZ(i, v.x, v.y * 0.86, v.z);
  }
  shape.computeVertexNormals();
  return shape;
}

/** Clods of earth that fall, break up a little, roll, and come to rest. */
export class Clods {
  readonly mesh: InstancedMesh<IcosahedronGeometry, MeshStandardMaterial>;
  private readonly all: Clod[];
  private next = 0;
  private busy = 0;
  readonly catchers: Catcher[] = [];
  /** Called when a big one hits something: how hard. */
  onLand: ((at: Vector3, hard: number) => void) | null = null;

  constructor(material: MeshStandardMaterial, most = 320) {
    const own = material.clone();
    own.vertexColors = false;
    own.color.setScalar(0.74);
    own.normalScale.setScalar(0.8);
    this.mesh = new InstancedMesh(lump(), own, most);
    this.mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.all = Array.from({ length: most }, () => ({ at: new Vector3(0, -50, 0), speed: new Vector3(), turn: new Quaternion(), spin: new Vector3(), size: 0, much: 0, rests: 0, life: 0 }));
  }

  throw(at: Vector3, speed: Vector3, size: number, much = 0, stray = 0.5): void {
    const c = this.all[this.next] as Clod;
    this.next = (this.next + 1) % this.all.length;
    c.at.copy(at);
    c.speed.copy(speed).add(new Vector3((random() - 0.5) * stray, (random() - 0.5) * stray, (random() - 0.5) * stray));
    c.turn.setFromEuler(new Euler(random() * 6, random() * 6, random() * 6));
    c.spin.set((random() - 0.5) * 7, (random() - 0.5) * 7, (random() - 0.5) * 7);
    [c.size, c.much, c.rests, c.life] = [size, much, -1, 5 + random() * 5];
    this.busy = 12;
  }

  update(dt: number): void {
    this.mesh.visible = this.busy > 0;
    if (this.busy <= 0) return;
    this.busy -= dt;
    const [turn, grown, as, axis] = [new Quaternion(), new Vector3(), new Matrix4(), new Vector3()];
    this.all.forEach((c, i) => {
      if (c.size > 0) {
        if (c.rests < 0) this.fly(c, dt);
        else if ((c.rests += dt) > c.life) c.size = max(0, c.size - dt * 0.05);
        const fast = c.spin.length();
        if (c.rests < 0 && fast > 0.01) c.turn.premultiply(turn.setFromAxisAngle(axis.copy(c.spin).divideScalar(fast), fast * dt));
      }
      this.mesh.setMatrixAt(i, as.compose(c.at, c.turn, grown.set(1.25 - (i % 5) * 0.11, 0.62 + (i % 7) * 0.07, 0.85 + (i % 3) * 0.14).multiplyScalar(max(1e-5, c.size))));
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  private fly(c: Clod, dt: number): void {
    c.speed.y -= G * dt;
    c.at.addScaledVector(c.speed, dt);
    if (c.at.y < -4) { c.size = 0; return; }
    if (c.speed.y > 0) return;
    for (const catcher of this.catchers) {
      const high = catcher.height(c.at);
      // It has to come from above. Whoever is beside a wall does not land on top of it.
      if (high === null || c.at.y > high + c.size * 0.4 || c.at.y < high - 0.35) continue;
      const hard = -c.speed.y;
      if (hard > 2.2 && c.size > 0.05) this.onLand?.(c.at, hard);
      if (catcher.take?.(c.at, c.much)) { c.size = 0; return; }
      c.much = 0;
      c.at.y = high + c.size * 0.4;
      c.speed.set(c.speed.x * 0.5, hard * 0.12, c.speed.z * 0.5);
      const along = hypot(c.speed.x, c.speed.z);
      // It rolls as far as it is pushed.
      c.spin.set(c.speed.z / max(0.02, c.size), 0, -c.speed.x / max(0.02, c.size)).multiplyScalar(0.8);
      if (hard < 0.7 && along < 0.35) { c.rests = 0; c.speed.set(0, 0, 0); }
      return;
    }
  }

  /** How large a clod is, by chance: most are small. */
  static size(large = 0.10): number {
    return 0.014 + large * random() ** 2.2;
  }

  /** As far round as a circle goes, by chance. */
  static anywhere(wide: number): readonly [number, number] {
    const [a, r] = [random() * PI * 2, wide * Math.sqrt(random())];
    return [cos(a) * r, sin(a) * r];
  }
}
