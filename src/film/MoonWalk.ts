import { CircleGeometry, Color, DirectionalLight, LatheGeometry, Mesh, MeshBasicMaterial, Path, ShaderMaterial, ShadowMaterial, Shape, ShapeGeometry, Vector2, Vector3, type Texture, type WebGLRenderer } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import type { PickTarget } from '../core/pick';
import { after, all, during, over, wait, type Script } from '../core/script';
import { Alien } from './Alien';
import { Bot } from './Bot';
import { Dust } from './Dust';
import { Film, RAD } from './Film';
import { lightOf, models, picture } from './files';
import { Pip } from './Pip';
import { Plate } from './Plate';
import { Rover } from './Rover';
import type { Sounds } from './Shot';

const { cos, exp, max, PI, sin, sqrt } = Math;
/** The same numbers are in studio/shots/moon.py. */
const PLATE = { left: -54, right: 54, bottom: -40, top: 36 };
const EYE = new Vector3(0, 1.15, 0);
const SUN = new Vector3(sin(107 * RAD) * cos(20 * RAD), sin(20 * RAD), -cos(107 * RAD) * cos(20 * RAD));
/** Everything weighs a sixth of what it does at home. */
const GRAVITY = 1.62;
/** Two holes in the ground that somebody lives in: where, and how wide. */
const HOLES = [[-2.05, -4.05, 0.62], [0.66, -3.55, 0.46]] as const;

interface Files {
  readonly plate: Texture;
  readonly around: Texture;
  readonly earth: Texture;
  readonly pip: GLTF;
  readonly pack: GLTF;
  readonly bot: GLTF;
  readonly rover: GLTF;
  readonly alien: GLTF;
}

/** The fourth page of the space book: on the Moon, everybody bounces. */
export class MoonWalk extends Film {
  private readonly pip: Pip;
  private readonly bot: Bot;
  private readonly rover: Rover;
  private readonly alien: Alien;
  private readonly dust = new Dust(GRAVITY);
  private readonly sun = new DirectionalLight('#ffffff', 13.5);
  private hole = 0;

  static async load(this: void, renderer: WebGLRenderer, at: (part: string) => string, sounds: Sounds): Promise<MoonWalk> {
    const [plate, around, earth, pip, pack, bot, rover, alien] = await Promise.all([
      picture(at('plate.webp')), picture(at('around.webp'), false), picture(at('earth.webp')), models.loadAsync(at('cast/pip.glb')), models.loadAsync(at('pack.glb')), models.loadAsync(at('cast/bot.glb')), models.loadAsync(at('rover.glb')), models.loadAsync(at('cast/alien.glb')),
    ]);
    const film = new MoonWalk(renderer, { plate, around, earth, pip, pack, bot, rover, alien }, sounds);
    await film.warmUp([plate, earth]);
    return film;
  }

  private constructor(renderer: WebGLRenderer, files: Files, sounds: Sounds) {
    super(renderer, sounds, EYE, { yaw: [-1.5, 1.6], top: 27.6, bottom: -18.4, across: [50, 29] }, { exposure: 1.05, contrast: 1.2 });
    const light = this.keep(lightOf(renderer, files.around));
    this.near.environment = light.texture;
    this.plate = new Plate({ plate: files.plate, frame: PLATE, time: 'night', eye: EYE.y }, this.mirror.texture);
    this.hasWater = false;
    // The Earth, much larger than it looks from there. The photograph was taken by the crew of Apollo 17.
    const earth = new Mesh(new CircleGeometry(4.5 * RAD * 4000, 96), new ShaderMaterial({
      transparent: true, depthWrite: false, toneMapped: false, uniforms: { uEarth: { value: files.earth } }, vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform sampler2D uEarth; varying vec2 vUv; void main() { vec2 p = vUv * 2.0 - 1.0; float r = length(p); vec3 c = texture2D(uEarth, vUv).rgb; c = pow(c, vec3(2.2)) * 1.7; c *= 0.10 + 0.90 * smoothstep(-0.55, 0.65, dot(p, vec2(0.93, 0.18)) + sqrt(max(0.0, 1.0 - r * r)) * 0.42); c += vec3(0.10, 0.26, 0.62) * smoothstep(0.91, 1.0, r) * 0.42 * smoothstep(-0.7, 0.8, p.x); gl_FragColor = vec4(c, smoothstep(1.0, 0.985, r)); }',
    }));
    const [side, up] = [-9 * RAD, 20.6 * RAD];
    earth.position.set(sin(side) * cos(up), sin(up), -cos(side) * cos(up)).multiplyScalar(4000).add(EYE);
    earth.lookAt(EYE);
    earth.rotateZ(0.25);
    this.far.add(earth);
    this.sun.color.setRGB(1, 0.965, 0.91);
    this.shadowed(this.sun, new Vector3(0, 0.6, -6), { left: -7.5, right: 7.5, bottom: -2.6, top: 3.4 }, 4096);
    this.sun.shadow.radius = 1.4;
    this.sun.shadow.normalBias = 0.026;
    this.sun.position.copy(SUN).multiplyScalar(13).add(this.sun.target.position);
    this.near.add(this.sun, this.sun.target);

    this.pip = new Pip(files.pip);
    this.pip.measure();
    const pack = files.pack.scene;
    pack.traverse((o) => { if (o instanceof Mesh) o.castShadow = o.receiveShadow = true; });
    this.pip.wear(pack);
    this.pip.wearHelmet();
    this.rover = new Rover(files.rover, this.dust);
    this.bot = new Bot(files.bot);
    this.bot.ride = { ahead: 0, aside: 0, at: new Vector3(), yaw: 0 };
    this.bot.root.position.set(-0.31, 0.566, 0.30);
    this.rover.body.add(this.bot.root);
    this.alien = new Alien(files.alien);
    this.near.add(this.pip.root, this.rover.root, this.alien.root, this.dust.points);

    // The ground itself is only a picture. This is where shadows fall on it, and what hides whoever sits in a hole.
    const flat = new Shape().moveTo(-16, -16).lineTo(16, -16).lineTo(16, 1).lineTo(-16, 1).closePath();
    for (const [x, z, r] of HOLES) flat.holes.push(new Path().absarc(x, z, r * 0.97, 0, PI * 2));
    const shade = new Mesh(new ShapeGeometry(flat, 40), new ShadowMaterial({ color: new Color(0.004, 0.004, 0.005), opacity: 0.94, depthWrite: false }));
    shade.rotation.x = PI / 2;
    (shade.material as ShadowMaterial).side = 2;
    shade.position.y = 0.002;
    shade.receiveShadow = true;
    shade.renderOrder = -2;
    this.near.add(shade);
    this.shades.push(shade);
    for (const [x, z, r] of HOLES) {
      const line = Array.from({ length: 44 }, (_, i) => { const u = i < 30 ? (i / 29) * 1.7 : 1.7 + ((i - 29) / 14) * 2.6; return new Vector2(max(1e-4, u * r), ((u < 1 ? (u * u - 1) * 0.34 : 0) + exp(-(((u - 1.02) / (u < 1 ? 0.16 : 0.42)) ** 2)) * 0.085) * r * 0.95); });
      const bowl = new Mesh(new LatheGeometry(line, 48), new MeshBasicMaterial({ colorWrite: false, side: 2 }));
      bowl.position.set(x, 0, z);
      bowl.renderOrder = -3;
      this.near.add(bowl);
      this.shades.push(bowl);
    }
    this.touch(() => this.pip.foot('L'), 0.17, 0.24, 0.9);
    this.touch(() => this.pip.foot('R'), 0.17, 0.24, 0.9);
    this.place();
  }

  protected place(): void {
    if (this.isPortrait) { this.pip.stand(-0.62, -4.9, 0.2); this.rover.stand(0.55, -7.9, 0.55); this.hole = 1; }
    else { this.pip.stand(-0.42, -4.55, 0.16); this.rover.stand(1.72, -6.5, 0.55); this.hole = 0; }
    const [x, z] = HOLES[this.hole] as (typeof HOLES)[number];
    this.alien.stand(x, z, -x * 0.16, PEEK);
    this.settle();
  }

  protected watch(at: Vector3): void {
    this.pip.watch(at);
    this.bot.watch(at);
    this.alien.watch(at);
  }

  protected settle(): void {
    this.watch(EYE);
    this.alien.show({ smile: 0.45, open: 0, oh: 0, wide: 0 });
  }

  protected override hush(): void {
    if (this.pip.isActing) this.pip.stop();
  }

  protected greets(id: string): { readonly id: 'wave' | 'hello' | 'look'; readonly script: Script } {
    if (id === 'pip') return { id: 'wave', script: this.pip.act('wave', 0.8) };
    if (id === 'buggy') return { id: 'hello', script: this.bot.wave('L', 1.2) };
    return { id: 'hello', script: this.peep() };
  }

  /** Two eyes look over the edge, and are gone again. */
  private *peep(): Script {
    this.alien.show({ wide: 0.8 });
    yield* this.alien.rise(0.30);
    yield* wait(0.7);
    yield* this.alien.rise(PEEK);
    this.alien.show({ wide: 0 });
  }

  protected does(id: string): Script | null {
    return id === 'pip' ? this.pipDoes() : id === 'buggy' ? this.buggyDoes() : id === 'alien' ? this.alienDoes() : null;
  }

  /** A jump as they really are up there: as easy as at home, but six times as high, and it takes for ever to come down. */
  private *jump(high: number, dx: number, dz: number, turn = 0): Script {
    const { pip } = this;
    pip.sink(0.15);
    yield* wait(0.34);
    pip.sink(-0.03);
    const up = sqrt(2 * GRAVITY * high);
    const long = (2 * up) / GRAVITY;
    const from = pip.facing;
    this.dust.ring(pip.root.position, 0.5, 60);
    for (let t = 0, share = 0; t < long; ) {
      t = Math.min(long, t + (yield));
      const now = t / long;
      pip.air = max(0, up * t - (GRAVITY * t * t) / 2);
      pip.shift(dx * (now - share), dz * (now - share));
      share = now;
      pip.tuck = sin(PI * now) ** 0.8;
      pip.float = sin(PI * Math.min(1, now * 1.06)) ** 0.7;
      if (turn) pip.spin(from + turn * (now * now * (3 - 2 * now)));
    }
    pip.air = pip.tuck = pip.float = 0;
    this.dust.ring(pip.root.position, 0.62 + high * 0.38, 110);
    this.sounds('boing', { volume: 0.35, rate: 0.8 });
    // Her knees give, and push her up again.
    pip.sink(0.13);
    yield* wait(0.2);
    pip.sink(0);
    yield* wait(0.16);
  }

  private *pipDoes(): Script {
    const { pip, alien, bot } = this;
    const follow = function* (): Script { for (;;) { const at = pip.root.position.clone().setY(1.2 + pip.air); alien.watch(at); bot.watch(at); yield; } };
    const { x, z } = pip.root.position;
    this.sounds('boing', { volume: 0.6 });
    this.closer({ x, z }, -0.15, 2.95, 0.003, 1.2, 25);
    alien.show({ oh: 0.8, wide: 0.7 });
    const wide = this.isPortrait ? 0.5 : 0.95;
    yield* during((function* (self: MoonWalk): Script {
      yield* self.jump(0.45, 0, 0);
      yield* self.jump(1.15, 0, 0, PI * 2);
      yield* self.jump(0.62, -wide * 0.6, 0.35);
      yield* self.jump(0.62, wide * 0.6, -0.35);
      yield* pip.thumbsUp();
    })(this), follow());
    this.aim = null;
    this.settle();
  }

  private *buggyDoes(): Script {
    const { pip, bot, rover, alien } = this;
    const { x, z } = rover.place;
    bot.blink();
    this.sounds('robot', { volume: 0.7 });
    yield* wait(0.4);
    this.sounds('buggy', { volume: 0.6 });
    this.aim = { yaw: this.rest.yaw + (this.isPortrait ? 0 : 3), pitch: this.rest.pitch - 4, fov: this.rest.fov * 0.92, eager: 0.9 };
    const follow = function* (): Script { for (;;) { const at = rover.place.clone().setY(1.0); pip.watch(at); alien.watch(at); bot.watch(new Vector3(at.x + sin(rover.facing) * 5, 1.1, at.z + cos(rover.facing) * 5)); yield; } };
    const way = [[0.85, 1.2], [2.1, 0.8], [2.3, -1.0], [1.1, -2.7], [-1.2, -3.15], [-3.4, -2.8], [-4.2, -1.55], [-3.1, -0.85], [-1.5, -1.0]].map(([a = 0, b = 0]) => new Vector3(x + a, 0, z + b));
    yield* during(rover.drive(way, 3.3), follow());
    this.aim = null;
    this.watch(EYE);
    yield* bot.cheer(1.1);
    this.settle();
  }

  /** Out of one hole, and out of another, and back. */
  private *alienDoes(): Script {
    const { alien, pip, bot } = this;
    const home = this.hole;
    const come = (k: number): Vector3 => { const [x, z] = HOLES[k] as (typeof HOLES)[number]; return new Vector3(x, 0, z); };
    const pop = function* (self: MoonWalk, k: number, face: () => void): Script {
      const at = come(k);
      const up = at.clone().setY(0.6);
      pip.watch(up); bot.watch(up);
      alien.watch(EYE);
      self.sounds('alien', { volume: 0.75, rate: k === home ? 1 : 1.12 });
      self.dust.ring(at.clone().setY(-0.05), 0.85, 90);
      face();
      alien.flash();
      yield* alien.rise((HOLES[k] as (typeof HOLES)[number])[2] * 0.31);
    };
    this.closer(come(home), -0.14, 1.0, 0.006, 1.5, 25);
    yield* pop(this, home, () => alien.show({ smile: 1, open: 0.5, oh: 0, wide: 0.4 }));
    yield* all(alien.wave('L', 1.5), after(0.5, alien.giggle(3)));
    this.aim = null;
    yield* alien.duck(1.0);
    this.dust.ring(come(home).setY(-0.05), 0.4, 20);
    // Nobody knows where it has gone. Then it is somewhere else.
    pip.watch(new Vector3(0.6, 0.4, -2)); bot.watch(new Vector3(-1, 0.4, -4));
    alien.show({ smile: 0.4, open: 0 });
    yield* wait(0.75);
    const other = 1 - home;
    const there = come(other);
    if (!this.isPortrait) {
      alien.stand(there.x, there.z, -there.x * 0.16, 1.0);
      this.closer(there, -0.12, 1.25, 0.004, 1.3, 26);
      yield* pop(this, other, () => alien.show({ oh: 1, smile: 0.2, wide: 0.9 }));
      yield* wait(0.35);
      alien.show({ oh: 0, smile: 1, open: 0.6, wide: 0.3 });
      yield* all(alien.wave('L', 1.2), alien.wave('R', 1.2), alien.giggle(4));
      yield* alien.duck(1.0);
      this.aim = null;
      yield* wait(0.4);
      const back = come(home);
      alien.stand(back.x, back.z, -back.x * 0.16, 1.0);
    }
    yield* alien.rise(PEEK);
    this.aim = null;
    this.settle();
    yield* over(0.2, () => undefined);
  }

  protected live(dt: number, time: number): void {
    const { pip, bot, rover, alien, dust } = this;
    pip.update(dt, time);
    rover.update(dt, time);
    const { ride } = bot;
    if (ride) { ride.ahead = rover.pushes.ahead; ride.aside = rover.pushes.aside; ride.yaw = rover.facing; ride.at.copy(bot.root.position).applyAxisAngle(new Vector3(0, 1, 0), rover.facing).add(rover.place); }
    bot.update(dt, time);
    alien.update(dt, time);
    dust.update(dt, this.dark.film.height);
  }

  targets(width: number, height: number): readonly PickTarget[] {
    const { pip, rover, alien, camera } = this;
    return [
      this.box('pip', pip.root.position.clone().setY(pip.air), pip.tall, 0.8, camera, width, height),
      this.box('buggy', rover.place, rover.tall, 2.5, camera, width, height),
      this.box('alien', alien.root.position.clone().setY(-0.02), alien.tall, 0.55, camera, width, height),
    ];
  }
}

/** How deep it sits when it only looks over the edge. */
const PEEK = 0.40;
