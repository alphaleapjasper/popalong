import { beforeEach, describe, expect, it, vi } from 'vitest';
import { closeTo, filesOf, lookAlong, swimmer, type Extra, type Water } from '../../src/film/seaLayout';
import { film, FakeVideo, land, page, run } from './fake-videos';

const hare = swimmer('hare', { hit: [0, 0, 100, 100], box: [0, 96, 1920, 864], rest: [0, 0, 320, 320], isScene: true, path: [[0, 960, 540, 1], [2, 400, 300, 1.5]] });
const robin = swimmer('robin', { hit: [900, 0, 1000, 100], box: [800, 0, 1120, 320], rest: [800, 0, 1120, 320], then: { name: 'hare', box: [0, 96, 1920, 864], isScene: true, path: [[0, 960, 540, 1]] } });
const tree: Extra = { id: 'tree', hit: [400, 0, 500, 100], call: { name: 'tree', box: [320, 0, 640, 320] } };
const MEADOW: Water = { cast: [hare, robin], extras: [tree], hasWind: true, told: {}, finale: ['hare'], surface: 1 };

describe('a scene in which everybody plays together', () => {
  beforeEach(() => {
    land.clear();
    vi.stubGlobal('HTMLMediaElement', { NETWORK_LOADING: 2 });
    vi.stubGlobal('document', { hidden: false, createElement: () => new FakeVideo(), addEventListener: () => undefined, removeEventListener: () => undefined });
  });
  const open = async () => {
    const { SeaReel } = await import('../../src/film/SeaReel');
    const reel = new SeaReel(page, MEADOW, (part) => part);
    run(1, reel);
    return reel;
  };

  it('takes everybody in, and gives them back when it is over', async () => {
    const reel = await open();
    expect(film('robin-rest')?.style.opacity).toBe('1');
    expect(reel.play(hare, hare.call, () => [], true)).toBe(true);
    run(1.5, reel);
    expect(film('hare')?.style.opacity).toBe('1');
    expect(film('robin-rest')).toBeUndefined();
    run(4, reel);
    expect(film('hare')).toBeUndefined();
    expect(film('robin-rest')?.style.opacity).toBe('1');
  });

  it('lets nobody else begin while it plays, and ends what somebody was doing', async () => {
    const reel = await open();
    reel.play(robin, robin.call, () => [], true);
    run(0.8, reel);
    reel.play(hare, hare.call, () => [], true);
    run(1.2, reel);
    expect(film('robin')).toBeUndefined();
    expect(reel.play(robin, robin.call, () => [], true)).toBe(false);
  });

  it('plays what is in the landscape without disturbing anybody', async () => {
    const reel = await open();
    expect(reel.play(tree, tree.call, () => [], true)).toBe(true);
    run(1, reel);
    expect(film('tree')?.style.opacity).toBe('1');
    expect(film('robin-rest')?.style.opacity).toBe('1');
  });

  it('remembers who was touched while it plays, and lets them answer when it is over', async () => {
    const reel = await open();
    reel.play(hare, hare.call, () => [], true);
    run(1, reel);
    expect(reel.play(tree, tree.call, () => [], true)).toBe(false);
    expect(reel.play(robin, robin.call, () => [], false)).toBe(false);
    run(1, reel);
    expect(film('tree')).toBeUndefined();
    run(3.5, reel);
    expect(film('hare')).toBeUndefined();
    expect(film('tree')).toBeDefined();
    expect(film('robin')).toBeUndefined();
  });

  it('forgets who was touched when the page is turned', async () => {
    const reel = await open();
    reel.play(hare, hare.call, () => [], true);
    run(1, reel);
    reel.play(tree, tree.call, () => [], true);
    reel.hide();
    run(5, reel);
    expect(film('tree')).toBeUndefined();
  });

  it('lets something in the landscape come to its end, unless the scene covers it', async () => {
    const low: Extra = { id: 'low', hit: [400, 400, 500, 500], call: { name: 'low', box: [320, 320, 640, 640] } };
    const reel = await open();
    reel.play(tree, tree.call, () => [], true);
    reel.play(low, low.call, () => [], true);
    run(0.3, reel);
    reel.play(hare, hare.call, () => [], true);
    run(1.2, reel);
    expect(film('hare')?.style.opacity).toBe('1');
    expect(film('tree')?.style.opacity).toBe('1');
    expect(film('low')).toBeUndefined();
  });

  it('tells the camera where to look, whoever has begun it', async () => {
    const reel = await open();
    expect(reel.view).toBeNull();
    reel.play(hare, hare.call, () => [], true);
    run(0.5, reel);
    expect(reel.view).toMatchObject({ who: 'hare', path: hare.call.path });
    run(5, reel);
    expect(reel.view).toBeNull();
    reel.play(robin, robin.call, () => [], true);
    run(3, reel);
    expect(film('robin')).toBeDefined();
    expect(reel.view).toBeNull();
    run(3, reel);
    expect(reel.view).toMatchObject({ who: 'robin', path: robin.call.then!.path });
  });

  it('tells the camera how much of the sky a scene needs', async () => {
    const reel = await open();
    reel.play(hare, { ...hare.call, top: 20 }, () => [], true);
    run(0.5, reel);
    expect(reel.view?.top).toBe(20);
  });

  it('does not let whoever is high up fade away, if their films have the colours of the sky', async () => {
    const { SeaReel } = await import('../../src/film/SeaReel');
    const meltOf = (layout: Water): unknown => {
      land.clear();
      const reel = new SeaReel(page, layout, (part) => part);
      run(1, reel);
      reel.play(tree, tree.call, () => [], true);
      run(0.3, reel);
      return film('tree')!.style['--melt-top'];
    };
    expect(meltOf(MEADOW)).toBe('33.75%');
    expect(meltOf({ ...MEADOW, isSkyMatched: true })).toBe('1.25%');
  });

  it('tells the wind where films are', async () => {
    const reel = await open();
    expect(reel.covers).toEqual([{ box: [0, 0, 320, 320], solid: 1 }, { box: [800, 0, 1120, 320], solid: 1 }]);
  });
});

describe('the camera in a scene', () => {
  it('sees everything that lives in the landscape, and comes closer on a small screen', () => {
    expect(closeTo([320, 0, 640, 320], false)).toEqual({ at: [480, 160], zoom: 1.3 });
    expect(closeTo([320, 0, 640, 320], true).zoom).toBeGreaterThan(1.3);
  });

  const path = [[0, 400, 500, 1], [2, 1400, 500, 1.2], [3, 900, 200, 1]] as const;
  it('goes from one look to the next, and stays at the last', () => {
    expect(lookAlong(path, 0)).toEqual({ x: 400, y: 500, zoom: 1 });
    expect(lookAlong(path, 1)).toEqual({ x: 900, y: 500, zoom: 1.1 });
    expect(lookAlong(path, 9)).toEqual({ x: 900, y: 200, zoom: 1 });
    expect(lookAlong([], 1)).toBeNull();
  });
});

it('fetches what is in the landscape last', () => {
  expect(filesOf(MEADOW)).toEqual(['plate.webp', 'tall.webp', 'supple.webp', 'hare-rest.mp4', 'robin-rest.mp4', 'hare.mp4', 'robin.mp4', 'tree.mp4']);
});
