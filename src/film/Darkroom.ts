import { ClampToEdgeWrapping, CustomBlending, HalfFloatType, LinearFilter, Mesh, NoBlending, NormalBlending, OneFactor, OneMinusSrcAlphaFactor, OrthographicCamera, PlaneGeometry, RGBAFormat, ShaderMaterial, SrcAlphaFactor, Vector2, WebGLRenderTarget, type IUniform, type WebGLRenderer } from 'three';
import { FILM } from './look';

const FLAT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
/** How many times the glow is made half as large. */
const STEPS = 6;

/** A picture that covers the whole screen. */
export class Sheet {
  private static readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private static readonly paper = new PlaneGeometry(2, 2);
  private readonly mesh: Mesh;

  constructor(readonly material: ShaderMaterial) {
    this.mesh = new Mesh(Sheet.paper, material);
    this.mesh.frustumCulled = false;
  }

  draw(renderer: WebGLRenderer): void {
    renderer.render(this.mesh, Sheet.eye);
  }
}

export function sheetOf(fragmentShader: string, uniforms: Record<string, IUniform>, blend: 'none' | 'over' | 'add' = 'none'): Sheet {
  return new Sheet(new ShaderMaterial({
    vertexShader: FLAT, fragmentShader, uniforms, depthTest: false, depthWrite: false, toneMapped: false, transparent: blend !== 'none',
    blending: blend === 'none' ? NoBlending : blend === 'over' ? NormalBlending : CustomBlending, ...(blend === 'add' ? { blendSrc: OneFactor, blendDst: OneFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneFactor } : blend === 'over' ? { blendSrcAlpha: SrcAlphaFactor, blendDstAlpha: OneMinusSrcAlphaFactor } : {}),
  }));
}

/** Turns light into a picture: what is very bright glows, and film gives everything its colours. */
export class Darkroom {
  readonly film: WebGLRenderTarget;
  private readonly glows: WebGLRenderTarget[] = [];
  private readonly down: Sheet;
  private readonly up: Sheet;
  private readonly print: Sheet;
  private readonly size = new Vector2();

  constructor(private readonly renderer: WebGLRenderer, { exposure = 0.95, contrast = 1.16 } = {}) {
    this.film = new WebGLRenderTarget(4, 4, { type: HalfFloatType, format: RGBAFormat, samples: 4, depthBuffer: true, generateMipmaps: false });
    for (let i = 0; i < STEPS; i += 1) this.glows.push(new WebGLRenderTarget(2, 2, { type: HalfFloatType, format: RGBAFormat, depthBuffer: false, minFilter: LinearFilter, magFilter: LinearFilter, wrapS: ClampToEdgeWrapping, wrapT: ClampToEdgeWrapping }));
    const common = { uFrom: { value: null }, uStep: { value: new Vector2() } };
    this.down = sheetOf(/* glsl */ `
      uniform sampler2D uFrom; uniform vec2 uStep; varying vec2 vUv;
      vec3 at(vec2 o) { return min(texture2D(uFrom, vUv + o * uStep).rgb, 60.0); }
      void main() { gl_FragColor = vec4((at(vec2(0.0)) * 4.0 + at(vec2(-1.0)) + at(vec2(1.0)) + at(vec2(1.0, -1.0)) + at(vec2(-1.0, 1.0))) / 8.0, 1.0); }`, { ...common });
    this.up = sheetOf(/* glsl */ `
      uniform sampler2D uFrom; uniform vec2 uStep; uniform float uShare; varying vec2 vUv;
      vec3 at(vec2 o) { return texture2D(uFrom, vUv + o * uStep).rgb; }
      void main() { gl_FragColor = vec4((at(vec2(-2.0, 0.0)) + at(vec2(2.0, 0.0)) + at(vec2(0.0, 2.0)) + at(vec2(0.0, -2.0)) + 2.0 * (at(vec2(-1.0)) + at(vec2(1.0)) + at(vec2(1.0, -1.0)) + at(vec2(-1.0, 1.0)))) / 12.0, uShare); }`, { uFrom: { value: null }, uStep: { value: new Vector2() }, uShare: { value: 0.6 } }, 'over');
    this.print = sheetOf(/* glsl */ `
      ${FILM}
      uniform sampler2D uFilm, uGlow; uniform float uExposure, uContrast, uSolid, uTime, uFlash; uniform vec2 uShape; varying vec2 vUv;
      float grain(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uTime) * 43758.5453); }
      void main() {
        vec3 light = mix(texture2D(uFilm, vUv).rgb, texture2D(uGlow, vUv).rgb, 0.055 + uFlash);
        vec2 off = (vUv - 0.5) * uShape;
        light *= 1.0 - 0.32 * smoothstep(0.25, 1.05, dot(off, off));
        vec3 c = film(light * uExposure, uContrast);
        c += (grain(gl_FragCoord.xy) - 0.5) * 0.016;
        // It opens from the middle of the page outwards, with a warm edge, as if the paper let the light through.
        vec2 way = (vUv - vec2(0.5, 0.42)) * uShape / 0.9;
        float edge = uSolid * 1.95, seen = 1.0 - smoothstep(edge - 0.6, edge, length(way));
        c += vec3(1.0, 0.72, 0.42) * seen * (1.0 - seen) * 1.1 * (1.0 - uSolid);
        gl_FragColor = vec4(c, uSolid > 0.999 ? 1.0 : seen);
      }`, { uFilm: { value: this.film.texture }, uGlow: { value: this.glows[0]?.texture ?? null }, uExposure: { value: exposure }, uContrast: { value: contrast }, uSolid: { value: 1 }, uTime: { value: 0 }, uFlash: { value: 0 }, uShape: { value: new Vector2(1, 1) } }, 'over');
  }

  resize(): void {
    this.renderer.getDrawingBufferSize(this.size);
    const { x, y } = this.size;
    if (this.film.width === x && this.film.height === y) return;
    this.film.setSize(x, y);
    this.glows.forEach((glow, i) => glow.setSize(Math.max(2, x >> (i + 1)), Math.max(2, y >> (i + 1))));
    (this.print.material.uniforms.uShape as IUniform<Vector2>).value.set(Math.max(1, x / y) * 0.9, Math.max(1, y / x) * 0.9);
  }

  /** `solid` is below 1 while the picture fades in over whatever was there. */
  develop(time: number, solid = 1, flash = 0): void {
    const { renderer, glows, down, up, print } = this;
    let from = this.film;
    const set = (sheet: Sheet, name: string, value: unknown): void => void ((sheet.material.uniforms[name] as IUniform).value = value);
    for (const glow of glows) {
      set(down, 'uFrom', from.texture);
      (down.material.uniforms.uStep as IUniform<Vector2>).value.set(1 / from.width, 1 / from.height);
      renderer.setRenderTarget(glow);
      down.draw(renderer);
      from = glow;
    }
    const auto = renderer.autoClear;
    renderer.autoClear = false;
    for (let i = glows.length - 1; i > 0; i -= 1) {
      const [small, large] = [glows[i] as WebGLRenderTarget, glows[i - 1] as WebGLRenderTarget];
      set(up, 'uFrom', small.texture);
      (up.material.uniforms.uStep as IUniform<Vector2>).value.set(0.5 / small.width, 0.5 / small.height);
      renderer.setRenderTarget(large);
      up.draw(renderer);
    }
    set(print, 'uGlow', glows[0]?.texture);
    set(print, 'uTime', time % 61);
    set(print, 'uSolid', solid);
    set(print, 'uFlash', flash);
    renderer.setRenderTarget(null);
    print.draw(renderer);
    renderer.autoClear = auto;
  }

  dispose(): void {
    this.film.dispose();
    for (const glow of this.glows) glow.dispose();
    for (const sheet of [this.down, this.up, this.print]) sheet.material.dispose();
  }
}
