import { DoubleSide, Group, Mesh, MeshLambertMaterial, PlaneGeometry, Vector3, type Camera, type Texture } from 'three';
import { standLean } from '../core/fold';
import type { BookFormat } from '../core/layout';
import { MOVE_SECONDS, poseAt, REST, type Pose } from '../core/moves';
import type { PickTarget } from '../core/pick';
import type { PuppetDef } from '../data/types';
import { spriteInfo, type ArtFolder } from './art';
import { curlSheet, cutoutBack, cutoutFront, PAPER, sheetGeometry } from './paper';

type PoseName = 'a' | 'b';

interface Side {
  readonly front: MeshLambertMaterial;
  readonly back: MeshLambertMaterial;
}

const STRIP_WIDTH = 0.07;
/** Portion of a move spent in the second pose. */
const POSE_B_FROM = 0.06;
const POSE_B_TO = 0.9;
const BECKON_SECONDS = 1.1;

/** One paper character: two printed poses on a stand that folds flat with the page. */
export class Puppet {
  readonly root = new Group();
  readonly def: PuppetDef;
  /** Which page it is glued to. */
  readonly side: 'left' | 'right';

  private readonly hinge = new Group();
  private readonly actor = new Group();
  private readonly sheet = sheetGeometry();
  private readonly front: Mesh;
  private readonly back: Mesh;
  private strip: Mesh<PlaneGeometry, MeshLambertMaterial> | null = null;
  private readonly height: number;
  private readonly phase = Math.random() * Math.PI * 2;
  private readonly halfBook: number;
  private readonly sides = new Map<string, Side>();
  private art: string;
  private pose: PoseName = 'a';
  private resting: PoseName;
  private action: { elapsed: number } | null = null;
  private lean = Math.PI / 2;
  private beckoning = 0;

  private constructor(def: PuppetDef, format: BookFormat, x: number, z: number) {
    this.def = def;
    this.art = def.art;
    this.side = x < 0 ? 'left' : 'right';
    this.height = def.h * format.puppetScale;
    this.halfBook = format.pageWidth;
    this.resting = def.startsTapped ? 'b' : 'a';

    this.front = new Mesh(this.sheet);
    this.back = new Mesh(this.sheet);
    this.front.castShadow = true;
    this.front.receiveShadow = true;
    this.back.receiveShadow = true;
    this.actor.add(this.front, this.back);
    this.actor.position.y = (def.lift ?? 0) * format.puppetScale;
    this.hinge.add(this.actor);
    if (def.lift && !def.glued) {
      this.strip = this.makeStrip(def.lift * format.puppetScale);
      this.hinge.add(this.strip);
    }
    this.root.add(this.hinge);
    this.root.position.set(x, 0, z);
  }

  static async create(def: PuppetDef, format: BookFormat, x: number, z: number, art: ArtFolder): Promise<Puppet> {
    const puppet = new Puppet(def, format, x, z);
    await puppet.prepare(def.art, art);
    puppet.show(puppet.resting);
    return puppet;
  }

  /** Loads another set of clothes, such as Coco in red, ready for `wear`. */
  async prepare(artName: string, art: ArtFolder): Promise<void> {
    await Promise.all(
      (['a', 'b'] as const).map(async (pose) => {
        const map: Texture = await art.load(`${artName}-${pose}`);
        this.sides.set(`${artName}-${pose}`, { front: cutoutFront(map), back: cutoutBack(map) });
      }),
    );
  }

  wear(artName: string): void {
    if (!this.sides.has(`${artName}-a`)) return;
    this.art = artName;
    this.show(this.pose);
  }

  tap(): void {
    this.action = { elapsed: 0 };
    if (this.def.stays) this.resting = 'b';
  }

  /** How tall the tapped pose stands compared with the resting one. */
  get stretch(): number {
    return spriteInfo(`${this.art}-b`).scale ?? 1;
  }

  get isBusy(): boolean {
    return this.action !== null;
  }

  /** A small wiggle that says "tap me", without changing pose. */
  beckon(): void {
    this.beckoning = BECKON_SECONDS;
  }

  /** Folds the stand to match its page. `opening` is the angle between the pages. */
  foldTo(opening: number, phi: number, unfolded: number): void {
    this.lean = standLean(opening, phi);
    this.root.visible = unfolded > 0;
    this.root.scale.setScalar(Math.max(0.01, unfolded));
  }

  update(dt: number, time: number, stillness: number): void {
    const pose = this.advance(dt);
    const sway = stillness * (1 - pose.fold);
    this.beckoning = Math.max(0, this.beckoning - dt);
    const wave = Math.sin((this.beckoning / BECKON_SECONDS) * Math.PI) * Math.sin(this.beckoning * 16) * 0.09;
    this.hinge.rotation.x = this.lean + pose.fold * (Math.PI / 2 - 0.05 - this.lean);
    this.actor.position.x = pose.x * this.halfBook * (this.def.flip && this.def.move === 'drive' ? -1 : 1);
    this.actor.position.y = (this.def.lift ?? 0) + pose.y * this.height;
    this.actor.rotation.z = pose.tilt + wave + Math.sin(time * 1.3 + this.phase) * 0.014 * sway;
    this.actor.rotation.y = pose.spin;
    if (this.def.move === 'swing') {
      // Fruit hangs from the top, so the bottom is what has to move.
      this.actor.position.x += Math.sin(pose.tilt) * this.height;
      this.actor.position.y += (1 - Math.cos(pose.tilt)) * this.height;
    }
    this.actor.scale.set(pose.scaleX, pose.scaleY, 1);
    curlSheet(this.sheet, pose.bend * 0.5 + Math.sin(time * 1.7 + this.phase) * 0.02 * sway);
  }

  private advance(dt: number): Pose {
    if (!this.action) return REST;
    const elapsed = this.action.elapsed + dt;
    const t = elapsed / MOVE_SECONDS[this.def.move];
    if (t >= 1) {
      this.action = null;
      this.show(this.resting);
      return REST;
    }
    this.action = { elapsed };
    const wanted = t > POSE_B_FROM && t < POSE_B_TO ? 'b' : this.resting;
    if (wanted !== this.pose) this.show(wanted);
    return poseAt(this.def.move, t);
  }

  private show(pose: PoseName): void {
    const name = `${this.art}-${pose}`;
    const side = this.sides.get(name);
    if (!side) return;
    this.pose = pose;
    this.front.material = side.front;
    this.back.material = side.back;
    const info = spriteInfo(name);
    const height = this.height * (info.scale ?? 1);
    const width = (height * info.w) / info.h;
    // Three.js corrects the facing of mirrored meshes, so the printed side stays towards the reader.
    for (const mesh of [this.front, this.back]) mesh.scale.set(this.def.flip ? -width : width, height, 1);
  }

  private makeStrip(lift: number): Mesh<PlaneGeometry, MeshLambertMaterial> {
    const strip = new Mesh(
      new PlaneGeometry(STRIP_WIDTH, lift + this.height * 0.4),
      new MeshLambertMaterial({ color: PAPER, side: DoubleSide }),
    );
    strip.position.set(0, (lift + this.height * 0.4) / 2, -0.02);
    strip.castShadow = true;
    return strip;
  }

  /** Where the puppet is on screen, for forgiving taps and focus rings. */
  target(camera: Camera, width: number, height: number): PickTarget {
    const corner = new Vector3();
    const xs: number[] = [];
    const ys: number[] = [];
    let depth = 0;
    for (const [u, v] of [[-0.5, 0], [0.5, 0], [-0.5, 1], [0.5, 1]] as const) {
      this.front.localToWorld(corner.set(u, v, 0)).project(camera);
      xs.push(((corner.x + 1) / 2) * width);
      ys.push(((1 - corner.y) / 2) * height);
      depth += corner.z / 4;
    }
    const bounds = { left: Math.min(...xs), right: Math.max(...xs), top: Math.min(...ys), bottom: Math.max(...ys) };
    const mask = spriteInfo(`${this.art}-${this.pose}`).mask ?? [];
    return {
      id: this.def.id,
      bounds,
      depth,
      isSolid: ({ x, y }) => {
        const across = (x - bounds.left) / (bounds.right - bounds.left);
        const row = mask[Math.floor(((y - bounds.top) / (bounds.bottom - bounds.top)) * mask.length)];
        return row?.[Math.floor((this.def.flip ? 1 - across : across) * row.length)] === '1';
      },
    };
  }

  /** Back to how it was before anyone touched it. */
  reset(): void {
    this.action = null;
    this.resting = this.def.startsTapped ? 'b' : 'a';
    this.art = this.def.art;
    this.show(this.resting);
  }

  dispose(): void {
    this.sheet.dispose();
    this.strip?.geometry.dispose();
    this.strip?.material.dispose();
    for (const { front, back } of this.sides.values()) {
      front.dispose();
      back.dispose();
    }
  }
}
