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
  type Material,
  type MeshStandardMaterial,
} from 'three';
import type { Bookcase, Screen } from '../core/bookcase';
import type { Dressing, Ground, View } from '../data/bookcase';
import { factsOf } from '../data/toys';
import type { ArtFolder } from './art';
import { sowLedge } from './grass';
import { hillRange, landOf } from './hills';
import { drawing, madeOf, toyMaterial, type Finish } from './matter';
import { dice } from './ground';
import { SharedShape } from './models';
import { mistOver } from './Puffs';
import type { Ruler } from './ruler';

/** The wall is a little further away than the books, so it has to be a little wider than the screen. */
const SPARE = 1.35;
/** These shine or float, so a shadow under them would look odd. */
const ALOFT_SPIN = 0.2;
/** How far behind the front of the shelf the scenery stands, in book heights. Far enough that no tree pokes through a cover. */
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

const RISEN = { value: 9 };
/** The shelves are oiled oak. */
const OAK: Finish = { colour: '#94673c', surface: 'wood', along: 'x', rough: 0.52 };

/** Everything on the bookcase that is not a book: sky, hills, trees and shelves. */
export class Wall {
  readonly bands: Band[] = [];
  /** The scenery, in case only some of it is needed straight away. */
  readonly chores: Chore[] = [];
  private readonly rubbish: { dispose(): void }[] = [];
  private gone = false;
  /** For the grass and flowers, which grow in crowds. */
  private readonly meadow: MeshStandardMaterial;
  /** For the hills. They are far off, so whatever covers them looks very fine. */
  private readonly distant: MeshStandardMaterial;

  constructor(
    private readonly art: ArtFolder,
    private readonly ruler: Ruler,
    private readonly screen: Screen,
    private readonly paint: MeshStandardMaterial,
  ) {
    this.meadow = toyMaterial({ instanced: true });
    this.distant = toyMaterial({ grain: 7 });
    this.rubbish.push(this.meadow, this.distant);
  }

  /** Puts up the shelves. The trees and clouds are left as chores. */
  build(plan: Bookcase, dressing: Dressing): void {
    const { bookHeight, shelves } = plan;
    const views = shelves.map((_, i) => dressing.views[i] ?? dressing.floor);
    shelves.forEach(({ top, ledge }, i) => {
      const view = views[i] ?? dressing.floor;
      const next = views[i + 1] ?? dressing.floor;
      const from = i ? top - bookHeight * 0.16 : -this.screen.height * 1.5;
      const band = this.addBand(from, ledge + bookHeight * 0.16);
      const start = i ? top - bookHeight * 0.16 : Math.min(0, top - bookHeight);
      const behind = this.recess(band.group, bookHeight);
      this.addSky(behind, from, ledge + bookHeight * 0.16, view, next.sky, i === 0);
      this.addHills(behind, view, ledge, bookHeight, i);
      this.addShelf(band.group, ledge, bookHeight);
      // Lower down, the shelf above is in the way of the top of the sky.
      this.furnish(behind, view, i ? start + (ledge - start) * 0.14 : start, ledge, bookHeight, 0.1);
    });
    const { floor } = dressing;
    const from = plan.floor - bookHeight * 0.16;
    const ground = this.addBand(from, plan.height + this.screen.height);
    const foot = plan.height - (plan.height - plan.floor) * 0.05;
    const behind = this.recess(ground.group, bookHeight);
    this.addSky(behind, from, plan.height + this.screen.height, floor, '#06070e', false);
    this.addHills(behind, floor, foot, bookHeight * 1.05, 11);
    this.addTurf(ground.group, floor, foot, bookHeight * 1.6, 12);
    this.furnish(behind, floor, from, foot, bookHeight, 0.18);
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
  private piece(geometry: BufferGeometry, finish: Finish | null, size: number): Mesh {
    if (finish) madeOf(geometry, finish);
    const mesh = new Mesh(this.keep(geometry), finish ? this.paint : this.distant);
    mesh.scale.setScalar(size);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  /** Two ranges of hills behind the books, the further one lost in the haze. */
  private addHills(into: Group, view: View, ledge: number, bookHeight: number, seed: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const halfWidth = (this.screen.width * SPARE) / bookHeight / 2;
    [0.6, 0.36].forEach((tall, row) => {
      const hill = this.piece(
        hillRange({ land: landOf(view.land), halfWidth, tall, thick: 0.05 + row * 0.02, at: 0, seed: seed * 2.1 + row * 2, rolls: 0.42, tree: 0.022 + row * 0.014, air: view.horizon, haze: row ? 0.22 : 0.52, light: view.light, detail: drawing.byHand ? 0.5 : 1 }),
        null,
        size,
      );
      // Its foot is hidden inside the shelf, and must not show underneath.
      hill.position.set(0, y(ledge) - size * 0.015, -size * 0.06 + row * size * 0.05);
      hill.castShadow = row > 0;
      into.add(hill);
    });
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

  /** Trees, houses, clouds and stars, which arrive when they are ready. */
  private furnish(into: Group, view: View, top: number, ledge: number, bookHeight: number, forward: number): void {
    const { unit, x, y } = this.ruler;
    const size = bookHeight * unit;
    const add = (prop: string, across: number, foot: number, tall: number, depth: number, stands: boolean): void => {
      const run = async (): Promise<void> => {
        const model = await this.art.model(prop).catch(() => null);
        if (!model || this.gone) return; // The hills are pretty enough without it.
        const { low, high } = factsOf(prop).a;
        const thing = new Mesh(model.mesh.geometry, this.paint);
        const scale = (tall * size) / (high[1] - low[1]);
        thing.scale.setScalar(scale);
        thing.position.set(x(across * this.screen.width), y(foot) - (stands ? low[1] * scale : ((low[1] + high[1]) / 2) * scale), depth * size);
        thing.rotation.y = (across - 0.5) * -ALOFT_SPIN;
        thing.castShadow = stands;
        thing.receiveShadow = stands;
        into.add(thing);
        thing.updateMatrix();
        const mist = mistOver(model, [{ matrix: thing.matrix, delay: 0, phase: across * 9, bob: 0 }], RISEN);
        if (!mist) return;
        this.rubbish.push(mist.geometry, mist.material as Material);
        into.add(mist);
      };
      this.chores.push({ top: foot - bookHeight, bottom: foot, essential: false, run });
    };
    for (const [prop, across, tall] of view.props) add(prop, across, ledge, tall, forward * 0.6, true);
    for (const [prop, across, down, tall] of view.aloft) add(prop, across, top + (ledge - top) * down, tall, -0.02, false);
  }

  dispose(): void {
    this.gone = true;
    for (const thing of this.rubbish.splice(0)) thing.dispose();
  }
}
