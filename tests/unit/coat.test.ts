import { describe, expect, it } from 'vitest';
import { dye, wayOf } from '../../src/film/dye';
import { Wardrobe } from '../../src/film/Wardrobe';

const pass = (wardrobe: Wardrobe, seconds: number): void => {
  for (let left = seconds; left > 0.0001; left -= 1 / 60) wardrobe.update(1 / 60);
};

describe('the coat that Coco wears', () => {
  it('is Coco\'s own at first, and there is nothing to paint', () => {
    const wardrobe = new Wardrobe();
    expect(wardrobe).toMatchObject({ was: null, will: null, front: 1 });
    expect(wardrobe.update(1)).toBe(false);
  });

  it('changes from the nose to the tail, and stays', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('green');
    expect(wardrobe).toMatchObject({ was: null, will: 'green', front: 0 });
    pass(wardrobe, 0.5);
    expect(wardrobe.front).toBeGreaterThan(0.2);
    expect(wardrobe.front).toBeLessThan(0.8);
    pass(wardrobe, 2);
    expect(wardrobe).toMatchObject({ will: 'green', front: 1 });
    expect(wardrobe.update(1 / 60)).toBe(false);
  });

  it('tells once more when it has just finished, so that the last picture is painted', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('red');
    let painted = 0;
    for (let i = 0; i < 300; i += 1) if (wardrobe.update(1 / 60)) painted = i;
    expect(wardrobe.front).toBe(1);
    expect(painted).toBeGreaterThan(60);
    expect(painted).toBeLessThan(120);
  });

  it('does nothing for the colour that Coco has already', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('blue');
    pass(wardrobe, 2);
    wardrobe.wear('blue');
    expect(wardrobe.front).toBe(1);
  });

  it('never jumps when somebody is quick: the first colour hurries to the tail, and the last one follows', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('red');
    pass(wardrobe, 0.3);
    const { front } = wardrobe;
    wardrobe.wear('yellow');
    wardrobe.wear('blue');
    expect(wardrobe).toMatchObject({ will: 'red', front });
    pass(wardrobe, 0.5);
    expect(wardrobe).toMatchObject({ was: 'red', will: 'blue' });
    pass(wardrobe, 2);
    expect(wardrobe).toMatchObject({ will: 'blue', front: 1 });
  });

  it('goes back to the last wish if somebody changes their mind on the way', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('red');
    pass(wardrobe, 0.2);
    wardrobe.wear('blue');
    wardrobe.wear('red');
    pass(wardrobe, 3);
    expect(wardrobe).toMatchObject({ was: null, will: 'red', front: 1 });
  });

  it('is there at once when nothing may move', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('pink', true);
    expect(wardrobe).toMatchObject({ will: 'pink', front: 1 });
    expect(wardrobe.update(0)).toBe(true);
    expect(wardrobe.update(0)).toBe(false);
  });

  it('is still painted when it is put on twice before anybody has looked, as when Coco is the last one to be found', () => {
    const wardrobe = new Wardrobe();
    wardrobe.wear('rainbow', true);
    wardrobe.wear('rainbow', true);
    expect(wardrobe.update(0)).toBe(true);
    expect(wardrobe.update(0)).toBe(false);
  });
});

describe('the way of a colour over the body', () => {
  it('begins at the nose and ends at the tail, whichever way Coco looks', () => {
    expect(wayOf(1410, { nose: 1410, tail: 440 })).toBeCloseTo(0);
    expect(wayOf(440, { nose: 1410, tail: 440 })).toBeCloseTo(1);
    expect(wayOf(500, { nose: 500, tail: 1500 })).toBeCloseTo(0);
    expect(wayOf(1500, { nose: 500, tail: 1500 })).toBeCloseTo(1);
  });
});

describe('a coat without a graphics chip', () => {
  /** Two points: skin, and a leaf beside it. */
  const photo = new Uint8ClampedArray([200, 190, 180, 255, 40, 90, 30, 255]);
  const skin = new Uint8ClampedArray([255, 255, 255, 255, 0, 0, 0, 255]);
  const tintOf = (...rgb: number[]): Uint8ClampedArray => new Uint8ClampedArray([...rgb, 255, ...rgb, 255]);

  it('leaves everything as it is with a tint of one', () => {
    const same = Math.round(255 * Math.sqrt(1 / 4));
    const dyed = dye(photo, skin, tintOf(same, same, same));
    dyed.forEach((value, i) => i % 4 < 3 && expect(Math.abs(value - photo[i]!)).toBeLessThanOrEqual(2));
    // In no colour in particular, it is the photograph to the last point.
    expect([...dye(photo, skin)].filter((_, i) => i % 4 < 3)).toEqual([...photo].filter((_, i) => i % 4 < 3));
  });

  it('colours the skin and never the leaf, and leaves the photograph alone', () => {
    const before = [...photo];
    const dyed = dye(photo, skin, tintOf(160, 30, 30));
    expect(dyed[0]!).toBeGreaterThan(dyed[1]! * 2);
    expect([...dyed.slice(4, 7)]).toEqual([...photo.slice(4, 7)]);
    expect([...photo]).toEqual(before);
  });

  it('is cut out along the skin, so that whatever is behind Coco can move', () => {
    const dyed = dye(photo, skin, tintOf(160, 30, 30));
    for (let i = 0; i < photo.length; i += 4) expect(dyed[i + 3]).toBe(skin[i]);
  });

  it('will not mix up pictures of different sizes', () => {
    expect(() => dye(photo, skin.slice(0, 4), tintOf(1, 1, 1))).toThrow('size');
  });
});
