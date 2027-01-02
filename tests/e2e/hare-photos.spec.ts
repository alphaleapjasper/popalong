import { hareBook } from '../../src/data/books/hare';
import { PAGES, type Page } from '../../src/film/hareLayout';
import { everybodyIsHere, expect, test } from './helpers';
import { everythingIsAlive, film, openPhotos, performing, storyIsOver, tap, turnTo } from './photos';

const NUMBERS = Object.keys(PAGES).map(Number) as Page[];
/** Pop-ups need a graphics chip, so the book does as long as it has one of them. */
const NEEDS_CHIP = NUMBERS.length < hareBook.spreads.length;

for (const number of NUMBERS) {
  const { puppets } = hareBook.spreads[number - 1]!;

  test(`everybody on page ${number} is alive, answers a tap, and goes back to where they were`, async ({ page }) => {
    // Without a graphics chip everybody takes a while.
    test.setTimeout(60_000 + puppets.length * 30_000);
    await openPhotos(page, 'hare', NEEDS_CHIP);
    await turnTo(page, number);
    await storyIsOver(page, 'hare');
    await everythingIsAlive(page, PAGES[number]);
    for (const { id, word } of puppets) {
      await tap(page, id);
      await expect(page.getByRole('status')).toContainText(word);
      await expect.poll(() => performing(page)).toContain(id);
      await expect(film(page, id)).toHaveCount(0, { timeout: 20_000 });
      // Some answers set off a scene in which everybody plays, and nobody else can begin before it is over.
      await expect.poll(() => performing(page), { timeout: 30_000 }).toEqual([]);
    }
  });
}

test('without movement the photographs, words and sounds are still there', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await openPhotos(page, 'hare', NEEDS_CHIP);
  await everybodyIsHere(page);
  const [first] = hareBook.spreads[0]!.puppets;
  await tap(page, first!.id);
  await expect(page.getByRole('status')).toContainText(first!.word);
  await expect(page.locator('.sea-shot video')).toHaveCount(0);
});
