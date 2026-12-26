import { Color, DoubleSide, MeshPhysicalMaterial, MeshStandardMaterial, Vector3, type Mesh, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { ease, pull, still, type Spring } from '../core/spring';
import { Glow } from './Glow';
import { tame } from './look';
import { CLOSE } from './Pip';
import { Vehicle, type Frame } from './Vehicle';

/** An AEC Regent of 1947 weighs seven and a half tonnes, and rolls like a ship. The numbers of its wheels are in studio/shots/bus.py. */
const FRAME: Frame = { front: 3.415, back: -1.74, side: [1.02, 0.885], hub: 0.545, radius: 0.522, tall: 4.23, long: 8.15, springs: { quick: 6.2, damp: 0.2, nods: 0.0125, sways: 0.019 }, idles: 1 };

const INSIDE = new Set(['seats', 'floor', 'reflector', 'bulb', 'amber', 'lens', 'glass']);

/** The big red bus. */
export class Bus extends Vehicle {
  private bulbs: MeshStandardMaterial | null = null;
  private amber: MeshStandardMaterial | null = null;
  private beam = 0.35;
  private beaming = 0.35;
  private blinks = 0;
  private readonly glows: Glow[] = [];
  /** Its door is behind the back wheel, and folds up in two pairs of leaves. */
  private readonly leaves = new Map<string, Object3D>();
  private fold: Spring = still(0);
  private folds = 0;
  /** Places on it, seen from its middle: in front of the door, just inside it, a seat at a window downstairs, and one right at the front upstairs. */
  static readonly door = new Vector3(1.98, 0, -3.3);
  static readonly platform = new Vector3(0.90, 0.56, -3.22);
  static readonly seat = new Vector3(0.99, 1.36, -1.92);
  static readonly upstairs = new Vector3(0.50, 3.06, 3.52);

  constructor(file: GLTF) {
    const found: { bulbs?: MeshStandardMaterial; amber?: MeshStandardMaterial } = {};
    super(file, FRAME, (mesh, material, name) => Bus.dress(mesh, material, name, found));
    this.bulbs = found.bulbs ?? null;
    this.amber = found.amber ?? null;
    this.body.traverse((o) => { const leaf = /^door([ABCD])$/.exec(o.name)?.[1]; if (leaf) this.leaves.set(leaf, o); });
    for (const [x, y, z] of [[0.54, 1.06, 4.12], [0.54, 0.56, 4.12], [-0.62, 1.13, 4.12]] as const) {
      const glow = new Glow(new Color(1, 0.88, 0.66), 1.1, 0.4);
      glow.mesh.position.set(x, y, z);
      this.glows.push(glow);
      this.body.add(glow.mesh);
    }
  }

  private static dress(mesh: Mesh, material: MeshStandardMaterial, name: string, found: { bulbs?: MeshStandardMaterial; amber?: MeshStandardMaterial }): void {
    if (material.roughnessMap) material.aoMap = material.roughnessMap;
    // What is small, or inside, throws no shadow that anybody would miss, and is not in the puddles either.
    if (INSIDE.has(name)) { mesh.castShadow = false; mesh.layers.set(CLOSE); }
    if (name === 'chrome') mesh.castShadow = false;
    if (name === 'body' || name === 'wheel-red' || name === 'door-red') {
      // Many coats of enamel, with varnish over them.
      const enamel = Object.assign(new MeshStandardMaterial(), { name, map: material.map, color: material.color, roughnessMap: material.roughnessMap, aoMap: material.roughnessMap, roughness: material.roughness * 0.72, metalness: 0, envMapIntensity: 1.25, side: DoubleSide });
      enamel.color = material.color.clone().multiplyScalar(0.74);
      tame(enamel, 9);
      mesh.material = enamel;
      return;
    }
    if (name === 'glass' || name === 'lens') {
      mesh.material = Object.assign(new MeshPhysicalMaterial(), { name, color: new Color(0.02, 0.03, 0.03), roughness: 0.03, metalness: 0, transparent: true, opacity: name === 'glass' ? 0.13 : 0.2, depthWrite: false, envMapIntensity: 1.5, specularIntensity: 1 });
      mesh.castShadow = false;
      mesh.renderOrder = 3;
      return;
    }
    if (name === 'bulb') { material.emissive = new Color(1, 0.86, 0.62); found.bulbs = material; }
    if (name === 'amber') { material.emissive = new Color(1, 0.36, 0.02); material.emissiveIntensity = 0.1; found.amber = material; }
    // It is darker inside than out.
    if (name === 'seats' || name === 'floor') material.envMapIntensity = 0.45;
    tame(material, name === 'chrome' || name === 'reflector' ? 12 : 3);
  }

  /** Beep, beep! And its lamps flash. */
  *toot(): Script {
    for (const long of [0.22, 0.5]) {
      this.beaming = 3;
      this.shove(0.03, 0.012);
      yield* wait(long);
      this.beaming = 0.35;
      yield* wait(0.18);
    }
  }

  /** Its door folds open, or shuts. */
  *open(yes: boolean): Script {
    this.folds = yes ? 1 : 0;
    yield* wait(0.55);
    if (!yes) this.shove(0.012, 0, 0.012);
  }

  /** Shows that it is about to pull out. */
  signal(seconds: number): void {
    this.blinks = seconds;
  }

  override update(dt: number, time: number): void {
    super.update(dt, time);
    this.beam = ease(this.beam, this.beaming, 18, dt);
    this.fold = pull(this.fold, this.folds, 11, 0.8, dt);
    // Each pair folds inwards, like a book.
    const turn = Math.max(0, this.fold.at) * 1.45;
    for (const [leaf, much] of [['A', 1], ['B', -2], ['D', -1], ['C', 2]] as const) this.leaves.get(leaf)?.rotation.set(0, turn * much, 0);
    this.blinks -= dt;
    if (this.bulbs) this.bulbs.emissiveIntensity = 2 + this.beam * 9;
    if (this.amber) this.amber.emissiveIntensity = this.blinks > 0 && time % 0.72 < 0.4 ? 4.5 : 0.1;
    for (const glow of this.glows) glow.strength = this.beam * 0.35;
  }
}
