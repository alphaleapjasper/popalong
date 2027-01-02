import { describe, expect, it } from 'vitest';
import { nameOf, partsOf, secondsOf, testsIn } from '../../tools/test-parts';

const LIST = `Listing tests:
  [laptop] › books.spec.ts:12:1 › shows big books
  [laptop] › films.spec.ts:230:5 › a page › bus-5: everybody is there
  [laptop] › films.spec.ts:230:5 › a page › sun-1: everybody is there
Total: 3 tests in 2 files`;

describe('sharing the browser tests out', () => {
  it('finds every test, and knows it again when it has moved to another line', () => {
    expect(testsIn(LIST)).toHaveLength(3);
    expect(nameOf(testsIn(LIST)[1]!)).toBe('films.spec.ts › a page › bus-5: everybody is there');
    expect(() => testsIn(LIST.replace('Total: 3', 'Total: 4'))).toThrow('4');
  });

  it('runs every test in exactly one part, also those it has never seen', () => {
    const tests = Array.from({ length: 50 }, (_, i) => `[laptop] › a.spec.ts:${i}:1 › test ${i}`);
    const parts = partsOf(tests, { 'a.spec.ts › test 3': 90 }, 7);
    expect(parts).toHaveLength(7);
    expect(parts.flat().sort()).toEqual([...tests].sort());
  });

  it('makes all parts about equally long', () => {
    const tests = Array.from({ length: 40 }, (_, i) => `[laptop] › a.spec.ts:${i}:1 › test ${i}`);
    const seconds = Object.fromEntries(tests.map((test, i) => [nameOf(test), 5 + i * 2]));
    const lengths = partsOf(tests, seconds, 5).map((part) => part.reduce((sum, test) => sum + secondsOf(test, seconds), 0));
    expect(Math.max(...lengths) - Math.min(...lengths)).toBeLessThan(20);
  });

  it('takes a new test to be as long as the others in its file', () => {
    const seconds = { 'a.spec.ts › one': 10, 'a.spec.ts › two': 50, 'a.spec.ts › three': 60 };
    expect(secondsOf('[laptop] › a.spec.ts:9:1 › new', seconds)).toBe(50);
    expect(secondsOf('[laptop] › b.spec.ts:9:1 › new', seconds)).toBe(30);
  });
});
