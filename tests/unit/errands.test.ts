import { describe, expect, it } from 'vitest';
import { Errands } from '../../src/core/errands';

/** A job that finishes when told to. */
function job(log: string[], name: string) {
  let finish = (): void => undefined;
  const run = (): Promise<void> => {
    log.push(name);
    return new Promise((resolve) => (finish = resolve));
  };
  return { run, finish: () => finish() };
}
const tick = (): Promise<void> => new Promise((resolve) => setTimeout(resolve));

describe('errands', () => {
  it('runs only a few at a time, most wanted first', async () => {
    const log: string[] = [];
    const [far, near, middle] = [job(log, 'far'), job(log, 'near'), job(log, 'middle')];
    const errands = new Errands(2);
    errands.add([
      { run: far.run, rank: () => 9 },
      { run: near.run, rank: () => 1 },
      { run: middle.run, rank: () => 5 },
    ]);
    expect(log).toEqual(['near', 'middle']);
    near.finish();
    await tick();
    expect(log).toEqual(['near', 'middle', 'far']);
  });

  it('asks again how much each one is wanted, because the reader keeps scrolling', async () => {
    const log: string[] = [];
    let scroll = 0;
    const first = job(log, 'first');
    const errands = new Errands(1);
    errands.add([
      { run: first.run, rank: () => 0 },
      { run: job(log, 'top').run, rank: () => Math.abs(scroll - 1) },
      { run: job(log, 'bottom').run, rank: () => Math.abs(scroll - 10) },
    ]);
    scroll = 10;
    first.finish();
    await tick();
    expect(log).toEqual(['first', 'bottom']);
  });

  it('leaves alone what nobody wants yet, until it is told to look again', () => {
    const log: string[] = [];
    let wanted = Infinity;
    const errands = new Errands(2);
    errands.add([{ run: job(log, 'later').run, rank: () => wanted }]);
    expect(log).toEqual([]);
    wanted = 1;
    errands.nudge();
    expect(log).toEqual(['later']);
  });

  it('starts nothing while something more important is going on', async () => {
    const log: string[] = [];
    const running = job(log, 'running');
    const errands = new Errands(1);
    errands.add([{ run: running.run, rank: () => 0 }, { run: job(log, 'next').run, rank: () => 1 }]);
    errands.pause();
    running.finish();
    await tick();
    expect(log).toEqual(['running']);
    errands.resume();
    expect(log).toEqual(['running', 'next']);
  });

  it('is busy until everything wanted has been done', async () => {
    const log: string[] = [];
    const running = job(log, 'running');
    const next = job(log, 'next');
    const errands = new Errands(1);
    expect(errands.busy).toBe(false);
    errands.add([
      { run: running.run, rank: () => 0 },
      { run: next.run, rank: () => 1 },
      { run: job(log, 'unwanted').run, rank: () => Infinity },
    ]);
    errands.pause();
    running.finish();
    await tick();
    expect(errands.busy).toBe(true);
    errands.resume();
    next.finish();
    await tick();
    expect(errands.busy).toBe(false);
  });

  it('carries on after one fails', async () => {
    const log: string[] = [];
    const errands = new Errands(1);
    errands.add([
      { run: () => Promise.reject(new Error('no connection')), rank: () => 0 },
      { run: job(log, 'next').run, rank: () => 1 },
    ]);
    await tick();
    expect(log).toEqual(['next']);
  });

  it('forgets what is waiting when plans change', async () => {
    const log: string[] = [];
    const running = job(log, 'running');
    const errands = new Errands(1);
    errands.add([{ run: running.run, rank: () => 0 }, { run: job(log, 'old').run, rank: () => 1 }]);
    errands.clear();
    running.finish();
    await tick();
    expect(log).toEqual(['running']);
  });
});
