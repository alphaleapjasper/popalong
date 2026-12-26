import { Color, DoubleSide, MeshPhysicalMaterial, MeshStandardMaterial, Vector3, type Mesh } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { ease } from '../core/spring';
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
  /** Where one gets on, and where one stands on it: seen from its middle. */
  static readonly step = new Vector3(1.5, 0.02, -3.3);
  static readonly platform = new Vector3(0.72, 0.50, -3.2);

  constructor(file: GLTF) {
    const found: { bulbs?: MeshStandardMaterial; amber?: MeshStandardMaterial } = {};
    super(file, FRAME, (mesh, material, name) => Bus.dress(mesh, material, name, found));
    this.bulbs = found.bulbs ?? null;
    this.amber = found.amber ?? null;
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
    if (name === 'body' || name === 'wheel-red') {
      // Many coats of enamel, with varnish over them.
      const enamel = Object.assign(new MeshStandardMaterial(), { name, map: material.map, color: material.color, roughnessMap: material.roughnessMap, aoMap: material.roughnessMap, roughness: material.roughness * 0.72, metalness: 0, envMapIntensity: 1.25, side: DoubleSide });
      enamel.color = material.color.clone().multiplyScalar(0.74);
      tame(enamel, 9);
      mesh.material = enamel;
      return;
    }
    if (name === 'glass' || name === 'lens') {
      mesh.material = Object.assign(new MeshPhysicalMaterial(), { name, color: new Color(0.02, 0.03, 0.03), roughness: 0.03, metalness: 0, transparent: true, opacity: name === 'glass' ? 0.34 : 0.2, depthWrite: false, envMapIntensity: 1.5, specularIntensity: 1 });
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

  /** Shows that it is about to pull out. */
  signal(seconds: number): void {
    this.blinks = seconds;
  }

  override update(dt: number, time: number): void {
    super.update(dt, time);
    this.beam = ease(this.beam, this.beaming, 18, dt);
    this.blinks -= dt;
    if (this.bulbs) this.bulbs.emissiveIntensity = 2 + this.beam * 9;
    if (this.amber) this.amber.emissiveIntensity = this.blinks > 0 && time % 0.72 < 0.4 ? 4.5 : 0.1;
    for (const glow of this.glows) glow.strength = this.beam * 0.35;
  }
}
