import { BufferGeometry, Color, DynamicDrawUsage, Float32BufferAttribute, NormalBlending, Points, ShaderMaterial, Vector3, type BufferAttribute } from 'three';

const { random } = Math;

/** Dust where there is no air: it does not hang about in clouds. Every grain flies in a clean arc, as a ball would, and falls straight back. */
export class Dust {
  readonly points: Points<BufferGeometry, ShaderMaterial>;
  private readonly at: Float32Array;
  private readonly speed: Float32Array;
  private readonly size: Float32Array;
  private next = 0;
  private alive = 0;

  constructor(private readonly gravity: number, private readonly most = 4200, colour = new Color(0.78, 0.755, 0.71), private readonly grain = 1) {
    this.at = new Float32Array(most * 3).fill(-9);
    this.speed = new Float32Array(most * 3);
    this.size = new Float32Array(most);
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(this.at, 3).setUsage(DynamicDrawUsage));
    geometry.setAttribute('size', new Float32BufferAttribute(this.size, 1).setUsage(DynamicDrawUsage));
    // three.js copies what it is given. These have to be the same numbers.
    (geometry.getAttribute('position') as BufferAttribute).array = this.at;
    (geometry.getAttribute('size') as BufferAttribute).array = this.size;
    this.points = new Points(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: NormalBlending, toneMapped: false, uniforms: { uColour: { value: colour }, uHigh: { value: 700 } },
      vertexShader: 'attribute float size; uniform float uHigh; varying float vSolid; void main() { vec4 at = modelViewMatrix * vec4(position, 1.0); float wide = size * projectionMatrix[1][1] * uHigh / -at.z; gl_PointSize = max(wide, 1.3); vSolid = min(1.0, wide * wide / 1.7) * step(0.0, position.y) * (size > 0.03 ? 0.20 : 0.95); gl_Position = projectionMatrix * at; }',
      fragmentShader: 'uniform vec3 uColour; varying float vSolid; void main() { vec2 p = gl_PointCoord * 2.0 - 1.0; float d = dot(p, p); if (d > 1.0 || vSolid <= 0.0) discard; gl_FragColor = vec4(uColour * (0.82 + 0.35 * p.x), vSolid * (1.0 - d)); }',
    }));
    this.points.frustumCulled = false;
    this.points.renderOrder = 4;
  }

  /** Throws up a handful. `stray` is how much they differ from each other. */
  throw(from: Vector3, speed: Vector3, many: number, stray: number, large = 0.03): void {
    for (let i = 0; i < many; i += 1) {
      const k = this.next;
      this.next = (this.next + 1) % this.most;
      const share = 0.45 + 0.75 * random();
      this.at.set([from.x + (random() - 0.5) * 0.14, Math.max(0.004, from.y + random() * 0.03), from.z + (random() - 0.5) * 0.14], k * 3);
      this.speed.set([speed.x * share + (random() - 0.5) * stray, speed.y * share * (0.6 + 0.6 * random()) + random() * stray * 0.35, speed.z * share + (random() - 0.5) * stray], k * 3);
      // Most of it is a veil of very fine dust, and in it there are a few crumbs.
      this.size[k] = this.grain * (random() < 0.4 ? large * (2.2 + random() * 3.4) : 0.005 + random() * 0.011);
    }
    this.alive = 6;
  }

  /** All round a place, as when somebody lands there. */
  ring(at: Vector3, strong: number, many: number): void {
    const way = new Vector3();
    for (let i = 0; i < many; i += 1) {
      const a = (i / many) * Math.PI * 2 + random();
      this.throw(at, way.set(Math.cos(a) * strong, strong * (0.35 + random() * 0.5), Math.sin(a) * strong), 5, strong * 0.35, 0.026);
    }
  }

  update(dt: number, high: number): void {
    (this.points.material.uniforms.uHigh as { value: number }).value = high / 2;
    this.points.visible = this.alive > 0;
    if (this.alive <= 0) return;
    this.alive -= dt;
    const { at, speed, gravity } = this;
    for (let i = 0; i < this.most; i += 1) {
      const y = i * 3 + 1;
      if ((at[y] as number) < 0) continue;
      speed[y] = (speed[y] as number) - gravity * dt;
      for (let k = 0; k < 3; k += 1) at[i * 3 + k] = (at[i * 3 + k] as number) + (speed[i * 3 + k] as number) * dt;
      if ((at[y] as number) < 0) at[y] = -9;
    }
    const { geometry } = this.points;
    (geometry.getAttribute('position') as BufferAttribute).needsUpdate = true;
    (geometry.getAttribute('size') as BufferAttribute).needsUpdate = true;
  }
}
