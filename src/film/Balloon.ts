import { AdditiveBlending, BufferGeometry, Color, DoubleSide, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial, ShaderMaterial, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { ease, pull, still, type Spring } from '../core/spring';
import { Glow } from './Glow';
import { tame } from './look';

const { cos, max, min, PI, sin, sqrt } = Math;
/** How wide it is at its widest, how high above the floor of the basket its mouth is, and how many strips of cloth it is sewn from. */
const [WIDE, MOUTH, STRIPS, ROWS] = [8.3, 4.28, 24, 22];
/** Its outline: how far out, and how high above the mouth, both as shares of WIDE. */
const LINE = [[0.172, 0], [0.30, 0.20], [0.485, 0.48], [0.68, 0.79], [0.845, 1.09], [0.955, 1.39], [1.0, 1.69], [0.978, 1.97], [0.885, 2.22], [0.725, 2.42], [0.515, 2.555], [0.27, 2.628], [0.0, 2.65]] as const;

/** A smooth line through all of these, at `t` from 0 to 1. */
function outline(t: number): readonly [number, number] {
  const u = t * (LINE.length - 1);
  const i = Math.min(LINE.length - 2, Math.floor(u));
  const f = u - i;
  const p = [i - 1, i, i + 1, i + 2].map((k) => LINE[Math.max(0, Math.min(LINE.length - 1, k))] as readonly [number, number]);
  const through = (k: 0 | 1): number => { const [a, b, c, d] = p.map((q) => q[k]) as [number, number, number, number]; return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3); };
  return [Math.max(0, through(0)), through(1)];
}

/** The cloth: between two seams it swells out a little. */
function cloth(): BufferGeometry {
  const [n, m, at, uv, faces]: [number, number, number[], number[], number[]] = [STRIPS * 7, 66, [], [], []];
  for (let j = 0; j <= m; j += 1) for (let i = 0; i <= n; i += 1) {
    const [r, h] = outline(j / m);
    const u = (i / n) * STRIPS;
    const swell = 1 + 0.030 * sqrt(max(0, sin((u % 1) * PI))) * min(1, (j / m) * 6);
    const a = (i / n) * PI * 2;
    at.push(sin(a) * r * swell * WIDE, MOUTH + h * WIDE, cos(a) * r * swell * WIDE);
    uv.push(u, (j / m) * ROWS);
  }
  for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) { const k = j * (n + 1) + i; faces.push(k, k + 1, k + n + 1, k + n + 1, k + 1, k + n + 2); }
  const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2));
  shape.setIndex(faces);
  shape.computeVertexNormals();
  return shape;
}

/** A hot-air balloon. Its cloth is thin: the evening sun shines through it, and when the burner roars, it glows from inside like a lamp. */
export class Balloon {
  readonly root = new Group();
  /** The basket, and whoever is in it. */
  readonly basket = new Group();
  readonly tall = MOUTH + 2.65 * WIDE;
  private readonly fire = { value: 0 };
  private readonly time = { value: 0 };
  private readonly flame: Mesh<BufferGeometry, ShaderMaterial>;
  private readonly glow = new Glow(new Color(1, 0.55, 0.18), 5.5, 0.15);
  /** It is heavy, and most of it is air: it takes its time. */
  private high: Spring = still(0);
  private readonly drift: [Spring, Spring] = [still(0), still(0)];
  private readonly goal = new Vector3();
  /** The way there: from where, to where, and how much of it is behind it. */
  private readonly way = { from: new Vector3(), to: new Vector3(), spent: 1, takes: 1 };
  private burns = 0;
  /** How strongly the burner is turned on. */
  burner = 0;

  constructor({ scene }: GLTF, sun: Vector3, sunlight: Color) {
    scene.traverse((part) => {
      if (!(part instanceof Mesh)) return;
      part.castShadow = part.receiveShadow = false;
      const from = part.material as MeshStandardMaterial;
      if (from.roughnessMap) from.aoMap = from.roughnessMap;
      tame(from, 8);
    });
    const skin = Object.assign(new MeshStandardMaterial(), { name: 'balloon', roughness: 0.46, metalness: 0, side: DoubleSide });
    skin.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { uFire: this.fire, uTime: this.time, uSunWay: { value: sun }, uSunlight: { value: sunlight } });
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime, uFire; varying vec2 vCloth; varying vec3 vOut;')
        .replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
          vCloth = uv; vOut = normalize(mat3(modelMatrix) * objectNormal);
          // Near its mouth the cloth is loose, and flutters.
          float loose = exp(-uv.y * 0.75);
          transformed += objectNormal * loose * (0.10 * sin(uTime * 3.1 + uv.x * 1.7) + 0.06 * sin(uTime * 5.3 - uv.x * 2.9) + uFire * 0.05 * sin(uTime * 23.0 + uv.x));
          transformed += objectNormal * 0.035 * sin(uTime * 0.9 + uv.x * 0.52 + uv.y * 0.4);`);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', /* glsl */ `#include <common>
          uniform float uFire; uniform vec3 uSunWay, uSunlight; varying vec2 vCloth; varying vec3 vOut; float seam;
          vec3 dyed(float k) {
            k = mod(k, 6.0);
            return k < 0.5 ? vec3(0.60, 0.028, 0.022) : k < 1.5 ? vec3(0.78, 0.20, 0.012) : k < 2.5 ? vec3(0.86, 0.52, 0.030) : k < 3.5 ? vec3(0.10, 0.36, 0.060) : k < 4.5 ? vec3(0.030, 0.17, 0.46) : vec3(0.19, 0.045, 0.30);
          }`)
        .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
          vec2 at = vCloth, wide = fwidth(at) * 0.75 + 0.0001;
          float strip = floor(at.x), row = floor(at.y);
          // A rainbow that winds round it, and a cream band above the mouth and round the crown.
          vec3 dye = dyed(floor(mod(strip + row, 24.0) / 2.0 + 0.01));
          float cream = max(1.0 - step(2.0, row), step(19.0, row));
          dye = mix(dye, vec3(0.80, 0.72, 0.56), cream);
          vec2 edge = min(fract(at), 1.0 - fract(at));
          // Along every seam runs a tape that carries the weight.
          seam = max(1.0 - smoothstep(0.020, 0.020 + wide.x, edge.x), (1.0 - smoothstep(0.012, 0.012 + wide.y, edge.y)) * 0.55);
          diffuseColor.rgb = dye * (1.0 - 0.45 * seam) * (0.93 + 0.07 * sin(strip * 7.3 + row * 3.1));`)
        .replace('#include <normal_fragment_maps>', /* glsl */ `#include <normal_fragment_maps>
          // It is gathered at the seams: small folds that get deeper towards them.
          float near = exp(-min(fract(vCloth.x), 1.0 - fract(vCloth.x)) * 7.0);
          float far_ = smoothstep(0.35, 0.08, max(fwidth(vCloth.y), fwidth(vCloth.x)));
          vec3 up = normalize(dFdy(vViewPosition));
          normal = normalize(normal + up * far_ * (0.16 * near * sin(vCloth.y * 31.0 + 2.0 * sin(vCloth.x * 3.0)) + 0.05 * sin(vCloth.y * 12.0 + vCloth.x * 5.0)));`)
        .replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
          // The sun that comes in on the other side, and what the burner adds. Two layers of cloth colour it.
          float lit = 0.035 + 0.13 * max(0.0, dot(-vOut, uSunWay));
          vec3 inside = uSunlight * lit * (1.0 - 0.55 * seam);
          float high = vCloth.y / ${ROWS.toFixed(1)};
          inside += vec3(7.5, 3.1, 0.75) * uFire * (0.85 * exp(-high * 4.2) + 0.16 * exp(-high * 1.1)) * (1.0 - 0.7 * seam);
          totalEmissiveRadiance += diffuseColor.rgb * inside;`);
    };
    tame(skin, 6);
    const envelope = new Mesh(cloth(), skin);
    envelope.frustumCulled = false;
    this.flame = this.burning();
    this.basket.add(scene, this.flame, this.glow.mesh);
    this.glow.mesh.position.set(0, 3.7, 0);
    this.root.add(this.basket, envelope);
  }

  /** The flame: blue where it begins, yellow where it ends, and never still. */
  private burning(): Mesh<BufferGeometry, ShaderMaterial> {
    const [n, m, at, uv, faces]: [number, number, number[], number[], number[]] = [18, 14, [], [], []];
    for (const x of [-0.17, 0.17]) {
      const first = at.length / 3;
      for (let j = 0; j <= m; j += 1) for (let i = 0; i <= n; i += 1) { const [t, a] = [j / m, (i / n) * PI * 2]; const r = 0.115 * (1 + 1.5 * t) * sqrt(max(0, 1 - t ** 2.6)); at.push(x * (1 - 0.6 * t) + sin(a) * r, 2.78 + t * 2.3, cos(a) * r); uv.push(a, t); }
      for (let j = 0; j < m; j += 1) for (let i = 0; i < n; i += 1) { const k = first + j * (n + 1) + i; faces.push(k, k + 1, k + n + 1, k + n + 1, k + 1, k + n + 2); }
    }
    const shape = new BufferGeometry().setAttribute('position', new Float32BufferAttribute(at, 3)).setAttribute('uv', new Float32BufferAttribute(uv, 2));
    shape.setIndex(faces);
    shape.computeVertexNormals();
    const mesh = new Mesh(shape, new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uFire: this.fire, uTime: this.time },
      vertexShader: 'uniform float uTime, uFire; varying vec2 vAt; varying float vEdge; void main() { vAt = uv; vec3 p = position; float t = uv.y; p.y = 2.78 + (p.y - 2.78) * (0.55 + 0.45 * uFire) * (1.0 + 0.10 * sin(uTime * 31.0)); p.xz += t * t * 0.10 * vec2(sin(uTime * 19.0 + t * 7.0), cos(uTime * 23.0 + t * 6.0)); vec4 at = modelViewMatrix * vec4(p, 1.0); vEdge = abs(dot(normalize(normalMatrix * normal), normalize(-at.xyz))); gl_Position = projectionMatrix * at; }',
      fragmentShader: 'uniform float uTime, uFire; varying vec2 vAt; varying float vEdge; void main() { float t = vAt.y; float lick = 0.7 + 0.3 * sin(uTime * 37.0 - t * 17.0 + sin(vAt.x * 3.0 + uTime * 11.0) * 1.6); vec3 colour = mix(vec3(0.10, 0.30, 2.0), vec3(4.6, 1.75, 0.30), smoothstep(0.03, 0.30, t)); gl_FragColor = vec4(colour * uFire * pow(vEdge, 1.6) * lick * (1.0 - smoothstep(0.55, 1.0, t)), 1.0); }',
    }));
    mesh.visible = false;
    mesh.renderOrder = 4;
    return mesh;
  }

  get place(): Vector3 { return this.root.position; }

  stand(at: Vector3): void {
    this.goal.copy(at);
    this.way.spent = this.way.takes;
    this.high = still(at.y);
    [this.drift[0], this.drift[1]] = [still(at.x), still(at.z)];
    this.root.position.copy(at);
    this.burner = 0;
  }

  /** Where the wind and the hot air take it, and how long that takes. */
  towards(at: Vector3, seconds: number): void {
    this.way.from.copy(this.goal);
    this.way.to.copy(at);
    [this.way.spent, this.way.takes] = [0, seconds];
  }

  /** Something on the basket, where it is now. */
  on(x: number, y: number, z: number): Vector3 {
    return this.basket.localToWorld(new Vector3(x, y, z));
  }

  hold(what: Object3D): void {
    this.basket.add(what);
  }

  update(dt: number, time: number): void {
    const { root, basket, goal, way, fire, drift } = this;
    if (way.spent < way.takes) {
      way.spent += dt;
      const t = min(1, way.spent / way.takes);
      goal.lerpVectors(way.from, way.to, t * t * t * (t * (t * 6 - 15) + 10));
    }
    this.time.value = time % 1000;
    this.burns = ease(this.burns, this.burner, this.burner > this.burns ? 14 : 9, dt);
    fire.value = this.burns < 0.01 ? 0 : this.burns * (0.90 + 0.07 * sin(time * 27) + 0.05 * sin(time * 41));
    this.flame.visible = fire.value > 0;
    this.glow.strength = fire.value * 0.5;
    const before = this.high.speed;
    this.high = pull(this.high, goal.y + 0.35 * sin(time * 0.31), 0.95, 1.0, dt);
    [drift[0], drift[1]] = [pull(drift[0], goal.x + 0.5 * sin(time * 0.17), 0.6, 1, dt), pull(drift[1], goal.z, 0.6, 1, dt)];
    root.position.set(drift[0].at, this.high.at, drift[1].at);
    root.rotation.y = 0.35 + 0.10 * sin(time * 0.07);
    // The basket hangs, and swings a little.
    const jerk = (this.high.speed - before) / max(dt, 1e-3);
    basket.rotation.set(0.018 * sin(time * 1.05) + 0.004 * jerk, 0, 0.022 * sin(time * 0.93 + 1) - drift[0].speed * 0.02);
  }
}
