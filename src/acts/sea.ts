import { Vector3 } from 'three';
import { above, act, after, all, always, curves, during, every, flight, loopTheLoop, over, round, solo, wait, within, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, abs, random } = Math;
const INK = ['#6b4fa8', '#8a6ac8', '#4b3a86'];

const wake = (c: Cast, me: Player): Script => every(0.12, () => c.bubbles(me.at(0.4, -0.4), 1));

/** Off for a swim, and back again. Each of them has a way of their own. */
const paddle = (rx: number, up: number, rz: number, loops: boolean): Act =>
  solo(function* (c, me) {
    me.pose('b');
    yield* during((function* () {
      if (loops) yield* loopTheLoop(me, 0.5, 1.7, me.actor.def.flip ? -1 : 1);
      yield* flight(c, me, 3.6, rx, up, rz);
    })(), wake(c, me));
    yield* me.wave(0.5);
  });

/** Sideways, sideways, and snap, snap, snap. */
function* crabWalk(c: Cast, me: Player, far: number): Script {
  me.pose('b');
  const side = function* (to: Vector3): Script {
    yield* during(me.go(to, { gait: 'scuttle', speed: 1.9 }), every(0.15, () => c.dust(me.at(0.02), 1)));
  };
  yield* side(within(c, above(me.home, 0, far)));
  yield* snap(c, me, 3);
  yield* side(me.home);
}

function* snap(c: Cast, me: Player, count: number): Script {
  for (let i = 0; i < count; i += 1) {
    yield* all(me.bend('armL', [0, 0, 26], 0.1), me.bend('armR', [0, 0, -26], 0.1), over(0.1, (t) => (me.part.offset.y = 0.12 * t)));
    c.beat('clap', 0.5, 1.3, 0.14);
    c.throw('star', me.at(0.95), { colours: ['#ffffff', '#ffd9a8'], count: 2, way: new Vector3(0, 0.6, 0), stray: 0.7, size: 0.8, life: 0.5 });
    yield* all(me.bend('armL', [0, 0, 0], 0.12), me.bend('armR', [0, 0, 0], 0.12), over(0.12, (t) => (me.part.offset.y = 0.12 * (1 - t))));
  }
}

/** Squeeze, and up. Squeeze, and up. Then a slow drift down. */
const pulse = (side: number): Act =>
  solo(function* (c, me) {
    me.pose('b');
    const { home } = me;
    const high = Math.min(c.sky * 0.9 - home.y, 0.85);
    const beats = 4;
    yield* during(over(2.8, (t) => {
      const beat = (t * beats) % 1;
      const rise = (Math.floor(t * beats) + curves.out(Math.min(1, beat * 1.4))) / beats;
      me.put(above(home, high * Math.min(1, rise), sin(t * PI) * side));
      me.part.squash = beat < 0.3 ? -0.22 * sin((beat / 0.3) * PI) : 0.1 * sin(((beat - 0.3) / 0.7) * PI);
      me.part.roll = sin(t * PI * 2) * -0.12 * Math.sign(side);
    }, curves.even), every(0.2, () => c.bubbles(me.at(0.1), 1)));
    c.throw('star', me.at(0.6), { colours: ['#ffc9e6', '#ffffff', '#c9b8ff'], count: 12, way: new Vector3(0, 0, 0.2), stray: 1.6, size: 0.9, life: 1, gravity: -0.3 });
    const from = me.feet;
    yield* all(me.twirl(1, 2.2), over(2.2, (t) => {
      me.put(new Vector3().lerpVectors(from, home, t));
      me.part.offset.x += sin(t * PI * 4) * 0.1 * (1 - t);
    }));
  });

/** Up out of the water, over in an arc, and in again. */
const leap = (far: number, high: number, flip: number): Act =>
  solo(function* (c, me) {
    const { home, part } = me;
    const down = above(home, -me.tall * 0.55);
    yield* all(over(0.28, (t) => me.put(new Vector3().lerpVectors(home, down, t)), curves.in), me.lean(18, 0, 0.25));
    me.pose('b');
    const arc = function* (from: Vector3, to: Vector3, seconds: number): Script {
      const way = Math.sign(to.x - from.x) || 1;
      part.heading = way * (PI / 2) * 0.85;
      c.splash(above(from, me.tall * 0.4), 0.9);
      yield* during(over(seconds, (t) => {
        me.put(new Vector3().lerpVectors(from, to, t));
        part.offset.y += high * 4 * t * (1 - t);
        part.pitch = flip ? -t * PI * 2 : -Math.atan(high * 2 * (1 - 2 * t)) * 0.8;
      }, curves.even), every(0.06, () => c.throw('drop', me.at(0.3), { colours: ['#d8f6ff', '#8fe0ff'], count: 1, way: new Vector3(0, 0.2, 0), stray: 0.4, life: 0.5 })));
      c.splash(above(to, me.tall * 0.4), 1);
    };
    const there = within(c, above(down, 0, far));
    yield* arc(down, there, 0.95);
    yield* wait(0.12);
    yield* arc(there, down, 0.95);
    part.pitch = 0.2;
    yield* all(over(0.4, (t) => me.put(new Vector3().lerpVectors(down, home, t)), curves.over), me.lean(0, 0, 0.3), me.front(0.4));
  });

export const sea: readonly PageActs[] = [
  {
    // Down into the deep, up with a leap, and whoosh!
    'whale-1': solo(function* (c, me) {
      const { home } = me;
      me.hide('spout');
      const deep = above(home, -me.tall * 0.95);
      c.splash(above(home, 0.3, 0, 0.4), 1.2);
      yield* all(over(0.9, (t) => me.put(new Vector3().lerpVectors(home, deep, t)), curves.in), me.lean(20, 0, 0.6));
      yield* during(wait(0.55), every(0.07, () => c.bubbles(above(home, 0.1, (random() - 0.5) * 1.4, 0.3), 1)));
      me.pose('b');
      me.part.pitch = -0.45;
      c.sound('whale', 0.4);
      c.splash(above(home, 0.2, -0.7, 0.3), 1.6);
      c.splash(above(home, 0.2, 0.7, 0.3), 1.6);
      c.rumble(0.4);
      yield* over(0.75, (t) => me.put(new Vector3().lerpVectors(deep, above(home, 0.55), t)), curves.out);
      yield* all(over(0.5, (t) => me.put(above(home, 0.55 * (1 - t))), curves.in), me.lean(0, 0, 0.5));
      c.splash(above(home, 0.2, 0, 0.6), 1.8);
      // The fountain.
      const hole = (): Vector3 => me.spotOf('spout');
      const jets = [-1, 0, 1].map((side) => ({ side, jet: c.water(hole(), above(hole(), 0.1, side), 0.075) }));
      const flowing = (): Script => always(() => {
        for (const { side, jet } of jets) c.point(jet, hole(), above(hole(), side ? -0.55 : 0.05, side * 0.85, side ? 0.1 : 0.3), side ? 0.85 : 6);
      });
      yield* during(all(me.dance(4, 2.2, 4), wait(2.2)), flowing(), every(0.05, () => c.throw('drop', above(hole(), 0.75, (random() - 0.5) * 1.3), { colours: ['#d8f6ff', '#8fe0ff', '#ffffff'], count: 2, way: new Vector3(0, 0.4, 0.2), stray: 0.8, size: 1.1, life: 0.8 })));
      for (const { jet } of jets) jet.on = false;
      yield* during(me.squish(0.08, 0.6), flowing());
    }),
    // Cartwheels along the beach.
    starfish: solo(function* (c, me) {
      me.pose('b');
      const { home } = me;
      const wheel = function* (to: Vector3, turns: number): Script {
        yield* during(me.tumble(to, { turns, speed: 1.9 }), every(0.1, () => c.dust(me.at(0.02), 1)));
      };
      yield* wheel(c.spot(0.3, 0.94), 2);
      yield* me.squish(0.15, 0.3);
      c.stars(me.at(1), 6);
      yield* wheel(home, 2);
      yield* me.wave(0.5);
    }),
    // Look what is inside!
    clam: solo(function* (c, me) {
      yield* me.shiver(0.5, 2);
      me.pose('b');
      const pearl = c.extra('pearl', me.tall * 0.34, me.at(0.3, 0.12));
      yield* all(pearl.appear(0.3), during(wait(0.4), every(0.05, () => c.bubbles(me.at(0.5), 2))));
      c.sound('sparkle', 0.7);
      const inside = pearl.at.clone();
      yield* all(pearl.toss(inside, 1, 1, 1), after(0.45, () => c.stars(above(inside, 1), 8)));
      yield* pearl.toss(inside, 0.4, 0.5, 1);
      yield* pearl.vanish(0.2);
      me.pose('a');
      c.sound('clap', 0.6);
      yield* me.squish(0.2, 0.5);
    }),
  },
  {
    'turtle-1': paddle(1.7, 0.35, 1.7, false),
    'turtle-2': paddle(-1.7, 1.1, -0.9, true),
    // Up and down, up and down, like a horse at the fair.
    seahorse: solo(function* (c, me) {
      me.pose('b');
      yield* during(me.tour(round(c, me, 0.9, -0.7), { gait: 'glide', speed: 1.2 }, (t) => (me.part.offset.y += abs(sin(t * PI * 5)) * 0.4 * Math.min(1, t * 8, (1 - t) * 8))), every(0.14, () => c.bubbles(me.at(0.7), 1)));
      yield* all(me.front(0.3), me.twirl(1, 0.8));
    }),
  },
  {
    'crab-1': solo((c, me) => crabWalk(c, me, 1)),
    // Shall we dance?
    'crab-2': act(['crab-1', 'crab-3'], function* (c, me) {
      const three = [c.who('crab-1'), me, c.who('crab-3')];
      for (const each of three) each.pose('b');
      for (const way of [1, -1]) {
        yield* all(...three.map((each) => each.go(above(each.home, 0, way * 0.4), { gait: 'scuttle', speed: 1.8 })));
        yield* all(...three.map((each, i) => after(i * 0.08, snap(c, each, 2))));
      }
      yield* all(...three.map((each) => each.go(each.home, { gait: 'scuttle', speed: 1.8 })));
      yield* during(all(...three.map((each, i) => after(i * 0.1, each.jump({ high: 0.6, seconds: 0.6, spin: 1 })))), every(0.2, () => c.notes(me.at(1.2))));
    }),
    'crab-3': solo((c, me) => crabWalk(c, me, -1.1)),
    // Gold!
    chest: solo(function* (c, me) {
      yield* me.shiver(0.6, 2.4);
      me.pose('b');
      yield* me.squish(-0.16, 0.4);
      yield* during(me.shiver(1.8, 1), every(0.05, () => c.throw('coin', me.at(0.55), { colours: ['#ffc93c', '#ffe27a', '#f4a72c'], count: 2, way: new Vector3(0, 3.1, 0.5), stray: 1, size: 1.9, life: 1.5 })), every(0.2, () => c.sound('tap-light', 0.25, 0, 1.4 + random() * 0.6)));
      yield* wait(0.5);
      me.pose('a');
      c.sound('bump', 0.6);
      c.rumble(0.2);
      yield* me.squish(0.2, 0.5);
    }),
  },
  {
    'jellyfish-1': pulse(0.3),
    'jellyfish-2': pulse(-0.3),
    'jellyfish-3': pulse(0.35),
    'jellyfish-4': pulse(-0.35),
    // Poof! Where did the octopus go?
    octopus: solo(function* (c, me) {
      me.pose('b');
      yield* me.dance(4, 1.1, 10);
      const poof = function* (to: Vector3): Script {
        c.sound('pop', 0.7);
        c.puff(me.at(0.45, 0.2), { colours: INK, count: 22, size: 2.4, life: 1.1, way: new Vector3(0, 0.3, 0.1), stray: 1, from: 0.3, gravity: 0 });
        yield* wait(0.18);
        yield* me.swell(0.001, 0.1);
        me.put(to);
        yield* wait(0.5);
        c.bubbles(me.at(0.4), 8);
        yield* me.swell(1, 0.35, curves.over);
        yield* me.wave(0.35, 'leg7');
      };
      yield* poof(c.spot(-0.56, 0.86));
      yield* poof(me.home);
    }),
  },
  {
    'fish-1': leap(1.5, 1.35, 0),
    'fish-2': leap(1.3, 0.9, 0),
    'fish-3': leap(1.4, 1.2, 1),
    'fish-4': leap(-1.4, 1.4, 0),
    'fish-5': leap(-1.5, 1.3, 1),
    // Straight through the hoop.
    dolphin: solo(function* (c, me) {
      const { home, part } = me;
      me.pose('b');
      me.hide('splash');
      const hoop = c.extra('hoop', 1.5, above(home, 0.05, -0.1, 0.35));
      hoop.root.rotation.y = PI / 2 - 0.55;
      yield* hoop.appear(0.4);
      const trip = function* (way: 1 | -1): Script {
        const from = within(c, above(home, -0.75, way * 1.55, 0.35), 0.1);
        const to = within(c, above(home, -0.75, way * -1.75, 0.35), 0.1);
        const start = me.feet;
        yield* over(0.5, (t) => {
          me.put(new Vector3().lerpVectors(start, from, t));
          part.offset.y -= sin(t * PI) * 0.3;
        });
        part.heading = -way * (PI / 2) * 0.9;
        c.splash(above(from, 0.35), 1.2);
        yield* during(over(1.25, (t) => {
          me.put(new Vector3().lerpVectors(from, to, t));
          part.offset.y += 1.3 * 4 * t * (1 - t);
          part.pitch = -Math.atan(2.4 * (1 - 2 * t));
        }, curves.even), after(0.55, () => c.stars(above(home, 0.8, 0, 0.35), 12)));
        c.splash(above(to, 0.35), 1.4);
      };
      yield* trip(1);
      yield* trip(-1);
      yield* all(me.fly([home], 0.7), hoop.vanish(0.4));
      yield* me.front(0.3);
    }),
    // Too much air! Pfffffft.
    pufferfish: solo(function* (c, me) {
      me.pose('b');
      yield* me.swell(1.4, 0.4, curves.over);
      yield* me.swell(1.85, 0.4, curves.over);
      yield* me.swell(2.3, 0.45, curves.over);
      yield* me.shiver(0.5, 2);
      c.sound('whoosh', 0.7);
      const { home } = me;
      const wild = [[0.7, 0.9, -0.2], [1.4, 0.4, -0.3], [0.6, 1.4, -0.8], [-0.5, 0.8, -0.3], [0.9, 0.5, 0], [0.1, 1, -0.4]].map(([x = 0, y = 0, z = 0]) => within(c, above(home, y, x, z)));
      yield* during(all(me.fly([...wild, home], 2.3, { bank: 2.4, curve: curves.out }), me.swell(1, 2)), every(0.03, () => c.puff(me.at(0.4, -0.5), { colours: ['#ffffff', '#dff4ff'], count: 1, size: 0.9, life: 0.6, way: new Vector3(0, 0, 0), stray: 0.3, gravity: 0 })));
      me.pose('a');
      yield* all(me.front(0.3), me.shakeHead(2, 0.7));
    }),
  },
];

