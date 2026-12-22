import { describe, expect, it } from 'vitest';
import { startSpread, tapPuppet, type PlayState } from '../../src/core/play';
import { findBook } from '../../src/data/library';

const open = (book: string, page: number) => {
  const def = findBook(book)!;
  const spread = def.spreads[page - 1]!;
  return { def, spread, state: startSpread(spread) };
};

const tapAll = (book: string, page: number, ids: string[]) => {
  const { def, spread, state } = open(book, page);
  const results = [];
  let current: PlayState = state;
  for (const id of ids) {
    const result = tapPuppet(current, def.lesson, spread, id);
    current = result.state;
    results.push(result);
  }
  return results;
};

describe('farm sounds', () => {
  it('plays the animal and shows its word', () => {
    const [result] = tapAll('sun', 2, ['rooster']);
    expect(result!.sound).toBe('rooster');
    expect(result!.label).toBe('Cock-a-doodle-doo!');
    expect(result!.say).toBeUndefined();
  });

  it('celebrates once, when everything has been found', () => {
    const results = tapAll('sun', 1, ['sun', 'cat', 'cat', 'hen', 'hen']);
    expect(results.map((r) => r.foundAll)).toEqual([false, false, false, true, false]);
  });

  it('tracks how much of the page has been found', () => {
    expect(tapAll('sun', 1, ['sun', 'cat', 'hen']).map((r) => r.state.found.length)).toEqual([1, 2, 3]);
  });
});

describe('counting', () => {
  it('counts in the order things are tapped, whatever that order is', () => {
    const results = tapAll('sea', 3, ['crab-3', 'crab-1', 'crab-2']);
    expect(results.map((r) => r.label)).toEqual(['1', '2', '3']);
    expect(results.map((r) => r.say)).toEqual(['word-one', 'word-two', 'word-three']);
  });

  it('does not count the same creature twice', () => {
    const results = tapAll('sea', 2, ['turtle-1', 'turtle-1', 'turtle-2']);
    expect(results.map((r) => r.label)).toEqual(['1', 'Flip, flap!', '2']);
  });

  it('leaves other creatures out of the count', () => {
    const [result] = tapAll('sea', 2, ['seahorse']);
    expect(result!.label).toBe('Boing!');
  });
});

describe('colours', () => {
  it('turns Coco the colour that was tapped', () => {
    const results = tapAll('coco', 2, ['strawberry', 'blueberries']);
    expect(results.map((r) => r.state.colour)).toEqual(['red', 'blue']);
    expect(results.map((r) => r.say)).toEqual(['word-red', 'word-blue']);
  });

  it('keeps the colour when Coco is tapped', () => {
    const results = tapAll('coco', 2, ['strawberry', 'coco']);
    expect(results[1]!.state.colour).toBe('red');
  });
});

describe('bedtime', () => {
  it('lets sleeping animals lie', () => {
    const results = tapAll('night', 2, ['mouse', 'mouse']);
    expect(results[0]!.label).toBe('Squeak');
    expect(results[1]!.label).toBe('Zzz');
    expect(results[1]!.state.found).toEqual(['mouse']);
  });
});

describe('the rocket countdown', () => {
  const lights = ['light-3', 'light-1', 'light-5', 'light-2', 'light-4'];

  it('counts down from five in whatever order the lights are tapped', () => {
    const results = tapAll('space', 2, lights);
    expect(results.map((r) => r.label)).toEqual(['5', '4', '3', '2', '1']);
    expect(results.map((r) => r.say)).toEqual(['word-five', 'word-four', 'word-three', 'word-two', 'word-one']);
  });

  it('launches when the rocket is tapped', () => {
    const results = tapAll('space', 2, [...lights, 'rocket']);
    expect(results.at(-1)).toMatchObject({ label: 'Blast off!', say: 'name-blastoff', foundAll: true });
  });
});

describe('finding out', () => {
  it('says the name of what was tapped, every time', () => {
    const results = tapAll('dino', 1, ['trex', 'trex']);
    expect(results.map((r) => r.say)).toEqual(['name-trex', 'name-trex']);
    expect(results[0]!.label).toBe('ROAR!');
  });
});

describe('odd taps', () => {
  it('ignores a puppet that is not on the page', () => {
    const { def, spread, state } = open('sun', 1);
    expect(tapPuppet(state, def.lesson, spread, 'dragon')).toEqual({ state, foundAll: false });
  });
});
