import { Vector3 } from 'three';
import { above, act, after, all, call, curves, during, every, flight, over, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, random } = Math;
const JUICE = ['#8a4fc8', '#b58ae0', '#6b35a8'];

/** The vine swings, and the grapes look better than ever. */
function* sway(c: Cast, grapes: Player, seconds = 1.8, wide = 16): Script {
  grapes.part.pivot = 1;
  yield* during(over(seconds, (t) => (grapes.part.roll = sin(t * PI * 5) * wide * (PI / 180) * (1 - t)), curves.even), every(0.22, () => c.throw('star', grapes.at(0.5), { colours: ['#ffffff', '#e6ccff'], count: 1, way: new Vector3(0, 0.1, 0.3), stray: 0.9, size: 0.8, life: 0.6, gravity: 0 })));
  grapes.part.roll = 0;
}

const teasing: Act = act(['fox'], function* (c, me) {
  const fox = c.who('fox');
  yield* all(sway(c, me, 2.6, 22), (function* () {
    yield* fox.bend('head', [-26, 24, 0], 0.35);
    yield* fox.bend('head', [-26, -24, 0], 0.45);
    yield* fox.bend('head', [-26, 24, 0], 0.45);
    yield* fox.bend('head', [0, 0, 0], 0.4);
  })());
  yield* me.bounce(2, 0.08, 0.3);
});

/** A leap that is nearly high enough. */
function* reach(c: Cast, fox: Player, grapes: Player, high: number, seconds = 0.7): Script {
  yield* all(fox.jump({ high, seconds }), after(0.13 + seconds * 0.4, all(sway(c, grapes, 0.9, 12), grapes.bounce(1, 0.1, 0.3))), after(0.13, all(fox.bend('armL', [-30, 0, 120], 0.2), fox.bend('armR', [-30, 0, -120], 0.2))));
  c.dust(fox.feet, 5);
  yield* all(fox.bend('armL', [0, 0, 0], 0.15), fox.bend('armR', [0, 0, 0], 0.15));
}

/** Somebody with wings has no trouble at all. And drops one, on a head. */
const peck: Act = act(['fox', 'grapes'], function* (c, me) {
  const [fox, grapes] = [c.who('fox'), c.who('grapes')];
  const { home } = me;
  me.pose('b');
  const side = Math.sign(home.x - grapes.home.x) || 1;
  const branch = above(grapes.at(0), -me.tall * 0.42, side * (grapes.wide * 0.5 + me.wide * 0.25), 0.15);
  yield* me.fly([above(home, 0.5, side * 0.1, 0.3), above(branch, 0.1, side * 0.5, 0.2), branch], 1.5, { bank: 1 });
  yield* me.turn(-side * 80, 0.2);
  const hover = (): Script => over(0.6, (t) => (me.part.offset.y = branch.y - me.home.y + sin(t * PI * 4) * 0.05), curves.even);
  yield* all(hover(), me.munch(2, 44, 0.3), sway(c, grapes, 0.8, 8));
  c.sound('pop', 0.8);
  const grape = c.extra('grape', 0.24, grapes.at(0.25, 0.2));
  const target = fox.at(1.02);
  yield* all(grape.toss(target, 0.1, 0.55, 1), fox.bend('head', [-20, 0, 0], 0.3));
  c.sound('boing', 0.7);
  c.stars(fox.at(1.05), 5);
  yield* all(
    fox.squish(0.18, 0.5), fox.bend('head', [14, 0, 0], 0.1),
    (function* () {
      yield* grape.toss(above(fox.feet, 0, 0.5, 0.4), 0.5, 0.6, 2);
      yield* grape.toss(above(fox.feet, 0, 0.85, 0.5), 0.15, 0.35, 1);
      yield* wait(0.2);
      yield* grape.vanish(0.25);
    })(),
    me.fly([above(home, 0.6, -side * 0.2, 0.3), above(home, 0.3, side * 0.1, 0.1), home], 1.4, { bank: 1 }),
  );
  yield* all(fox.bend('head', [0, 0, 0], 0.2), fox.shakeHead(2, 0.6), me.front(0.2));
  yield* call(me, 3, 0.26);
});

const buzz: Act = solo(function* (c, me) {
  me.pose('b');
  yield* during(flight(c, me, 3.6, -2.4, 0.9, 0.7), every(0.16, () => c.throw('bead', me.at(0.4), { colours: ['#ffe04a', '#fff3b0'], count: 1, way: new Vector3(0, 0, 0), stray: 0.08, size: 0.6, life: 0.8, gravity: -0.1 })));
});

export const grapes: readonly PageActs[] = [
  {
    // Sniff, sniff. Rumble, rumble.
    fox: act(['grapes'], function* (c, me) {
      const fruit = c.who('grapes');
      yield* during(over(1, (t) => (me.part.squash = sin(t * PI * 8) * 0.06), curves.even), every(0.14, () => c.rumble(0.1)));
      yield* me.go(new Vector3(fruit.home.x - 0.2, me.home.y, me.home.z - 0.1), { gait: 'sneak', speed: 1.3 });
      yield* all(me.front(0.2), me.bend('head', [-30, 0, 0], 0.4));
      me.pose('b');
      for (let i = 0; i < 3; i += 1) yield* all(me.bend('head', [-36, i % 2 ? 12 : -12, 0], 0.18), sway(c, fruit, 0.35, 6));
      yield* me.bounce(2, 0.35);
      yield* me.bend('head', [0, 0, 0], 0.3);
      yield* me.goHome({ gait: 'step', speed: 1.5 });
    }),
    grapes: teasing,
    bee: buzz,
  },
  {
    // Hup! Hup! HUP!
    fox: act(['grapes'], function* (c, me) {
      const fruit = c.who('grapes');
      yield* me.go(above(new Vector3(fruit.home.x, me.home.y, me.home.z), 0, -0.05), { gait: 'trot', speed: 1.8 });
      yield* me.front(0.15);
      me.pose('b');
      yield* reach(c, me, fruit, 0.6);
      yield* reach(c, me, fruit, 0.85, 0.8);
      yield* over(0.4, (t) => (me.part.squash = 0.24 * t));
      yield* reach(c, me, fruit, 1.1, 0.95);
      me.pose('a');
      yield* over(0.9, (t) => (me.part.squash = sin(t * PI * 6) * 0.07), curves.even);
      yield* me.goHome({ gait: 'step', speed: 1.4 });
    }),
    grapes: teasing,
    crow: peck,
  },
  {
    // A long run, a big leap, and... oh dear.
    fox: act(['grapes'], function* (c, me) {
      const fruit = c.who('grapes');
      me.hide('spinstars');
      yield* me.go(c.spot(-0.82, 0.7), { gait: 'step', speed: 1.8 });
      yield* me.face(c.spot(0.5, 0.7), 0.25);
      yield* during(me.go(c.spot(-0.15, 0.68), { gait: 'gallop', speed: 3.4, curve: curves.in }), every(0.06, () => c.dust(me.at(0.02, -0.4), 1)));
      const past = c.spot(0.5, 0.74);
      yield* all(me.jump({ to: past, high: 1.15, seconds: 0.85, quick: true, flip: 1 }), after(0.4, sway(c, fruit, 1.2, 22)));
      me.pose('b');
      c.sound('bump', 1);
      c.thud(me.feet, 0.8);
      yield* me.squish(0.35, 0.6);
      // Little stars, round and round.
      yield* during(me.dance(4, 1.7, 6), every(0.1, () => {
        const a = random() * PI * 2;
        c.throw('star', above(me.at(1.05), 0, Math.cos(a) * 0.35, sin(a) * 0.25), { colours: ['#ffe04a', '#fff6cf'], count: 1, way: new Vector3(-sin(a) * 0.9, 0.05, Math.cos(a) * 0.6), stray: 0.05, size: 1.2, life: 0.7, gravity: 0 });
      }));
      me.pose('a');
      yield* me.shakeHead(3, 0.7);
      yield* me.goHome({ gait: 'waddle', speed: 1.3 });
    }),
    grapes: teasing,
    crow: peck,
  },
  {
    // Hmph! Stamp. Hmph! And one last look.
    fox: solo(function* (c, me) {
      me.pose('b');
      for (const leg of ['legL', 'legR', 'legL']) {
        yield* me.bend(leg, [-42, 0, 0], 0.14);
        yield* me.bend(leg, [0, 0, 0], 0.09);
        c.thud(me.feet, 0.35);
      }
      c.puff(me.at(0.95), { colours: ['#ffffff', '#ffd9cf'], count: 8, size: 1.1, life: 0.7, way: new Vector3(0, 0.9, 0), stray: 0.8 });
      yield* all(me.turn(-120, 0.35), me.bend('head', [-16, 0, 0], 0.3));
      yield* me.go(c.spot(-0.62, 0.72), { gait: 'stomp', speed: 1.5 });
      yield* wait(0.4);
      yield* me.bend('head', [-8, 62, 0], 0.4);
      yield* wait(0.5);
      yield* me.bend('head', [0, 0, 0], 0.15);
      yield* me.goHome({ gait: 'stomp', speed: 1.5 });
    }),
    grapes: teasing,
    // The crow knows better: yum, yum, yum.
    crow: act(['grapes'], function* (c, me) {
      const fruit = c.who('grapes');
      const { home } = me;
      const branch = above(fruit.at(0), -me.tall * 0.42, fruit.wide * 0.5 + me.wide * 0.25, 0.15);
      me.pose('b');
      yield* me.fly([above(home, 0.5, 0.1, 0.3), branch], 1.2, { bank: 1 });
      yield* me.turn(-80, 0.2);
      for (let i = 0; i < 3; i += 1) {
        yield* all(me.munch(1, 44, 0.32), sway(c, fruit, 0.35, 7));
        c.beat('munch', 0.5, 1, 0.35);
        c.throw('drop', fruit.at(0.5, 0, 0.3), { colours: JUICE, count: 6, way: new Vector3(0.2, 0.8, 0.3), stray: 0.8, size: 1, life: 0.7 });
      }
      yield* me.fly([above(home, 0.8, 0.2, 0.3), home], 1.2, { bank: 1 });
      yield* me.front(0.2);
      yield* over(0.6, (t) => (me.part.squash = 0.12 * sin(t * PI)), curves.even);
      c.notes(me.at(1), 2);
    }),
  },
  {
    // Catch! Friends make everything easier.
    squirrel: act(['fox'], (c, me) => share(c, me, c.who('fox'))),
    fox: act(['squirrel'], (c, me) => share(c, c.who('squirrel'), me)),
    crow: act(['fox'], function* (c, me) {
      const fox = c.who('fox');
      yield* me.go(above(fox.home, 0, -fox.wide * 0.5 - me.wide * 0.5, 0.15), { gait: 'hop', speed: 1.7 });
      yield* fox.face(me, 0.25);
      fox.pose('b');
      const grape = c.extra('grape', 0.24, fox.at(0.5, 0.35));
      yield* grape.appear(0.2);
      yield* all(grape.toss(me.at(0.85, 0.2), 0.5, 0.6, 1), after(0.15, me.bend('head', [-26, 0, 0], 0.3)));
      c.sound('munch', 0.7);
      grape.root.visible = false;
      c.throw('drop', me.at(0.8), { colours: JUICE, count: 8, way: new Vector3(0, 1.1, 0.2), stray: 0.9, size: 1, life: 0.7 });
      yield* all(me.bend('head', [0, 0, 0], 0.2), me.bounce(2, 0.35));
      c.hearts(me.at(1), 4);
      yield* all(me.goHome({ gait: 'hop', speed: 1.8 }), fox.front(0.3));
    }),
    bee: buzz,
  },
];

/** The squirrel throws down a whole shower of grapes, and the fox catches every one. */
function* share(c: Cast, squirrel: Player, fox: Player): Script {
  yield* fox.go(new Vector3(squirrel.home.x - 0.55, fox.home.y, fox.home.z), { gait: 'trot', speed: 1.7 });
  yield* all(fox.turn(30, 0.2), fox.bend('head', [-28, 0, 0], 0.3));
  for (let i = 0; i < 4; i += 1) {
    squirrel.pose('b');
    yield* squirrel.lean(12, 0, 0.12);
    const grape = c.extra('grape', 0.26, squirrel.at(0.35, 0.3));
    yield* all(squirrel.lean(0, 0, 0.2), grape.toss(fox.at(0.82, 0.24), 0.35, 0.6, 1), after(0.35, fox.jump({ high: 0.12 + (i % 2) * 0.14, seconds: 0.26, quick: true })));
    grape.root.visible = false;
    c.beat('munch', 0.6, 1 + i * 0.08, 0.4);
    c.throw('drop', fox.at(0.8, 0.25), { colours: JUICE, count: 7, way: new Vector3(0, 1.1, 0.2), stray: 0.9, size: 1, life: 0.7 });
    squirrel.pose('a');
  }
  yield* fox.bend('head', [0, 0, 0], 0.2);
  fox.pose('b');
  yield* all(fox.cheer(3, 0.35), squirrel.bounce(3, 0.14), after(0.1, () => c.hearts(fox.at(1), 6)));
  yield* fox.goHome({ gait: 'trot', speed: 1.8 });
}

