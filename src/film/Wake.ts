import { BufferGeometry, DynamicDrawUsage, Float32BufferAttribute, Mesh, ShaderMaterial, type BufferAttribute, type Color, type Vector3 } from 'three';

/** How many places it remembers, and for how many seconds. */
const [MANY, LASTS] = [72, 7];

/** What a boat leaves behind on the water: foam that spreads out, and two long waves that run away from it. */
export class Wake {
  readonly mesh: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly trail: { x: number; z: number; sx: number; sz: number; strong: number; born: number }[] = [];
  private last = 0;

  constructor(private readonly level: number, light: Color, private readonly wide = 1) {
    const geometry = new BufferGeometry();
    const make = (name: string, size: number): void => { geometry.setAttribute(name, new Float32BufferAttribute(new Float32Array(MANY * 2 * size), size).setUsage(DynamicDrawUsage)); };
    make('position', 3);
    make('how', 4);
    geometry.setIndex(Array.from({ length: MANY - 1 }, (_, i) => [i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2]).flat());
    this.mesh = new Mesh(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, side: 2, toneMapped: false, uniforms: { uLight: { value: light }, uTime: { value: 0 } },
      vertexShader: 'attribute vec4 how; varying vec4 vHow; varying vec3 vAt; void main() { vHow = how; vAt = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform vec3 uLight; uniform float uTime; varying vec4 vHow; varying vec3 vAt;
        float lump(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
        void main() {
          // vHow: across it (-1 to 1), how old (0 to 1), how strong, and how wide.
          float x = abs(vHow.x), old = vHow.y, n = lump(vAt.xz * 5.0) * 0.6 + lump(vAt.xz * 13.0 + uTime * 0.3) * 0.4;
          float foam = smoothstep(0.42 + old * 0.5, 0.75 + old * 0.4, n + 0.35 * (1.0 - x)) * smoothstep(0.42, 0.0, x) * (1.0 - old);
          float edge = exp(-pow((x - 0.86) * 9.0, 2.0)) * (0.35 + 0.65 * n) * pow(1.0 - old, 1.6);
          float solid = (foam * 0.62 + edge * 0.36) * vHow.z * smoothstep(0.0, 0.03, old);
          if (solid < 0.004) discard;
          gl_FragColor = vec4(uLight, solid);
        }`,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -1;
  }

  /** `at` is its stern, `way` where it is going, and `strong` how much water it moves. */
  update(time: number, at: Vector3, yaw: number, strong: number): void {
    const { trail, mesh } = this;
    if (time - this.last > LASTS / MANY || time < this.last) {
      this.last = time;
      trail.unshift({ x: at.x, z: at.z, sx: Math.cos(yaw), sz: -Math.sin(yaw), strong, born: time });
      if (trail.length > MANY) trail.pop();
    } else if (trail[0]) Object.assign(trail[0], { x: at.x, z: at.z, sx: Math.cos(yaw), sz: -Math.sin(yaw), strong });
    const [place, how] = [mesh.geometry.getAttribute('position') as BufferAttribute, mesh.geometry.getAttribute('how') as BufferAttribute];
    let any = false;
    for (let i = 0; i < MANY; i += 1) {
      const one = trail[Math.min(i, trail.length - 1)];
      if (!one) continue;
      const old = Math.min(1, Math.max(0, (time - one.born) / LASTS));
      const wide = this.wide * (0.55 + old * 3.4);
      const s = i < trail.length ? one.strong : 0;
      if (s > 0.02 && old < 1) any = true;
      for (const side of [-1, 1] as const) {
        const k = i * 2 + (side > 0 ? 1 : 0);
        place.setXYZ(k, one.x + one.sx * wide * side, this.level + 0.012, one.z + one.sz * wide * side);
        how.setXYZW(k, side, old, s, wide);
      }
    }
    place.needsUpdate = how.needsUpdate = true;
    (mesh.material.uniforms.uTime as { value: number }).value = time % 500;
    mesh.visible = any;
  }
}
