import { Color, Group, Mesh, Vector3, type MeshStandardMaterial } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { Glow } from './Glow';
import { tame } from './look';

type Lamp = 'red' | 'amber' | 'green' | 'wait';
const LAMPS: Readonly<Record<Lamp, Color>> = { red: new Color(1, 0.045, 0.025), amber: new Color(1, 0.42, 0.03), green: new Color(0.03, 1, 0.42), wait: new Color(1, 0.06, 0.02) };

/** A traffic light with real lamps: they need a moment to get hot, and a little longer to go dark. */
export class Signal {
  readonly root = new Group();
  private readonly lamps = new Map<Lamp, { material: MeshStandardMaterial; on: number; goal: number; glow: Glow | null }>();
  readonly tall = 2.66;

  constructor({ scene }: GLTF) {
    this.root.add(scene);
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      const name = material.name.replace(/\.\d+$/, '') as Lamp;
      if (!(name in LAMPS)) { tame(material, 2.5); return; }
      material.color.multiplyScalar(0.30);
      material.emissive = LAMPS[name].clone();
      material.emissiveIntensity = 0;
      const glow = name === 'wait' ? null : new Glow(LAMPS[name], 0.9, 0.25);
      if (glow) { glow.mesh.position.set(0, 2.02 + { red: 0.31, amber: 0, green: -0.31 }[name as 'red'], 0.26); scene.add(glow.mesh); }
      this.lamps.set(name, { material, on: 0, goal: 0, glow });
    });
    this.show('red');
  }

  show(...names: readonly Lamp[]): void {
    for (const [name, lamp] of this.lamps) lamp.goal = names.includes(name) ? 1 : 0;
  }

  /** Red, then red and amber, and green. */
  *go(): Script {
    this.show('red', 'amber');
    yield* wait(0.7);
    this.show('green');
  }

  *halt(): Script {
    this.show('amber');
    yield* wait(0.9);
    this.show('red');
  }

  *blink(name: Lamp): Script {
    for (let i = 0; i < 3; i += 1) {
      const lamp = this.lamps.get(name);
      if (lamp) lamp.goal = 0;
      yield* wait(0.2);
      if (lamp) lamp.goal = 1;
      yield* wait(0.24);
    }
  }

  get head(): Vector3 {
    return this.root.position.clone().setY(this.root.position.y + 2.1);
  }

  update(dt: number): void {
    for (const lamp of this.lamps.values()) {
      lamp.on = ease(lamp.on, lamp.goal, lamp.goal > lamp.on ? 16 : 9, dt);
      lamp.material.emissiveIntensity = lamp.on * (lamp.glow ? 3.4 : 1.6);
      if (lamp.glow) lamp.glow.strength = lamp.on * 0.42;
    }
  }
}
