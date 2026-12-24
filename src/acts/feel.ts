import { Vector3 } from 'three';
import { above, act, after, all, always, call, curves, during, every, hug, lap, over, solo, wait, type Act, type Cast, type Player, type Script } from './kit';
import type { PageActs } from './index';

const { sin, PI, random } = Math;
const DEW = ['#8fe0ff', '#d8f6ff', '#5cc0f0'];

/** Water out of a trunk, up in the air and down on everybody. */
function* shower(c: Cast, me: Player, seconds = 1.8): Script {
  const tip = (): Vector3 => me.spotOf('trunk2', undefined);
  const up = (): Vector3 => above(me.at(1.25, 0.15), 0.1);
  yield* all(me.bend('trunk1', [-46, 0, 0], 0.35), me.bend('trunk2', [-40, 0, 0], 0.35), me.bend('head', [-14, 0, 0], 0.35));
  const jets = [-1, 0, 1].map((side) => ({ side, jet: c.water(tip(), up(), 0.055) }));
  const flowing = (): Script => always(() => {
    for (const { side, jet } of jets) c.point(jet, tip(), above(up(), side ? -0.25 : 0.3, side * 0.7, 0.3), side ? 0.75 : 0.3);
  });
  c.sound('spray', 0.6);
  yield* during(all(wait(seconds), me.shiver(seconds, 0.6)), flowing(), every(0.05, () => c.throw('drop', above(up(), 0.3, (random() - 0.5) * 1.5), { colours: DEW, count: 2, way: new Vector3(0, 0.4, 0.2), stray: 0.8, size: 1.1, life: 0.9 })));
  for (const { jet } of jets) jet.on = false;
  yield* during(all(me.bend('trunk1', [0, 0, 0], 0.4), me.bend('trunk2', [0, 0, 0], 0.4), me.bend('head', [0, 0, 0], 0.4)), flowing());
}

/** In through the nose... and out through the mouth. */
function* deepBreath(c: Cast, me: Player, onto?: () => Vector3): Script {
  yield* all(over(0.95, (t) => (me.part.squash = -0.08 * t)), me.swell(1.14, 0.95), me.bend('head', [-12, 0, 0], 0.95));
  yield* wait(0.2);
  const mouth = (): Vector3 => me.at(0.62, 0.35);
  const blow = every(0.05, () => {
    const from = mouth();
    const way = onto ? onto().sub(from).multiplyScalar(1.3) : new Vector3(sin(me.part.heading) * 1.4, 0.05, 1.2);
    c.puff(from, { colours: ['#ffffff', '#e8f4ff'], count: 1, size: 1, life: 0.95, way, stray: 0.2, gravity: 0 });
  });
  c.sound('breeze', 0.6);
  yield* during(all(over(1.2, (t) => (me.part.squash = -0.08 + 0.14 * t)), me.swell(0.96, 1.2), me.bend('head', [10, 0, 0], 0.6)), blow);
  yield* all(over(0.4, (t) => (me.part.squash = 0.06 * (1 - t))), me.swell(1, 0.4), me.bend('head', [0, 0, 0], 0.4));
}

/** Click! On it goes, and nothing is frightening any more. */
function* lightUp(c: Cast, lamp: Player, coat: Player, bunny: Player): Script {
  yield* lamp.squish(0.1, 0.25);
  lamp.keep('b');
  c.sound('click', 0.8);
  c.throw('star', lamp.at(0.8), { colours: ['#fff3b0', '#ffe04a', '#ffffff'], count: 16, way: new Vector3(0, 0.3, 0.3), stray: 2, size: 1, life: 0.9, gravity: -0.4 });
  yield* all(coat.squish(0.14, 0.5), after(0.12, () => coat.keep('b')));
  bunny.keep('b');
}

/** A blanket of a hug, for everybody at once. */
function* everybodyHugs(c: Cast): Script {
  const four = ['elephant', 'penguin', 'tiger', 'bunny'].map((id) => c.who(id));
  for (const each of four) c.memory.delete(`felt ${each.id}`);
  const middle = c.spot(0, 0.62);
  const places = [-0.78, -0.24, 0.3, 0.8];
  yield* all(...four.map((each, i) => each.go(above(middle, 0, places[i] ?? 0, i === 1 || i === 3 ? 0.18 : -0.1), { gait: 'waddle', speed: 1.4 })));
  yield* all(...four.map((each, i) => all(each.turn(i < 2 ? 30 : -30, 0.3), each.bend('armL', [-50, 0, 40], 0.3), each.bend('armR', [-50, 0, -40], 0.3))));
  c.hearts(above(middle, 1.7), 12);
  yield* during(all(...four.map((each) => each.dance(4, 2, 4))), every(0.25, () => c.hearts(above(middle, 1.5, (random() - 0.5) * 1.6), 2)));
  yield* all(...four.map((each) => all(each.bend('armL', [0, 0, 0], 0.3), each.bend('armR', [0, 0, 0], 0.3))));
  yield* all(...four.map((each) => each.goHome({ gait: 'waddle', speed: 1.5 })));
}

/** Every feeling gets its turn. After the last one, there is a hug. */
const feeling = (script: (c: Cast, me: Player) => Script): Act =>
  solo(function* (c, me) {
    c.memory.set(`felt ${me.id}`, 1);
    yield* script(c, me);
    const all_ = ['elephant', 'penguin', 'tiger', 'bunny'];
    if (!all_.every((id) => c.memory.has(`felt ${id}`))) return;
    c.sound('aww', 0.7);
    c.next('hug');
  });

/** A new ice cream, and somebody to share it with. */
function* comfort(c: Cast, teddy: Player, penguin: Player): Script {
  yield* penguin.squish(0.08, 0.5);
  const icecream = c.extra('ice-cream', penguin.tall * 0.42, teddy.at(0.4, 0.35, -0.2));
  const carried = (): Script => always(() => {
    icecream.put(teddy.at(0.32, 0.42));
    icecream.root.rotation.y = teddy.part.heading;
  });
  yield* icecream.appear(0.3);
  c.sound('sparkle', 0.5);
  const side = Math.sign(teddy.home.x - penguin.home.x) || 1;
  const near = above(penguin.home, 0, side * (penguin.wide + teddy.wide) * 0.42, 0.1);
  yield* during(teddy.go(near, { gait: 'waddle', speed: 1.3 }), carried());
  yield* during(all(teddy.turn(-side * 62, 0.3), penguin.turn(side * 50, 0.3)), carried());
  penguin.keep('b');
  // Here you are.
  const hand = penguin.at(0.42, 0.42);
  yield* all(icecream.slide(hand, 0.4), after(0.2, penguin.squish(0.12, 0.4)));
  c.hearts(penguin.at(1), 5);
  for (let i = 0; i < 2; i += 1) {
    yield* penguin.bend('head', [26, 0, 0], 0.16);
    c.sound('munch', 0.35, 0, 1.2);
    yield* penguin.bend('head', [0, 0, 0], 0.18);
  }
  yield* icecream.vanish(0.25);
  yield* hug(c, teddy, penguin);
  yield* all(teddy.goHome({ gait: 'waddle', speed: 1.4 }), penguin.dance(3, 1.2, 8));
}

export const feel: readonly PageActs[] = [
  {
    // Tra-la-la, and everybody gets wet.
    elephant: act(['butterfly'], function* (c, me) {
      const butterfly = c.who('butterfly');
      me.pose('b');
      yield* during(all(me.dance(6, 2.2, 10), all(me.swing('earL', [0, 40, 0], 6, 2.2), me.swing('earR', [0, -40, 0], 6, 2.2))), every(0.35, () => c.notes(me.at(1.05))));
      yield* all(shower(c, me), after(0.7, butterfly.jump({ high: 0.5, seconds: 0.8, spin: 1, quick: true })));
      yield* me.jump({ high: 0.35, seconds: 0.5 });
      c.thud(me.feet, 0.8);
    }),
    // On the head, on the head, and back again.
    ball: act(['elephant'], function* (c, me) {
      const elephant = c.who('elephant');
      const top = (): Vector3 => elephant.at(1.02, 0.12);
      me.still();
      elephant.pose('b');
      yield* me.jump({ to: top(), high: 0.8, seconds: 0.8 });
      for (const high of [0.7, 0.9, 0.55]) {
        c.sound('bounce', 0.7);
        yield* all(me.jump({ to: top(), high, seconds: 0.55 + high * 0.25, quick: true, spin: 1 }), after(0.02, elephant.squish(0.12, 0.4)));
      }
      yield* all(me.jump({ to: me.home, high: 0.9, seconds: 0.9, quick: true }), elephant.nod(1, 0.4));
      c.sound('bounce', 0.5);
      yield* me.jump({ high: 0.3, seconds: 0.4, quick: true });
      yield* me.jump({ high: 0.12, seconds: 0.25, quick: true });
    }),
    // It tickles!
    butterfly: act(['elephant'], function* (c, me) {
      const elephant = c.who('elephant');
      const nose = (): Vector3 => above(elephant.spotOf('trunk2'), 0.08, 0, 0.12);
      const { home } = me;
      me.pose('b');
      yield* me.fly([above(home, 0.3, 0.4, 0.5), above(nose(), 0.4, -0.4, 0.4), nose()], 1.8, { bank: 1 });
      const perched = (): Script => always(() => me.put(nose()));
      yield* during(all(me.front(0.2), elephant.swing('trunk1', [0, 14, 0], 2, 1.2)), perched());
      elephant.pose('b');
      yield* during(all(elephant.bend('trunk1', [-30, 0, 0], 0.4), elephant.lean(-6, 0, 0.4)), perched());
      c.puff(nose(), { count: 10, size: 1.3, life: 0.7, way: new Vector3(0.4, 0.7, 0.8), stray: 0.8 });
      c.sound('pop', 0.8);
      yield* all(elephant.bend('trunk1', [10, 0, 0], 0.1), elephant.lean(7, 0, 0.1), me.fly([above(nose(), 1, -0.3, 0.5), above(home, 0.5, 0.3, 0.2), home], 1.7, { bank: 2 }));
      yield* all(elephant.bend('trunk1', [0, 0, 0], 0.3), elephant.lean(0, 0, 0.3), me.front(0.3));
    }),
  },
  {
    penguin: act(['teddy'], (c, me) => comfort(c, c.who('teddy'), me)),
    teddy: act(['penguin'], (c, me) => comfort(c, me, c.who('penguin'))),
    // Even the cloud feels better after a good cry.
    cloud: act(['teddy'], function* (c, me) {
      const teddy = c.who('teddy');
      yield* me.fly([above(new Vector3(teddy.home.x, me.home.y, teddy.home.z), 0, 0, -0.15)], 1.2, { lead: 'none' });
      me.pose('b');
      me.hide('rain');
      const pour = every(0.035, () => c.throw('drop', above(me.at(0.12), 0, (random() - 0.5) * me.wide * 0.75, (random() - 0.5) * 0.3), { colours: DEW, count: 1, way: new Vector3(0, -1.4, 0), stray: 0.08, from: 0.02, size: 1.4, life: 0.75, gravity: -5 }));
      yield* during(all(me.shiver(2.2, 1), after(0.5, teddy.twirl(1, 0.8)), after(1.4, teddy.bounce(2, 0.25))), pour);
      me.pose('a');
      yield* all(teddy.shiver(0.7, 2.4), during(wait(0.7), every(0.1, () => c.throw('drop', teddy.at(0.6), { colours: DEW, count: 3, way: new Vector3(0, 0.8, 0), stray: 1.5, size: 0.9, life: 0.6 }))));
      yield* all(me.fly([me.home], 1.3, { lead: 'none' }), teddy.wave(0.6));
      // And there it is, a rainbow, one colour at a time.
      const colours = ['#e2342c', '#f48024', '#f7b500', '#4a9f40', '#347ad6', '#8c52be'];
      yield* over(1, (t) => colours.forEach((colour, i) => {
        const a = PI * (1 - t);
        const r = 1.35 - i * 0.09;
        c.throw('bead', new Vector3(0.1 + Math.cos(a) * r, 0.5 + sin(a) * r, -0.35), { colours: [colour], way: new Vector3(0, 0, 0), stray: 0.01, from: 0.01, size: 1.6, life: 2, gravity: 0 });
      }), curves.even);
      yield* wait(0.6);
    }),
  },
  {
    // In... and out. The windmill likes it, and so does the ball.
    tiger: act(['windmill', 'ball'], function* (c, me) {
      const [windmill, ball] = [c.who('windmill'), c.who('ball')];
      if (!c.count('calm')) {
        me.hide('gust');
        yield* all(me.shiver(1, 2.6), during(wait(1), every(0.07, () => c.puff(me.at(1, 0, (random() - 0.5) * 0.4), { colours: ['#ff8a6b', '#ffb199', '#ffffff'], count: 1, size: 1.1, life: 0.8, way: new Vector3(0, 1.4, 0), stray: 0.3 })), every(0.12, () => c.rumble(0.18))));
      }
      yield* me.turn(48, 0.3);
      me.keep('b');
      me.hide('gust');
      const sails = windmill.toy.limb('spinsails');
      const whirl = (): Script => always((dt) => (sails.turn.z -= dt * 9));
      for (let i = 0; i < 2; i += 1) {
        yield* all(deepBreath(c, me, () => windmill.at(0.65)), after(1.35, during(wait(1.1), whirl())), after(1.4, i ? ball.bounce(1, 0.2) : ball.squish(0.08, 0.5)));
      }
      yield* all(me.front(0.4), during(wait(0.6), whirl()));
      c.hearts(me.at(1), 4);
      yield* me.dance(3, 1.2, 7);
    }),
    // Whee! So fast that it nearly takes off.
    windmill: solo(function* (c, me) {
      me.pose('b');
      const sails = me.toy.limb('spinsails');
      yield* during(over(2.6, (t, dt) => {
        sails.turn.z -= dt * 24 * sin(t * PI);
        me.part.offset.y = Math.max(0, sin(t * PI)) ** 3 * 0.5;
        me.part.roll = sin(t * 60) * 0.03 * sin(t * PI);
      }, curves.even), every(0.08, () => c.puff(me.at(0.7), { count: 1, size: 0.8, life: 0.6, way: new Vector3((random() - 0.5) * 2.4, 0.2, 0.6), stray: 0.3, gravity: 0 })));
      yield* me.squish(0.16, 0.5);
    }),
    // It rolls up to the tiger. Boing, back again.
    ball: act(['tiger'], function* (c, me) {
      const tiger = c.who('tiger');
      const near = above(tiger.home, 0, -tiger.wide * 0.6 - me.wide * 0.35, 0.18);
      me.still();
      yield* me.tumble(near, { speed: 1.8 });
      yield* all(tiger.turn(-60, 0.2), tiger.lean(-6, 0, 0.2));
      c.sound('bounce', 0.8);
      yield* all(tiger.lean(10, 0, 0.1), tiger.swing('legR', [-50, 0, 0], 0.5, 0.3), me.jump({ to: me.home, high: 1.15, seconds: 0.95, quick: true, spin: 2 }));
      yield* all(tiger.lean(0, 0, 0.3), tiger.front(0.3), me.jump({ high: 0.35, seconds: 0.4, quick: true }));
      yield* me.jump({ high: 0.14, seconds: 0.26, quick: true });
    }),
  },
  {
    // Is there anybody there? Yes: a lamp.
    bunny: act(['lamp', 'coat'], function* (c, me) {
      const [lamp, coat] = [c.who('lamp'), c.who('coat')];
      if (lamp.actor.pose === 'a') {
        me.pose('a');
        yield* all(me.shiver(1, 2), coat.dance(2, 1, 5));
        yield* me.go(above(lamp.home, 0, -lamp.wide * 0.9, 0.2), { gait: 'sneak', speed: 1.3 });
        yield* me.face(lamp, 0.2);
        yield* me.bend('armL', [-90, 0, 0], 0.25);
        yield* lightUp(c, lamp, coat, me);
        yield* me.bend('armL', [0, 0, 0], 0.2);
      } else yield* me.go(above(coat.home, 0, -coat.wide * 0.6, 0.35), { gait: 'hop', speed: 1.9 });
      yield* me.face(coat, 0.3);
      yield* me.wave(0.4);
      yield* all(me.goHome({ gait: 'hop', speed: 2 }), coat.squish(0.08, 0.5));
      yield* me.cheer(2, 0.4);
    }),
    lamp: act(['coat', 'bunny'], function* (c, me) {
      const [coat, bunny] = [c.who('coat'), c.who('bunny')];
      yield* lightUp(c, me, coat, bunny);
      yield* all(me.dance(3, 1.4, 6), after(0.2, bunny.cheer(3, 0.4)), coat.dance(3, 1.4, 4));
      c.hearts(bunny.at(1), 4);
    }),
    // Boo! Oh. It is only a coat.
    coat: act(['bunny'], function* (c, me) {
      const bunny = c.who('bunny');
      if (!c.count('coat')) {
        me.pose('a');
        yield* all(me.swell(1.2, 0.4), me.lean(8, 0, 0.4), bunny.shiver(0.7, 2.6));
        yield* wait(0.2);
      }
      me.keep('b');
      c.sound('pop', 0.7);
      yield* all(me.swell(1, 0.3, curves.over), me.lean(0, 0, 0.3), me.twirl(2, 1.1), bunny.jump({ high: 0.5, seconds: 0.5 }));
      yield* all(me.dance(4, 1.5, 7), bunny.nod(2, 0.8));
    }),
  },
  {
    hug: { with: ['elephant', 'penguin', 'tiger', 'bunny'], script: (c) => everybodyHugs(c) },
    elephant: feeling(function* (c, me) {
      me.pose('b');
      yield* during(all(me.swing('earL', [0, 40, 0], 5, 1.6), me.swing('earR', [0, -40, 0], 5, 1.6), me.dance(4, 1.6, 9)), every(0.3, () => c.notes(me.at(1.05))));
      yield* shower(c, me, 1.2);
    }),
    // Down on her tummy, and wheee!
    penguin: feeling(function* (c, me) {
      yield* me.jump({ high: 0.3, seconds: 0.35 });
      yield* all(me.turn(85, 0.25), me.lean(82, 0, 0.3));
      const from = me.feet;
      const far = c.spot(0.45, 0.92);
      yield* during(over(1.1, (t) => me.put(new Vector3().lerpVectors(from, above(far, 0.12), t))), every(0.05, () => c.puff(me.at(0.05, -0.2), { count: 1, size: 0.8, life: 0.6, way: new Vector3(-0.4, 0.3, 0), stray: 0.2 })));
      yield* me.lean(0, 0, 0.3, curves.over);
      me.pose('b');
      yield* me.bounce(1, 0.35);
      yield* me.goHome({ gait: 'waddle', speed: 1.7 });
    }),
    tiger: feeling(function* (c, me) {
      me.hide('gust');
      yield* deepBreath(c, me);
      yield* me.jump({ high: 0.6, seconds: 0.6, spin: 1 });
      yield* call(me, 1, 0.5);
    }),
    bunny: feeling(function* (c, me) {
      yield* during(lap(c, me, 'hop', 2.4, -1.1, 0.4), every(0.4, () => c.stars(me.at(0.8), 2)));
      yield* me.jump({ high: 0.8, seconds: 0.75, flip: 1 });
    }),
  },
];


