import { AdditiveBlending, Color, CustomBlending, DoubleSide, Group, Mesh, MeshPhysicalMaterial, MeshStandardMaterial, OneFactor, OneMinusSrcAlphaFactor, PointLight, ShaderMaterial, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, wait, type Script } from '../core/script';
import { ease } from '../core/spring';
import { tame } from './look';
import { CLOSE } from './Pip';

const { floor, random, sin } = Math;
/** The colour of glowing neon. */
const NEON = new Color(1, 0.25, 0.035);

/** Glass that one only sees by what it mirrors, and by the glow of the gas inside. */
function glass(): MeshPhysicalMaterial & { readonly glow: { value: Color } } {
  const glow = { value: new Color(0, 0, 0) };
  const material = Object.assign(new MeshPhysicalMaterial(), { name: 'glass', roughness: 0.035, metalness: 0, ior: 1.5, envMapIntensity: 1.1, transparent: true, depthWrite: false, blending: CustomBlending, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneMinusSrcAlphaFactor, glow });
  material.color.setRGB(0, 0, 0);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.uGlow = glow;
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uGlow;').replace('#include <opaque_fragment>', `
      float rim = 1.0 - abs(dot(normal, normalize(vViewPosition)));
      gl_FragColor = vec4(min(outgoingLight, vec3(6.0)) + uGlow * (0.10 + 0.9 * rim * rim * rim), 0.03 + 0.34 * pow(rim, 4.0));`);
  };
  return material;
}

/** The gas that glows round a wire: brightest where one looks through the most of it. */
function gas(glow: { value: number }): ShaderMaterial {
  return new ShaderMaterial({
    transparent: true, depthWrite: false, depthTest: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uGlow: glow, uColour: { value: NEON } },
    vertexShader: 'varying vec3 vN, vV; void main() { vec4 at = modelViewMatrix * vec4(position + normal * 0.0088, 1.0); vN = normalMatrix * normal; vV = -at.xyz; gl_Position = projectionMatrix * at; }',
    fragmentShader: 'uniform float uGlow; uniform vec3 uColour; varying vec3 vN, vV; void main() { float d = max(dot(normalize(vN), normalize(vV)), 0.0); gl_FragColor = vec4(uColour * uGlow * (d * d * d * 5.0 + d * 0.5), 1.0); }',
  });
}

/** A glass tube with a number of glowing wire in it. */
export class Tube {
  readonly root = new Group();
  readonly lamp = new PointLight(NEON, 0, 6, 2);
  /** Where its light comes from. */
  readonly heart = new Vector3();
  private readonly wires = new Map<number, { readonly glow: { value: number }; readonly wire: MeshStandardMaterial; readonly shape: Mesh; at: number }>();
  private readonly skin = glass();
  private readonly inside: MeshStandardMaterial[] = [];
  /** The number it shows, and how brightly it glows. */
  number = 0;
  private power = 0;
  private goal = 0;
  private flutter = 0;
  tall = 0.735;

  constructor({ scene }: GLTF, private readonly seed: number) {
    const body = scene.clone(true);
    this.root.add(body);
    const parts: Mesh[] = [];
    body.traverse((o: Object3D) => o instanceof Mesh && parts.push(o));
    for (const o of parts) {
      const material = (o.material as MeshStandardMaterial).clone();
      const name = material.name.replace(/\.\d+$/, '');
      const number = Number(/digit(\d)/.exec(o.name)?.[1] ?? /digit(\d)/.exec(o.parent?.name ?? '')?.[1] ?? 0);
      o.castShadow = o.receiveShadow = !['glass', 'mesh'].includes(name) && !number;
      if (name === 'glass') {
        o.material = this.skin;
        o.renderOrder = 3;
        continue;
      }
      if (material.roughnessMap) material.aoMap = null;
      if (name === 'mesh') Object.assign(material, { side: DoubleSide, transparent: false, alphaTest: 0.42, alphaToCoverage: true });
      if (name === 'cup' || name === 'getter') material.side = DoubleSide;
      // It has to stay dark behind the numbers.
      if (name === 'cup') Object.assign(material, { metalness: 0, roughness: 0.95, envMapIntensity: 0.2 }).color.setScalar(0.004);
      if (number) {
        const glow = { value: 0 };
        material.emissive.copy(NEON);
        material.emissiveIntensity = 0;
        material.color.multiplyScalar(0.10);
        material.envMapIntensity = 0.35;
        const cloud = new Mesh(o.geometry, gas(glow));
        this.wires.set(number, { glow, wire: material, shape: o, at: 0 });
        cloud.position.copy(o.position);
        cloud.quaternion.copy(o.quaternion);
        cloud.scale.copy(o.scale);
        cloud.renderOrder = 2;
        o.parent?.add(cloud);
        o.layers.set(CLOSE);
        o.material = material;
        continue;
      }
      if (['mica', 'cup', 'mesh', 'steel', 'getter'].includes(name)) { material.emissive.copy(NEON); material.emissiveIntensity = 0; this.inside.push(material); }
      tame(material, 9);
      o.material = material;
    }
    this.lamp.position.set(0, 0.36, 0.06);
    this.root.add(this.lamp);
  }

  stand(x: number, z: number, yaw: number, size = 1): void {
    this.root.position.set(x, 0, z);
    this.root.scale.setScalar(size);
    this.tall = 0.735 * size;
    this.root.rotation.y = yaw;
    this.heart.set(x, 0.42 * size, z);
  }

  get isLit(): boolean {
    return this.goal > 0;
  }

  get light(): number {
    return this.power;
  }

  /** The gas begins to glow, all the numbers run through it, and then it knows which one it is. */
  *wake(number: number, seconds = 0.62): Script {
    this.goal = 0.5;
    this.flutter = 1;
    const from = floor(random() * 5);
    yield* over(seconds, (t) => {
      this.number = 1 + ((from + floor(t * 11)) % 5);
      this.goal = 0.35 + 0.4 * t;
    }, (t) => t * (2 - t));
    this.number = number;
    this.power = 1.7;
    this.goal = 1;
    this.flutter = 0.35;
    yield* wait(0.3);
  }

  /** All its numbers at once, very brightly. */
  flash(): void {
    this.power = 2.2;
  }

  dim(to = 0): void {
    this.goal = to;
  }

  update(dt: number, time: number): void {
    this.power = ease(this.power, this.goal, this.goal > this.power ? 16 : 5.5, dt);
    this.flutter = ease(this.flutter, 0, 2.2, dt);
    // Neon is never quite steady.
    const alive = 1 + (sin(time * 100 + this.seed) * 0.02 + sin(time * 37 + this.seed * 3) * 0.015) - this.flutter * 0.45 * (sin(time * 53 + this.seed) > 0.2 ? 1 : 0);
    const light = this.power * alive;
    for (const [n, wire] of this.wires) {
      wire.at = ease(wire.at, n === this.number ? 1 : 0, n === this.number ? 40 : 22, dt);
      wire.glow.value = wire.at * light;
      wire.wire.emissiveIntensity = 7.5 * wire.at * light;
      // One sees the glow of a number through all the others.
      const isOn = wire.at > 0.5 && light > 0.05;
      wire.wire.depthTest = !isOn;
      wire.shape.renderOrder = isOn ? 1 : 0;
    }
    for (const material of this.inside) material.emissiveIntensity = (material.name.startsWith('cup') ? 0.012 : material.name.startsWith('mica') ? 0.10 : 0.035) * light;
    this.skin.glow.value.copy(NEON).multiplyScalar(0.22 * light);
    this.lamp.intensity = 1.15 * light;
  }
}
