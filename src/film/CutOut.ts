import type { Box } from './seaLayout';
import { table } from './Table';

/** Somebody whose film is not shown as it is, but painted on a canvas first. */
export interface Painter {
  readonly canvas: HTMLCanvasElement;
  /** Shows the picture that the film is at. */
  paint(): void;
}

/** The picture never borrows from the outline below it, not even half a pixel. Films blur colours a little further than that, so only the brightness of the outline counts. */
const FRAGMENT = `
precision highp float;
varying vec2 at;
uniform sampler2D film;
uniform float hem;
void main() {
  float y = clamp(at.y, hem, 1.0 - hem) * 0.5;
  float outline = dot(texture2D(film, vec2(at.x, y + 0.5)).rgb, vec3(0.2126, 0.7152, 0.0722));
  float solid = clamp((outline - 0.02) * 1.04, 0.0, 1.0);
  gl_FragColor = vec4(texture2D(film, vec2(at.x, y)).rgb * solid, solid);
}`;

/**
 * Somebody who is cut out of their film, so that whatever moves behind them goes on moving. No video that every browser plays can be
 * see-through, so the film is twice as high: the picture is in the upper half, and the outline, white on black, in the lower one.
 */
export class CutOut implements Painter {
  readonly canvas = document.createElement('canvas');
  private readonly paper: CanvasRenderingContext2D | null;

  constructor(private readonly video: HTMLVideoElement, [l, t, r, b]: Box) {
    Object.assign(this.canvas, { width: r - l, height: b - t });
    this.paper = this.canvas.getContext('2d');
  }

  paint(): void {
    const { paper, video } = this;
    if (!paper || video.readyState < 2) return;
    if (table().paint(paper, { fragment: FRAGMENT, film: video, numbers: { hem: 0.5 / this.canvas.height } })) return;
    // Without a graphics chip nobody is cut out. The film just melts into the photograph on every side, as all the others do.
    paper.drawImage(video, 0, 0, video.videoWidth, video.videoHeight / 2, 0, 0, this.canvas.width, this.canvas.height);
  }
}
