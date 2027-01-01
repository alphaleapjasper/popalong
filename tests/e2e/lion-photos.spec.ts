import { lionBook } from '../../src/data/books/lion';
import { PAGES, type Page } from '../../src/film/lionLayout';
import { everybodyIsHere, expect, test } from './helpers';
import { everythingIsAlive, film, openPhotos, performing, storyIsOver, tap, turnTo } from './photos';

const NUMBERS = Object.keys(PAGES).map(Number) as Page[];
/** Pop-ups need a graphics chip, so the book does as long as it has one of them. */
const NEEDS_CHIP = NUMBERS.length < lionBook.spreads.length;

for (const number of NUMBERS) {
  const { puppets } = lionBook.spreads[number - 1]!;

  test(`everybody on page ${number} is alive, answers a tap, and goes back to where they were`, async ({ page }) => {
    test.setTimeout(120_000);
    await openPhotos(page, 'lion', NEEDS_CHIP);
    await turnTo(page, number);
    await storyIsOver(page, 'lion');
    await everythingIsAlive(page, PAGES[number]);
    for (const { id, word } of puppets) {
      await tap(page, id);
      await expect(page.getByRole('status')).toContainText(word);
      await expect.poll(() => performing(page)).toContain(id);
      await expect(film(page, id)).toHaveCount(0, { timeout: 14_000 });
    }
  });
}

test('without movement the photographs, words and sounds are still there', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await openPhotos(page, 'lion', NEEDS_CHIP);
  await everybodyIsHere(page);
  const [first] = lionBook.spreads[0]!.puppets;
  await tap(page, first!.id);
  await expect(page.getByRole('status')).toContainText(first!.word);
  await expect(page.locator('.sea-shot video')).toHaveCount(0);
});
