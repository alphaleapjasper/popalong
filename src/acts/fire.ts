import { Vector3 } from 'three';
import { above, act, after, all, always, call, curves, during, every, over, shakeDry, solo, wait, within, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, cos, PI, random } = Math;
const STEAM = ['#ffffff', '#eef4fa', '#dfe9f2'];
const FLAMES = ['#ff7a2a', '#ffb02e', '#ffe05a'];

/** Where the water leaves the hose of the firefighter, and of the hose that has a mind of its own. */
const nozzle = (me: Player): Vector3 => me.spotOf('hose', [0.43, 0.585, 0.27]);
const spout = (me: Player): Vector3 => me.spotOf('arm1', [0.55, 0.92, 0.07]);

/** Water raining down where a jet lands. */
const wet = (c: Cast, at: () => Vector3): Script =>
  every(0.05, () => {
    c.throw('drop', at(), { colours: ['#8fe0ff', '#d8f6ff', '#5cc0f0'], count: 2, way: new Vector3(0, 1.3, 0.2), stray: 0.9, size: 1, life: 0.55 });
    if (random() < 0.4) c.puff(at(), { colours: ['#ffffff', '#dff4ff'], count: 1, size: 0.9, life: 0.4, way: new Vector3(0, 0.4, 0.1), stray: 0.5 });
  });

/** Aims water at the flame until there is nothing left of it but steam. */
function* putOut(c: Cast, flame: Player, from: () => Vector3, seconds = 2.6, wide = 0.11): Script {
  const at = (): Vector3 => flame.at(0.3, 0.08);
  const jet = c.water(from(), at(), wide);
  c.sound('spray', 0.8);
  const flowing = (): Script => always(() => c.point(jet, from(), at(), 0.26));
  yield* during(
    all(
      wait(seconds),
      after(0.45, during(
        over(seconds - 0.5, (t) => {
          flame.part.size = 1 - 0.62 * t;
          flame.part.roll = sin(t * 26) * 0.1 * (1 - t);
        }, curves.even),
        wet(c, at),
        every(0.13, () => c.puff(flame.at(0.7, -0.25), { colours: STEAM, count: 1, size: 1.7, life: 1.2, way: new Vector3(0.1, 1.2, -0.2), stray: 0.35, from: 0.12 })),
      )),
    ),
    flowing(),
  );
  c.sound('sizzle', 0.9);
  flame.keep('b');
  c.puff(flame.at(0.4), { colours: STEAM, count: 14, size: 2.6, life: 1.6, way: new Vector3(0, 1.3, 0.1), stray: 0.9, from: 0.2 });
  jet.on = false;
  yield* all(during(wait(0.4), flowing()), flame.swell(1, 0.5, curves.over));
}

/** Lights it again, for whoever wants to see that once more. */
function* rekindle(c: Cast, flame: Player): Script {
  if (flame.actor.pose === 'a') return;
  flame.keep('a');
  flame.part.size = 0.2;
  c.throw('star', flame.at(0.4), { colours: FLAMES, count: 10, way: new Vector3(0, 1.6, 0), stray: 0.9 });
  yield* flame.swell(1.1, 0.5, curves.over);
}

/** The whole rescue: the ladder goes up, somebody climbs it, and the kitten comes down in their arms. */
function* rescue(c: Cast): Script {
  const [truck, climber, kitten] = [c.who('ladder'), c.who('climber'), c.who('kitten')];
  const size = truck.actor.fit.scale;
  const perch = kitten.home;
  climber.hide('ladder');

  // "Help!" The truck does not wait until it has finished crying, and backs up to the tree.
  const parking = c.spot(-0.1, 0.4);
  yield* all(
    kitten.shiver(0.9, 1.4),
    climber.face(kitten, 0.4),
    after(0.2, climber.wave(0.4)),
    after(0.45, () => c.sound('fire-engine', 0.5)),
    after(0.45, truck.go(parking, { gait: 'roll', speed: 1.8 })),
  );
  yield* truck.turn(-78, 0.35);

  // Up goes the ladder, and out.
  const foot = truck.spotOf('arm1');
  const rest = above(perch, 0.1, kitten.wide * 0.3, 0.2);
  const ladder = truck.aim('arm1', rest, [0, 0.15, 0.99]);
  const longer = Math.max(0, foot.distanceTo(rest) / size - 0.78);
  c.sound('ladder', 0.8);
  const running = climber.go(above(foot, 0, 0.35, 0.5).setY(climber.home.y), { gait: 'trot', speed: 2 });
  yield* all(over(1.1, (t) => (ladder.weight = t)), after(0.7, truck.slide('reach', [0, longer * 0.15, longer * 0.99], 1.3)), running);
  c.rumble(0.15);

  // Up goes the climber.
  yield* climber.jump({ to: above(foot, 0.02, 0, 0.1), high: 0.5, seconds: 0.45 });
  yield* climber.face(kitten, 0.2);
  const [low, high] = [climber.feet, above(rest, -0.05, 0.32, 0.12)];
  climber.pose('b');
  yield* during(climber.climb(high, 2.3, 8, 0.42), every(0.29, () => c.beat('steps', 0.25)));

  // The kitten hops into those arms, and holds on tight.
  yield* climber.bend('armL', [-75, 0, 10], 0.25);
  kitten.still();
  kitten.pose('b');
  c.sound('cat', 0.6);
  const arms = (): Vector3 => climber.at(0.3, 0.3);
  const from = kitten.feet;
  yield* over(0.55, (t) => {
    kitten.put(new Vector3().lerpVectors(from, arms(), t));
    kitten.part.offset.y += sin(t * PI) * 0.28;
    kitten.part.size = 1 - 0.32 * t;
  });
  kitten.pose('a');
  const held = (): Script => always(() => {
    kitten.put(arms());
    kitten.part.heading = climber.part.heading + 0.9;
  });

  // Slowly, slowly down.
  yield* during(climber.climb(low, 2.7, 9, 0.3), held(), every(0.33, () => c.beat('steps', 0.22)));
  const lawn = c.spot(-0.3, 0.86);
  yield* during(climber.jump({ to: above(lawn, 0, 0.3), high: 0.45, seconds: 0.55 }), held());
  yield* during(climber.turn(10, 0.3), held());

  // Safe and sound.
  const put = above(lawn, 0, -climber.wide * 0.75 + 0.3, 0.2);
  const start = kitten.feet;
  yield* over(0.6, (t) => {
    kitten.put(new Vector3().lerpVectors(start, put, t));
    kitten.part.size = 0.68 + 0.32 * t;
    kitten.part.heading = 0.4 * (1 - t);
  });
  c.sound('aww', 0.6);
  c.sound('purr', 0.9, 0.7);
  kitten.pose('b');
  c.hearts(kitten.at(1), 7);
  yield* all(
    during(all(kitten.dance(4, 1.5, 7), climber.cheer(3, 0.3), truck.bounce(2, 0.14)), every(0.4, () => c.hearts(kitten.at(1), 2))),
    over(1.4, (t) => (ladder.weight = 1 - t)),
    truck.slide('reach', [0, 0, 0], 1),
  );

  // And then, of course, it goes straight back up.
  yield* all(
    (function* () {
      yield* kitten.go(above(c.spot(-0.56, 0.3), 0), { gait: 'gallop', speed: 2.6 });
      yield* kitten.jump({ to: perch, high: 0.5, seconds: 0.6 });
      yield* kitten.front(0.2);
    })(),
    truck.goHome({ gait: 'roll', speed: 1.8 }),
    after(0.3, climber.goHome({ gait: 'trot', speed: 1.9 })),
  );
}

export const fire: readonly PageActs[] = [
  {
    // Up the pole in a flash, and down again with a whoosh.
    pole: solo(function* (c, me) {
      me.still();
      const up = above(me.home, c.sky * 0.5);
      yield* over(0.75, (t) => {
        me.put(new Vector3().lerpVectors(me.home, up, t));
        me.part.roll = sin(t * PI * 6) * 0.12;
      });
      yield* wait(0.15);
      c.sound('slide', 0.5);
      const floor = above(me.home, -me.actor.lift);
      yield* during(over(1.1, (t) => {
        me.put(new Vector3().lerpVectors(up, floor, t));
        me.part.squash = -0.1 * sin(t * PI);
        me.part.pitch = -0.12 * sin(t * PI);
      }, curves.in), every(0.08, () => c.throw('star', me.at(1), { colours: ['#ffe05a', '#fff3b0'], way: new Vector3(0, 0.4, 0.1), stray: 0.2, size: 0.8, life: 0.5 })));
      c.thud(me.feet, 0.6);
      me.pose('b');
      yield* me.squish(0.3, 0.5);
      const boots = c.spot(0.1, 0.74);
      me.part.walks = true;
      yield* me.go(boots, { gait: 'trot', speed: 2.4 });
      yield* me.front(0.2);
      c.sound('boots', 0.5);
      yield* me.cheer(2, 0.4);
      yield* me.go(floor, { gait: 'trot', speed: 2.2 });
      me.pose('a');
      yield* over(0.4, (t) => me.put(new Vector3().lerpVectors(floor, me.home, t)));
    }),
    // The bell wakes everybody up.
    bell: act(['pole', 'boots'], function* (c, me) {
      me.pose('b');
      const [pole, boots] = [c.who('pole'), c.who('boots')];
      pole.pose('b');
      const rings = over(2, (t) => {
        const near = Math.min(1, (1 - t) * 4);
        me.part.roll = sin(t * 90) * 0.13 * near;
        me.part.squash = sin(t * 60) * 0.05 * near;
      }, curves.even);
      yield* during(rings, every(0.16, () => {
        c.throw('star', me.at(0.5), { colours: ['#ffe05a', '#ff8a5c', '#ffffff'], count: 2, way: new Vector3(0, 0.3, 0.3), stray: 2, size: 0.9, life: 0.5, gravity: -1 });
        c.rumble(0.12);
      }), pole.bounce(4, 0.2, 0.36), after(0.15, boots.bounce(4, 0.24, 0.36)));
    }),
    // Nobody is in them, and still they walk about.
    boots: solo(function* (c, me) {
      me.pose('b');
      const [left, right] = [me.toy.limb('legL'), me.toy.limb('legR')];
      const steps = (t: number, near: number): void => {
        left.shift.y = Math.max(0, sin(t)) * 0.16 * near;
        right.shift.y = Math.max(0, -sin(t)) * 0.16 * near;
        left.turn.x = -Math.max(0, cos(t)) * 0.3 * near;
        right.turn.x = -Math.max(0, -cos(t)) * 0.3 * near;
      };
      yield* during(me.tour([c.spot(0.62, 0.8), c.spot(0.4, 0.98), c.spot(0.12, 0.82), me.home], { gait: 'glide', speed: 1.35 }, (t) => steps(t * 34, Math.min(1, (1 - t) * 8))), every(0.32, () => c.beat('steps', 0.4)));
      yield* me.front(0.2);
      // Hats off!
      yield* all(me.jump({ high: 0.35, seconds: 0.5 }), over(0.7, (t) => {
        const hat = me.toy.limb('head');
        hat.shift.y = sin(t * PI) * 0.55;
        hat.turn.y = t * PI * 4;
      }, curves.even));
      c.stars(me.at(1), 6);
      yield* me.squish(0.16, 0.4);
    }),
  },
  {
    // Out it goes, once round the town, with the dog running behind.
    engine: act(['dog'], function* (c, me) {
      const dog = c.who('dog');
      me.pose('b');
      yield* me.bounce(1, 0.12);
      const trip = [c.spot(0.5, 0.62), c.spot(0.5, 0.16), c.spot(0, 0.04), c.spot(-0.5, 0.2), c.spot(-0.4, 0.62), me.home];
      const chase = [c.spot(-0.1, 0.86), c.spot(0.5, 0.86), c.spot(0.66, 0.4), c.spot(0.1, 0.26), c.spot(-0.5, 0.42), dog.home];
      yield* all(
        during(me.tour(trip, { gait: 'roll', speed: 2.7 }), every(0.09, () => c.puff(me.at(0.12, -0.8), { colours: ['#ffffff', '#ece8f0'], count: 1, size: 1.1, life: 0.7, way: new Vector3(0, 0.35, 0), stray: 0.25 }))),
        after(0.5, dog.tour(chase, { gait: 'gallop', speed: 2.9 })),
      );
      yield* all(me.front(0.3), dog.front(0.2));
      c.sound('dog', 0.6);
      yield* dog.bounce(2, 0.35);
    }),
    // Everybody has to make way.
    siren: act(['engine'], function* (c, me) {
      const engine = c.who('engine');
      me.pose('b');
      engine.pose('b');
      yield* me.swell(1.35, 0.3, curves.over);
      yield* during(all(me.twirl(3, 2.1), engine.bounce(5, 0.16, 0.36)), every(0.12, () => c.throw('star', me.at(0.6), { colours: ['#ff5d5d', '#5db8ff', '#ffffff'], count: 2, way: new Vector3(0, 0.2, 0.4), stray: 2.2, size: 0.9, life: 0.6, gravity: -1 })));
      yield* me.swell(1, 0.35, curves.over);
    }),
    // The best seat is on the roof.
    dog: act(['engine'], function* (c, me) {
      const engine = c.who('engine');
      me.pose('b');
      yield* me.go(above(engine.feet, 0, -engine.wide * 0.35, 0.62).setY(me.home.y), { gait: 'gallop', speed: 2.8 });
      yield* me.jump({ to: engine.at(0.62, -0.1), high: 0.7, seconds: 0.6 });
      engine.pose('b');
      yield* me.front(0.2);
      const ride = (): Script => always(() => me.put(engine.at(0.62, -0.1)));
      c.sound('fire-engine', 0.4);
      yield* during(engine.bounce(4, 0.13, 0.4), ride(), every(0.5, () => c.notes(me.at(1.1))));
      yield* call(me, 2);
      yield* me.jump({ to: above(me.home, 0), high: 0.8, seconds: 0.75, flip: 1 });
      c.hearts(me.at(1), 4);
      yield* me.squish(0.15);
    }),
  },
  {
    // The pump thumps, the hose fills up, and the puppy gets a shower.
    tank: act(['hose', 'dog'], function* (c, me) {
      const [hose, dog] = [c.who('hose'), c.who('dog')];
      hose.hide('jet');
      me.hide('jet');
      me.pose('b');
      yield* over(1.1, (t) => {
        me.part.squash = Math.max(0, sin(t * PI * 8)) * 0.08;
        me.part.roll = sin(t * PI * 8) * 0.02;
      }, curves.even);
      hose.pose('b');
      yield* all(hose.swell(1.18, 0.35, curves.over), hose.lean(0, 12, 0.35));
      const over_ = (): Vector3 => dog.at(0.9);
      const jet = c.water(spout(hose), over_(), 0.09);
      c.sound('spray', 0.8);
      const flowing = (): Script => always(() => c.point(jet, spout(hose), over_(), 0.24));
      yield* during(all(hose.shiver(2.8, 1), over(2.8, (t) => (me.part.squash = Math.max(0, sin(t * PI * 18)) * 0.05), curves.even), after(0.6, dog.dance(6, 2.1, 9))), flowing(), after(0.6, wet(c, over_)));
      jet.on = false;
      yield* during(all(hose.swell(1, 0.5), hose.lean(0, 0, 0.4)), flowing());
      yield* shakeDry(c, dog);
      c.sound('dog', 0.6);
      yield* dog.bounce(2, 0.3);
    }),
    // A hose with nobody to hold it.
    hose: solo(function* (c, me) {
      me.hide('jet');
      me.pose('b');
      yield* me.swell(1.12, 0.25, curves.over);
      const jet = c.water(spout(me), me.at(1, 1), 0.08);
      const end = new Vector3();
      const sway = (): Script => always(() => {
        end.set(me.feet.x + sin(me.part.roll * 7) * -c.wide * 0.62 - 0.5, 0.25, me.feet.z - 0.35 + cos(me.part.roll * 9) * 0.4);
        c.point(jet, spout(me), within(c, end), 0.4);
      });
      yield* during(over(3, (t) => {
        const near = Math.min(1, t * 5, (1 - t) * 5);
        me.part.roll = sin(t * PI * 6) * 0.3 * near;
        me.part.offset.y = Math.abs(sin(t * PI * 9)) * 0.12 * near;
        me.part.heading = sin(t * PI * 5) * 0.4 * near;
      }, curves.even), sway(), after(0.4, wet(c, () => end)));
      jet.on = false;
      yield* during(all(me.swell(1, 0.4), me.squish(0.2, 0.6)), sway());
      yield* me.shiver(0.5, 1);
      c.throw('drop', spout(me), { colours: ['#8fe0ff'], count: 3, way: new Vector3(0.2, 0.2, 0), stray: 0.2 });
      yield* wait(0.3);
    }),
    // Up and up, on top of a fountain.
    dog: act(['hose'], function* (c, me) {
      const hose = c.who('hose');
      hose.hide('jet');
      yield* me.go(above(c.spot(0.2, 0.84), 0), { gait: 'gallop', speed: 2.6 });
      yield* call(me, 1);
      hose.pose('b');
      const jet = c.water(spout(hose), me.at(0.02), 0.1);
      c.sound('spray', 0.7);
      const floor = me.feet;
      const flowing = (): Script => always(() => c.point(jet, spout(hose), me.at(0.04), 0.1));
      me.pose('b');
      me.still();
      yield* during(over(3, (t) => {
        const high = Math.min(1, t * 4, (1 - t) * 4);
        me.put(above(floor, high * (1 + sin(t * PI * 7) * 0.14)));
        me.part.heading = t * PI * 4;
        me.part.roll = sin(t * PI * 8) * 0.12;
      }), flowing(), wet(c, () => me.at(0.04)));
      jet.on = false;
      me.part.roll = 0;
      yield* during(me.squish(0.25, 0.4), flowing());
      yield* shakeDry(c, me);
      yield* me.goHome({ gait: 'trot', speed: 2 });
    }),
  },
  {
    ladder: act(['climber', 'kitten'], (c) => rescue(c)),
    climber: act(['ladder', 'kitten'], (c) => rescue(c)),
    kitten: act(['ladder', 'climber'], (c) => rescue(c)),
  },
  {
    // Aim, and hold on tight!
    firefighter: act(['flame', 'dog'], function* (c, me) {
      const [flame, dog] = [c.who('flame'), c.who('dog')];
      me.hide('spray');
      yield* rekindle(c, flame);
      yield* all(me.turn(24, 0.3), me.go(above(me.home, 0, -0.12, 0.1), { faces: false }));
      me.pose('b');
      yield* during(putOut(c, flame, () => nozzle(me), 3), me.shiver(3, 0.7), dog.bounce(6, 0.18, 0.4));
      me.pose('a');
      yield* all(me.cheer(3, 0.35), dog.bounce(3, 0.35), after(0.2, () => c.stars(me.at(1), 8)));
      yield* me.goHome();
    }),
    // It jumps about and thinks it is very big, until the water comes.
    flame: act(['firefighter'], function* (c, me) {
      const firefighter = c.who('firefighter');
      firefighter.hide('spray');
      yield* rekindle(c, me);
      yield* during(all(me.swell(1.45, 0.4, curves.over), me.shiver(0.8, 1.6)), every(0.07, () => c.throw('star', me.at(0.7), { colours: FLAMES, count: 2, way: new Vector3(0, 1.4, 0), stray: 0.6, size: 0.8, life: 0.6, gravity: 0.6 })));
      yield* me.jump({ to: above(me.home, 0, 0.3, 0.1), high: 0.4, seconds: 0.4 });
      yield* me.jump({ to: above(me.home, 0, -0.15, 0), high: 0.4, seconds: 0.4, quick: true });
      firefighter.pose('b');
      yield* firefighter.turn(22, 0.25);
      yield* putOut(c, me, () => nozzle(firefighter), 2.4);
      firefighter.pose('a');
      yield* all(firefighter.cheer(2, 0.3), firefighter.front(0.3));
    }),
    // Brave from far away. Not quite so brave from close by.
    dog: act(['flame'], function* (c, me) {
      const flame = c.who('flame');
      const alight = flame.actor.pose === 'a';
      yield* me.go(above(flame.feet, 0, -flame.wide * 0.9, 0.25), { gait: 'trot', speed: 2.2 });
      yield* me.face(flame, 0.2);
      if (alight) {
        yield* call(me, 2);
        c.sound('sizzle', 0.4);
        yield* all(flame.swell(1.35, 0.2, curves.over), after(0.1, me.jump({ to: above(me.feet, 0, -0.55, 0.1), high: 0.7, seconds: 0.5 })));
        yield* all(flame.swell(1, 0.4), me.shiver(0.7, 1.6));
      } else {
        yield* me.munch(3, 26, 0.3);
        c.puff(me.at(0.9, 0.3), { colours: STEAM, count: 3 });
        yield* me.lean(-14, 0, 0.12);
        c.sound('pop', 0.6);
        yield* all(me.jump({ high: 0.25, seconds: 0.3 }), me.lean(0, 0, 0.3));
      }
      yield* me.goHome({ gait: 'gallop', speed: 2.8 });
      me.pose('b');
      yield* me.squish(0.12);
    }),
    // The big engine helps from the roof.
    engine: act(['flame'], function* (c, me) {
      const flame = c.who('flame');
      yield* rekindle(c, flame);
      me.pose('b');
      yield* me.go(c.spot(0.52, 0.46), { gait: 'roll', speed: 1.4, faces: false });
      yield* me.turn(-40, 0.4);
      yield* putOut(c, flame, () => me.spotOf('ladder', [0, 0.8, 0.45]), 2.2, 0.13);
      yield* me.bounce(2, 0.15);
      yield* me.goHome({ gait: 'roll', speed: 1.4, faces: false });
    }),
  },
];
