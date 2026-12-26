import { Color, Vector3, type Mesh, type MeshStandardMaterial, type Object3D } from 'three';
import { clamp, ease } from '../core/spring';
import { Glow } from './Glow';

const { cos, max, PI, sin } = Math;
/**
 * How often a lamp turns round in a second. All the lamps of a vehicle flash together or in between each other, but never more than three times
 * a second: more than that can make some people ill.
 */
const TURNS = 1.2;

/** A lamp under a coloured dome. In it a mirror goes round, and every time it looks at us there is a flash. */
export class Beacon {
  private readonly glow: Glow;
  private angle: number;
  private power = 0;
  isOn = false;
  /** How strongly it shines at us just now. */
  shines = 0;

  /** `mirror` is what turns, if there is anything to see of it. `late` is how far round it is behind the others, from 0 to 1. */
  constructor(private readonly dome: Mesh, private readonly material: MeshStandardMaterial, colour: Color, private readonly at: Vector3, on: Object3D, private readonly mirror: Object3D | null, late: number, wide = 2.0) {
    this.angle = late * PI * 2;
    dome.material = material;
    material.emissive = colour.clone();
    this.glow = new Glow(colour.clone().lerp(new Color(1, 1, 1), 0.12), wide, 0.55);
    this.glow.mesh.position.copy(at);
    on.add(this.glow.mesh);
  }

  /** Which way its light goes, in radians. */
  get way(): number {
    return this.angle;
  }

  get strength(): number {
    return this.power;
  }

  /** `facing` is which way the vehicle looks. Whoever reads calmly gets a steady light instead of flashes. */
  update(dt: number, facing: number, eye: Vector3, isCalm = false): void {
    this.power = ease(this.power, this.isOn ? 1 : 0, 7, dt);
    if (this.power > 0.01) this.angle = (this.angle + dt * TURNS * PI * 2) % (PI * 2);
    this.mirror?.rotation.set(0, this.angle, 0);
    const way = this.dome.localToWorld(this.at.clone()).sub(eye);
    const turned = this.angle + facing;
    // How exactly the mirror looks at us.
    const faces = max(0, -(way.x * sin(turned) + way.z * cos(turned)) / Math.hypot(way.x, way.z));
    this.shines = this.power * (isCalm ? 0.30 : faces ** 14);
    this.material.emissiveIntensity = this.power * 0.9 + this.shines * 16;
    this.glow.strength = clamp(this.shines * 1.5, 0, 1.5);
  }
}
