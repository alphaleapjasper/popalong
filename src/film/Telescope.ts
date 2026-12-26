import { AdditiveBlending, Color, Group, Mesh, MeshStandardMaterial, PlaneGeometry, Quaternion, ShaderMaterial, Vector3, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { over, wait, type Script } from '../core/script';
import { ease, pull, still, type Spring } from '../core/spring';
import { tame } from './look';

const { PI, exp, sin } = Math;
const [X, Y, Z] = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];

/** A light that shines straight at us, with rays. */
function lamp(colour: Color, wide: number): Mesh<PlaneGeometry, ShaderMaterial> {
  const mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({
    transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, uniforms: { uOn: { value: 0 }, uColour: { value: colour } }, defines: { WIDE: wide.toFixed(3) },
    vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy * 2.0; vec4 at = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); at.xyz *= 0.985; at.xy += position.xy * WIDE; gl_Position = projectionMatrix * at; }',
    fragmentShader: 'uniform float uOn; uniform vec3 uColour; varying vec2 vAt; void main() { float d = length(vAt); float rays = pow(max(0.0, 1.0 - abs(vAt.x * vAt.y) * 60.0), 3.0) * exp(-d * 4.0); gl_FragColor = vec4((uColour * exp(-d * d * 30.0) + vec3(1.0) * exp(-d * d * 260.0) * 4.0 + uColour * rays * 0.5) * uOn * smoothstep(1.0, 0.8, d), 1.0); }',
  }));
  mesh.renderOrder = 5;
  mesh.visible = false;
  return mesh;
}

/** The big telescope that flies round the Earth. It has an eye with one lid, and is not shy to use it. */
export class Telescope {
  readonly root = new Group();
  private readonly parts = new Map<string, Object3D>();
  private readonly lid = new Group();
  private readonly red = lamp(new Color(1, 0.10, 0.04), 1.7);
  private readonly glint = lamp(new Color(0.9, 0.95, 1), 5.2);
  private readonly home = new Quaternion();
  private readonly turns = { yaw: still(0) as Spring, pitch: still(0) as Spring };
  private goal = { yaw: 0, pitch: 0 };
  private wings: Spring = still(0);
  private winged = 0;
  private shut: Spring = still(0);
  private shutting = 0;
  private dishes = 0;
  private dished = 0;
  private red_ = 0;
  private glints = 0;
  readonly long = 17.6;

  constructor({ scene }: GLTF, sheen = 1) {
    this.root.add(scene);
    scene.traverse((o) => {
      this.parts.set(o.name, o);
      if (!(o instanceof Mesh)) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      const material = o.material as MeshStandardMaterial;
      material.envMapIntensity = sheen;
      tame(material, 11);
    });
    // Its lid turns on a hinge at the end of the tube.
    this.lid.position.set(-6.66, 1.74, 0);
    const flap = this.parts.get('lid');
    if (flap) { flap.position.sub(this.lid.position); this.lid.add(flap); }
    scene.add(this.lid);
    this.red.position.set(7.2, 2.2, 0);
    this.glint.position.set(-6.2, 0, 0);
    this.root.add(this.red, this.glint);
  }

  stand(at: Vector3, yaw: number, pitch: number, roll: number, size: number): void {
    this.root.position.copy(at);
    this.root.scale.setScalar(size);
    this.home.setFromAxisAngle(Y, yaw).multiply(new Quaternion().setFromAxisAngle(Z, pitch)).multiply(new Quaternion().setFromAxisAngle(X, roll));
    this.root.quaternion.copy(this.home);
  }

  /** Shuts its eye, and opens it again. */
  *wink(seconds = 0.42): Script {
    this.shutting = 1;
    yield* wait(seconds);
    this.shutting = 0;
    yield* wait(seconds);
  }

  /** The lamp at its back goes on for a moment. */
  beep(): void {
    this.red_ = 1;
  }

  /** The sun is in its mirror. */
  flash(): void {
    this.glints = 1;
  }

  /** Turns towards us, or away. */
  face(yaw: number, pitch: number): void {
    this.goal = { yaw, pitch };
  }

  /** Its wings look for the sun, and its two dishes for somebody to talk to. */
  *stretch(seconds: number): Script {
    yield* over(seconds, (t) => {
      const there = sin(PI * t);
      this.winged = there * 0.9;
      this.dished = sin(PI * 2 * t) * 1.1;
    });
    this.winged = this.dished = 0;
  }

  update(dt: number, time: number): void {
    const { turns, goal, parts } = this;
    turns.yaw = pull(turns.yaw, goal.yaw, 2.6, 0.9, dt);
    turns.pitch = pull(turns.pitch, goal.pitch, 2.6, 0.9, dt);
    this.wings = pull(this.wings, this.winged + 0.05 * sin(time * 0.23), 4, 0.8, dt);
    this.shut = pull(this.shut, this.shutting, 15, 0.72, dt);
    this.dishes = ease(this.dishes, this.dished, 5, dt);
    // Nothing up there stands still. It only turns so slowly that nobody notices.
    const drift = [sin(time * 0.17) * 0.05, sin(time * 0.13 + 1) * 0.035, sin(time * 0.11 + 2) * 0.06] as const;
    this.root.quaternion.setFromAxisAngle(Y, turns.yaw.at + drift[0]).multiply(this.home).multiply(new Quaternion().setFromAxisAngle(Z, turns.pitch.at + drift[1])).multiply(new Quaternion().setFromAxisAngle(X, drift[2]));
    for (const name of ['wingL', 'wingR']) parts.get(name)?.rotation.set(0, 0, this.wings.at);
    parts.get('dishT')?.rotation.set(0, this.dishes, 0);
    parts.get('dishB')?.rotation.set(0, -this.dishes, 0);
    this.lid.rotation.z = this.shut.at * PI * 0.5;
    this.red_ *= exp(-4.2 * dt);
    this.glints *= exp(-2.4 * dt);
    // Between two talks it blinks, as everything does that flies.
    const idle = exp(-((time % 2.6) * 9)) * 0.6;
    for (const [mesh, on] of [[this.red, Math.max(this.red_ * 5, idle * 2)], [this.glint, this.glints * 9]] as const) {
      mesh.visible = on > 0.01;
      (mesh.material.uniforms.uOn as { value: number }).value = on;
    }
  }
}
