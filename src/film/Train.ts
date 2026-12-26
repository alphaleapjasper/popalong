import { Group, Mesh, Vector3, type MeshStandardMaterial, type Object3D } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { Script } from '../core/script';
import { clamp, ease } from '../core/spring';
import { tame } from './look';
import { CLOSE } from './Pip';
import type { Smoke } from './Smoke';

const { cos, hypot, max, min, PI, random, sin, sqrt } = Math;

/** The driving wheels: how large they are, and where the middle one is. The numbers are those of studio/shots/train.py, but here +z is ahead. */
const WHEEL = 1.005;
const AXLE = 3.84;
/** Where the big pin is on a driving wheel, seen from its axle, and the small one of the crank on it: up, and ahead. */
const [PIN, CRANK] = [[-0.333, 0.095], [-0.085, -0.075]] as const;
/** The far ends of the two rods that go to and fro: how high, and how far ahead. */
const [CROSSHEAD, LINK] = [[0.955, 7.60], [1.10, 5.55]] as const;
/** From the middle of the engine to that of the first coach, and from there to the next one. */
const [FIRST, NEXT] = [20.72, 18.62];
const CHIMNEY = new Vector3(0, 4.12, 8.78);
/** Six beats of steam for every turn of its wheels: it has three cylinders. */
const BEAT = (2 * PI * WHEEL) / 6;

/** An express train of four hundred tonnes. Its wheels turn exactly as far as it goes, its rods do what they have to, and every beat of its cylinders is a cloud from its chimney. */
export class Train {
  readonly root = new Group();
  private readonly engine = new Group();
  private readonly wheels: { readonly wheel: Object3D; readonly radius: number; readonly drives: boolean }[] = [];
  private readonly rods = new Map<string, Object3D>();
  private readonly coaches: Group[] = [];
  /** How far along the line it is, and how fast. */
  at = 0;
  speed = 0;
  /** How far its driving wheels have turned, and how much faster they turn than they should: when it pulls away they slip. */
  private turned = 1.2;
  private rolled = 0;
  slips = 0;
  /** How hard it works: 0 is only a wisp. */
  private works = 0;
  private beat = 0;
  /** Called at every beat, with how hard it works. */
  onBeat: ((strong: number) => void) | null = null;
  readonly tall = 4.1;
  private readonly down = new Vector3();

  constructor({ scene }: GLTF, private readonly line: (along: number) => Vector3, private readonly yaw: number, coaches = 2) {
    scene.updateMatrixWorld(true);
    const [engine, coach] = [scene.getObjectByName('engine'), scene.getObjectByName('coach')];
    scene.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      const material = o.material as MeshStandardMaterial;
      const name = material.name.replace(/\.\d+$/, '');
      o.frustumCulled = false;
      o.layers.set(CLOSE);
      if (name === 'glass' || name === 'dark') material.envMapIntensity = 1.3;
      if (name === 'lamp') material.emissiveIntensity = 1.6;
      tame(material, name === 'steel' || name === 'brass' ? 9 : 5);
    });
    if (engine) this.engine.add(engine);
    for (const part of [...scene.children]) {
      const wheel = /^(driver|wheel)\d+$/.exec(part.name);
      if (wheel) { this.engine.add(part); this.wheels.push({ wheel: part, radius: wheel[1] === 'driver' ? WHEEL : part.position.y, drives: wheel[1] === 'driver' }); }
      else if (/^(coupling|connecting|crank|eccentric|crosshead)$/.test(part.name)) { this.engine.add(part); this.rods.set(part.name, part); }
    }
    this.root.add(this.engine);
    for (let i = 0; i < coaches && coach; i += 1) {
      const one = new Group().add(i ? coach.clone() : coach);
      one.traverse((o) => { if (/^coachwheel\d$/.test(o.name)) this.wheels.push({ wheel: o, radius: 0.455, drives: false }); });
      this.coaches.push(one);
      this.root.add(one);
    }
    this.stand(0);
  }

  get length(): number {
    return 11 + FIRST + NEXT * (this.coaches.length - 1) + 9.2;
  }

  stand(along: number): void {
    this.at = along;
    this.speed = 0;
    this.put();
  }

  /** Where something on the engine is: to its left, up, and ahead of its middle. */
  spot(x: number, y: number, z: number): Vector3 {
    return this.engine.localToWorld(this.down.set(x, y, z)).clone();
  }

  private put(): void {
    [this.engine, ...this.coaches].forEach((part, i) => {
      part.position.copy(this.line(this.at - (i ? FIRST + NEXT * (i - 1) : 0)));
      part.rotation.y = this.yaw;
    });
  }

  /** To another place on the line. It takes a heavy train a while to get going, and a while to stop. */
  *run(to: number, { pace, speedsUp, brakes, stops = true }: { readonly pace: number; readonly speedsUp: number; readonly brakes: number; readonly stops?: boolean }): Script {
    let push = 0;
    while (to - this.at > 0.004) {
      const dt: number = yield;
      const left = to - this.at;
      const goal = stops ? min(pace, sqrt(2 * brakes * max(0, left)) + 0.04) : pace;
      push = ease(push, clamp((goal - this.speed) * 4, -brakes * 1.2, speedsUp), 2.6, dt);
      if (stops && goal < pace && this.speed > goal) push = (goal - this.speed) / max(dt, 1e-3);
      this.speed = max(0.04, this.speed + push * dt);
      this.works = ease(this.works, clamp(push / speedsUp + 0.12), 3, dt);
      this.at += min(left, this.speed * dt);
    }
    if (stops) { this.speed = 0; this.works = 0; }
  }

  update(dt: number, steam: Smoke): void {
    const step = this.speed * dt;
    this.slips = ease(this.slips, 0, 2.2, dt);
    this.rolled += step;
    const before = this.turned;
    this.turned += (step + this.slips * dt) / WHEEL;
    this.put();
    for (const { wheel, radius, drives } of this.wheels) wheel.rotation.x = (drives ? this.turned : this.rolled / radius) % (PI * 2);
    this.motion();
    // Steam leaves it with every beat, and between them there is always a wisp.
    this.beat += (this.turned - before) * WHEEL;
    const chimney = this.spot(CHIMNEY.x, CHIMNEY.y, CHIMNEY.z);
    const ahead = new Vector3(sin(this.yaw), 0, cos(this.yaw)).multiplyScalar(this.speed);
    while (this.beat > BEAT) {
      this.beat -= BEAT;
      const strong = 0.35 + 0.65 * this.works;
      this.onBeat?.(strong);
      for (let i = 0; i < 2; i += 1) steam.add({ at: chimney.clone().add(new Vector3((random() - 0.5) * 0.2, i * 0.35, (random() - 0.5) * 0.2)), speed: ahead.clone().multiplyScalar(0.9).add(new Vector3((random() - 0.5) * 0.9, 6.5 * strong + 2 + random(), (random() - 0.5) * 0.9)), from: 0.55, to: 3.2 + 3.4 * strong + random() * 1.4, life: 2.6 + 2.2 * strong + random(), dense: 0.55 + 0.4 * strong, drag: 1.5, rises: 1.6 });
    }
    if (random() < dt * (this.speed > 0.1 ? 0 : 3.2)) steam.add({ at: chimney, speed: new Vector3((random() - 0.5) * 0.3, 1.5 + random() * 0.6, 0), from: 0.35, to: 1.9 + random(), life: 2.8 + random(), dense: 0.42, drag: 0.7, rises: 0.6 });
  }

  /** The rods. Two of them have one end on a wheel, and the other one can only go to and fro. */
  private motion(): void {
    const [c, s] = [cos(this.turned), sin(this.turned)];
    const round = ([y, z]: readonly [number, number]): readonly [number, number] => [y * c - z * s, y * s + z * c];
    const [pin, crank] = [round(PIN), round(CRANK)];
    this.rods.get('coupling')?.position.set(0, pin[0] - PIN[0], pin[1] - PIN[1]);
    const small = this.rods.get('crank');
    if (small) { small.rotation.x = this.turned; small.position.set(0, WHEEL - (WHEEL * c - AXLE * s), AXLE - (WHEEL * s + AXLE * c)); }
    const slide = (name: string, on: readonly [number, number], was: readonly [number, number], end: readonly [number, number]): number => {
      const [y0, z0, y, z] = [WHEEL + was[0], AXLE + was[1], WHEEL + on[0], AXLE + on[1]];
      const long = hypot(end[0] - y0, end[1] - z0);
      const reach = z + sqrt(long * long - (end[0] - y) ** 2);
      const rod = this.rods.get(name);
      if (rod) {
        const turn = Math.atan2(y0 - end[0], end[1] - z0) - Math.atan2(y - end[0], reach - z);
        const [ct, st] = [cos(-turn), sin(-turn)];
        rod.rotation.x = -turn;
        rod.position.set(0, y - (y0 * ct - z0 * st), z - (y0 * st + z0 * ct));
      }
      return reach - end[1];
    };
    this.rods.get('crosshead')?.position.set(0, 0, slide('connecting', pin, PIN, CROSSHEAD));
    slide('eccentric', crank, CRANK, LINK);
  }
}
