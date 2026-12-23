# Popalong

Fifteen pop-up story books for toddlers, on one tall paper bookcase. Scroll down it and the day goes by, from a sunny
morning to a starry bedtime. Tap a book, the cover opens, and the paper scenery folds up
from the page. Tap the characters and they move, change pose, make their sound and show their word.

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
npm test                 # logic: folding, page turning, lessons, layout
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

- `src/core` holds the logic with no graphics in it. `fold.ts` is the pop-up geometry: scenery is a true V-fold, so the
  paper stays rigid at every angle of the page.
- `src/data/books` holds the stories: words, characters, positions, sounds. Change a story here.
- `src/scene` draws the book, puppets and shelf with Three.js.
- `src/app` runs the shelf, page turning and taps.
- `tools` turns raw artwork and recordings into web files.

## Change the art

1. `python3 tools/make_brief.py` writes an image prompt for each book that still needs pictures to `art/prompts`.
2. Put the finished pictures, or a zip of them, in `art/inbox`.
3. `python3 tools/sort_inbox.py` files them, then `npm run art` cuts them out, puts them in the app and makes the
   smaller copies that phones use (`public/art/small`).

Character sheets are six puppets on a flat pink backing: three across, resting poses on top and tapped poses below.
Pictures that have not been made yet show as plain paper stand-ins.

## Change the sound

Recordings live in `art/raw-audio`. `python3 tools/build_audio.py` trims and levels them, slices the narration into
pages, and saves the timing that lights up each word as it is read. It stops with an error if any speech would be cut off.

For exact word timings, join the finished clips, transcribe the recording, and run `tools/align_words.py`.

## How it stays quick

- Pictures are unpacked away from the main thread, and go to the graphics chip one per frame (`src/core/print-queue.ts`).
- Only what is in view has to arrive before the bookcase opens. The rest follows, nearest first (`src/core/errands.ts`).
- When the reader stops scrolling, the first page of each book in view is fetched, unless their browser is saving data.
- Phones get smaller pictures (`src/data/pictures.ts`).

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
