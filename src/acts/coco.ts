import { Vector3 } from 'three';
import { above, act, after, all, always, curves, during, every, lap, over, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, abs } = Math;
const RAINBOW = ['#e2342c', '#f48024', '#f7b500', '#4a9f40', '#347ad6', '#8c52be'];

/** Out goes the long tongue, and in again. */
function* lick(c: Cast, coco: Player, count = 2): Script {
  for (let i = 0; i < count; i += 1) {
    coco.pose('b');
    c.beat('munch', 0.5, 1.2, 0.3);
    yield* all(coco.bend('head', [8, 0, 0], 0.14), coco.stretch('tongue', [1, 1, 1.5], 0.14));
    yield* wait(0.12);
    coco.pose('a');
    yield* coco.bend('head', [0, 0, 0], 0.14);
  }
}

/** A chameleon is never in a hurry: one step forward, half a step back. */
function* stroll(me: Player, places: readonly Vector3[]): Script {
  yield* me.tour(places, { gait: 'sneak', speed: 1.1 }, (t) => {
    me.part.pitch = sin(t * PI * 14) * 0.06;
    me.part.offset.y = abs(sin(t * PI * 7)) * 0.02;
  });
  me.part.pitch = 0;
  yield* me.front(0.3);
}

const sparkling = (c: Cast, me: Player, colours: readonly string[]): Script => every(0.08, () => c.throw('bead', me.at(0.6), { colours, count: 1, way: new Vector3(0, 0.7, 0), stray: 0.8, size: 0.9, life: 0.8, gravity: -1.5 }));

/** A piece of fruit goes to see Coco, and Coco has a taste. */
const visit = (how: 'hop' | 'roll' | 'bounce', colours: readonly string[]): Act =>
  act(['coco'], function* (c, me) {
    const coco = c.who('coco');
    const side = Math.sign(me.home.x - coco.home.x) || 1;
    const near = above(coco.feet, 0, side * (coco.wide * 0.5 + me.wide * 0.42), 0.12);
    const travel = function* (to: Vector3): Script {
      const from = me.feet;
      const far = to.distanceTo(from);
      if (how === 'hop') yield* me.go(to, { gait: 'hop', speed: 1.9 });
      else if (how === 'roll') yield* me.tumble(to, { speed: 1.9, high: 0.12 });
      else {
        yield* over(far / 1.6, (t) => {
          me.put(new Vector3().lerpVectors(from, to, t));
          me.part.offset.y = me.actor.groundAt(me.feet.x, me.feet.z) - me.home.y + abs(sin(t * PI * 4)) * 0.42;
        });
      }
    };
    me.pose('b');
    yield* during(all(travel(near), coco.face(me, 0.5)), sparkling(c, me, colours));
    yield* all(me.turn(-side * 40, 0.2), coco.turn(side * 62, 0.25));
    yield* all(lick(c, coco), after(0.12, me.squish(0.12, 0.5)));
    c.throw('bead', coco.at(0.6), { colours, count: 18, way: new Vector3(0, 0.7, 0.2), stray: 1.5, size: 1.1, life: 0.9 });
    c.hearts(coco.at(1), 3);
    yield* all(coco.twirl(1, 0.7), me.bounce(1, 0.3));
    yield* all(during(travel(me.home), sparkling(c, me, colours)), coco.front(0.4));
    yield* me.front(0.2);
  });

/** Lands on the end of Coco's nose. */
function* landOnNose(c: Cast, flier: Player, coco: Player): Script {
  const nose = (): Vector3 => coco.at(0.92, 0.42);
  flier.pose('b');
  const { home } = flier;
  yield* flier.fly([above(home, 0.25, 0.5, 0.3), above(home, 0.1, -0.4, 0.6), above(coco.at(1.4), 0.1, 0.4, 0.3), nose()], 2.1, { bank: 1 });
  const perched = (): Script => always(() => flier.put(nose()));
  coco.toy.limb('head');
  yield* during(all(coco.squish(0.08, 0.5), flier.front(0.2)), perched());
  yield* during(coco.swing('head', [0, 12, 0], 2, 0.9), perched());
  // Ah... ah... tishoo!
  yield* during(all(coco.bend('head', [-14, 0, 0], 0.4), coco.lean(-6, 0, 0.4)), perched());
  coco.pose('b');
  c.sound('sneeze', 0.9);
  c.puff(coco.at(0.7, 0.6), { count: 8, size: 1.3, life: 0.7, way: new Vector3(0.6, 0.2, 0.6), stray: 0.7 });
  yield* all(all(coco.bend('head', [18, 0, 0], 0.1), coco.lean(8, 0, 0.1)), flier.fly([above(flier.feet, 0.6, 0.6, 0.2), above(home, 0.4, 0.3, 0.2), home], 1.5, { bank: 2 }));
  coco.pose('a');
  yield* all(coco.bend('head', [0, 0, 0], 0.3), coco.lean(0, 0, 0.3), flier.front(0.3));
}

/** One, two, and right over Coco's head. */
const leapfrog: Act = act(['coco'], function* (c, me) {
  const coco = c.who('coco');
  const side = Math.sign(me.home.x - coco.home.x) || 1;
  me.pose('b');
  const near = above(coco.feet, 0, side * (coco.wide * 0.75 + 0.2), 0.05);
  yield* me.go(near, { gait: 'hop', speed: 2 });
  yield* me.jump({ to: coco.at(0.86, -0.1), high: 0.8, seconds: 0.6 });
  yield* all(coco.squish(0.2, 0.4), me.front(0.15));
  c.sound('boing', 0.5);
  yield* me.jump({ to: above(coco.feet, 0, -side * (coco.wide * 0.75 + 0.2), 0.05), high: 0.8, seconds: 0.7, flip: 1 });
  yield* coco.face(me, 0.3);
  yield* lick(c, coco, 1);
  yield* me.jump({ to: near, high: coco.tall * 1.35, seconds: 0.95 });
  yield* all(me.goHome({ gait: 'hop', speed: 2 }), coco.front(0.4));
});

const showOff: Act = solo(function* (c, me) {
  yield* me.twirl(1, 0.8);
  yield* lick(c, me, 3);
  yield* stroll(me, [above(me.home, 0, 0.35, 0.14), above(me.home, 0, 0, 0.24), above(me.home, 0, -0.35, 0.1), me.home]);
  c.hearts(me.at(1), 3);
});

/** Bows down to say hello, all the way from up there. */
const bow: Act = act(['coco'], function* (c, me) {
  const coco = c.who('coco');
  me.pose('b');
  yield* me.dance(4, 1.6, 9);
  const side = Math.sign(coco.home.x - me.home.x) || -1;
  yield* all(me.lean(20, side * -20, 0.6), me.bend('head', [26, 0, 0], 0.6), coco.face(me, 0.5));
  c.throw('leaf', me.at(0.7, 0.2), { colours: ['#ffd23f', '#ffe98a', '#ffb52e'], count: 14, way: new Vector3(side * 0.6, 0.2, 0.4), stray: 0.8, size: 1.3, life: 1.9, gravity: -0.8 });
  yield* lick(c, coco, 2);
  c.hearts(coco.at(1), 3);
  yield* all(me.lean(0, 0, 0.7, curves.over), me.bend('head', [0, 0, 0], 0.5), coco.front(0.4));
});

export const coco: readonly PageActs[] = [
  {
    coco: showOff,
    frog: leapfrog,
    butterfly: act(['coco'], (c, me) => landOnNose(c, me, c.who('coco'))),
  },
  { coco: showOff, strawberry: visit('hop', ['#e2342c', '#ff7a6b']), sunflower: bow, blueberries: visit('bounce', ['#347ad6', '#7ab0f0']) },
  { coco: showOff, orange: visit('roll', ['#f48024', '#ffb36b']), pear: visit('hop', ['#8fc43f', '#c5e67a']), grapes: visit('bounce', ['#8c52be', '#c79be8']) },
  {
    coco: showOff,
    // On one leg, and round, like a dancer.
    flamingo: solo(function* (c, me) {
      me.pose('b');
      yield* over(0.4, (t) => (me.part.squash = -0.08 * t));
      yield* during(me.twirl(3, 2), every(0.08, () => c.throw('leaf', me.at(0.5), { colours: ['#ff9fc0', '#ffd0df', '#f2709f'], count: 1, way: new Vector3(0, 0.3, 0), stray: 0.9, size: 1.2, life: 1.4, gravity: -0.7 })));
      yield* all(me.lean(16, 0, 0.4), me.bend('neck', [18, 0, 0], 0.4));
      yield* wait(0.3);
      yield* all(me.lean(0, 0, 0.4), me.bend('neck', [0, 0, 0], 0.4), over(0.4, (t) => (me.part.squash = -0.08 * (1 - t))));
    }),
    // The best place to sing is on top of somebody's head.
    bluebird: act(['coco'], function* (c, me) {
      const friend = c.who('coco');
      const { home } = me;
      const top = (): Vector3 => friend.at(0.96, 0.1);
      me.pose('b');
      yield* me.fly([above(home, 0.3, 0.7, 0.2), above(home, 0.1, 0.6, 0.9), above(top(), 0.5, 0.2, 0.1), top()], 1.9, { bank: 1 });
      const perched = (): Script => always(() => me.put(top()));
      yield* during(all(friend.squish(0.1, 0.4), me.front(0.2)), perched());
      c.sound('bluebird', 0.6);
      yield* during(all(friend.dance(4, 1.7, 6), me.swing('head', [-20, 0, 0], 4, 1.7)), perched(), every(0.28, () => c.notes(me.at(1.1))));
      yield* me.fly([above(home, 0.35, -0.6, 0.3), home], 1.3, { bank: 1 });
      yield* me.front(0.3);
    }),
    frog: leapfrog,
  },
  {
    // A rainbow, all the way over the page.
    coco: act(['strawberry', 'sunflower', 'frog', 'blueberries'], function* (c, me) {
      const friends = ['strawberry', 'sunflower', 'frog', 'blueberries'].map((id) => c.who(id));
      me.pose('b');
      const [left, right] = [c.spot(-0.5, 0.62), c.spot(0.5, 0.62)];
      yield* me.go(left, { gait: 'trot', speed: 2 });
      yield* me.turn(80, 0.2);
      const trail = (): Script => every(0.016, () => RAINBOW.forEach((colour, i) => c.throw('bead', me.at(0.9 - i * 0.13, -0.15), { colours: [colour], count: 1, way: new Vector3(0, 0, 0), stray: 0.02, from: 0.01, size: 1.5, life: 2.1, gravity: 0 })));
      yield* during(me.jump({ to: right, high: Math.min(1.5, c.sky * 0.5), seconds: 1.5 }), trail());
      for (const friend of friends) friend.pose('b');
      yield* all(me.front(0.3), ...friends.map((friend, i) => after(i * 0.08, friend.id === 'sunflower' ? friend.dance(4, 1.6, 8) : friend.bounce(3, 0.32))));
      yield* me.goHome({ gait: 'trot', speed: 2 });
    }),
    strawberry: solo(function* (c, me) {
      me.pose('b');
      yield* during(lap(c, me, 'hop', 2.2, 0.9, 0.5), sparkling(c, me, ['#e2342c', '#ff7a6b']));
      yield* me.jump({ high: 0.7, seconds: 0.7, spin: 1 });
    }),
    sunflower: solo(function* (c, me) {
      me.pose('b');
      yield* during(me.dance(6, 2.4, 14), every(0.12, () => c.throw('leaf', me.at(0.85), { colours: ['#ffd23f', '#ffe98a'], count: 1, way: new Vector3(0, 0.4, 0.2), stray: 0.9, size: 1.2, life: 1.6, gravity: -0.8 })));
      yield* me.squish(0.12);
    }),
    frog: solo(function* (c, me) {
      me.pose('b');
      yield* me.jump({ to: c.spot(-0.1, 0.95), high: 0.9, seconds: 0.8 });
      yield* me.jump({ to: c.spot(0.24, 0.9), high: 0.6, seconds: 0.6, flip: 1 });
      c.sound('frog', 0.5);
      yield* me.jump({ to: me.home, high: 1.2, seconds: 1 });
      yield* me.front(0.2);
    }),
    // One, two, three little jumps.
    blueberries: solo(function* (c, me) {
      me.pose('b');
      for (let round_ = 0; round_ < 2; round_ += 1)
        for (const berry of ['berry0', 'berry1', 'berry2']) {
          const limb = me.toy.limb(berry);
          c.sound('bounce', 0.25, 0, 1.4);
          yield* over(0.36, (t) => (limb.shift.y = sin(t * PI) * 0.42), curves.even);
        }
      yield* during(me.bounce(2, 0.5), sparkling(c, me, ['#347ad6', '#7ab0f0']));
    }),
  },
];
