const VERTEX = `
attribute vec2 corner;
varying vec2 at;
void main() {
  at = vec2(corner.x * 0.5 + 0.5, 0.5 - corner.y * 0.5);
  gl_Position = vec4(corner, 0.0, 1.0);
}`;

type Picture = HTMLImageElement | HTMLCanvasElement;
type Numbers = Readonly<Record<string, number | readonly number[]>>;

/** What is laid on the table: a film, which is new every time, and pictures that never change. */
export interface Work {
  /** The program for every point, which finds these under their names. `at` is the place, from the upper left. */
  readonly fragment: string;
  readonly film?: HTMLVideoElement;
  readonly pictures?: Readonly<Record<string, Picture>>;
  readonly numbers?: Numbers;
}

interface Tool {
  readonly program: WebGLProgram;
  readonly places: Map<string, WebGLUniformLocation | null>;
}

interface Sheet {
  readonly gl: WebGLRenderingContext;
  readonly tools: Map<string, Tool>;
  readonly pictures: Map<Picture, WebGLTexture | null>;
  readonly film: WebGLTexture | null;
}

export function shader(gl: WebGLRenderingContext, kind: number, source: string): WebGLShader | null {
  const made = gl.createShader(kind);
  if (!made) return null;
  gl.shaderSource(made, source);
  gl.compileShader(made);
  return made;
}

function blank(gl: WebGLRenderingContext): WebGLTexture | null {
  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  for (const [side, how] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]] as const) {
    gl.texParameteri(gl.TEXTURE_2D, side, how);
  }
  return texture;
}

function unfold(canvas: HTMLCanvasElement): Sheet | null {
  const gl = canvas.getContext('webgl', { antialias: false, depth: false, premultipliedAlpha: true });
  if (!gl) return null;
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  return { gl, tools: new Map(), pictures: new Map(), film: blank(gl) };
}

function toolFor({ gl, tools }: Sheet, fragment: string): Tool | null {
  const known = tools.get(fragment);
  if (known) return known;
  const program = gl.createProgram();
  const [vertex, colour] = [shader(gl, gl.VERTEX_SHADER, VERTEX), shader(gl, gl.FRAGMENT_SHADER, fragment)];
  if (!program || !vertex || !colour) return null;
  gl.attachShader(program, vertex);
  gl.attachShader(program, colour);
  gl.bindAttribLocation(program, 0, 'corner');
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  const tool = { program, places: new Map() };
  tools.set(fragment, tool);
  return tool;
}

/**
 * Everybody is worked on at the same table, one after the other. A phone only lets a page use the graphics chip about eight times at
 * once, and takes it away from whoever has had it longest, which is the book itself.
 */
export class Table {
  private readonly canvas = document.createElement('canvas');
  private sheet?: Sheet | null;

  constructor() {
    // A chip can be taken away, for example while the computer sleeps. Until it is back, everybody keeps the picture they have.
    this.canvas.addEventListener('webglcontextlost', (event) => event.preventDefault());
    this.canvas.addEventListener('webglcontextrestored', () => { this.sheet = undefined; });
  }

  /** Whether the chip has been taken away for the moment. */
  get isAway(): boolean {
    return !!this.sheet?.gl.isContextLost();
  }

  /** Paints on `paper`, all of it. False if there is no chip to do it with. */
  paint(paper: CanvasRenderingContext2D, work: Work): boolean {
    this.sheet ??= this.sheet === null ? null : unfold(this.canvas);
    if (!this.sheet) return false;
    if (this.isAway) return true;
    const { gl } = this.sheet;
    const tool = toolFor(this.sheet, work.fragment);
    if (!tool) return false;
    const { width, height } = paper.canvas;
    if (this.canvas.width < width) this.canvas.width = width;
    if (this.canvas.height < height) this.canvas.height = height;
    gl.viewport(0, 0, width, height);
    gl.useProgram(tool.program);
    this.lay(this.sheet, tool, work);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    paper.clearRect(0, 0, width, height);
    paper.drawImage(this.canvas, 0, this.canvas.height - height, width, height, 0, 0, width, height);
    return true;
  }

  private lay(sheet: Sheet, { program, places }: Tool, { film, pictures = {}, numbers = {} }: Work): void {
    const { gl } = sheet;
    const place = (name: string): WebGLUniformLocation | null => {
      if (!places.has(name)) places.set(name, gl.getUniformLocation(program, name));
      return places.get(name)!;
    };
    if (film) {
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, sheet.film);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, film);
      gl.uniform1i(place('film'), 0);
    }
    for (const [i, [name, picture]] of Object.entries(pictures).entries()) {
      gl.activeTexture(gl.TEXTURE1 + i);
      gl.bindTexture(gl.TEXTURE_2D, sheet.pictures.get(picture) ?? this.keep(sheet, picture));
      gl.uniform1i(place(name), i + 1);
    }
    for (const [name, value] of Object.entries(numbers)) {
      if (typeof value === 'number') gl.uniform1f(place(name), value);
      else if (value.length === 2) gl.uniform2fv(place(name), value);
      else gl.uniform4fv(place(name), value);
    }
  }

  private keep({ gl, pictures }: Sheet, picture: Picture): WebGLTexture | null {
    const texture = blank(gl);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, picture);
    pictures.set(picture, texture);
    return texture;
  }

  /** These pictures are not wanted any more. */
  clear(pictures: Iterable<Picture>): void {
    if (!this.sheet) return;
    for (const picture of pictures) {
      this.sheet.gl.deleteTexture(this.sheet.pictures.get(picture) ?? null);
      this.sheet.pictures.delete(picture);
    }
  }
}

let shared: Table | undefined;

/** The only table there is. */
export const table = (): Table => (shared ??= new Table());
