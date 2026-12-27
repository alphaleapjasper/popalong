import { BufferAttribute, BufferGeometry, CatmullRomCurve3, Color, DynamicDrawUsage, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { clamp } from '../core/spring';
import { tame } from './look';

const { cos, exp, max, PI, sin, sqrt } = Math;
/** Rings along the hose, and corners in every ring. */
const [RINGS, SIDES] = [150, 14];
const UP = new Vector3(0, 1, 0);

/**
 * A fire hose. Empty, it lies on the ground as flat as a ribbon. Water that comes in at one end makes it round, and a bulge runs along it to the
 * other end. Both ends go wherever somebody takes them.
 */
export class Pipeline {
  readonly mesh: Mesh<BufferGeometry, MeshStandardMaterial>;
  /** How far the water has come, from 0 to 1, and how hard it is pushed. */
  filled = 0;
  pressure = 0;
  private readonly at = new Float32Array(RINGS * (SIDES + 1) * 3);
  private readonly normal = new Float32Array(RINGS * (SIDES + 1) * 3);

  constructor(colour: Color, private readonly thick = 0.036) {
    const shape = new BufferGeometry();
    shape.setAttribute('position', new BufferAttribute(this.at, 3).setUsage(DynamicDrawUsage));
    shape.setAttribute('normal', new BufferAttribute(this.normal, 3).setUsage(DynamicDrawUsage));
    const [uv, faces]: [number[], number[]] = [[], []];
    for (let i = 0; i < RINGS; i += 1) for (let k = 0; k <= SIDES; k += 1) {
      uv.push(i / (RINGS - 1), k / SIDES);
      if (i < RINGS - 1 && k < SIDES) { const n = i * (SIDES + 1) + k; faces.push(n, n + 1, n + SIDES + 1, n + SIDES + 1, n + 1, n + SIDES + 2); }
    }
    shape.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
    shape.setIndex(faces);
    const cloth = new MeshStandardMaterial({ color: colour, roughness: 0.86 });
    cloth.name = 'hose';
    // Woven, with two stripes along it.
    cloth.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader.replace('void main() {', 'varying vec2 vWoven;\nvoid main() {\n  vWoven = uv;');
      shader.fragmentShader = shader.fragmentShader.replace('void main() {', 'varying vec2 vWoven;\nvoid main() {').replace('#include <color_fragment>', `#include <color_fragment>
        vec2 w = vec2(vWoven.x * 900.0, vWoven.y * 44.0); float far = clamp(fwidth(w.x) + fwidth(w.y) - 0.6, 0.0, 1.0);
        diffuseColor.rgb *= mix(0.72 + 0.42 * abs(sin(w.x + floor(w.y) * 1.57)) * abs(sin(w.y * 3.14159)), 0.92, far);
        float stripe = smoothstep(0.035, 0.025, abs(vWoven.y - 0.25)) + smoothstep(0.035, 0.025, abs(vWoven.y - 0.75));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.02, 0.05, 0.12), stripe * 0.8);`);
    };
    tame(cloth, 4);
    this.mesh = new Mesh(shape, cloth);
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
  }

  /** `points` are the middle of the hose, from where the water comes in to where it comes out. Whatever is lower than the hose is thick lies on the ground. */
  lay(points: readonly Vector3[], time: number): void {
    const { at, normal, filled, pressure, thick } = this;
    const line = new CatmullRomCurve3([...points], false, 'centripetal');
    line.arcLengthDivisions = 240;
    const [p, t, side, up] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
    for (let i = 0; i < RINGS; i += 1) {
      const u = i / (RINGS - 1);
      line.getPointAt(u, p);
      line.getTangentAt(u, t);
      side.crossVectors(UP, t).normalize();
      up.crossVectors(t, side).normalize();
      const front = (filled * 1.12 - u) / 0.06;
      const full = clamp(front) * (0.85 + 0.15 * pressure);
      const bulge = filled < 1 ? 0.45 * exp(-((front - 0.7) ** 2) * 1.6) : 0.035 * pressure * sin(time * 19 - u * 30);
      // The same cloth all round: what it is wide when it is flat, it is thick when it is full.
      const [wide, high] = [thick * (1.42 - 0.42 * full + bulge * 0.7), thick * (0.16 + 0.84 * full + bulge)];
      const low = max(p.y, high);
      const wags = filled > 0 && filled < 1.05 ? 0.012 * clamp(front) * sin(time * 26 - u * 40) * pressure : 0;
      for (let k = 0; k <= SIDES; k += 1) {
        const a = (k / SIDES) * 2 * PI;
        const [c, s] = [cos(a), sin(a)];
        const n = (i * (SIDES + 1) + k) * 3;
        const [w, h] = [c * wide + wags, s * high];
        [at[n], at[n + 1], at[n + 2]] = [p.x + side.x * w + up.x * h, low + side.y * w + up.y * h, p.z + side.z * w + up.z * h];
        const [x, y] = [c / wide, s / high];
        const long = sqrt(x * x + y * y);
        [normal[n], normal[n + 1], normal[n + 2]] = [(side.x * x + up.x * y) / long, (side.y * x + up.y * y) / long, (side.z * x + up.z * y) / long];
      }
    }
    for (const name of ['position', 'normal']) (this.mesh.geometry.getAttribute(name) as BufferAttribute).needsUpdate = true;
  }
}
