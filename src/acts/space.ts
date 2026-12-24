import { Vector3 } from 'three';
import { above, act, after, all, burrow, curves, during, every, over, solo, wait, within, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI, random } = Math;
const SMOKE = ['#ffffff', '#f3eef6', '#e4ddec'];
const EMBERS = ['#ffe05a', '#ffb02e', '#ff7a2a'];
const MOONDUST = ['#e6e6f0', '#cfd0de'];

/** Out of the bottom of a rocket. */
const tail = (me: Player): Vector3 => me.spotOf('fire', [0, 0.04, 0]);

const billow = (c: Cast, me: Player, size: number, seconds = 0.05): Script =>
  every(seconds, () => {
    c.puff(tail(me), { colours: SMOKE, count: 1, size, life: 1.5, way: new Vector3(0, -0.5, 0), stray: 0.35, gravity: 0.2 });
    if (random() < 0.5) c.throw('star', tail(me), { colours: EMBERS, count: 1, way: new Vector3(0, -1.4, 0), stray: 0.5, size: 0.7, life: 0.5, gravity: 0 });
  });

/** Smoke that rolls away over the ground, on both sides. */
const cloudsOnTheGround = (c: Cast, at: Vector3, size: number, each: number): Script =>
  every(0.05, () => {
    for (let i = 0; i < each; i += 1) {
      const a = random() * PI * 2;
      c.puff(above(at, 0.08), { colours: SMOKE, count: 1, size: size * (0.8 + random() * 0.5), life: 1.7, way: new Vector3(cos(a) * 1.9, 0.25, sin(a) * 1.2), stray: 0.25, gravity: 0.15 });
    }
  });

/** Rumbles, takes off in a cloud of smoke, flies all the way round the page, and comes slowly down again. */
function* blastOff(c: Cast, me: Player): Script {
  const { part } = me;
  const pad = me.home;
  const fire = me.toy.limb('fire');
  me.pose('b');
  me.hide('smoke');
  me.still();
  yield* during(
    over(1.25, (t) => {
      part.offset.x = sin(t * 95) * 0.018 * t;
      part.squash = 0.09 * sin(Math.min(1, t * 1.3) * PI);
      fire.size.set(0.6 + t * 0.7, 0.3 + t * 1.2, 0.6 + t * 0.7);
    }, curves.even),
    cloudsOnTheGround(c, pad, 2.6, 2),
    every(0.1, () => c.rumble(0.22)),
  );
  // Up, right round the map, and back over the launch pad.
  const [w, high] = [c.wide * 0.68, c.sky * 0.52];
  const at = (x: number, y: number, z: number): Vector3 => new Vector3(x * w, y * high, z);
  const trip = [
    above(pad, high * 0.45), above(pad, high * 1.05, w * 0.12), at(0.75, 1.12, 0.1), at(1, 0.98, 0.7), at(0.45, 0.9, 1.15), at(-0.4, 0.92, 1.15), at(-1, 0.98, 0.6),
    at(-0.8, 1.15, -0.25), at(-0.1, 1.22, -0.5), above(pad, high * 0.95, w * 0.1), above(pad, high * 0.8),
  ];
  c.sound('rocket-fly', 0.6, 1.2);
  yield* during(
    me.fly(trip, 6.2, {
      lead: 'head',
      // It hangs back at first, and then it is off.
      curve: (t) => (t < 0.3 ? 1.9 * t * t : 0.171 + 1.14 * (t - 0.3) + (t > 0.72 ? -0.6 * (t - 0.72) ** 2 * (1 + (t - 0.72) * -1.5) : 0)) / 0.9425,
      along: (t) => {
        part.size = 1 - 0.42 * Math.min(1, Math.max(0, (t - 0.12) * 4)) * Math.min(1, (1 - t) * 4);
        fire.size.set(1.25, 1.5 + sin(t * 160) * 0.25, 1.25);
      },
    }),
    billow(c, me, 1.9),
    during(wait(0.9), cloudsOnTheGround(c, pad, 2.9, 2), every(0.1, () => c.rumble(0.3))),
  );
  // Down again, sitting on its flame.
  const from = me.feet;
  yield* during(
    over(2.3, (t) => {
      me.put(new Vector3().lerpVectors(from, pad, t));
      part.roll = sin(t * PI * 3) * 0.05 * (1 - t);
      fire.size.set(1.2 - t * 0.5, 1.3 - t * 0.95 + sin(t * 90) * 0.1, 1.2 - t * 0.5);
    }, curves.out),
    after(0.8, cloudsOnTheGround(c, pad, 1.7, 1)),
    billow(c, me, 1, 0.09),
  );
  c.thud(pad, 0.4);
  me.hide('fire');
  me.pose('a');
  yield* me.squish(0.16, 0.6);
  c.stars(me.at(1), 8);
}

/** Flies through a ring of places in the air, and back to where it was floating. */
function* tripRound(c: Cast, me: Player, places: readonly Vector3[], seconds: number, small = 0.55): Script {
  const fire = me.toy.limb('fire');
  me.pose('b');
  me.hide('trail');
  yield* over(0.35, (t) => {
    me.part.squash = 0.15 * t;
    fire.size.setScalar(1 + t * 0.5);
  });
  me.part.squash = 0;
  yield* during(
    me.fly([...places, me.home], seconds, { lead: 'head', along: (t) => (me.part.size = 1 - (1 - small) * Math.min(1, t * 5, (1 - t) * 5)) }),
    every(0.05, () => {
      c.puff(tail(me), { colours: SMOKE, count: 1, size: 1.1, life: 1.1, way: new Vector3(0, -0.3, 0), stray: 0.2, gravity: 0 });
      c.throw('star', tail(me), { colours: EMBERS, count: 1, way: new Vector3(0, -0.6, 0), stray: 0.5, size: 0.8, life: 0.8, gravity: 0 });
    }),
  );
  me.pose('a');
  yield* me.squish(0.12, 0.4);
}

/** A ring of places round something that floats. */
const orbit = (centre: Vector3, r: number, laps: number, tilt = 0.35): Vector3[] =>
  Array.from({ length: Math.round(laps * 8) }, (_, i) => {
    const a = -PI / 2 + (i / 8) * PI * 2;
    return new Vector3(centre.x + cos(a) * r * -1, centre.y + sin(a) * r * tilt, centre.z - sin(a) * r * 0.75);
  });

/** Lights up. When all five are lit, there is no holding the rocket back. */
const countLight: Act = solo(function* (c, me) {
  me.keep('b');
  yield* me.jump({ high: 0.3, seconds: 0.4 });
  c.throw('star', me.at(0.8), { colours: EMBERS, count: 8, way: new Vector3(0, 1.4, 0), stray: 1, size: 1.1, life: 0.9 });
  c.memory.set(me.id, 1);
  yield* me.twirl(1, 0.4);
  const lit = [1, 2, 3, 4, 5].filter((n) => c.memory.has(`light-${n}`)).length;
  if (lit < 5 || c.memory.has('gone')) return;
  c.memory.set('gone', 1);
  yield* wait(0.8);
  c.sound('launch', 0.9);
  c.start('rocket');
});

/** Pops up out of one crater after another. */
const peekaboo = (...craters: readonly (readonly [number, number])[]): Act =>
  solo(function* (c, me) {
    me.pose('b');
    yield* me.bounce(1, 0.3);
    yield* burrow(c, me, craters.map(([x, z]) => c.mark(x, z)), MOONDUST);
    c.sound('alien', 0.6);
    yield* me.dance(4, 1.2);
  });

export const space: readonly PageActs[] = [
  {
    // Helmet on, then off to see whether the rocket is ready.
    pip: act(['rocket'], function* (c, me) {
      const rocket = c.who('rocket');
      yield* me.slide('spare', [-0.1, 0.34, 0.02], 0.4);
      me.pose('b');
      c.sound('pop', 0.5);
      yield* me.squish(0.2, 0.4);
      yield* me.go(above(rocket.feet, 0, -rocket.wide * 0.75, 0.35), { gait: 'step', speed: 1.5 });
      yield* me.face(rocket, 0.2);
      for (let i = 0; i < 2; i += 1) {
        yield* me.bend('armR', [-105, 0, 0], 0.13);
        c.sound('tap', 0.6);
        yield* all(me.bend('armR', [-70, 0, 0], 0.13), rocket.squish(0.05, 0.15));
      }
      rocket.pose('b');
      rocket.hide('smoke');
      yield* all(during(rocket.shiver(0.9, 1), cloudsOnTheGround(c, rocket.home, 1.2, 1)), me.jump({ high: 0.35, seconds: 0.45 }));
      rocket.pose('a');
      yield* me.goHome({ gait: 'step', speed: 1.6 });
      yield* me.cheer(2, 0.35);
    }),
    rocket: solo(blastOff),
    // Beep, boop, one quarter turn at a time.
    robot: solo(function* (c, me) {
      me.pose('b');
      yield* me.bend('head', [0, 360, 0], 0.7);
      me.toy.limb('head').turn.y = 0;
      for (let i = 1; i <= 4; i += 1) {
        c.sound('tap-light', 0.35, 0, 0.8 + i * 0.12);
        yield* all(me.turn(14 + i * 90, 0.2), me.bend('armL', [i % 2 ? -80 : 0, 0, 0], 0.2), me.bend('armR', [i % 2 ? 0 : -80, 0, 0], 0.2), me.bounce(1, 0.1, 0.24));
      }
      c.throw('star', me.at(1.05), { colours: ['#7ae0ff', '#fff36b'], count: 6, way: new Vector3(0, 1, 0), stray: 0.8 });
      yield* me.tour([c.spot(0.5, 0.96), c.spot(0.2, 0.9), c.spot(0.4, 0.72), me.home], { gait: 'glide', speed: 1.8 });
      yield* me.front(0.2);
      c.puff(me.at(1), { count: 4, size: 1 });
      yield* me.squish(0.2);
    }),
  },
  { 'light-1': countLight, 'light-2': countLight, 'light-3': countLight, 'light-4': countLight, 'light-5': countLight, rocket: solo(blastOff) },
  {
    rocket: act(['earth'], function* (c, me) {
      const earth = c.who('earth');
      yield* during(tripRound(c, me, orbit(earth.at(0.35), earth.wide * 0.95, 1.6), 5.2, 0.5), earth.twirl(1, 5));
    }),
    // Round goes the world, and round goes the satellite.
    earth: act(['satellite'], function* (c, me) {
      const satellite = c.who('satellite');
      me.pose('b');
      satellite.pose('b');
      yield* all(
        me.twirl(2, 3.4),
        over(3.4, (t) => (me.part.size = 1 + 0.14 * sin(t * PI)), curves.even),
        satellite.fly([...orbit(me.at(0.45), me.wide * 0.9, 1.25, -0.25), satellite.home], 3.6, { lead: 'none' }),
        after(0.8, () => c.hearts(me.at(1), 6)),
        after(2, () => c.hearts(me.at(1), 6)),
      );
    }),
    // Calling Earth!
    satellite: act(['earth'], function* (c, me) {
      const earth = c.who('earth');
      me.pose('b');
      const flap = me.swing('wingL', [0, 30, 0], 3, 1.8);
      yield* during(all(flap, me.swing('wingR', [0, -30, 0], 3, 1.8), me.lean(-10, 16, 0.4)), every(0.2, () => {
        const from = me.at(0.9);
        c.throw('star', from, { colours: ['#7ae0ff', '#ffffff'], count: 1, way: earth.at(0.5).sub(from).multiplyScalar(1.5), stray: 0.12, size: 1.1, life: 0.9, gravity: 0 });
        c.sound('tap-light', 0.2, 0, 1.6);
      }));
      yield* all(earth.squish(0.16, 0.7), earth.twirl(1, 0.9), after(0.1, () => c.stars(earth.at(0.9), 10)), me.twirl(1, 0.9));
    }),
  },
  {
    // On the Moon it takes a long time to come down.
    pip: solo(function* (c, me) {
      me.pose('b');
      const land = (): void => {
        c.puff(me.feet, { colours: MOONDUST, count: 7, size: 1.3, life: 1.3, way: new Vector3(0, 0.4, 0), stray: 0.9, gravity: 0 });
        c.sound('bounce', 0.5, 0, 0.7);
      };
      const hop = function* (to: Vector3, high: number, seconds: number, spin = 0, flip = 0): Script {
        yield* me.jump({ to, high, seconds, spin, flip });
        land();
      };
      yield* hop(c.spot(0.16, 0.8), 0.95, 1.25);
      yield* hop(c.spot(-0.5, 0.34), 1.25, 1.5, 1);
      yield* hop(me.home, 0.8, 1.35, 0, 1);
      yield* me.front(0.2);
      yield* me.swing('flag', [0, 0, 20], 3, 0.9);
    }),
    // Over the bumps, and one enormous jump.
    buggy: solo(function* (c, me) {
      me.pose('b');
      const dusty = (): Script => every(0.07, () => c.puff(me.at(0.08, -0.5), { colours: MOONDUST, count: 1, size: 1.2, life: 1, way: new Vector3(0, 0.4, 0), stray: 0.3, gravity: 0 }));
      yield* during(me.tour([c.spot(0.74, 0.6), c.spot(0.5, 0.88), c.spot(0.08, 0.84)], { gait: 'roll', speed: 2 }), dusty());
      yield* all(me.jump({ to: c.spot(-0.5, 0.3), high: 1.9, seconds: 1.6 }), me.turn(-100, 0.6), after(0.15, me.lean(-22, 0, 0.5)));
      c.thud(me.feet, 0.35);
      yield* during(me.tour([c.spot(-0.3, 0.12), c.spot(0.1, 0.16), me.home], { gait: 'roll', speed: 2.1 }), dusty());
      yield* me.front(0.3);
    }),
    alien: peekaboo([0.16, 0.62], [0.86, 0.6], [-0.36, -0.2]),
  },
  {
    // Saturn does the hula hoop.
    saturn: solo(function* (c, me) {
      me.pose('b');
      const rings = me.toy.limb('rings');
      yield* during(over(3.2, (t) => {
        const near = Math.min(1, t * 6, (1 - t) * 6);
        const a = t * PI * 2 * 5;
        rings.turn.set(sin(a) * 0.3 * near, 0, cos(a) * 0.3 * near);
        rings.shift.y = sin(t * PI * 4) * 0.16 * near;
        me.part.offset.x = cos(a) * 0.09 * near;
        me.part.roll = sin(a) * 0.12 * near;
      }, curves.even), every(0.16, () => c.throw('star', me.at(0.5), { colours: ['#ffe9a8', '#ffc9e0', '#ffffff'], count: 2, way: new Vector3(0, 0.2, 0.2), stray: 1.6, size: 0.9, life: 0.8, gravity: 0 })));
      yield* me.squish(0.12);
    }),
    // A dust storm, and a very dizzy planet.
    mars: solo(function* (c, me) {
      me.pose('b');
      yield* during(all(me.twirl(4, 2.4), me.swell(1.18, 0.5)), every(0.05, () => {
        const a = random() * PI * 2;
        c.puff(above(me.at(0.5), 0, cos(a) * me.wide * 0.6, sin(a) * 0.4), { colours: ['#f4a478', '#ffc9a4', '#e88a5c'], count: 1, size: 1.1, life: 0.9, way: new Vector3(-sin(a) * 1.4, 0.2, cos(a)), stray: 0.2, gravity: 0 });
      }));
      me.pose('a');
      yield* all(me.swell(1, 0.4), me.dance(3, 1.2, 14));
    }),
    // A figure of eight, round both of them.
    rocket: act(['saturn', 'mars'], function* (c, me) {
      const [saturn, mars] = [c.who('saturn'), c.who('mars')];
      const round = (them: Player, way: 1 | -1): Vector3[] => [0, 1, 2, 3, 4].map((i) => {
        const a = PI * 0.25 + (i / 4) * PI * 1.5;
        const r = them.wide * 0.8;
        return above(them.at(0.2), -cos(a) * r * 0.45, sin(a) * r * way * -1, cos(a) * r * 0.8);
      });
      yield* all(
        tripRound(c, me, [...round(mars, -1), above(me.home, 0.3), ...round(saturn, 1)].map((at) => within(c, at, 0.3)), 6, 0.5),
        after(1.3, all(mars.twirl(1, 1.2), mars.squish(0.12))),
        after(3.7, all(saturn.twirl(1, 1.2), saturn.squish(0.12))),
      );
    }),
    // Up, up, up in a bubble, and pop!
    alien: solo(function* (c, me) {
      me.pose('b');
      me.still();
      me.part.pivot = 0.5;
      const up = above(me.home, c.sky * 0.42, -0.3);
      yield* me.squish(0.2, 0.3);
      yield* during(over(2.2, (t) => {
        me.put(new Vector3().lerpVectors(me.home, up, t));
        me.part.offset.x += sin(t * PI * 4) * 0.2;
        me.part.pitch = t * PI * 4;
      }), every(0.12, () => c.bubbles(me.at(0.4), 1)));
      me.part.pitch = me.part.pivot = 0;
      yield* me.wave(0.5);
      c.sound('pop', 0.8);
      c.throw('bubble', me.at(0.5), { colours: ['#e6fbff', '#d2ffd8'], count: 12, way: new Vector3(0, 0, 0), stray: 1.8, life: 0.7 });
      yield* over(0.75, (t) => me.put(new Vector3().lerpVectors(up, me.home, t)), curves.bounce);
      c.dust(me.feet, 4);
      yield* me.squish(0.3, 0.6);
    }),
  },
];
