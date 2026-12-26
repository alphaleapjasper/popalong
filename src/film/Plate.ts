import { Matrix4, Vector2, Vector3, Vector4, type IUniform, type PerspectiveCamera, type Texture, type WebGLRenderer } from 'three';
import { sheetOf, type Sheet } from './Darkroom';
import { LOGS, UNLOG } from './look';

const RAD = Math.PI / 180;

/** How much of what is round the camera is in a picture, in degrees. The script that drew it has the same numbers. */
export interface Frame {
  readonly left: number;
  readonly right: number;
  readonly bottom: number;
  readonly top: number;
}

export interface Pictures {
  readonly plate: Texture;
  readonly frame: Frame;
  /** What is above the plate. */
  readonly sky?: { readonly picture: Texture; readonly frame: Frame };
  /** Light that comes and goes, such as that of a fire. Each is added as strongly as `shares` says. */
  readonly layers?: readonly Texture[];
  /** What the ground is made of, for lamps that were not there when it was photographed. Where it is see-through there is water. */
  readonly ground?: Texture;
  /** Where water stands. Then the picture hides nobody, and is drawn only once. */
  readonly water?: Texture;
  /** How much that water moves, in degrees. Everything it mirrors in the picture moves with it. */
  readonly ripples?: number;
  /** The ground is not under water, but polished: it keeps its own colour, and shows whoever stands on it less sharply. */
  readonly polish?: boolean;
  /** Without a picture of the ground, the first layer says where there is water. */
  readonly isWet?: boolean;
  /** How many lamps may shine on the ground. */
  readonly lamps?: number;
  /** The foot that every lamp stands on: how wide, and how high. Its shadow lies all round it. */
  readonly foot?: readonly [number, number];
  /** How many lamps go round and sweep the ground with their light. Only for a picture that is drawn once. */
  readonly beams?: number;
  readonly time?: keyof typeof LOGS;
  /** How high above the ground the camera was. */
  readonly eye: number;
}

/** How far to the left and to the right a camera may turn before a corner of its view leaves the picture. All in degrees; `shape` is how wide the view is for its height. */
export function room(frame: Frame, pitch: number, fov: number, shape: number): readonly [number, number] {
  const [up, high] = [Math.abs(pitch) * RAD, Math.tan((fov / 2) * RAD)];
  // The corners on the side that it is tilted to are the furthest round.
  const half = Math.atan2(high * shape, Math.cos(up) - high * Math.sin(up)) / RAD + 0.4;
  const middle = (frame.left + frame.right) / 2;
  return [Math.min(middle, frame.left + half), Math.max(middle, frame.right - half)];
}

/**
 * A place, drawn beforehand as it is seen from where the camera stands. The camera only ever turns, so it is exactly right from wherever it
 * looks. Live lamps light its ground, and water on the ground mirrors whoever is alive.
 */
export class Plate {
  readonly frame: Frame;
  readonly back: Sheet;
  readonly front: Sheet | null;
  /** How strongly each layer shines. */
  readonly shares: number[];
  readonly lamps: readonly { readonly at: Vector3; readonly light: Vector3 }[];
  /** Where each beam comes from and which way it points just now, in radians, and its light. */
  readonly beams: readonly { readonly from: Vector4; readonly light: Vector3 }[];
  private readonly uniforms: Record<string, IUniform>;

  constructor({ plate, frame, sky, layers = [], ground, water, ripples = 0, polish = false, isWet = false, lamps = 0, foot = [0, 0], beams = 0, time = 'day', eye }: Pictures, mirror: Texture) {
    this.frame = frame;
    const four = ({ left, right, bottom, top }: Frame): number[] => [left * RAD, bottom * RAD, right * RAD, top * RAD];
    this.shares = layers.map(() => 0);
    this.lamps = Array.from({ length: lamps }, () => ({ at: new Vector3(0, 1, 0), light: new Vector3() }));
    this.beams = Array.from({ length: beams }, () => ({ from: new Vector4(0, 1, 0, 0), light: new Vector3() }));
    this.uniforms = {
      uPlate: { value: plate }, uSkyPlate: { value: sky?.picture ?? null }, uGround: { value: ground ?? null }, uWater: { value: water ?? null }, uUnproject: { value: new Matrix4() }, uTurn: { value: new Matrix4() },
      uFrame: { value: four(frame) }, uSkyFrame: { value: sky ? four(sky.frame) : [0, 0, 1, 1] }, uMirror: { value: mirror }, uWet: { value: 0 }, uTime: { value: 0 }, uEye: { value: eye }, uBend: { value: new Vector2(0.00016, 0.0006) }, uFoot: { value: new Vector2(...foot) }, uLog: { value: new Vector2(...LOGS[time]) },
      ...(layers.length ? { uShares: { value: this.shares } } : {}), ...Object.fromEntries(layers.map((value, i) => [`uLayer${i}`, { value }])),
      ...(beams ? { uBeams: { value: 0 }, uBeamFrom: { value: this.beams.map(({ from }) => from) }, uBeamLight: { value: this.beams.map(({ light }) => light) } } : {}),
      ...(lamps ? { uLampAt: { value: this.lamps.map(({ at }) => at) }, uLampLight: { value: this.lamps.map(({ light }) => light) } } : {}),
    };
    const view = /* glsl */ `
      ${UNLOG}
      uniform sampler2D uPlate, uSkyPlate, uGround, uWater, uMirror${layers.map((_, i) => `, uLayer${i}`).join('')};
      ${layers.length ? `uniform float uShares[${layers.length}];` : ''} ${lamps ? `uniform vec3 uLampAt[${lamps}], uLampLight[${lamps}];` : ''}
      ${beams ? `uniform float uBeams; uniform vec4 uBeamFrom[${beams}]; uniform vec3 uBeamLight[${beams}];` : ''}
      uniform float uWet, uTime, uEye; uniform vec2 uBend, uFoot; uniform mat4 uUnproject, uTurn; uniform vec4 uFrame, uSkyFrame; varying vec2 vUv;
      vec2 lonlat() {
        vec4 far = uUnproject * vec4(vUv * 2.0 - 1.0, 1.0, 1.0);
        vec3 way = normalize((uTurn * vec4(far.xyz / far.w, 0.0)).xyz);
        return vec2(atan(way.x, -way.z), asin(clamp(way.y, -1.0, 1.0)));
      }
      vec2 inside(vec2 at, vec4 frame) { return (at - frame.xy) / (frame.zw - frame.xy); }
      /** Clouds and dark walls are written down in blocks, to save room. Through a long lens one would see those: so where hardly anything changes, it is read more softly. */
      vec3 plain(vec2 uv) {
        vec3 fine = texture2D(uPlate, uv).rgb;
        float large = smoothstep(0.55, 0.25, length(fwidth(uv) * vec2(textureSize(uPlate, 0))));
        if (large < 0.01) return fine;
        vec3 soft = textureLod(uPlate, uv, 4.5).rgb, off = abs(fine - soft);
        return mix(fine, soft, large * smoothstep(0.035, 0.012, max(off.r, max(off.g, off.b))));
      }
      vec3 place(vec2 uv) { return unlogged(plain(uv))${layers.map((_, i) => ` + unlogged(texture2D(uLayer${i}, uv).rgb) * uShares[${i}]`).join('')}; }
      /** Where on the ground one is looking, as metres to the right and ahead. */
      vec3 spot(vec2 at) { float d = uEye / tan(max(-at.y, 0.001)); return vec3(sin(at.x) * d, 0.0, -cos(at.x) * d); }
      ${lamps ? /* glsl */ `
      vec3 lit(vec2 at, vec4 ground) {
        vec3 p = spot(at), eye = normalize(vec3(0.0, uEye, 0.0) - p), sum = vec3(0.0);
        for (int i = 0; i < ${lamps}; i++) {
          vec3 to = uLampAt[i] - p; float r = length(to), dark = uFoot.x * uLampAt[i].y / max(uLampAt[i].y - uFoot.y, 0.01); to /= r;
          float free = uFoot.x > 0.0 ? smoothstep(dark * 0.72, dark * 1.5, length(uLampAt[i].xz - p.xz)) : 1.0;
          // Rough ground scatters light every way, and what is damp throws some of it towards the eye.
          float shine = pow(max(normalize(to + eye).y, 0.0), 90.0) * (0.05 + 0.95 * pow(1.0 - max(eye.y, 0.0), 5.0)) * 2.2;
          sum += uLampLight[i] * free * max(to.y, 0.0) / (0.02 + r * r) * (ground.rgb + shine * smoothstep(0.02, 0.25, ground.g));
        }
        return sum;
      }` : ''}
      ${beams ? /* glsl */ `
      /** Lamps that go round. The ground is as light as it was photographed, so all that can be told of it is its colour. */
      vec3 swept(vec3 light, vec2 at) {
        if (uBeams < 0.5 || at.y > -0.004) return light;
        vec3 p = spot(at), eye = normalize(vec3(0.0, uEye, 0.0) - p), sum = vec3(0.0);
        for (int i = 0; i < ${beams}; i++) {
          vec3 to = uBeamFrom[i].xyz - p; float r = length(to); to /= r;
          float beam = pow(max(dot(normalize(-to.xz), vec2(sin(uBeamFrom[i].w), cos(uBeamFrom[i].w))), 0.0), 11.0);
          // It shines flat over the ground. What is right below it stays dark.
          beam *= exp(-to.y * to.y * 9.0);
          float shine = pow(max(normalize(to + eye).y, 0.0), 36.0);
          sum += uBeamLight[i] * beam * (to.y * 3.0 + shine * 1.4) / (10.0 + r * r);
        }
        return light + sum * light / (0.12 + dot(light, vec3(0.33)));
      }` : ''}
      /** Water that stands on the ground shows whatever is alive as well: that was drawn from below, by a camera on the other side of the mirror. */
      vec3 mirrored(vec3 light, float pool, vec2 at) {
        if (uWet * pool < 0.01 || at.y > 0.0) return light;
        float shine = 0.03 + 0.97 * pow(1.0 - sin(-at.y), 5.0);
${polish ? `
        // What is further above the floor is less sharp in it.
        vec4 seen = vec4(0.0); vec2 to = vec2(vUv.x, 1.0 - vUv.y); float rough = mix(0.018, 0.0012, smoothstep(0.35, 0.95, pool));
        for (int i = 0; i < 7; i++) { float k = float(i) / 6.0 * 2.0 - 1.0; seen += texture2D(uMirror, to + vec2(k * k * k * 0.35, k) * rough) * (1.0 - 0.6 * k * k); }
        seen /= 5.133;
        return light * (1.0 - min(seen.a, 1.0) * min(1.0, pool * (0.25 + 2.2 * shine))) + seen.rgb * pool * shine * 1.25;` : `
        float d = uEye / tan(-at.y);
        vec2 ripple = vec2(sin(d * 31.0 + uTime * 1.7) + sin(d * 53.0 - uTime * 2.3 + at.x * 60.0), sin(d * 23.0 - uTime * 1.3 + at.x * 40.0)) * uBend;
        vec4 seen = texture2D(uMirror, vec2(vUv.x, 1.0 - vUv.y) + ripple);
        return light * (1.0 - min(seen.a, 1.0) * pool) + seen.rgb * pool * shine;`}
      }`;
    this.back = sheetOf(/* glsl */ `
      ${view}
      void main() {
        vec2 at = lonlat(), uv = inside(at, uFrame);
        ${water && ripples ? `
        if (at.y < 0.0) {
          // Small waves, that get narrower and flatter the further away they are.
          float pool = texture2D(uWater, uv).r, d = uEye / tan(max(-at.y, 0.004)); vec2 p = vec2(sin(at.x), cos(at.x)) * d;
          float wave = sin(p.y * 2.9 + uTime * 1.5 + sin(p.x * 0.7 + uTime * 0.4) * 1.6) + 0.6 * sin(p.y * 6.1 - uTime * 2.1 + p.x * 1.1) + 0.4 * sin(p.x * 3.7 + p.y * 4.3 + uTime * 2.7);
          vec2 to = uv + vec2(0.35 * sin(p.y * 4.7 + p.x * 0.9 - uTime * 1.9), wave) * ${(ripples * RAD).toFixed(6)} / (uFrame.zw - uFrame.xy) * pool * smoothstep(0.0, 0.05, -at.y);
          uv = mix(uv, to, step(0.5, texture2D(uWater, to).r));
        }` : ''}
        vec3 light = place(uv);
        ${sky ? 'light = mix(light, unlogged(texture2D(uSkyPlate, inside(at, uSkyFrame)).rgb), smoothstep(0.985, 0.999, uv.y));' : ''}
        ${beams ? 'light = swept(light, at);' : ''}
        ${water ? 'light = mirrored(light, texture2D(uWater, uv).r, at);' : ''}
        gl_FragColor = vec4(light, 1.0);
      }`, this.uniforms);
    this.front = water ? null : sheetOf(/* glsl */ `
      ${view}
      void main() {
        vec2 at = lonlat(), uv = inside(at, uFrame);
        float near = texture2D(uPlate, uv).a;
        if (near < 0.01) discard;
        vec3 light = place(uv);
        ${ground ? 'vec4 ground = texture2D(uGround, uv); float pool = 1.0 - ground.a;' : isWet ? 'float pool = texture2D(uLayer0, uv).a;' : 'float pool = 0.0;'}
        ${lamps && ground ? 'if (at.y < 0.0) light += lit(at, vec4(ground.rgb * ground.rgb * ground.a, 1.0));' : ''}
        gl_FragColor = vec4(mirrored(light, pool, at), near);
      }`, this.uniforms, 'over');
  }

  /** Follows the camera. */
  see(camera: PerspectiveCamera, time: number): void {
    (this.uniforms.uUnproject as IUniform<Matrix4>).value.copy(camera.projectionMatrixInverse);
    (this.uniforms.uTurn as IUniform<Matrix4>).value.extractRotation(camera.matrixWorld);
    (this.uniforms.uTime as IUniform<number>).value = time % 97;
  }

  /** Whether any of the beams is on. */
  set isSwept(yes: boolean) {
    if (this.uniforms.uBeams) this.uniforms.uBeams.value = yes ? 1 : 0;
  }

  /** Whether the water has anything to show. */
  set isMirroring(yes: boolean) {
    (this.uniforms.uWet as IUniform<number>).value = yes ? 1 : 0;
  }

  drawBack(renderer: WebGLRenderer): void {
    this.back.draw(renderer);
  }

  drawFront(renderer: WebGLRenderer): void {
    this.front?.draw(renderer);
  }

  dispose(): void {
    for (const { value } of Object.values(this.uniforms)) if ((value as Texture | null)?.isTexture) (value as Texture).dispose();
    this.back.material.dispose();
    this.front?.material.dispose();
  }
}
