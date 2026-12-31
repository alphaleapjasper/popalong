import { CocoSkin, StillSkin, type Dyes } from './CocoSkin';
import { SKIN_FILE, tintFile, type Fitting } from './cocoLayout';
import type { Painter } from './CutOut';
import type { Dress } from './PhotoPage';
import { picture } from './picture';
import { PHOTO, type Take } from './seaLayout';
import { table } from './Table';
import { Wardrobe } from './Wardrobe';

/** Coco takes the colour of whoever was touched last, in the photograph and in every film. */
export class CocoDress implements Dress {
  readonly pictures: readonly HTMLImageElement[];
  private readonly dyes: Dyes;
  private readonly still: StillSkin;
  private isPainted = false;

  constructor(private readonly fitting: Fitting, plate: HTMLImageElement, file: (part: string) => string) {
    const skin = picture('', file(SKIN_FILE), true);
    const colours = [...new Set(Object.values(fitting.colours))];
    const tints = Object.fromEntries(colours.map((colour) => [colour, picture('', file(tintFile(colour)))]));
    this.dyes = { wardrobe: new Wardrobe(), plate, skin, tints, body: fitting.body };
    this.pictures = [skin, ...Object.values(tints)];
    this.still = new StillSkin(this.dyes, fitting.box);
    const [l, t, r, b] = fitting.box;
    this.still.canvas.className = 'photo-skin';
    Object.assign(this.still.canvas.style, {
      left: `${(l / PHOTO.width) * 100}%`, top: `${(t / PHOTO.height) * 100}%`,
      width: `${((r - l) / PHOTO.width) * 100}%`, height: `${((b - t) / PHOTO.height) * 100}%`,
    });
  }

  get canvas(): HTMLCanvasElement {
    return this.still.canvas;
  }

  painterOf = ({ box, far }: Take, video: HTMLVideoElement): Painter | undefined =>
    far === undefined ? undefined : new CocoSkin(video, this.dyes, box, far, this.still);

  wear(id: string, atOnce: boolean): void {
    const colour = this.fitting.colours[id];
    if (colour) this.dyes.wardrobe.wear(colour, atOnce);
  }

  update(dt: number): void {
    if (!this.dyes.wardrobe.update(dt) && this.isPainted) return;
    this.isPainted = this.still.paint();
  }

  print(paper: CanvasRenderingContext2D, left: number, top: number, scale: number): void {
    const [l, t, r, b] = this.fitting.box;
    if (this.isPainted) paper.drawImage(this.still.canvas, left + l * scale, top + t * scale, (r - l) * scale, (b - t) * scale);
  }

  /** The next reader finds Coco in no colour in particular. */
  reset(): void {
    this.dyes.wardrobe.wear(null, true);
    this.isPainted = false;
  }

  /** Photographs are large, and the graphics chip of a phone is not. */
  dispose(): void {
    table().clear([this.dyes.plate, ...this.pictures]);
  }
}
