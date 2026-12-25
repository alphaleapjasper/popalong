import { Vector3 } from 'three';
import { above, act, after, all, curves, during, every, flight, over, round, snoring, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI } = Math;
const STARDUST = ['#fff6cf', '#ffffff', '#ffe9a8'];

/** In and out, very slowly. */
function* breathe(me: Player, breaths: number, seconds = 1.7, deep = 0.045): Script {
  yield* over(breaths * seconds, (t) => (me.part.squash = sin(t * breaths * PI * 2) * deep), curves.even);
  me.part.squash = 0;
}

/** Ahhhh. The biggest yawn they have. */
function* yawn(me: Player): Script {
  const arm = me.toy.hasPart('armL');
  yield* all(
    me.bend('head', [-24, 0, 0], 0.55),
    over(0.55, (t) => (me.part.squash = -0.12 * t)),
    ...(arm ? [me.bend('armL', [0, 0, 60], 0.55), me.bend('armR', [0, 0, -60], 0.55)] : []),
  );
  yield* wait(0.35);
  yield* all(me.bend('head', [14, 0, 0], 0.5), over(0.5, (t) => (me.part.squash = -0.12 * (1 - t))), ...(arm ? [me.bend('armL', [0, 0, 0], 0.5), me.bend('armR', [0, 0, 0], 0.5)] : []));
}

/** Already asleep. Somebody touches them, they smile, and have another dream. */
function* dream(c: Cast, me: Player): Script {
  yield* me.lean(0, 7, 0.5);
  yield* all(me.lean(0, 0, 0.6), after(0.1, () => c.hearts(me.at(0.9), 2)));
  yield* during(breathe(me, 2), snoring(c, me));
}

/**
 * Gets ready, lies down, and is tucked in. The blanket stays on for as long as the page is open.
 * `ready` is whatever they do first.
 */
const bedtime = (ready: (c: Cast, me: Player) => Script, { blanket = 1 }: { blanket?: number } = {}): Act =>
  solo(function* (c, me) {
    if (c.count(`asleep ${me.id}`)) {
      yield* dream(c, me);
      return;
    }
    yield* ready(c, me);
    yield* yawn(me);
    me.keep('b');
    yield* me.settle();
    yield* me.squish(0.12, 0.7);
    if (blanket) {
      // Over the back, up to the shoulders.
      const { scale } = me.actor.fit;
      const low = above(me.at(0, 0), 0.01, -sin(me.part.heading) * scale * 0.09, -cos(me.part.heading) * scale * 0.09);
      const high = above(low, me.tall * 1.5, 0.1);
      const quilt = c.extra('quilt', scale * 0.56 * blanket, high);
      quilt.kept = true;
      quilt.root.rotation.y = me.part.heading;
      c.sound('breeze', 0.35);
      // It sails down like a leaf.
      yield* over(1.5, (t) => {
        quilt.put(new Vector3().lerpVectors(high, low, t));
        quilt.at.x += sin(t * PI * 3) * 0.16 * (1 - t);
        quilt.root.rotation.z = sin(t * PI * 3) * 0.2 * (1 - t);
        const grown = Math.min(1, t * 4);
        quilt.root.scale.set(0.9 * grown, grown, 0.78 * grown);
      }, curves.out);
      c.hearts(me.at(0.8), 3);
      const { x, y, z } = quilt.root.scale;
      yield* during(all(breathe(me, 2), over(3.4, (t) => quilt.root.scale.set(x * (1 + sin(t * PI * 4) * 0.02), y * (1 - sin(t * PI * 4) * 0.05), z), curves.even)), snoring(c, me));
      return;
    }
    yield* during(breathe(me, 2), snoring(c, me));
  });

/** A star falls, all the way across. Make a wish! */
function* shootingStar(c: Cast): Script {
  const from = new Vector3(-c.wide * 0.85, c.sky * 0.98, -0.6);
  const to = new Vector3(c.wide * 0.5, c.sky * 0.62, -0.5);
  c.sound('sparkle', 0.5);
  yield* during(over(1.3, () => undefined), shower(c, from, to, 1.3));
}

function* shower(c: Cast, from: Vector3, to: Vector3, seconds: number): Script {
  yield* over(seconds, (t) => {
    const at = new Vector3().lerpVectors(from, to, t);
    at.y += sin(t * PI) * 0.25;
    c.throw('star', at, { colours: STARDUST, count: 1, way: new Vector3(-0.3, 0.05, 0), stray: 0.08, from: 0.02, size: 1.9 * (1 - t * 0.5), life: 0.35, gravity: 0 });
    c.throw('star', at, { colours: STARDUST, count: 1, way: new Vector3(-0.5, -0.1, 0), stray: 0.2, size: 0.8, life: 1, gravity: -0.3 });
  }, curves.even);
}

const moon: Act = solo(function* (c, me) {
  yield* me.lean(0, 16, 0.6);
  yield* all(me.lean(0, -12, 0.9), me.nod(1, 0.9));
  me.pose('b');
  yield* all(me.lean(0, 0, 0.6), shootingStar(c), me.swell(1.12, 0.8));
  yield* during(all(me.swell(1, 0.8), breathe(me, 1)), every(0.2, () => c.throw('star', me.at(0.5), { colours: STARDUST, count: 1, way: new Vector3(0, -0.1, 0.1), stray: 1.2, size: 0.8, life: 1.4, gravity: -0.1 })));
});

/** Sleeping, and humming in their sleep. */
const hum: Act = solo(function* (c, me) {
  yield* me.squish(0.09, 0.8);
  yield* during(all(breathe(me, 2, 1.5, 0.06), me.lean(0, 5, 1.4)), every(0.55, () => c.notes(me.at(0.95))), snoring(c, me));
  yield* me.lean(0, 0, 0.6);
});

const turnRound = function* (_c: Cast, me: Player): Script {
  yield* me.twirl(1, 1.3);
};

export const night: readonly PageActs[] = [
  {
    moon,
    // One last look round the wood.
    owl: solo(function* (c, me) {
      if (c.count('asleep owl')) {
        yield* dream(c, me);
        return;
      }
      yield* me.bend('head', [0, 85, 0], 0.4);
      yield* me.bend('head', [0, -85, 0], 0.7);
      yield* me.bend('head', [0, 0, 0], 0.35);
      me.pose('b');
      yield* flight(c, me, 4.2, 2, 0.85, 0.7);
      me.pose('a');
      yield* yawn(me);
      me.keep('b');
      yield* during(breathe(me, 2), snoring(c, me));
    }),
    fox: bedtime(turnRound, { blanket: 0 }),
  },
  {
    rabbit: bedtime(function* (_c, me) {
      yield* me.bounce(2, 0.22, 0.5);
    }, { blanket: 1.6 }),
    mouse: bedtime(function* (c, me) {
      yield* me.tour(round(c, me, 0.6, 0.3), { gait: 'scuttle', speed: 1.5 });
      yield* me.front(0.2);
    }),
    // Round and round into a ball, and then flat out.
    hedgehog: bedtime(function* (_c, me) {
      yield* me.tumble(above(me.home, 0, -0.7, 0.05), { turns: 1, speed: 1 });
      yield* me.tumble(me.home, { turns: 1, speed: 1 });
    }),
  },
  {
    // One yawn, big enough to set off everybody else.
    bear: act(['raccoon', 'squirrel'], function* (c, me) {
      const friends = [c.who('raccoon'), c.who('squirrel')];
      if (c.count('asleep bear')) {
        yield* dream(c, me);
        return;
      }
      // Sitting up, with its nose in the air and its mouth wide open.
      yield* all(me.bend('head', [-24, 0, 0], 0.7), me.bend('jaw', [22, 0, 0], 0.7), me.bend('armL', [-34, 0, 26], 0.7), me.bend('armR', [-34, 0, -26], 0.7));
      yield* during(all(me.swing('jaw', [5, 0, 0], 5, 1.2), me.swing('head', [2, 0, 0], 6, 1.2), ...friends.map((friend, i) => after(0.4 + i * 0.25, friend.actor.pose === 'a' ? yawn(friend) : friend.squish(0.08, 0.6)))), every(0.12, () => {
        c.rumble(0.12);
        c.puff(me.at(0.8, 0.3), { count: 1, size: 0.9, life: 0.7, way: new Vector3(0.3, 0.1, 1.1), stray: 0.2, gravity: 0 });
      }));
      yield* all(me.bend('head', [0, 0, 0], 0.5), me.bend('jaw', [0, 0, 0], 0.35), me.bend('armL', [0, 0, 0], 0.5), me.bend('armR', [0, 0, 0], 0.5));
      // Then down on all fours, and once round, to find the very best spot.
      yield* me.tour(round(c, me, 0.62, 0.5), { gait: 'step', speed: 1.15 });
      yield* me.front(0.5);
      me.keep('b');
      yield* me.settle(1.1);
      c.thud(me.home, 0.2);
      yield* during(breathe(me, 3, 1.6, 0.07), snoring(c, me));
    }),
    raccoon: bedtime(turnRound),
    // Where did that nut go? Never mind. Tomorrow.
    squirrel: bedtime(function* (_c, me) {
      yield* all(me.jump({ to: above(me.home, 0, 0.35, 0.05), high: 0.3, seconds: 0.45 }), me.turn(80, 0.4));
      yield* me.munch(2, 34, 0.34);
      yield* me.jump({ to: me.home, high: 0.3, seconds: 0.45 });
      yield* me.front(0.2);
    }),
  },
  {
    frog: bedtime(function* (c, me) {
      yield* me.jump({ high: 0.55, seconds: 0.75 });
      c.splash(me.feet, 0.5);
      yield* wait(0.2);
    }, { blanket: 0 }),
    // In we go, and good night.
    snail: solo(function* (c, me) {
      if (c.count('asleep snail')) {
        yield* dream(c, me);
        return;
      }
      yield* me.go(above(me.home, 0, 0.45, 0.02), { gait: 'crawl', speed: 0.5 });
      yield* wait(0.2);
      yield* me.go(me.home, { gait: 'crawl', speed: 0.5, faces: false, backwards: true });
      yield* all(me.nod(1, 0.6), me.front(0.4));
      me.keep('b');
      yield* during(breathe(me, 2), snoring(c, me, 0.9, 0.3));
    }),
    // A little nod to the frog, and one to the snail.
    deer: bedtime(function* (c, me) {
      yield* all(me.turn(-38, 0.5), me.bend('head', [24, 0, 0], 0.6));
      c.hearts(me.at(0.8, 0.3), 2);
      yield* wait(0.3);
      yield* all(me.front(0.5), me.bend('head', [0, 0, 0], 0.5));
    }, { blanket: 0 }),
  },
  { moon, owl: hum, bear: hum, rabbit: hum, fox: hum, mouse: hum },
];
