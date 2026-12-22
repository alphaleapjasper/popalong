import { describe, expect, it } from 'vitest';
import {
  createLeaves,
  dragLeaf,
  goTo,
  isSettled,
  openness,
  releaseLeaf,
  stepLeaves,
  type LeavesState,
} from '../../src/core/leaves';

const run = (state: LeavesState, seconds: number): LeavesState => {
  let next = state;
  for (let t = 0; t < seconds; t += 1 / 60) next = stepLeaves(next, 1 / 60);
  return next;
};

describe('turning pages', () => {
  it('starts as a closed book', () => {
    const state = createLeaves(5);
    expect(state.spread).toBe(0);
    expect(isSettled(state)).toBe(true);
    expect(openness(state, 1)).toBeCloseTo(0);
  });

  it('opens the cover on to the first spread', () => {
    const state = run(goTo(createLeaves(5), 1), 3);
    expect(openness(state, 1)).toBeCloseTo(Math.PI, 2);
    expect(openness(state, 2)).toBeCloseTo(0, 2);
    expect(isSettled(state)).toBe(true);
  });

  it('folds the old spread away exactly as the new one rises', () => {
    const open = run(goTo(createLeaves(5), 1), 3);
    const turning = run(goTo(open, 2), 0.35);
    expect(openness(turning, 1) + openness(turning, 2)).toBeCloseTo(Math.PI, 5);
    expect(openness(turning, 2)).toBeGreaterThan(0);
  });

  it('never leaves the ends of the book', () => {
    const state = createLeaves(5);
    expect(goTo(state, -3).spread).toBe(0);
    expect(goTo(state, 99).spread).toBe(5);
  });

  it('never swings a page past flat', () => {
    let state = goTo(createLeaves(5), 5);
    for (let i = 0; i < 400; i += 1) {
      state = stepLeaves(state, 1 / 60);
      for (const leaf of state.leaves) {
        expect(leaf.angle).toBeGreaterThanOrEqual(0);
        expect(leaf.angle).toBeLessThanOrEqual(Math.PI);
      }
    }
  });

  it('survives a long pause between frames', () => {
    const state = stepLeaves(goTo(createLeaves(5), 1), 4);
    expect(Number.isFinite(state.leaves[0]!.angle)).toBe(true);
  });

  it('does not change the state it was given', () => {
    const state = createLeaves(3);
    const snapshot = JSON.stringify(state);
    goTo(state, 2);
    stepLeaves(state, 0.1);
    expect(JSON.stringify(state)).toBe(snapshot);
  });
});

describe('dragging a page', () => {
  const open = run(goTo(createLeaves(5), 2), 3);

  it('follows the finger forwards', () => {
    const dragged = dragLeaf(open, 'forward', 0.5);
    expect(openness(dragged, 3)).toBeCloseTo(Math.PI / 2, 5);
  });

  it('follows the finger backwards', () => {
    const dragged = dragLeaf(open, 'back', 0.25);
    expect(openness(dragged, 1)).toBeCloseTo(Math.PI / 4, 5);
  });

  it('finishes the turn once it is past the tipping point', () => {
    const released = releaseLeaf(dragLeaf(open, 'forward', 0.6), 0);
    expect(released.spread).toBe(3);
  });

  it('falls back when it was barely lifted', () => {
    const released = releaseLeaf(dragLeaf(open, 'forward', 0.12), 0);
    expect(released.spread).toBe(2);
    expect(openness(run(released, 3), 2)).toBeCloseTo(Math.PI, 2);
  });

  it('turns on a quick flick even if the finger moved very little', () => {
    const released = releaseLeaf(dragLeaf(open, 'forward', 0.12), 2.5);
    expect(released.spread).toBe(3);
  });

  it('ignores a drag past the last page', () => {
    const last = run(goTo(createLeaves(5), 5), 4);
    expect(dragLeaf(last, 'forward', 0.5)).toBe(last);
  });
});
