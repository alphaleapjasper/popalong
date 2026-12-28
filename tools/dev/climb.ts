import { Matrix4, Mesh, Quaternion, Vector3, type DirectionalLight, type MeshStandardMaterial, type PerspectiveCamera, type WebGLRenderer } from 'three';
import { RAD } from '../../src/film/Film';
import type { FireEngine, Rungs } from '../../src/film/FireEngine';
import type { Firefighter } from '../../src/film/Firefighter';
import { models } from '../../src/film/files';
import { tame } from '../../src/film/look';
import { OLD } from '../../src/film/oldstreet';
import { CLOSE } from '../../src/film/Pip';
import type { Sounds } from '../../src/film/Shot';
import { StationStreet } from '../../src/film/StationStreet';

const APART = 0.3002;
const STEEP = 74 * RAD;
/** How high the edge of the roof is that the ladder leans on, and how far it is from the middle of the engine. */
const EDGE = { high: 2.24, side: 1.225 } as const;
/**
 * One view of somebody on a ladder that stands in the street and leans on the fire engine: where the ladder is, which way the engine looks, which rung she starts from, and how many she climbs.
 * The camera is where the picture of the street was taken from, and there it stays, or else what is behind her would not move as it should. It turns: `pitch` is where it looks at the start,
 * and `follows` how much of her way up it turns with her, from 0 to 1.
 */
interface View { readonly at: readonly [number, number]; readonly engine: number; readonly z: number; readonly side: 1 | -1; readonly yaw: number; readonly pitch: number; readonly fov: number; readonly follows: number; readonly rung: number; readonly climbs: number }
interface Inside {
  engine: FireEngine; her: Firefighter; him: Firefighter; dog: { root: { visible: boolean } }; near: { add(...what: unknown[]): void }; sun: DirectionalLight; camera: PerspectiveCamera; farther: PerspectiveCamera; eye: Vector3;
  shape: { wide: number; high: number }; scripts: { id: string; script: Generator<void, void, number> }[]; touch(of: () => { at: Vector3; yaw: number; up: number }, wide: number, long: number, dark?: number): void;
  aimCamera(dt: number, time: number): void; settle(): void; watch(at: Vector3): void; live(dt: number, time: number): void;
  ladder: Rungs; show(view: View): void; go(pace?: number): void; height: number;
}

/** For trying out how a firefighter climbs. It is not part of any book. */
export const Climb = {
  async load(renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<StationStreet> {
    const street = (part: string): string => at(part).replace(/films\/climb\//, 'films/fire-2/');
    const [film, ladder] = await Promise.all([StationStreet.load(renderer, street, sounds), models.loadAsync(at('cast/ladder.glb'))]);
    const f = film as unknown as Inside;
    const one = ladder.scene.getObjectByProperty('isMesh', true) as Mesh;
    tame(one.material as MeshStandardMaterial, 9);
    const pieces = [0, 1, 2].map(() => { const piece = new Mesh(one.geometry, one.material); piece.castShadow = piece.receiveShadow = true; piece.matrixAutoUpdate = false; piece.layers.set(CLOSE); f.near.add(piece); return piece; });
    const feet = [new Vector3(), new Vector3()];
    for (const foot of feet) f.touch(() => ({ at: foot, yaw: 0, up: 0 }), 0.05, 0.05, 1.2);
    let view: View;
    let pitch = 0;
    const live = f.live.bind(film);

    f.show = (next) => {
      view = next;
      const { engine, her } = f;
      f.him.root.visible = f.dog.root.visible = false;
      // The engine stands so that the place it is leant on is where it should be.
      const base = new Vector3(next.at[0], 0, next.at[1]);
      const turn = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), next.engine);
      const away = new Vector3(next.side, 0, 0).applyQuaternion(turn);
      const from = new Vector3(next.side * (EDGE.side + EDGE.high / Math.tan(STEEP) + 0.035), 0, next.z).applyQuaternion(turn);
      engine.stand(base.x - from.x, 0, base.z - from.z, next.engine);
      engine.siren = false;
      const ahead = away.clone().negate();
      const across = new Vector3(ahead.z, 0, -ahead.x);
      const up = ahead.clone().multiplyScalar(Math.cos(STEEP)).setY(Math.sin(STEEP));
      const out = ahead.clone().multiplyScalar(-Math.sin(STEEP)).setY(Math.cos(STEEP));
      f.ladder = { up, out, at: (n, x = 0) => base.clone().addScaledVector(up, (n + 0.5) * APART).addScaledVector(across, x) };
      const basis = new Matrix4().makeBasis(across, up, out.clone().negate());
      pieces.forEach((piece, i) => { piece.matrix.copy(basis).setPosition(base.clone().addScaledVector(up, i * 4 * APART)); piece.updateMatrixWorld(true); });
      feet.forEach((foot, i) => foot.copy(base).addScaledVector(across, i ? 0.22 : -0.22));
      her.climbs(() => f.ladder, next.rung);
      f.height = next.rung;
      her.watch(f.ladder.at(next.rung + 8));
      const { sun } = f;
      sun.target.position.copy(f.ladder.at(5));
      sun.position.copy(OLD.sun).multiplyScalar(40).add(sun.target.position);
      Object.assign(sun.shadow.camera, { left: -4.5, right: 4.5, bottom: -3.2, top: 3.2 });
      sun.shadow.camera.updateProjectionMatrix();
      sun.shadow.normalBias = 0.007;
      pitch = next.pitch;
    };
    f.go = (pace = 0.8) => { f.scripts.push({ id: 'climb', script: f.her.climb(view.climbs, pace) as never }); };
    f.settle = f.watch = () => undefined;
    f.live = (dt, time) => {
      f.her.watch(f.ladder.at(f.height + 9.5));
      f.her.show({ smile: 0.2, brows: 0.1, wide: 0.1, jaw: 0 });
      live(dt, time);
      const own = (f.her as unknown as { rung: number }).rung;
      f.height += (own - f.height) * (1 - Math.exp(-2.6 * dt));
      // As far as it has to turn for her chest to stay where it was.
      const chest = (n: number): number => { const v = f.ladder.at(n + 3.4).sub(f.eye); return Math.atan2(v.y, Math.hypot(v.x, v.z)) / RAD; };
      pitch = view.pitch + (chest(f.height) - chest(view.rung)) * view.follows;
    };
    f.aimCamera = (_, time) => {
      for (const camera of [f.camera, f.farther]) {
        camera.position.copy(f.eye);
        camera.rotation.set((pitch + Math.sin(time * 0.47 + 2) * 0.05) * RAD, -(view.yaw + Math.sin(time * 0.61) * 0.06) * RAD, 0, 'YXZ');
        camera.fov = view.fov;
        camera.aspect = f.shape.wide / f.shape.high;
        camera.updateProjectionMatrix();
        camera.updateMatrixWorld();
      }
    };
    f.show({ at: [-0.6, -4.6], engine: 0, z: 3.0, side: -1, yaw: 0, pitch: 7, fov: 47, follows: 0, rung: 0, climbs: 5 });
    return film;
  },
};
