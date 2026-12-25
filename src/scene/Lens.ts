import {
  BufferAttribute,
  BufferGeometry,
  DepthTexture,
  HalfFloatType,
  LinearFilter,
  Mesh,
  OrthographicCamera,
  ShaderMaterial,
  Vector2,
  Vector4,
  WebGLRenderTarget,
  UnsignedByteType,
  UnsignedIntType,
  type PerspectiveCamera,
  type IUniform,
  type Scene,
  type Texture,
  type WebGLRenderer,
} from 'three';

const FULL_SCREEN = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const GLOW_LEVELS = 5;
/** Seconds one place takes to melt into the next. */
const LINGERS = 0.8;

/**
 * Now and then a phone works out a colour that is not a number at all, at the very edge of a blade of grass. The glow
 * would spread that one speck into a black square with a halo. Comparing it with something does not find it, because the
 * chip is allowed to assume that every number is a number, so this looks at the bits.
 */
const SOUND = /* glsl */ `
bool isSound(vec3 c) {
  uvec3 bits = floatBitsToUint(c) & 0x7f800000u;
  return bits.x != 0x7f800000u && bits.y != 0x7f800000u && bits.z != 0x7f800000u;
}
`;

const SHRINK = /* glsl */ `
uniform sampler2D uFrom;
uniform vec2 uStep;
uniform float uOnlyBright;
varying vec2 vUv;
${SOUND}
vec3 at(vec2 o) {
  vec3 c = texture2D(uFrom, vUv + o * uStep).rgb;
  return isSound(c) ? clamp(c, 0.0, 24.0) : vec3(0.0);
}
void main() {
  vec3 c = at(vec2(0.0)) * 4.0 + at(vec2(-1.0, -1.0)) + at(vec2(1.0, -1.0)) + at(vec2(-1.0, 1.0)) + at(vec2(1.0, 1.0));
  c *= 0.125;
  if (uOnlyBright > 0.5) {
    float most = max(c.r, max(c.g, c.b));
    c *= smoothstep(0.7, 2.4, most) * 1.6 + 0.35;
  }
  gl_FragColor = vec4(c, 1.0);
}
`;

const SPREAD = /* glsl */ `
uniform sampler2D uFrom;
uniform sampler2D uOver;
uniform vec2 uStep;
varying vec2 vUv;
void main() {
  vec3 c = vec3(0.0);
  c += texture2D(uFrom, vUv + vec2(-1.0, 0.0) * uStep).rgb * 2.0;
  c += texture2D(uFrom, vUv + vec2(1.0, 0.0) * uStep).rgb * 2.0;
  c += texture2D(uFrom, vUv + vec2(0.0, -1.0) * uStep).rgb * 2.0;
  c += texture2D(uFrom, vUv + vec2(0.0, 1.0) * uStep).rgb * 2.0;
  c += texture2D(uFrom, vUv + vec2(-1.0, -1.0) * uStep).rgb;
  c += texture2D(uFrom, vUv + vec2(1.0, -1.0) * uStep).rgb;
  c += texture2D(uFrom, vUv + vec2(-1.0, 1.0) * uStep).rgb;
  c += texture2D(uFrom, vUv + vec2(1.0, 1.0) * uStep).rgb;
  c += texture2D(uFrom, vUv).rgb * 4.0;
  gl_FragColor = vec4(c / 16.0 + texture2D(uOver, vUv).rgb, 1.0);
}
`;

/** How much of the sky each point can see, worked out from the depth of the picture. This is what makes things look as if they are really standing there. */
const CREASES = /* glsl */ `
uniform sampler2D uDepth;
uniform mat4 uUnproject;
uniform vec2 uSize;
uniform float uReach;
uniform float uLens;
varying vec2 vUv;
vec3 place(vec2 uv) {
  vec4 p = uUnproject * vec4(vec3(uv, texture2D(uDepth, uv).r) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
void main() {
  float depth = texture2D(uDepth, vUv).r;
  if (depth > 0.9999) { gl_FragColor = vec4(1.0, 0.0, 0.0, 1.0); return; }
  vec3 at = place(vUv);
  vec2 px = 1.0 / uSize;
  vec3 r = place(vUv + vec2(px.x, 0.0)) - at, l = at - place(vUv - vec2(px.x, 0.0));
  vec3 u = place(vUv + vec2(0.0, px.y)) - at, d = at - place(vUv - vec2(0.0, px.y));
  vec3 facing = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
  float spin = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  float hidden = 0.0;
  for (int i = 0; i < 14; i++) {
    float k = (float(i) + 0.5) / 14.0;
    float a = spin + float(i) * 2.3999632;
    vec2 off = vec2(cos(a), sin(a)) * k * uReach * uLens / -at.z;
    vec3 to = place(vUv + off * vec2(uSize.y / uSize.x, 1.0)) - at;
    float far = dot(to, to);
    float up = dot(to, facing) - 0.012 - 0.002 * -at.z;
    hidden += max(0.0, up / (sqrt(far) + 0.02)) * max(0.0, 1.0 - far / (uReach * uReach * 1.6));
  }
  gl_FragColor = vec4(clamp(1.0 - hidden / 14.0 * 2.7, 0.0, 1.0), clamp(-at.z / 40.0, 0.0, 1.0), 0.0, 1.0);
}
`;

/** Smooths the speckles out of the creases, without smudging them over edges. */
const SMOOTH = /* glsl */ `
uniform sampler2D uFrom;
uniform vec2 uStep;
varying vec2 vUv;
void main() {
  vec2 middle = texture2D(uFrom, vUv).rg;
  float sum = 0.0, weight = 0.0;
  for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++) {
    vec2 c = texture2D(uFrom, vUv + vec2(float(x), float(y)) * uStep).rg;
    float w = exp(-abs(c.g - middle.g) * 900.0);
    sum += c.r * w; weight += w;
  }
  gl_FragColor = vec4(sum / weight, middle.g, 0.0, 1.0);
}
`;

/** How far out of focus a point is, from its depth: 0 sharp, 1 as soft as it gets. Shared by the two passes below. */
const FOCUS = /* glsl */ `
uniform sampler2D uDepth;
uniform vec2 uRange;
uniform vec4 uFocus;
uniform float uTilt;
float farness(vec2 uv) {
  float d = texture2D(uDepth, uv).r;
  return uRange.x * uRange.y / (uRange.y - d * (uRange.y - uRange.x));
}
float softness(float far) {
  float off = far - uFocus.x;
  return clamp(off > 0.0 ? (off - uFocus.y) * uFocus.w : (-off - uFocus.z) * uFocus.w * 1.2, 0.0, 1.0) * uTilt;
}
`;

/**
 * Half the size, for the blur to start from. Sharp things are left out as far as possible, or the light of a star would
 * leak into the sky round it and be spread over a wide disc. Colours come multiplied by how much they count.
 */
const GATHER = /* glsl */ `
uniform sampler2D uFrom;
uniform vec2 uStep;
varying vec2 vUv;
${SOUND}
${FOCUS}
float soft(vec2 o) { return softness(farness(vUv + o * uStep)); }
void main() {
  vec4 sum = vec4(0.0);
  float most = 0.0;
  for (int i = 0; i < 4; i++) {
    vec2 o = vec2(i % 2 == 0 ? -0.5 : 0.5, i < 2 ? -0.5 : 0.5);
    float s = min(min(soft(o), soft(o * 3.0)), min(soft(o * vec2(3.0, 1.0)), soft(o * vec2(1.0, 3.0))));
    vec3 c = texture2D(uFrom, vUv + o * uStep).rgb;
    float w = isSound(c) ? 0.01 + s : 0.0;
    sum += vec4(clamp(c, 0.0, 24.0) * w, w);
    most = max(most, w);
  }
  gl_FragColor = sum.a > 0.0 ? sum * most / sum.a : vec4(0.0, 0.0, 0.0, 0.0001);
}
`;

/** Out-of-focus points spread into discs, the shape of the opening in a lens. */
const BOKEH = /* glsl */ `
uniform sampler2D uFrom;
uniform vec2 uStep;
varying vec2 vUv;
${FOCUS}
void main() {
  float far = farness(vUv), own = softness(far);
  vec4 sum = texture2D(uFrom, vUv);
  // Most of the picture is in focus, and the blur would never be seen there.
  if (own < 0.012) { gl_FragColor = vec4(sum.rgb / sum.a, own); return; }
  float spin = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  for (int i = 1; i < 34; i++) {
    float r = sqrt(float(i) / 33.0);
    float a = float(i) * 2.3999632 + spin;
    vec2 uv = vUv + vec2(cos(a), sin(a)) * r * uStep * MOST_BLUR;
    float there = farness(uv), soft = softness(there);
    // Sharp things in front do not smear over the blur behind them.
    float reach = there > far + 0.15 ? min(soft, own) : soft;
    float w = smoothstep(r - 0.12, r + 0.04, reach);
    vec4 c = texture2D(uFrom, uv);
    // Bright points stay bright when they spread.
    sum += vec4(c.rgb * (1.0 + 0.5 * smoothstep(1.0, 3.0, max(c.r, max(c.g, c.b)) / max(c.a, 0.001))), c.a) * w;
  }
  gl_FragColor = vec4(sum.rgb / sum.a, own);
}
`.replace('MOST_BLUR', '13.0');

const DEVELOP = /* glsl */ `
uniform sampler2D uCreases;
uniform sampler2D uSharp;
uniform sampler2D uSoft;
uniform sampler2D uGlowing;
uniform float uGlowPower;
uniform float uGrainPower;
uniform float uFrame;
varying vec2 vUv;
${SOUND}
${FOCUS}
float speck(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uFrame * 7.13) * 43758.5453); }
void main() {
  vec3 c = texture2D(uSharp, vUv).rgb;
  vec4 soft = texture2D(uSoft, vUv);
  if (!isSound(c)) c = soft.rgb;
  // Shade in a crease is the colour of whatever is making it, not grey.
  float open = texture2D(uCreases, vUv).r;
  vec3 own = clamp(c, 0.0, 1.0);
  c *= mix(vec3(open) * (0.75 + 0.25 * own), vec3(1.0), open);
  c = mix(c, soft.rgb, smoothstep(0.02, 0.16, softness(farness(vUv))));
  c = mix(c, texture2D(uGlowing, vUv).rgb, uGlowPower);
  vec2 q = (vUv - 0.5) * vec2(1.0, 0.92);
  c *= mix(1.0, pow(1.0 / (1.0 + dot(q, q) * 1.5), 2.0), 0.55);
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  // Film grain: strongest in the middle greys, and never in pure white or black.
  float light = dot(gl_FragColor.rgb, vec3(0.299, 0.587, 0.114));
  float grain = speck(gl_FragCoord.xy) + speck(gl_FragCoord.yx + 17.0) - 1.0;
  gl_FragColor.rgb += grain * (0.004 + uGrainPower * light * (1.0 - light));
}
`;

/** For simpler devices: only the film itself, without anything a lens does to it. */
const PRINT = /* glsl */ `
uniform sampler2D uSharp;
varying vec2 vUv;
${SOUND}
void main() {
  vec3 c = texture2D(uSharp, vUv).rgb;
  gl_FragColor = vec4(isSound(c) ? c : vec3(0.0), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

/** What was there a moment ago, fading away. */
const VEIL = /* glsl */ `
uniform sampler2D uSharp;
uniform float uShare;
varying vec2 vUv;
void main() {
  gl_FragColor = vec4(texture2D(uSharp, vUv).rgb, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor.a = uShare;
}
`;

const pass = (fragmentShader: string, names: readonly string[]): ShaderMaterial =>
  new ShaderMaterial({
    vertexShader: FULL_SCREEN,
    fragmentShader,
    depthTest: false,
    depthWrite: false,
    uniforms: Object.fromEntries(names.map((name): [string, IUniform] => [name, { value: null }])),
  });

/** The camera: bright things glow, whatever is too near or too far falls out of focus, and the film has a grain. */
export class Lens {
  /** 0 keeps everything sharp, 1 opens the lens wide. */
  tilt = 0;
  /** How far from a crease its shade spreads, in world units. */
  reach = 0.42;
  /** What is in focus: how far away, how much is sharp behind it and in front of it, and how quickly the rest goes soft. */
  readonly focus = new Vector4(12, 1.75, 1.95, 0.34);
  private frame = 0;
  private readonly quad: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly shrink = pass(SHRINK, ['uFrom', 'uStep', 'uOnlyBright']);
  private readonly spread = pass(SPREAD, ['uFrom', 'uOver', 'uStep']);
  private readonly creases = pass(CREASES, ['uDepth', 'uUnproject', 'uSize', 'uReach', 'uLens']);
  private readonly smooth = pass(SMOOTH, ['uFrom', 'uStep']);
  private readonly gather = pass(GATHER, ['uFrom', 'uStep', 'uDepth', 'uRange', 'uFocus', 'uTilt']);
  private readonly bokeh = pass(BOKEH, ['uFrom', 'uStep', 'uDepth', 'uRange', 'uFocus', 'uTilt']);
  private readonly develop = pass(DEVELOP, ['uCreases', 'uSharp', 'uSoft', 'uGlowing', 'uGlowPower', 'uGrainPower', 'uFrame', 'uDepth', 'uRange', 'uFocus', 'uTilt']);
  private readonly print = pass(PRINT, ['uSharp']);
  private readonly veil = pass(VEIL, ['uSharp', 'uShare']);
  /** The picture as it was before everything changed, and how much of it still shows. */
  private held: WebGLRenderTarget | null = null;
  private lingers = 0;
  private film: WebGLRenderTarget | null = null;
  private shade: WebGLRenderTarget[] = [];
  private soft: WebGLRenderTarget[] = [];
  private glow: WebGLRenderTarget[] = [];
  private bloom: WebGLRenderTarget[] = [];

  constructor(private readonly renderer: WebGLRenderer) {
    // One big triangle that covers the whole screen.
    const cover = new BufferGeometry();
    cover.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    cover.setAttribute('uv', new BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2));
    this.quad = new Mesh(cover, this.develop);
    this.quad.frustumCulled = false;
  }

  resize(): void {
    this.dispose();
  }

  private load(plain: boolean): WebGLRenderTarget {
    if (this.film && plain === !this.shade.length) return this.film;
    this.dispose();
    const { x: width, y: height } = this.renderer.getDrawingBufferSize(new Vector2());
    const target = (shrunk: number, extra = {}): WebGLRenderTarget =>
      new WebGLRenderTarget(Math.max(2, Math.round(width / shrunk)), Math.max(2, Math.round(height / shrunk)), {
        type: HalfFloatType,
        minFilter: LinearFilter,
        magFilter: LinearFilter,
        depthBuffer: false,
        ...extra,
      });
    if (plain) return (this.film = target(1, { depthBuffer: true, samples: 4 }));
    const depth = new DepthTexture(Math.max(2, width), Math.max(2, height), UnsignedIntType);
    this.film = target(1, { depthBuffer: true, samples: 4, depthTexture: depth });
    this.shade = [target(2, { type: UnsignedByteType }), target(2, { type: UnsignedByteType })];
    this.soft = [target(2), target(2), target(2)];
    this.glow = Array.from({ length: GLOW_LEVELS }, (_, i) => target(4 * 2 ** i));
    this.bloom = Array.from({ length: GLOW_LEVELS - 1 }, (_, i) => target(4 * 2 ** i));
    return this.film;
  }

  private run(material: ShaderMaterial, values: Readonly<Record<string, unknown>>, to: WebGLRenderTarget | null): void {
    for (const [name, value] of Object.entries(values)) {
      const uniform = material.uniforms[name];
      if (uniform) uniform.value = value;
    }
    this.quad.material = material;
    this.renderer.setRenderTarget(to);
    this.renderer.render(this.quad, this.eye);
  }

  private smaller(from: Texture, size: WebGLRenderTarget, to: WebGLRenderTarget, onlyBright: boolean): void {
    this.run(this.shrink, { uFrom: from, uStep: new Vector2(1 / size.width, 1 / size.height), uOnlyBright: onlyBright ? 1 : 0 }, to);
  }

  /** Keeps the last picture for a moment, so that one world melts into the next. */
  linger(): void {
    if (!this.film) return;
    const { width, height } = this.film;
    this.held ??= new WebGLRenderTarget(Math.round(width / 2), Math.round(height / 2), { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
    this.run(this.print, { uSharp: this.film.texture }, this.held);
    this.renderer.setRenderTarget(null);
    this.lingers = 1;
  }

  /** Lets time go by. */
  pass(dt: number): void {
    if (!this.held) return;
    this.lingers = Math.max(0, this.lingers - dt / LINGERS);
    if (this.lingers > 0) return;
    this.held.dispose();
    this.held = null;
  }

  private drawVeil(): void {
    if (!this.held) return;
    this.veil.transparent = true;
    this.renderer.autoClear = false;
    this.run(this.veil, { uSharp: this.held.texture, uShare: this.lingers * this.lingers * (3 - 2 * this.lingers) }, null);
    this.renderer.autoClear = true;
  }

  /** `plain` leaves out everything but the picture. */
  render(scene: Scene, camera: PerspectiveCamera, plain = false): void {
    const film = this.load(plain);
    this.renderer.setRenderTarget(film);
    this.renderer.render(scene, camera);
    if (plain) {
      this.run(this.print, { uSharp: film.texture }, null);
      return this.drawVeil();
    }
    const [rough, smooth] = this.shade as [WebGLRenderTarget, WebGLRenderTarget];
    const size = new Vector2(rough.width, rough.height);
    this.run(this.creases, { uDepth: film.depthTexture, uUnproject: camera.projectionMatrixInverse, uSize: size, uReach: this.reach, uLens: camera.projectionMatrix.elements[5] * 0.5 }, rough);
    this.run(this.smooth, { uFrom: rough.texture, uStep: new Vector2(1 / size.x, 1 / size.y) }, smooth);
    const [half, sorted, blurred] = this.soft as [WebGLRenderTarget, WebGLRenderTarget, WebGLRenderTarget];
    this.smaller(film.texture, film, half, false);
    const lens = { uDepth: film.depthTexture, uRange: new Vector2(camera.near, camera.far), uFocus: this.focus, uTilt: this.tilt };
    const isOpen = this.tilt > 0.01;
    if (isOpen) {
      this.run(this.gather, { uFrom: film.texture, uStep: new Vector2(1 / film.width, 1 / film.height), ...lens }, sorted);
      this.run(this.bokeh, { uFrom: sorted.texture, uStep: new Vector2(half.height / 540 / half.width, 1 / 540), ...lens }, blurred);
    }
    this.glow.forEach((to, i) => {
      const from = i ? this.glow[i - 1] : half;
      if (from) this.smaller(from.texture, from, to, i === 0);
    });
    let above = this.glow[GLOW_LEVELS - 1] as WebGLRenderTarget;
    for (let i = GLOW_LEVELS - 2; i >= 0; i -= 1) {
      const [over, to] = [this.glow[i], this.bloom[i]];
      if (!over || !to) continue;
      this.run(this.spread, { uFrom: above.texture, uOver: over.texture, uStep: new Vector2(1 / above.width, 1 / above.height) }, to);
      above = to;
    }
    this.run(
      this.develop,
      { uCreases: smooth.texture, uSharp: film.texture, uSoft: (isOpen ? blurred : half).texture, uGlowing: above.texture, uGlowPower: 0.05, uGrainPower: 0.05, uFrame: (this.frame = (this.frame + 1) % 61), ...lens },
      null,
    );
    this.drawVeil();
  }

  dispose(): void {
    this.film?.depthTexture?.dispose();
    this.film?.dispose();
    this.film = null;
    for (const target of [...this.shade, ...this.soft, ...this.glow, ...this.bloom]) target.dispose();
    this.shade = [];
    this.soft = [];
    this.glow = [];
    this.bloom = [];
  }
}
