import { Group, Mesh, type MeshStandardMaterial } from 'three';
import { pull, still, type Spring } from '../core/spring';
import { factsOf } from '../data/toys';
import type { ArtFolder } from './art';
import type { Model } from './models';
import type { Ruler } from './ruler';

const LETTERS = 8;
const TILTS = [-0.1, 0.07, -0.05, 0.12, -0.08, 0.05, 0.1, -0.07];
/** Height of a capital, as a share of the font size. */
const CAPITAL = 0.7;

interface Letter {
  readonly root: Group;
  readonly home: { readonly x: number; readonly y: number; readonly tilt: number };
  /** Where it is on the page, in pixels. */
  readonly spot: { readonly x: number; readonly y: number; readonly reach: number };
  hop: Spring;
  spin: Spring;
  size: Spring;
  delay: number;
}

/** The name over the bookcase, in fat painted wooden letters that hop when they are tapped. */
export class Title {
  readonly root = new Group();
  private letters: Letter[] = [];
  private size = 1;

  private constructor(private readonly unit: number) {}

  /** `room` is the space for it at the top of the page, in pixels. */
  static async make(room: { readonly width: number; readonly middle: number; readonly height: number }, ruler: Ruler, art: ArtFolder, paint: MeshStandardMaterial): Promise<Title> {
    const models = await Promise.all(Array.from({ length: LETTERS }, (_, i) => art.model(`title-${i}`)));
    const title = new Title(ruler.unit);
    title.set(models, room, ruler, paint);
    return title;
  }

  private set(models: readonly Model[], room: { readonly width: number; readonly middle: number; readonly height: number }, ruler: Ruler, paint: MeshStandardMaterial): void {
    const advances = models.map(({ notes }) => Number((notes as unknown as Record<string, unknown>).advance ?? 0.5) + 0.045);
    const wide = advances.reduce((sum, a) => sum + a, 0);
    const pixels = Math.min(room.width / wide, room.height / 1.02);
    this.size = pixels * this.unit;
    let x = room.width / 2 - (pixels * wide) / 2;
    models.forEach((model, i) => {
      const advance = (advances[i] ?? 0.5) * pixels;
      const { low, high } = factsOf(`title-${i}`).a;
      const mesh = new Mesh(model.mesh.geometry, paint);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      // Each letter turns about its own middle.
      mesh.position.set(-(low[0] + high[0]) / 2, -CAPITAL / 2, 0);
      const root = new Group();
      root.add(mesh);
      const middle = x + advance / 2;
      const home = { x: ruler.x(middle), y: ruler.y(room.middle), tilt: TILTS[i % TILTS.length] ?? 0 };
      const letter: Letter = { root, home, spot: { x: middle, y: room.middle, reach: advance * 0.62 }, hop: still(0), spin: still(0), size: still(0), delay: 0.15 + i * 0.07 };
      this.letters.push(letter);
      this.root.add(root);
      x += advance;
    });
  }

  /** Makes a letter jump, if there is one at this point on the page. Says whether there was. */
  tap(x: number, y: number): boolean {
    const letter = this.letters.find(({ spot }) => Math.abs(x - spot.x) < spot.reach && Math.abs(y - spot.y) < spot.reach * 1.7);
    if (!letter) return false;
    letter.hop = { at: letter.hop.at, speed: 7 };
    letter.spin = { at: letter.spin.at, speed: letter.spin.speed + 14 };
    return true;
  }

  update(dt: number, time: number, calm: boolean): void {
    this.letters.forEach((letter, i) => {
      letter.delay -= dt;
      letter.size = letter.delay > 0 ? still(0) : pull(letter.size, 1, 12, calm ? 1 : 0.4, dt);
      letter.hop = pull(letter.hop, 0, 11, 0.4, dt);
      letter.spin = pull(letter.spin, 0, 7, 0.35, dt);
      const sway = calm ? 0 : Math.sin(time * 1.3 + i * 0.7);
      const { root, home } = letter;
      root.position.set(home.x, home.y + (Math.max(-0.12, letter.hop.at * 0.9) + sway * 0.022) * this.size, this.size * 0.25);
      root.rotation.set(-0.12 + sway * 0.03, letter.spin.at + Math.sin(time * 0.7 + i) * (calm ? 0 : 0.07) + 0.1, home.tilt + sway * 0.02);
      root.scale.setScalar(Math.max(0.0001, letter.size.at * this.size));
    });
  }
}
