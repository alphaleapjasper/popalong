import { Vector3 } from 'three';
import { above, act, after, all, always, burrow, call, curves, during, every, flight, over, solo, wait, snoring, within, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI } = Math;
const PAPER = ['#ff6f59', '#ffc93c', '#4cb8e8', '#8a63d2', '#4fb35a', '#ffffff'];

const speeding = (c: Cast, me: Player): Script => every(0.06, () => c.dust(me.at(0.02, -0.4), 1));

const confetti = (c: Cast, count = 34): void => {
  for (const side of [-1, 1]) c.throw('paper', new Vector3(side * c.wide * 0.7, 0.3, 0.9), { colours: PAPER, count, way: new Vector3(-side * 1.4, 5.2, -0.5), stray: 1.6, size: 1.3, life: 2.6 });
};

/** Out of breath. */
function* pant(me: Player, breaths = 4): Script {
  yield* over(breaths * 0.28, (t) => (me.part.squash = sin(t * breaths * PI * 2) * 0.07), curves.even);
  me.part.squash = 0;
}

/** Step. Step. Step. */
function* plod(c: Cast, me: Player, places: readonly Vector3[], speed = 0.85): Script {
  yield* during(me.tour(places, { gait: 'step', speed, curve: curves.even }), every(0.42, () => c.beat('steps', 0.3)));
}

/** On your marks... and the hare is gone, before the flag is all the way down. */
function* theStart(c: Cast): Script {
  const [hare, tortoise, robin] = [c.who('hare'), c.who('tortoise'), c.who('robin')];
  yield* all(hare.lean(16, 0, 0.35), over(0.35, (t) => (hare.part.squash = 0.12 * t)), tortoise.bend('head', [-14, 0, 0], 0.35), robin.bend('wingL', [0, 0, 60], 0.35));
  yield* hare.shiver(0.6, 1.2);
  robin.pose('b');
  c.sound('whistle', 0.8);
  yield* all(robin.swing('flag', [0, 0, 40], 2, 0.6), robin.jump({ high: 0.35, seconds: 0.4 }), hare.lean(0, 0, 0.1), over(0.1, (t) => (hare.part.squash = 0.12 * (1 - t))));
  hare.pose('b');
  tortoise.pose('b');
  c.sound('zoom', 0.7);
  yield* all(
    during(hare.tour([c.spot(0, 0.86), c.spot(0.6, 0.86), c.spot(0.86, 0.5), c.spot(0.4, 0.22), c.spot(-0.3, 0.24), c.spot(-0.8, 0.5), hare.home], { gait: 'gallop', speed: 3.6 }), speeding(c, hare)),
    plod(c, tortoise, [above(tortoise.home, 0, 0.45, 0.03)], 0.55),
  );
  yield* all(hare.front(0.2), pant(hare), plod(c, tortoise, [tortoise.home], 0.75));
  yield* tortoise.front(0.4);
}

/** It lands on his nose, and he does not even notice. And then he does. */
const tickle: Act = act(['hare'], function* (c, me) {
  const hare = c.who('hare');
  const { home } = me;
  const nose = (): Vector3 => above(hare.spotOf('head'), hare.tall * 0.12, 0, hare.tall * 0.34);
  // A little run first. Then its case opens, and out come the wings.
  me.pose('b');
  yield* me.go(above(home, 0, Math.sign(nose().x - home.x) * 0.32, 0.03), { gait: 'scuttle', speed: 0.8, faces: true });
  me.toy.airborne = true;
  yield* wait(0.3);
  me.toy.airborne = false;
  yield* me.fly([above(me.feet, 0.7, 0.2, 0.1), above(nose(), 0.6, -0.5, 0.4), nose()], 1.9, { bank: 1 });
  const perched = (): Script => always(() => me.put(nose()));
  yield* during(all(me.front(0.2), wait(0.7)), perched());
  yield* during(all(hare.swell(1.09, 0.7), hare.bend('head', [-10, 0, 0], 0.7)), perched());
  c.sound('sneeze', 0.9);
  c.puff(nose(), { count: 12, size: 1.3, life: 0.7, way: new Vector3(-0.6, 0.6, 1), stray: 0.8 });
  yield* all(hare.jump({ high: 0.4, seconds: 0.4, quick: true }), hare.swell(1, 0.2), hare.bend('head', [8, 0, 0], 0.1), me.fly([above(nose(), 1.1, -0.4, 0.3), above(home, 0.9, 0.5, 0.2), home], 1.9, { bank: 2 }));
  yield* all(hare.bend('head', [0, 0, 0], 0.4), me.front(0.3), during(wait(1.4), snoring(c, hare, 1, 0.3)));
});

/** So fast asleep that even the grass moves. */
const fastAsleep: Act = solo(function* (c, me) {
  yield* during(
    over(3.4, (t) => {
      const breath = sin(t * PI * 4 - PI / 2) * 0.5 + 0.5;
      me.part.size = 1 + breath * 0.1;
      me.part.squash = (0.5 - breath) * 0.12;
    }, curves.even),
    snoring(c, me, 1, 0.3),
    every(0.12, () => c.throw('leaf', me.at(0.8, 0.5), { colours: ['#7cc850', '#a6e070'], count: 1, way: new Vector3(sin(me.part.size * 40) * 0.8, 0.5, 0.5), stray: 0.4, size: 0.9, life: 1, gravity: -0.8 })),
  );
  // Scratch, turn over, carry on.
  yield* me.swell(1, 0.2);
  yield* me.swing('legR', [-24, 0, 0], 4, 0.7);
  yield* all(me.lean(0, 12, 0.3), me.squish(0.1, 0.5));
  yield* me.lean(0, 0, 0.4);
});

const lookout: Act = act(['hare'], function* (c, me) {
  const hare = c.who('hare');
  me.pose('b');
  yield* burrow(c, me, [above(hare.home, 0, -hare.wide * 0.5 - me.wide * 0.4, 0.35)]);
  // Shhh!
  yield* me.nod(2, 0.7);
});

const headOverHeels: Act = solo(function* (c, me) {
  me.pose('b');
  yield* me.cheer(2, 0.35);
  yield* me.tumble(above(me.home, 0, -1.1, 0.03), { speed: 1.9 });
  yield* me.tumble(me.home, { speed: 1.9 });
  yield* all(me.cheer(2, 0.4), after(0.2, () => c.throw('paper', me.at(1), { colours: PAPER, count: 12, way: new Vector3(0, 2.4, 0.1), stray: 1.1, size: 1.1, life: 1.6 })));
});

export const hare: readonly PageActs[] = [
  {
    hare: act(['tortoise', 'robin'], (c) => theStart(c)),
    // Slow, but very, very sure.
    tortoise: solo(function* (c, me) {
      me.pose('b');
      yield* me.nod(2, 0.8);
      yield* plod(c, me, [above(me.home, 0, 0.5, 0.08), above(me.home, 0, 0.75, 0)], 0.8);
      yield* plod(c, me, [above(me.home, 0, 0.3, -0.15), me.home], 0.9);
      yield* me.front(0.5);
      yield* me.squish(0.1);
    }),
    robin: act(['hare', 'tortoise'], (c) => theStart(c)),
  },
  {
    // Round the tortoise. And round the tortoise again.
    hare: act(['tortoise'], function* (c, me) {
      const tortoise = c.who('tortoise');
      me.pose('b');
      const ring = (r: number, laps: number): Vector3[] => Array.from({ length: laps * 6 }, (_, i) => {
        const a = PI * 0.25 + (i / 6) * PI * 2;
        return above(tortoise.home, 0, Math.cos(a) * r, sin(a) * 0.55);
      }).map((at) => within(c, at));
      yield* during(all(me.tour([...ring(tortoise.wide * 0.95, 2), me.home], { gait: 'gallop', speed: 4.4 }), after(0.5, tortoise.twirl(2, 2.4))), speeding(c, me));
      yield* all(me.front(0.2), tortoise.dance(3, 1.2, 8));
      yield* pant(me);
    }),
    // He does not stop.
    tortoise: solo(function* (c, me) {
      me.pose('b');
      yield* plod(c, me, [c.spot(-0.1, 0.74), c.spot(0.2, 0.84)], 1);
      c.throw('drop', me.at(0.95, 0.3), { colours: ['#8fe0ff'], count: 5, way: new Vector3(0, 1, 0.2), stray: 0.6 });
      yield* pant(me, 3);
      yield* plod(c, me, [c.spot(-0.1, 0.92), me.home], 1.05);
      yield* me.front(0.4);
    }),
    hedgehog: headOverHeels,
  },
  { hare: fastAsleep, ladybird: tickle, mole: lookout },
  {
    // Tiptoe, tiptoe, right past his nose.
    tortoise: act(['hare'], function* (c, me) {
      const sleeper = c.who('hare');
      me.pose('b');
      const nearby = above(sleeper.home, 0, -0.1, 0.62);
      yield* during(all(me.tour([above(nearby, 0, -0.7, 0.05), nearby], { gait: 'sneak', speed: 1.05 })), every(0.4, () => c.beat('steps', 0.25)), snoring(c, sleeper, 1, 0.3));
      // Did he move?
      yield* all(sleeper.squish(0.14, 0.7), after(0.1, over(0.3, (t) => (me.part.squash = 0.2 * t))));
      yield* wait(0.5);
      yield* all(over(0.3, (t) => (me.part.squash = 0.2 * (1 - t))), me.bend('head', [0, 40, 0], 0.3));
      yield* me.bend('head', [0, 0, 0], 0.3);
      yield* during(me.tour([c.spot(0.76, 0.72), c.spot(0.84, 0.5)], { gait: 'sneak', speed: 1.2 }), snoring(c, sleeper, 1, 0.3));
      yield* me.jump({ high: 0.3, seconds: 0.45 });
      yield* me.tour([c.spot(0.6, 0.9), c.spot(0.1, 0.92), me.home], { gait: 'step', speed: 1.7 });
      yield* me.front(0.3);
    }),
    hare: fastAsleep,
    mole: lookout,
    ladybird: tickle,
  },
  {
    // First! And everybody jumps for joy.
    tortoise: act(['hare', 'robin', 'hedgehog'], function* (c, me) {
      const friends = [c.who('hare'), c.who('robin'), c.who('hedgehog')];
      me.pose('b');
      yield* all(me.jump({ high: 0.55, seconds: 0.6, spin: 1 }), me.swing('cup', [0, 0, 14], 2, 0.7));
      confetti(c);
      c.sound('cheer', 0.5);
      for (const friend of friends) friend.pose('b');
      yield* during(all(me.dance(6, 2.4, 9), ...friends.map((friend, i) => after(i * 0.09, friend.bounce(5, 0.3)))), every(0.22, () => c.stars(me.at(1.05), 2)));
      confetti(c, 22);
      yield* me.squish(0.12);
    }),
    // Well done. You were better than me.
    hare: act(['tortoise'], function* (c, me) {
      const winner = c.who('tortoise');
      yield* me.go(above(winner.home, 0, -winner.wide * 0.5 - me.wide * 0.5, 0.15), { gait: 'trot', speed: 1.7 });
      yield* all(me.turn(62, 0.25), winner.turn(-50, 0.3));
      yield* all(me.lean(20, 0, 0.35), me.bend('head', [16, 0, 0], 0.35));
      yield* wait(0.25);
      yield* all(me.lean(0, 0, 0.3), me.bend('head', [0, 0, 0], 0.3));
      winner.pose('b');
      me.pose('b');
      for (let i = 0; i < 3; i += 1) {
        yield* all(me.bend('armL', [-80, 0, 0], 0.13), winner.bend('armR', [-70, 0, 0], 0.13), me.bounce(1, 0.1, 0.24));
        c.beat('clap', 0.5, 1, 0.16);
        yield* all(me.bend('armL', [-55, 0, 0], 0.13), winner.bend('armR', [-45, 0, 0], 0.13));
      }
      c.hearts(above(me.at(1), 0.05, 0.3), 6);
      yield* all(me.bend('armL', [0, 0, 0], 0.2), winner.bend('armR', [0, 0, 0], 0.2), winner.front(0.3));
      yield* me.goHome({ gait: 'trot', speed: 1.8 });
    }),
    robin: solo(function* (c, me) {
      me.pose('b');
      yield* during(flight(c, me, 3, -2.2, 1.1, 0.5), every(0.09, () => c.throw('paper', me.at(0.3), { colours: PAPER, count: 1, way: new Vector3(0, 0.1, 0), stray: 0.4, size: 1.1, life: 1.8 })));
      yield* all(me.swing('flag', [0, 0, 40], 3, 1), call(me, 2, 0.4));
    }),
    hedgehog: headOverHeels,
    // Up they go. One of them is in a hurry.
    balloons: solo(function* (c, me) {
      const { home } = me;
      me.pose('b');
      const up = above(home, c.sky * 0.28);
      yield* all(over(1.8, (t) => {
        me.put(new Vector3().lerpVectors(home, up, t));
        me.part.offset.x += sin(t * PI * 3) * 0.2;
        me.part.roll = sin(t * PI * 3) * -0.14;
      }), me.twirl(1, 1.8));
      c.sound('pop-balloon', 0.8);
      c.throw('paper', me.at(0.8), { colours: PAPER, count: 40, way: new Vector3(0, 1.2, 0.3), stray: 2.4, size: 1.3, life: 2.2 });
      yield* over(2.4, (t) => {
        me.put(new Vector3().lerpVectors(up, home, t));
        me.part.offset.x += sin(t * PI * 4) * 0.22 * (1 - t);
        me.part.roll = sin(t * PI * 4) * 0.12 * (1 - t);
      });
    }),
  },
];



