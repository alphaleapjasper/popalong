/** How the sun gets into a page. Strengths from 0 to 1, heights and places in shares of the photograph. */
export interface Sunlight {
  /** Shafts of light in the water, and where they come from. */
  readonly shafts: number;
  readonly from: number;
  /** Nets of light on the sea floor, and how far down it begins. */
  readonly nets: number;
  readonly floor: number;
  readonly tint: readonly [number, number, number];
}

/** Light is soft. It needs no more pixels than this across. */
const WIDTH = 768;

const VERTEX = 'attribute vec2 at; varying vec2 uv; void main() { uv = vec2(at.x, 1.0 - at.y) * 0.5 + vec2(0.5, 0.0); gl_Position = vec4(at, 0.0, 1.0); }';

const FRAGMENT = `
precision highp float;
varying vec2 uv;
uniform float time, surface, shafts, from, nets, floorAt;
uniform vec3 tint;

vec2 dice(vec2 p) {
  p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)));
  return fract(sin(p) * 43758.5453);
}

float noise(float x) {
  float i = floor(x), f = fract(x);
  return mix(dice(vec2(i, 3.0)).x, dice(vec2(i + 1.0, 3.0)).x, f * f * (3.0 - 2.0 * f));
}

// Light that waves have gathered into lines: bright where two cells of water meet.
float net(vec2 p, float t) {
  p += 0.22 * vec2(sin(p.y * 1.7 + t * 0.9), cos(p.x * 1.5 - t * 0.8));
  vec2 cell = floor(p), f = fract(p);
  float near = 9.0, next = 9.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y));
    vec2 o = dice(cell + g);
    vec2 d = g + 0.5 + 0.42 * sin(t + 6.2831 * o) - f;
    float far = dot(d, d);
    if (far < near) { next = near; near = far; } else if (far < next) next = far;
  }
  float line = 1.0 - smoothstep(0.0, 0.42, sqrt(next) - sqrt(near));
  return line * line * line;
}

void main() {
  vec2 p = vec2(uv.x, uv.y);
  float depth = (p.y - surface) / (1.0 - surface);
  float wet = smoothstep(0.03, 0.16, depth);

  vec2 ray = vec2((p.x - from) * 1.78, p.y - surface + 0.62);
  float turn = ray.x / ray.y;
  float beam = noise(turn * 11.0 + time * 0.16) * noise(turn * 23.0 - time * 0.11 + 40.0);
  float light = shafts * smoothstep(0.2, 0.75, beam) * wet * pow(max(0.0, 1.0 - depth), 1.3) * exp(-turn * turn * 0.7);

  float down = p.y - floorAt + 0.05;
  if (nets > 0.0 && down > 0.0) {
    // The floor comes towards the reader.
    float away = 0.34 / (down + 0.10);
    vec2 ground = vec2((p.x - 0.5) * away * 11.0, away * 9.0);
    float a = net(ground, time * 0.75), b = net(ground * 1.31 + 7.0, time * 0.6 + 2.0);
    float web = min(a, b) * 1.6 + a * b * 0.7;
    light += nets * web * smoothstep(0.0, 0.16, down) * (0.65 + 0.35 * noise(p.x * 5.0 + time * 0.2));
  }
  // The sea floor goes on below the photograph on upright screens.
  light *= 1.0 - smoothstep(0.92, 1.0, p.y);
  // Only ever adds to what is below, like light does.
  gl_FragColor = vec4(tint * light, 0.0);
}`;

const COVER = new Float32Array([-1, -1, 3, -1, -1, 3]);

function shader(gl: WebGLRenderingContext, kind: number, source: string): WebGLShader | null {
  const made = gl.createShader(kind);
  if (!made) return null;
  gl.shaderSource(made, source);
  gl.compileShader(made);
  return made;
}

/** Sunlight that plays in the water. It is worked out live, so it never repeats, takes no space and is as smooth as the screen. */
export class SeaLight {
  readonly canvas = document.createElement('canvas');
  private gl: WebGLRenderingContext | null = null;
  private clock: WebGLUniformLocation | null = null;
  private hasBegun = false;

  constructor(private readonly surface: number, private readonly sun: Sunlight) {
    this.canvas.className = 'sea-light';
    this.canvas.width = WIDTH;
    this.canvas.height = Math.round((WIDTH * 9) / 16);
  }

  /** The page is as good without it, so a browser that cannot do this simply goes without. */
  private begin(): void {
    this.hasBegun = true;
    const gl = this.canvas.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, powerPreference: 'low-power' });
    const program = gl?.createProgram();
    if (!gl || !program || gl.isContextLost()) return;
    const [vertex, fragment] = [shader(gl, gl.VERTEX_SHADER, VERTEX), shader(gl, gl.FRAGMENT_SHADER, FRAGMENT)];
    if (!vertex || !fragment) return;
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, COVER, gl.STATIC_DRAW);
    const at = gl.getAttribLocation(program, 'at');
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
    const { shafts, from, nets, floor, tint } = this.sun;
    const values = { surface: this.surface, shafts, from, nets, floorAt: floor };
    for (const [name, value] of Object.entries(values)) gl.uniform1f(gl.getUniformLocation(program, name), value);
    gl.uniform3f(gl.getUniformLocation(program, 'tint'), ...tint);
    this.clock = gl.getUniformLocation(program, 'time');
    this.gl = gl;
  }

  update(time: number): void {
    if (!this.hasBegun) this.begin();
    const { gl } = this;
    if (!gl) return;
    // The patterns are the same again long after anybody has stopped looking, and small numbers stay exact.
    gl.uniform1f(this.clock, time % 3600);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  /** Browsers only allow a handful of these at a time. */
  dispose(): void {
    this.gl?.getExtension('WEBGL_lose_context')?.loseContext();
    this.gl = null;
  }
}
