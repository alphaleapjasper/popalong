import type { Box } from './seaLayout';

const VERTEX = `
attribute vec2 corner;
varying vec2 at;
void main() {
  at = vec2(corner.x * 0.5 + 0.5, 0.5 - corner.y * 0.5);
  gl_Position = vec4(corner, 0.0, 1.0);
}`;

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

interface Sheet {
  readonly gl: WebGLRenderingContext;
  readonly hem: WebGLUniformLocation | null;
}

function shader(gl: WebGLRenderingContext, kind: number, source: string): WebGLShader | null {
  const made = gl.createShader(kind);
  if (!made) return null;
  gl.shaderSource(made, source);
  gl.compileShader(made);
  return made;
}

function prepare(canvas: HTMLCanvasElement): Sheet | null {
  const gl = canvas.getContext('webgl', { antialias: false, depth: false, premultipliedAlpha: true });
  if (!gl) return null;
  const program = gl.createProgram();
  const [vertex, fragment] = [shader(gl, gl.VERTEX_SHADER, VERTEX), shader(gl, gl.FRAGMENT_SHADER, FRAGMENT)];
  if (!program || !vertex || !fragment) return null;
  gl.attachShader(program, vertex);
  gl.attachShader(program, fragment);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, 'corner');
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [side, how] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]] as const) {
    gl.texParameteri(gl.TEXTURE_2D, side, how);
  }
  return { gl, hem: gl.getUniformLocation(program, 'hem') };
}

/**
 * Everybody is cut out on the same table, one after the other. A phone only lets a page use the graphics chip about eight times at once,
 * and takes it away from whoever has had it longest, which is the book itself.
 */
class Table {
  private readonly canvas = document.createElement('canvas');
  private sheet?: Sheet | null;

  constructor() {
    // A chip can be taken away, for example while the computer sleeps. Until it is back, everybody keeps the picture they have.
    this.canvas.addEventListener('webglcontextlost', (event) => event.preventDefault());
    this.canvas.addEventListener('webglcontextrestored', () => { this.sheet = undefined; });
  }

  /** Whether there is a chip to cut with. */
  cut(video: HTMLVideoElement, paper: CanvasRenderingContext2D): boolean {
    this.sheet ??= this.sheet === null ? null : prepare(this.canvas);
    if (!this.sheet) return false;
    const { gl, hem } = this.sheet;
    if (gl.isContextLost()) return true;
    const { width, height } = paper.canvas;
    if (this.canvas.width < width) this.canvas.width = width;
    if (this.canvas.height < height) this.canvas.height = height;
    gl.viewport(0, 0, width, height);
    gl.uniform1f(hem, 0.5 / height);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, video);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    paper.clearRect(0, 0, width, height);
    paper.drawImage(this.canvas, 0, this.canvas.height - height, width, height, 0, 0, width, height);
    return true;
  }
}

let table: Table | undefined;

/**
 * Somebody who is cut out of their film, so that whatever moves behind them goes on moving. No video that every browser plays can be
 * see-through, so the film is twice as high: the picture is in the upper half, and the outline, white on black, in the lower one.
 */
export class CutOut {
  readonly canvas = document.createElement('canvas');
  private readonly paper: CanvasRenderingContext2D | null;

  constructor(private readonly video: HTMLVideoElement, [l, t, r, b]: Box) {
    Object.assign(this.canvas, { width: r - l, height: b - t });
    this.paper = this.canvas.getContext('2d');
  }

  /** Shows the picture that the film is at. */
  paint(): void {
    const { paper, video } = this;
    if (!paper || video.readyState < 2) return;
    table ??= new Table();
    if (table.cut(video, paper)) return;
    // Without a graphics chip nobody is cut out. The film just melts into the photograph on every side, as all the others do.
    paper.drawImage(video, 0, 0, video.videoWidth, video.videoHeight / 2, 0, 0, this.canvas.width, this.canvas.height);
  }
}
