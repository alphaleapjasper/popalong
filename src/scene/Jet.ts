import { BufferAttribute, BufferGeometry, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { clamp } from '../core/spring';

const ALONG = 34;
const AROUND = 9;

/** A long thin sleeve. Where it goes is worked out on the graphics chip, so that it can move every frame. */
function sleeve(): BufferGeometry {
  const place: number[] = [];
  const faces: number[] = [];
  for (let i = 0; i <= ALONG; i += 1)
    for (let j = 0; j <= AROUND; j += 1) {
      place.push(i / ALONG, (j / AROUND) * Math.PI * 2, 0);
      if (i < ALONG && j < AROUND) {
        const k = i * (AROUND + 1) + j;
        faces.push(k, k + 1, k + AROUND + 1, k + 1, k + AROUND + 2, k + AROUND + 1);
      }
    }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(place), 3));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(place.length), 3));
  geometry.setIndex(faces);
  return geometry;
}

const SHAPE = /* glsl */ `
uniform vec3 uFrom;
uniform vec3 uTo;
uniform float uArc;
uniform float uHead;
uniform float uTail;
uniform float uWide;
uniform float uFlow;
varying float vAlong;
varying float vRound;
vec3 onArc(float s) { return mix(uFrom, uTo, s) + vec3(0.0, uArc * 4.0 * s * (1.0 - s), 0.0); }
`;

const PLACE = /* glsl */ `
  float s = mix(uTail, uHead, position.x);
  float a = position.y;
  vec3 middle = onArc(s);
  vec3 along = normalize(onArc(s + 0.02) - onArc(s - 0.02));
  vec3 side = normalize(cross(along, vec3(0.0, 1.0, 0.001)));
  vec3 above = cross(side, along);
  // Narrow at the nozzle, wider as it falls, with lumps running along it, and a round end at each side.
  float ends = sqrt(clamp(position.x * 26.0, 0.0, 1.0)) * sqrt(clamp((1.0 - position.x) * 14.0, 0.0, 1.0));
  float lumps = 1.0 + 0.2 * sin(s * 34.0 - uFlow * 26.0) + 0.12 * sin(s * 71.0 - uFlow * 41.0 + a);
  float r = uWide * (0.42 + 0.7 * s) * lumps * ends;
  vec3 out_ = side * cos(a) + above * sin(a);
`;

/** A stream of water, from a nozzle to wherever it is pointed. */
export class Jet {
  readonly mesh: Mesh<BufferGeometry, MeshStandardMaterial>;
  readonly from = new Vector3();
  readonly to = new Vector3();
  /** How high the middle of it rises above a straight line. */
  arc = 0.5;
  wide = 0.05;
  on = false;
  private head = 0;
  private tail = 0;
  private readonly uniforms = { uFrom: { value: this.from }, uTo: { value: this.to }, uArc: { value: 0.5 }, uHead: { value: 0 }, uTail: { value: 0 }, uWide: { value: 0.05 }, uFlow: { value: 0 } };

  constructor() {
    const material = new MeshStandardMaterial({ color: '#a9bfc8', roughness: 0.06, envMapIntensity: 1.5, transparent: true });
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.uniforms);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${SHAPE}`)
        .replace('#include <beginnormal_vertex>', `${PLACE}\nvec3 objectNormal = out_;`)
        .replace('#include <begin_vertex>', 'vec3 transformed = middle + out_ * r;\nvAlong = s;\nvRound = a;');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float uFlow;\nvarying float vAlong;\nvarying float vRound;')
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
          // Streaks of foam, rushing along it.
          float streak = sin(vRound * 3.0 + sin(vAlong * 9.0) * 2.0) * 0.5 + 0.5;
          float run = sin(vAlong * 46.0 - uFlow * 30.0 + vRound * 2.0) * 0.5 + 0.5;
          float foam = smoothstep(0.3, 0.95, streak * run + vAlong * 0.35);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.93, 0.95, 0.96), foam);
          // The further it goes, the more holes the air tears in it.
          float torn = sin(vAlong * 83.0 - uFlow * 37.0 + vRound * 4.0) * sin(vAlong * 31.0 - uFlow * 21.0 - vRound * 3.0);
          diffuseColor.a = mix(0.5, 0.96, foam) * smoothstep(-0.9 + 1.5 * vAlong, 0.1 + vAlong, torn + 0.75);`,
        );
    };
    material.customProgramCacheKey = () => 'jet';
    this.mesh = new Mesh(sleeve(), material);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.renderOrder = 3;
  }

  /** How much of it has got there, from 0 to 1. Whatever is at the end only gets wet once this is 1. */
  get reached(): number {
    return this.head;
  }

  get isRunning(): boolean {
    return this.on || this.mesh.visible;
  }

  update(dt: number): void {
    const far = Math.max(0.3, this.from.distanceTo(this.to));
    const rate = (dt * 4.2) / far;
    if (this.on) {
      this.tail = 0;
      this.head = clamp(this.head + rate);
    } else {
      this.tail = clamp(this.tail + rate);
      if (this.tail >= this.head) this.head = this.tail = 0;
    }
    this.mesh.visible = this.head > this.tail + 0.001;
    const { uArc, uHead, uTail, uWide, uFlow } = this.uniforms;
    [uArc.value, uHead.value, uTail.value, uWide.value] = [this.arc, this.head, this.tail, this.wide];
    uFlow.value = (uFlow.value + dt) % 600;
  }

  dispose(): void {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    this.mesh.removeFromParent();
  }
}
