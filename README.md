# Popalong

Fifteen pop-up story books for toddlers, on one tall bookcase. Scroll down it and the day goes by, from a sunny morning
to a starry bedtime. Tap a book, the cover opens, and a little 3D world of clay grows out of the page. Everybody in it
breathes, blinks and looks about. Tap them and they move, change pose, make their sound and show their word. Tap the
grass and the flowers jump.

| Kind | Books |
| --- | --- |
| First books | Wake Up, Sun! (animal sounds), One, Two, Splash! (counting), What Colour Is Coco? (colours), Beep Beep, Big Red Bus! (vehicles), Sleepy Little Forest (bedtime) |
| Old fables | The Tortoise and the Hare, The Fox and the Grapes, The Boy Who Cried Wolf, The Lion and the Mouse, The North Wind and the Sun |
| Finding out | Stomp, Stomp, Dinosaurs!, How a Fire Engine Works, Zoom to the Moon! (counting down), The Little Seed (how plants grow), How Do You Feel? (feelings) |

## Run it

```bash
npm install
npm run dev        # http://localhost:5173
npm run build      # finished site in dist/
npm run preview    # serves dist/, including offline reading
```

## Test it

```bash
npm test                 # logic: page turning, lessons, layout, scenery, models
npm run test:coverage
npm run test:e2e         # laptop, Android phone, iPad and iPhone
```

`npx playwright install` fetches the browsers once. Set `WEBKIT_PATH` or `CHROMIUM_PATH` to use an engine that is already
installed instead. On Linux the processor draws the pictures, so the browser tests take a few minutes.

Every pull request runs the build, the logic tests and the laptop browser tests (`.github/workflows/tests.yml`).

## Put it online

`.github/workflows/pages.yml` builds the site and publishes it to GitHub Pages on every push to `main`. It publishes
nothing until Pages is switched on:

1. Make the repository public. On GitHub Free, Pages does not work from a private one.
2. In Settings > Pages, set Source to **GitHub Actions**.
3. In Actions > Publish site, choose **Run workflow**. Later pushes to `main` publish by themselves.

The address is `https://<account>.github.io/<repository>/`. The site does not depend on the repository's name. Pages
sites are public to everyone, and always on `https`, so offline reading works.

## Where things are

- `src/core` holds the logic with no graphics in it: page turning, springs, the lie of the land, keeping up a smooth pace.
- `src/data/books` holds the stories: words, characters, positions, sounds. Change a story here.
- `src/data/sets` holds the set designs: what stands where on each page, the ground, the hills and what is in the air.
- `src/acts` says what happens when somebody is tapped. Every character has a scene of its own.
- `src/scene` draws it all with Three.js. `Toy.ts` brings a model to life, `World.ts` grows a scene out of a page,
  `clay.ts` is the material everything is made of, and `Lens.ts` adds the glow and the soft focus.
- `src/app` runs the bookcase, page turning and taps.
- `studio` is where the models are sculpted and the covers are put together.
- `tools` turns recordings into web files. `tools/dev` has screenshots and contact sheets.

## Change what somebody does

Tap a character and it acts out a little scene: the ladder goes up and the kitten comes down, the rocket flies round the
page and lands. Each book has a file in `src/acts`, with one entry per character per page:

```ts
// Up the back, and down the tail. Wheee!
baby: act(['brachiosaurus'], function* (c, me) {
  const big = c.who('brachiosaurus');
  yield* me.go(above(big.at(0, 0.1), 0, 0.2, 0.5), { gait: 'gallop', speed: 2.4 });
  yield* me.jump({ to: big.at(0.62, 0.05), high: 0.8 });
  c.sound('slide');
  ...
}),
```

- A scene is a script. `yield*` waits until something is done; `all(...)` does things at once; `during(a, b)` stops `b` when
  `a` is over (`src/core/script.ts`).
- `act([...])` names the others it needs. If one of them is busy, the character does its simple move instead (`move` in
  `src/data/books`), which is also what readers who prefer less movement always get.
- `src/scene/Show.ts` has everything a character can be told to do (`go`, `fly`, `jump`, `climb`, `bend`, `aim`...), and what
  a scene can use besides: water, smoke, sparkles, sounds and props.
- Afterwards everybody finds their own way home. Turn the page in the middle, and the scene stops at once.
- Props go in `extras` on the page, sounds in `src/data/noises.ts`. A test says so if you forget.

```bash
node tools/dev/act.mjs strip.png fire:4:kitten space:1:rocket    # film strips, to see what it looks like (--tall for phones)
npx playwright test scenes --project laptop                      # plays every scene in every book, in both shapes
```

## Change the models

Every character and prop is sculpted by a short Python function, then baked into a GLB. You need Python 3.13 and
`pip install -r studio/requirements.txt`, which includes Blender.

```bash
npm run models             # makes whatever has changed: public/models and src/data/models.json
npm run models -- cow      # only the cow
node tools/dev/cast.mjs sheet.png cow,pig,sheep    # contact sheet of both poses (needs `npm run dev -- --port 5199`)
```

- `studio/clay.py` is the sculpting kit. Shapes melt into each other like clay, and the kit works out the mesh, the paint
  edges, the skin weights and the soft shading in the creases.
- `studio/cast/kinds.py` has the body plans: sitting, four-legged, upright, bird, person. Most characters are one of these
  plus their own colours, ears and habits.
- `studio/cast` has the characters, each with a resting pose (`a`), a tapped pose (`b`) and a face. `studio/props` has the
  scenery.
- Bones with certain names move by themselves: `head` looks about, `torso` breathes, `tail1` wags, `wheel…` rolls, `wingL`
  flaps and `legFL` walks. See `src/scene/Toy.ts`.

A GLB made in Blender or any other program works too, if it uses the same bone names and carries the `_BASE`, `_OVER` and
`_SURF` paint attributes described in `studio/bake.py`.

## Change the covers

```bash
npm run covers            # all of them, a few seconds in all
npm run covers -- lion    # only the lion
npm run icon              # the picture for phones and tabs, rendered in Blender by studio/covers.py
```

`studio/covers.mjs` takes the paintings in `art/paper-edition/pictures` and sticks the titles on in cut-paper letters. The
titles and their colours come from `src/data/books`. Upright phones show narrow books, so they get a tall cover, with the
painted sky carried on upwards to make room for the title.

## Change the sound

Recordings live in `art/raw-audio`. `python3 tools/build_audio.py` trims and levels them, slices the narration into
pages, and saves the timing that lights up each word as it is read. It stops with an error if any speech would be cut off.

For exact word timings, join the finished clips, transcribe the recording, and run `tools/align_words.py`.

## How it stays quick

- Each character is one mesh with one material, face and all. Repeated scenery is drawn in one go.
- Models and pictures go to the graphics chip one per frame (`src/core/print-queue.ts`), before the page they belong to is
  turned.
- `src/core/pace.ts` times the frames. If the device cannot keep up, it steps down: first a softer picture, then no glow or
  soft focus, then simpler shadows. Add `?look=0` (everything) to `?look=3` (plainest) to the address to choose for yourself.
- A computer without a graphics chip gets smooth clay in a softer picture, without reflections (`drawing.byHand` in
  `src/scene/clay.ts`).
- Everything a book puts on the graphics chip is taken off again when the book goes back. A test checks this.
- Only what is in view has to arrive before the bookcase opens. The rest follows, nearest first (`src/core/errands.ts`).
- When the reader stops scrolling, the first page of each book in view is fetched, unless their browser is saving data.
- Words and buttons are painted on small canvases (`src/ui/paint.ts`), because dark modes repaint ordinary page colours and
  can leave dark words on a dark label.
- Phones get simpler models, half the size (`src/data/files.ts`).
- Readers who ask their device for less movement get a still camera, no breeze and no sparkles.

## Reading without a connection

A book is saved on the device when it is opened. On Wi-Fi, or on a computer, the whole library is saved. This needs the
site to be on `https` or `localhost`.

## Join in

Bug reports, story ideas, code and pictures are all welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to start.

If your family enjoys Popalong, you can [buy me a coffee](https://buymeacoffee.com/doufulai). It is never expected.

## Credits

Narration, music and most sound effects were made with [ElevenLabs](https://elevenlabs.io) (elevenlabs.io) and Eleven
Music. Pictures were made with Muse.

## License

The code and the words of the stories are under the [MIT License](LICENSE). The pictures and recordings have their own
terms, in [ASSETS.md](ASSETS.md).
