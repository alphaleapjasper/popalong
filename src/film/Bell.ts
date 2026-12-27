import { Color, Group, Mesh, MeshPhysicalMaterial, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { ease } from '../core/spring';
import { tame } from './look';

const { exp, PI, sin } = Math;

/** The alarm bell on its post. A hammer strikes the gong, the gong trembles, and a red lamp swells and fades above it. */
export class Bell {
  readonly root = new Group();
  private readonly gong: Object3D;
  private readonly hammer: Object3D;
  private readonly glass: MeshPhysicalMaterial;
  private readonly rest = new Vector3();
  /** Whether it rings, and how strongly the red lamp shines, from 0 to 1. */
  rings = false;
  glow = 0;
  private much = 0;
  private struck = 9;
  private beat = 0;

  constructor({ scene }: GLTF) {
    this.root.add(scene);
    const [gong, hammer] = ['gong', 'hammer'].map((n) => scene.getObjectByName(n));
    if (!gong || !hammer) throw new Error('A part of the bell is missing.');
    [this.gong, this.hammer] = [gong, hammer];
    this.rest.copy(gong.position);
    this.glass = new MeshPhysicalMaterial({ name: 'glass', color: new Color(0.45, 0.01, 0.006), roughness: 0.08, emissive: new Color(1, 0.035, 0.012), emissiveIntensity: 0 });
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      if ((o.material as MeshStandardMaterial).name === 'glass') { o.material = this.glass; o.castShadow = false; }
      else tame(o.material as MeshStandardMaterial, 9);
    });
  }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.root.rotation.y = yaw;
  }

  /** The middle of the gong. */
  get heart(): Vector3 {
    return this.gong.getWorldPosition(new Vector3());
  }

  update(dt: number, time: number): void {
    this.much = ease(this.much, this.rings ? 1 : 0, this.rings ? 14 : 7, dt);
    this.struck += dt;
    // The hammer goes twelve times a second, too fast to follow: one sees it here and there at once.
    this.beat += dt * 12;
    if (this.beat >= 1) { this.beat %= 1; if (this.much > 0.2) this.struck = 0; }
    const swing = sin(this.beat * 2 * PI);
    this.hammer.rotation.z = -0.10 + this.much * (0.13 + 0.16 * swing);
    const tremble = this.much * exp(-this.struck * 9) + (this.rings ? 0.25 * this.much : 0);
    this.gong.position.set(this.rest.x + sin(time * 171) * 0.0022 * tremble, this.rest.y + sin(time * 143 + 1) * 0.0016 * tremble, this.rest.z);
    this.gong.rotation.set(sin(time * 157) * 0.018 * tremble, sin(time * 131 + 2) * 0.020 * tremble, 0);
    this.glass.emissiveIntensity = 0.06 + 34 * this.glow;
  }
}
