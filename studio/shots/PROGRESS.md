# Where the film pages are

Every page of a book becomes a film page: one large picture made with Blender (`studio/shots/*.py`), and a small cast that moves in front of it (`src/film/*.ts`).

| Book | Pages | Where |
| --- | --- | --- |
| Space | 5 of 5 | live |
| Bus | 5 of 5 | live |
| How a Fire Engine Works | 5 of 5 | live, but Jasper finds it very fake. Page 2 is made again on the branch claude/station-street, and waits for his word |
| The Fox and the Grapes | in the making | the branch claude/grapes-book |
| coco, dino, feel, hare, lion, night, sea, seed, sun, wind, wolf | none | |

To add a page: a maker in `src/film/`, then `src/data/files.ts` (FILMS), `src/film/Projector.ts` (MAKERS), `src/data/noises.ts` (FILM_NOISES), `tests/unit/film.test.ts` and `tests/e2e/films.spec.ts`. Its pictures come from `studio/shots/print.py` into `public/films/<page>/`.

A book's words, its characters and what it teaches stay as they are. Nothing goes live without Jasper's word.

## What a page has to have before anybody sees it

Jasper sent the fire book back because it looked fake: it had drawn bricks, drawn ground and flat light in the middle of the day. So, before a page is shown:

1. Nothing that covers much of the picture is drawn. Ground, walls, houses and sky are scans or photographs, or are taken out of pictures that have them (`harvest.py`).
2. The light comes first: a low sun or a few lamps, long shadows, something wet that mirrors. It has to look good while everything is still grey.
3. Nothing is seen straight from the front. One looks along the street, with something close by, something in the middle and something far away.
4. Everything is worn: mud near the ground, chips, stains, no two stones alike.
5. The characters are large in the picture, and stand like somebody with weight.
6. Nobody appears or vanishes in view, and nothing moves without a reason that one can see.
7. It is put next to page 1 of the bus and space books at full size. Whatever looks most fake is mended, and then one looks again.
