import { Color, Group, Mesh, MeshBasicMaterial, PlaneGeometry, Raycaster, Vector2, Vector3, type Camera, type CanvasTexture, type MeshStandardMaterial } from 'three';
import type { BookFormat } from '../core/layout';
import { MOVE_SECONDS, poseAt, REST, type Pose } from '../core/moves';
import type { PickTarget } from '../core/pick';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import type { Terrain } from '../core/terrain';
import { fitToy, factsOf, type Fit } from '../data/toys';
import type { PuppetDef } from '../data/types';
import type { ArtFolder } from './art';
import { Toy } from './Toy';
import { retire, toyMaterial } from './clay';

/** Portion of a move spent in the second pose. */
const TAPPED_FROM = 0.05;
const TAPPED_TO = 0.88;
const BECKON_SECONDS = 1.1;
const RADIANS = Math.PI / 180;
/** Moves that carry somebody along the page. */
const TRAVELS = new Set(['drive', 'plod', 'fly', 'stomp']);

export interface ActorParts {
  readonly terrain: Terrain;
  readonly format: BookFormat;
  readonly material: MeshStandardMaterial;
  readonly blob: CanvasTexture;
}

/** Somebody in the story: a toy with a place to stand, a way of moving and something to say. */
export class Actor {
  readonly root = new Group();
  readonly def: PuppetDef;
  /** Which page it stands on. */
  readonly side: 'left' | 'right';
  private readonly toy: Toy;
  private readonly fit: Fit;
  /** Carries the toy through its moves, while `root` stays where it belongs. */
  private readonly stage = new Group();
  private readonly shade: Mesh<PlaneGeometry, MeshBasicMaterial>;
  private readonly parts: ActorParts;
  private readonly yaw: number;
  private readonly home: Vector3;
  private readonly phase = Math.random() * Math.PI * 2;
  private readonly delay: number;
  private readonly lift: number;
  /** Only Coco has paint of its own, because Coco changes colour. */
  private dye: MeshStandardMaterial | null = null;
  private readonly dyeGoal = new Color('#ffffff');
  private resting: 'a' | 'b';
  private action: { elapsed: number } | null = null;
  private size: Spring = still(0);
  private wasAt = 0;
  private beckoning = 0;
  private facing: number;
  private gaze: [number, number] = [0, 0];

  constructor(def: PuppetDef, toy: Toy, home: Vector3, delay: number, parts: ActorParts) {
    this.def = def;
    this.toy = toy;
    this.parts = parts;
    this.home = home;
    this.delay = delay;
    this.side = home.x < 0 ? 'left' : 'right';
    this.fit = fitToy(def.art, def.h * parts.format.puppetScale);
    this.lift = (def.lift ?? 0) * (parts.format.sceneryHeight / 2.55);
    this.yaw = factsOf(def.art).yaw * (def.flip ? -1 : 1) * RADIANS;
    this.facing = this.yaw;
    this.resting = def.startsTapped ? 'b' : 'a';
    toy.strike(this.resting, true);
    toy.airborne = this.lift > 0;
    toy.root.scale.setScalar(this.fit.scale);
    this.shade = new Mesh(new PlaneGeometry(1, 1), new MeshBasicMaterial({ map: parts.blob, color: '#1c1230', transparent: true, depthWrite: false, opacity: 0 }));
    this.shade.rotation.x = -Math.PI / 2;
    this.shade.renderOrder = 1;
    this.stage.add(toy.root);
    this.root.add(this.stage, this.shade);
    this.root.position.copy(home);
  }

  static async create(def: PuppetDef, home: Vector3, delay: number, art: ArtFolder, parts: ActorParts): Promise<Actor> {
    const toy = new Toy(await art.model(def.art), parts.material);
    const actor = new Actor(def, toy, home, delay, parts);
    if (def.art === 'coco') actor.mixDye();
    return actor;
  }

  private mixDye(): void {
    this.dye = toyMaterial();
    this.toy.mesh.material = this.dye;
  }

  /** Changes Coco's colour. */
  wear(colour: string): void {
    this.dyeGoal.set(colour);
  }

  tap(): void {
    this.action = { elapsed: 0 };
    this.toy.strike('b');
    if (this.def.stays) this.resting = 'b';
  }

  get stretch(): number {
    return this.fit.stretch;
  }

  get isBusy(): boolean {
    return this.action !== null;
  }

  /** Middle of the body, for sparkles. */
  heart(): Vector3 {
    return this.stage.localToWorld(new Vector3(0, this.fit.height * 0.55, this.fit.width * 0.2));
  }

  /** A small wiggle that says "tap me", without changing pose. */
  beckon(): void {
    this.beckoning = BECKON_SECONDS;
  }

  /** Turns to look at a place on the page. */
  lookAt(at: Vector3 | null): void {
    if (!at) {
      this.gaze = [0, 0];
      return;
    }
    const here = this.root.getWorldPosition(new Vector3());
    const angle = Math.atan2(at.x - here.x, at.z - here.z + 1.2) - this.facing;
    this.gaze = [clamp(angle / 0.9, -1, 1) || 0.01, clamp((at.y - here.y - this.fit.height * 0.6) * 0.5, -0.6, 0.8)];
  }

  /** `risen` runs from 0 (put away) to 1 as the page opens. */
  update(dt: number, time: number, risen: number, stillness: number): void {
    const wanted = risen > this.delay ? 1 : 0;
    this.size = wanted ? pull(this.size, 1, 11, 0.42, dt) : { at: ease(this.size.at, 0, 16, dt), speed: 0 };
    const size = Math.max(0, this.size.at) * smoothstep(0, 0.35, risen);
    this.root.visible = size > 0.01;
    if (!this.root.visible) return;

    const pose = this.advance(dt);
    const { halfWidth, height } = this.parts.terrain;
    const way = this.def.flip && this.def.move === 'drive' ? -1 : 1;
    const x = pose.x * halfWidth * way;
    const ground = height(this.home.x + x, this.home.z) - height(this.home.x, this.home.z);
    this.beckoning = Math.max(0, this.beckoning - dt);
    const wave = Math.sin((this.beckoning / BECKON_SECONDS) * Math.PI);
    const quiet = this.action ? 0 : stillness;
    const floats = this.toy.trait('floats') || (this.lift && !this.def.glued ? 0.7 : 0) || (this.toy.has('swims') ? 0.5 : 0);
    const bob = Math.sin(time * 1.25 + this.phase) * 0.035 * floats * stillness;
    const hop = wave * Math.abs(Math.sin(this.beckoning * 8)) * 0.12;

    const { stage } = this;
    stage.position.set(x, this.lift + ground + (pose.y + hop) * this.fit.height + bob + this.fit.foot * size * pose.scaleY, 0);
    this.face(x, dt, pose);
    stage.rotation.set(pose.bend * 0.45, this.facing + pose.spin + Math.sin(time * 0.6 + this.phase) * 0.05 * quiet, pose.tilt + Math.sin(this.beckoning * 15) * wave * 0.09 + (floats ? Math.sin(time * 0.9 + this.phase) * 0.035 * quiet : 0));
    if (this.def.move === 'swing') {
      // Fruit hangs from the top, so the bottom is what has to move.
      stage.position.x += Math.sin(pose.tilt) * this.fit.height;
      stage.position.y += (1 - Math.cos(pose.tilt)) * this.fit.height;
    }
    const away = 1 - pose.fold * 0.96;
    stage.scale.set(pose.scaleX * size * away, pose.scaleY * size * away, pose.scaleX * size * away);

    const speed = dt > 0 ? (x - this.wasAt) / dt : 0;
    this.wasAt = x;
    const travelling = TRAVELS.has(this.def.move) && this.action !== null;
    this.toy.update(dt, time, { rolling: Math.abs(speed) * 0.55, walking: travelling ? clamp(Math.abs(speed) * 0.8 + (this.def.move === 'stomp' ? 0.6 : 0)) : 0, gaze: this.gaze, liveliness: stillness }, speed);
    this.castBlob(x, ground, pose, size * away);
    if (this.dye) this.dye.color.lerp(this.dyeGoal, 1 - Math.exp(-7 * dt));
  }

  /** Turns to face the way it is going, then back towards the reader. */
  private face(x: number, dt: number, pose: Pose): void {
    const speed = dt > 0 ? (x - this.wasAt) / dt : 0;
    const going = this.def.move === 'drive' && this.action && pose.fold < 0.9;
    const goal = going ? (Math.PI / 2) * (this.def.flip ? -1 : 1) * 0.94 : this.yaw + (this.def.move === 'plod' && Math.abs(speed) > 0.05 ? Math.sign(speed) * 0.7 - this.yaw * 0.5 : 0);
    this.facing = ease(this.facing, goal, 7, dt);
  }

  private castBlob(x: number, ground: number, pose: Pose, size: number): void {
    const high = this.lift + pose.y * this.fit.height;
    const near = Math.exp(-high * 1.5);
    const wide = this.fit.width * size * (1.15 + high * 0.25);
    this.shade.position.set(x, ground + 0.012, 0.02);
    this.shade.scale.set(Math.max(0.01, wide), Math.max(0.01, wide * 0.72), 1);
    this.shade.material.opacity = 0.5 * near * size;
  }

  private advance(dt: number): Pose {
    if (!this.action) return REST;
    const elapsed = this.action.elapsed + dt;
    const t = elapsed / MOVE_SECONDS[this.def.move];
    if (t >= 1) {
      this.action = null;
      this.toy.strike(this.resting);
      return REST;
    }
    this.action = { elapsed };
    this.toy.strike(t > TAPPED_FROM && t < TAPPED_TO ? 'b' : this.resting);
    return poseAt(this.def.move, t);
  }

  /** Where it is on screen, for forgiving taps and focus rings. */
  target(camera: Camera, width: number, height: number): PickTarget {
    this.root.updateWorldMatrix(true, true);
    const { low, high } = factsOf(this.def.art)[this.toy.pose];
    const corner = new Vector3();
    const xs: number[] = [];
    const ys: number[] = [];
    let depth = 0;
    for (const x of [low[0], high[0]])
      for (const y of [low[1], high[1]])
        for (const z of [low[2], high[2]]) {
          this.toy.root.localToWorld(corner.set(x, y, z)).project(camera);
          xs.push(((corner.x + 1) / 2) * width);
          ys.push(((1 - corner.y) / 2) * height);
          depth += corner.z / 8;
        }
    // A box drawn round a turned box is too roomy, so trim it back towards the toy.
    const trim = (values: number[], by: number): [number, number] => {
      const [least, most] = [Math.min(...values), Math.max(...values)];
      return [least + (most - least) * by, most - (most - least) * by];
    };
    const [left, right] = trim(xs, 0.09);
    const [top, bottom] = trim(ys, 0.07);
    return { id: this.def.id, bounds: { left, right, top, bottom }, depth, isSolid: ({ x, y }) => this.isTouched(camera, (x / width) * 2 - 1, 1 - (y / height) * 2) };
  }

  private isTouched(camera: Camera, x: number, y: number): boolean {
    const ray = new Raycaster();
    ray.setFromCamera(new Vector2(x, y), camera);
    this.toy.mesh.computeBoundingSphere();
    return ray.intersectObject(this.toy.mesh, false).length > 0;
  }

  /** Back to how it was before anyone touched it. */
  reset(): void {
    this.action = null;
    this.resting = this.def.startsTapped ? 'b' : 'a';
    this.toy.strike(this.resting);
    this.dyeGoal.set('#ffffff');
  }

  dispose(): void {
    this.toy.dispose();
    this.shade.geometry.dispose();
    retire(this.shade.material);
    if (this.dye) retire(this.dye);
    this.root.removeFromParent();
  }
}
