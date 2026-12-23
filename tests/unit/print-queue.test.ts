import { describe, expect, it } from 'vitest';
import { PrintQueue } from '../../src/core/print-queue';

function press() {
  const printed: string[] = [];
  let frames: (() => void)[] = [];
  let working = true;
  const queue = new PrintQueue<string>({
    print: (item) => {
      if (item === 'torn') throw new Error('torn');
      printed.push(item);
    },
    nextFrame: (run) => frames.push(run),
    working: () => working,
  });
  const frame = (): void => {
    const due = frames;
    frames = [];
    for (const run of due) run();
  };
  return { queue, printed, frame, breakDown: (broken: boolean) => (working = !broken) };
}

describe('handing pictures to the graphics chip', () => {
  it('does it straight away while there is nothing on screen to hold up', async () => {
    const { queue, printed } = press();
    await Promise.all([queue.add('a'), queue.add('b')]);
    expect(printed).toEqual(['a', 'b']);
  });

  it('does one in each frame once things are moving', async () => {
    const { queue, printed, frame } = press();
    queue.takeTurns();
    const all = Promise.all(['a', 'b', 'c'].map((item) => queue.add(item)));
    expect(printed).toEqual([]);
    frame();
    expect(printed).toEqual(['a']);
    frame();
    frame();
    await all;
    expect(printed).toEqual(['a', 'b', 'c']);
  });

  it('reports a picture that cannot be used, and carries on', async () => {
    const { queue, printed, frame } = press();
    queue.takeTurns();
    const torn = expect(queue.add('torn')).rejects.toThrow('torn');
    const fine = queue.add('fine');
    frame();
    frame();
    await torn;
    await fine;
    expect(printed).toEqual(['fine']);
  });

  it('waits while the graphics chip is away', async () => {
    const { queue, printed, frame, breakDown } = press();
    breakDown(true);
    const done = queue.add('a');
    frame();
    expect(printed).toEqual([]);
    breakDown(false);
    frame();
    await done;
    expect(printed).toEqual(['a']);
  });
});
