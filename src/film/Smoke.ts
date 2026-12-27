import { DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NormalBlending, PlaneGeometry, ShaderMaterial, Vector3, type Color, type PerspectiveCamera, type Texture } from 'three';
import { HAZE } from './look';

/** Pictures of the burst of smoke, in rows of eight. */
const [ACROSS, SHOTS] = [8, 64];

export interface Puff {
  readonly at: Vector3;
  readonly speed: Vector3;
  /** Metres, now and in the end. */
  readonly from: number;
  readonly to: number;
  readonly life: number;
  readonly dense: number;
  /** How much of the fire is still in it. */
  heat: number;
  /** How strongly the air holds it back. */
  readonly drag: number;
  readonly rises: number;
  age: number;
  turn: number;
  readonly spin: number;
  readonly seed: number;
  size: number;
}

export interface SmokeLight {
  readonly sun: Vector3;
  readonly sunlight: Color;
  readonly sky: Color;
  readonly ground: Color;
  /** Where the fire is, and how much light it gives. */
  readonly fire: Vector3;
  readonly firelight: Color;
}

/** Great clouds of simulated smoke. Each puff knows how it looks with light from every side, so the sun and the fire can light it as they please. */
export class Smoke {
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>;
  readonly puffs: Puff[] = [];
  private readonly data: InstancedBufferAttribute;
  private readonly more: InstancedBufferAttribute;
  wind = new Vector3(-3.2, 0.25, 0);
  floor = 0;
  /** How much slow eddies push it about. */
  eddies = 1;

  constructor(one: Texture, two: Texture, light: SmokeLight, haze: { readonly value: Color }, far: { readonly value: number }, private readonly most = 560) {
    const geometry = new InstancedBufferGeometry();
    const plane = new PlaneGeometry(1, 1);
    geometry.index = plane.index;
    geometry.setAttribute('position', plane.getAttribute('position'));
    geometry.setAttribute('uv', plane.getAttribute('uv'));
    this.data = new InstancedBufferAttribute(new Float32Array(most * 4), 4).setUsage(DynamicDrawUsage);
    this.more = new InstancedBufferAttribute(new Float32Array(most * 4), 4).setUsage(DynamicDrawUsage);
    geometry.setAttribute('where', this.data);
    geometry.setAttribute('how', this.more);
    this.mesh = new Mesh(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: NormalBlending, toneMapped: false,
      uniforms: { uOne: { value: one }, uTwo: { value: two }, uSun: { value: light.sun }, uSunlight: { value: light.sunlight }, uSky: { value: light.sky }, uGround: { value: light.ground }, uFire: { value: light.fire }, uFirelight: { value: light.firelight }, uHaze: haze, uHazeFar: far, uFloor: { value: 0 } },
      vertexShader: /* glsl */ `
        attribute vec4 where, how;
        varying vec2 vA, vB, vCell; varying float vMix, vSolid, vHeat, vFar; varying vec3 vSun, vUp, vFire; varying float vNear, vHigh;
        uniform vec3 uSun, uFire; uniform float uFloor;
        void main() {
          // where: its middle and its size. how: how far along it is, how solid, how hot, and how it is turned.
          float shot = clamp(how.x, 0.0, 0.999) * ${(SHOTS - 1).toFixed(1)};
          float a = floor(shot), b = min(a + 1.0, ${(SHOTS - 1).toFixed(1)});
          vMix = shot - a; vSolid = how.y; vHeat = how.z;
          float flip = fract(how.w * 0.159155 * 7.0) > 0.5 ? -1.0 : 1.0;
          vec2 cell = (uv - 0.5) * 0.985 + 0.5; vCell = uv;
          cell.x = flip > 0.0 ? cell.x : 1.0 - cell.x;
          vA = (vec2(mod(a, ${ACROSS}.0), ${ACROSS - 1}.0 - floor(a / ${ACROSS}.0)) + cell) / ${ACROSS}.0;
          vB = (vec2(mod(b, ${ACROSS}.0), ${ACROSS - 1}.0 - floor(b / ${ACROSS}.0)) + cell) / ${ACROSS}.0;
          float c = cos(how.w), s = sin(how.w);
          vec2 corner = position.xy * where.w; corner = vec2(corner.x * c - corner.y * s, corner.x * s + corner.y * c);
          vec4 middle = viewMatrix * vec4(where.xyz, 1.0);
          // Light comes from somewhere in the world, but the pictures are turned: so the light is turned the other way.
          mat3 seen = mat3(viewMatrix);
          mat3 back = mat3(c * flip, -s, 0.0, s * flip, c, 0.0, 0.0, 0.0, 1.0);
          vSun = back * (seen * uSun); vUp = back * (seen * vec3(0.0, 1.0, 0.0));
          vec3 to = uFire - where.xyz; vNear = 1.0 / (1.0 + dot(to, to) / 1900.0); vFire = back * (seen * normalize(to));
          middle.xy += corner; vFar = length(middle.xyz);
          vHigh = (where.y + dot(vec3(corner, 0.0), seen * vec3(0.0, 1.0, 0.0)) - uFloor) / (where.w * 0.16 + 0.01);
          gl_Position = projectionMatrix * middle;
        }`,
      fragmentShader: /* glsl */ `
        ${HAZE}
        uniform sampler2D uOne, uTwo; uniform vec3 uSunlight, uSky, uGround, uFirelight;
        varying vec2 vA, vB, vCell; varying float vMix, vSolid, vHeat, vFar, vNear, vHigh; varying vec3 vSun, vUp, vFire;
        float from(vec3 way, vec3 plus, vec3 minus) { vec3 w = way * way; return dot(w, mix(minus, plus, step(0.0, way))); }
        void main() {
          vec4 one = mix(texture2D(uOne, vA), texture2D(uOne, vB), vMix), two = mix(texture2D(uTwo, vA), texture2D(uTwo, vB), vMix);
          // Late in its life a puff is wider than its picture. Nobody may see where that ends.
          vec2 rim = min(vCell, 1.0 - vCell);
          float solid = one.a * vSolid * smoothstep(0.0, 1.0, vHigh) * smoothstep(0.0, 0.11, min(rim.x, rim.y));
          if (solid < 0.004) discard;
          // Right, above and in front; left, below and behind.
          vec3 plus = vec3(one.r, one.b, two.g), minus = vec3(one.g, two.r, two.b);
          float all = dot(plus + minus, vec3(1.0 / 6.0));
          vec3 light = uSunlight * pow(from(vSun, plus, minus), 1.25) * 0.55;
          light += uSky * pow(mix(all, from(vUp, plus, minus), 0.75), 1.3) * 1.25 + uGround * mix(all, from(-vUp, plus, minus), 0.7) * all;
          light += uFirelight * vNear * (from(vFire, plus, minus) * 0.85 + all * 0.35);
          light += vec3(1.0, 0.36, 0.08) * vHeat * vHeat * (0.25 + 1.9 * all * all) * 15.0;
          gl_FragColor = vec4(hazed(light, vFar), solid);
        }`,
    }));
    this.mesh.frustumCulled = false;
    geometry.instanceCount = 0;
  }

  add(puff: Partial<Puff> & Pick<Puff, 'at' | 'speed' | 'from' | 'to' | 'life'>): void {
    if (this.puffs.length >= this.most) this.puffs.shift();
    this.puffs.push({ dense: 1, heat: 0, drag: 0.5, rises: 0, age: 0, turn: Math.random() * 6.283, spin: (Math.random() - 0.5) * 0.24, seed: Math.random() * 100, size: puff.from, ...puff });
  }

  update(dt: number, camera: PerspectiveCamera): void {
    const { puffs, wind, data, more } = this;
    for (const p of puffs) {
      p.age += dt;
      const t = p.age / p.life;
      const hold = Math.exp(-p.drag * dt);
      p.speed.sub(wind).multiplyScalar(hold).add(wind);
      p.speed.y += p.rises * dt * Math.exp(-p.age * 0.35);
      // Slow, wide eddies push neighbours the same way.
      const [x, y, s] = [p.at.x * 0.02, p.at.y * 0.02, p.age * 0.35 + p.seed * 0.02];
      p.speed.x += Math.sin(y * 3.1 + s) * 1.5 * this.eddies * dt;
      p.speed.y += Math.cos(x * 2.7 + s * 1.3) * 1.2 * this.eddies * dt;
      p.at.addScaledVector(p.speed, dt);
      const low = this.floor + p.size * 0.16;
      if (p.at.y < low) { p.at.y = low; p.speed.y = Math.abs(p.speed.y) * 0.1; }
      p.turn += p.spin * dt;
      p.heat *= Math.exp(-dt * 1.7);
      p.size = p.from + (p.to - p.from) * (1 - Math.exp(-t * 3.2)) * 1.04;
    }
    for (let i = puffs.length - 1; i >= 0; i -= 1) if ((puffs[i] as Puff).age > (puffs[i] as Puff).life) puffs.splice(i, 1);
    const eye = camera.position;
    puffs.sort((a, b) => b.at.distanceToSquared(eye) - a.at.distanceToSquared(eye));
    puffs.forEach((p, i) => {
      const t = p.age / p.life;
      data.setXYZW(i, p.at.x, p.at.y, p.at.z, p.size);
      more.setXYZW(i, 0.05 + 0.95 * Math.sqrt(t), p.dense * Math.min(1, p.age / 0.18) * (1 - Math.max(0, (t - 0.45) / 0.55) ** 1.5), p.heat, p.turn);
    });
    data.needsUpdate = more.needsUpdate = true;
    this.mesh.geometry.instanceCount = puffs.length;
    this.mesh.visible = puffs.length > 0;
    (this.mesh.material.uniforms.uFloor as { value: number }).value = this.floor;
  }
}
