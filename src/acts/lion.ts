import { Vector3 } from 'three';
import { above, act, after, all, always, burrow, call, curves, during, every, flight, lap, over, snoring, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI, random } = Math;
const SAND = ['#e6c07a', '#d4a65a', '#f2d79a'];

/** Up, look left, look right, and down again. Somewhere else. */
const lookout = (...places: readonly (readonly [number, number])[]): Act =>
  solo(function* (c, me) {
    me.pose('b');
    yield* over(0.25, (t) => (me.part.squash = -0.12 * t));
    yield* me.swing('head', [0, 60, 0], 1, 0.9);
    yield* over(0.15, (t) => (me.part.squash = -0.12 * (1 - t)));
    yield* burrow(c, me, places.map(([x, z]) => c.spot(x, z)), SAND);
    yield* me.wave(0.4);
  });

const hurrying = (c: Cast, me: Player): Script => every(0.07, () => c.dust(me.at(0.03, -0.4), 1));

/** Rows of teeth, and a very strong wind. */
function* roar(c: Cast, lion: Player, seconds = 1.3): Script {
  yield* all(lion.lean(-9, 0, 0.4), lion.bend('head', [-20, 0, 0], 0.4), over(0.4, (t) => (lion.part.squash = -0.1 * t)));
  lion.pose('b');
  yield* during(all(lion.lean(9, 0, 0.15), lion.bend('head', [6, 0, 0], 0.15), over(0.15, (t) => (lion.part.squash = -0.1 + 0.15 * t)), wait(seconds), lion.shiver(seconds, 0.6)), every(0.06, () => {
    c.rumble(0.45);
    const way = lion.part.heading;
    c.puff(lion.at(0.62, 0.45), { count: 1, size: 1.1, life: 0.7, way: new Vector3(sin(way) * 2.2, -0.1, cos(way) * 2.2), stray: 0.4, gravity: 0 });
  }));
  yield* all(lion.lean(0, 0, 0.3), lion.bend('head', [0, 0, 0], 0.3), over(0.3, (t) => (lion.part.squash = 0.05 * (1 - t))));
}

/** Nibble, nibble, nibble... until the net wobbles. */
function* nibble(c: Cast, mouse: Player, lion: Player): Script {
  yield* during(mouse.go(above(lion.home, 0, -lion.wide * 0.5 - mouse.wide * 0.35, 0.3), { gait: 'scuttle', faces: true, speed: 2 }), hurrying(c, mouse));
  yield* mouse.turn(70, 0.2);
  for (let i = 0; i < 6; i += 1) {
    yield* mouse.bend('head', [i % 2 ? 18 : -8, 0, i % 2 ? 7 : -7], 0.12);
    c.sound('tap', 0.3, 0, 1.5);
    c.throw('bead', mouse.at(0.65, 0.4), { colours: ['#c9a063', '#a67c45'], count: 3, way: new Vector3(0, 1, 0.2), stray: 0.7, size: 0.8, life: 0.6 });
  }
  yield* mouse.bend('head', [0, 0, 0], 0.1);
  mouse.pose('b');
  lion.pose('b');
  c.sound('pop', 0.9);
  c.throw('bead', lion.at(0.7, 0.3), { colours: ['#c9a063', '#a67c45', '#e2c48c'], count: 22, way: new Vector3(0, 1.4, 0.4), stray: 1.8, size: 1, life: 1 });
  yield* all(lion.stretch('net', [1.16, 0.8, 1.16], 0.3), lion.slide('net', [0, 0.32, 0], 0.4, curves.out), lion.squish(-0.12, 0.6));
}

const lands: Act = act(['friends'], function* (c, me) {
  const friends = c.who('friends');
  const { home } = me;
  const nose = (): Vector3 => above(friends.at(0.98), 0.02, 0, 0.15);
  me.pose('b');
  yield* me.fly([above(home, 0.3, 0.4, 0.6), above(nose(), 0.3, 0.6, 0.4), nose()], 1.8, { bank: 1 });
  const perched = (): Script => always(() => me.put(nose()));
  yield* during(all(me.front(0.2), friends.dance(4, 2, 5)), perched(), every(0.4, () => c.notes(me.at(1))));
  yield* me.fly([above(home, 0.5, -0.7, 0.5), above(home, 0.4, 0.3, 0.2), home], 1.6, { bank: 1.5 });
  yield* me.front(0.3);
});

export const lion: readonly PageActs[] = [
  {
    lion: solo(function* (c, me) {
      yield* during(over(3.4, (t) => {
        const breath = sin(t * PI * 4 - PI / 2) * 0.5 + 0.5;
        me.part.size = 1 + breath * 0.08;
        me.part.squash = (0.5 - breath) * 0.12;
      }, curves.even), snoring(c, me, 0.9, 0.35), every(0.85, () => c.rumble(0.14)));
      yield* all(me.swell(1, 0.2), me.swing('tail1', [0, 34, 0], 2, 0.9));
    }),
    // Up over his nose, and down the other side. ATISHOO!
    mouse: act(['lion'], function* (c, me) {
      const big = c.who('lion');
      me.pose('b');
      const nose = big.at(0.62, 0.42);
      yield* during(me.go(above(big.home, 0, -big.wide * 0.62, 0.45), { gait: 'scuttle', faces: true, speed: 2.4 }), hurrying(c, me));
      yield* me.jump({ to: nose, high: 0.45, seconds: 0.45 });
      yield* all(me.bounce(3, 0.16, 0.24), big.squish(0.06, 0.6));
      yield* me.jump({ to: above(big.home, 0, big.wide * 0.6, 0.5), high: 0.4, seconds: 0.5 });
      yield* all(big.bend('head', [-16, 0, 0], 0.55), big.swell(1.1, 0.55), me.turn(-60, 0.3));
      c.sound('sneeze', 1, 0, 0.7);
      c.rumble(0.8);
      c.puff(big.at(0.4, 0.55), { count: 18, size: 1.5, life: 0.8, way: new Vector3(0.7, 0.3, 1.2), stray: 1 });
      yield* all(big.bend('head', [14, 0, 0], 0.09), big.swell(1, 0.15), me.tumble(c.spot(0.82, 0.94), { speed: 2.6, turns: 2, high: 0.5 }));
      yield* all(big.bend('head', [0, 0, 0], 0.5), me.shakeHead(2, 0.5));
      yield* during(me.tour([c.spot(0.3, 0.98), c.spot(-0.1, 0.95), me.home], { gait: 'scuttle', speed: 2.6 }), hurrying(c, me), snoring(c, big, 0.9, 0.35));
      yield* me.front(0.2);
    }),
    meerkat: lookout([0.5, 0.86], [-0.72, 0.5]),
  },
  {
    // ROAR! And away goes the mouse.
    lion: act(['mouse', 'meerkat'], function* (c, me) {
      const [mouse, meerkat] = [c.who('mouse'), c.who('meerkat')];
      yield* me.face(mouse, 0.3);
      yield* all(roar(c, me, 1.4), after(0.45, (function* () {
        const from = mouse.feet;
        yield* mouse.tumble(above(from, 0, -0.95, 0.12), { speed: 1.9, turns: 2, high: 0.35 });
      })()), after(0.4, over(0.2, (t) => (meerkat.part.offset.y = -meerkat.tall * 0.8 * t))));
      yield* wait(0.3);
      yield* all(over(0.4, (t) => (meerkat.part.offset.y = -meerkat.tall * 0.8 * (1 - t)), curves.over), me.front(0.4), mouse.shakeHead(2, 0.6));
      yield* mouse.goHome({ gait: 'scuttle', faces: true, speed: 1.6 });
    }),
    // Please, please, please.
    mouse: act(['lion'], function* (c, me) {
      const big = c.who('lion');
      yield* me.face(big, 0.25);
      me.pose('b');
      for (let i = 0; i < 3; i += 1) yield* all(me.lean(20, 0, 0.2), me.bend('head', [-14, 0, 0], 0.2), after(0.2, me.lean(0, 0, 0.2)));
      yield* all(big.lean(12, 0, 0.5), big.bend('head', [20, -18, 0], 0.5));
      yield* wait(0.4);
      c.hearts(me.at(1.1), 4);
      yield* all(big.lean(0, 0, 0.5), big.bend('head', [0, 0, 0], 0.4));
      yield* me.bounce(3, 0.4);
      yield* me.front(0.2);
    }),
    meerkat: lookout([-0.42, 0.9], [0.8, 0.8]),
  },
  {
    // Ha ha ha! You? Help me? Ho ho ho!
    lion: solo(function* (c, me) {
      me.pose('b');
      yield* during(all(me.dance(9, 1.6, 6), me.swing('head', [-16, 0, 0], 5, 1.6)), every(0.18, () => c.rumble(0.14)));
      yield* all(me.lean(-16, 0, 0.3), me.bend('legL', [-30, 0, 0], 0.3), me.bend('legR', [-30, 0, 0], 0.3));
      yield* me.shiver(0.8, 2);
      yield* all(me.lean(0, 0, 0.3), me.bend('legL', [0, 0, 0], 0.3), me.bend('legR', [0, 0, 0], 0.3));
      yield* me.wave(0.6);
    }),
    // Off as fast as those little legs can go. Bye-bye!
    mouse: act(['lion'], function* (c, me) {
      const big = c.who('lion');
      yield* during(me.tour([c.spot(0.6, 0.86), c.spot(0.2, 0.96), c.spot(-0.35, 0.92), c.spot(-0.8, 0.7), c.spot(-0.7, 0.3), c.spot(0, 0.24), c.spot(0.5, 0.4), me.home], { gait: 'gallop', speed: 3 }), hurrying(c, me), after(0.3, big.wave(1.6)));
      yield* me.front(0.2);
      yield* me.jump({ high: 0.5, seconds: 0.5, spin: 1 });
      c.hearts(me.at(1), 3);
    }),
    meerkat: lookout([0.6, 0.86], [0.1, 0.92]),
  },
  {
    // The more he pulls, the tighter it gets.
    lion: act(['mouse'], function* (c, me) {
      const mouse = c.who('mouse');
      for (let i = 0; i < 3; i += 1) {
        yield* all(me.lean(0, i % 2 ? 13 : -13, 0.16), me.stretch('net', [1.1, 0.94, 1.1], 0.16), after(0.05, () => c.rumble(0.3)));
        c.dust(me.at(0.02), 4);
        yield* all(me.lean(0, 0, 0.18), me.stretch('net', 1, 0.18));
      }
      yield* all(me.bend('head', [22, 0, 0], 0.4), over(0.4, (t) => (me.part.squash = 0.12 * t)));
      c.throw('drop', me.at(0.75, 0.3), { colours: ['#8fe0ff'], count: 3, way: new Vector3(0, 0.3, 0.2), stray: 0.2 });
      yield* mouse.jump({ high: 0.4, seconds: 0.4 });
      yield* all(nibble(c, mouse, me), me.bend('head', [0, 0, 0], 0.4), over(0.4, (t) => (me.part.squash = 0.12 * (1 - t))));
      yield* all(me.dance(3, 1.2, 6), mouse.cheer(2, 0.35));
      yield* mouse.goHome({ gait: 'scuttle', faces: true, speed: 2 });
    }),
    mouse: act(['lion'], function* (c, me) {
      const big = c.who('lion');
      yield* nibble(c, me, big);
      yield* all(me.cheer(3, 0.4), after(0.2, () => c.hearts(above(big.at(1), 0, -0.2), 6)));
      yield* me.goHome({ gait: 'scuttle', faces: true, speed: 2 });
    }),
    // Quick! Somebody! Over here!
    meerkat: act(['mouse'], function* (c, me) {
      const mouse = c.who('mouse');
      yield* me.jump({ high: 0.5, seconds: 0.5 });
      yield* during(me.go(above(mouse.home, 0, -mouse.wide * 0.8, 0.1), { gait: 'trot', speed: 2.4 }), hurrying(c, me));
      yield* me.bend('armL', [-100, 0, 0], 0.2);
      yield* all(mouse.face(c.spot(0.3, 0.5), 0.3), me.bounce(3, 0.18, 0.3), mouse.nod(2, 0.8));
      yield* me.bend('armL', [0, 0, 0], 0.2);
      yield* all(me.goHome({ gait: 'trot', speed: 2 }), mouse.front(0.4));
    }),
  },
  {
    // The smallest friend rides on the biggest one.
    friends: act(['meerkat', 'bird'], function* (c, me) {
      const others = [c.who('meerkat'), c.who('bird')];
      me.pose('b');
      yield* me.jump({ high: 0.35, seconds: 0.5 });
      c.thud(me.feet, 0.5);
      for (const other of others) other.pose('b');
      yield* during(all(me.dance(6, 2.4, 8), ...others.map((other, i) => after(i * 0.1, other.bounce(5, 0.32)))), every(0.3, () => c.hearts(above(me.at(1), 0, (random() - 0.5) * 0.8), 2)));
      yield* me.go(above(me.home, 0, 0.45, 0.2), { gait: 'step', speed: 1.4 });
      yield* me.goHome({ gait: 'step', speed: 1.4 });
      yield* call(me, 1, 0.5);
    }),
    meerkat: solo(function* (c, me) {
      me.pose('b');
      yield* me.cheer(3, 0.4);
      yield* me.jump({ high: 0.8, seconds: 0.75, flip: 1 });
      yield* lap(c, me, 'trot', 2, 0.6, 0.5);
    }),
    butterfly: lands,
    bird: solo(function* (c, me) {
      yield* me.munch(2, 46, 0.28);
      me.pose('b');
      yield* during(flight(c, me, 3.4, -2.6, 1.7, -0.6), every(0.35, () => c.notes(me.at(0.8))));
      yield* call(me, 2, 0.35);
    }),
  },
];
