/**
 * A scene is written as a script: a list of things that happen one after another. Each `yield` waits for the next frame
 * and gives back how long it took.
 */
export type Script = Generator<void, void, number>;

/** Turns even time into livelier time. All of them start at 0 and end at 1. */
export const curves = {
  even: (t: number): number => t,
  smooth: (t: number): number => t * t * (3 - 2 * t),
  in: (t: number): number => t * t,
  out: (t: number): number => 1 - (1 - t) * (1 - t),
  /** Goes a little too far, then comes back. */
  over: (t: number): number => 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2,
  /** Drops, and bounces twice. */
  bounce: (t: number): number => {
    if (t < 1 / 2.75) return 7.5625 * t * t;
    if (t < 2 / 2.75) return 7.5625 * (t - 1.5 / 2.75) ** 2 + 0.75;
    if (t < 2.5 / 2.75) return 7.5625 * (t - 2.25 / 2.75) ** 2 + 0.9375;
    return 7.5625 * (t - 2.625 / 2.75) ** 2 + 0.984375;
  },
} as const;
export type Curve = (t: number) => number;

/** Waits. */
export function* wait(seconds: number): Script {
  for (let t = 0; t < seconds; ) t += yield;
}

/** Calls `draw` every frame with how far along it is, from 0 to 1. The last call is always exactly 1. */
export function* over(seconds: number, draw: (t: number, dt: number) => void, curve: Curve = curves.smooth): Script {
  for (let t = 0; t < seconds; ) {
    const dt: number = yield;
    t += dt;
    draw(curve(Math.min(1, t / seconds)), dt);
  }
}

/** Runs scripts side by side until every one of them is done. */
export function* all(...scripts: readonly Script[]): Script {
  let live = [...scripts];
  for (let dt = 0; ; dt = yield) {
    live = live.filter((script) => !script.next(dt).done);
    if (!live.length) return;
  }
}

/** Runs `main` to its end, with the others alongside it. They stop when it does. */
export function* during(main: Script, ...others: readonly Script[]): Script {
  let live = [...others];
  for (let dt = 0; ; dt = yield) {
    const done = main.next(dt).done;
    if (!done) live = live.filter((script) => !script.next(dt).done);
    if (done) {
      for (const script of live) script.return();
      return;
    }
  }
}

/** Runs a script after a pause. */
export function* after(seconds: number, script: Script | (() => void)): Script {
  yield* wait(seconds);
  if (typeof script === 'function') script();
  else yield* script;
}

/** Does something again and again, a set number of times. `run` is told which time it is. */
export function* times(count: number, run: (i: number) => Script): Script {
  for (let i = 0; i < count; i += 1) yield* run(i);
}

/** Does something every single frame until it is stopped. Made for `during`. */
export function* always(run: (dt: number) => void): Script {
  for (let dt = 0; ; dt = yield) run(dt);
}

/** Does something at a steady beat until it is stopped. Made for `during`. */
export function* every(seconds: number, run: (i: number) => void): Script {
  for (let i = 0; ; i += 1) {
    run(i);
    yield* wait(seconds);
  }
}
