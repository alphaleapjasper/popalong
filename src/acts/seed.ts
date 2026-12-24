import { Vector3 } from 'three';
import { above, act, after, all, always, burrow, curves, during, every, over, solo, wait, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI, random } = Math;
const SOIL = ['#8a5a3a', '#a9764c', '#6f4630'];
const DEW = ['#8fe0ff', '#d8f6ff', '#5cc0f0'];
const SUNSHINE = ['#ffe04a', '#fff3b0', '#ffc93c'];

const digging = (c: Cast, at: () => Vector3): Script => every(0.06, () => c.throw('bead', at(), { colours: SOIL, count: 2, way: new Vector3(0, 1.3, 0.1), stray: 0.8, size: 1.1, life: 0.6 }));

/** Stretch, squeeze, and up it goes. */
function* sprouting(c: Cast, me: Player, to = 1): Script {
  yield* over(0.35, (t) => (me.part.squash = 0.2 * t));
  me.keep('b');
  c.throw('star', me.at(0.7), { colours: ['#a6e070', '#fff6cf', '#7cc850'], count: 10, way: new Vector3(0, 1.4, 0.1), stray: 1, size: 1, life: 1 });
  yield* all(over(0.5, (t) => (me.part.squash = 0.2 * (1 - t)), curves.over), me.swell(to * 1.12, 0.55, curves.over));
  yield* me.swell(to, 0.35);
}

/** Rain out of one cloud, on to one place. */
const rain = (c: Cast, cloud: Player): Script =>
  every(0.035, () => {
    c.throw('drop', above(cloud.at(0.12), 0, (random() - 0.5) * cloud.wide * 0.75, (random() - 0.5) * 0.35), { colours: DEW, count: 1, way: new Vector3(0, -1.4, 0), stray: 0.08, from: 0.02, size: 1.4, life: 0.75, gravity: -5 });
  });

export const seed: readonly PageActs[] = [
  {
    // Five more minutes... Oh, all right then.
    seed: solo(function* (c, me) {
      const again = c.count('awake') > 0;
      if (!again) {
        me.pose('a');
        yield* during(me.squish(0.1, 0.9), after(0.1, () => c.zed(me.at(0.9, 0, 0.3))));
        yield* me.lean(0, -24, 0.35);
        yield* me.lean(0, 24, 0.5);
        yield* me.lean(0, 0, 0.3);
        yield* during(me.shiver(0.5, 2), digging(c, () => me.at(0.05)));
      }
      yield* sprouting(c, me);
      yield* me.wave(0.6);
      yield* me.bounce(2, 0.3);
      c.hearts(me.at(1), 3);
    }),
    // Underneath, round the back, and tickle, tickle.
    worm: act(['seed'], function* (c, me) {
      const sleeper = c.who('seed');
      yield* burrow(c, me, [above(sleeper.home, 0, sleeper.wide * 0.62, 0.15)], SOIL);
      yield* me.wave(0.1, 'head');
    }),
    mole: act(['seed'], function* (c, me) {
      const sleeper = c.who('seed');
      me.pose('b');
      yield* me.wave(0.4);
      yield* burrow(c, me, [above(sleeper.home, 0, -sleeper.wide * 0.85, 0.1), c.spot(0.2, 0.92)], SOIL);
    }),
  },
  {
    // It floats over to the seed, and down comes the rain.
    cloud: act(['seed'], function* (c, me) {
      const thirsty = c.who('seed');
      yield* me.fly([above(me.home, 0.12, (thirsty.home.x - me.home.x) * 0.5, 0.35), above(new Vector3(thirsty.home.x, me.home.y, thirsty.home.z), 0, 0, -0.1)], 1.5, { lead: 'none' });
      yield* over(0.3, (t) => (me.part.squash = 0.16 * t));
      me.pose('b');
      me.hide('rain');
      yield* during(
        all(me.shiver(2.6, 0.8), over(2.6, (t) => (me.part.squash = 0.16 * (1 - t))), after(0.5, (function* () {
          yield* thirsty.munch(3, -14, 0.3);
          yield* sprouting(c, thirsty, 1.16);
        })())),
        rain(c, me),
        every(0.09, () => c.throw('drop', thirsty.at(0.75), { colours: DEW, count: 2, way: new Vector3(0, 0.9, 0.1), stray: 0.8, size: 0.8, life: 0.45 })),
      );
      me.pose('a');
      yield* all(me.fly([above(me.home, 0.12, (thirsty.home.x - me.home.x) * 0.4, 0.2), me.home], 1.6, { lead: 'none' }), thirsty.swell(1, 0.8));
    }),
    // Glug, glug, glug. Down go the roots.
    seed: solo(function* (c, me) {
      for (let i = 0; i < 3; i += 1) {
        yield* over(0.24, (t) => (me.part.squash = -0.1 * sin(t * PI)), curves.even);
        c.bubbles(me.at(0.8), 2);
      }
      me.keep('b');
      const roots = me.toy.limb('roots');
      yield* during(all(me.shiver(1.2, 1), over(1.2, (t) => roots.size.set(1 + t * 0.12, 0.35 + 0.8 * t, 1 + t * 0.12), curves.over)), digging(c, () => me.at(0.1)));
      yield* over(0.4, (t) => roots.size.set(1.12 - 0.12 * t, 1.15 - 0.15 * t, 1.12 - 0.12 * t));
      c.hearts(me.at(1), 3);
      yield* me.bounce(2, 0.16);
    }),
    // Puddles are for jumping in.
    duck: solo(function* (c, me) {
      me.hide('splash');
      for (const [x, high] of [[-0.35, 0.4], [0.3, 0.55], [0, 0.8]] as const) {
        yield* me.jump({ to: above(me.home, 0, x, x ? 0.08 : 0), high, seconds: 0.5 + high * 0.25, quick: true });
        c.splash(me.feet, 0.7 + high);
        c.sound('fish', 0.35);
      }
      me.pose('b');
      yield* me.shiver(0.8, 2.4);
      yield* me.dance(3, 1);
    }),
  },
  {
    // Warm light, all the way down to the ground.
    sun: act(['sprout'], function* (c, me) {
      const sprout = c.who('sprout');
      me.pose('b');
      yield* me.swell(1.25, 0.8, curves.over);
      yield* during(all(me.dance(4, 2.4, 5), after(0.6, sprouting(c, sprout, 1.22))), every(0.045, () => {
        const from = above(me.at(0.35), 0, (random() - 0.5) * 0.6, 0.2);
        c.throw('bead', from, { colours: SUNSHINE, count: 1, way: above(sprout.at(0.8), 0, (random() - 0.5) * 0.7).sub(from).multiplyScalar(1.25), stray: 0.1, size: 1, life: 0.9, gravity: 0 });
      }));
      yield* all(me.swell(1, 0.6), sprout.swell(1, 1), sprout.dance(2, 1));
    }),
    // Pop! And again: pop!
    sprout: solo(function* (c, me) {
      me.still();
      const down = -me.tall * 0.95;
      yield* during(over(0.4, (t) => (me.part.offset.y = down * t), curves.in), digging(c, () => above(me.home, 0.05)));
      yield* during(wait(0.7), every(0.12, () => c.throw('bead', above(me.home, 0.05, (random() - 0.5) * 0.5), { colours: SOIL, count: 1, way: new Vector3(0, 0.6, 0), stray: 0.3, size: 0.9, life: 0.4 })));
      me.keep('b');
      c.sound('pop', 1);
      c.throw('bead', above(me.home, 0.1), { colours: SOIL, count: 18, way: new Vector3(0, 2.2, 0.1), stray: 1.3, size: 1.2, life: 0.9 });
      yield* all(over(0.5, (t) => (me.part.offset.y = down * (1 - t)), curves.over), me.swell(1.15, 0.5, curves.over));
      yield* all(me.dance(4, 1.4), me.swell(1, 0.6));
    }),
    bee: act(['sprout'], function* (c, me) {
      const sprout = c.who('sprout');
      me.pose('b');
      const { home } = me;
      const ring = Array.from({ length: 13 }, (_, i) => {
        const a = PI + (i / 12) * PI * 4;
        return new Vector3(sprout.home.x + cos(a) * 0.85, sprout.home.y + 0.55 + (i / 12) * 0.75, sprout.home.z + sin(a) * 0.45);
      });
      yield* during(all(me.fly([...ring, above(home, 0.3, 0.6), home], 4.4, { bank: 1.1 }), after(1, sprout.dance(5, 2.4, 6))), every(0.2, () => c.notes(me.at(1))));
      yield* me.front(0.3);
    }),
  },
  {
    // A drink for the plant, and look at it go!
    gardener: act(['plant'], function* (c, me) {
      const plant = c.who('plant');
      yield* me.go(above(plant.home, 0, -plant.wide * 0.4 - me.wide * 0.8, 0.28), { gait: 'step', speed: 1.3 });
      yield* me.turn(48, 0.3);
      me.pose('b');
      me.hide('pour');
      yield* wait(0.3);
      const rose = (): Vector3 => me.spotOf('can').lerp(above(plant.at(0.35), 0.1), 0.22);
      const base = (): Vector3 => above(plant.home, 0.12, -0.12, 0.2);
      const jet = c.water(rose(), base(), 0.05);
      const pouring = (): Script => always(() => c.point(jet, rose(), base(), 0.16));
      yield* during(all(wait(2.4), after(0.7, sprouting(c, plant, 1.3))), pouring(), after(0.3, every(0.06, () => c.throw('drop', base(), { colours: DEW, count: 1, way: new Vector3(0, 1, 0.1), stray: 0.6, size: 0.8, life: 0.4 }))));
      jet.on = false;
      yield* during(wait(0.35), pouring());
      me.pose('a');
      yield* all(me.cheer(2, 0.3), plant.dance(3, 1.2, 6));
      yield* all(me.goHome({ gait: 'step', speed: 1.5 }), plant.swell(1, 1));
    }),
    // A bit taller. And a bit taller. And a bit taller!
    plant: act(['snail'], function* (c, me) {
      const snail = c.who('snail');
      for (const [i, size] of [0.86, 1.08, 1.34].entries()) {
        yield* over(0.22, (t) => (me.part.squash = 0.15 * t));
        if (i === 1) me.keep('b');
        c.sound('pop', 0.5, 0, 0.8 + i * 0.25);
        yield* all(over(0.4, (t) => (me.part.squash = 0.15 * (1 - t)), curves.over), me.swell(size, 0.4, curves.over), snail.bend('head', [-10 - i * 9, 0, 0], 0.3));
        yield* wait(0.18);
      }
      yield* all(me.dance(4, 1.8, 7), during(wait(1.6), every(0.14, () => c.throw('leaf', me.at(0.7), { colours: ['#7cc850', '#a6e070', '#ffd23f'], count: 1, way: new Vector3(0, 0.6, 0.1), stray: 0.9, size: 1.1, life: 1.5, gravity: -0.8 }))));
      yield* all(me.swell(1, 0.9), snail.bend('head', [0, 0, 0], 0.5));
    }),
    // Who is taller? Hmm.
    snail: act(['plant'], function* (c, me) {
      const plant = c.who('plant');
      yield* me.go(above(plant.home, 0, plant.wide * 0.6 + me.wide * 0.4, 0.3), { gait: 'crawl', speed: 0.85 });
      yield* all(me.bend('head', [-28, 0, 0], 0.4), over(0.4, (t) => (me.part.squash = -0.18 * t)));
      c.sound('snail', 0.4);
      yield* all(plant.swell(1.14, 0.4, curves.over), plant.squish(-0.06, 0.4));
      yield* wait(0.3);
      yield* all(me.shakeHead(2, 0.8), over(0.5, (t) => (me.part.squash = -0.18 * (1 - t))));
      yield* all(me.bend('head', [0, 0, 0], 0.2), plant.swell(1, 0.5));
      yield* me.goHome({ gait: 'crawl', speed: 0.9 });
    }),
  },
  {
    // One big shake, and there are seeds for everybody.
    sunflower: act(['bird'], function* (c, me) {
      const bird = c.who('bird');
      me.pose('b');
      yield* during(me.dance(8, 2.4, 11), every(0.08, () => {
        c.throw('leaf', me.at(0.85), { colours: ['#ffd23f', '#ffe98a'], count: 1, way: new Vector3(0, 0.5, 0.3), stray: 0.9, size: 1.2, life: 1.8, gravity: -0.8 });
        c.throw('bead', me.at(0.82, 0.1), { colours: ['#4a3426', '#6b4a34', '#e9d9c0'], count: 1, way: new Vector3(0.3, 0.6, 0.6), stray: 0.8, size: 1, life: 1.6 });
      }), after(0.8, bird.munch(4, 46, 0.34)));
      yield* all(me.lean(14, 0, 0.5), me.bend('head', [18, 0, 0], 0.5));
      c.hearts(me.at(0.8, 0.3), 4);
      yield* all(me.lean(0, 0, 0.5, curves.over), me.bend('head', [0, 0, 0], 0.4));
    }),
    // Up in the air with them!
    gardener: solo(function* (c, me) {
      yield* over(0.35, (t) => (me.part.squash = 0.14 * t));
      me.pose('b');
      me.hide('spinseeds');
      yield* all(me.bend('armL', [0, 0, 60], 0.18), me.bend('armR', [0, 0, -60], 0.18), over(0.18, (t) => (me.part.squash = 0.14 - 0.26 * t)));
      c.throw('bead', me.at(1), { colours: ['#4a3426', '#6b4a34', '#e9d9c0'], count: 40, way: new Vector3(0.2, 3.4, 0.4), stray: 1.3, size: 1.3, life: 2 });
      yield* all(me.twirl(2, 1.5), over(0.4, (t) => (me.part.squash = -0.12 * (1 - t))));
      yield* all(me.bend('armL', [0, 0, 0], 0.3), me.bend('armR', [0, 0, 0], 0.3));
      yield* me.cheer(2, 0.3);
    }),
    // Straight to the middle of the flower.
    bee: act(['sunflower'], function* (c, me) {
      const flower = c.who('sunflower');
      const { home } = me;
      const middle = (): Vector3 => flower.at(0.72, 0.22);
      me.pose('b');
      yield* me.fly([above(home, 0.3, -0.5, 0.4), above(middle(), 0.35, 0.6, 0.35), middle()], 1.6, { bank: 1.2 });
      yield* during(all(me.shiver(1.2, 1.4), flower.squish(0.05, 0.6)), every(0.07, () => c.throw('bead', me.at(0.3), { colours: SUNSHINE, count: 2, way: new Vector3(0, 0.4, 0.3), stray: 0.7, size: 0.7, life: 0.9, gravity: -1 })));
      c.sound('munch', 0.3, 0, 1.5);
      yield* me.fly([above(middle(), 0.5, -0.8, 0.4), above(home, 0.6, -0.4, 0.2), home], 2, { bank: 1.4 });
      yield* me.front(0.3);
    }),
    // Peck, peck, and up on top for a song.
    bird: act(['sunflower'], function* (c, me) {
      const flower = c.who('sunflower');
      yield* me.munch(3, 50, 0.28);
      me.pose('b');
      const top = (): Vector3 => flower.at(0.97, 0.06);
      yield* me.fly([above(me.home, 0.8, 0.2, 0.2), above(top(), 0.35, 0.5, 0.2), top()], 1.4, { bank: 1 });
      const perched = (): Script => always(() => me.put(top()));
      yield* during(all(flower.dance(4, 2, 4), me.front(0.2), me.swing('head', [-18, 0, 0], 4, 2)), perched(), every(0.3, () => c.notes(me.at(1))));
      yield* me.fly([above(top(), 0.2, 0.7, 0.4), me.home], 1.2, { bank: 1 });
      yield* me.front(0.3);
    }),
  },
];
