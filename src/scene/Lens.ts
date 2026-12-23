import {
  BufferAttribute,
  BufferGeometry,
  Color,
  HalfFloatType,
  LinearFilter,
  Mesh,
  OrthographicCamera,
  ShaderMaterial,
  Vector2,
  WebGLRenderTarget,
  type Camera,
  type IUniform,
  type Scene,
  type Texture,
  type WebGLRenderer,
} from 'three';

const FULL_SCREEN = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const GLOW_LEVELS = 5;

const SHRINK = /* glsl */ `
uniform sampler2D uFrom;
uniform vec2 uStep;
uniform float uOnlyBright;
varying vec2 vUv;
vec3 at(vec2 o) { return min(texture2D(uFrom, vUv + o * uStep).rgb, vec3(24.0)); }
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

const DEVELOP = /* glsl */ `
uniform sampler2D uSharp;
uniform sampler2D uSoft;
uniform sampler2D uSofter;
uniform sampler2D uGlowing;
uniform float uGlowPower;
uniform float uTilt;
uniform float uFocus;
uniform vec3 uCorner;
varying vec2 vUv;
void main() {
  vec3 c = texture2D(uSharp, vUv).rgb;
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
  /** Height on the screen, from 0 at the bottom, that is always in focus. */
  focus = 0.5;
  readonly corner = new Color('#8a86a8');
  private readonly quad: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly shrink = pass(SHRINK, ['uFrom', 'uStep', 'uOnlyBright']);
  private readonly spread = pass(SPREAD, ['uFrom', 'uOver', 'uStep']);
  private readonly develop = pass(DEVELOP, ['uSharp', 'uSoft', 'uSofter', 'uGlowing', 'uGlowPower', 'uTilt', 'uFocus', 'uCorner']);
  private film: WebGLRenderTarget | null = null;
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
    this.film = target(1, { depthBuffer: true, samples: 4 });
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

  render(scene: Scene, camera: Camera): void {
    const film = this.load();
    this.renderer.setRenderTarget(film);
    this.renderer.render(scene, camera);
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
      { uSharp: film.texture, uSoft: quarter.texture, uSofter: eighth.texture, uGlowing: above.texture, uGlowPower: 0.34, uTilt: this.tilt, uFocus: this.focus, uCorner: this.corner },
      null,
    );
  }

  dispose(): void {
    this.film?.dispose();
    this.film = null;
    for (const target of [...this.soft, ...this.glow, ...this.bloom]) target.dispose();
    this.soft = [];
    this.glow = [];
    this.bloom = [];
  }
}
