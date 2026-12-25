import {
  BufferAttribute,
  BufferGeometry,
  Color,
  ExtrudeGeometry,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  Quaternion,
  Shape,
  Vector3,
  type MeshStandardMaterial,
} from 'three';
import type { Bookcase, Screen } from '../core/bookcase';
import type { Dressing, Ground, View } from '../data/bookcase';
import { factsOf } from '../data/toys';
import type { ArtFolder } from './art';
import { sowLedge } from './grass';
import { drawing, madeOf, toyMaterial, type Finish } from './matter';
import { dice } from './ground';
import { SharedShape } from './models';
import { photograph } from './Place';
import type { Ruler } from './ruler';

/** The wall is a little further away than the books, so it has to be a little wider than the screen. */
const SPARE = 1.35;
/** How wide the landscapes are for their height. The same number is in studio/places/vista.py. */
const VISTA_SHAPE = 2.4;
/** How far behind the front of the shelf the landscape is, in book heights. */
const RECESS = 0.32;

/** A slice of the page that can be hidden while it is off the screen. */
export interface Band {
  readonly group: Group;
  readonly top: number;
  readonly bottom: number;
}

/** Something still to be put up, and the part of the page it belongs to. */
export interface Chore {
  readonly top: number;
  readonly bottom: number;
  /** The bookcase looks unfinished without it. */
  readonly essential: boolean;
  readonly run: () => Promise<void>;
}

/** The shelves are oiled oak. */
const OAK: Finish = { colour: '#94673c', surface: 'wood', along: 'x', rough: 0.52 };

/** Everything on the bookcase that is not a book: the landscapes and the shelves. */
export class Wall {
  readonly bands: Band[] = [];
  /** The scenery, in case only some of it is needed straight away. */
  readonly chores: Chore[] = [];
  private readonly rubbish: { dispose(): void }[] = [];
  private gone = false;
  /** For the grass and flowers, which grow in crowds. */
  private readonly meadow: MeshStandardMaterial;

  constructor(
    private readonly art: ArtFolder,
    private readonly ruler: Ruler,
    private readonly screen: Screen,
    private readonly paint: MeshStandardMaterial,
  ) {
    this.meadow = toyMaterial({ instanced: true });
    this.rubbish.push(this.meadow);
  }

  /** Puts up the shelves. The landscapes behind them are left as chores. */
  build(plan: Bookcase, dressing: Dressing): void {
    const { bookHeight, shelves } = plan;
    const views = shelves.map((_, i) => dressing.views[i] ?? dressing.floor);
    shelves.forEach(({ top, ledge }, i) => {
      const view = views[i] ?? dressing.floor;
      const next = views[i + 1] ?? dressing.floor;
      const from = i ? top - bookHeight * 0.16 : -this.screen.height * 1.5;
      const band = this.addBand(from, ledge + bookHeight * 0.16);
      const behind = this.recess(band.group, bookHeight);
      this.addSky(behind, from, ledge + bookHeight * 0.16, view, next.sky, i === 0);
      this.addVista(behind, view, from, ledge, bookHeight, i === 0);
      this.addShelf(band.group, ledge, bookHeight);
    });
    const { floor } = dressing;
    const from = plan.floor - bookHeight * 0.16;
    const ground = this.addBand(from, plan.height + this.screen.height);
    const foot = plan.height - (plan.height - plan.floor) * 0.05;
    const behind = this.recess(ground.group, bookHeight);
    this.addSky(behind, from, plan.height + this.screen.height, floor, '#06070e', false);
    this.addVista(behind, floor, from, foot, bookHeight, false);
    this.addTurf(ground.group, floor, foot, bookHeight * 1.6, 12);
  }

  private keep<T extends { dispose(): void }>(thing: T): T {
    this.rubbish.push(thing);
    return thing;
  }

  private addBand(top: number, bottom: number): Band {
    const band = { group: new Group(), top, bottom };
    this.bands.push(band);
    return band;
  }

  /** Somewhere for the scenery, set back from the books. */
  private recess(into: Group, bookHeight: number): Group {
    const behind = new Group();
    behind.position.z = -RECESS * bookHeight * this.ruler.unit;
    into.add(behind);
    return behind;
  }

  /** One stretch of sky, fading into the next. */
  private addSky(into: Group, from: number, to: number, { sky: above, horizon }: View, below: string, isFirst: boolean): void {
    const { unit, y } = this.ruler;
    const width = this.screen.width * unit * SPARE * 1.2;
    const geometry = this.keep(new BufferGeometry());
    // Paler towards the hills, like a real sky. The very top is held back, so the title always has the same blue behind it.
    const stops = isFirst ? [from, to - (to - from) * 0.42, to] : [from, to];
    const points = stops.flatMap((at) => [-width / 2, y(at), 0, width / 2, y(at), 0]);
    const colours = stops.flatMap((_, i) => {
      const colour = new Color(above);
      if (i === stops.length - 1) colour.set(horizon).lerp(new Color(below), 0.12);
      return [...colour.toArray(), ...colour.toArray()];
    });
    const faces = stops.slice(1).flatMap((_, i) => [i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3]);
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
    geometry.setAttribute('color', new BufferAttribute(new Float32Array(colours), 3));
    geometry.setIndex(faces);
    const sky = new Mesh(geometry, this.keep(new MeshBasicMaterial({ vertexColors: true })));
    sky.position.z = -0.1;
    into.add(sky);
  }

  /** A mesh made in book heights and then scaled, so that the grain of its surface is always the right size. */
  private piece(geometry: BufferGeometry, finish: Finish, size: number): Mesh {
    madeOf(geometry, finish);
    const mesh = new Mesh(this.keep(geometry), this.paint);
    mesh.scale.setScalar(size);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  /** The landscape behind a shelf. Its lower edge is hidden by the ledge, and whatever does not fit is left off at the top. */
  private addVista(into: Group, { vista }: View, from: number, ledge: number, bookHeight: number, essential: boolean): void {
    const { unit, y } = this.ruler;
    const foot = ledge + bookHeight * 0.03;
    const width = this.screen.width * SPARE * 1.2;
    const run = async (): Promise<void> => {
      const picture = await this.art.cover(vista).catch(() => null);
      if (!picture || this.gone) return; // There is always the sky.
      // As wide as the wall, or wider if it would not be tall enough.
      const least = Math.min(foot - from, bookHeight * 1.6);
      const tall = Math.max(width / VISTA_SHAPE, least);
      const shown = width / VISTA_SHAPE / tall;
      const top = Math.min(1, (foot - from) / tall);
      // If the sky goes on above it, the picture melts into that.
      const fade = top < 1 ? top : 0.8;
      const rows = [0, fade, top].map((up) => ({ at: y(foot - up * tall), v: up }));
      const geometry = this.keep(new BufferGeometry());
      geometry.setAttribute('position', new BufferAttribute(new Float32Array(rows.flatMap(({ at }) => [(-width / 2) * unit, at, 0, (width / 2) * unit, at, 0])), 3));
      geometry.setAttribute('uv', new BufferAttribute(new Float32Array(rows.flatMap(({ v }) => [0.5 - shown / 2, v, 0.5 + shown / 2, v])), 2));
      geometry.setAttribute('solid', new BufferAttribute(new Float32Array(rows.flatMap((_, row) => (row === 2 && top === 1 ? [0, 0] : [1, 1]))), 1));
      geometry.setIndex([0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4]);
      const view = new Mesh(geometry, this.keep(photograph(picture, true)));
      view.position.z = -0.05;
      view.renderOrder = -1;
      into.add(view);
    };
    this.chores.push({ top: from, bottom: ledge, essential, run });
  }

  /** A thick oak board, with a moulding along its edge. It stays quiet, because the covers are what matters. */
  private addShelf(into: Group, at: number, bookHeight: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const width = (this.screen.width * SPARE) / bookHeight;
    const [thick, deep, back] = [0.058, 0.3, RECESS];
    // The shape of its edge, seen from the side: rounded above, with a step and a hollow below.
    const edge = new Shape();
    edge.moveTo(-back, 0);
    edge.lineTo(deep - 0.014, 0);
    edge.quadraticCurveTo(deep, 0, deep, -0.014);
    edge.lineTo(deep, -thick * 0.52);
    edge.lineTo(deep - 0.009, -thick * 0.56);
    edge.quadraticCurveTo(deep - 0.011, -thick * 0.92, deep - 0.034, -thick);
    edge.lineTo(-back, -thick);
    edge.closePath();
    const board = new ExtrudeGeometry(edge, { depth: width, bevelEnabled: false, curveSegments: 8 });
    board.rotateY(-Math.PI / 2);
    board.translate(width / 2, 0, 0);
    const shelf = this.piece(board, OAK, size);
    // No two boards were cut from the same place in the tree.
    shelf.position.set(0, y(at), 0);
    into.add(shelf);
  }

  /** The ground at the very bottom, with grass spilling over its edge. */
  private addTurf(into: Group, view: Ground, at: number, bookHeight: number, seed: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const width = this.screen.width * unit * SPARE;
    const [deep, back] = [size * 0.34, size * RECESS];
    // A bank of earth, crumbling away in front, with the turf growing over its edge.
    const [across, down] = [150, 14];
    const [wide, front, rear, tall] = [width / size, deep / size, back / size, 0.17];
    const bank = new PlaneGeometry(1, 1, across, down);
    const [place, turf] = [bank.getAttribute('position') as BufferAttribute, bank.clone()];
    const random = dice(seed * 3 + 1);
    const jitter = Array.from({ length: across + 1 }, () => random());
    for (let j = 0; j <= down; j += 1)
      for (let i = 0; i <= across; i += 1) {
        const k = j * (across + 1) + i;
        const u = i / across - 0.5;
        const t = j / down;
        const lump = 0.012 * Math.sin(i * 1.7 + j * 2.3 + seed) + 0.016 * Math.sin(i * 0.61 - j * 1.1);
        place.setXYZ(k, u * wide, -0.004 - t * tall, front - 0.016 - 0.05 * t + lump * Math.sin(t * Math.PI));
        // The turf lies flat, and then hangs down in front as far as its roots will hold it.
        const over = Math.max(0, t - 0.45) / 0.55;
        const hang = 0.018 + 0.026 * (0.5 + 0.5 * Math.sin(i * 0.9 + seed)) * (jitter[i] ?? 0) + 0.012 * (jitter[i] ?? 0);
        (turf.getAttribute('position') as BufferAttribute).setXYZ(k, u * wide, over ? -over * over * hang : 0.003 * Math.sin(i * 2.1 + j), t < 0.45 ? -rear + (rear + front - 0.012) * (t / 0.45) : front - 0.012 + 0.016 * Math.sin(Math.min(1, over * 1.6) * (Math.PI / 2)));
      }
    for (const geometry of [bank, turf]) geometry.computeVertexNormals();
    const soil = this.piece(bank, { colour: '#4c3826', surface: 'soil', rough: 0.96 }, size);
    const lawn = this.piece(turf, { colour: view.turf, surface: 'turf', rough: 0.95, fuzz: 0.4 }, size);
    for (const mesh of [soil, lawn]) {
      mesh.position.y = y(at);
      into.add(mesh);
    }
    const grass = sowLedge(view.turf, width, deep, -back * 0.6, size, seed * 7 + 3, this.meadow, drawing.byHand ? 0.25 : 1);
    grass.position.y = y(at) - size * 0.002;
    this.keep(grass.geometry);
    this.keep(grass);
    into.add(grass);
    this.plantFlowers(into, view, at, bookHeight, seed, width, deep);
  }

  /** A few flowers along the front of the ground. */
  private plantFlowers(into: Group, view: Ground, at: number, bookHeight: number, seed: number, width: number, front: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const random = dice(seed * 13 + 5);
    for (const name of view.flowers) {
      const run = async (): Promise<void> => {
        const model = await this.art.model(name).catch(() => null);
        if (!model || this.gone) return;
        const { low, high } = factsOf(name).a;
        const count = Math.max(3, Math.round((width / size) * 2.6));
        const geometry = this.keep(new SharedShape(model.mesh.geometry));
        const flowers = this.keep(new InstancedMesh(geometry, this.meadow, count));
        const life = new Float32Array(count * 4);
        const tints = new Float32Array(count * 4).fill(1);
        for (let i = 0; i < count; i += 1) {
          const scale = ((0.1 + random() * 0.07) * size) / (high[1] - low[1]);
          const spot = new Vector3(((i + 0.2 + random() * 0.6) / count - 0.5) * width, -low[1] * scale, front * (0.72 + random() * 0.24));
          flowers.setMatrixAt(i, new Matrix4().compose(spot, new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), random() * 6.3), new Vector3().setScalar(scale)));
          life.set([0, 0.05, random() * 6.3, 0], i * 4);
          tints[i * 4 + 3] = 0;
        }
        geometry.setAttribute('aLife', new InstancedBufferAttribute(life, 4));
        geometry.setAttribute('aTint', new InstancedBufferAttribute(tints, 4));
        flowers.position.y = y(at);
        flowers.receiveShadow = true;
        flowers.frustumCulled = false;
        into.add(flowers);
      };
      this.chores.push({ top: at - bookHeight * 0.2, bottom: at, essential: false, run });
    }
  }

  dispose(): void {
    this.gone = true;
    for (const thing of this.rubbish.splice(0)) thing.dispose();
  }
}
