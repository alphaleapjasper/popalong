import { CanvasTexture, Color, CylinderGeometry, Group, Mesh, MeshPhysicalMaterial, SRGBColorSpace, type BufferGeometry, type Material, type Texture } from 'three';
import { pageBend, pageTwist } from '../core/fold';
import { bookFormat, type BookFormat } from '../core/layout';
import { createLeaves, dragLeaf, goTo, isSettled, openness, releaseLeaf, stepLeaves, type LeavesState, type TurnDirection } from '../core/leaves';
import { ease } from '../core/spring';
import type { BookDef } from '../data/types';
import type { ArtFolder, ArtLoader } from './art';
import { flatPage, madeOf, toyMaterial, type Curl, type Finish } from './matter';
import { plainCover } from './cover';
import { UNGRADE } from './grade';
import { boardGeometry, pageGeometry, pageMaterial, pageShadow, showWholePicture } from './paper';
import { World } from './World';

export const PAGE_THICKNESS = 0.042;
export const BOARD_THICKNESS = 0.13;
const BOARD_OVERHANG = 0.1;
/** Width over height of the cover pictures. */
export const COVER_ASPECT = 0.84;
const TALL_COVER_ASPECT = 840 / 1416;

/** Dyed bookbinder's cloth: the colour of the book, but not as loud as paint. */
function bookCloth(board: string): Finish {
  const hsl = { h: 0, s: 0, l: 0 };
  const colour = new Color(board);
  colour.getHSL(hsl);
  return { colour: `#${colour.setHSL(hsl.h, hsl.s * 0.66, hsl.l * 0.6).getHexString()}`, surface: 'cloth', rough: 0.86, fuzz: 0.08 };
}

interface Leaf {
  readonly pivot: Group;
  readonly curl: Curl;
  /** Angle at the last frame, to see how fast it is moving. */
  was: number;
  /** Which way it is going: 1 towards the left, -1 back again. */
  way: number;
}

/** A complete pop-up book. Its origin is the gutter, at table height. */
export class Book {
  readonly root = new Group();
  readonly def: BookDef;
  readonly format: BookFormat;
  leaves: LeavesState;

  private readonly art: ArtLoader;
  private readonly folder: ArtFolder;
  private readonly detail: number;
  private readonly pivots: Leaf[] = [];
  private readonly spreads = new Map<number, World>();
  private readonly loading = new Map<number, Promise<void>>();
  private readonly geometries: BufferGeometry[] = [];
  private readonly materials: Material[] = [];
  private spine: Mesh | null = null;
  /** Paper that cannot be seen while the book is shut. */
  private readonly inside: Mesh[] = [];
  private readonly prints = new Map<number, () => void>();
  private plain: Texture | null = null;
  private pixels = 800;
  /** Goes up each time the book is put away, so late downloads know they are too late. */
  private outing = 0;
  /** Where along its edge the page was last taken hold of: 1 at the reader's corner, -1 at the far one. */
  grab = 0.85;
  private gone = false;
  /** How brightly the cover is lit. It is dimmer down where the evening is. */
  private readonly lit = { value: 1 };

  constructor(def: BookDef, aspect: number, art: ArtLoader, detail = 1) {
    this.def = def;
    this.art = art;
    this.detail = detail;
    this.folder = art.folder();
    this.format = bookFormat(aspect);
    this.leaves = createLeaves(def.spreads.length);
    this.build();
    this.pose();
  }

  /** Tells the cover how light it is where the book stands. */
  set daylight(share: number) {
    this.lit.value = share;
  }

  /** Narrow books have a cover of their own, with nobody cut off at the sides. */
  get coverName(): string {
    return this.format.name === 'tall' ? `${this.def.cover}-tall` : this.def.cover;
  }

  /** Puts the picture on the cover. The rest of the book loads when it is opened. */
  async prepareCover(): Promise<void> {
    let picture: Texture;
    try {
      picture = await this.folder.cover(this.coverName);
    } catch {
      // A plain cover with a title is still a book.
      picture = this.plain = await plainCover(this.def);
    }
    if (this.gone) return void this.plain?.dispose();
    const [width, depth] = [this.format.pageWidth + BOARD_OVERHANG - 0.05, this.format.pageDepth + BOARD_OVERHANG * 2 - 0.09];
    const { front, back, edge } = pageGeometry(width, depth, 0.006, 0.17);
    back.dispose();
    edge.dispose();
    showWholePicture(front, width, depth, this.format.name === 'tall' && !this.plain ? TALL_COVER_ASPECT : COVER_ASPECT);
    this.geometries.push(front);
    // The picture has its own light in it already, so it shines by itself. The room only adds the gloss of a laminated board book.
    const paint = new MeshPhysicalMaterial({ map: picture, color: '#0c0c0c', roughness: 1, specularIntensity: 0, clearcoat: 0.2, clearcoatRoughness: 0.2, envMapIntensity: 0.12 });
    paint.onBeforeCompile = (shader) => {
      shader.uniforms.uLit = this.lit;
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\nuniform float uLit;\n${UNGRADE}`)
        .replace('#include <emissivemap_fragment>', '// A cover is all fine detail, so it leans towards the sharper copy.\ntotalEmissiveRadiance += min(ungraded(texture2D(map, vMapUv, -0.7).rgb), vec3(1.5)) * uLit;');
    };
    paint.customProgramCacheKey = () => 'cover';
    this.materials.push(paint);
    const face = new Mesh(front, paint);
    face.position.set(0.012, BOARD_THICKNESS / 2, 0);
    face.receiveShadow = true;
    this.pivots[0]?.pivot.add(face);
  }

  /** Makes sure a spread is ready to pop up. Safe to call as often as you like. */
  prepareSpread(number: number): Promise<void> {
    const def = this.def.spreads[number - 1];
    if (!def) return Promise.resolve();
    const started = this.loading.get(number);
    if (started) return started;
    const { outing } = this;
    // It joins the book while it is still being made, so that the graphics chip can get used to it.
    const work = World.create(def, this.format, this.art, this.detail, (root) => this.root.add(root), () => outing === this.outing).then((spread) => {
      if (outing !== this.outing || this.loading.get(number) !== work) {
        spread.dispose();
        return;
      }
      spread.setScale(this.pixels);
      this.spreads.set(number, spread);
      this.pose();
    });
    // Forget a failure, so that trying again really does try again.
    work.catch(() => {
      if (this.loading.get(number) === work) this.loading.delete(number);
    });
    this.loading.set(number, work);
    return work;
  }

  /** One texture across two sheets. The left sheet opens away from the spine,
   * so its U coordinates run in the opposite direction to the right sheet's. */
  print(number: number, paint: (paper: CanvasRenderingContext2D) => void): void {
    if (this.gone || this.prints.has(number)) return;
    const { pageWidth, pageDepth } = this.format;
    const paper = document.createElement('canvas');
    paper.width = 1280;
    paper.height = Math.round(paper.width * pageDepth / (2 * pageWidth));
    const pen = paper.getContext('2d');
    if (!pen) return;
    paint(pen);
    const right = new CanvasTexture(paper);
    right.colorSpace = SRGBColorSpace;
    right.anisotropy = 4;
    const left = right.clone();
    const lay = (): (() => void)[] => [left, right].map((texture, i) => {
      texture.repeat.x = i === 0 ? -0.5 : 0.5;
      texture.offset.x = 0.5;
      const index = number - 1;
      const sheet = this.inside[index * 2 + i]!;
      const plain = sheet.material;
      const picture = pageMaterial(this.pivots[index + i]?.curl ?? flatPage(pageWidth), texture);
      sheet.material = picture;
      return () => {
        sheet.material = plain;
        picture.dispose();
      };
    });
    let lift: (() => void)[] = [];
    const restore = (): void => {
      for (const undo of lift) undo();
      left.dispose();
      right.dispose();
    };
    this.prints.set(number, restore);
    const show = (): void => {
      // Somebody may have leafed on, or put the book away, before it was its turn.
      if (this.prints.get(number) === restore) lift = lay();
    };
    // If it cannot be handed over beforehand, drawing the page does it.
    this.art.handOver(right).then(show, show);
  }

  /** Lets go of pages that are too far away to be turned to next. */
  forgetFarFrom(page: number): void {
    for (const [number, restore] of this.prints) {
      if (Math.abs(number - page) <= 1) continue;
      restore();
      this.prints.delete(number);
    }
    for (const [number, spread] of this.spreads) {
      if (Math.abs(number - page) <= 1) continue;
      spread.dispose();
      this.spreads.delete(number);
      this.loading.delete(number);
    }
  }

  get loadedSpreads(): number {
    return this.root.children.filter((child) => child.name === 'spread').length;
  }

  spread(number: number): World | undefined {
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
    this.grab = 0.85;
    this.leaves = goTo(this.leaves, spread);
  }

  drag(direction: TurnDirection, progress: number): void {
    this.leaves = dragLeaf(this.leaves, direction, progress);
  }

  release(speed: number): void {
    this.leaves = releaseLeaf(this.leaves, speed);
  }

  /** `pixels` is how tall something one unit high would look from one unit away. */
  setScale(pixels: number): void {
    this.pixels = pixels;
    for (const spread of this.spreads.values()) spread.setScale(pixels);
  }

  update(dt: number, time: number, stillness: number): void {
    const moving = !this.settled || this.pivots.some(({ curl }) => Math.abs(curl.bend.value) + Math.abs(curl.twist.value) > 0.001);
    if (moving) {
      this.leaves = stepLeaves(this.leaves, dt);
      this.curl(dt);
      this.pose();
    }
    for (const spread of this.spreads.values()) spread.update(dt, time, stillness);
  }

  /** Paper lags behind the hand that turns it. */
  private curl(dt: number): void {
    this.leaves.leaves.forEach(({ angle }, i) => {
      const leaf = this.pivots[i];
      if (!leaf || i === 0) return; // The cover is a stiff board.
      const speed = dt > 0 ? (angle - leaf.was) / dt : 0;
      leaf.was = angle;
      const bend = ease(leaf.curl.bend.value, pageBend(angle, speed), 14, dt);
      leaf.curl.bend.value = Math.abs(bend) < 0.0005 ? 0 : bend;
      if (Math.abs(speed) > 0.15) leaf.way = Math.sign(speed);
      const twist = ease(leaf.curl.twist.value, pageTwist(angle, leaf.way * 1.5, this.grab), 7, dt);
      leaf.curl.twist.value = Math.abs(twist) < 0.0005 ? 0 : twist;
    });
  }

  /** Puts the pop-ups away but keeps the cover for the shelf. */
  putAway(): void {
    this.outing += 1;
    for (const restore of this.prints.values()) restore();
    this.prints.clear();
    for (const spread of this.spreads.values()) spread.dispose();
    this.spreads.clear();
    this.loading.clear();
    this.leaves = createLeaves(this.pageCount);
    for (const leaf of this.pivots) {
      leaf.curl.bend.value = 0;
      leaf.curl.twist.value = 0;
      leaf.was = 0;
    }
    this.pose();
  }

  dispose(): void {
    this.gone = true;
    this.putAway();
    this.folder.close();
    this.plain?.dispose();
    for (const geometry of this.geometries) geometry.dispose();
    for (const material of this.materials) material.dispose();
    this.root.removeFromParent();
  }

  /** Thickness of the closed book. */
  get thickness(): number {
    return BOARD_THICKNESS * 2 + PAGE_THICKNESS * (this.pageCount - 1);
  }

  private keep<G extends BufferGeometry>(geometry: G): G {
    this.geometries.push(geometry);
    return geometry;
  }

  private paint<M extends Material>(material: M): M {
    this.materials.push(material);
    return material;
  }

  private build(): void {
    const { pageWidth, pageDepth } = this.format;
    const coverDepth = pageDepth + BOARD_OVERHANG * 2;
    const cloth = this.paint(toyMaterial());
    const binding = bookCloth(this.def.theme.board);
    const board = this.keep(madeOf(boardGeometry(pageWidth + BOARD_OVERHANG, coverDepth, BOARD_THICKNESS), binding));
    const sheet = pageGeometry(pageWidth, pageDepth, PAGE_THICKNESS);
    const lining = pageGeometry(pageWidth, pageDepth, 0.008);
    for (const geometry of [...Object.values(sheet), ...Object.values(lining)]) this.keep(geometry);

    const add = (into: Group, geometry: BufferGeometry, material: Material, shadow: Material | null, y = 0): Mesh => {
      const mesh = new Mesh(geometry, material);
      mesh.position.y = y;
      mesh.receiveShadow = true;
      mesh.castShadow = shadow !== null;
      if (shadow) mesh.customDepthMaterial = shadow as Mesh['customDepthMaterial'];
      into.add(mesh);
      return mesh;
    };

    for (let i = 0; i < this.pageCount; i += 1) {
      const pivot = new Group();
      const curl = flatPage(pageWidth);
      const [paper, edging] = [this.paint(pageMaterial(curl)), this.paint(pageMaterial(curl, undefined, true))];
      if (i === 0) {
        add(pivot, board, cloth, null).castShadow = true;
        this.inside.push(add(pivot, lining.back, paper, null, -BOARD_THICKNESS / 2 - 0.001));
      } else {
        const shadow = this.paint(pageShadow(curl));
        this.inside.push(add(pivot, sheet.front, paper, shadow), add(pivot, sheet.back, paper, null));
        add(pivot, sheet.edge, edging, shadow);
      }
      this.pivots.push({ pivot, curl, was: 0, way: 1 });
      this.root.add(pivot);
    }

    // The back board, with the last right-hand page printed on it.
    const base = new Group();
    base.position.y = BOARD_THICKNESS / 2;
    add(base, board, cloth, null).castShadow = true;
    this.inside.push(add(base, lining.front, this.paint(pageMaterial(flatPage(pageWidth))), null, BOARD_THICKNESS / 2 + 0.001));
    this.root.add(base);

    // A rounded cloth spine.
    const spine = this.keep(new CylinderGeometry(this.thickness / 2, this.thickness / 2, coverDepth - 0.03, 20, 1, false, Math.PI, Math.PI));
    spine.rotateX(Math.PI / 2);
    madeOf(spine, binding);
    this.spine = new Mesh(spine, cloth);
    this.spine.position.set(0.004, this.thickness / 2, 0);
    this.spine.castShadow = true;
    this.root.add(this.spine);
  }

  /** Height of a leaf's hinge when it lies on the right-hand and left-hand piles. */
  private hingeHeights(leaf: number): { right: number; left: number } {
    const below = this.pageCount - 1 - leaf;
    const right = leaf === 0 ? BOARD_THICKNESS * 1.5 + PAGE_THICKNESS * (this.pageCount - 1) : BOARD_THICKNESS + PAGE_THICKNESS * (below + 0.5);
    const left = leaf === 0 ? BOARD_THICKNESS / 2 : BOARD_THICKNESS + PAGE_THICKNESS * (leaf - 0.5);
    return { right, left };
  }

  private pose(): void {
    const { leaves } = this.leaves;
    leaves.forEach((leaf, i) => {
      const pivot = this.pivots[i]?.pivot;
      if (!pivot) return;
      const { right, left } = this.hingeHeights(i);
      pivot.rotation.z = leaf.angle;
      pivot.position.y = right + (left - right) * (leaf.angle / Math.PI);
    });

    const isShut = (leaves[0]?.angle ?? 0) < 0.001;
    for (const paper of this.inside) paper.visible = !isShut;

    // The spine lies down flat under the gutter once the cover is open.
    if (this.spine) {
      const down = Math.min(1, (leaves[0]?.angle ?? 0) / (Math.PI / 2));
      this.spine.scale.set(1 - down * 0.7, 1 - down * 0.82, 1);
      this.spine.position.y = (this.thickness * this.spine.scale.y) / 2;
    }

    for (const [number, spread] of this.spreads) {
      const leftAngle = leaves[number - 1]?.angle ?? 0;
      const rightAngle = leaves[number]?.angle ?? 0;
      const leftTop = number === 1 ? BOARD_THICKNESS + 0.006 : (this.pivots[number - 1]?.pivot.position.y ?? 0) + PAGE_THICKNESS / 2;
      const rightTop = number < leaves.length ? (this.pivots[number]?.pivot.position.y ?? 0) + PAGE_THICKNESS / 2 : BOARD_THICKNESS + 0.006;
      const flat = { bend: 0, twist: 0 };
      const shape = (leaf: number): typeof flat => ({ bend: this.pivots[leaf]?.curl.bend.value ?? 0, twist: this.pivots[leaf]?.curl.twist.value ?? 0 });
      spread.foldTo(leftAngle, rightAngle, Math.max(leftTop, rightTop) + 0.004, number > 1 ? shape(number - 1) : flat, number < leaves.length ? shape(number) : flat);
    }
  }
}
