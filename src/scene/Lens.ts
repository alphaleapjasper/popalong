import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DepthTexture,
  HalfFloatType,
  LinearFilter,
  Mesh,
  OrthographicCamera,
  ShaderMaterial,
  Vector2,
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
    float soft = clamp(most - 1.0, 0.0, 0.8);
    c *= max(soft * soft * 0.6, most - 1.45) / max(most, 1e-4);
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

const DEVELOP = /* glsl */ `
uniform sampler2D uCreases;
uniform sampler2D uSharp;
uniform sampler2D uSoft;
uniform sampler2D uSofter;
uniform sampler2D uGlowing;
uniform float uGlowPower;
uniform float uTilt;
uniform float uFocus;
uniform vec3 uCorner;
varying vec2 vUv;
${SOUND}
void main() {
  vec3 c = texture2D(uSharp, vUv).rgb;
  if (!isSound(c)) c = texture2D(uSoft, vUv).rgb;
  // Shade in a crease is the colour of whatever is making it, not grey.
  float open = texture2D(uCreases, vUv).r;
  vec3 own = clamp(c, 0.0, 1.0);
  c *= mix(vec3(open) * (0.75 + 0.25 * own), vec3(1.0), open);
  // Out of focus at the top and bottom, the way a real camera sees something tiny up close.
  float off = abs(vUv.y - uFocus);
  float blur = smoothstep(0.24, 0.62, off) * uTilt;
  vec3 soft = mix(texture2D(uSoft, vUv).rgb, texture2D(uSofter, vUv).rgb, smoothstep(0.45, 1.0, blur));
  c = mix(c, soft, smoothstep(0.0, 0.5, blur));
  c += texture2D(uGlowing, vUv).rgb * uGlowPower;
  vec2 q = vUv - 0.5;
  float corner = smoothstep(0.32, 0.86, length(q * vec2(1.0, 0.92)));
  c = mix(c, c * uCorner, corner * 0.6);
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  // A breath of noise hides the bands in smooth colours.
  gl_FragColor.rgb += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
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

/** The camera's lens: bright things glow, and the edges of the picture fall out of focus. */
export class Lens {
  /** 0 keeps everything sharp, 1 makes the scene look like a tiny model. */
  tilt = 0;
  /** How far from a crease its shade spreads, in world units. */
  reach = 0.42;
  /** Height on the screen, from 0 at the bottom, that is always in focus. */
  focus = 0.5;
  readonly corner = new Color('#8a86a8');
  private readonly quad: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly shrink = pass(SHRINK, ['uFrom', 'uStep', 'uOnlyBright']);
  private readonly spread = pass(SPREAD, ['uFrom', 'uOver', 'uStep']);
  private readonly creases = pass(CREASES, ['uDepth', 'uUnproject', 'uSize', 'uReach', 'uLens']);
  private readonly smooth = pass(SMOOTH, ['uFrom', 'uStep']);
  private readonly develop = pass(DEVELOP, ['uCreases', 'uSharp', 'uSoft', 'uSofter', 'uGlowing', 'uGlowPower', 'uTilt', 'uFocus', 'uCorner']);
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

  private load(): WebGLRenderTarget {
    if (this.film) return this.film;
    const { x: width, y: height } = this.renderer.getDrawingBufferSize(new Vector2());
    const target = (shrunk: number, extra = {}): WebGLRenderTarget =>
      new WebGLRenderTarget(Math.max(2, Math.round(width / shrunk)), Math.max(2, Math.round(height / shrunk)), {
        type: HalfFloatType,
        minFilter: LinearFilter,
        magFilter: LinearFilter,
        depthBuffer: false,
        ...extra,
      });
    const depth = new DepthTexture(Math.max(2, width), Math.max(2, height), UnsignedIntType);
    this.film = target(1, { depthBuffer: true, samples: 4, depthTexture: depth });
    this.shade = [target(2, { type: UnsignedByteType }), target(2, { type: UnsignedByteType })];
    this.soft = [target(2), target(4), target(8)];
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

  render(scene: Scene, camera: PerspectiveCamera): void {
    const film = this.load();
    this.renderer.setRenderTarget(film);
    this.renderer.render(scene, camera);
    const [rough, smooth] = this.shade as [WebGLRenderTarget, WebGLRenderTarget];
    const size = new Vector2(rough.width, rough.height);
    this.run(this.creases, { uDepth: film.depthTexture, uUnproject: camera.projectionMatrixInverse, uSize: size, uReach: this.reach, uLens: camera.projectionMatrix.elements[5] * 0.5 }, rough);
    this.run(this.smooth, { uFrom: rough.texture, uStep: new Vector2(1 / size.x, 1 / size.y) }, smooth);
    const [half, quarter, eighth] = this.soft as [WebGLRenderTarget, WebGLRenderTarget, WebGLRenderTarget];
    this.smaller(film.texture, film, half, false);
    this.smaller(half.texture, half, quarter, false);
    this.smaller(quarter.texture, quarter, eighth, false);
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
      { uCreases: smooth.texture, uSharp: film.texture, uSoft: quarter.texture, uSofter: eighth.texture, uGlowing: above.texture, uGlowPower: 0.34, uTilt: this.tilt, uFocus: this.focus, uCorner: this.corner },
      null,
    );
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
