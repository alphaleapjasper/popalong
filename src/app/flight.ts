import { Quaternion, Vector3, type Object3D } from 'three';

const ease = (t: number): number => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);

export interface Landing {
  readonly position: Vector3;
  readonly turn: Quaternion;
  readonly scale: number;
}

/** Glides an object from where it is to a new place, swooping out along the way. */
export class Flight {
  private readonly from: { position: Vector3; turn: Quaternion; scale: Vector3 };
  private elapsed = 0;

  constructor(
    private readonly object: Object3D,
    private readonly to: Landing,
    private readonly seconds: number,
    /** How far, and which way, the path bows out half way along. */
    private readonly swoop: Vector3,
  ) {
    this.from = { position: object.position.clone(), turn: object.quaternion.clone(), scale: object.scale.clone() };
  }

  /** Share of the distance covered so far. */
  get progress(): number {
    return ease(Math.min(1, this.elapsed / this.seconds));
  }

  /** Returns true when it has landed. */
  update(dt: number): boolean {
    this.elapsed += dt;
    const t = Math.min(1, this.elapsed / this.seconds);
    const k = ease(t);
    this.object.position.lerpVectors(this.from.position, this.to.position, k);
    this.object.position.addScaledVector(this.swoop, Math.sin(Math.PI * k));
    this.object.quaternion.slerpQuaternions(this.from.turn, this.to.turn, k);
    this.object.scale.lerpVectors(this.from.scale, new Vector3().setScalar(this.to.scale), k);
    return t >= 1;
  }
}
