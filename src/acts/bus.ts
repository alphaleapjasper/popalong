import { Vector3 } from 'three';
import { above, act, after, all, always, curves, during, every, flight, lap, loopTheLoop, over, solo, times, wait, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, random } = Math;
const SOIL = ['#8a5a3a', '#a9764c', '#6f4630'];

const exhaust = (c: Cast, me: Player): Script => every(0.09, () => c.puff(me.at(0.1, -0.75), { colours: ['#ffffff', '#ece8f0'], count: 1, size: 1, life: 0.7, way: new Vector3(0, 0.35, 0), stray: 0.25 }));

/** Hops on the roof, has a ride round the page, and hops off again. */
function* ride(c: Cast, bus: Player, bunny: Player, trip: readonly Vector3[]): Script {
  const seat = (): Vector3 => bus.at(0.9, -0.05);
  yield* bunny.jump({ to: seat(), high: 0.6, seconds: 0.6 });
  c.sound('pop', 0.5);
  bunny.still();
  const riding = (): Script => always(() => {
    bunny.put(seat());
    bunny.part.heading = bus.part.heading * 0.5;
  });
  yield* during(bus.squish(0.12, 0.4), riding());
  bunny.pose('b');
  c.sound('bus', 0.6);
  yield* during(bus.tour([...trip, bus.home], { gait: 'roll', speed: 2.3 }), riding(), exhaust(c, bus), every(0.45, () => c.notes(bunny.at(1.05))));
  yield* during(bus.front(0.3), riding());
  bunny.part.walks = true;
  yield* bunny.jump({ to: bunny.home, high: 0.7, seconds: 0.7 });
  yield* all(bunny.front(0.2), bus.bounce(1, 0.12));
  c.hearts(bunny.at(1), 4);
}

/** Down the road, out of sight, and back in from the other end. The street goes on past the edge of the book. */
function* roundTheBlock(c: Cast, me: Player): Script {
  const { home } = me;
  const far = c.wide + 6.4;
  const lane = (x: number): Vector3 => new Vector3(x, 0, home.z);
  yield* me.drive([lane(home.x + 1.6), lane(far * 0.6), lane(far)], 3.5, (t) => t * t * (1.62 - 0.62 * t));
  me.put(lane(-far));
  yield* wait(0.5);
  c.sound('bus', 0.4);
  yield* me.drive([lane(-far * 0.5), lane(home.x - 1.2), home], 3.7, (t) => 1 - (1 - t) ** 1.9);
  // It rocks on its springs when it has stopped.
  yield* wait(0.9);
}

export const bus: readonly PageActs[] = [
  {
    bus: act(['bunny'], function* (c, me) {
      const bunny = c.who('bunny');
      if (c.world.place) {
        bunny.look(me.at(0.6));
        yield* all(me.squish(0.25, 0.5), after(0.25, () => c.sound('bus', 0.7)));
        yield* all(roundTheBlock(c, me), bunny.wave(1.4, 'armR'));
        return;
      }
      yield* all(me.go(c.spot(-0.34, 0.4), { gait: 'roll', speed: 2 }), bunny.wave(0.6));
      yield* ride(c, me, bunny, [c.spot(-0.5, 0.14), c.spot(0, 0.04), c.spot(0.5, 0.2), c.spot(0.5, 0.5)]);
    }),
    bunny: act(['bus'], function* (c, me) {
      const vehicle = c.who('bus');
      if (c.world.place) {
        me.look(vehicle.at(0.6));
        yield* me.wave(0.9, 'armR');
        yield* me.go(new Vector3(me.home.x + 1.75, me.home.y, me.home.z - 0.1), { gait: 'lope', speed: 1.7 });
        c.sound('bus', 0.5);
        yield* all(vehicle.squish(0.3, 0.6), me.nod(2, 0.7, 14));
        yield* me.go(me.home, { gait: 'lope', speed: 1.7 });
        yield* me.front(0.45);
        return;
      }
      yield* me.wave(0.5);
      yield* me.go(above(vehicle.feet, 0, -vehicle.wide * 0.55, 0.45), { gait: 'hop', speed: 2.1 });
      yield* ride(c, vehicle, me, [c.spot(0.48, 0.5), c.spot(0.5, 0.16), c.spot(0, 0.04), c.spot(-0.45, 0.2), c.spot(-0.3, 0.5)]);
    }),
    // Red means stop. Green means go!
    light: act(['bus'], function* (c, me) {
      const vehicle = c.who('bus');
      if (c.world.place) {
        for (let i = 0; i < 2; i += 1) {
          me.pose(i ? 'b' : 'a');
          c.sound('tap-light', 0.4);
          yield* wait(0.45);
        }
        yield* roundTheBlock(c, vehicle);
        me.pose('a');
        return;
      }
      yield* vehicle.lean(-8, 0, 0.2);
      yield* all(vehicle.lean(0, 0, 0.3), vehicle.squish(0.1, 0.4));
      yield* times(3, function* () {
        me.pose('b');
        yield* me.squish(0.06, 0.2);
        me.pose('a');
        c.sound('tap-light', 0.4);
        yield* wait(0.25);
      });
      me.pose('b');
      c.throw('star', me.at(0.8, 0.2), { colours: ['#6fe07a', '#d6ffd0'], count: 8, way: new Vector3(0, 0.8, 0.2), stray: 1 });
      yield* all(me.bounce(1, 0.2), after(0.15, () => c.sound('bus', 0.7)));
      yield* during(vehicle.tour([c.spot(0.48, 0.46), c.spot(0.4, 0.1), c.spot(-0.1, 0.04), c.spot(-0.5, 0.22), c.spot(-0.35, 0.5), vehicle.home], { gait: 'roll', speed: 3 }), exhaust(c, vehicle));
      yield* vehicle.front(0.3);
    }),
  },
  {
    // Out of sight at one end of the bridge, and back in at the other.
    train: solo(function* (c, me) {
      me.pose('b');
      me.hide('smoke');
      const { home, part, wide } = me;
      const end = c.wide + wide * 0.35;
      part.heading = PI / 2 - 0.12;
      const steam = every(0.12, () => c.puff(me.at(1.02, 0.55), { colours: ['#ffffff', '#f1edf6'], count: 1, size: 1.6, life: 1.4, way: new Vector3(-0.5, 0.9, 0), stray: 0.15 }));
      const roll = function* (from: number, to: number, seconds: number, curve: (t: number) => number): Script {
        yield* over(seconds, (t) => {
          const x = from + (to - from) * t;
          me.put(new Vector3(x, home.y + Math.abs(sin(x * 7)) * 0.012, home.z));
          part.size = Math.max(0.001, Math.min(1, (end - Math.abs(x)) / (wide * 0.4)));
        }, curve);
      };
      yield* during((function* () {
        yield* roll(home.x, end, 1.9, curves.in);
        c.sound('train', 0.5);
        yield* wait(0.3);
        yield* roll(-end, home.x, 2.3, curves.out);
      })(), steam);
      yield* all(me.front(0.3), me.squish(0.08, 0.5));
    }),
    // Over the waves.
    boat: solo(function* (c, me) {
      me.pose('b');
      const { home } = me;
      const wake = every(0.16, () => c.throw('drop', me.at(0.05, -0.4), { colours: ['#d8f6ff', '#8fe0ff'], count: 3, way: new Vector3(0, 0.9, 0), stray: 0.5, life: 0.5 }));
      yield* during(me.tour([above(home, 0, 0.75, 0.1), above(home, 0, 0.35, 0.22), above(home, 0, -0.9, 0.18), above(home, 0, -1.2, 0), above(home, 0, -0.5, -0.1), home], { gait: 'glide', speed: 1.35 }, (t) => {
        // The faster it goes, the more it feels the waves.
        me.part.pitch = sin(t * PI * 7) * 0.045 * sin(t * PI);
        me.part.offset.y += sin(t * PI * 7 - 0.8) * 0.018 * sin(t * PI);
      }), wake);
      me.part.pitch = 0;
      c.splash(me.at(0, 0.3), 0.7);
      yield* me.front(0.8);
    }),
    // Look, one wheel!
    bear: solo(function* (c, me) {
      me.pose('b');
      const puffs = (): Script => every(0.1, () => c.dust(me.at(0.02, -0.3), 1));
      const half = (me.toy.trait('axles') * me.actor.fit.scale) / 2;
      const round = [c.spot(-0.05, 0.76), c.spot(0.42, 0.86), c.spot(0.6, 0.74), c.spot(0.42, 0.6), c.spot(-0.1, 0.62), c.spot(-0.5, 0.6), c.spot(-0.68, 0.72), c.spot(-0.56, 0.84), c.spot(-0.3, 0.8), c.spot(0, 0.72), me.home];
      yield* during(me.drive(round.slice(0, -3), 4.6, curves.smooth, (t) => {
        // Up on its back wheel, which stays on the road.
        const up = 0.3 * sin(PI * Math.max(0, Math.min(1, (t - 0.44) / 0.2)));
        me.part.pitch = -up;
        me.part.offset.y += sin(up) * half;
      }), puffs());
      me.part.pitch = 0;
      yield* me.go(me.home, { gait: 'roll', speed: 1.4 });
      yield* me.front(0.4);
      // One paw off the handlebars, just for a moment.
      yield* all(me.bend('armR', [-62, 0, -24], 0.35), me.bend('jaw', [14, 0, 0], 0.3));
      yield* me.swing('armR', [0, 0, 16], 2, 0.7);
      yield* all(me.bend('armR', [0, 0, 0], 0.35), me.bend('jaw', [0, 0, 0], 0.3));
    }),
  },
  {
    // Dig, swing round, and tip it in. Twice.
    digger: act(['dumptruck'], function* (c, me) {
      const truck = c.who('dumptruck');
      yield* me.go(above(truck.feet, 0, -truck.wide * 0.98, 0.1), { gait: 'roll', speed: 1.7, faces: false });
      yield* times(2, function* () {
        yield* me.turn(10, 0.35);
        me.pose('a');
        c.sound('digger', 0.4);
        yield* all(me.bend('arm1', [28, 0, 0], 0.4), me.bend('arm2', [-14, 0, 0], 0.4));
        c.throw('bead', me.at(0.1, 0.75), { colours: SOIL, count: 10, way: new Vector3(0, 1.6, 0.2), stray: 0.9, size: 1.4, life: 0.7 });
        c.rumble(0.2);
        me.pose('b');
        yield* all(me.bend('arm1', [-18, 0, 0], 0.5), me.bend('arm2', [0, 0, 0], 0.5));
        yield* me.turn(80, 0.5);
        const pour = every(0.04, () => c.throw('bead', above(truck.at(0.98, -0.1), 0.12), { colours: SOIL, count: 2, way: new Vector3(0, -0.6, 0), stray: 0.45, size: 1.5, life: 0.5, from: 0.16 }));
        yield* during(all(me.bend('arm3', [40, 0, 0], 0.45), after(0.15, truck.squish(0.1, 0.6))), pour);
        c.sound('bump', 0.5);
        me.pose('a');
        yield* me.bend('arm3', [0, 0, 0], 0.2);
      });
      yield* all(me.goHome({ gait: 'roll', speed: 1.7, faces: false }), after(0.2, truck.bounce(2, 0.1)));
    }),
    // Off it goes, and out it all slides.
    dumptruck: solo(function* (c, me) {
      yield* during(me.tour([c.spot(0.6, 0.72), c.spot(0.3, 0.9)], { gait: 'roll', speed: 1.8 }), exhaust(c, me));
      yield* me.turn(118, 0.5);
      c.sound('dumptruck', 0.5);
      me.pose('b');
      yield* wait(0.35);
      yield* during(me.shiver(1.3, 1), every(0.05, () => c.throw('bead', me.at(0.4, -0.62), { colours: SOIL, count: 2, way: new Vector3(-0.7, 0.2, 0.2), stray: 0.5, size: 1.7, life: 0.9, from: 0.12 })));
      c.dust(me.at(0.05, -0.7), 9);
      me.pose('a');
      yield* wait(0.3);
      yield* during(me.tour([c.spot(0.1, 0.62), me.home], { gait: 'roll', speed: 1.9 }), exhaust(c, me));
      yield* me.front(0.3);
    }),
    // Round and round and round.
    mixer: solo(function* (c, me) {
      me.pose('b');
      const drum = me.toy.limb('spindrum');
      yield* during(
        me.tour([c.spot(0.4, 0.96), c.spot(0.76, 0.84), c.spot(0.5, 0.74), c.spot(0, 0.9), c.spot(-0.5, 0.92), c.spot(-0.3, 0.76), me.home], { gait: 'roll', speed: 2.4 }),
        always((dt) => (drum.turn.z += dt * 9)),
        every(0.1, () => c.throw('drop', me.at(0.75, -0.45), { colours: ['#cfc8c0', '#e6e0d8'], count: 1, way: new Vector3(0, 0.6, 0), stray: 0.5, size: 1.2, life: 0.7 })),
      );
      drum.turn.z = 0;
      yield* all(me.front(0.3), me.dance(3, 1, 6));
    }),
  },
  {
    // Nee-naw! With the police car close behind.
    fire: act(['police'], function* (c, me) {
      const police = c.who('police');
      me.pose('b');
      police.pose('b');
      const trip = [c.spot(0.52, 0.62), c.spot(0.5, 0.2), c.spot(0, 0.06), c.spot(-0.48, 0.22), c.spot(-0.35, 0.62)];
      yield* during(all(me.tour([...trip, me.home], { gait: 'roll', speed: 2.8 }), after(0.35, police.tour([c.spot(0, 0.76), ...trip, police.home], { gait: 'roll', speed: 3.1 }))), exhaust(c, me), every(0.1, () => c.throw('star', me.at(1), { colours: ['#ff5d5d', '#5db8ff'], way: new Vector3(0, 0.4, 0), stray: 0.8, size: 0.8, life: 0.5 })));
      yield* all(me.front(0.3), police.front(0.3));
    }),
    // Up, all the way round, and a wobbly landing.
    helicopter: solo(function* (c, me) {
      me.pose('b');
      yield* me.lean(14, 0, 0.3);
      yield* flight(c, me, 4.6, c.wide * 0.62, 0.55, 1.7);
      const { home } = me;
      const ground = c.spot(-0.44, 0.34);
      yield* over(0.9, (t) => me.put(new Vector3().lerpVectors(home, ground, t)));
      c.dust(ground, 12);
      yield* me.squish(0.12, 0.4);
      yield* over(0.8, (t) => me.put(new Vector3().lerpVectors(ground, home, t)));
    }),
    police: solo(function* (c, me) {
      me.pose('b');
      yield* during(me.tour([c.spot(0, 0.88), c.spot(0.5, 0.84), c.spot(0.72, 0.62)], { gait: 'roll', speed: 3 }), exhaust(c, me));
      // A handbrake turn.
      yield* during(all(me.twirl(1.5, 0.7), me.go(c.spot(0.45, 0.8), { gait: 'glide', speed: 1.6, faces: false })), every(0.05, () => c.dust(me.at(0.03), 2)));
      yield* during(me.tour([c.spot(0, 0.92), me.home], { gait: 'roll', speed: 3 }), exhaust(c, me));
      yield* me.front(0.3);
    }),
  },
  {
    // Loop the loop!
    plane: solo(function* (c, me) {
      const { home } = me;
      const trail = (): Script => every(0.045, () => c.puff(me.at(0.45, -0.6), { colours: ['#ffffff', '#ffe3ea', '#e3f1ff'], count: 1, size: 1.1, life: 1.7, way: new Vector3(0, 0, 0), stray: 0.05, gravity: 0 }));
      yield* during((function* () {
        yield* me.fly([above(home, -0.3, 0.7, 0.8)], 0.8);
        yield* loopTheLoop(me, 0.62, 1.5, 1);
        yield* me.fly([above(home, 0.1, c.wide * 0.9, 0.7), above(home, 0.35, c.wide * 0.75, -0.2), above(home, 0.5, 0, -0.3), above(home, 0.2, -c.wide * 0.35, 0), home], 2.8, { bank: 1.2 });
      })(), trail());
      yield* me.front(0.4);
    }),
    // A puff of fire, and up it goes. Slowly, slowly down.
    balloon: solo(function* (c, me) {
      const { home } = me;
      me.pose('b');
      yield* me.squish(0.1, 0.5);
      const up = above(home, c.sky * 0.3, -0.4, 0.2);
      yield* during(over(2.2, (t) => {
        me.put(new Vector3().lerpVectors(home, up, t));
        me.part.offset.x += sin(t * PI * 1.5) * 0.12 * t;
      }), every(0.1, () => c.throw('star', me.at(0.35), { colours: ['#ffe05a', '#ff9a3c'], way: new Vector3(0, 0.9, 0), stray: 0.15, size: 0.7, life: 0.4 })), me.twirl(1, 2.2));
      me.pose('a');
      yield* over(3, (t) => {
        me.put(new Vector3().lerpVectors(up, home, t));
        me.part.offset.x += -sin(t * PI * 1.5 + PI / 2) * 0.12 * (1 - t);
      });
    }),
    bus: act(['bunny'], function* (c, me) {
      const bunny = c.who('bunny');
      yield* all(me.go(c.spot(-0.3, 0.5), { gait: 'roll', speed: 2 }), bunny.wave(0.5));
      yield* ride(c, me, bunny, [c.spot(-0.5, 0.2), c.spot(0, 0.1), c.spot(0.5, 0.3), c.spot(0.45, 0.64)]);
    }),
    // Bye-bye!
    bunny: solo(function* (c, me) {
      yield* me.wave(0.7);
      yield* lap(c, me, 'hop', 2.3, 1.1, 0.35);
      yield* me.jump({ high: 0.75, seconds: 0.7, spin: 1 });
      yield* all(me.wave(0.8), kisses(c, me));
    }),
  },
];

/** A few kisses, blown at whoever is leaving. */
function* kisses(c: Cast, me: Player): Script {
  for (let i = 0; i < 3; i += 1) {
    c.throw('heart', me.at(0.8, 0.2), { colours: ['#ff5d7a', '#ff93a8'], count: 1 + Math.round(random()), way: new Vector3(0.7, 0.9, 0.1), stray: 0.2, size: 1.5, life: 1.3, gravity: 0.1 });
    yield* wait(0.35);
  }
}
