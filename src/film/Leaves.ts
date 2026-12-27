import { Color, DynamicDrawUsage, Euler, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, Shape, ShapeGeometry, Vector3 } from 'three';
import { inPool } from './square';

const { cos, exp, hypot, max, min, PI, random, sin } = Math;
const COLOURS = [[0.34, 0.17, 0.03], [0.30, 0.08, 0.02], [0.20, 0.18, 0.03], [0.46, 0.27, 0.05], [0.24, 0.10, 0.03]] as const;

interface Leaf { readonly at: Vector3; readonly speed: Vector3; readonly turn: Euler; readonly spin: Vector3; readonly size: number; down: boolean }

/** Leaves on the ground. They lie still until a wind gets under them: then they are off, tumble, and come down somewhere else. */
export class Leaves {
  readonly mesh: InstancedMesh<ShapeGeometry, MeshStandardMaterial>;
  private readonly leaves: Leaf[];
  private awake = 1;

  constructor(places: readonly Vector3[]) {
    const line = new Shape();
    // Five points and a stalk.
    for (let i = 0; i <= 40; i += 1) { const a = (i / 40) * PI * 2; const r = 0.036 * (0.62 + 0.38 * Math.abs(cos(a * 2.5)) ** 1.6) * (1 + 0.25 * cos(a)); const [x, y] = [sin(a) * r, cos(a) * r]; if (i) line.lineTo(x, y); else line.moveTo(x, y); }
    const shape = new ShapeGeometry(line, 1);
    const at = shape.getAttribute('position');
    for (let i = 0; i < at.count; i += 1) at.setZ(i, 0.35 * hypot(at.getX(i), at.getY(i)) - 0.006 + at.getX(i) ** 2 * 6);
    shape.computeVertexNormals();
    this.mesh = new InstancedMesh(shape, Object.assign(new MeshStandardMaterial(), { name: 'leaf', roughness: 0.42, side: 2 }), places.length);
    this.mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = true;
    this.leaves = places.map((place, i) => {
      this.mesh.setColorAt(i, new Color(...(COLOURS[i % COLOURS.length] as readonly [number, number, number])).multiplyScalar(0.7 + random() * 0.6));
      return { at: place.clone().setY(LIES), speed: new Vector3(), turn: new Euler(-PI / 2 + (random() - 0.5) * 0.3, 0, random() * 6.28), spin: new Vector3(), size: 0.8 + random() * 0.6, down: true };
    });
  }

  /** Air that is pushed down on a place runs off along the ground in every direction. */
  press(at: Vector3, strength: number, wide: number, dt: number): void {
    if (strength < 0.02) return;
    for (const leaf of this.leaves) {
      const [x, z] = [leaf.at.x - at.x, leaf.at.z - at.z];
      const far = max(0.05, hypot(x, z));
      const wind = strength * (far / wide) * exp(1 - far / wide) * (0.5 + random());
      this.push(leaf, new Vector3((x / far) * wind, wind * (leaf.down ? 0.55 : 0.25) * random(), (z / far) * wind).add(new Vector3(-z / far, 0, x / far).multiplyScalar(wind * 0.35)), dt);
    }
  }

  /** Something large goes past, and drags the air along. */
  drag(at: Vector3, speed: Vector3, wide: number, dt: number): void {
    const fast = speed.length();
    if (fast < 1.5) return;
    for (const leaf of this.leaves) {
      const near = exp(-((hypot(leaf.at.x - at.x, leaf.at.z - at.z) / wide) ** 2));
      if (near > 0.05) this.push(leaf, speed.clone().multiplyScalar(near * 1.1).add(new Vector3((random() - 0.5) * fast * near, fast * near * 0.5 * random(), (random() - 0.5) * fast * near)), dt);
    }
  }

  /** Some of them let go of whatever they hung on, and come down in their own time. */
  shed(from: Vector3, many: number): void {
    const free = this.leaves.filter(({ down }) => down).slice(0, many);
    for (const leaf of free) {
      leaf.down = false;
      leaf.at.copy(from).add(new Vector3((random() - 0.5) * 0.5, random() * 0.15, (random() - 0.5) * 0.3));
      leaf.speed.set((random() - 0.5) * 0.6, 0, (random() - 0.5) * 0.4);
      leaf.spin.set((random() - 0.5) * 9, (random() - 0.5) * 9, (random() - 0.5) * 9);
    }
    this.awake = 1;
  }

  private push(leaf: Leaf, wind: Vector3, dt: number): void {
    // What is wet sticks to the stones. A breath does not move it.
    if (leaf.down && (wind.length() < 2.2 || random() > dt * 7)) return;
    if (leaf.down) { leaf.down = false; leaf.speed.y = 0.5 + random() * 0.8; leaf.spin.set((random() - 0.5) * 16, (random() - 0.5) * 16, (random() - 0.5) * 16); }
    leaf.speed.addScaledVector(wind.sub(leaf.speed), min(1, dt * 2.6));
    this.awake = 1;
  }

  update(dt: number, time: number): void {
    if (this.awake <= 0) return;
    this.awake -= dt;
    const [matrix, turn, scale] = [new Matrix4(), new Quaternion(), new Vector3()];
    this.leaves.forEach((leaf, i) => {
      if (!leaf.down) {
        this.awake = 1;
        const { at, speed, spin } = leaf;
        // It weighs next to nothing: the air stops it at once, and it slides down from side to side.
        speed.multiplyScalar(exp(-1.5 * dt));
        speed.y -= 2.3 * dt;
        speed.x += sin(time * 5 + i) * 1.6 * dt;
        speed.z += cos(time * 4.3 + i * 2) * 1.6 * dt;
        at.addScaledVector(speed, dt);
        leaf.turn.set(leaf.turn.x + spin.x * dt, leaf.turn.y + spin.y * dt, leaf.turn.z + spin.z * dt);
        spin.multiplyScalar(exp(-0.5 * dt));
        if (at.y <= LIES) {
          at.y = inPool(at) ? LIES * 0.4 : LIES;
          leaf.down = true;
          speed.set(0, 0, 0);
          leaf.turn.set(-PI / 2 + (random() - 0.5) * 0.4, (random() - 0.5) * 0.3, leaf.turn.z);
        }
      }
      this.mesh.setMatrixAt(i, matrix.compose(leaf.at, turn.setFromEuler(leaf.turn), scale.setScalar(leaf.size)));
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}
/** How high above the ground a leaf lies on wet stones. */
const LIES = 0.014;
