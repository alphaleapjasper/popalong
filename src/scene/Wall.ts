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
  MeshStandardMaterial,
  Quaternion,
  Shape,
  Vector3,
  type Material,
} from 'three';
import type { Bookcase, Screen } from '../core/bookcase';
import type { Dressing, Ground, View } from '../data/bookcase';
import { factsOf } from '../data/toys';
import type { ArtFolder } from './art';
import { drawing, toyMaterial } from './matter';
import { sowLedge } from './grass';
import { dice } from './ground';
import { SharedShape } from './models';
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

/** The shelves are painted wood, with a paper frill. */
const CREAM = '#fff0d3';

/** Everything on the bookcase that is not a book: sky, hills, trees and shelves. */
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
      this.addSky(behind, from, ledge + bookHeight * 0.16, view.sky, next.sky, i === 0);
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
    this.addSky(behind, from, plan.height + this.screen.height, floor.sky, '#1d2152', false);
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
  private addSky(into: Group, from: number, to: number, above: string, below: string, isFirst: boolean): void {
    const { unit, y } = this.ruler;
    const width = this.screen.width * unit * SPARE * 1.2;
    const geometry = this.keep(new BufferGeometry());
    // Paler towards the hills, like a real sky. The very top is held back, so the title always has the same blue behind it.
    const stops = isFirst ? [from, to - (to - from) * 0.3, to] : [from, to];
    const points = stops.flatMap((at) => [-width / 2, y(at), 0, width / 2, y(at), 0]);
    const colours = stops.flatMap((_, i) => {
      const colour = new Color(above);
      if (i === stops.length - 1) colour.lerp(new Color(below), 0.25).lerp(new Color('#ffffff'), 0.3);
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

  /** Two rows of plump hills behind the books. */
  private addHills(into: Group, view: View, ledge: number, bookHeight: number, seed: number): void {
    const { unit, y } = this.ruler;
    const width = this.screen.width * unit * SPARE;
    const size = bookHeight * unit;
    view.hills.forEach((colour, row) => {
      const tall = size * (row ? 0.34 : 0.56);
      const shape = new Shape();
      const steps = 60;
      const top = (x: number): number => tall * (0.66 + 0.24 * Math.sin((x / size) * 1.7 + seed * 2.1 + row * 2) + 0.12 * Math.sin((x / size) * 4.3 + seed + row));
      shape.moveTo(-width / 2, 0);
      for (let i = 0; i <= steps; i += 1) {
        const x = (i / steps - 0.5) * width;
        shape.lineTo(x, top(x));
      }
      shape.lineTo(width / 2, 0);
      shape.closePath();
      const soft = size * 0.035;
      const geometry = this.keep(new ExtrudeGeometry(shape, { depth: size * 0.03, bevelEnabled: true, bevelThickness: soft, bevelSize: soft, bevelSegments: 5, curveSegments: 2 }));
      const hill = new Mesh(geometry, this.matt(colour));
      // Its foot is hidden inside the shelf, and must not show underneath.
      hill.position.set(0, y(ledge) + soft * 0.7 - size * 0.02, -size * 0.06 + row * size * 0.045);
      hill.receiveShadow = true;
      hill.castShadow = row > 0;
      into.add(hill);
    });
  }

  private matt(colour: string): Material {
    return this.keep(new MeshStandardMaterial({ color: colour, roughness: 0.92 }));
  }

  /** A thick shelf with a scalloped frill along its edge. It stays quiet, because the covers are what matters. */
  private addShelf(into: Group, at: number, bookHeight: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const width = this.screen.width * unit * SPARE;
    const [thick, deep, back] = [size * 0.05, size * 0.3, size * RECESS];
    const cream = this.matt(CREAM);
    const soft = thick * 0.3;
    const side = new Shape();
    side.moveTo(-width / 2, 0);
    side.lineTo(width / 2, 0);
    side.lineTo(width / 2, thick - soft * 2);
    side.lineTo(-width / 2, thick - soft * 2);
    side.closePath();
    const board = new Mesh(this.keep(new ExtrudeGeometry(side, { depth: deep + back - soft * 2, bevelEnabled: true, bevelThickness: soft, bevelSize: soft, bevelSegments: 6 })), cream);
    board.position.set(0, y(at) - thick + soft, soft - back);

    const count = Math.max(6, Math.round((this.screen.width * unit) / (size * 0.16)));
    const step = (this.screen.width * unit * 1.02) / count;
    const spare = Math.ceil((width / step - count) / 2);
    const left = -(count / 2 + spare) * step;
    const frill = new Shape();
    frill.moveTo(left, 0);
    for (let i = 0; i < count + spare * 2; i += 1) {
      const x = left + i * step;
      frill.absarc(x + step / 2, -thick * 0.3, step / 2, Math.PI, Math.PI * 2, false);
    }
    frill.lineTo(-left, 0);
    frill.closePath();
    const puff = thick * 0.1;
    const trim = new Mesh(this.keep(new ExtrudeGeometry(frill, { depth: thick * 0.08, bevelEnabled: true, bevelThickness: puff, bevelSize: puff, bevelSegments: 4, curveSegments: 20 })), cream);
    trim.position.set(0, y(at) - thick * 0.72, deep - thick * 0.42);
    for (const mesh of [board, trim]) {
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      into.add(mesh);
    }
  }

  /** The ground at the very bottom, with grass spilling over its edge. */
  private addTurf(into: Group, view: Ground, at: number, bookHeight: number, seed: number): void {
    const { unit, y } = this.ruler;
    const size = bookHeight * unit;
    const width = this.screen.width * unit * SPARE;
    const [thick, deep, back] = [size * 0.075, size * 0.34, size * RECESS];
    const soft = thick * 0.42;
    const rounded = (w: number, h: number): Shape => {
      const shape = new Shape();
      shape.moveTo(-w / 2, -h / 2);
      shape.lineTo(w / 2, -h / 2);
      shape.lineTo(w / 2, h / 2);
      shape.lineTo(-w / 2, h / 2);
      shape.closePath();
      return shape;
    };
    const bevel = { bevelEnabled: true, bevelThickness: soft, bevelSize: soft, bevelSegments: 5 };
    const board = this.keep(new ExtrudeGeometry(rounded(width, thick - soft * 2), { depth: deep + back - soft * 2, ...bevel }));
    const plank = new Mesh(board, this.matt('#c98d5a'));
    plank.position.set(0, y(at) - thick * 0.86, soft - back);

    // The turf hangs over in uneven scallops.
    const lip = new Shape();
    const step = size * 0.092;
    const count = Math.ceil(width / step);
    lip.moveTo(-width / 2, thick * 0.3);
    lip.lineTo(-width / 2, 0);
    for (let i = 0; i < count; i += 1) {
      const x = -width / 2 + i * step;
      const drop = thick * (0.62 + 0.32 * Math.sin(i * 2.3 + seed) + 0.2 * Math.sin(i * 5.1 + seed));
      lip.bezierCurveTo(x + step * 0.08, -drop * 1.3, x + step * 0.92, -drop * 1.3, x + step, 0);
    }
    lip.lineTo(width / 2 + step, thick * 0.3);
    lip.closePath();
    const puff = thick * 0.3;
    const turf = this.matt(view.turf);
    const drape = new Mesh(this.keep(new ExtrudeGeometry(lip, { depth: thick * 0.12, bevelEnabled: true, bevelThickness: puff, bevelSize: puff * 0.7, bevelSegments: 6, curveSegments: 16 })), turf);
    drape.position.set(0, y(at) - thick * 0.3, deep - puff);
    const top = new Mesh(this.keep(new ExtrudeGeometry(rounded(width, thick * 0.1), { depth: deep + back - soft, bevelEnabled: true, bevelThickness: puff * 0.6, bevelSize: puff * 0.4, bevelSegments: 3 })), turf);
    top.position.set(0, y(at) - thick * 0.1, puff - back);
    for (const mesh of [plank, drape, top]) {
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      into.add(mesh);
    }
    const grass = sowLedge(view.turf, width, deep, -back * 0.6, size, seed * 7 + 3, this.meadow, drawing.byHand ? 0.25 : 1);
    grass.position.y = y(at) - thick * 0.02;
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
