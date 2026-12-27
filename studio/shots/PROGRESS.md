# Where the film pages are

Every page of a book becomes a film page: one large picture made with Blender (`studio/shots/*.py`), and a small cast that moves in front of it (`src/film/*.ts`).

| Book | Pages | Where |
| --- | --- | --- |
| Space | 5 of 5 | live |
| Bus | 5 of 5 | live |
| How a Fire Engine Works | 5 of 5 built | this branch, waits for Jasper to look |
| The Fox and the Grapes | the fox itself | branch claude/grapes-book, in the making |
| coco, dino, feel, hare, lion, night, sea, seed, sun, wind, wolf | none | |

To add a page: a maker in `src/film/`, then `src/data/files.ts` (FILMS), `src/film/Projector.ts` (MAKERS), `src/data/noises.ts` (FILM_NOISES), `tests/unit/film.test.ts` and `tests/e2e/films.spec.ts`. Its pictures come from `studio/shots/print.py` into `public/films/<page>/`.

A book's words, its characters and what it teaches stay as they are. Nothing goes live without Jasper's word.
