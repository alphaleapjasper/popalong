import { Vector3 } from 'three';
import { above, act, after, all, always, curves, during, every, over, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, random } = Math;
const LEAVES = ['#e0a03a', '#d9694a', '#8fbf4a', '#f2c65a'];
const WARM = ['#ffe04a', '#fff3b0', '#ffc93c'];

/** Fills its cheeks. */
function* breatheIn(cloud: Player, big = 1.2, seconds = 0.7): Script {
  yield* all(cloud.swell(big, seconds, curves.out), over(seconds, (t) => (cloud.part.squash = -0.08 * t)), cloud.lean(0, -8, seconds));
}

/** Everything that is not tied down goes the same way. */
const gale = (c: Cast, cloud: Player, onto: () => Vector3, strong = 1): Script =>
  every(0.045 / strong, () => {
    const from = above(cloud.at(0.42), 0, (random() - 0.5) * 0.3, 0.3);
    const way = above(onto(), (random() - 0.5) * 0.9, (random() - 0.5) * 0.7).sub(from).multiplyScalar(1.5);
    if (random() < 0.55) c.puff(from, { colours: ['#ffffff', '#e8f1fb'], count: 1, size: 1.1 * strong, life: 0.9, way, stray: 0.1, gravity: 0 });
    else c.throw('leaf', from, { colours: LEAVES, count: 1, way: way.multiplyScalar(1.2), stray: 0.4, size: 1.3, life: 1.3, gravity: -0.4 });
  });

/** Holds on tight, with both hands. */
function* braced(man: Player, seconds: number, side: number): Script {
  man.pose('b');
  yield* all(man.lean(0, side * 15, 0.35), man.turn(side * 30, 0.35));
  yield* man.shiver(seconds, 1.3);
  yield* all(man.lean(0, 0, 0.4, curves.over), man.front(0.4));
}

/** Round and round and over the page. */
const tossed = (hat: Player, places: readonly Vector3[], seconds: number): Script =>
  all(hat.fly([...places, hat.home], seconds, { lead: 'none' }), over(seconds, (t) => {
    hat.part.pivot = 0.5;
    hat.part.roll = sin(t * PI * 6) * 0.9 * Math.min(1, (1 - t) * 4);
    hat.part.heading = hat.actor.yaw + t * PI * 6;
  }, curves.even));

const warming = (c: Cast, sun: Player, onto: () => Vector3): Script =>
  every(0.05, () => {
    const from = above(sun.at(0.4), 0, (random() - 0.5) * 0.6, 0.25);
    c.throw('bead', from, { colours: WARM, count: 1, way: above(onto(), 0, (random() - 0.5) * 0.6).sub(from).multiplyScalar(1.2), stray: 0.08, size: 1.1, life: 0.95, gravity: 0 });
  });

/** The wind has a go at the man. */
const blowsAtMan = (strong: number): Act =>
  act(['man', 'hat'], function* (c, me) {
    const [man, hat] = [c.who('man'), c.who('hat')];
    yield* breatheIn(me, 1.16 + strong * 0.08);
    me.pose('b');
    me.hide('gust');
    c.sound('whoosh', 0.8);
    hat.pose('b');
    const { home } = hat;
    const seconds = 2.2 + strong * 0.5;
    yield* during(
      all(me.swell(1.02, seconds), over(seconds, (t) => (me.part.squash = -0.08 + 0.12 * t)), braced(man, seconds - 0.8, -1), tossed(hat, [above(home, 0.9, -0.5, -0.1), above(home, 1.5, 0.3, -0.6), above(home, 0.9, 0.9, -0.3), above(home, 0.35, 0.3, 0.1)], seconds + 0.5)),
      gale(c, me, () => man.at(0.5), strong),
      ...(strong > 1 ? [every(0.1, () => c.rumble(0.2))] : []),
    );
    // Phew. All that, and his coat is still on.
    me.pose('a');
    yield* all(over(0.9, (t) => (me.part.squash = 0.04 + sin(t * PI * 6) * 0.05 * (1 - t)), curves.even), me.swell(1, 0.4), me.lean(0, 0, 0.4), man.nod(2, 0.8));
    me.part.squash = 0;
  });

/** Come back here! */
const afterTheHat: Act = act(['man'], function* (c, me) {
  const man = c.who('man');
  const { home } = me;
  me.pose('b');
  me.still();
  const side = Math.sign(man.home.x - home.x) || 1;
  const bounds = [above(man.home, 0, side * 0.5, 0.35), c.spot(0.1, 0.92), c.spot(-0.35, 0.95)];
  yield* all(
    (function* () {
      for (const [i, to] of bounds.entries()) {
        yield* all(me.jump({ to, high: 0.7 - i * 0.1, seconds: 0.75, quick: true, spin: 1 }), after(0.1, () => c.sound('breeze', 0.3)));
      }
      yield* me.jump({ to: home, high: 1, seconds: 0.95, quick: true, spin: 2 });
    })(),
    after(0.4, during(man.tour([above(man.home, 0, side * 0.35, 0.3), c.spot(0, 0.86), c.spot(-0.25, 0.85)], { gait: 'trot', speed: 2 }), every(0.14, () => c.dust(man.at(0.02), 1)))),
  );
  yield* all(man.lean(18, 0, 0.3), me.squish(0.12));
  yield* wait(0.2);
  yield* man.lean(0, 0, 0.3);
  yield* man.goHome({ gait: 'step', speed: 1.6 });
});

/** Brrr. He stamps his feet and rubs his arms. */
const cold: Act = solo(function* (c, me) {
  me.pose('b');
  yield* during(me.shiver(1.2, 2.2), every(0.4, () => c.puff(me.at(0.75, 0.3), { count: 2, size: 0.8, life: 0.8, way: new Vector3(0.3, 0.2, 0.6), stray: 0.2 })));
  for (const leg of ['legL', 'legR', 'legL', 'legR']) yield* all(me.swing(leg, [-44, 0, 0], 0.5, 0.24), me.jump({ high: 0.07, seconds: 0.2, quick: true }));
  yield* me.tour([above(me.home, 0, -0.4, 0.15), above(me.home, 0, 0.35, 0.2), me.home], { gait: 'step', speed: 1.4 });
  yield* me.front(0.2);
});

export const wind: readonly PageActs[] = [
  {
    // Look what I can do!
    wind: act(['man'], function* (c, me) {
      const man = c.who('man');
      yield* breatheIn(me, 1.25);
      me.pose('b');
      me.hide('gust');
      yield* during(all(me.swell(1.05, 1.8), man.lean(0, 14, 0.4), after(0.1, man.shiver(1.6, 1))), gale(c, me, () => man.at(0.7)));
      yield* all(man.lean(0, 0, 0.5, curves.over), me.swell(1, 0.4), me.lean(0, 0, 0.4));
      yield* me.dance(2, 0.9, 8);
    }),
    // And look at me.
    sun: act(['man'], function* (c, me) {
      const man = c.who('man');
      me.pose('b');
      yield* during(all(me.swell(1.2, 0.9), me.dance(4, 2.2, 6), after(0.5, man.bend('head', [-18, -20, 0], 0.5))), warming(c, me, () => man.at(0.8)));
      yield* all(me.swell(1, 0.5), man.bend('head', [0, 0, 0], 0.4));
      yield* man.wave(0.5);
    }),
    // Off for a walk, whatever the weather.
    man: solo(function* (c, me) {
      me.pose('b');
      yield* during(me.tour([c.spot(0.4, 0.8), c.spot(0.56, 0.56), c.spot(0.2, 0.4), c.spot(-0.4, 0.44), c.spot(-0.5, 0.72), c.spot(-0.2, 0.84), me.home], { gait: 'step', speed: 1.6 }), every(0.45, () => c.notes(me.at(1.05))));
      yield* me.front(0.2);
      yield* me.jump({ high: 0.25, seconds: 0.4 });
    }),
  },
  { wind: blowsAtMan(1), man: cold, hat: afterTheHat },
  { wind: blowsAtMan(1.6), man: cold, hat: afterTheHat },
  {
    // Warm. Warmer. Warmest. Off it comes!
    sun: act(['man', 'tulip'], function* (c, me) {
      const [man, tulip] = [c.who('man'), c.who('tulip')];
      me.pose('b');
      man.pose('a');
      yield* during(
        all(
          (function* () {
            for (const size of [1.08, 1.18, 1.3]) {
              yield* me.swell(size, 0.35, curves.over);
              c.sound('tap-light', 0.4, 0, size);
              yield* wait(0.3);
            }
          })(),
          me.dance(5, 2.4, 5),
          after(0.6, (function* () {
            yield* all(man.bend('armR', [-120, 0, -20], 0.35), man.bend('head', [-10, 0, 0], 0.3));
            c.throw('drop', man.at(0.9, 0.2), { colours: ['#8fe0ff'], count: 4, way: new Vector3(0, 0.8, 0.2), stray: 0.6 });
            yield* all(man.bend('armR', [0, 0, 0], 0.25), man.bend('head', [0, 0, 0], 0.25));
            yield* man.twirl(1, 0.6);
          })()),
          after(1.2, bloom(c, tulip)),
        ),
        warming(c, me, () => man.at(0.6)),
      );
      man.keep('b');
      c.sound('aah', 0.7);
      yield* all(man.cheer(2, 0.3), me.swell(1, 0.6));
      c.hearts(man.at(1.05), 4);
    }),
    man: solo(function* (c, me) {
      if (!c.count('coat')) {
        me.pose('a');
        yield* me.squish(0.08, 0.4);
        yield* all(me.twirl(2, 1), after(0.55, () => me.keep('b')));
      }
      me.keep('b');
      yield* me.jump({ high: 0.45, seconds: 0.55 });
      yield* during(me.dance(6, 2.2, 10), every(0.35, () => c.notes(me.at(1.05))));
    }),
    tulip: solo((c, me) => bloom(c, me)),
  },
  {
    // Not too hard. Just enough for a kite.
    wind: act(['kite'], function* (c, me) {
      const kite = c.who('kite');
      const { home } = kite;
      yield* breatheIn(me, 1.1, 0.6);
      me.pose('b');
      me.hide('gust');
      yield* during(all(me.swell(1, 2.6), kite.fly([above(home, 0.25, -0.8, 0.2), above(home, 0.45, -1.5, 0), above(home, 0.2, -0.9, -0.2), above(home, 0.55, -0.2, 0), home], 3, { lead: 'none' }), over(3, (t) => (kite.part.roll = sin(t * PI * 6) * 0.35 * (1 - t)), curves.even)), gale(c, me, () => kite.at(0.5), 0.5));
      yield* all(me.lean(0, 0, 0.4), me.dance(3, 1.2, 7));
    }),
    sun: act(['man', 'wind'], function* (c, me) {
      const [man, friend] = [c.who('man'), c.who('wind')];
      me.pose('b');
      yield* during(all(me.twirl(1, 1.4), me.swell(1.18, 0.8), after(0.3, friend.dance(5, 2.2, 8)), after(0.4, man.cheer(4, 0.35))), every(0.1, () => c.throw('star', me.at(0.55), { colours: WARM, count: 2, way: new Vector3(0, 0.1, 0.3), stray: 2, size: 1, life: 0.8, gravity: -0.4 })));
      c.hearts(above(me.at(0.5), 0, 0.8), 3);
      yield* me.swell(1, 0.5);
    }),
    // Loop, loop, and a long, long tail.
    kite: solo(function* (c, me) {
      me.pose('b');
      const { home, part } = me;
      const ribbon = (): Script => every(0.045, () => c.throw('paper', me.at(0.15), { colours: ['#ff6f59', '#ffc93c', '#4cb8e8', '#4fb35a'], count: 1, way: new Vector3(0, -0.1, 0), stray: 0.1, size: 0.8, life: 1.2, gravity: -0.4 }));
      yield* during((function* () {
        const r = 0.55;
        for (const way of [1, -1]) {
          part.pivot = 0.5;
          yield* over(1.5, (t) => {
            const a = t * PI * 2;
            me.put(above(home, (1 - Math.cos(a)) * r * 0.75, sin(a) * r * way));
            part.roll = -a * way;
          }, curves.smooth);
          part.roll = 0;
        }
        yield* me.fly([above(home, 0.3, c.wide * 0.6, 0.3), above(home, 0.5, 0, -0.2), above(home, 0.2, -c.wide * 0.55, 0.3), home], 2.6, { lead: 'none' });
      })(), ribbon());
    }),
    man: act(['kite'], function* (c, me) {
      const kite = c.who('kite');
      const above_ = (): Vector3 => above(new Vector3(me.feet.x, kite.home.y + 0.25, kite.home.z), 0, 0.1);
      const flying = (): Script => always((dt) => {
        const at = kite.feet.lerp(above_(), 1 - Math.exp(-3 * dt));
        kite.put(at);
        kite.part.roll = (above_().x - at.x) * -0.4;
      });
      yield* during(me.tour([c.spot(0.4, 0.86), c.spot(0.6, 0.66), c.spot(0, 0.6), c.spot(-0.6, 0.7), c.spot(-0.4, 0.88), me.home], { gait: 'trot', speed: 2.2 }), flying(), every(0.4, () => c.notes(me.at(1))));
      yield* all(me.front(0.2), me.cheer(2, 0.35), kite.fly([kite.home], 0.9, { lead: 'none' }));
    }),
  },
];

/** One petal, two petals, all the petals. */
function* bloom(c: Cast, tulip: Player): Script {
  yield* over(0.4, (t) => (tulip.part.squash = 0.18 * t));
  tulip.keep('b');
  c.sound('sparkle', 0.5);
  yield* all(over(0.6, (t) => (tulip.part.squash = 0.18 * (1 - t)), curves.over), tulip.swell(1.2, 0.6, curves.over));
  c.throw('leaf', tulip.at(0.9), { colours: ['#ff7a8f', '#ffb3c0', '#ffd6de'], count: 12, way: new Vector3(0, 1.1, 0.1), stray: 1, size: 1.2, life: 1.8, gravity: -0.8 });
  yield* all(tulip.swell(1, 0.5), tulip.dance(4, 1.5, 9));
}

