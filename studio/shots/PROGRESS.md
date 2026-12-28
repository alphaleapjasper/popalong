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

## People: what made them stop looking fake

He said it of the astronaut first, and of the firefighters again: the face, the fingers and the way they climbed. What helped, both times:

1. **Look from half a metre away before anything else.** `tools/dev/shot.html` with a free camera: the face from the front and the side, each hand from four sides and while it holds something, elbow, knee, waist, boot. Name the worst three things, mend the first, look again. From where the reader stands one only sees that something is wrong, not what.
2. **Hands are scans.** The firefighters had mittens from a figure for games. Now they wear the astronaut's scanned gloves, painted as worn leather (`gloves()` in firefighter.py). Every finger bends at its own three joints. The shape stays, only the colour is new.
3. **Whatever goes round a limb is a piece of its own.** Bands, hems, cuffs and the hood at the neck are built round the cloth (`Limb`, `band`, `hem`), with a thickness, a fold and a dark inside. Painted on, their edges were as ragged as the triangles below.
4. **Pads and pockets lie round the leg, not flat in front of it**, and follow the very weights of the cloth below. Otherwise they float when a knee bends.
5. **Single threads are added close up** (`weave.ts`). One picture for a whole suit has two millimetres to a dot, and that is too coarse for cloth.
6. **The picture of the slopes comes from the cloth alone.** Baked together with whatever lies on it, there are black slits beside every seam.
7. **Fewer triangles must not pull the picture out of place**: `fewer()` in pack.mjs looks at the slopes and at the picture, too.
8. **On a ladder** (`climbing.ts`): a hand lets go, opens, comes away from the ladder, goes up past its rung, comes down on it from above and closes. Then the foot across from it. Then her weight goes over that foot, she sinks two centimetres, and pushes. Nothing moves in step with anything else. The hip of the leg in the air comes up, and the shoulder of the arm that reaches.
9. **Measure it.** In every picture: how far a closed hand is from its rung and how far it moved (under 3 mm), the same for a boot that carries her (2 mm), and whether an arm is ever too short.
10. **The thing they hold is as real as they are.** A ladder of plain bars makes the best hand look fake: `ladder.py` has fluted rungs, welds, lips, scratches, and dirt where nobody wipes.
11. **He said "The neck is strange and the head move also strange" (Dec 28).** The neck was a tube round her throat with bare skin above it. `hood.py` makes one knitted hood, from her forehead round her face, under her chin and into the collar: rings that turn from her face to her neck, dropped as cloth on her head, and dropped again with her head up, down, left and right. Those four are shapes in the file, and `Firefighter.glance` sets them by how her head stands on her chest. Look at every neck with the helmet off (`f.her.helmet.visible=false`).
16. **He said "The way he climbs the ladder looks fake, the mechanism dont seem correct" (Dec 28).** The climb was made up by eye: a foot swung for 20% of the time, the body hugged the rungs, then stood still, then jumped up. `climb.py` works it out instead: a body with weight, the times that were measured on people (a foot stands for about 61%, every foot passes one rung), and as little effort as possible. What it finds goes into `CLIMB` in `climbing.ts`. Do the same for anything that is hard work: look up how people do it, then solve for the rest.
12. **A head stays level.** People keep their eyes on something, so the head does not roll or pitch with the hips. Eyes go first, what they can do alone they do alone, then the head follows slower and not all the way, half of it in the neck. On a ladder she looks at the rung the next hand goes for, the one before her, and only now and then at the top. The test `keeps her head level on a ladder` holds that.
13. **A helmet sits on pads.** A gap between shell and head looks like a bucket on a stick. The strap is pulled tight round the jaw.
14. **Thick coats have few wide folds.** Small lumps on the shoulders look like clay; they are smoothed before anything is sewn on.
15. **Skin from close by** (`porous`): pores 0.9 mm apart, uneven blood, less even shine. Lids follow the eyes.
17. The street behind everybody is one picture, taken from one place. So the camera may turn, but it never moves: if it goes up with somebody who climbs, nothing sinks behind them and they climb on the spot. For a new shot, move the people and the engine, and turn the camera.
