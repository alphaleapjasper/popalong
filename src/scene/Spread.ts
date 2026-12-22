import { Group, Matrix4, Mesh, PlaneGeometry, Vector3, type BufferAttribute, type Material, type Texture } from 'three';
import { pageDirection, pageNormal, solveVFold, type Vec3 } from '../core/fold';
import type { BookFormat } from '../core/layout';
import { COLOUR_NAMES, type SpreadDef } from '../data/types';
import { spriteInfo, type ArtFolder, type ArtLoader } from './art';
import { Puppet } from './Puppet';
import { cutoutBack, cutoutFront } from './paper';

/** Angle between the glue lines and the gutter. Close to a right angle gives a crisp, late pop. */
export const FOLD_PHI = (79 * Math.PI) / 180;
/** Below this opening the scenery would poke out of the book, so it stays tucked away. */
const SCENERY_SHOWS = 0.85;
/** Puppets unfold between these two openings. */
const PUPPETS_START = 0.75;
const PUPPETS_FULL = 1.9;

interface Layer {
  readonly left: Mesh;
  readonly right: Mesh;
  /** Where its crease meets the gutter. */
  readonly z: number;
}

const toVector = ({ x, y, z }: Vec3): Vector3 => new Vector3(x, y, z);

/** Everything that pops up between two facing pages. */
export class Spread {
  readonly root = new Group();
  readonly puppets: readonly Puppet[];
  private readonly layers: readonly Layer[];
  private readonly leftPage = new Group();
  private readonly rightPage = new Group();
  private readonly folder: ArtFolder;

  private constructor(layers: readonly Layer[], puppets: readonly Puppet[], folder: ArtFolder) {
    this.layers = layers;
    this.puppets = puppets;
    this.folder = folder;
    for (const page of [this.leftPage, this.rightPage]) {
      page.matrixAutoUpdate = false;
      this.root.add(page);
    }
    for (const { left, right } of layers) this.root.add(left, right);
    for (const puppet of puppets) (puppet.side === 'left' ? this.leftPage : this.rightPage).add(puppet.root);
    this.root.visible = false;
    this.root.name = 'spread';
  }

  static async create(def: SpreadDef, format: BookFormat, loader: ArtLoader): Promise<Spread> {
    const art = loader.folder();
    try {
      return await Spread.assemble(def, format, art);
    } catch (error) {
      art.close();
      throw error;
    }
  }

  private static async assemble(def: SpreadDef, format: BookFormat, art: ArtFolder): Promise<Spread> {
    const scene = def.scenery.startsWith('scene-') ? def.scenery : `scene-${def.scenery}`;
    const backZ = -format.pageDepth * 0.2;
    const midZ = -format.pageDepth * 0.085;
    const [backArt, midArt] = await Promise.all([art.load(`${scene}-back`), art.load(`${scene}-mid`)]);
    const layers = [
      makeLayer(backArt, spriteInfo(`${scene}-back`), format, backZ, format.sceneryHeight),
      makeLayer(midArt, spriteInfo(`${scene}-mid`), format, midZ, format.sceneryHeight * 0.36),
    ];
    const front = format.pageDepth / 2 - 0.28;
    const puppets = await Promise.all(
      def.puppets.map((p) => {
        const x = p.x * (format.pageWidth - 0.1);
        const recess = Math.abs(x) / Math.tan(FOLD_PHI);
        const z = backZ + 0.1 + p.z * (front - backZ - 0.1) - recess * (1 - p.z);
        return Puppet.create(p, format, x, z, art);
      }),
    );
    const coco = puppets.find((p) => p.def.art === 'coco');
    if (coco) {
      const dyes = COLOUR_NAMES.filter((c) => c !== 'rainbow' && def.puppets.some((p) => p.colour === c));
      await Promise.all(dyes.map((c) => coco.prepare(`coco-${c}`, art)));
    }
    return new Spread(layers, puppets, art);
  }

  /** Folds all the paper to match the two pages it is glued to. */
  foldTo(leftAngle: number, rightAngle: number, hingeY: number): void {
    const opening = leftAngle - rightAngle;
    this.root.visible = opening > SCENERY_SHOWS;
    if (!this.root.visible) return;

    const { crease, leftBase, rightBase } = solveVFold(leftAngle, rightAngle, FOLD_PHI);
    const up = toVector(crease);
    for (const { left, right, z } of this.layers) {
      const foot = new Vector3(0, hingeY, z);
      glue(right, toVector(rightBase), up, foot);
      glue(left, toVector(leftBase).negate(), up, foot);
    }
    const outward = pageDirection(leftAngle);
    placePage(this.leftPage, new Vector3(-outward.x, -outward.y, 0), toVector(pageNormal(leftAngle, 'left')), hingeY);
    placePage(this.rightPage, toVector(pageDirection(rightAngle)), toVector(pageNormal(rightAngle, 'right')), hingeY);
    const unfolded = Math.min(1, Math.max(0, (opening - PUPPETS_START) / (PUPPETS_FULL - PUPPETS_START)));
    for (const puppet of this.puppets) puppet.foldTo(opening, FOLD_PHI, unfolded);
  }

  update(dt: number, time: number, stillness: number): void {
    if (this.root.visible) for (const puppet of this.puppets) puppet.update(dt, time, stillness);
  }

  dispose(): void {
    for (const puppet of this.puppets) puppet.dispose();
    for (const { left, right } of this.layers) {
      for (const mesh of [left, right]) mesh.geometry.dispose();
      for (const mesh of [left, ...left.children]) ((mesh as Mesh).material as Material).dispose();
    }
    this.root.removeFromParent();
    this.folder.close();
  }
}

function glue(mesh: Mesh, along: Vector3, up: Vector3, foot: Vector3): void {
  const facing = new Vector3().crossVectors(along, up);
  mesh.matrix.makeBasis(along, up, facing).setPosition(foot);
  mesh.matrixWorldNeedsUpdate = true;
}

function placePage(page: Group, across: Vector3, up: Vector3, hingeY: number): void {
  const forward = new Vector3(0, 0, 1);
  page.matrix.copy(new Matrix4().makeBasis(across, up, forward).setPosition(0, hingeY, 0));
  page.matrixWorldNeedsUpdate = true;
}

/** Two halves of one picture, meeting at the crease. */
function makeLayer(map: Texture, art: { w: number; h: number }, format: BookFormat, z: number, height: number): Layer {
  const panel = format.pageWidth / Math.sin(FOLD_PHI) - 0.04;
  const shown = Math.min(1, (panel * 2) / ((height * art.w) / art.h));
  const front = cutoutFront(map);
  const back = cutoutBack(map);
  const half = (side: 'left' | 'right'): Mesh => {
    const sheet = new PlaneGeometry(panel, height, 1, 1);
    sheet.translate(side === 'left' ? -panel / 2 : panel / 2, height / 2, 0);
    const uv = sheet.getAttribute('uv') as BufferAttribute;
    for (let i = 0; i < uv.count; i += 1) {
      const across = (uv.getX(i) + (side === 'left' ? -1 : 0)) / 2;
      uv.setX(i, 0.5 + across * shown);
    }
    const mesh = new Mesh(sheet, front);
    const reverse = new Mesh(sheet, back);
    mesh.add(reverse);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    return mesh;
  };
  return { left: half('left'), right: half('right'), z };
}
