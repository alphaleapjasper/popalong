import {
  CanvasTexture,
  Color,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Material,
  Matrix4,
  Mesh,
  Quaternion,
  Vector3,
  type IUniform,
  type MeshStandardMaterial,
  type Object3D,
} from 'three';
import { pageDirection, pageNormal, room, type Vec3 } from '../core/fold';
import type { BookFormat } from '../core/layout';
import { clamp, ease, pull, smoothstep, still, type Spring } from '../core/spring';
import { curveThrough, distanceToLine, makeTerrain, WATER_LEVEL, type Terrain } from '../core/terrain';
import { placeOf } from '../data/files';
import type { PropSpot, SetDef } from '../data/scenery';
import { SETS } from '../data/sets';
import { factsOf } from '../data/toys';
import type { SpreadDef } from '../data/types';
import { Actor, type ActorParts } from './Actor';
import type { ArtFolder, ArtLoader } from './art';
import { pageShade, Place, printedPage } from './Place';
import { BOARD_THICKNESS, PAGE_THICKNESS } from './Book';
import { pageGeometry, pageMaterial } from './paper';
import { drawing, flatPage, propShadow, retire, toyMaterial, type Curl } from './matter';
import { sowGrass } from './grass';
import { makeHills } from './hills';
import { dice, groundMaterial, isWater, landGeometry, planGround, pondGeometry, seedOf, waterMaterial, type Shade } from './ground';
import { SharedShape, type Model } from './models';
import { Motes } from './Motes';
import { mistOver, type Hung } from './Puffs';

/** Seconds for a scene to climb all the way out of the page. */
const RISE_SECONDS = 1.35;
/** Props this wide straddle the gutter instead of standing on one page. */
const STRADDLES = 0.42;
const UP = new Vector3(0, 1, 0);
/** These hang in the air at the back, so they have no business casting shadows on the land. */
const HEAVENLY = new Set(['cloud', 'star', 'crescent', 'sundown', 'sun-paper', 'rainbow', 'galaxy', 'comet', 'planet-pink', 'planet-teal', 'planet-violet', 'firepole-ring']);

/** Frames you can see through, which hardly shade the ground at all. */
const AIRY = new Set(['pergola', 'race-arch', 'viaduct', 'crane', 'swing', 'railing', 'bridge', 'gantry', 'beanpoles', 'coral-arch']);

type Side = 'left' | 'right' | 'middle';
const SIDES: readonly Side[] = ['left', 'right', 'middle'];

let blobMap: CanvasTexture | null = null;
/** The soft dark patch under everybody's feet. One will do for the whole library. */
function blob(): CanvasTexture {
  if (blobMap) return blobMap;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 64;
  const pen = canvas.getContext('2d');
  const shade = pen?.createRadialGradient(32, 32, 2, 32, 32, 32);
  if (pen && shade) {
    shade.addColorStop(0, 'rgba(255,255,255,1)');
    shade.addColorStop(0.45, 'rgba(255,255,255,0.55)');
    shade.addColorStop(1, 'rgba(255,255,255,0)');
    pen.fillStyle = shade;
    pen.fillRect(0, 0, 64, 64);
  }
  blobMap = new CanvasTexture(canvas);
  return blobMap;
}

const toVector = ({ x, y, z }: Vec3): Vector3 => new Vector3(x, y, z);

interface Placed extends PropSpot {
  readonly x: number;
  readonly z: number;
  readonly scale: number;
  readonly side: Side;
  readonly delay: number;
}

interface Bent {
  readonly bend: number;
  readonly twist: number;
}

/** The real place of a page, if it has one for this shape of screen. Without a connection the page is set on the table instead. */
async function visitPlace(scenery: string, shape: BookFormat['name']): Promise<Place | null> {
  const name = placeOf(scenery, shape);
  if (!name) return null;
  return Place.visit(name).catch((error: unknown) => {
    if (navigator.onLine) throw error;
    return null;
  });
}

/** How high the open pages lie above the table: whichever side has the taller pile. The same sum is in studio/places/kit.py. */
function topOf(scenery: string): number {
  const page = Number(scenery.split('-')[1]);
  return Math.max(BOARD_THICKNESS + PAGE_THICKNESS * (5 - page), page > 1 ? BOARD_THICKNESS + PAGE_THICKNESS * (page - 1) : 0) + 0.004;
}

/** How deep the pages are under a photographed one. */
const PILE = 0.16;

/** The little world that grows out of two facing pages. */
export class World {
  readonly root = new Group();
  readonly puppets: readonly Actor[];
  readonly format: BookFormat;
  readonly terrain: Terrain;
  /** Things that wait behind the scenery until a scene needs them. */
  readonly extras: ReadonlyMap<string, Model>;
  readonly paint: MeshStandardMaterial;
  private readonly frames: Readonly<Record<Side, Group>> = { left: new Group(), right: new Group(), middle: new Group() };
  private readonly folder: ArtFolder;
  private readonly rise: IUniform<number>;
  private readonly curls: { readonly left: Curl; readonly right: Curl };
  private readonly land: readonly Mesh[];
  private readonly hills: readonly Mesh[];
  private readonly motes: readonly Motes[];
  private readonly rubbish: { dispose(): void }[];
  private space = 0;
  private swell: Spring = still(0);
  /** The real place round this page, if it has one. */
  readonly place: Place | null;
  /** While its parts are being handed to the graphics chip, it is there but too small to see. */
  private warming = false;

  private constructor(parts: {
    readonly puppets: readonly Actor[];
    readonly scenery: readonly (readonly [Side, Object3D])[];
    readonly land: readonly Mesh[];
    readonly hills: readonly Mesh[];
    readonly motes: readonly Motes[];
    readonly curls: World['curls'];
    readonly rise: IUniform<number>;
    readonly rubbish: { dispose(): void }[];
    readonly folder: ArtFolder;
    readonly format: BookFormat;
    readonly terrain: Terrain;
    readonly extras: World['extras'];
    readonly paint: MeshStandardMaterial;
    readonly place: Place | null;
  }) {
    this.place = parts.place;
    this.puppets = parts.puppets;
    this.format = parts.format;
    this.terrain = parts.terrain;
    this.extras = parts.extras;
    this.paint = parts.paint;
    this.land = parts.land;
    this.hills = parts.hills;
    this.motes = parts.motes;
    this.curls = parts.curls;
    this.rise = parts.rise;
    this.rubbish = parts.rubbish;
    this.folder = parts.folder;
    for (const side of SIDES) {
      this.frames[side].matrixAutoUpdate = false;
      this.root.add(this.frames[side]);
    }
    for (const [side, thing] of parts.scenery) this.frames[side].add(thing);
    for (const puppet of parts.puppets) this.frames[puppet.side].add(puppet.root);
    for (const { points } of parts.motes) this.frames.middle.add(points);
    this.root.visible = false;
    this.root.name = 'spread';
  }

  /**
   * `join` puts it into the book, out of sight, so that the graphics chip can get ready for it.
   * If the book is put away before then, nobody is `wanted` any more, and it is not worth finishing.
   */
  static async create(def: SpreadDef, format: BookFormat, loader: ArtLoader, detail: number, join: (root: Group) => void, wanted: () => boolean): Promise<World> {
    const art = loader.folder();
    try {
      const world = await World.assemble(def, format, art, detail);
      if (!wanted()) return world;
      join(world.root);
      await world.warmUp(art, wanted);
      return world;
    } catch (error) {
      art.close();
      throw error;
    }
  }

  private static async assemble(def: SpreadDef, format: BookFormat, art: ArtFolder, detail: number): Promise<World> {
    const set = SETS[def.scenery];
    if (!set) throw new Error(`Nobody has designed the scenery "${def.scenery}".`);
    const seed = seedOf(def.scenery);
    // Whoever lives on the page can be on their way already. Whether the scenery is needed depends on the place.
    for (const { art: name } of def.puppets) art.model(name).catch(() => undefined);
    const place = drawing.byHand ? null : await visitPlace(def.scenery, format.name);
    // On a photographed page the ground is flat, and slopes down to the street beyond the edge of the book.
    const lower = -(BOARD_THICKNESS * 1.4);
    const terrain: Terrain = place ? { ...makeTerrain({}, format), height: (x) => lower * smoothstep(format.pageWidth - 0.7, format.pageWidth + 2.1, Math.abs(x)) } : makeTerrain(set.land ?? {}, format);
    const rise = { value: 0 };
    const curls = { left: flatPage(format.pageWidth), right: flatPage(format.pageWidth) };
    const rubbish: { dispose(): void }[] = [];
    const keep = <T extends { dispose(): void }>(thing: T): T => {
      rubbish.push(thing);
      return thing;
    };

    const homes = def.puppets.map((p) => standAt(p, format, terrain));
    const spots = place ? [] : placeProps(set, def, format, terrain, homes, seed);
    const names = [...new Set(spots.map((s) => s.prop))];
    const toyPaint = keep(toyMaterial());
    const parts: ActorParts = { terrain, format, material: toyPaint, blob: blob() };
    const [models, puppets, extras] = await Promise.all([
      Promise.all(names.map((name) => art.model(name))),
      Promise.all(def.puppets.map((p, i) => Actor.create(p, homes[i] ?? new Vector3(), 0.3 + i * 0.07, art, parts))),
      Promise.all((def.extras ?? []).map(async (name) => [name, await art.model(name)] as const)),
    ]);
    if (place) {
      keep(place);
      for (const texture of place.textures) await art.printTexture(texture);
    }

    // Ground first: painted, then pressed into shape.
    const shades: Shade[] = spots.filter((s) => s.lift < 0.3 && footprint(s) > 0.1 && !AIRY.has(s.prop)).map((s) => ({ x: s.x, z: s.z, r: footprint(s) }));
    const picture = place ? null : keep(planGround(set, format, seed, shades, detail > 0.8 ? 1 : 0.7));
    if (picture) await art.printTexture(picture);
    const scenery: [Side, Object3D][] = [];
    const land: Mesh[] = [];
    const open = isWater(set.ground);
    if (place) {
      const pageTop = topOf(def.scenery);
      const sheet = pageGeometry(format.pageWidth, format.pageDepth, 0);
      for (const geometry of [sheet.back, sheet.edge]) geometry.dispose();
      keep(sheet.front);
      const left = keep(sheet.front.clone());
      left.scale(-1, 1, 1).getIndex()?.array.reverse();
      const pile = pageGeometry(format.pageWidth, format.pageDepth, PILE);
      for (const geometry of [pile.front, pile.back]) geometry.dispose();
      const piles = { right: keep(pile.edge), left: keep(pile.edge.clone()) };
      piles.left.scale(-1, 1, 1).getIndex()?.array.reverse();
      left.getAttribute('normal').array.fill(0).forEach((_, i, list) => void (i % 3 === 1 && (list[i] = 1)));
      for (const side of ['left', 'right'] as const) {
        const print = new Mesh(side === 'left' ? left : sheet.front, keep(printedPage(place, side, curls[side], pageTop)));
        const shade = new Mesh(side === 'left' ? left : sheet.front, keep(pageShade()));
        shade.receiveShadow = true;
        shade.position.y = 0.006;
        // The pages under it, seen from the edge.
        const pile = new Mesh(side === 'left' ? piles.left : piles.right, keep(pageMaterial(curls[side], undefined, true)));
        pile.position.y = -PILE / 2 - 0.001;
        pile.receiveShadow = true;
        for (const mesh of [print, shade, pile]) mesh.frustumCulled = false;
        scenery.push([side, print], [side, shade], [side, pile]);
      }
    }
    for (const side of ['left', 'right'] as const) {
      if (!picture) break;
      const material = keep<Material>(open ? waterMaterial(set.ground, curls[side], true) : groundMaterial(picture, set.ground, curls[side], rise));
      const mesh = new Mesh(keep(landGeometry(side, terrain, detail)), material);
      mesh.receiveShadow = true;
      // Its outline changes as the page curls.
      mesh.frustumCulled = false;
      land.push(mesh);
      scenery.push([side, mesh]);
    }
    const pond = open || place ? null : pondGeometry(set, format, WATER_LEVEL);
    if (pond) {
      const water = new Mesh(keep(pond), keep(waterMaterial(set.ground, flatPage(format.pageWidth), false)));
      water.receiveShadow = true;
      land.push(water);
      scenery.push(['middle', water]);
    }
    const distant = keep(toyMaterial({ grain: 2.6 }));
    const hills = (place ? [] : (set.ridges ?? [])).map((ridge) => makeHills(ridge, set.ground, def.mood, format, terrain, distant, keep, detail));
    for (const hill of hills) scenery.push(['middle', hill]);

    const propPaint = keep(toyMaterial({ instanced: true, rise }));
    const shadow = keep(propShadow(rise));
    names.forEach((name, i) => {
      const model = models[i];
      if (!model) return;
      for (const side of SIDES) {
        const mine = spots.filter((s) => s.prop === name && s.side === side);
        if (mine.length) for (const thing of plant(model, mine, propPaint, shadow, terrain, seed + i, keep, rise)) scenery.push([side, thing]);
      }
    });
    const road = set.path ? curveThrough(set.path.points, 24).map(([x, z]) => [x * format.pageWidth, (z * format.pageDepth) / 2] as const) : [];
    const half = (set.path?.width ?? 0) / 2;
    const room = (x: number, z: number): number => {
      const clear = road.length ? smoothstep(half * 1.02, half * 1.02 + 0.16, distanceToLine(x, z, road)) : 1;
      // Shorter round everybody's feet, so that nobody wades.
      return homes.reduce((least, home, i) => ((def.puppets[i]?.lift ?? 0) > 0.3 ? least : Math.min(least, 0.38 + 0.62 * smoothstep(0.2, 0.55, Math.hypot(x - home.x, z - home.z)))), clear);
    };
    const density = drawing.byHand ? 0.1 : detail > 0.8 ? 1 : 0.6;
    for (const side of ['left', 'right'] as const) {
      const lawn = place ? null : sowGrass({ kind: set.ground, terrain, side, seed: seed + (side === 'left' ? 31 : 67), density, paint: propPaint, room });
      if (!lawn) continue;
      keep(lawn.geometry);
      keep(lawn);
      scenery.push([side, lawn]);
    }
    const size = { width: format.pageWidth, height: format.sceneryHeight, depth: format.pageDepth / 2 };
    const motes = (place ? [] : (set.air ?? [])).map((air) => keep(new Motes(air, size, seed, rise)));
    return new World({ puppets, scenery, land, hills, motes, curls, rise, rubbish, folder: art, format, terrain, extras: new Map(extras), paint: toyPaint, place });
  }

  /** Hands everything to the graphics chip a little at a time, so that turning to this page never stutters. */
  private async warmUp(art: ArtFolder, wanted: () => boolean): Promise<void> {
    const things = [...SIDES.flatMap((side) => this.frames[side].children)];
    for (const thing of things) thing.visible = false;
    this.warming = true;
    this.root.visible = true;
    this.pose(Math.PI, 0, -40);
    // Without a chip there is nothing to get ready but time to lose, so they go in handfuls.
    const handful = drawing.byHand ? 6 : 1;
    for (let i = 0; i < things.length && wanted(); i += handful) {
      const next = things.slice(i, i + handful);
      await art.print(() => next.forEach((thing) => (thing.visible = true)));
    }
    await art.print(() => undefined);
    this.warming = false;
    this.root.visible = false;
  }

  private pose(leftAngle: number, rightAngle: number, hingeY: number): void {
    const outward = pageDirection(leftAngle);
    place(this.frames.left, new Vector3(-outward.x, -outward.y, 0), toVector(pageNormal(leftAngle, 'left')), hingeY);
    place(this.frames.right, toVector(pageDirection(rightAngle)), toVector(pageNormal(rightAngle, 'right')), hingeY);
    const between = (leftAngle + rightAngle) / 2;
    place(this.frames.middle, new Vector3(Math.sin(between), -Math.cos(between), 0), toVector(pageDirection(between)), hingeY);
  }

  /** Follows the two pages it is growing from. A bend is how much a page is curling, seen from its right-hand face. */
  foldTo(leftAngle: number, rightAngle: number, hingeY: number, left: Bent, right: Bent): void {
    if (this.warming) return;
    const opening = leftAngle - rightAngle;
    this.root.visible = opening > 0.05;
    this.space = room(opening);
    if (!this.root.visible) return;
    this.curls.left.bend.value = -left.bend;
    this.curls.left.twist.value = -left.twist;
    this.curls.right.bend.value = right.bend;
    this.curls.right.twist.value = right.twist;
    this.pose(leftAngle, rightAngle, hingeY);
  }

  /** Where somebody stands who is this far across the pages, and this far towards the reader. */
  spot(x: number, z: number, up = 0): Vector3 {
    const at = standAt({ x, z }, this.format, this.terrain);
    at.y += up * (this.format.sceneryHeight / 2.55);
    return at;
  }

  /** From a place on the page to a place in the room, and back. */
  toRoom(at: Vector3): Vector3 {
    this.frames.middle.updateWorldMatrix(true, false);
    return at.clone().applyMatrix4(this.frames.middle.matrixWorld);
  }

  toPage(at: Vector3): Vector3 {
    this.frames.middle.updateWorldMatrix(true, false);
    return at.clone().applyMatrix4(this.frames.middle.matrixWorld.clone().invert());
  }

  /** Puts something on the page, just for a scene. */
  bringOn(thing: Object3D): void {
    this.frames.middle.add(thing);
  }

  /** Whether everybody is up and about. */
  get isUp(): boolean {
    return this.rise.value > 0.55;
  }

  update(dt: number, time: number, stillness: number): void {
    if (!this.root.visible || this.warming) return;
    const ready = this.space > 0.72;
    // Up in its own time, but down as fast as the closing pages need.
    const grown = ready ? this.rise.value + dt / RISE_SECONDS : ease(this.rise.value, 0, 6, dt);
    this.rise.value = clamp(Math.min(grown, this.space * 1.02));
    this.swell = pull(this.swell, ready ? 1 : this.space * 0.4, 9, 0.55, dt);
    const high = Math.max(0.02, Math.min(this.swell.at, 0.1 + this.space));
    for (const mesh of this.land) mesh.scale.y = high;
    for (const [i, hill] of this.hills.entries()) {
      hill.scale.y = Math.max(0.001, high * clamp(this.rise.value * 3.2 - i * 0.25, 0, 1));
      hill.visible = hill.scale.y > 0.02;
    }
    for (const puppet of this.puppets) puppet.update(dt, time, this.rise.value, stillness);
  }

  /** `pixels` is how tall something one unit high would look from one unit away. */
  setScale(pixels: number): void {
    for (const mote of this.motes) mote.setScale(pixels);
  }

  dispose(): void {
    for (const puppet of this.puppets) puppet.dispose();
    for (const thing of this.rubbish.splice(0)) {
      if (thing instanceof Material) retire(thing);
      else thing.dispose();
    }
    this.root.removeFromParent();
    this.folder.close();
  }
}

function place(frame: Group, across: Vector3, up: Vector3, hingeY: number): void {
  frame.matrix.copy(new Matrix4().makeBasis(across, up, new Vector3(0, 0, 1)).setPosition(0, hingeY, 0));
  frame.matrixWorldNeedsUpdate = true;
}

/** Where a character stands: their place in the story, on the ground under it. */
function standAt({ x, z }: { readonly x: number; readonly z: number }, format: BookFormat, { height }: Terrain): Vector3 {
  const far = -format.pageDepth * 0.2 + 0.1;
  const near = format.pageDepth / 2 - 0.36;
  const [px, pz] = [x * (format.pageWidth - 0.22), far + z * (near - far)];
  return new Vector3(px, height(px, pz), pz);
}

function footprint({ prop, scale }: Placed): number {
  const { low, high } = factsOf(prop).a;
  return (Math.max(high[0] - low[0], (high[2] - low[2]) * 0.9) * scale) / 2;
}

/** Finds a place for every piece of scenery, keeping the scattered ones out of everybody's way. */
function placeProps(set: SetDef, def: SpreadDef, format: BookFormat, terrain: Terrain, homes: readonly Vector3[], seed: number): Placed[] {
  const random = dice(seed);
  const [w, d] = [format.pageWidth, format.pageDepth / 2];
  // Narrow pages have less room, so the scenery is a little smaller there.
  const squeeze = format.name === 'tall' ? 0.86 : 1;
  const high = format.sceneryHeight / 2.55;
  const settle = (spot: PropSpot, delay: number): Placed => {
    const [x, z] = [spot.at[0] * w, spot.at[1] * d];
    const { low, high: top } = factsOf(spot.prop).a;
    const wide = ((top[0] - low[0]) * spot.size * squeeze) / 2;
    const side = Math.abs(x) < wide * 0.7 && wide > STRADDLES * 0.5 ? 'middle' : x < 0 ? 'left' : 'right';
    return { ...spot, x, z, lift: (spot.lift > 1 ? 1 + (spot.lift - 1) * 0.74 : spot.lift) * high, scale: spot.size * squeeze, side, delay };
  };
  const fixed = set.props.map((spot) => settle(spot, 0.12 + Math.abs(spot.at[0]) * 0.22 + (1 + spot.at[1]) * 0.12 + random() * 0.2 + (spot.lift > 0.5 ? 0.3 : 0)));
  const taken = [
    ...homes.map((home, i) => ({ x: home.x, z: home.z, r: (def.puppets[i]?.lift ?? 0) > 0.5 ? 0.1 : 0.3 + (def.puppets[i]?.h ?? 1) * 0.12 })),
    ...fixed.filter((s) => s.lift < 0.3).map((s) => ({ x: s.x, z: s.z, r: footprint(s) * 0.75 })),
  ];
  const path = set.path ? set.path.points.map(([x, z]) => [x * w, z * d] as const) : [];
  const onPath = (x: number, z: number): boolean => {
    for (let i = 1; i < path.length; i += 1) {
      const [ax, az] = path[i - 1] ?? [0, 0];
      const [bx, bz] = path[i] ?? [0, 0];
      const t = clamp(((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2 || 1));
      if (Math.hypot(x - ax - (bx - ax) * t, z - az - (bz - az) * t) < (set.path?.width ?? 0) * 0.62) return true;
    }
    return false;
  };
  const sprinkled = (set.scatter ?? []).flatMap(({ prop, count, within: [left, far, right, near], size: [least, most] }) => {
    const found: Placed[] = [];
    for (let tries = 0; tries < count * 8 && found.length < count; tries += 1) {
      const at = [left + random() * (right - left), far + random() * (near - far)] as const;
      const [x, z] = [at[0] * w, at[1] * d];
      if (Math.abs(x) > terrain.halfWidth - 0.1 || Math.abs(z) > terrain.halfDepth - 0.08 || Math.abs(x) < 0.06) continue;
      if (terrain.wetness(x, z) > 0.02 && prop !== 'lily-pad') continue;
      if (prop === 'lily-pad' && terrain.wetness(x, z) < 0.9) continue;
      if (onPath(x, z) || taken.some((t) => Math.hypot(t.x - x, t.z - z) < t.r)) continue;
      const spot = settle({ prop, at, size: least + random() * (most - least), turn: random() * 360, lift: 0 }, 0.45 + random() * 0.75);
      found.push(spot);
      taken.push({ x, z, r: Math.min(0.16, footprint(spot) * 0.9) });
    }
    return found;
  });
  return [...fixed, ...sprinkled];
}

/** Many copies of one prop, drawn in one go. Each has its own moment to spring up. */
function plant(model: Model, spots: readonly Placed[], paint: MeshStandardMaterial, shadow: Material, terrain: Terrain, seed: number, keep: <T extends { dispose(): void }>(thing: T) => T, rise: IUniform<number>): Object3D[] {
  const random = dice(seed);
  const { mesh, notes } = model;
  // Shares its points with every other copy, but has its own list of places.
  const geometry = keep(new SharedShape(mesh.geometry));
  const sways = Number((notes as unknown as Record<string, unknown>).sways ?? 0);
  const turns = (notes as unknown as Record<string, unknown>).turns ? 0.5 : 0;
  const life = new Float32Array(spots.length * 4);
  const tints = new Float32Array(spots.length * 4);
  const planted = keep(new InstancedMesh(geometry, paint, spots.length));
  const matrix = new Matrix4();
  const colour = new Color();
  const hung: Hung[] = [];
  spots.forEach((spot, i) => {
    const y = spot.lift > 0 ? spot.lift : terrain.height(spot.x, spot.z) - 0.012;
    matrix.compose(new Vector3(spot.x, y, spot.z), new Quaternion().setFromAxisAngle(UP, (spot.turn * Math.PI) / 180), new Vector3().setScalar(spot.scale));
    planted.setMatrixAt(i, matrix);
    const [phase, bob] = [random() * 6.3, spot.lift > 0.4 && !turns ? 0.035 : 0];
    life.set([spot.delay, sways, phase, bob], i * 4);
    hung.push({ matrix: matrix.clone(), delay: spot.delay, phase, bob });
    colour.set(spot.tint ?? '#ffffff').toArray(tints, i * 4);
    tints[i * 4 + 3] = turns;
  });
  geometry.setAttribute('aLife', new InstancedBufferAttribute(life, 4));
  geometry.setAttribute('aTint', new InstancedBufferAttribute(tints, 4));
  planted.customDepthMaterial = shadow as InstancedMesh['customDepthMaterial'];
  planted.castShadow = spots.some((s) => !HEAVENLY.has(s.prop));
  planted.receiveShadow = true;
  planted.computeBoundingSphere();
  if (planted.boundingSphere) planted.boundingSphere.radius += 0.4;
  const mist = mistOver(model, hung, rise);
  if (!mist) return [planted];
  keep(mist.geometry);
  keep(mist.material as Material);
  return [planted, mist];
}
