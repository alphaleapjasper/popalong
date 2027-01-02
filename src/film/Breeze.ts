import type { Box } from './seaLayout';
import { PHOTO } from './seaLayout';
import { shader } from './Table';

/** A film that lies on the photograph, and how solid it is. Nothing may move at its edge, or the edge would be seen. */
export interface Cover {
  readonly box: Box;
  readonly solid: number;
}

/** So many at once. */
const COVERS = 8;
/** Seconds between two pictures. Grass is slow, and the films need the graphics chip more. */
const BEAT = 1 / 31;
/** The grass needs no more pixels than this across. */
const WIDTH = 1600;

/** The largest ones first, because they cover the others. */
const size = ({ box: [l, t, r, b] }: Cover): number => (r - l) * (b - t);
export const weightiest = (covers: readonly Cover[]): Cover[] => covers.filter(({ solid }) => solid > 0).sort((a, b) => size(b) - size(a)).slice(0, COVERS);

const VERTEX = 'attribute vec2 corner; varying vec2 at; void main() { at = vec2(corner.x, -corner.y) * 0.5 + 0.5; gl_Position = vec4(corner, 0.0, 1.0); }';

const FRAGMENT = `
precision highp float;
varying vec2 at;
uniform sampler2D plate, supple;
uniform float time;
uniform vec4 covers[${COVERS}];
uniform float solid[${COVERS}];

float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(dice(i), dice(i + vec2(1.0, 0.0)), f.x), mix(dice(i + vec2(0.0, 1.0)), dice(i + 1.0), f.x), f.y);
}

void main() {
  float free = texture2D(supple, at).r;
  for (int i = 0; i < ${COVERS}; i++) {
    vec2 out_ = max(covers[i].xy - at, at - covers[i].zw) * vec2(1.0, ${(PHOTO.height / PHOTO.width).toFixed(4)});
    // Still at the edge of a film, and only slowly free further away, or flowers there would be stretched.
    free *= 1.0 - solid[i] * (1.0 - smoothstep(0.0, 0.08, max(out_.x, out_.y)));
  }
  if (free < 0.004) { gl_FragColor = vec4(0.0); return; }
  // Wind comes in waves from the left. Plants next to each other go together: if each went its own way, every flower would grow and shrink as under a magnifying glass.
  float own = noise(at * vec2(5.0, 2.0)) * 6.2831;
  float wave = smoothstep(0.34, 0.82, noise(vec2(at.x * 2.4 - time * 0.42, at.y * 2.0 + time * 0.05)));
  float bend = 0.0032 * wave * (0.75 + 0.25 * sin(time * 2.7 + own)) + 0.0005 * sin(time * 1.7 + own * 1.7);
  vec2 from = at - vec2(bend, abs(bend) * 0.22) * free;
  float seen = smoothstep(0.004, 0.05, free);
  gl_FragColor = vec4(texture2D(plate, from).rgb * seen, seen);
}`;

/**
 * The wind in the photograph. Grass and flowers are bent where they are soft, which a small picture says for every place, and all of it
 * is the photograph itself, so it looks as real as that. Films lie on top, and near them everything stands still.
 * Nothing answers a touch here: a patch of a photograph that is pushed aside looks like glass, never like plants.
 */
export class Breeze {
  readonly canvas = document.createElement('canvas');
  private gl: WebGLRenderingContext | null = null;
  private readonly places = new Map<string, WebGLUniformLocation | null>();
  private hasBegun = false;
  private waited = BEAT;

  constructor(private readonly plate: HTMLImageElement, private readonly supple: HTMLImageElement) {
    this.canvas.className = 'photo-breeze';
  }

  resize(width: number): void {
    const wide = Math.round(Math.min(WIDTH, width * devicePixelRatio));
    if (wide === this.canvas.width) return;
    this.canvas.width = wide;
    this.waited = BEAT;
    this.canvas.height = Math.round((wide * PHOTO.height) / PHOTO.width);
    if (this.gl) this.lay(this.gl, 0, this.scaled());
  }

  /** As large as it is seen. Graphics chips leave out points when they make a picture smaller, and it would glitter. */
  private scaled(): HTMLCanvasElement {
    const { width, height } = this.canvas;
    const paper = Object.assign(document.createElement('canvas'), { width, height });
    const pen = paper.getContext('2d');
    if (pen) pen.imageSmoothingQuality = 'high';
    pen?.drawImage(this.plate, 0, 0, width, height);
    return paper;
  }

  private lay(gl: WebGLRenderingContext, slot: number, picture: TexImageSource): void {
    gl.activeTexture(gl.TEXTURE0 + slot);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    for (const [side, how] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]] as const) gl.texParameteri(gl.TEXTURE_2D, side, how);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, picture);
  }

  private place(name: string): WebGLUniformLocation | null {
    return this.places.get(name) ?? null;
  }

  /** The page is as good without wind, so a browser that cannot do this simply goes without. */
  private begin(): void {
    this.hasBegun = true;
    const gl = this.canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false });
    const program = gl?.createProgram();
    if (!gl || !program || gl.isContextLost()) return;
    const [vertex, fragment] = [shader(gl, gl.VERTEX_SHADER, VERTEX), shader(gl, gl.FRAGMENT_SHADER, FRAGMENT)];
    if (!vertex || !fragment) return;
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.bindAttribLocation(program, 0, 'corner');
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    for (const name of ['plate', 'supple', 'time', 'covers', 'solid']) this.places.set(name, gl.getUniformLocation(program, name));
    this.lay(gl, 0, this.scaled());
    this.lay(gl, 1, this.supple);
    gl.uniform1i(this.place('plate'), 0);
    gl.uniform1i(this.place('supple'), 1);
    this.gl = gl;
  }

  update(dt: number, time: number, covers: readonly Cover[]): void {
    if (!this.hasBegun) this.begin();
    const { gl, canvas } = this;
    this.waited += dt;
    if (!gl || gl.isContextLost() || this.waited < BEAT) return;
    this.waited = 0;
    const most = weightiest(covers);
    const numbers = (count: number, each: number, of: (i: number) => readonly number[] | undefined): Float32Array => Float32Array.from(Array.from({ length: count }, (_, i) => of(i) ?? Array<number>(each).fill(0)).flat());
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform1f(this.place('time'), time % 3600);
    gl.uniform4fv(this.place('covers'), numbers(COVERS, 4, (i) => { const c = most[i]; return c && [c.box[0] / PHOTO.width, c.box[1] / PHOTO.height, c.box[2] / PHOTO.width, c.box[3] / PHOTO.height]; }));
    gl.uniform1fv(this.place('solid'), numbers(COVERS, 1, (i) => { const c = most[i]; return c && [c.solid]; }));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  /** Browsers only allow a handful of these at a time. */
  dispose(): void {
    this.gl?.getExtension('WEBGL_lose_context')?.loseContext();
    this.gl = null;
  }
}
