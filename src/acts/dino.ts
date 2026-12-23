import { Vector3 } from 'three';
import { above, act, after, all, call, curves, during, every, lap, over, snoring, solo, wait, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI, random } = Math;
const EMBERS = ['#ffe05a', '#ff9a3c', '#ff5a2a'];
const LEAVES = ['#5fae42', '#8fd05e', '#3f8f3a'];

/** Takes a big breath, and lets it all out. */
function* roar(c: Cast, me: Player, seconds = 1.3, power = 0.5): Script {
  yield* all(me.bend('head', [-26, 0, 0], 0.35), me.lean(-10, 0, 0.35), over(0.35, (t) => (me.part.squash = -0.1 * t)));
  me.pose('b');
  yield* during(
    all(me.bend('head', [8, 0, 0], 0.16), me.lean(9, 0, 0.16), over(0.16, (t) => (me.part.squash = -0.1 + 0.16 * t)), over(seconds, (t) => (me.part.offset.x += sin(t * 120) * 0.004))),
    every(0.09, () => {
      c.rumble(power);
      c.puff(me.at(0.72, 0.5), { colours: ['#ffffff', '#fdf3e2'], count: 1, size: 1.1, life: 0.6, way: new Vector3(sin(me.part.heading) * 2, 0.1, cos(me.part.heading) * 2), stray: 0.5, gravity: 0 });
    }),
  );
  yield* all(me.bend('head', [0, 0, 0], 0.25), me.lean(0, 0, 0.25), over(0.25, (t) => (me.part.squash = 0.06 * (1 - t))));
}

/** Everybody else leaves the ground for a moment. */
const shaken = (...them: readonly Player[]): Script => all(...them.map((they, i) => after(i * 0.05, they.jump({ high: 0.25, seconds: 0.32, quick: true }))));

/** Fire, smoke and glowing stones, straight up out of the top. */
const eruption = (c: Cast, me: Player): Script =>
  all(
    beating(2.2, 0.05, () => {
      c.throw('star', me.at(0.95), { colours: EMBERS, count: 2, way: new Vector3(0, 3.4, 0.3), stray: 1.2, size: 1.3, life: 1.3, gravity: -4 });
      c.throw('bead', me.at(0.95), { colours: EMBERS, count: 1, way: new Vector3(0, 3, 0.3), stray: 1.5, size: 1.6, life: 1.2, gravity: -5 });
      if (random() < 0.6) c.puff(me.at(1), { colours: ['#6f6478', '#8d8296', '#c5bccb'], count: 1, size: 2.4, life: 1.8, way: new Vector3(0, 1.5, -0.2), stray: 0.5 });
    }),
  );

function* beating(seconds: number, beat: number, run: () => void): Script {
  yield* during(wait(seconds), every(beat, run));
}

export const dino: readonly PageActs[] = [
  {
    // The whole page jumps when he does.
    trex: act(['triceratops', 'egg'], function* (c, me) {
      const others = [c.who('triceratops'), c.who('egg')];
      me.pose('b');
      for (const [x, z] of [[0.36, 0.6], [0.24, 0.72], [0.3, 0.84]] as const) {
        yield* me.jump({ to: c.spot(x, z), high: 0.22, seconds: 0.36 });
        c.thud(me.feet, 0.7);
        yield* shaken(...others);
      }
      yield* roar(c, me);
      yield* me.goHome({ gait: 'stomp', speed: 1.5 });
    }),
    // One, two, charge!
    triceratops: act(['trex'], function* (c, me) {
      const trex = c.who('trex');
      yield* me.go(c.spot(-0.68, 0.62), { gait: 'step', speed: 1.4, backwards: true });
      yield* me.face(trex, 0.25);
      for (let i = 0; i < 2; i += 1) {
        yield* me.swing('legFR', [-38, 0, 0], 0.5, 0.35);
        c.dust(me.at(0.02, 0.2), 4);
      }
      me.pose('b');
      yield* me.bend('head', [20, 0, 0], 0.2);
      yield* during(me.go(above(trex.feet, 0, -trex.wide * 0.75, 0.25), { gait: 'gallop', speed: 3.6, curve: curves.in }), every(0.07, () => c.dust(me.at(0.02, -0.5), 2)));
      c.sound('bump', 0.8);
      c.thud(me.at(0.4, 0.5), 0.5);
      c.stars(trex.at(0.4, 0.2), 8);
      trex.pose('b');
      yield* all(trex.lean(0, -16, 0.15, curves.out), me.jump({ to: above(me.feet, 0, -0.35), high: 0.25, seconds: 0.35, quick: true }));
      yield* all(trex.dance(4, 1.1, 9), trex.lean(0, 0, 0.5), me.bend('head', [0, 0, 0], 0.2));
      yield* me.goHome({ gait: 'trot', speed: 2 });
    }),
    // It rolls about, and somebody looks out.
    egg: solo(function* (c, me) {
      const roll = function* (to: Vector3, turns: number): Script {
        const from = me.feet;
        yield* over(0.65, (t) => {
          me.put(new Vector3().lerpVectors(from, to, t));
          me.part.offset.y += Math.abs(sin(turns * PI * t)) * 0.12;
          me.part.roll = -turns * PI * 2 * t;
        });
        me.part.roll = 0;
      };
      yield* me.shiver(0.4, 2);
      yield* roll(above(me.home, 0, 0.6, 0.15), 1);
      yield* roll(above(me.home, 0, -0.55, 0.05), -1);
      yield* roll(me.home, 1);
      yield* me.shiver(0.35, 3);
      me.pose('b');
      c.sound('pop', 0.8);
      c.throw('bead', me.at(0.8), { colours: ['#fff1d8', '#e9d2a8'], count: 8, way: new Vector3(0, 1.6, 0.2), stray: 1 });
      yield* me.bend('baby', [0, 45, 0], 0.4);
      yield* me.bend('baby', [0, -45, 0], 0.5);
      yield* me.bend('baby', [0, 0, 0], 0.25);
      c.sound('baby-dino', 0.7);
      c.hearts(me.at(1), 4);
      yield* me.bounce(2, 0.16);
      yield* wait(0.3);
    }),
  },
  {
    // Up goes the long neck. Munch, munch, munch.
    brachiosaurus: act(['baby'], function* (c, me) {
      const baby = c.who('baby');
      yield* all(me.lean(-7, 0, 0.6), me.bend('neck', [-16, 0, 0], 0.7), over(0.7, (t) => (me.part.squash = -0.06 * t)));
      me.pose('b');
      yield* wait(0.25);
      for (let i = 0; i < 4; i += 1) {
        c.sound('munch', 0.35, 0, 0.8);
        c.throw('leaf', me.spotOf('head'), { colours: LEAVES, count: 5, way: new Vector3(0, 0.5, 0.2), stray: 0.8, size: 1.3, life: 1.8, gravity: -0.9 });
        yield* me.bend('head', [16, 0, i % 2 ? 6 : -6], 0.16);
        yield* me.bend('head', [-6, 0, 0], 0.16);
      }
      // One for the baby.
      c.throw('leaf', above(baby.at(1), 0.9), { colours: LEAVES, count: 9, way: new Vector3(0, -0.2, 0), stray: 0.5, size: 1.5, life: 1.9, gravity: -0.8 });
      yield* all(me.lean(0, 0, 0.6), me.bend('neck', [0, 0, 0], 0.6), after(0.3, baby.bounce(3, 0.3)));
      baby.pose('b');
      yield* baby.munch(3, 24, 0.26);
      c.hearts(baby.at(1), 4);
    }),
    // That tail is no good for sitting on.
    stegosaurus: act(['baby'], function* (c, me) {
      const baby = c.who('baby');
      me.pose('b');
      yield* all(me.swing('tail1', [0, 44, 0], 3, 1.5), me.dance(5, 1.5, 6), beating(1.5, 0.25, () => c.dust(me.at(0.05, -0.5), 2)));
      yield* me.twirl(1, 0.8);
      c.thud(me.feet, 0.45);
      yield* all(shaken(baby), me.squish(0.12));
    }),
    // Up the back, and down the tail. Wheee!
    baby: act(['brachiosaurus'], function* (c, me) {
      const big = c.who('brachiosaurus');
      const slide = [big.at(0.62, 0.05), big.at(0.5, -0.2), big.at(0.26, -0.44), big.at(0.05, -0.68)];
      yield* me.go(above(big.at(0, 0.1), 0, 0.2, 0.5).setY(me.home.y), { gait: 'gallop', speed: 2.4 });
      yield* me.jump({ to: slide[0] ?? me.feet, high: 0.8, seconds: 0.65 });
      yield* all(big.squish(0.06, 0.5), me.front(0.2));
      me.pose('b');
      c.sound('slide', 0.6);
      yield* me.fly(slide.slice(1), 0.8, { lead: 'nose', curve: curves.in });
      c.dust(me.feet, 6);
      yield* me.bounce(1, 0.3);
      yield* all(me.goHome({ gait: 'gallop', speed: 2.6 }), after(0.2, () => c.hearts(big.at(1), 3)));
    }),
  },
  {
    // One, two, three horns.
    triceratops: solo(function* (c, me) {
      me.pose('b');
      for (let i = 0; i < 3; i += 1) {
        yield* me.bend('head', [24, 0, [16, -16, 0][i] ?? 0], 0.26);
        c.sound('tap-light', 0.7, 0, 1 + i * 0.25);
        c.throw('star', above(me.spotOf('head'), me.tall * 0.22, [-0.14, 0.14, 0][i] ?? 0, 0.3), { colours: ['#ffe04a', '#fff6cf'], count: 7, way: new Vector3(0, 1.3, 0.2), stray: 0.8, size: 1.4, life: 1 });
        yield* me.bend('head', [-8, 0, 0], 0.26);
      }
      yield* me.bend('head', [0, 0, 0], 0.15);
      yield* me.jump({ high: 0.4, seconds: 0.45 });
      c.thud(me.feet, 0.7);
      yield* me.go(above(me.home, 0, 0.35, 0.4), { gait: 'stomp', speed: 1.4 });
      yield* me.goHome({ gait: 'stomp', speed: 1.4 });
    }),
    // A tail like a hammer.
    ankylosaurus: act(['triceratops', 'baby'], function* (c, me) {
      const others = [c.who('triceratops'), c.who('baby')];
      yield* me.turn(-128, 0.45);
      for (let i = 0; i < 3; i += 1) {
        yield* me.bend('tail1', [38, 0, 0], 0.28, curves.out);
        yield* me.bend('tail1', [-12, 0, 0], 0.1, curves.in);
        c.sound('bump', 0.7, 0, 1 - i * 0.1);
        c.thud(me.at(0.02, -0.8), 0.7);
        yield* all(shaken(...others), me.bend('tail1', [0, 0, 0], 0.2));
      }
      yield* me.front(0.4);
      me.pose('b');
      yield* me.squish(0.12);
    }),
    baby: act(['triceratops'], function* (c, me) {
      const mother = c.who('triceratops');
      me.pose('b');
      yield* me.tour([above(mother.home, 0, 0.9, 0.55), above(mother.home, 0, 0, 0.95), above(mother.home, 0, -0.95, 0.5), above(mother.home, 0, -0.75, -0.35), above(mother.home, 0, 0.6, -0.4), above(mother.home, 0, 0.75, 0.55)], { gait: 'gallop', speed: 3.1 });
      yield* me.face(mother, 0.2);
      yield* all(me.bend('head', [22, 0, 0], 0.2), mother.bend('head', [30, 0, 0], 0.3));
      c.hearts(above(me.at(1), 0.15), 6);
      yield* wait(0.4);
      yield* all(me.bend('head', [0, 0, 0], 0.2), mother.bend('head', [0, 0, 0], 0.3));
      yield* me.goHome({ gait: 'gallop', speed: 2.6 });
    }),
  },
  {
    // Round the bay, down to the water, and up again with a splash.
    pteranodon: solo(function* (c, me) {
      me.pose('b');
      const { home } = me;
      const sea = c.spot(0.1, 0.56);
      yield* me.fly([above(home, 0.35, -0.8, 0.5), above(home, 0.2, -1.2, 1.2), above(sea, 0.12, -0.4, 0.1)], 1.7, { bank: 1.2, curve: curves.in });
      c.splash(sea, 1.4);
      c.sound('fish', 0.7);
      yield* me.fly([above(sea, 0.5, 0.9, -0.1), above(home, 0.45, c.wide * 0.95, 0.3), above(home, 0.5, 0.9, -0.3), home], 2.4, { bank: 1.2, curve: curves.out });
      yield* me.front(0.4);
    }),
    // Down she goes... and there she is.
    plesiosaur: solo(function* (c, me) {
      const dive = function* (to: Vector3): Script {
        const down = -me.tall * 1.1;
        const from = me.feet;
        c.splash(from, 1);
        yield* all(over(0.45, (t) => me.put(above(from, down * t)), curves.in), me.lean(24, 0, 0.3));
        me.part.size = 0.001;
        yield* during(wait(0.55), every(0.1, () => c.bubbles(new Vector3().lerpVectors(from, to, random()), 1)));
        me.part.size = 1;
        me.part.pitch = -0.3;
        c.splash(to, 1.2);
        c.sound('fish', 0.7);
        yield* all(over(0.5, (t) => me.put(above(to, down * (1 - t))), curves.over), me.lean(0, 0, 0.5));
      };
      yield* dive(c.spot(-0.05, 0.6));
      me.pose('b');
      yield* call(me, 1, 0.5);
      yield* dive(me.home);
      yield* me.dance(3, 1.1, 7);
    }),
    // Toot, toot!
    parasaurolophus: solo(function* (c, me) {
      for (let i = 0; i < 3; i += 1) {
        yield* all(me.bend('head', [-20, 0, 0], 0.18), over(0.18, (t) => (me.part.squash = 0.12 * t)));
        me.pose('b');
        if (i) c.sound('parasaurolophus', 0.5, 0, 1 + i * 0.12);
        c.notes(me.at(1.05, -0.1), 3);
        yield* all(me.bend('head', [6, 0, 0], 0.2), over(0.32, (t) => (me.part.squash = 0.12 - 0.24 * t * (2 - t) + 0.12 * t)));
        me.pose('a');
        yield* wait(0.12);
      }
      me.pose('b');
      yield* during(lap(c, me, 'trot', 2.2, 1.1, 0.3), every(0.3, () => c.notes(me.at(1.05))));
    }),
  },
  {
    // The biggest goodnight there is.
    trex: act(['baby', 'stegosaurus'], function* (c, me) {
      const [baby, stegosaurus] = [c.who('baby'), c.who('stegosaurus')];
      yield* me.go(c.spot(-0.3, 0.6), { gait: 'stomp', speed: 1.4 });
      yield* all(roar(c, me, 1.7, 0.6), after(0.5, shaken(stegosaurus, baby)));
      c.throw('star', new Vector3(0, c.sky * 0.9, -0.6), { colours: ['#fff6cf', '#ffffff'], count: 16, way: new Vector3(0, -0.2, 0.2), stray: 2.4, size: 1.2, life: 2, gravity: -0.4 });
      // Then a much smaller one, for the baby.
      yield* me.go(above(baby.feet, 0, -baby.wide - me.wide * 0.4, 0.1), { gait: 'sneak', speed: 1 });
      yield* me.face(baby, 0.25);
      yield* me.bend('head', [34, 0, 0], 0.45);
      c.hearts(baby.at(1), 5);
      yield* baby.squish(0.12, 0.5);
      yield* me.bend('head', [0, 0, 0], 0.3);
      yield* me.goHome({ gait: 'sneak', speed: 1.2 });
    }),
    // Three times round, like a puppy, and down.
    baby: solo(function* (c, me) {
      yield* during(me.twirl(2, 1.4), me.dance(4, 1.4, 6));
      yield* over(0.4, (t) => (me.part.squash = -0.14 * t));
      yield* over(0.5, (t) => (me.part.squash = -0.14 + 0.24 * t));
      yield* during(over(2.6, (t) => (me.part.squash = 0.1 * (1 - t) + sin(t * PI * 4) * 0.045), curves.even), snoring(c, me));
    }),
    volcano: act(['trex', 'stegosaurus'], function* (c, me) {
      const others = [c.who('trex'), c.who('stegosaurus')];
      yield* during(all(me.shiver(1, 2), over(1, (t) => (me.part.squash = 0.14 * t))), every(0.1, () => c.rumble(0.25)));
      me.pose('b');
      yield* all(over(0.2, (t) => (me.part.squash = 0.14 - 0.28 * t)), after(0.1, over(0.6, (t) => (me.part.squash = -0.14 * (1 - t)))), eruption(c, me), during(wait(1.6), every(0.1, () => c.rumble(0.4))), after(0.2, shaken(...others)));
      me.pose('a');
      c.puff(me.at(1), { colours: ['#c5bccb', '#ffffff'], count: 5, size: 1.6, life: 1.5, way: new Vector3(0, 0.8, 0) });
      yield* me.squish(0.1);
    }),
    // Off to bed, tail and all.
    stegosaurus: solo(function* (c, me) {
      me.pose('b');
      yield* me.tour([c.spot(0.42, 0.94), c.spot(0.24, 0.98), c.spot(0.4, 0.78), me.home], { gait: 'waddle', speed: 1.3 });
      yield* me.front(0.3);
      yield* over(0.5, (t) => (me.part.squash = 0.2 * t));
      yield* during(over(2.4, (t) => (me.part.squash = 0.2 + sin(t * PI * 4) * 0.05), curves.even), snoring(c, me, 0.9, 0.3));
      yield* over(0.4, (t) => (me.part.squash = 0.2 * (1 - t)));
    }),
  },
];


