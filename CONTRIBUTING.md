# Helping with Popalong

Thank you for wanting to help. Bug reports, story ideas, code, pictures and better words are all welcome, and you do not
need to be a programmer to open an issue. Please be kind to each other here.

## Before you start

- **Found a bug?** Open an issue with the device, the browser, the book and page, and what you expected to happen.
- **Small fix?** Go straight to a pull request.
- **New book, new feature or a big change?** Open an issue first, so that nobody spends a weekend on something that
  does not fit.

## Get it running

You need Node.js 22.12 or newer.

```bash
npm install
npm run dev        # http://localhost:5173
```

Before you open a pull request, run:

```bash
npm test           # quick logic tests
npm run build      # also checks the types
```

If you changed what happens on screen, run `npm run test:e2e` too. Install its browsers once with
`npx playwright install`. Every pull request runs the build, the logic tests and the laptop browser tests automatically, so
if you cannot run the rest, say so in the pull request.

The picture and sound tools in `tools` are only needed if you change artwork or recordings. They use Python 3 with
`numpy`, `scipy` and `Pillow`, and the sound tool also needs `ffmpeg`.

**Do not run `npm run art` or `tools/build_art.py` without the original artwork.** The originals are too big for this
repository, and without them the tool replaces the finished pictures with plain paper stand-ins. If that happens,
`git restore public/art src/data/art.json` brings the pictures back.

## Changing a story

Each book is one file in `src/data/books`: its words, characters, positions and sounds. `src/data/types.ts` explains
every setting. The words on a page are also spoken by a recording and lit up in time with it, so a change to a page's
`text` needs new narration. Say so in your pull request and leave the recording to the maintainer.

## Sound is optional

Popalong runs, builds and passes its tests without an ElevenLabs account or any key. You never need one to contribute.

- A page or book without narration is fine. Leave out `voice` and `titleVoice`, and the words simply show in silence.
- For taps, reuse a sound that is already in `public/audio`, or send one you recorded or have the right to share.
- `tools/build_audio.py` leaves existing clips alone when a recording is missing.
- `tools/fetch_audio.py` is only for people who choose to make new sounds with ElevenLabs.

## Adding a book

1. Open an issue with the idea and the words for all five pages.
2. Add the book's id to `BOOK_IDS` in `src/data/types.ts`, its file to `src/data/books`, and the book to
   `src/data/library.ts`.
3. For the first draft, borrow pictures and sounds that are already in `public/art` and `public/audio`. Describe the new
   ones you would like in the issue, and the maintainer will help to get them made.
4. Update `tests/unit/library.test.ts`, which expects fifteen books.

## What makes a good Popalong page

The tests check most of these:

- Thirteen words or fewer.
- At least three things to tap, each with a sound and a word.
- Works by touch, mouse and keyboard, and has a name for screen readers.
- Nothing scary, nothing to buy, no adverts, no tracking and no links that lead a child out of the app.

## Pictures and recordings

Only send work you made or have the right to share, and say in the pull request how it was made, including any AI tool.
Do not send pictures, recordings or details of real children.

By contributing, you agree that your code and words are shared under the [MIT License](LICENSE), and your pictures and
recordings under the terms in [ASSETS.md](ASSETS.md).
