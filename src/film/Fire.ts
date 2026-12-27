import { AdditiveBlending, Color, Group, LinearFilter, Mesh, PlaneGeometry, PointLight, ShaderMaterial, SRGBColorSpace, Vector3, type PerspectiveCamera, type Texture } from 'three';
import { ease } from '../core/spring';
import { Dust } from './Dust';

const { atan2, cos, max, random, sin, PI } = Math;
/** What studio/shots/firesheet.py lays out: pictures in rows of eight, and how large one of them is, in metres. */
const [SHOTS, PACE, WIDE, HIGH] = [64, 32, 0.72, 1.61];

/**
 * A little fire that burns for ever. Its flames were simulated (see studio/shots/campfire.py), and go round and round without a seam. It lights
 * whoever stands near it and the ground under it, throws a spark now and then, and gets smaller when there is water on it.
 */
export class Fire {
  readonly root = new Group();
  /** How much of it there is: 0 is out, and 1 is how it burns by itself. */
  strength = 1;
  private now = 1;
  private readonly flames: Mesh<PlaneGeometry, ShaderMaterial>;
  private readonly shine: Mesh<PlaneGeometry, ShaderMaterial>;
  private readonly bed: Mesh<PlaneGeometry, ShaderMaterial>;
  private readonly light = new PointLight(new Color(1, 0.48, 0.16), 0, 7, 1.6);
  readonly sparks = new Dust(-0.9, 220, new Color(9, 3.2, 0.6), 0.28);
  private due = 0;

  constructor(sheet: Texture, private readonly size = 1) {
    sheet.colorSpace = SRGBColorSpace;
    sheet.generateMipmaps = false;
    sheet.minFilter = LinearFilter;
    this.flames = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false,
      uniforms: { uSheet: { value: sheet }, uShot: { value: 0 }, uMuch: { value: 1 } },
      vertexShader: 'varying vec2 vAt; void main() { vAt = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: /* glsl */ `
        uniform sampler2D uSheet; uniform float uShot, uMuch; varying vec2 vAt;
        vec3 shot(float n, vec2 at) { n = mod(n, ${SHOTS}.0); vec2 cell = vec2(mod(n, 8.0), 7.0 - floor(n / 8.0)); vec3 c = texture2D(uSheet, (cell + clamp(at, 0.004, 0.996)) / 8.0).rgb; return -log(max(1.0 - min(c, 0.985), 0.015)); }
        void main() {
          // A small flame is not a large one that is thinner. It is the lower part of it, and shorter.
          vec2 at = vec2(0.5 + (vAt.x - 0.5) / mix(0.62, 1.0, min(uMuch, 1.0)), vAt.y);
          if (at.x < 0.0 || at.x > 1.0) discard;
          vec3 c = mix(shot(floor(uShot), at), shot(floor(uShot) + 1.0, at), fract(uShot));
          c *= smoothstep(0.03, 0.16, c.r);
          float all_ = max(c.r, 1e-4), left = 1.0 - min(uMuch, 1.0);
          c *= smoothstep(0.0, 1.0, (all_ - left * 0.7 * smoothstep(-0.1, 0.5, vAt.y)) / all_) * smoothstep(0.0, 0.25, uMuch);
          gl_FragColor = vec4(c * vec3(6.4, 4.9, 3.6), 1.0);
        }`,
    }));
    this.flames.renderOrder = 5;
    const glow = (wide: number, code: string): Mesh<PlaneGeometry, ShaderMaterial> => {
      const mesh = new Mesh(new PlaneGeometry(wide, wide), new ShaderMaterial({
        transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uOn: { value: 0 }, uTime: { value: 0 } },
        vertexShader: 'varying vec2 vAt; void main() { vAt = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: `uniform float uOn, uTime; varying vec2 vAt; float h(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); } void main() { float d = length(vAt); ${code} }`,
      }));
      mesh.rotation.x = -PI / 2;
      mesh.renderOrder = -1;
      return mesh;
    };
    this.shine = glow(5.2, 'gl_FragColor = vec4(vec3(1.0, 0.40, 0.10) * uOn * 0.34 * pow(max(0.0, 1.0 - d), 2.2), 1.0);');
    // Embers between the sticks, that go on glowing when there are no flames.
    this.bed = glow(0.80, 'vec2 q = vAt * 9.0; vec2 c = floor(q); float near = 9.0, e = 0.0; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) { vec2 n = c + vec2(float(i), float(j)); vec2 o = n + vec2(h(n), h(n + 7.7)) - q; float r = dot(o, o) * (2.0 + 9.0 * h(n + 3.1)); if (r < near) { near = r; e = h(n + 1.3); } } float b = exp(-near * 6.0) * step(0.35, e) * smoothstep(0.95, 0.10, d) * (0.6 + 0.4 * sin(uTime * (0.5 + e * 1.3) + e * 40.0)); gl_FragColor = vec4(vec3(2.6, 0.55, 0.06) * b * uOn, 1.0);');
    this.shine.position.y = 0.012;
    this.bed.position.y = 0.055;
    this.light.position.y = 0.5 * size;
    this.root.add(this.flames, this.shine, this.bed, this.light);
  }

  /** A shower of sparks. */
  crackle(many = 24): void {
    const { x, y, z } = this.root.position;
    for (let i = 0; i < many; i += 1) { const a = random() * PI * 2; this.sparks.throw(new Vector3(x + cos(a) * 0.12, y + 0.15 + random() * 0.4, z + sin(a) * 0.12), new Vector3(cos(a) * 0.5, 1.2 + random() * 1.6, sin(a) * 0.5), 1, 0.3, 0.007); }
  }

  /** The middle of its flames. */
  get middle(): Vector3 { return this.root.position.clone().add(new Vector3(0, 0.36 * this.size, 0)); }

  update(dt: number, time: number, camera: PerspectiveCamera, high: number, isCalm: boolean): void {
    this.now = ease(this.now, this.strength, 4.5, dt);
    const { now, flames, size } = this;
    const { x, z } = this.root.position;
    flames.visible = now > 0.02;
    const tall = HIGH * size * (0.30 + 0.70 * now);
    flames.scale.set(WIDE * 1.25 * size, tall, 1);
    flames.position.y = tall / 2 + 0.02;
    flames.rotation.y = atan2(camera.position.x - x, camera.position.z - z);
    const { uShot, uMuch } = flames.material.uniforms as Record<string, { value: number }>;
    uShot!.value = (time * PACE) % SHOTS;
    uMuch!.value = now;
    // It breathes. It never flashes.
    const breath = isCalm ? 1 : 1 + 0.10 * sin(time * 7.1) + 0.07 * sin(time * 11.3 + 1) + 0.05 * sin(time * 17.9 + 2);
    this.light.intensity = 9 * now * breath * size;
    this.light.position.x = isCalm ? 0 : 0.03 * sin(time * 8.3);
    const set = (mesh: Mesh<PlaneGeometry, ShaderMaterial>, on: number): void => { (mesh.material.uniforms.uOn as { value: number }).value = on; (mesh.material.uniforms.uTime as { value: number }).value = time; };
    set(this.shine, now * breath);
    set(this.bed, 0.10 + 0.9 * max(now, 0) ** 0.7);
    this.due += dt * 3.2 * now;
    while (this.due > 1) { this.due -= 1; this.crackle(1); }
    this.sparks.update(dt, high);
  }
}
