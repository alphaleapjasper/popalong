import { Group, Mesh, PlaneGeometry, type MeshLambertMaterial } from 'three';
import type { FriendDef } from '../data/bookcase';
import { spriteInfo, type ArtFolder } from './art';
import { cutoutFront } from './paper';

const TAP_SECONDS = 1.5;
const SWING = 0.03;
/** Taps this far outside the paper still count, as a share of its size. */
const SLOP = 0.18;

/** Where a character is on the page, in pixels. */
export interface FriendSpot {
  readonly x: number;
  readonly foot: number;
  readonly height: number;
  /** Hangs from a thread instead of standing. */
  readonly hangs: boolean;
}

/** A paper character that lives on the bookcase. Tapping it makes it hop and strike its other pose. */
export class Friend {
  readonly root = new Group();
  readonly def: FriendDef;
  private readonly spot: FriendSpot;
  private readonly art: ArtFolder;
  private readonly rest: Mesh<PlaneGeometry, MeshLambertMaterial>;
  private readonly unit: number;
  private readonly phase: number;
  private pose: Mesh<PlaneGeometry, MeshLambertMaterial> | null = null;
  private excitement = 0;

  private constructor(def: FriendDef, spot: FriendSpot, unit: number, art: ArtFolder, rest: Friend['rest']) {
    this.def = def;
    this.spot = spot;
    this.unit = unit;
    this.art = art;
    this.rest = rest;
    this.phase = def.x * 9;
    this.root.add(rest);
  }

  static async make(def: FriendDef, spot: FriendSpot, unit: number, art: ArtFolder): Promise<Friend> {
    return new Friend(def, spot, unit, art, await Friend.print(`${def.art}-a`, def, spot.height * unit, art));
  }

  private static async print(name: string, def: FriendDef, height: number, art: ArtFolder): Promise<Friend['rest']> {
    const info = spriteInfo(name);
    const tall = height * (info.scale ?? 1);
    const geometry = new PlaneGeometry((tall * info.w) / info.h, tall);
    geometry.translate(0, tall / 2, 0);
    if (def.flip) {
      const uv = geometry.getAttribute('uv');
      for (let i = 0; i < uv.count; i += 1) uv.setX(i, 1 - uv.getX(i));
    }
    const mesh = new Mesh(geometry, cutoutFront(await art.load(name)));
    mesh.castShadow = true;
    return mesh;
  }

  /** Whether a point on the page, in pixels, is on this character. */
  isAt(x: number, y: number): boolean {
    const { w, h } = spriteInfo(`${this.def.art}-a`);
    const { spot } = this;
    const reach = ((spot.height * w) / h) * (0.5 + SLOP);
    return Math.abs(x - spot.x) < reach && y < spot.foot + spot.height * SLOP && y > spot.foot - spot.height * (1 + SLOP);
  }

  tap(): void {
    this.excitement = 1;
    if (this.pose) return;
    // The other pose is only fetched if somebody asks for it. Until then a hop will do.
    Friend.print(`${this.def.art}-b`, this.def, this.spot.height * this.unit, this.art).then(
      (pose) => {
        this.pose = pose;
        this.root.add(pose);
      },
      () => undefined,
    );
  }

  update(dt: number, time: number, calm: boolean): void {
    this.excitement = Math.max(0, this.excitement - dt / TAP_SECONDS);
    const busy = this.excitement > 0;
    this.rest.visible = !(busy && this.pose);
    if (this.pose) this.pose.visible = busy;
    const size = this.spot.height * this.unit;
    const hop = Math.max(0, Math.sin((1 - this.excitement) * Math.PI * 2)) * this.excitement;
    const sway = calm ? 0 : Math.sin(time * 1.3 + this.phase);
    const drift = this.spot.hangs ? sway * SWING : sway * SWING * 0.5;
    for (const mesh of [this.rest, this.pose]) {
      if (!mesh) continue;
      mesh.position.y = this.spot.hangs ? 0 : hop * size * 0.34;
      mesh.scale.setScalar(1 + (this.spot.hangs ? hop * 0.22 : 0));
    }
    this.root.rotation.z = drift + (busy ? Math.sin(this.excitement * 26) * 0.09 * this.excitement : 0);
  }

  dispose(): void {
    for (const mesh of [this.rest, this.pose]) {
      mesh?.geometry.dispose();
      mesh?.material.dispose();
    }
  }
}
