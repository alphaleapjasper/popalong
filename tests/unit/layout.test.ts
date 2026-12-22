import { describe, expect, it } from 'vitest';
import { bookcase } from '../../src/core/bookcase';
import { bookFormat, fitView, spreadPoints } from '../../src/core/layout';

const SCREENS = {
  phoneTall: [390, 844],
  smallPhone: [360, 640],
  phoneWide: [844, 390],
  tabletTall: [820, 1180],
  tabletWide: [1180, 820],
  laptop: [1440, 900],
  ultrawide: [2560, 1080],
} as const;

describe.each(Object.entries(SCREENS))('on a %s screen', (_, [width, height]) => {
  const format = bookFormat(width / height);
  const region = { top: 0.12, bottom: 0.2, side: 0.03 };
  const view = fitView(spreadPoints(format), { fov: 28, pitch: format.pitch, aspect: width / height }, region);

  it('fits the whole open book between the buttons and the words', () => {
    expect(view.bounds.left).toBeGreaterThanOrEqual(-1 + region.side * 2 - 1e-3);
    expect(view.bounds.right).toBeLessThanOrEqual(1 - region.side * 2 + 1e-3);
    expect(view.bounds.top + view.shiftY).toBeLessThanOrEqual(1 - region.top * 2 + 1e-3);
    expect(view.bounds.bottom + view.shiftY).toBeGreaterThanOrEqual(-1 + region.bottom * 2 - 1e-3);
  });

  it('does not waste the screen', () => {
    const wide = (view.bounds.right - view.bounds.left) / (2 - region.side * 4);
    const tall = (view.bounds.top - view.bounds.bottom) / (2 - (region.top + region.bottom) * 2);
    expect(Math.max(wide, tall)).toBeGreaterThan(0.97);
  });

  describe('the bookcase', () => {
    const hero = height * 0.2;
    const ratio = (format.pageDepth + 0.14) / (format.pageWidth + 0.07);
    const plan = bookcase({ width, height }, 15, hero, ratio);

    it('keeps every book on the page, clear of its neighbours', () => {
      expect(plan.books).toHaveLength(15);
      for (const { x, foot } of plan.books) {
        expect(x - plan.bookWidth / 2).toBeGreaterThan(0);
        expect(x + plan.bookWidth / 2).toBeLessThan(width);
        expect(foot - plan.bookHeight).toBeGreaterThan(hero);
        expect(foot).toBeLessThan(plan.floor);
      }
      const [first, second] = plan.books;
      expect(second!.x - first!.x).toBeGreaterThan(plan.bookWidth);
    });

    it('makes books big enough for small fingers', () => {
      expect(plan.bookWidth).toBeGreaterThan(100);
    });

    it('shows there is more below, by letting the second shelf peep in', () => {
      expect(plan.shelves[0]!.ledge).toBeLessThan(height);
      expect(plan.shelves[1]!.ledge - plan.bookHeight).toBeLessThan(height);
      expect(plan.height).toBeGreaterThan(height * 1.4);
    });
  });
});

describe('book shape', () => {
  it('uses taller, narrower pages on an upright phone', () => {
    expect(bookFormat(0.46).pageWidth).toBeLessThan(bookFormat(1.6).pageWidth);
  });
});
