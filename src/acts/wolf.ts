import { Vector3 } from 'three';
import { above, act, after, all, always, call, curves, during, every, hug, lap, over, solo, wait, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI } = Math;

/** Hands round the mouth, and as loud as he can. */
function* shoutOut(c: Cast, boy: Player, times_ = 2): Script {
  boy.pose('b');
  for (let i = 0; i < times_; i += 1) {
    yield* all(boy.lean(-9, 0, 0.18), boy.bend('head', [-16, 0, 0], 0.18), over(0.18, (t) => (boy.part.squash = 0.08 * t)));
    c.throw('note', boy.at(0.8, 0.3), { colours: ['#ff6f59', '#ffc93c'], count: 3, way: new Vector3(1.3, 0.5, 0.2), stray: 0.5, size: 1.6, life: 0.9, gravity: 0 });
    yield* all(boy.lean(6, 0, 0.3), boy.bend('head', [4, 0, 0], 0.3), over(0.3, (t) => (boy.part.squash = 0.08 - 0.18 * t)));
    yield* over(0.12, (t) => (boy.part.squash = -0.1 * (1 - t)));
  }
  yield* all(boy.lean(0, 0, 0.2), boy.bend('head', [0, 0, 0], 0.2));
}

/** Holds his tummy, and rocks. */
function* giggle(c: Cast, boy: Player, seconds = 1.4): Script {
  c.sound('boy-laugh', 0.6);
  yield* all(boy.dance(7, seconds, 6), boy.swing('head', [14, 0, 0], 4, seconds));
}

/** Where? Where? */
const searching = (who: Player): Script => who.swing('head', [0, 48, 0], 1.5, 1.3);

/** Everybody drops what they are doing and runs to help. */
function* everybodyComes(c: Cast, boy: Player, helpers: readonly Player[], gait: 'trot' | 'step', speed: number): Script {
  yield* all(...helpers.map((each, i) => (function* () {
    yield* wait(i * 0.16);
    each.pose('b');
    yield* during(each.go(above(boy.home, 0, boy.wide * 0.55 + 0.55 + i * 0.72, 0.1 + (i % 2) * 0.3), { gait, speed }), every(0.12, () => c.dust(each.at(0.02, -0.2), 1)));
    each.pose('a');
    yield* searching(each);
  })()));
}

const homeAgain = (them: readonly Player[], speed = 1.5): Script => all(...them.map((each, i) => after(i * 0.12, each.goHome({ gait: 'step', speed }))));

/** Hands on hips. Tut, tut. */
function* tellOff(them: readonly Player[]): Script {
  yield* all(...them.map((each, i) => after(i * 0.1, all(each.shakeHead(3, 1.2), each.bounce(2, 0.07, 0.5)))));
}

export const wolf: readonly PageActs[] = [
  {
    // One sheep, two sheep... it is very hard to stay awake.
    boy: act(['sheep', 'lamb'], function* (c, me) {
      const [sheep, lamb] = [c.who('sheep'), c.who('lamb')];
      yield* all(me.bend('head', [-22, 0, 0], 0.5), over(0.5, (t) => (me.part.squash = -0.1 * t)));
      me.pose('b');
      yield* all(me.bend('head', [0, 0, 0], 0.5), over(0.5, (t) => (me.part.squash = -0.1 * (1 - t))));
      const over_ = function* (each: Player): Script {
        yield* each.go(c.spot(0.1, 0.56), { gait: 'trot', speed: 2 });
        yield* each.jump({ to: c.spot(-0.1, 0.92), high: 0.7, seconds: 0.7 });
        c.sound('tap-light', 0.4);
        yield* each.goHome({ gait: 'trot', speed: 1.8 });
      };
      yield* all(over_(sheep), after(0.7, over_(lamb)), after(0.6, during(over(2.6, (t) => (me.part.roll = sin(t * PI * 3) * 0.08), curves.even), every(0.7, () => c.zed(me.at(1, 0, 0.2))))));
      me.part.roll = 0;
      yield* me.shiver(0.3, 2);
      yield* me.wave(0.5);
    }),
    sheep: solo(function* (c, me) {
      yield* me.munch(4, 44, 0.32);
      c.throw('leaf', me.at(0.4, 0.5), { colours: ['#7cc850', '#a6e070'], count: 7, way: new Vector3(0, 0.8, 0.2), stray: 0.8, gravity: -1.5 });
      yield* call(me, 2, 0.4);
      yield* lap(c, me, 'trot', 1.8, -0.9, 0.5);
      yield* me.jump({ high: 0.5, seconds: 0.6 });
    }),
    // Boing, boing, right over the big one.
    lamb: act(['sheep'], function* (c, me) {
      const sheep = c.who('sheep');
      me.pose('b');
      yield* me.go(above(sheep.home, 0, -sheep.wide * 0.8, 0.15), { gait: 'hop', speed: 2.2 });
      yield* me.jump({ to: above(sheep.home, 0, sheep.wide * 0.65, 0.15), high: sheep.tall * 1.3, seconds: 0.85 });
      yield* sheep.face(me, 0.3);
      yield* all(me.face(sheep, 0.2), sheep.bend('head', [18, 0, 0], 0.3));
      c.hearts(me.at(1.1), 4);
      yield* all(sheep.bend('head', [0, 0, 0], 0.3), me.jump({ to: above(sheep.home, 0, -sheep.wide * 0.8, 0.15), high: sheep.tall * 1.3, seconds: 0.85 }));
      yield* all(me.goHome({ gait: 'hop', speed: 2.2 }), sheep.front(0.3));
    }),
  },
  {
    // Wolf! Wolf! Ha ha, no, there is not.
    boy: act(['baker', 'farmer', 'dog'], function* (c, me) {
      const helpers = [c.who('dog'), c.who('baker'), c.who('farmer')];
      yield* all(shoutOut(c, me), after(0.35, everybodyComes(c, me, helpers, 'trot', 2.3)));
      yield* all(giggle(c, me), ...helpers.map((each) => each.squish(0.08, 0.6)));
      yield* homeAgain(helpers);
    }),
    // With his rolling pin at the ready.
    baker: solo(function* (c, me) {
      me.pose('b');
      yield* me.go(above(me.home, 0, -0.7, 0.15), { gait: 'trot', speed: 2 });
      yield* all(me.swing('armR', [-60, 0, 0], 3, 1), me.bounce(3, 0.12, 0.33));
      yield* searching(me);
      c.puff(me.at(0.6, 0.2), { count: 6, size: 1.1, life: 0.9 });
      yield* me.goHome({ gait: 'step', speed: 1.6 });
    }),
    farmer: solo(function* (c, me) {
      me.pose('b');
      yield* me.tour([c.spot(0.5, 0.74), c.spot(0.24, 0.88), c.spot(0.44, 0.66)], { gait: 'trot', speed: 2 });
      yield* during(all(me.twirl(1, 0.7), me.swing('armR', [0, 0, -50], 2, 0.9)), every(0.09, () => c.dust(me.at(0.03, 0.4), 2)));
      yield* searching(me);
      yield* me.goHome({ gait: 'step', speed: 1.6 });
    }),
    // Sniff, sniff, sniff. No wolf here.
    dog: solo(function* (c, me) {
      yield* call(me, 2, 0.32);
      yield* all(me.bend('head', [36, 0, 0], 0.2), wait(0.1));
      yield* during(me.tour([c.spot(0.16, 0.96), c.spot(0.4, 0.86), c.spot(0.06, 0.74), c.spot(-0.3, 0.8)], { gait: 'scuttle', speed: 1.7 }), every(0.3, () => c.puff(me.at(0.12, 0.6), { count: 1, size: 0.5, life: 0.4 })));
      yield* me.bend('head', [0, 0, 0], 0.2);
      yield* me.shakeHead(2, 0.6);
      yield* me.goHome({ gait: 'trot', speed: 1.9 });
    }),
  },
  {
    // Again. They come, but not so fast. And they are not pleased.
    boy: act(['baker', 'farmer'], function* (c, me) {
      const helpers = [c.who('baker'), c.who('farmer')];
      yield* all(shoutOut(c, me), after(0.5, everybodyComes(c, me, helpers, 'step', 1.5)));
      yield* giggle(c, me, 1);
      yield* all(tellOff(helpers), after(0.5, all(me.lean(-6, 0, 0.3), me.squish(0.14, 0.6))));
      c.sound('hmph', 0.6);
      yield* all(homeAgain(helpers), me.lean(0, 0, 0.4));
    }),
    baker: act(['boy'], function* (c, me) {
      const boy = c.who('boy');
      yield* me.go(above(boy.home, 0, boy.wide * 0.6 + 0.6, 0.12), { gait: 'stomp', speed: 1.5 });
      yield* me.turn(-55, 0.2);
      me.pose('b');
      yield* all(me.swing('armR', [-50, 0, 0], 3, 1.1), me.shakeHead(3, 1.1), boy.squish(0.16, 1));
      yield* me.goHome({ gait: 'stomp', speed: 1.5 });
    }),
    farmer: solo(function* (c, me) {
      me.pose('b');
      for (let i = 0; i < 3; i += 1) {
        yield* me.jump({ high: 0.14, seconds: 0.26, quick: true });
        c.thud(me.feet, 0.35);
      }
      c.puff(me.at(1), { colours: ['#ffffff', '#ffd9cf'], count: 7, size: 1.1, life: 0.7, way: new Vector3(0, 0.9, 0), stray: 0.8 });
      yield* me.shakeHead(3, 1);
      yield* all(me.turn(150, 0.4), wait(0.8));
      yield* me.front(0.4);
    }),
  },
  {
    // This time it is true. Run, sheep, run!
    wolf: act(['sheep', 'boy'], function* (c, me) {
      const [sheep, boy] = [c.who('sheep'), c.who('boy')];
      yield* me.go(c.spot(0.22, 0.66), { gait: 'sneak', speed: 1.2 });
      yield* me.face(sheep, 0.2);
      me.pose('b');
      yield* all(call(me, 1, 0.6, -24), sheep.shiver(0.7, 2.4), boy.shiver(0.7, 2));
      sheep.pose('b');
      boy.pose('b');
      const trip = [c.spot(-0.4, 0.9), c.spot(0.1, 0.95), c.spot(0.6, 0.85), c.spot(0.76, 0.5), c.spot(0.36, 0.22), c.spot(-0.3, 0.2), c.spot(-0.76, 0.42)];
      yield* during(
        all(
          sheep.tour([...trip, sheep.home], { gait: 'gallop', speed: 3 }),
          after(0.35, me.tour([...trip, c.spot(-0.5, 0.7), c.spot(0.1, 0.62), me.home], { gait: 'gallop', speed: 3 })),
          all(boy.bounce(7, 0.24, 0.5), boy.swing('armL', [0, 0, 40], 7, 3.6)),
        ),
        every(0.08, () => {
          c.dust(sheep.at(0.02, -0.3), 1);
          c.dust(me.at(0.02, -0.3), 1);
        }),
      );
      yield* all(me.front(0.3), sheep.front(0.2));
      yield* sheep.squish(0.1);
    }),
    // It is true! Really, really true!
    boy: act(['wolf'], function* (c, me) {
      const beast = c.who('wolf');
      yield* me.jump({ high: 0.6, seconds: 0.55 });
      yield* shoutOut(c, me, 2);
      yield* all(me.turn(60, 0.2), me.bend('armL', [-95, 0, 0], 0.25), beast.bend('head', [0, 26, 0], 0.4));
      yield* me.shiver(0.6, 1.8);
      yield* all(me.bend('armL', [0, 0, 0], 0.2), beast.bend('head', [0, 0, 0], 0.4));
      yield* during(lap(c, me, 'trot', 2.5, -0.9, 0.5), every(0.12, () => c.dust(me.at(0.02), 1)));
      yield* me.shiver(0.4, 2);
    }),
    // Safest behind somebody. Is it gone?
    sheep: act(['boy'], function* (c, me) {
      const boy = c.who('boy');
      yield* me.shiver(0.4, 2.4);
      yield* me.go(above(boy.home, 0, -0.45, -0.42), { gait: 'gallop', speed: 2.8 });
      yield* me.front(0.2);
      yield* all(me.shiver(1, 1.6), boy.shiver(0.8, 1.2));
      yield* me.go(above(boy.home, 0, -0.85, -0.2), { gait: 'sneak', speed: 1.1, faces: false });
      yield* me.shakeHead(1, 0.6);
      yield* me.goHome({ gait: 'trot', speed: 1.7 });
    }),
  },
  {
    // I am sorry. I will always tell the truth.
    boy: act(['baker', 'sheep', 'lamb'], function* (c, me) {
      const [baker, sheep, lamb] = [c.who('baker'), c.who('sheep'), c.who('lamb')];
      me.hide('lamb');
      yield* me.face(baker, 0.3);
      yield* all(me.lean(16, 0, 0.4), me.bend('head', [24, 0, 0], 0.4));
      yield* wait(0.5);
      yield* baker.go(above(me.home, 0, me.wide * 0.55 + 0.5, 0.12), { gait: 'step', speed: 1.4 });
      yield* all(baker.nod(2, 0.7), me.lean(0, 0, 0.4), me.bend('head', [0, 0, 0], 0.4));
      yield* hug(c, baker, me, 'step');
      yield* all(sheep.bounce(3, 0.3), lamb.bounce(3, 0.3), me.cheer(3, 0.3), baker.goHome({ gait: 'step', speed: 1.5 }));
    }),
    baker: act(['boy'], function* (c, me) {
      const boy = c.who('boy');
      boy.hide('lamb');
      yield* hug(c, me, boy, 'step', 1.4);
      yield* me.goHome({ gait: 'step', speed: 1.5 });
      yield* me.wave(0.6);
    }),
    // Home safe, every one of them.
    sheep: act(['lamb'], function* (c, me) {
      const lamb = c.who('lamb');
      me.pose('b');
      lamb.pose('b');
      const trip = [c.spot(-0.4, 0.8), c.spot(0.1, 0.92), c.spot(0.1, 0.72)];
      yield* all(me.tour([...trip, me.home], { gait: 'trot', speed: 1.7 }), after(0.3, lamb.tour([c.spot(0, 0.94), c.spot(-0.35, 0.82), c.spot(-0.1, 0.7), lamb.home], { gait: 'hop', speed: 1.9 })));
      yield* all(me.front(0.3), lamb.front(0.3));
      yield* all(me.bounce(2, 0.3), lamb.bounce(3, 0.35));
    }),
    // Up into his arms.
    lamb: act(['boy'], function* (c, me) {
      const boy = c.who('boy');
      boy.hide('lamb');
      yield* me.go(above(boy.home, 0, 0.5, 0.3), { gait: 'hop', speed: 2 });
      yield* all(boy.lean(12, 0, 0.3), boy.turn(26, 0.3));
      const arms = (): Vector3 => boy.at(0.3, 0.3);
      me.still();
      yield* all(me.jump({ to: arms(), high: 0.5, seconds: 0.55 }), over(0.55, (t) => (me.part.size = 1 - 0.3 * t)), after(0.3, all(boy.bend('armL', [-70, 0, 10], 0.25), boy.bend('armR', [-70, 0, -10], 0.25))));
      const held = (): Script => always(() => me.put(arms()));
      yield* during(boy.lean(0, 0, 0.3), held());
      c.hearts(me.at(1.1), 5);
      yield* during(boy.dance(4, 2, 7), held(), every(0.4, () => c.hearts(me.at(1), 1)));
      yield* all(me.jump({ to: me.home, high: 0.6, seconds: 0.75 }), me.swell(1, 0.5), boy.bend('armL', [0, 0, 0], 0.3), boy.bend('armR', [0, 0, 0], 0.3));
      me.pose('b');
      yield* lap(c, me, 'hop', 2.3, 0.7, -0.4);
    }),
  },
];


