import { BufferAttribute, BufferGeometry, Color, DynamicDrawUsage, Mesh, NormalBlending, ShaderMaterial, Vector3 } from 'three';

const { cos, hypot, max, min, random, sin } = Math;
const G = 9.81;
/** How many slices of the jet there are, and how many leave the gun in a second. */
const [MOST, RATE] = [260, 110];

/** How far up a gun has to point so that water of this speed comes down at a place, in radians. The lower of the two ways there are. Null if it is out of reach. */
export function aimed(from: Vector3, to: Vector3, speed: number): number | null {
  const [far, high] = [hypot(to.x - from.x, to.z - from.z), to.y - from.y];
  const v2 = speed * speed;
  const root = v2 * v2 - G * (G * far * far + 2 * high * v2);
  return root < 0 ? null : Math.atan2(v2 - Math.sqrt(root), G * far);
}

interface Slice { readonly at: Vector3; readonly speed: Vector3; age: number; readonly number: number; readonly isFirst: boolean; gone: boolean }

/**
 * Water from a gun. Every slice of it flies by itself, exactly as it was sent off, so the jet bends when the gun moves. On its way it spreads,
 * tears, and turns into drops.
 */
export class Hose {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly slices: Slice[] = [];
  private readonly at = new Float32Array(MOST * 2 * 3);
  private readonly how = new Float32Array(MOST * 2 * 4);
  private late = 0;
  private count = 0;
  private wasOn = false;
  isOn = false;

  /** `ends` says whether a slice has reached something, and what happens then. */
  constructor(sunlight: Color, sky: Color, private readonly ends: (at: Vector3, speed: Vector3) => boolean) {
    const shape = new BufferGeometry();
    shape.setAttribute('position', new BufferAttribute(this.at, 3).setUsage(DynamicDrawUsage));
    shape.setAttribute('how', new BufferAttribute(this.how, 4).setUsage(DynamicDrawUsage));
    const faces: number[] = [];
    for (let i = 0; i + 1 < MOST; i += 1) { const k = i * 2; faces.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); }
    shape.setIndex(faces);
    this.mesh = new Mesh(shape, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: NormalBlending, toneMapped: false, side: 2,
      uniforms: { uSun: { value: sunlight }, uSky: { value: sky } },
      // how: from side to side, how far along the water itself, how old it is, and whether there is any.
      vertexShader: 'attribute vec4 how; varying vec4 vHow; void main() { vHow = how; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform vec3 uSun, uSky; varying vec4 vHow;
        float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
        void main() {
          float side = abs(vHow.x), torn = smoothstep(0.05, 0.95, vHow.z);
          // Long threads, that break up into clumps.
          float thread = noise(vec2(vHow.x * 5.0 + 9.0, vHow.y * 0.9)) * 0.55 + noise(vec2(vHow.x * 13.0, vHow.y * 2.3 + 4.0)) * 0.30 + noise(vec2(vHow.x * 27.0, vHow.y * 6.0)) * 0.15;
          float body = 1.0 - smoothstep(mix(0.72, 0.15, torn), 1.0, side + (thread - 0.5) * mix(0.5, 1.5, torn));
          float solid = body * mix(0.96, smoothstep(0.30, 0.72, thread) * 0.62, torn) * vHow.w;
          if (solid < 0.01) discard;
          // It is lit from behind us, and white all through, because there is so much air in it.
          float round = sqrt(max(0.0, 1.0 - side * side));
          vec3 light = uSun * (0.30 + 0.50 * round) * (0.55 + 0.75 * thread) + uSky * (0.55 + 0.3 * thread);
          gl_FragColor = vec4(light, solid);
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5;
    this.mesh.visible = false;
  }

  /** Drops that have come loose: where one is, and how fast it goes. Null while there is no water. */
  drop(): { readonly at: Vector3; readonly speed: Vector3; readonly age: number } | null {
    const some = this.slices.filter(({ gone, age }) => !gone && age > 0.12);
    return some[Math.floor(random() * some.length)] ?? null;
  }

  update(dt: number, from: Vector3, way: Vector3, speed: number, eye: Vector3): void {
    const { slices } = this;
    for (const slice of slices) {
      slice.age += dt;
      if (slice.gone) continue;
      slice.at.addScaledVector(slice.speed, dt).y -= (G * dt * dt) / 2;
      slice.speed.y -= G * dt;
      if (this.ends(slice.at, slice.speed)) slice.gone = true;
    }
    if (this.isOn) {
      this.late += dt * RATE;
      const many = Math.floor(this.late);
      this.late -= many;
      for (let i = 0; i < many; i += 1) {
        // Those that left a moment ago are already on their way. No gun is quite steady.
        const ago = ((many - 1 - i) + this.late) / RATE;
        const sent = way.clone().multiplyScalar(speed * (1 + 0.012 * sin(this.count * 0.21) + (random() - 0.5) * 0.010));
        slices.push({ at: from.clone().addScaledVector(sent, ago), speed: sent, age: ago, number: this.count, isFirst: !this.wasOn && i === 0, gone: false });
        this.count += 1;
      }
    }
    this.wasOn = this.isOn;
    while (slices.length > MOST || (slices[0]?.gone && slices[0].age > 0.1)) slices.shift();
    this.draw(eye);
  }

  private draw(eye: Vector3): void {
    const { slices, at, how, mesh } = this;
    mesh.visible = slices.some(({ gone }) => !gone);
    if (!mesh.visible) return;
    const [along, across] = [new Vector3(), new Vector3()];
    for (let i = 0; i < MOST; i += 1) {
      const slice = slices[min(i, slices.length - 1)] as Slice;
      const wide = 0.030 + max(0, slice.age - 0.02) * 0.26;
      along.copy(slice.speed).normalize();
      across.copy(eye).sub(slice.at).cross(along).normalize().multiplyScalar(wide);
      const there = i < slices.length && !slice.gone ? min(1, slice.age * 60) : 0;
      for (const side of [0, 1]) {
        const k = i * 2 + side;
        const s = side ? 1 : -1;
        at.set([slice.at.x + across.x * s, slice.at.y + across.y * s, slice.at.z + across.z * s], k * 3);
        how.set([s, slice.number * 0.34, slice.age, slice.isFirst ? 0 : there], k * 4);
      }
    }
    for (const name of ['position', 'how']) (mesh.geometry.getAttribute(name) as BufferAttribute).needsUpdate = true;
  }
}

/** Which way a gun points that is turned so far round and so far up. */
export const pointing = (yaw: number, pitch: number, into = new Vector3()): Vector3 => into.set(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch));
