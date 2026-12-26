import { CatmullRomCurve3, Float32BufferAttribute, Group, Mesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { atan2, cos, max, min, PI, sign, sin, sqrt } = Math;
const near = (a: number): number => atan2(sin(a), cos(a));

/** An old sailing boat of nine metres. The wind decides where its sails are and how far it leans over, and small waves lift it. */
export class Boat {
  readonly root = new Group();
  private readonly body = new Group();
  private swing: Object3D | null = null;
  private jib: Object3D | null = null;
  /** Which side its sails are blown to (-1 to 1), and how much they flap. */
  private readonly cloth = { uSide: { value: 1 }, uFlaps: { value: 0.2 }, uTime: { value: 0 } };
  private yaw = 0;
  private boom: Spring = still(0.4);
  private heel: Spring = still(0);
  private nod: Spring = still(0);
  private lift = 0;
  speed = 0;
  private veer = 0;
  /** Where the wind goes, in metres a second. */
  readonly wind = new Vector3(-1.4, 0, -4.2);
  gust = 1;
  readonly tall = 5.8;

  constructor({ scene }: GLTF) {
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      if (material.roughnessMap) material.aoMap = material.roughnessMap;
      if (material.name.startsWith('sail')) this.hang(o, material);
      tame(material, 4);
    });
    this.swing = scene.getObjectByName('swing') ?? null;
    this.jib = scene.getObjectByName('jib') ?? null;
    this.body.add(scene);
    this.root.add(this.body);
  }

  /** Its sails are cloth. In a file every number is packed; the wind needs to know where the middle of the boat is. */
  private hang(mesh: Mesh, material: MeshStandardMaterial): void {
    mesh.updateMatrix();
    const [from, loose, normal] = [mesh.geometry.getAttribute('position'), mesh.geometry.getAttribute('_loose'), mesh.geometry.getAttribute('normal')];
    const [at, up] = [new Float32Array(from.count * 3), new Float32Array(from.count * 3)];
    const v = new Vector3();
    for (let i = 0; i < from.count; i += 1) { v.fromBufferAttribute(from, i).applyMatrix4(mesh.matrix).toArray(at, i * 3); v.fromBufferAttribute(normal, i).toArray(up, i * 3); }
    mesh.geometry.setAttribute('position', new Float32BufferAttribute(at, 3));
    mesh.geometry.setAttribute('normal', new Float32BufferAttribute(up, 3));
    if (!loose) mesh.geometry.setAttribute('_loose', new Float32BufferAttribute(new Float32Array(from.count), 1));
    mesh.position.set(0, 0, 0);
    mesh.quaternion.identity();
    mesh.scale.setScalar(1);
    // It was tanned, as fishermen used to do it, so that it would not rot. The sun shines through it.
    material.color.setRGB(0.64, 0.185, 0.15);
    material.emissive.setRGB(0.20, 0.038, 0.02);
    material.emissiveMap = material.map;
    material.side = 2;
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, this.cloth);
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float _loose; uniform float uSide, uFlaps, uTime;')
        .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal.x *= uSide >= 0.0 ? 1.0 : -1.0; objectNormal = normalize(objectNormal + vec3(0.0, 0.0, 0.35 * uFlaps * _loose * cos(position.z * 5.0 + position.y * 2.0 - uTime * 11.0)));')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.x = position.x * uSide * (1.0 + 0.10 * sin(uTime * 1.3)) + _loose * uFlaps * (0.13 * sin(position.z * 5.0 + position.y * 2.0 - uTime * 11.0) + 0.06 * sin(position.y * 7.0 + uTime * 17.0));');
    };
  }

  get place(): Vector3 {
    return this.root.position;
  }

  get facing(): number {
    return this.yaw;
  }

  /** Where something on its deck is now. */
  at(x: number, y: number, z: number): Vector3 {
    return this.body.localToWorld(new Vector3(x, y, z));
  }

  stand(at: Vector3, yaw: number): void {
    this.root.position.copy(at);
    this.yaw = yaw;
    this.speed = 0;
    this.boom = still(this.trim());
    this.cloth.uSide.value = sign(this.boom.at) || 1;
  }

  /** How far out its boom wants to be: the wind pushes it away, and a rope holds it. */
  private trim(): number {
    const { wind, yaw } = this;
    // The boom points backwards from the mast.
    const off = near(atan2(wind.x, wind.z) - (yaw + PI));
    return clamp(off * 0.62, -1.05, 1.05);
  }

  /** Sails along some places, and is slow to start and slow to stop, as everything is in water. */
  *sail(points: readonly Vector3[], pace: number): Script {
    const line = new CatmullRomCurve3([...points], false, 'centripetal');
    line.arcLengthDivisions = 300;
    const long = line.getLength();
    const [at, way] = [new Vector3(), new Vector3()];
    for (let s = 0; s < long - 0.01; ) {
      const dt: number = yield;
      const goal = min(pace, sqrt(2 * 0.55 * max(0, long - s)) + 0.06);
      this.speed = max(0.03, ease(this.speed, goal, goal > this.speed ? 0.95 : 6, dt));
      s = min(long, s + this.speed * dt);
      line.getPointAt(s / long, at);
      // It turns about its middle: its bow is already where it wants to go.
      line.getTangentAt(min(1, (s + 1.4) / long), way);
      const turn = near(atan2(way.x, way.z) - this.yaw);
      const share = 1 - Math.exp(-2.6 * dt);
      this.veer = ease(this.veer, (turn * share) / max(dt, 1e-4), 4, dt);
      this.yaw += turn * share;
      this.root.position.set(at.x, this.root.position.y, at.z);
    }
    this.speed = 0;
  }

  update(dt: number, time: number, water: number): void {
    const { root, body, cloth, wind, gust } = this;
    this.veer = this.speed ? this.veer : ease(this.veer, 0, 1.5, dt);
    this.gust = ease(gust, 1, 0.5, dt);
    const side = near(atan2(wind.x, wind.z) - this.yaw);
    this.boom = pull(this.boom, this.trim() + 0.03 * sin(time * 0.9), 3.2, 0.55, dt);
    const to = clamp(this.boom.at * 5, -1, 1);
    cloth.uSide.value = ease(cloth.uSide.value, to, 5, dt);
    // Cloth that is not full of wind flaps.
    cloth.uFlaps.value = 0.16 + 1.5 * (1 - min(1, Math.abs(cloth.uSide.value))) + 0.16 * (gust - 1);
    cloth.uTime.value = time % 1000;
    if (this.swing) this.swing.rotation.y = this.boom.at;
    if (this.jib) this.jib.rotation.y = this.boom.at * 0.34;
    // It leans away from the wind, and out of a bend.
    const lean = -sin(side) * 0.105 * gust * (0.75 + 0.1 * this.speed) - this.veer * 0.10;
    this.heel = pull(this.heel, lean, 1.7, 0.32, dt);
    this.nod = pull(this.nod, -0.012 * this.speed + 0.016 * sin(time * 0.93 + 1), 1.9, 0.3, dt);
    this.lift = 0.030 * sin(time * 1.13) + 0.018 * sin(time * 1.9 + 2);
    root.position.y = water + this.lift;
    root.rotation.y = this.yaw;
    body.rotation.set(this.nod.at, 0, this.heel.at + 0.014 * sin(time * 0.71));
  }
}
