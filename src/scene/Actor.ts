import { Color, Group, Matrix4, Mesh, MeshBasicMaterial, PlaneGeometry, Raycaster, Vector2, Vector3, type Camera, type CanvasTexture, type MeshStandardMaterial } from 'three';
import type { BookFormat } from '../core/layout';
import { Chassis } from '../core/chassis';
import { Craft, type CraftKind } from '../core/craft';
import type { Pace } from '../core/gaits';
import { MOVE_SECONDS, poseAt, REST, type Pose } from '../core/moves';
import type { PickTarget } from '../core/pick';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { stepLength, stepsPerSecond } from '../core/stride';
import type { Terrain } from '../core/terrain';
import { fitToy, factsOf, type Fit } from '../data/toys';
import type { PuppetDef } from '../data/types';
import type { ArtFolder } from './art';
import type { Carried } from './Carriage';
import type { Model } from './models';
import { Toy } from './Toy';
import { retire, toyMaterial } from './matter';

/** Portion of a move spent in the second pose. */
const TAPPED_FROM = 0.05;
const TAPPED_TO = 0.88;
const BECKON_SECONDS = 1.1;
const RADIANS = Math.PI / 180;
const ONE = new Vector3(1, 1, 1);
const UNHIDE_AFTER = 0.6;
/** How much of all the stretching and squashing is left for what is real. */
const GIVE = 0.1;
/** Moves that carry somebody along the page. */
const TRAVELS = new Set(['drive', 'plod', 'fly', 'stomp']);

/** What a scene has asked of somebody, on top of standing where they belong. */
export interface Part {
  /** Away from home, in world units. */
  readonly offset: Vector3;
  /** Which way they face, in radians. 0 is towards the reader. */
  heading: number;
  pitch: number;
  roll: number;
  /** What they tip and tumble round: 0 is their feet, 0.5 the middle of their body. */
  pivot: number;
  size: number;
  /** Above 0 is flatter and wider, below 0 taller and thinner. */
  squash: number;
  /** Whether their legs should move when they do. */
  walks: boolean;
  /** For animals on real legs: in the air of their own accord, how they go, how low, and whether they have to be up on their feet. */
  aloft: boolean;
  pace: Pace | null;
  crouch: number;
  isUp: boolean;
  /** `on` while a scene is running, `stay` if they were left somewhere new, `off` on the way home. */
  state: 'on' | 'stay' | 'off';
  /** Seconds since the scene ended. */
  since: number;
}

/** How long an animal waits on its feet before it sits down again, in seconds. */
const REST_AFTER = 0.7;

const turnTowards = (from: number, to: number, share: number): number => from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * share;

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
  readonly toy: Toy;
  readonly fit: Fit;
  /** Carries the toy through its moves, while `root` stays where it belongs. */
  readonly stage = new Group();
  private readonly shade: Mesh<PlaneGeometry, MeshBasicMaterial>;
  private readonly parts: ActorParts;
  readonly yaw: number;
  readonly home: Vector3;
  private readonly phase = Math.random() * Math.PI * 2;
  private readonly delay: number;
  /** Vehicles do not squash or hop. They sit on springs, and turn by steering. */
  readonly chassis: Chassis | null;
  /** What flies or floats, and has weight. */
  private readonly craft: Craft | null;
  readonly lift: number;
  /** Only Coco has paint of its own, because Coco changes colour. */
  private dye: MeshStandardMaterial | null = null;
  private readonly dyeGoal = new Color('#ffffff');
  private resting: 'a' | 'b';
  private action: { elapsed: number } | null = null;
  part: Part | null = null;
  private perch: Mesh | null = null;
  private readonly wasOff = new Vector3();
  private size: Spring = still(0);
  private wasAt = 0;
  private beckoning = 0;
  private facing: number;
  private gaze: [number, number] = [0, 0];
  private readonly outward = new Matrix4();
  private readonly inward = new Matrix4();
  private readonly wasHere = new Vector3();
  /** Seconds since it last went anywhere. */
  private rested = 99;

  constructor(def: PuppetDef, toy: Toy, home: Vector3, delay: number, parts: ActorParts) {
    this.def = def;
    this.toy = toy;
    this.parts = parts;
    this.home = home;
    this.delay = delay;
    this.side = home.x < 0 ? 'left' : 'right';
    this.fit = fitToy(def.art, def.h * parts.format.puppetScale);
    // What floats has more sky on a tall page. What is fixed to something in the place is as high as that is, or as the post that came with it.
    this.lift = (def.lift ?? 0) * (def.glued ? (def.perch ? parts.format.puppetScale : 1) : parts.format.sceneryHeight / 2.55);
    this.yaw = factsOf(def.art).yaw * (def.flip ? -1 : 1) * RADIANS;
    this.facing = this.yaw;
    this.resting = def.startsTapped ? 'b' : 'a';
    this.chassis = toy.has('drives') ? new Chassis((toy.trait('axles') || 0.6) * this.fit.scale, toy.has('bike')) : null;
    const craft = toy.kind('craft');
    this.craft = craft ? new Craft(craft as CraftKind) : null;
    toy.strike(this.resting, true);
    toy.airborne = this.lift > 0;
    toy.root.scale.setScalar(this.fit.scale);
    this.shade = new Mesh(new PlaneGeometry(1, 1), new MeshBasicMaterial({ map: parts.blob, color: '#1c1230', transparent: true, depthWrite: false, opacity: 0 }));
    this.shade.rotation.x = -Math.PI / 2;
    this.shade.renderOrder = 1;
    this.stage.add(toy.root);
    // Turn first, then lean, so that leaning forwards is always forwards.
    this.stage.rotation.order = 'YXZ';
    this.root.add(this.stage, this.shade);
    this.root.position.copy(home);
  }

  static async create(def: PuppetDef, home: Vector3, delay: number, art: ArtFolder, parts: ActorParts): Promise<Actor> {
    const toy = new Toy(await art.model(def.art), parts.material);
    const actor = new Actor(def, toy, home, delay, parts);
    if (def.art === 'coco') actor.mixDye();
    if (def.perch) actor.sitOn(await art.model(def.perch));
    return actor;
  }

  /** Puts something under them that stays where it is when they leave. */
  private sitOn({ mesh: { geometry } }: Model): void {
    const perch = new Mesh(geometry, this.parts.material);
    perch.castShadow = perch.receiveShadow = true;
    perch.scale.setScalar(this.fit.scale);
    perch.position.y = this.lift + this.fit.foot;
    perch.rotation.y = this.yaw;
    this.perch = perch;
    this.root.add(perch);
  }

  private mixDye(): void {
    this.dye = toyMaterial();
    this.toy.mesh.material = this.dye;
  }

  /** Changes Coco's colour. */
  wear(colour: string): void {
    this.dyeGoal.set(colour);
  }

  private lies = 0;

  /** For a ball: it has rolled this much further, and stays like that. */
  lie(turned: number): void {
    this.lies = (this.lies + turned) % (Math.PI * 2);
    const middle = this.fit.height / 2;
    this.toy.root.rotation.z = this.lies;
    this.toy.root.position.set(Math.sin(this.lies) * middle, middle - Math.cos(this.lies) * middle, 0);
  }

  tap(): void {
    this.action = { elapsed: 0 };
    this.toy.strike('b');
    if (this.def.stays) this.resting = 'b';
  }

  get stretch(): number {
    return this.fit.stretch;
  }

  /** Made from a real animal, person or thing, so it does not give like rubber. */
  get isReal(): boolean {
    return this.toy.has('real');
  }

  get isBusy(): boolean {
    return this.action !== null || this.part?.state === 'on';
  }

  /** Busy, waving, or still on the way home. */
  get isMoving(): boolean {
    return this.isBusy || this.beckoning > 0 || this.part?.state === 'off';
  }

  /** Whether it has a will of its own, so that it may wave. A traffic light does not. */
  get isAlive(): boolean {
    return this.toy.hasPart('head') && !this.chassis;
  }

  /** Joins a scene. */
  perform(): Part {
    this.action = null;
    this.part ??= { offset: new Vector3(), heading: this.facing, pitch: 0, roll: 0, pivot: 0, size: 1, squash: 0, walks: true, aloft: false, pace: null, crouch: 0, isUp: false, state: 'on', since: 0 };
    this.part.state = 'on';
    this.wasOff.copy(this.part.offset);
    return this.part;
  }

  /** The scene is over. They drift back to where they belong, unless they are to `stay` where they are. */
  release(stay = false): void {
    if (this.part) this.part.state = stay ? 'stay' : 'off';
    if (this.part) this.part.since = 0;
    this.toy.airborne = this.lift > 0;
    if (!stay) this.toy.strike(this.resting);
  }

  /** Changes how they stand from now on. */
  settle(pose: 'a' | 'b'): void {
    this.resting = pose;
    this.toy.strike(pose);
  }

  get pose(): 'a' | 'b' {
    return this.resting;
  }

  /** Height of the ground at a place on the page. */
  groundAt(x: number, z: number): number {
    return this.parts.terrain.height(x, z);
  }

  private recover(part: Part, dt: number): void {
    const share = 1 - Math.exp(-6 * dt);
    part.since += dt;
    // Whoever has gone all the way round faces the same way as before. There is nothing to unwind.
    part.heading = this.yaw + Math.atan2(Math.sin(part.heading - this.yaw), Math.cos(part.heading - this.yaw));
    if (part.state === 'off') {
      part.offset.multiplyScalar(1 - share);
      part.heading = turnTowards(part.heading, this.yaw, share);
    }
    part.pitch -= part.pitch * share;
    part.roll -= part.roll * share;
    part.size += (1 - part.size) * share;
    part.squash -= part.squash * share;
    part.crouch -= part.crouch * share;
    part.aloft = part.isUp = false;
    part.pace = null;
    if (Math.abs(part.roll) + Math.abs(part.pitch) < 0.05) part.pivot = 0;
    let left = part.state === 'stay' ? 1 : part.offset.length() + Math.abs(part.pitch) + Math.abs(part.roll) + Math.abs(part.size - 1) + Math.abs(Math.sin((part.heading - this.yaw) / 2));
    for (const [name, { turn, shift, size }] of this.toy.limbs) {
      turn.multiplyScalar(1 - share);
      shift.multiplyScalar(1 - share);
      // Whatever was hidden stays hidden until they have had time to change their pose.
      if (part.since > UNHIDE_AFTER) size.lerp(ONE, share);
      const still = turn.length() + shift.length() + size.distanceTo(ONE);
      if (still < 0.01) this.toy.limbs.delete(name);
      else left += still;
    }
    for (const [name, aim] of this.toy.aims) {
      aim.weight -= aim.weight * share;
      if (aim.weight < 0.01) this.toy.aims.delete(name);
      else left += aim.weight;
    }
    if (left < 0.02) this.part = null;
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
    const { part } = this;
    if (part && part.state !== 'on') this.recover(part, dt);
    const { halfWidth, height } = this.parts.terrain;
    const way = this.def.flip && this.def.move === 'drive' ? -1 : 1;
    const x = pose.x * halfWidth * way;
    const ground = height(this.home.x + x, this.home.z) - height(this.home.x, this.home.z);
    this.beckoning = Math.max(0, this.beckoning - dt);
    const wave = Math.sin((this.beckoning / BECKON_SECONDS) * Math.PI);
    const quiet = this.action || part ? 0 : stillness;
    const floats = this.toy.trait('floats') || (this.lift && !this.def.glued ? 0.7 : 0) || (this.toy.has('swims') ? 0.5 : 0);
    const bob = Math.sin(time * 1.25 + this.phase) * 0.035 * floats * stillness;
    // What is real keeps its shape. It never stretches, and hardly ever hops.
    const firm = this.isReal;
    const hop = firm ? 0 : wave * Math.abs(Math.sin(this.beckoning * 8)) * 0.12;
    const kept = (scale: number): number => (firm ? 1 + (scale - 1) * GIVE : scale);

    const { stage } = this;
    stage.position.set(x, this.lift + ground + (pose.y + hop) * this.fit.height + bob + this.fit.foot * size * kept(pose.scaleY), 0);
    this.perch?.scale.setScalar(Math.max(0.0001, this.fit.scale * size));
    this.face(x, dt, pose);
    if (part) {
      stage.position.add(part.offset);
      this.facing = part.heading;
    }
    stage.rotation.set(pose.bend * 0.45, this.facing + pose.spin + Math.sin(time * 0.6 + this.phase) * 0.05 * quiet, pose.tilt + Math.sin(this.beckoning * 15) * wave * 0.09 + (floats ? Math.sin(time * 0.9 + this.phase) * 0.035 * quiet : 0));
    if (this.def.move === 'swing') {
      // Fruit hangs from the top, so the bottom is what has to move.
      stage.position.x += Math.sin(pose.tilt) * this.fit.height;
      stage.position.y += (1 - Math.cos(pose.tilt)) * this.fit.height;
    }
    const away = 1 - pose.fold * 0.96;
    stage.scale.set(kept(pose.scaleX) * size * away, kept(pose.scaleY) * size * away, kept(pose.scaleX) * size * away);
    if (this.craft) {
      this.craft.update(dt, { x: stage.position.x, z: stage.position.z, heading: stage.rotation.y }, stillness);
      this.toy.ride = this.craft;
    }
    let speed = dt > 0 ? (x - this.wasAt) / dt : 0;
    this.wasAt = x;
    let walking = TRAVELS.has(this.def.move) && this.action !== null ? clamp(Math.abs(speed) * 0.8 + (this.def.move === 'stomp' ? 0.6 : 0)) : 0;
    if (part) {
      // People bend at the waist, and not at the ankles.
      const bows = this.toy.person && part.walks && !part.pivot;
      if (!bows) stage.rotation.x += part.pitch;
      stage.rotation.z += part.roll;
      const squash = this.chassis ? 0 : part.squash * (firm ? GIVE : 1);
      const big = part.size > 1 ? kept(part.size) : part.size;
      const wide = big * (1 + squash * 0.6);
      stage.scale.multiply(new Vector3(wide, big * (1 - squash), wide));
      if (part.pivot) {
        const middle = new Vector3(0, part.pivot * this.fit.height * part.size, 0);
        stage.position.add(middle).sub(middle.applyEuler(stage.rotation));
      }
      const moved = dt > 0 ? Math.hypot(part.offset.x - this.wasOff.x, part.offset.z - this.wasOff.z) / dt : 0;
      speed = dt > 0 ? (part.offset.x - this.wasOff.x) / dt : 0;
      const swum = dt > 0 ? part.offset.distanceTo(this.wasOff) / dt / Math.max(this.fit.height, this.fit.width) : 0;
      this.wasOff.copy(part.offset);
      const pace = moved / this.fit.height;
      const onTwoLegs = this.toy.has('folk');
      // Whoever rides along keeps hold.
      walking = part.walks && !this.chassis ? clamp(firm ? pace * 2.4 : moved * 1.1) : 0;
      const steps = firm && walking > 0 ? { often: stepsPerSecond(pace, onTwoLegs), long: stepLength(pace, onTwoLegs) } : null;
      this.toy.update(dt, time, { rolling: this.driven(dt, part) ?? moved * 0.55, walking, steps, gaze: this.gaze, liveliness: stillness, pace: swum, facing: part.heading, ...this.carry(dt, size * away) }, speed);
    } else this.toy.update(dt, time, { rolling: Math.abs(speed) * 0.55, walking, gaze: this.gaze, liveliness: stillness, pace: Math.abs(speed) / Math.max(this.fit.height, this.fit.width), facing: this.facing, ...this.carry(dt, size * away) }, speed);
    this.castBlob(x, ground, pose, size * away);
    if (this.dye) this.dye.color.lerp(this.dyeGoal, 1 - Math.exp(-7 * dt));
  }

  /** For an animal on real legs: tells them where its body is. */
  private carry(dt: number, size: number): { carried?: Carried | null; isUp?: boolean } {
    const { stage, toy, part, home, wasHere } = this;
    if (!toy.legs) return {};
    const { x, y, z } = stage.position;
    const [far, risen] = [Math.hypot(x - wasHere.x, z - wasHere.z), y - wasHere.y];
    wasHere.set(x, y, z);
    this.rested = dt > 0 && far / dt > 0.04 ? 0 : this.rested + dt;
    const isUp = (part?.isUp ?? false) || ((part?.walks ?? true) && this.rested < REST_AFTER);
    // Until it is all there, there is nothing to stand on.
    if (size < 0.98 || dt <= 0) return { carried: null, isUp };
    stage.updateMatrix();
    toy.root.updateMatrix();
    this.outward.multiplyMatrices(stage.matrix, toy.root.matrix);
    this.inward.copy(this.outward).invert();
    const under = y - this.groundAt(home.x + x, home.z + z);
    return {
      isUp,
      carried: {
        inward: this.inward, outward: this.outward, scale: this.fit.scale * stage.scale.y, x, z, heading: stage.rotation.y,
        ground: (fx, fz) => under + this.groundAt(home.x + fx, home.z + fz),
        aloft: part?.aloft ?? false, rising: risen / dt, pace: part?.pace ?? null, crouch: part?.crouch ?? 0, onFeet: part?.walks ?? true, ...(toy.person && part?.walks && !part.pivot ? { bow: part.pitch } : {}),
      },
    };
  }

  /** Lets a vehicle settle on its springs, and follow the ground under both its axles. Returns how fast its wheels go round. */
  private driven(dt: number, part: Part): number | null {
    const { chassis, toy, home, stage } = this;
    if (!chassis) return null;
    const [x, z] = [home.x + part.offset.x, home.z + part.offset.z];
    chassis.update(dt, { x, z, heading: part.heading, push: part.squash });
    toy.ride = chassis;
    const half = ((toy.trait('axles') || 0.6) * this.fit.scale) / 2;
    const under = (way: number): number => this.groundAt(x + Math.sin(part.heading) * half * way, z + Math.cos(part.heading) * half * way);
    const [ahead, behind] = [under(1), under(-1)];
    stage.rotation.x += Math.atan2(behind - ahead, half * 2);
    stage.position.y += (ahead + behind) / 2 - this.groundAt(x, z);
    return dt > 0 ? chassis.covered / dt / (Math.PI * 2 * (toy.trait('wheel') || 0.1) * this.fit.scale) : 0;
  }

  /** Turns to face the way it is going, then back towards the reader. */
  private face(x: number, dt: number, pose: Pose): void {
    const speed = dt > 0 ? (x - this.wasAt) / dt : 0;
    const going = this.def.move === 'drive' && this.action && pose.fold < 0.9;
    const goal = going ? (Math.PI / 2) * (this.def.flip ? -1 : 1) * 0.94 : this.yaw + (this.def.move === 'plod' && Math.abs(speed) > 0.05 ? Math.sign(speed) * 0.7 - this.yaw * 0.5 : 0);
    this.facing = ease(this.facing, goal, 7, dt);
  }

  private castBlob(x: number, ground: number, pose: Pose, size: number): void {
    const { part, home } = this;
    const [dx, dz] = [part?.offset.x ?? 0, part?.offset.z ?? 0];
    const below = part ? this.groundAt(home.x + dx, home.z + dz) - home.y : ground;
    const high = Math.max(0, this.lift + pose.y * this.fit.height + (part?.offset.y ?? 0) - (part ? below : 0));
    const near = Math.exp(-high * 1.5) * (part?.size ?? 1);
    const wide = this.fit.width * size * (1.15 + high * 0.25);
    this.shade.position.set(x + dx, below + 0.012, 0.02 + dz);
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
    if (this.part) this.part.state = 'off';
    this.part?.offset.set(0, 0, 0);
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
