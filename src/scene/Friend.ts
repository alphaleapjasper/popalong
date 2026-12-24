import { Group, type MeshStandardMaterial } from 'three';
import type { FriendDef } from '../data/bookcase';
import { factsOf, fitToy, type Fit } from '../data/toys';
import type { ArtFolder } from './art';
import { Toy } from './Toy';

const TAP_SECONDS = 1.5;
/** Taps this far outside the toy still count, as a share of its size. */
const SLOP = 0.18;

/** Where a character is on the page, in pixels. */
export interface FriendSpot {
  readonly x: number;
  readonly foot: number;
  readonly height: number;
  /** Floats in the air instead of standing. */
  readonly hangs: boolean;
}

/** A character that lives on the bookcase. Tapping it makes it hop and strike its other pose. */
export class Friend {
  readonly root = new Group();
  readonly def: FriendDef;
  private readonly spot: FriendSpot;
  private readonly toy: Toy;
  private readonly size: number;
  private readonly fit: Fit;
  private readonly phase: number;
  private excitement = 0;

  private constructor(def: FriendDef, spot: FriendSpot, unit: number, toy: Toy) {
    this.def = def;
    this.spot = spot;
    this.toy = toy;
    this.phase = def.x * 9;
    this.size = spot.height * unit;
    this.fit = fitToy(def.art, this.size);
    toy.root.scale.setScalar(this.fit.scale);
    toy.root.rotation.y = (factsOf(def.art).yaw * Math.PI * (def.flip ? -0.8 : 0.8)) / 180;
    toy.airborne = spot.hangs;
    this.root.add(toy.root);
  }

  static async make(def: FriendDef, spot: FriendSpot, unit: number, art: ArtFolder, paint: MeshStandardMaterial): Promise<Friend> {
    return new Friend(def, spot, unit, new Toy(await art.model(def.art), paint));
  }

  /** Whether a point on the page, in pixels, is on this character. */
  isAt(x: number, y: number): boolean {
    const { spot, fit, size } = this;
    const reach = ((spot.height * fit.width) / size) * (0.5 + SLOP);
    return Math.abs(x - spot.x) < reach && y < spot.foot + spot.height * SLOP && y > spot.foot - spot.height * (1 + SLOP);
  }

  tap(): void {
    this.excitement = 1;
  }

  get isBusy(): boolean {
    return this.excitement > 0;
  }

  update(dt: number, time: number, calm: boolean): void {
    this.excitement = Math.max(0, this.excitement - dt / TAP_SECONDS);
    const busy = this.excitement > 0;
    this.toy.strike(this.excitement > 0.12 ? 'b' : 'a');
    const hop = Math.max(0, Math.sin((1 - this.excitement) * Math.PI * 2)) * this.excitement;
    const sway = calm ? 0 : Math.sin(time * 1.1 + this.phase);
    const float = this.spot.hangs ? sway * 0.05 : 0;
    this.toy.root.position.y = this.fit.foot + (hop * 0.34 + float) * this.size;
    this.root.rotation.z = (this.spot.hangs ? sway * 0.04 : 0) + (busy ? Math.sin(this.excitement * 26) * 0.08 * this.excitement : 0);
    this.toy.update(dt, time, { rolling: 0, walking: 0, gaze: [0, 0], liveliness: calm ? 0 : 1 });
  }

  dispose(): void {
    this.toy.dispose();
  }
}
