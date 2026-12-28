import { DirectionalLight, Matrix4, Mesh, Quaternion, Vector3, type MeshStandardMaterial, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { Film, RAD } from '../../src/film/Film';
import type { Rungs } from '../../src/film/FireEngine';
import { Firefighter } from '../../src/film/Firefighter';
import { lightOf, models, picture } from '../../src/film/files';
import { tame } from '../../src/film/look';
import { OLD, SUNNY } from '../../src/film/oldstreet';
import { CLOSE } from '../../src/film/Pip';
import { Plate } from '../../src/film/Plate';
import type { Sounds } from '../../src/film/Shot';

const APART = 0.3002;
/** One view of somebody on a ladder: which way they face, where the camera is as seen from them, what it looks at, how much it sees, and what it follows. */
interface View { readonly yaw: number; readonly from: readonly [number, number, number]; readonly to: readonly [number, number, number]; readonly fov: number; readonly rung: number; readonly climbs: number; readonly follows: number; readonly bone?: string; readonly greets?: boolean }

/** For trying out how a firefighter climbs. It is not part of any book. */
export class Climb extends Film {
  readonly her: Firefighter;
  readonly pieces: Mesh[] = [];
  private readonly sun = new DirectionalLight('#ffffff', 15.5);
  private view_: View = { yaw: -2.0, from: [0, 0, 2.4], to: [0, 0, 0], fov: 36, rung: 3, climbs: 5, follows: 1 };
  ladder!: Rungs;
  height = 0;

  static async load(renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<Climb> {
    const street = (part: string): string => at(part).replace(/films\/[^/]+\//, 'films/fire-2/');
    const [plate, water, around, tan, person, ladder] = await Promise.all([picture(street('street.webp')), picture(street('pools.webp')), picture(street('light.webp'), false), picture(at('cast/turnout-tan.webp')), models.loadAsync(at('cast/firefighter.glb')), models.loadAsync(at('cast/ladder.glb'))]);
    const film = new Climb(renderer, plate, water, around, tan, person, ladder, sounds);
    await film.warmUp([plate, water]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, plate: Texture, water: Texture, around: Texture, tan: Texture, person: GLTF, ladder: GLTF, sounds: Sounds) {
    super(renderer, sounds, OLD.eye.clone(), { yaw: [0, 0], top: 16, bottom: -21, across: [58, 34], lift: 7 }, { exposure: 1.05, contrast: 1.12 });
    void SUNNY;
    this.hasWater = false;
    this.near.environment = this.keep(lightOf(renderer, around)).texture;
    this.plate = new Plate({ plate, frame: OLD.plate, water, eye: OLD.eye.y }, this.mirror.texture);
    this.sun.color.setRGB(1, 0.66, 0.38);
    this.shadowed(this.sun, new Vector3(), { left: -1.6, right: 1.6, bottom: -1.6, top: 1.6 }, 3072);
    this.sun.shadow.camera.far = 20;
    this.sun.shadow.normalBias = 0.006;
    this.sun.shadow.radius = 2.5;
    this.her = new Firefighter(person, { cloth: tan });
    this.her.measure();
    this.her.visor = 1;
    const one = ladder.scene.getObjectByProperty('isMesh', true) as Mesh;
    tame(one.material as MeshStandardMaterial, 9);
    for (let i = 0; i < 6; i += 1) { const piece = new Mesh(one.geometry, one.material); piece.castShadow = piece.receiveShadow = true; piece.matrixAutoUpdate = false; this.pieces.push(piece); this.near.add(piece); }
    this.near.add(this.sun, this.sun.target, this.her.root);
    this.her.root.traverse((part) => part.layers.set(CLOSE));
    this.camera.near = 0.03;
    this.show(this.view_);
  }

  /** Stands her on the ladder for another view of it. */
  show(view: View): void {
    this.view_ = view;
    const ahead = new Vector3(Math.sin(view.yaw), 0, Math.cos(view.yaw));
    const across = new Vector3(Math.cos(view.yaw), 0, -Math.sin(view.yaw));
    const steep = 74 * RAD;
    const up = ahead.clone().multiplyScalar(Math.cos(steep)).addScaledVector(new Vector3(0, 1, 0), Math.sin(steep));
    const out = ahead.clone().multiplyScalar(-Math.sin(steep)).addScaledVector(new Vector3(0, 1, 0), Math.cos(steep));
    const foot = new Vector3(0, 0, -3).addScaledVector(up, -0.5);
    foot.y = -0.6;
    this.ladder = { up, out, at: (n, x = 0) => foot.clone().addScaledVector(up, (n + 0.5) * APART).addScaledVector(across, x) };
    const turn = new Matrix4().makeBasis(across, up, out.clone().multiplyScalar(-1));
    this.pieces.forEach((piece, i) => { piece.matrix.copy(turn).setPosition(foot.clone().addScaledVector(up, i * 4 * APART)); piece.updateMatrixWorld(true); });
    this.her.climbs(() => this.ladder, view.rung);
    this.height = view.rung;
    this.her.watch(this.ladder.at(view.rung + 8));
    this.her.show({ smile: 0.25, brows: 0.1, wide: 0.1, jaw: 0 });
  }

  go(pace = 0.8): void {
    const { view_: { climbs } } = this;
    const her = this.her;
    (this as unknown as { scripts: { id: string; script: Generator<void, void, number> }[] }).scripts.push({ id: 'climb', script: her.climb(climbs, pace) as never });
  }

  protected place(): void {}
  protected does(): null { return null; }
  protected greets(): null { return null; }
  protected watch(): void {}
  protected settle(): void {}
  targets(): readonly [] { return []; }

  private climbed = false;
  protected live(dt: number, time: number): void {
    const flow = (this.her as unknown as { flow: number }).flow;
    this.climbed ||= flow > 0.5;
    // When she is up there she may look at whoever watches.
    const greets = this.view_.greets === true && this.climbed && flow < 0.35;
    this.her.watch(greets ? this.camera.position : this.ladder.at(this.height + 9.5));
    this.her.show({ smile: greets ? 1.05 : 0.2, brows: greets ? 0.35 : 0.1 });
    this.her.update(dt, time);
    const { view_: view } = this;
    const { x, y, z } = this.her.root.position;
    void [x, z];
    const own = (this.her as unknown as { rung: number }).rung;
    this.height += (own - this.height) * (1 - Math.exp(-3.2 * dt));
    const middle = view.bone ? (this.her.root.getObjectByName(view.bone.replace(' ', '_')) ?? this.her.root).getWorldPosition(new Vector3()) : this.ladder.at(view.rung + (this.height - view.rung) * view.follows);
    const [right, back] = [new Vector3(1, 0, 0), new Vector3(0, 0, 1)];
    const put = ([a, b, c]: readonly [number, number, number]): Vector3 => middle.clone().addScaledVector(right, a).addScaledVector(back, c).add(new Vector3(0, b, 0));
    void y;
    const [eye, at] = [put(view.from), put(view.to)];
    this.look_(eye, at, view.fov, time);
    this.sun.target.position.copy(this.ladder.at(this.height + 3));
    this.sun.position.copy(OLD.sun).multiplyScalar(9).add(this.sun.target.position);
  }

  private look_(eye: Vector3, at: Vector3, fov: number, time: number): void {
    for (const camera of [this.camera, this.farther]) {
      camera.position.copy(eye);
      camera.up.set(0, 1, 0);
      camera.lookAt(at);
      camera.quaternion.multiply(new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), (Math.sin(time * 0.9) * 0.12 + Math.sin(time * 1.7) * 0.05) * RAD)).multiply(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), Math.sin(time * 0.7 + 1) * 0.14 * RAD));
      camera.fov = fov;
      camera.aspect = this.shape.wide / this.shape.high;
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
    }
  }
  protected override aimCamera(): void {}
}
