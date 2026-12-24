import { Vector3 } from 'three';
import { above, act, after, all, call, curves, during, every, lap, over, round, snoring, solo, wait, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, abs } = Math;
const GRASS = ['#7cc850', '#a6e070', '#5da83e'];

/** In goes the air, and out it comes again. */
function* snore(c: Cast, me: Player, breaths = 2, seconds = 1.5): Script {
  me.pose('b');
  yield* during(
    over(seconds * breaths, (t) => {
      const breath = sin(t * breaths * PI * 2 - PI / 2) * 0.5 + 0.5;
      me.part.size = 1 + breath * 0.13;
      me.part.squash = (0.5 - breath) * 0.1;
    }, curves.even),
    every(0.7, () => c.zed(me.at(0.95, 0.3, 0.35))),
  );
  yield* me.swell(1, 0.3);
}

/** Rolls over in bed. */
function* rollOver(me: Player, seconds = 1.6): Script {
  me.part.pivot = 0.5;
  yield* over(seconds, (t) => {
    me.part.roll = PI * 2 * t;
    me.part.offset.x = sin(t * PI * 2) * 0.22;
    me.part.offset.y = abs(sin(t * PI)) * 0.12;
  }, curves.smooth);
  me.part.roll = me.part.pivot = 0;
}

/** Squats down, pushes hard, and there it is. */
function* layAnEgg(c: Cast, me: Player): Script {
  yield* me.munch(2, 42, 0.26);
  yield* me.turn(-42, 0.3);
  yield* over(0.35, (t) => (me.part.squash = 0.24 * t));
  yield* me.shiver(0.7, 2);
  const behind = me.at(0, -0.42);
  const egg = c.extra('egg', me.tall * 0.3, above(behind, 0.12));
  egg.root.rotation.z = 0.2;
  c.sound('pop', 0.9);
  yield* all(egg.appear(0.25), over(0.25, (t) => (me.part.squash = 0.24 - 0.36 * t)), egg.toss(above(behind, 0, 0.12, 0.12), 0.18, 0.4, 0));
  me.part.squash = 0;
  me.pose('b');
  c.stars(egg.at, 6);
  yield* all(me.front(0.3), me.bounce(2, 0.28));
  yield* me.face(egg.at, 0.2);
  yield* me.nod(2, 0.6);
  yield* all(egg.vanish(0.4), me.front(0.3));
}

/** Everybody walks behind whoever is in front. */
function* parade(c: Cast, line: readonly Player[], trip: readonly Vector3[], gait: 'waddle' | 'trot' = 'waddle', speed = 1.7): Script {
  for (const each of line) each.pose('b');
  yield* during(all(...line.map((each, i) => after(i * 0.42, each.tour([...trip, each.home], { gait, speed })))), every(0.35, () => c.notes(line[0]?.at(1.1) ?? new Vector3())));
  yield* all(...line.map((each) => each.front(0.25)));
}

export const sun: readonly PageActs[] = [
  {
    sun: solo(function* (c, me) {
      yield* snore(c, me, 2);
      yield* rollOver(me);
      yield* snore(c, me, 1);
    }),
    // One soft paw on that big round nose. Nothing happens.
    cat: act(['sun'], function* (c, me) {
      const sleeper = c.who('sun');
      yield* all(me.lean(14, 0, 0.45), over(0.45, (t) => (me.part.squash = 0.1 * t)));
      yield* all(me.lean(0, 0, 0.3), over(0.3, (t) => (me.part.squash = 0.1 * (1 - t))));
      yield* me.go(above(sleeper.feet, 0, -0.3, 0.75).setY(me.home.y), { gait: 'sneak', speed: 1.4 });
      yield* me.face(sleeper, 0.2);
      yield* me.jump({ high: 0.95, seconds: 0.75 });
      yield* all(sleeper.squish(0.16, 0.7), sleeper.lean(0, 12, 0.2));
      c.sound('bounce', 0.4);
      yield* all(sleeper.lean(0, 0, 0.6), during(wait(0.9), snoring(c, sleeper, 0.95, 0.35)));
      yield* me.shakeHead(1, 0.5);
      yield* me.goHome({ gait: 'trot', speed: 1.9 });
      me.pose('b');
      yield* me.squish(0.12);
    }),
    hen: solo(layAnEgg),
  },
  {
    // A snore can be a very strong wind.
    sun: act(['chick'], function* (c, me) {
      const chick = c.who('chick');
      yield* me.swell(1.22, 0.9);
      me.pose('b');
      const blow = every(0.05, () => c.puff(me.at(0.35, 0.4), { colours: ['#ffffff', '#fff3cf'], count: 1, size: 1.1, life: 0.8, way: chick.at(0.4).sub(me.at(0.35)).multiplyScalar(1.6), stray: 0.25, gravity: 0 }));
      c.sound('breeze', 0.7);
      const from = chick.home;
      const to = above(from, 0, -1.5, 0.1);
      chick.pose('b');
      chick.part.pivot = 0.5;
      yield* during(all(me.swell(0.96, 0.9), over(1.1, (t) => {
        chick.put(new Vector3().lerpVectors(from, to, t));
        chick.part.offset.y += abs(sin(t * PI * 3)) * 0.22;
        chick.part.roll = t * PI * 4;
      }, curves.out)), blow);
      chick.part.roll = chick.part.pivot = 0;
      yield* all(chick.shakeHead(2, 0.6), me.swell(1, 0.3));
      yield* all(chick.goHome({ gait: 'scuttle', speed: 2.4, faces: true }), snore(c, me, 1));
    }),
    // COCK-A-DOODLE-DOO!
    rooster: act(['sun', 'chick'], function* (c, me) {
      const [sleeper, chick] = [c.who('sun'), c.who('chick')];
      yield* me.go(above(me.home, 0, 0.35, 0.05), { gait: 'waddle', speed: 1.3 });
      yield* all(me.lean(-16, 0, 0.4), over(0.4, (t) => (me.part.squash = 0.12 * t)));
      me.pose('b');
      yield* during(
        all(over(0.2, (t) => (me.part.squash = 0.12 - 0.28 * t)), me.bend('head', [-20, 0, 0], 0.2), me.shiver(1.5, 1.2), after(0.15, all(sleeper.shiver(1.3, 2), chick.bounce(3, 0.25, 0.34)))),
        every(0.13, () => {
          c.rumble(0.15);
          c.throw('note', me.at(0.95, 0.3), { colours: ['#ff6f59', '#ffc93c', '#4cb8e8'], count: 1, way: sleeper.at(0.4).sub(me.at(0.95)).multiplyScalar(1.1), stray: 0.35, size: 1.9, life: 1.1, gravity: 0 });
        }),
      );
      yield* all(over(0.3, (t) => (me.part.squash = -0.16 * (1 - t))), me.lean(0, 0, 0.3), me.bend('head', [0, 0, 0], 0.3));
      yield* all(snore(c, sleeper, 1), after(0.4, me.shakeHead(2, 0.8)));
      yield* me.goHome({ gait: 'waddle', speed: 1.4 });
    }),
    chick: solo(function* (c, me) {
      yield* me.tour(round(c, me, 0.9, 0.4), { gait: 'scuttle', speed: 2.3 });
      // Head over heels.
      yield* me.jump({ to: above(me.home, 0, 0.3, 0.05), high: 0.35, seconds: 0.55, flip: 1 });
      c.dust(me.feet, 4);
      yield* me.shakeHead(2, 0.5);
      yield* me.goHome({ gait: 'scuttle', faces: true, speed: 1.8 });
      yield* call(me, 2, 0.3);
    }),
    // Where the hen goes, the chick goes.
    hen: act(['chick'], function* (c, me) {
      const chick = c.who('chick');
      yield* call(me, 1, 0.4);
      const trip = [c.spot(0.36, 0.92), c.spot(-0.1, 0.94), c.spot(-0.16, 0.72)];
      yield* all(me.tour([...trip, me.home], { gait: 'waddle', speed: 1.6 }), after(0.5, chick.tour([...trip, chick.home], { gait: 'scuttle', speed: 1.7 })));
      yield* all(me.front(0.2), chick.front(0.2));
      yield* all(me.munch(3), chick.munch(3, 40, 0.28));
      c.hearts(chick.at(1), 3);
    }),
  },
  {
    sun: solo(function* (c, me) {
      yield* snore(c, me, 1);
      yield* rollOver(me, 1.5);
      yield* rollOver(me, 1.2);
      yield* snore(c, me, 1);
    }),
    // MOO! And the sun rolls over.
    cow: act(['sun'], function* (c, me) {
      const sleeper = c.who('sun');
      yield* me.munch(3, 40, 0.34);
      c.throw('leaf', me.at(0.35, 0.5), { colours: GRASS, count: 6, stray: 0.8, way: new Vector3(0, 0.9, 0) });
      yield* all(me.turn(-32, 0.3), me.lean(-8, 0, 0.35));
      me.pose('b');
      yield* during(all(me.bend('head', [-18, 0, 0], 0.25), me.shiver(1.3, 0.9), after(0.4, rollOver(sleeper, 1.4))), every(0.16, () => {
        c.rumble(0.18);
        c.notes(me.at(0.9, 0.4));
      }));
      yield* all(me.bend('head', [0, 0, 0], 0.25), me.lean(0, 0, 0.25), me.front(0.3));
      yield* all(snore(c, sleeper, 1), me.swing('tail1', [0, 0, 26], 3, 1.4));
    }),
    // Round and round after his own tail.
    dog: solo(function* (c, me) {
      me.pose('b');
      yield* during(all(me.twirl(4, 1.8), me.bounce(4, 0.12, 0.42)), every(0.1, () => c.dust(me.at(0.02), 1)));
      yield* over(1, (t) => {
        me.part.roll = sin(t * PI * 5) * 0.22 * (1 - t);
        me.part.heading = me.actor.yaw + sin(t * PI * 4) * 0.4 * (1 - t);
      }, curves.even);
      yield* call(me, 2, 0.32);
    }),
    duck: solo(function* (c, me) {
      yield* during(lap(c, me, 'waddle', 1.5, 0.9, 0.3), every(0.5, () => c.sound('steps', 0.12)));
      c.splash(me.feet, 0.8);
      me.pose('b');
      yield* me.shiver(0.7, 2);
      yield* me.bounce(2, 0.24);
    }),
  },
  {
    // One eye open. One eye shut. Hmm.
    sun: solo(function* (c, me) {
      yield* over(0.5, (t) => (me.part.offset.y = -0.34 * t));
      yield* wait(0.3);
      me.pose('b');
      yield* all(over(0.9, (t) => (me.part.offset.y = -0.34 + 0.52 * t), curves.over), me.swell(1.16, 0.7));
      c.throw('star', me.at(0.6), { colours: ['#fff6cf', '#ffe04a'], count: 14, way: new Vector3(0, 0.3, 0.3), stray: 2.2, size: 1, life: 1, gravity: -0.5 });
      yield* me.swing('head', [0, 26, 0], 1, 1);
      me.pose('a');
      yield* all(over(0.7, (t) => (me.part.offset.y = 0.18 * (1 - t))), me.swell(1, 0.7));
      yield* snore(c, me, 1);
    }),
    // A lovely roll in the mud.
    pig: solo(function* (c, me) {
      yield* over(0.3, (t) => (me.part.squash = 0.14 * t));
      const from = me.home;
      for (const end of [above(from, 0, 0.9, 0.05), from]) {
        yield* during(me.tumble(end, { speed: 1.2 }), every(0.05, () => c.throw('bead', me.at(0.1), { colours: ['#9a6a42', '#7c5433', '#b98656'], count: 2, way: new Vector3(0, 1.3, 0.1), stray: 1, size: 1.2, life: 0.7 })));
      }
      me.part.squash = 0;
      me.pose('b');
      yield* me.shiver(0.7, 2.4);
      yield* me.bounce(2, 0.22);
    }),
    // Over the pig!
    sheep: act(['pig'], function* (c, me) {
      const pig = c.who('pig');
      yield* me.go(above(pig.feet, 0, -pig.wide - 0.35, 0.02), { gait: 'trot', speed: 1.9 });
      me.pose('b');
      yield* me.jump({ to: above(pig.feet, 0, pig.wide + 0.35, 0.02), high: pig.tall * 1.45, seconds: 0.95 });
      yield* all(pig.squish(0.16, 0.4), me.turn(-90, 0.3));
      yield* me.jump({ to: above(pig.feet, 0, -pig.wide - 0.35, 0.02), high: pig.tall * 1.45, seconds: 0.95 });
      c.sound('sheep', 0.6);
      yield* all(me.goHome({ gait: 'trot', speed: 1.9 }), pig.bounce(2, 0.2));
    }),
    // Once round the farm, and up on two legs.
    horse: solo(function* (c, me) {
      yield* during(me.tour([c.spot(0.5, 0.82), c.spot(0, 0.94), c.spot(-0.6, 0.78), c.spot(-0.62, 0.3), c.spot(0, 0.22), me.home], { gait: 'gallop', speed: 3.2 }), every(0.12, () => c.dust(me.at(0.02, -0.4), 1)));
      yield* me.turn(60, 0.2);
      me.pose('b');
      yield* me.lean(-34, 0, 0.35, curves.out);
      yield* all(me.swing('legFL', [40, 0, 0], 2, 0.8), me.swing('legFR', [-40, 0, 0], 2, 0.8), after(0.1, () => c.sound('horse', 0.5)));
      yield* me.lean(0, 0, 0.25, curves.in);
      c.thud(me.feet, 0.4);
      yield* me.front(0.3);
    }),
  },
  {
    // Up comes the sun, and the whole farm dances.
    sun: act(['rooster', 'cow', 'pig', 'sheep', 'duck'], function* (c, me) {
      const friends = ['rooster', 'cow', 'pig', 'sheep', 'duck'].map((id) => c.who(id));
      const low = -me.tall * 0.62;
      yield* all(over(0.6, (t) => (me.part.offset.y = low * t)), me.swell(0.8, 0.6));
      me.pose('b');
      yield* all(over(1.3, (t) => (me.part.offset.y = low * (1 - t)), curves.over), me.swell(1.2, 1.2));
      for (const friend of friends) friend.pose('b');
      yield* during(all(me.dance(6, 2.4, 9), ...friends.map((friend, i) => after(i * 0.07, i % 2 ? friend.dance(6, 2.3, 10) : friend.bounce(5, 0.24)))), every(0.14, () => {
        c.throw('star', me.at(0.55), { colours: ['#fff6cf', '#ffe04a', '#ffc93c'], count: 2, way: new Vector3(0, 0.4, 0.4), stray: 2.4, size: 1, life: 0.9, gravity: -0.6 });
      }), every(0.5, () => c.notes(friends[Math.floor(Math.random() * 5)]?.at(1.1) ?? me.at(0))));
      yield* me.swell(1, 0.4);
    }),
    rooster: solo(function* (c, me) {
      yield* call(me, 1, 0.6, -26);
      me.pose('b');
      yield* during(me.jump({ high: 0.9, seconds: 1, spin: 1 }), every(0.07, () => c.throw('leaf', me.at(0.5), { colours: ['#ffffff', '#ffd6a0', '#ff8a5c'], count: 1, way: new Vector3(0, 0.4, 0), stray: 0.8, size: 1, life: 1.2, gravity: -0.7 })));
      yield* during(call(me, 2, 0.45), every(0.2, () => c.notes(me.at(1))));
    }),
    // A cow can do a little dance.
    cow: solo(function* (c, me) {
      me.pose('b');
      yield* during(all(me.dance(6, 2.4, 13), me.swing('tail1', [0, 0, 30], 4, 2.4)), every(0.35, () => c.notes(me.at(1.05))));
      yield* me.jump({ high: 0.4, seconds: 0.5 });
      c.thud(me.feet, 0.6);
    }),
    pig: solo(function* (c, me) {
      me.pose('b');
      yield* me.jump({ high: 0.9, seconds: 0.85, flip: 1 });
      c.splash(me.feet, 0.5);
      yield* lap(c, me, 'trot', 2.2, 0.7, 0.4);
      c.hearts(me.at(1), 4);
    }),
    // As bouncy as a cloud.
    sheep: solo(function* (c, me) {
      me.pose('b');
      for (const [x, high] of [[0.25, 0.7], [-0.25, 0.9], [0, 0.6]] as const) {
        yield* me.jump({ to: above(me.home, 0, x), high, seconds: 0.62, quick: true });
        c.sound('bounce', 0.35);
        c.puff(me.at(0.2), { count: 4, size: 1.2, life: 0.8, stray: 0.7 });
      }
      yield* me.dance(3, 1);
    }),
    // Follow me, everybody!
    duck: act(['pig', 'sheep'], function* (c, me) {
      yield* call(me, 2, 0.3);
      yield* parade(c, [me, c.who('sheep'), c.who('pig')], [c.spot(0.36, 0.95), c.spot(-0.3, 0.95), c.spot(-0.62, 0.8), c.spot(-0.5, 0.56), c.spot(0.1, 0.5), c.spot(0.46, 0.66)]);
    }),
  },
];
