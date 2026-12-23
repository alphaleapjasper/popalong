import {
  BoxGeometry,
  Color,
  ExtrudeGeometry,
  Group,
  Mesh,
  MeshLambertMaterial,
  PlaneGeometry,
  Shape,
  type BufferGeometry,
  type Material,
  type Texture,
} from 'three';
import type { Bookcase, Screen } from '../core/bookcase';
import { backdropArt, type Backdrop, type Dressing } from '../data/bookcase';
import { spriteInfo, WALLPAPER, type ArtFolder } from './art';
import { cutoutFront } from './paper';
import type { Ruler } from './ruler';

const MORNING = new Color('#8fd3ea');
const MIDNIGHT = new Color('#2b2958');
/** The wavy top edge of a painting is only wanted on the first shelf. */
const BELOW_THE_WAVES = 0.82;
/** The wall is a little further away than the books, so it has to be a little wider than the screen. */
const SPARE = 1.12;
const SKY_TILE = 5;

/** A slice of the page that can be hidden while it is off the screen. */
export interface Band {
  readonly group: Group;
  readonly top: number;
  readonly bottom: number;
}

/** A picture still to be put up, and the part of the page it belongs to. */
export interface Chore {
  readonly top: number;
  readonly bottom: number;
  /** The bookcase looks unfinished without it. */
  readonly essential: boolean;
  readonly run: () => Promise<void>;
}

/** Everything on the bookcase that is not a book: sky, scenery, ledges and floor. */
export class Wall {
  /** Stays in front of the reader, however far the bookcase has moved. */
  readonly sky: Mesh<PlaneGeometry, MeshLambertMaterial>;
  readonly bands: Band[] = [];
  /** The paintings, in case only some of them are needed straight away. */
  readonly chores: Chore[] = [];
  private readonly art: ArtFolder;
  private readonly ruler: Ruler;
  private readonly screen: Screen;
  private readonly geometries: BufferGeometry[] = [];
  private readonly materials: Material[] = [];
  private grain: Texture | null = null;
  private gone = false;

  constructor(art: ArtFolder, ruler: Ruler, screen: Screen) {
    this.art = art;
    this.ruler = ruler;
    this.screen = screen;
    const size = Math.max(screen.width, screen.height) * ruler.unit * 1.7;
    this.sky = new Mesh(new PlaneGeometry(size, size), new MeshLambertMaterial({ color: MORNING }));
    this.sky.position.z = -0.06;
    this.sky.receiveShadow = true;
    this.geometries.push(this.sky.geometry);
    this.materials.push(this.sky.material);
  }

  /** Puts up the shelves. The paintings are left as chores. */
  build(plan: Bookcase, dressing: Dressing): void {
    const { bookHeight, shelves } = plan;
    const trim = bookHeight * 0.16;
    this.chores.push({ top: -Infinity, bottom: Infinity, essential: true, run: () => this.paintSky() });
    shelves.forEach(({ top, ledge }, i) => {
      const band = this.addBand(i ? top - trim : -this.screen.height, ledge + trim);
      this.addLedge(band.group, ledge, bookHeight);
      const painting = dressing.backdrops[i];
      if (!painting) return;
      // Neighbouring paintings overlap behind the ledge between them, so no sky shows through.
      const [from, to] = [i ? top - trim : top * 0.42, ledge + trim * 0.25];
      this.hang(band.group, painting, plan.columns, from, to, i === 0, i);
    });
    const ground = this.addBand(plan.floor - trim, plan.height + this.screen.height);
    this.hang(ground.group, dressing.floor, plan.columns, plan.floor - trim, plan.height + this.screen.height * 0.04, false, shelves.length);
  }

  private addBand(top: number, bottom: number): Band {
    const band = { group: new Group(), top, bottom };
    this.bands.push(band);
    return band;
  }

  private async paintSky(): Promise<void> {
    try {
      const paper = (await this.art.load(WALLPAPER)).clone();
      if (this.gone) return;
      const tiles = this.sky.geometry.parameters.height / SKY_TILE;
      paper.repeat.set(tiles, tiles);
      this.grain = paper;
      this.sky.material.map = paper;
      this.sky.material.needsUpdate = true;
    } catch {
      // Without its paint the sky is simply plain blue.
    }
  }

  /** Fills the space between two heights with a painting, standing on the lower one. */
  private hang(into: Group, backdrop: Backdrop, columns: number, from: number, to: number, wavy: boolean, order: number): void {
    const name = backdropArt(backdrop.scene, columns);
    const { w, h } = spriteInfo(name);
    const { unit, y } = this.ruler;
    const width = this.screen.width * unit * SPARE;
    const highest = wavy ? 1 : BELOW_THE_WAVES;
    const wanted = (to - from) * unit;
    // As small as it can be while still covering the space.
    const full = Math.max(width, (wanted * w) / h / highest);
    const natural = (full * h) / w;
    const height = wavy ? Math.min(wanted, natural) : wanted;
    const lowest = wavy ? 1 - height / natural : Math.max(0, highest - height / natural) * 0.5;

    const geometry = new PlaneGeometry(width, height);
    const uv = geometry.getAttribute('uv');
    const share = width / full;
    for (let i = 0; i < uv.count; i += 1)
      uv.setXY(i, 0.5 + (uv.getX(i) - 0.5) * share, lowest + (uv.getY(i) * height) / natural);
    this.geometries.push(geometry);
    const run = async (): Promise<void> => {
      const map = await this.art.load(name).catch(() => null);
      if (!map || this.gone) return; // The sky shows through instead.
      const material = cutoutFront(map);
      material.color.setScalar(1 - backdrop.strength);
      material.emissive.set(backdrop.veil).multiplyScalar(backdrop.strength);
      const painting = new Mesh(geometry, material);
      painting.position.set(0, y(to) + height / 2, -0.004 * order);
      painting.receiveShadow = true;
      this.materials.push(material);
      into.add(painting);
    };
    this.chores.push({ top: from, bottom: to, essential: true, run });
  }

  /** A ledge with a scalloped paper trim. */
  private addLedge(into: Group, at: number, bookHeight: number): void {
    const { unit, y } = this.ruler;
    const width = this.screen.width * unit * 1.3;
    const [thick, deep, frill] = [0.046, 0.28, 0.078].map((share) => share * bookHeight * unit) as [number, number, number];
    const paper = new MeshLambertMaterial({ color: '#fff1d6' });
    const board = new BoxGeometry(width, thick, deep);
    const outline = new Shape();
    const step = width / Math.max(8, Math.round(width / (frill * 2)));
    outline.moveTo(-width / 2, 0);
    for (let x = -width / 2; x < width / 2 - step / 2; x += step)
      outline.bezierCurveTo(x, -frill * 1.3, x + step, -frill * 1.3, x + step, 0);
    outline.closePath();
    const edge = 0.04 * thick;
    const trim = new ExtrudeGeometry(outline, { depth: thick * 0.2, bevelEnabled: false });
    const boardMesh = new Mesh(board, paper);
    boardMesh.position.set(0, y(at) - thick / 2, deep / 2);
    const trimMesh = new Mesh(trim, paper);
    trimMesh.position.set(0, y(at) - thick + edge, deep - thick * 0.2);
    for (const mesh of [boardMesh, trimMesh]) {
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      into.add(mesh);
    }
    this.geometries.push(board, trim);
    this.materials.push(paper);
  }

  /** A thread from the top of something up to somewhere out of sight. */
  addThread(into: Group, from: number, length: number): void {
    const { unit } = this.ruler;
    const geometry = new PlaneGeometry(Math.max(1.6, this.screen.height / 500) * unit, length);
    const material = new MeshLambertMaterial({ color: '#fff8ea' });
    const thread = new Mesh(geometry, material);
    thread.position.set(0, from + length / 2, -0.01);
    into.add(thread);
    this.geometries.push(geometry);
    this.materials.push(material);
  }

  /** `day` runs from 0 in the morning to 1 at bedtime. `up` is how far the bookcase has moved. */
  show(day: number, up: number): void {
    const { material, geometry } = this.sky;
    // The grain averages a little under white, so lift the paint to land on the chosen colour.
    material.color.lerpColors(MORNING, MIDNIGHT, day).multiplyScalar(material.map ? 1.2 : 1);
    if (this.grain) this.grain.offset.y = (-up / geometry.parameters.height) * this.grain.repeat.y;
  }

  dispose(): void {
    this.gone = true;
    this.grain?.dispose();
    for (const geometry of this.geometries.splice(0)) geometry.dispose();
    for (const material of this.materials.splice(0)) material.dispose();
  }
}
