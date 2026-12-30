# Where the film pages are

The film pages share a projector and touch controls. Most use Blender scenery and a 3D cast. Wake Up, Sun! pairs farm images with 46 silent clips covering idle movement, calls, reactions, play and a shared paddock scene.

| Book | Pages | Where |
| --- | --- | --- |
| Space | 5 of 5 | live |
| Wake Up, Sun! | 5 of 5 | [local review](farm-plates.md) |
| Bus | 5 of 5 | live |
| How a Fire Engine Works | 5 of 5 | live |
| The Fox and the Grapes | in the making | the branch claude/grapes-book |
| coco, dino, feel, hare, lion, night, sea, seed, wind, wolf | none | |

To add a page: a maker in `src/film/`, then `src/data/files.ts` (FILMS), `src/film/Projector.ts` (MAKERS), `src/data/noises.ts` (FILM_NOISES), `tests/unit/film.test.ts` and `tests/e2e/films.spec.ts`. Its pictures come from `studio/shots/print.py` into `public/films/<page>/`.

A book's words, its characters and what it teaches stay as they are. Nothing goes live without Jasper's word.
