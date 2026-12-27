import { BufferAttribute, CatmullRomCurve3, Color, CylinderGeometry, DoubleSide, DynamicDrawUsage, Group, InstancedMesh, LatheGeometry, Matrix4, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, PlaneGeometry, Quaternion, SphereGeometry, TubeGeometry, Vector2, Vector3 } from 'three';
import { over, wait, type Script } from '../core/script';
import { clamp, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { cos, max, PI, random, sin } = Math;
const shine = <T extends MeshStandardMaterial>(m: T, much = 2.2): T => { tame(m, much); return m; };

/** A small flag with black and white squares on a stick. The cloth is only held at one side, and the rest of it does what the air wants. */
export class Flag {
  readonly root = new Group();
  private readonly cloth: Mesh;
  private wind = 0.35;
  private readonly hang: { at: Spring } = { at: still(0) };

  constructor(readonly size = 0.16) {
    const wood = shine(new MeshStandardMaterial({ color: new Color(0.42, 0.27, 0.13), roughness: 0.6 }));
    const stick = new Mesh(new CylinderGeometry(0.0035, 0.0040, size * 1.9, 10), wood);
    stick.position.y = size * 0.45;
    const [n, m] = [22, 14];
    const shape = new PlaneGeometry(size * 1.25, size * 0.86, n, m).translate(size * 0.625, 0, 0);
    const tone = new Float32Array(shape.attributes.position!.count * 3);
    shape.setAttribute('color', new BufferAttribute(tone, 3));
    const material = shine(new MeshStandardMaterial({ roughness: 0.85, side: DoubleSide }));
    // Six squares by four, sharp at any size.
    material.onBeforeCompile = (shader) => {
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vSquare;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSquare = uv;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vSquare;').replace('#include <color_fragment>', '#include <color_fragment>\nvec2 sq = vSquare * vec2(6.0, 4.0); vec2 fw = fwidth(sq); vec2 tri = clamp((abs(fract(sq * 0.5) - 0.5) - 0.25) / max(fw * 0.5, 1e-4), -1.0, 1.0); diffuseColor.rgb = mix(vec3(0.010), vec3(0.74, 0.73, 0.69), 0.5 + 0.5 * tri.x * tri.y);');
    };
    material.customProgramCacheKey = () => 'squares';
    this.cloth = new Mesh(shape, material);
    this.cloth.position.set(0.003, size * 0.96, 0);
    this.root.add(stick, this.cloth);
    this.root.traverse((part) => { part.castShadow = part.receiveShadow = true; part.frustumCulled = false; });
  }
  /** How much air it gets. */
  waves(much: number): void { this.wind = much; }

  update(dt: number, time: number): void {
    this.hang.at = pull(this.hang.at, this.wind, 7, 0.6, dt);
    const much = clamp(this.hang.at.at, 0, 1.4);
    const { size } = this;
    const at = this.cloth.geometry.attributes.position as BufferAttribute;
    const uv = this.cloth.geometry.attributes.uv as BufferAttribute;
    for (let i = 0; i < at.count; i += 1) {
      const [u, v] = [uv.getX(i), uv.getY(i)];
      const k = u ** 0.8;
      const wave = sin(u * 8.5 - time * (6 + 7 * much) + v * 1.2) * 0.12 + sin(u * 15 - time * (9 + 11 * much)) * 0.035;
      const fall = (1 - Math.min(1, much * 1.3)) * u * u * 0.55;
      at.setXYZ(i, size * 1.25 * u * (1 - 0.12 * k - 0.25 * fall), size * (0.86 * (v - 0.5) - fall), size * wave * k * (0.35 + much));
    }
    at.needsUpdate = true;
    this.cloth.geometry.computeVertexNormals();
  }
}

/** The cup for the winner: gold, with two handles, and so well polished that everybody can see themselves in it. */
export function cup(size = 0.16): Group {
  const all = new Group();
  const gold = shine(new MeshPhysicalMaterial({ color: new Color(1.0, 0.70, 0.24), metalness: 1, roughness: 0.16, side: DoubleSide }), 5);
  gold.envMapIntensity = 2.0;
  const line = [[0.0, 0.0], [0.30, 0.0], [0.31, 0.03], [0.27, 0.06], [0.12, 0.10], [0.065, 0.16], [0.06, 0.24], [0.09, 0.28], [0.06, 0.31], [0.12, 0.36], [0.26, 0.46], [0.34, 0.62], [0.37, 0.80], [0.38, 0.98], [0.405, 1.0], [0.39, 1.01], [0.36, 0.99], [0.34, 0.80], [0.30, 0.62], [0.20, 0.48], [0.0, 0.42]] as const;
  all.add(new Mesh(new LatheGeometry(line.map(([x, y]) => new Vector2(x * size, y * size)), 64), gold));
  for (const s of [1, -1]) all.add(new Mesh(new TubeGeometry(new CatmullRomCurve3([[0.355, 0.90], [0.50, 0.94], [0.58, 0.82], [0.53, 0.64], [0.38, 0.54], [0.28, 0.52]].map(([x, y]) => new Vector3(x! * s * size, y! * size, 0))), 40, 0.026 * size, 12), gold));
  all.traverse((part) => { part.castShadow = part.receiveShadow = true; part.frustumCulled = false; });
  return all;
}

const COLOURS = [new Color(0.72, 0.030, 0.018), new Color(0.86, 0.47, 0.015), new Color(0.030, 0.21, 0.60), new Color(0.045, 0.36, 0.09), new Color(0.50, 0.075, 0.45)];
/** Five balloons on their strings, tied to a post. Each pushes the others away and pulls at its knot. When one goes pop, there is soon another. */
export class Balloons {
  readonly root = new Group();
  private readonly all: { readonly ball: Group; readonly string: Mesh; readonly home: Vector3; at: Vector3; speed: Vector3; size: number; full: number }[] = [];
  private readonly bits: InstancedMesh;
  private readonly flying: { at: Vector3; speed: Vector3; spin: Vector3; life: number; tone: number }[] = [];

  constructor(readonly knot: Vector3, readonly size = 0.115) {
    const skin = (tone: Color): MeshPhysicalMaterial => { const m = shine(new MeshPhysicalMaterial({ color: tone, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.05, transparent: true, opacity: 0.93, side: DoubleSide })); m.emissive.copy(tone).multiplyScalar(0.16); return m; };
    const line = [[0, -1.24], [0.055, -1.26], [0.035, -1.19], [0.07, -1.15], [0.30, -0.95], [0.62, -0.62], [0.86, -0.22], [0.96, 0.18], [0.90, 0.56], [0.66, 0.88], [0.34, 1.05], [0, 1.10]] as const;
    const shape = new LatheGeometry(new CatmullRomCurve3(line.map(([x, y]) => new Vector3(x, y, 0))).getPoints(50).map(({ x, y }) => new Vector2(max(0, x), y)), 40);
    const thread = new MeshStandardMaterial({ color: new Color(0.7, 0.68, 0.62), roughness: 0.8 });
    const homes = [[-0.17, 0.62, 0.02], [0.13, 0.66, -0.06], [-0.02, 0.90, 0.02], [-0.25, 0.92, -0.10], [0.21, 0.95, 0.0]] as const;
    homes.forEach(([x, y, z], i) => {
      const ball = new Group();
      const mesh = new Mesh(shape, skin(COLOURS[i]!));
      mesh.castShadow = true;
      ball.add(mesh);
      const string = new Mesh(new CylinderGeometry(0.0012, 0.0012, 1, 5).translate(0, 0.5, 0), thread);
      this.root.add(ball, string);
      const home = knot.clone().add(new Vector3(x, y, z));
      this.all.push({ ball, string, home, at: home.clone(), speed: new Vector3(), size: size * (0.94 + 0.12 * ((i * 0.618) % 1)), full: 1 });
    });
    this.bits = new InstancedMesh(new PlaneGeometry(0.027, 0.017), Object.assign(new MeshStandardMaterial({ roughness: 0.7, side: DoubleSide })), 120);
    this.bits.instanceMatrix.setUsage(DynamicDrawUsage);
    this.bits.count = 0;
    this.root.add(this.bits);
    this.root.traverse((part) => { part.frustumCulled = false; });
  }
  /** Somebody has tied them up somewhere else. */
  moves(knot: Vector3): void { const by = knot.clone().sub(this.knot); this.knot.copy(knot); for (const one of this.all) { one.home.add(by); one.at.add(by); } }
  get middle(): Vector3 { return this.knot.clone().add(new Vector3(0, 0.80, 0)); }

  /** Pop! What was in it comes down in small pieces of paper. */
  *pops(sound: () => void): Script {
    const whole = this.all.filter((one) => one.full > 0.9);
    const one = whole[Math.floor(random() * whole.length)];
    if (!one) return;
    yield* over(0.22, (t) => { one.full = 1 + 0.28 * t; });
    sound();
    one.full = 0;
    this.confetti(one.at, 46);
    for (const other of this.all) if (other !== one) other.speed.add(other.at.clone().sub(one.at).normalize().multiplyScalar(0.9));
    yield* wait(1.5);
    yield* over(0.9, (t) => { one.full = t * (1 + 0.12 * sin(PI * t)); });
    one.full = 1;
  }
  confetti(at: Vector3, many: number): void {
    for (let i = 0; i < many; i += 1) this.flying.push({ at: at.clone(), speed: new Vector3(random() - 0.5, random() * 0.9, random() - 0.5).multiplyScalar(2.6), spin: new Vector3(random() * 14, random() * 14, random() * 6), life: 3.2 + random(), tone: Math.floor(random() * 5) });
    while (this.flying.length > 120) this.flying.shift();
  }
  nudge(right: number): void { for (const one of this.all) one.speed.x += right * (0.7 + 0.6 * random()); }

  update(dt: number, time: number): void {
    const step = Math.min(dt, 1 / 40);
    for (const [i, one] of this.all.entries()) {
      const wind = 0.10 * sin(time * 0.8 + i) + 0.05 * sin(time * 1.9 + i * 2);
      const force = one.home.clone().sub(one.at).multiplyScalar(9).add(new Vector3(wind, 0.05 * sin(time * 1.3 + i), 0.05 * cos(time * 0.9 + i)));
      for (const other of this.all) {
        if (other === one || other.full < 0.2) continue;
        const away = one.at.clone().sub(other.at);
        const near = (one.size * one.full + other.size * other.full) * 1.02 - away.length();
        if (near > 0) force.addScaledVector(away.normalize(), near * 90);
      }
      one.speed.addScaledVector(force, step).multiplyScalar(Math.exp(-1.7 * step));
      one.at.addScaledVector(one.speed, step);
      const pulls = one.at.clone().sub(this.knot);
      const s = max(0.001, one.size * one.full);
      one.ball.visible = one.full > 0.02;
      one.ball.position.copy(one.at);
      one.ball.scale.setScalar(s);
      one.ball.quaternion.setFromUnitVectors(UP, pulls.clone().normalize());
      const end = one.at.clone().addScaledVector(pulls.clone().normalize(), -1.22 * s);
      const long = end.clone().sub(this.knot);
      one.string.position.copy(this.knot);
      one.string.scale.set(1, max(0.01, long.length()), 1);
      one.string.quaternion.setFromUnitVectors(UP, long.normalize());
      one.string.visible = one.full > 0.02;
    }
    const m = new Matrix4();
    const q = new Quaternion();
    let k = 0;
    for (const bit of this.flying) {
      bit.life -= dt;
      if (bit.life <= 0) continue;
      bit.speed.multiplyScalar(Math.exp(-2.6 * dt));
      bit.speed.y -= 1.15 * dt;
      bit.at.addScaledVector(bit.speed, dt);
      if (bit.at.y < 0.006) { bit.at.y = 0.006; bit.speed.set(0, 0, 0); bit.spin.multiplyScalar(0); }
      const sway = new Vector3(sin(time * 5 + bit.spin.x) * 0.05, 0, cos(time * 4 + bit.spin.y) * 0.05).multiplyScalar(dt * (bit.at.y > 0.01 ? 4 : 0));
      bit.at.add(sway);
      q.setFromAxisAngle(bit.spin.lengthSq() ? bit.spin.clone().normalize() : UP, bit.spin.length() * bit.life);
      if (!bit.spin.lengthSq()) q.setFromAxisAngle(new Vector3(1, 0, 0), -PI / 2);
      this.bits.setMatrixAt(k, m.compose(bit.at, q, ONE.setScalar(clamp(bit.life * 2))));
      this.bits.setColorAt(k, COLOURS[bit.tone]!);
      k += 1;
    }
    for (let i = this.flying.length - 1; i >= 0; i -= 1) if (this.flying[i]!.life <= 0) this.flying.splice(i, 1);
    this.bits.count = k;
    this.bits.instanceMatrix.needsUpdate = true;
    if (this.bits.instanceColor) this.bits.instanceColor.needsUpdate = true;
  }
}
const UP = new Vector3(0, 1, 0);
const ONE = new Vector3(1, 1, 1);

/** What hangs at the nose of somebody who sleeps well: it grows, and it shrinks, with every breath. */
export class Bubble {
  readonly mesh: Mesh<SphereGeometry, MeshPhysicalMaterial>;
  private full = 1;
  constructor(private readonly size = 0.05) {
    this.mesh = new Mesh(new SphereGeometry(1, 32, 20), new MeshPhysicalMaterial({ color: new Color(0.75, 0.9, 1), roughness: 0.02, transparent: true, opacity: 0.20, specularIntensity: 1, clearcoat: 1, clearcoatRoughness: 0.02, iridescence: 1, iridescenceIOR: 1.5, depthWrite: false }));
    this.mesh.renderOrder = 5;
    this.mesh.frustumCulled = false;
  }
  /** Plop. */
  bursts(): void { this.full = 0; }
  *comes(seconds = 1): Script { yield* over(seconds, (t) => { this.full = t; }); }
  get isThere(): boolean { return this.full > 0.5; }
  at(place: Vector3, time: number): void {
    const s = this.size * this.full * (0.55 + 0.45 * sin(time * 1.9 - 0.6));
    this.mesh.visible = s > 0.002;
    this.mesh.scale.setScalar(max(s, 1e-4));
    this.mesh.position.copy(place).add(new Vector3(0, -s * 0.35, s * 0.85));
  }
}
