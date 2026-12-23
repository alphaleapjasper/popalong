import { BoxGeometry, CanvasTexture, Group, Mesh, MeshLambertMaterial, type BufferGeometry, type Texture } from 'three';
import { bookFormat, type BookFormat } from '../core/layout';
import {
  createLeaves,
  dragLeaf,
  goTo,
  isSettled,
  openness,
  releaseLeaf,
  stepLeaves,
  type LeavesState,
  type TurnDirection,
} from '../core/leaves';
import type { BookDef } from '../data/types';
import type { ArtFolder, ArtLoader } from './art';
import { paintCover } from './cover';
import { PAPER, pageGeometry, showWholePicture } from './paper';
import { Spread } from './Spread';

const PAGE_THICKNESS = 0.035;
const BOARD_THICKNESS = 0.07;
const BOARD_OVERHANG = 0.07;
const COVER_PICTURE_ASPECT = 0.8;

/** A complete pop-up book. Its origin is the gutter, at table height. */
export class Book {
  readonly root = new Group();
  readonly def: BookDef;
  readonly format: BookFormat;
  leaves: LeavesState;

  private readonly art: ArtLoader;
  private readonly folder: ArtFolder;
  private readonly pivots: Group[] = [];
  private readonly spreads = new Map<number, Spread>();
  private readonly loading = new Map<number, Promise<void>>();
  private readonly geometries: BufferGeometry[] = [];
  private readonly materials: MeshLambertMaterial[] = [];
  private readonly printed: MeshLambertMaterial;
  private cover: CanvasTexture | null = null;
  /** Goes up each time the book is put away, so late downloads know they are too late. */
  private outing = 0;
  private gone = false;

  constructor(def: BookDef, aspect: number, art: ArtLoader) {
    this.def = def;
    this.art = art;
    this.folder = art.folder();
    this.format = bookFormat(aspect);
    this.leaves = createLeaves(def.spreads.length);
    this.printed = this.material(PAPER);
    this.build();
    this.pose();
  }

  /** Paints the cover. The rest of the book loads when it is opened. */
  async prepareCover(): Promise<void> {
    const shown = Math.min(1, this.format.pageWidth / this.format.pageDepth / COVER_PICTURE_ASPECT);
    const cover = await paintCover(this.def, shown, this.art);
    if (this.gone) {
      cover.dispose();
      return;
    }
    this.cover = cover;
    const face = this.pivots[0]?.getObjectByName('front') as Mesh | undefined;
    if (!face) return;
    showWholePicture(face.geometry, this.coverWidth, this.coverDepth, COVER_PICTURE_ASPECT);
    face.material = this.material('#ffffff', this.cover);
  }

  async prepareGround(): Promise<void> {
    if (this.printed.map) return;
    this.printed.map = await this.folder.load(this.def.ground);
    this.printed.color.set('#ffffff');
    this.printed.needsUpdate = true;
  }

  /** Makes sure a spread is ready to pop up. Safe to call as often as you like. */
  prepareSpread(number: number): Promise<void> {
    const def = this.def.spreads[number - 1];
    if (!def) return Promise.resolve();
    const started = this.loading.get(number);
    if (started) return started;
    const { outing } = this;
    const work = Spread.create(def, this.format, this.art).then((spread) => {
      if (outing !== this.outing || this.loading.get(number) !== work) {
        spread.dispose();
        return;
      }
      this.spreads.set(number, spread);
      this.root.add(spread.root);
      this.pose();
    });
    // Forget a failure, so that trying again really does try again.
    work.catch(() => {
      if (this.loading.get(number) === work) this.loading.delete(number);
    });
    this.loading.set(number, work);
    return work;
  }

  /** Lets go of pages that are too far away to be turned to next. */
  forgetFarFrom(page: number): void {
    for (const [number, spread] of this.spreads) {
      if (Math.abs(number - page) <= 2) continue;
      spread.dispose();
      this.spreads.delete(number);
      this.loading.delete(number);
    }
  }

  get loadedSpreads(): number {
    return this.root.children.filter((child) => child.name === 'spread').length;
  }

  spread(number: number): Spread | undefined {
    return this.spreads.get(number);
  }

  get pageCount(): number {
    return this.def.spreads.length;
  }

  get current(): number {
    return this.leaves.spread;
  }

  get settled(): boolean {
    return isSettled(this.leaves);
  }

  /** How far open the current spread is, from 0 to 1. */
  get openAmount(): number {
    return openness(this.leaves, this.current) / Math.PI;
  }

  turnTo(spread: number): void {
    this.leaves = goTo(this.leaves, spread);
  }

  drag(direction: TurnDirection, progress: number): void {
    this.leaves = dragLeaf(this.leaves, direction, progress);
  }

  release(speed: number): void {
    this.leaves = releaseLeaf(this.leaves, speed);
  }

  update(dt: number, time: number, stillness: number): void {
    if (!this.settled) {
      this.leaves = stepLeaves(this.leaves, dt);
      this.pose();
    }
    for (const spread of this.spreads.values()) spread.update(dt, time, stillness);
  }

  /** Puts the pop-ups away but keeps the cover for the shelf. */
  putAway(): void {
    this.outing += 1;
    for (const spread of this.spreads.values()) spread.dispose();
    this.spreads.clear();
    this.loading.clear();
    this.leaves = createLeaves(this.pageCount);
    this.pose();
  }

  dispose(): void {
    this.gone = true;
    this.putAway();
    this.folder.close();
    this.cover?.dispose();
    for (const geometry of this.geometries) geometry.dispose();
    for (const material of this.materials) material.dispose();
    this.root.removeFromParent();
  }

  private get coverWidth(): number {
    return this.format.pageWidth + BOARD_OVERHANG;
  }

  private get coverDepth(): number {
    return this.format.pageDepth + BOARD_OVERHANG * 2;
  }

  /** Thickness of the closed book. */
  get thickness(): number {
    return BOARD_THICKNESS * 2 + PAGE_THICKNESS * (this.pageCount - 1);
  }

  private material(color: string, map?: Texture): MeshLambertMaterial {
    const material = new MeshLambertMaterial(map ? { color, map } : { color });
    this.materials.push(material);
    return material;
  }

  private build(): void {
    const { pageWidth, pageDepth } = this.format;
    const board = this.material(this.def.theme.board);
    const edges = this.material(PAPER);

    const makeLeaf = (width: number, depth: number, thickness: number, isBoard: boolean): Group => {
      const { front, back, edge } = pageGeometry(width, depth, thickness);
      this.geometries.push(front, back, edge);
      const leaf = new Group();
      const faces: [string, BufferGeometry, MeshLambertMaterial][] = [
        ['edge', edge, isBoard ? board : edges],
        ['front', front, isBoard ? board : this.printed],
        ['back', back, this.printed],
      ];
      for (const [name, geometry, material] of faces) {
        const mesh = new Mesh(geometry, material);
        mesh.name = name;
        mesh.receiveShadow = true;
        mesh.castShadow = name === 'edge';
        leaf.add(mesh);
      }
      this.root.add(leaf);
      return leaf;
    };

    for (let i = 0; i < this.pageCount; i += 1)
      this.pivots.push(
        i === 0
          ? makeLeaf(this.coverWidth, this.coverDepth, BOARD_THICKNESS, true)
          : makeLeaf(pageWidth, pageDepth, PAGE_THICKNESS, false),
      );

    // The back board, with the last right-hand page printed on it.
    const base = makeLeaf(this.coverWidth, this.coverDepth, BOARD_THICKNESS, true);
    base.position.y = BOARD_THICKNESS / 2;
    const last = pageGeometry(pageWidth, pageDepth, 0.004);
    this.geometries.push(last.front, last.back, last.edge);
    const lastPage = new Mesh(last.front, this.printed);
    lastPage.position.y = BOARD_THICKNESS / 2 + 0.004;
    lastPage.receiveShadow = true;
    base.add(lastPage);

    const spine = new BoxGeometry(0.05, this.thickness, this.coverDepth - 0.02);
    this.geometries.push(spine);
    const spineMesh = new Mesh(spine, board);
    spineMesh.name = 'spine';
    spineMesh.position.set(-0.025, this.thickness / 2, 0);
    spineMesh.castShadow = true;
    this.root.add(spineMesh);
  }

  /** Height of a leaf's hinge when it lies on the right-hand and left-hand piles. */
  private hingeHeights(leaf: number): { right: number; left: number } {
    const below = this.pageCount - 1 - leaf;
    const right =
      leaf === 0
        ? BOARD_THICKNESS * 1.5 + PAGE_THICKNESS * (this.pageCount - 1)
        : BOARD_THICKNESS + PAGE_THICKNESS * (below + 0.5);
    const left = leaf === 0 ? BOARD_THICKNESS / 2 : BOARD_THICKNESS + PAGE_THICKNESS * (leaf - 0.5);
    return { right, left };
  }

  private pose(): void {
    const { leaves } = this.leaves;
    leaves.forEach((leaf, i) => {
      const pivot = this.pivots[i];
      if (!pivot) return;
      const { right, left } = this.hingeHeights(i);
      pivot.rotation.z = leaf.angle;
      pivot.position.y = right + (left - right) * (leaf.angle / Math.PI);
    });

    const coverAngle = leaves[0]?.angle ?? 0;
    const spine = this.root.getObjectByName('spine');
    // The spine lies down flat under the gutter once the cover is open.
    if (spine) {
      const down = Math.min(1, coverAngle / (Math.PI / 2));
      spine.scale.y = 1 - down * 0.9;
      spine.position.y = (this.thickness * spine.scale.y) / 2;
    }

    for (const [number, spread] of this.spreads) {
      const leftAngle = leaves[number - 1]?.angle ?? 0;
      const rightAngle = leaves[number]?.angle ?? 0;
      const leftTop = (this.pivots[number - 1]?.position.y ?? 0) + PAGE_THICKNESS / 2;
      const rightTop = number < leaves.length ? (this.pivots[number]?.position.y ?? 0) + PAGE_THICKNESS / 2 : BOARD_THICKNESS + 0.006;
      spread.foldTo(leftAngle, rightAngle, Math.max(leftTop, rightTop) + 0.004);
    }
  }
}
