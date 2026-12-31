import type { ColourName } from '../data/types';
import type { Painter } from './CutOut';
import { dye, wayOf, type Body } from './dye';
import { PHOTO, type Box } from './seaLayout';
import { table } from './Table';
import type { Coat, Wardrobe } from './Wardrobe';

/** Everything that is needed to put a colour on Coco. */
export interface Dyes {
  readonly wardrobe: Wardrobe;
  /** The page with Coco in no colour in particular. */
  readonly plate: HTMLImageElement;
  /** White where Coco's skin is on it, and black everywhere else. */
  readonly skin: HTMLImageElement;
  /** How much of each colour of light a real coat gives back, for the whole page. */
  readonly tints: Readonly<Partial<Record<ColourName, HTMLImageElement>>>;
  readonly body: Body;
}

/**
 * What both programs share. A coat is multiplied onto the skin as real light, so every scale keeps its own shine. The colour comes from
 * the nose, dark scales a little earlier than light ones, and glows for a moment where it arrives.
 */
const DYE = `
precision highp float;
varying vec2 at;
uniform sampler2D was;
uniform sampler2D will;
uniform float front;
uniform vec2 body;
uniform vec4 box;
vec3 light(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
vec3 shown(vec3 c) { c = clamp(c, 0.0, 1.0); return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
vec3 dyed(vec3 seen, float skin, vec2 home) {
  vec3 v = light(seen);
  vec3 a = texture2D(was, home).rgb;
  vec3 b = texture2D(will, home).rgb;
  float way = (body.x - home.x) / (body.x - body.y) + (dot(v, vec3(0.33)) - 0.25) * 0.12 + 0.025 * sin(home.y * 40.0 + home.x * 23.0);
  float turned = smoothstep(0.0, 0.16, front * 1.34 - 0.04 - way);
  vec3 tint = mix(a * a, b * b, turned) * 4.0;
  return shown(v * mix(vec3(1.0), tint, skin) * (1.0 + 1.4 * turned * (1.0 - turned) * skin));
}`;

const STILL = `${DYE}
uniform sampler2D plate;
uniform sampler2D skin;
void main() {
  vec2 home = mix(box.xy, box.zw, at);
  float solid = texture2D(skin, home).r;
  gl_FragColor = vec4(dyed(texture2D(plate, home).rgb, solid, home), 1.0) * solid;
}`;

/**
 * Below the picture is where each place belongs on the resting skin. Brightest is skin, and its two colours say how far it has moved.
 * Less bright is what is not skin but has to be seen, such as the garden where Coco has just been. All else is left out, because
 * whatever is behind Coco has a film of its own.
 */
const MOVING = `${DYE}
uniform sampler2D film;
uniform float hem;
uniform float far;
void main() {
  float y = clamp(at.y, hem, 1.0 - hem) * 0.5;
  vec3 low = texture2D(film, vec2(at.x, y + 0.5)).rgb;
  float bright = dot(low, vec3(0.2126, 0.7152, 0.0722));
  float skin = clamp((bright - 0.50) / 0.13, 0.0, 1.0);
  float solid = clamp((bright - 0.36) / 0.07, 0.0, 1.0);
  vec2 moved = vec2((low.b - bright) / 1.8556, (low.r - bright) / 1.5748) / 0.18 * far / vec2(${PHOTO.width}.0, ${PHOTO.height}.0);
  gl_FragColor = vec4(dyed(texture2D(film, vec2(at.x, y)).rgb, skin, mix(box.xy, box.zw, at) + moved), 1.0) * solid;
}`;

const sharesOf = ([l, t, r, b]: Box): number[] => [l / PHOTO.width, t / PHOTO.height, r / PHOTO.width, b / PHOTO.height];

/** A tint that changes nothing. */
let own: HTMLCanvasElement | undefined;
function ownTint(): HTMLCanvasElement {
  if (own) return own;
  own = Object.assign(document.createElement('canvas'), { width: 1, height: 1 });
  const paper = own.getContext('2d');
  if (paper) {
    paper.fillStyle = '#808080';
    paper.fillRect(0, 0, 1, 1);
  }
  return own;
}

const isHere = (image: HTMLImageElement | undefined): image is HTMLImageElement => !!image?.complete && image.naturalWidth > 0;
const tintOf = ({ tints }: Dyes, coat: Coat): HTMLImageElement | HTMLCanvasElement => {
  const tint = coat ? tints[coat] : undefined;
  return isHere(tint) ? tint : ownTint();
};
const wornBy = (dyes: Dyes) => ({
  pictures: { was: tintOf(dyes, dyes.wardrobe.was), will: tintOf(dyes, dyes.wardrobe.will) },
  numbers: { front: dyes.wardrobe.front, body: [dyes.body.nose / PHOTO.width, dyes.body.tail / PHOTO.width] },
});

/** Coco cut out of the photograph, in whatever colour. It is seen until the films are there, and always if nothing may move. */
export class StillSkin {
  readonly canvas = document.createElement('canvas');
  private readonly paper: CanvasRenderingContext2D | null;
  private readonly dyed = new Map<Coat, HTMLCanvasElement>();

  constructor(private readonly dyes: Dyes, readonly box: Box) {
    Object.assign(this.canvas, { width: box[2] - box[0], height: box[3] - box[1] });
    this.paper = this.canvas.getContext('2d');
  }

  /** False as long as the photographs or the graphics chip are not there. */
  paint(): boolean {
    const { paper, dyes, box } = this;
    if (!paper || !isHere(dyes.plate) || !isHere(dyes.skin) || table().isAway) return false;
    const { pictures, numbers } = wornBy(dyes);
    const work = { fragment: STILL, pictures: { ...pictures, plate: dyes.plate, skin: dyes.skin }, numbers: { ...numbers, box: sharesOf(box) } };
    if (!table().paint(paper, work)) this.paintByHand(paper);
    return true;
  }

  /** Without a graphics chip every colour is worked out once, and then uncovered from the nose to the tail. */
  private paintByHand(paper: CanvasRenderingContext2D): void {
    const { wardrobe: { was, will, front }, body } = this.dyes;
    const { width, height } = this.canvas;
    paper.clearRect(0, 0, width, height);
    paper.drawImage(this.inColour(was), 0, 0);
    if (front <= 0) return;
    const step = Math.sign(wayOf(body.nose + 1, body)) || 1;
    const edge = body.nose - (body.nose - body.tail) * front - this.box[0];
    paper.save();
    paper.beginPath();
    // Everything on the side of the nose has changed already.
    if (front >= 1) paper.rect(0, 0, width, height);
    else if (step > 0) paper.rect(0, 0, edge, height);
    else paper.rect(edge, 0, width - edge, height);
    paper.clip();
    paper.clearRect(0, 0, width, height);
    paper.drawImage(this.inColour(will), 0, 0);
    paper.restore();
  }

  private inColour(coat: Coat): HTMLCanvasElement {
    const known = this.dyed.get(coat);
    if (known) return known;
    const { plate, skin } = this.dyes;
    const points = (image: HTMLImageElement | HTMLCanvasElement): ImageData => this.cropped(image).getContext('2d')!.getImageData(0, 0, this.canvas.width, this.canvas.height);
    const made = this.cropped(plate);
    const paper = made.getContext('2d')!;
    const seen = points(plate);
    paper.putImageData(new ImageData(dye(seen.data, points(skin).data, coat ? points(tintOf(this.dyes, coat)).data : undefined), seen.width, seen.height), 0, 0);
    if (!coat || isHere(this.dyes.tints[coat])) this.dyed.set(coat, made);
    return made;
  }

  /** The part of a picture of the whole page that Coco is in. */
  private cropped(image: HTMLImageElement | HTMLCanvasElement): HTMLCanvasElement {
    const { width, height } = this.canvas;
    const made = Object.assign(document.createElement('canvas'), { width, height });
    const [l, t] = this.box;
    made.getContext('2d')?.drawImage(image, -l, -t, PHOTO.width, PHOTO.height);
    return made;
  }
}

/** Coco in a film. The colour stays on the very scales it was put on, however they move. */
export class CocoSkin implements Painter {
  readonly canvas = document.createElement('canvas');
  private readonly paper: CanvasRenderingContext2D | null;

  /** `far` is how many pixels of the photograph the strongest colour below the picture stands for. */
  constructor(private readonly video: HTMLVideoElement, private readonly dyes: Dyes, private readonly box: Box, private readonly far: number, private readonly still: StillSkin) {
    Object.assign(this.canvas, { width: box[2] - box[0], height: box[3] - box[1] });
    this.paper = this.canvas.getContext('2d');
  }

  paint(): void {
    const { paper, video, dyes, box, far, still } = this;
    if (!paper || video.readyState < 2) return;
    const { pictures, numbers } = wornBy(dyes);
    if (table().paint(paper, { fragment: MOVING, film: video, pictures, numbers: { ...numbers, box: sharesOf(box), far, hem: 0.5 / this.canvas.height } })) return;
    // Without a graphics chip Coco stays as in the photograph, but in the right colour. That is what the book is about.
    paper.clearRect(0, 0, this.canvas.width, this.canvas.height);
    paper.drawImage(still.canvas, still.box[0] - box[0], still.box[1] - box[1]);
  }
}
