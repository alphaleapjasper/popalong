# Popalong

Fifteen pop-up story books for toddlers, on one tall bookcase. Scroll down it and the day goes by, from a sunny morning
to a starry bedtime. Tap a book, the cover opens, and a little photorealistic world grows out of the page: real fur, real
leaves, real light. Everybody in it breathes, blinks and looks about. Tap them and they move, change pose, make their sound and show their word. Tap the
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
npm run dev -- --port 5199    # local farm review at http://localhost:5199/#sun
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
  `matter.ts` is the material everything is made of, `Fur.ts` grows coats and `Puffs.ts` clouds, `sky.ts` lights it all, and
  `Lens.ts` is the camera: depth of field, film and grain.
- `src/film` has the pages that are made like a film.
- `src/app` runs the bookcase, page turning and taps.
- `studio` is where the models are sculpted, their surfaces are grown and the covers are photographed.
- `tools` turns recordings into web files. `tools/dev` has screenshots and contact sheets. `tools/test-parts.ts` shares
  the browser tests out among GitHub's machines by how long they take.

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

Every character and prop is made by a short Python function, then baked into a GLB. Some are sculpted, and others begin as
something real (see [Real animals and people](#real-animals-and-people)). You need Python 3.13 and
`pip install -r studio/requirements.txt`, which includes Blender.

```bash
npm run models             # makes whatever has changed: public/models and src/data/models.json
npm run models -- cow      # only the cow
node tools/dev/cost.mjs shelf lion:1    # what one picture costs to draw, part by part
node tools/dev/cast.mjs sheet.png cow,pig,sheep    # contact sheet of both poses (needs `npm run dev -- --port 5199`)
```

- `studio/clay.py` is the sculpting kit. Shapes melt into each other, and the kit works out the mesh, the paint edges, the
  skin weights and the soft shading in the creases. A `Mat` says what something is made of: its colour, its surface (bark,
  fur, leather, steel...), how rough it is and how long its hair is.
- `studio/anatomy.py` puts animals together: skulls and muzzles, eyes with lids, jaws, ears, paws, feathers and fins, and
  body plans for sitting, four-legged and upright animals and for birds. `studio/growth.py` grows bark, branches, leaves and
  flowers. `studio/cast/kinds.py` has people, clothes, wheels, metal and glass.
- `studio/cast` has the characters, each with a resting pose (`a`) and a tapped pose (`b`). `studio/props` has the scenery.
- `studio/surfaces/make.py` grows the textures in `public/surfaces` from noise. No photographs go in.
- Bones with certain names move by themselves: `head` looks about, `torso` breathes, `tail1` wags, `wheel…` rolls, `wingL`
  flaps and `legFL` walks. See `src/scene/Toy.ts`.

A GLB made in Blender or any other program works too, if it uses the same bone names and carries the `_BASE`, `_OVER`,
`_SURF`, `_KIND` and `_HAIR` attributes described in `studio/bake.py`.

## Change the covers

```bash
npm run photos -- lion    # photographs the lion's cover (--try for a quick look, in studio/places/.built/covers)
npm run covers -- lion    # adds the title. Leave out the name to do all of them
npm run icon              # the picture for phones and tabs
python3 studio/places/vista.py morning    # the landscape behind a shelf of the bookcase, one for every time of day
```

`studio/places/cover.py` stands the characters in one of the book's own places, without the book, and path traces them in Cycles
with every hair of their coats. The list at the top says who is on each cover and where. One picture takes a few minutes. They are
kept in `art/photos`. `studio/covers.mjs` then sticks the titles on in cut-paper letters. The titles and their colours come from
`src/data/books`. Upright phones show narrow books, so they get the whole of the picture, and wide books leave out some of the sky.

## Change the sound

Recordings live in `art/raw-audio`. `python3 tools/build_audio.py` trims and levels them, slices the narration into
pages, and saves the timing that lights up each word as it is read. It stops with an error if any speech would be cut off.

For exact word timings, join the finished clips, transcribe the recording, and run `tools/align_words.py`.

## Real places

Every page is set in a real place instead of on the table. The place is built from scans and photographs of real
things, drawn once with film-quality light, and shown as a picture that knows how far away everything in it is
(`src/scene/Place.ts`). Only the book, the characters and their shadows are drawn live, and they are lit by the same place. Such
a page is less than half the work of an ordinary one. Upright phones and tablets have pictures of their own (`--tall`).

```bash
python3 studio/places/make.py lion-1 --try      # a quick look at a place, in studio/places/.built/try
python3 studio/places/develop.py lion-1 --proof # the same, with its haze and contrast
python3 studio/places/make.py lion-1            # the whole thing, about five minutes
python3 studio/places/develop.py lion-1         # small files for the app, in public/places and src/data/places.json
python3 studio/places/make.py lion-1 --tall && python3 studio/places/develop.py lion-1-tall    # the same for upright screens
```

The recipes are in `studio/places/recipes`, one short function for every page. The very first place, the town square of the red bus,
has scripts of its own: `studio/places/town.py` and `plates.py`. `studio/places/kit.py` has the skies, the ground, the
grass, the water and everything else they are made of. The scans are fetched the first time they are needed.

## Pages that are made like a film

The first page of the space book is no longer a pop-up. It is a film set that the reader stands in: a launch site of its true size,
an astronaut, a robot, and a rocket that is flown by its engines. The book opens, and the page opens into it (`src/film`).

- What never changes was drawn once by a path tracer, all round the camera and with the full range of light. The camera can turn and
  zoom but not walk, so it always fits exactly. The light of the engines was drawn separately, and is added as they burn.
- Everything that is alive is drawn live, in the same light: `Pip.ts` keeps her feet on the ground and her hands on what she holds,
  light goes into her skin and comes out redder (`skin.ts`),
  `Bot.ts` balances on one wheel, `Rocket.ts` flies by thrust and weight, `Smoke.ts` is lit from six sides, and puddles
  show whoever is there. `Darkroom.ts` develops it all like film.
- `Launch.ts` is the director: who does what, when, and what the camera makes of it. `Projector.ts` fades films in over the book.
- `Film.ts` is what they all have in common. `PadFilm.ts` is for pages with a rocket on its pad (`Launch.ts`, `Countdown.ts`), and `SpaceFilm.ts` for
  pages out in space (`Orbit.ts`, `Homeward.ts`). There is no plate there: `Heavens.ts` works out the light on the Earth, Mars, Saturn and its rings,
  and the stars are really all round us. `MoonWalk.ts` is on the ground again, with a sixth of our weight.
- `BusStop.ts` is a street in an old town. `Vehicle.ts` drives anything on wheels: its front wheels follow the road, the back ones are pulled along, and
  the body dips and leans on its springs. `Coat.ts` is fur, `Bunny.ts` hops as high and as long as its weight allows.
- `RiverSide.ts` is a quay on a river, with a viaduct (`river.ts` has its measures). In `Train.ts` steam pushes the rods, the rods turn the wheels, and the wheels
  slip before they grip. `Boat.ts` lets the wind decide where the sails are, `Wake.ts` is what it leaves behind on the water, and `Bear.ts` rides a scooter
  (`Scooter.ts`) that leans just as far as its speed and its bend ask for. `Plate.ts` moves the reflections in the water.
- `Digging.ts` is a building site (`works.ts` has its measures). `Soil.ts` is loose earth: it can be cut, poured and tipped, it slides wherever it is too
  steep, and none of it is ever lost. `Fall.ts` and `Clods.ts` are the earth on its way down. `Digger.ts` works out how long its rams have to be to hold
  the bucket where its driver wants it, `Dumper.ts` bends in the middle and goes home in its own tracks, and `Mixer.ts` pours when somebody hangs on its lever.
- `OnItsWay.ts` is a square after a thunderstorm (`square.ts` has its measures). `FireEngine.ts` works out how far its ladder has to turn, rise and slide out to
  bring the cage somewhere. In `Hose.ts` every slice of the water flies by itself, and `Rainbow.ts` is where it is because of the sun behind us. `Copter.ts` can
  only go somewhere by leaning that way, and whoever hangs on its winch swings. `PoliceCar.ts` knows what a handbrake is for. The lamps on the roofs
  (`Beacon.ts`) never flash more than three times a second. `Leaves.ts` lie still until a wind gets under them.
- `Goodbye.ts` is an airfield in the evening (`airfield.ts` has its measures). `Biplane.ts` stands on its wheels until it is fast enough, and leans into a bend as far as
  its speed asks for. The cloth of `Balloon.ts` lets the sun through, and glows when the burner is on. `Windsock.ts` says where the wind comes from. No scan and no
  photograph went into this page: its sky, its meadow and its machines are all made by the scripts below.
- [Wake Up, Sun!](studio/shots/farm-plates.md) pairs generated farm pictures with short silent films.
  `src/film/Farm.ts` prints the picture on the turning sheets and handles taps and narration. Each animal has its own
  idle movements and responses. The horse runs behind the piglet in one wide shot that replaces the individual films
  for a few seconds. Tap the horse again to follow it. `FarmTake.ts` uses the playback clock for contact sounds.
  The browser uses the same resolution on phones and computers. Open [the farm](http://localhost:5199/#sun) to try it.
- [One, Two, Splash!](studio/shots/sea-plates.md) is made the same way, under and above the sea. The first page opens in the ocean:
  the camera starts by the reef, below the whale, and comes up to the surface as she blows. The page is a sharp photograph, and only
  a small piece of it around each animal is ever filmed. Everybody has a film for when nobody touches them and another one for a tap,
  and every film begins and ends on the photograph, so anything can follow anything. Sunlight (`SeaLight.ts`) and drifting specks
  (`SeaDust.ts`) are worked out live and take no space. `SeaReel.ts` plays the films, `CutOut.ts`
  cuts out whoever passes in front of others, `seaLayout.ts` has the places and `seaCues.ts`
  the sounds. Open [the sea](http://localhost:5199/#sea) to try it.
- [What Colour Is Coco?](studio/shots/coco-plates.md) has one photographed chameleon that is every colour. Coco was only ever photographed and filmed in pale
  skin. The colours are small soft pictures of what a coloured skin does to the light (`tint-*.webp`), and `CocoSkin.ts` puts them on live, in a wave from
  the nose to the tail. The lower half of each of Coco's films says which spot of the resting skin every point belongs to, so stripes and scales keep their colour
  while Coco waves. Everybody who is tapped, or named in the story, lends Coco a colour. `Pollen.ts` drifts through the light and swirls away from a tap.
  `PhotoPage.ts` is what this book and the sea share. Open [the garden](http://localhost:5199/#coco) to try it.
- [The Lion and the Mouse](studio/shots/lion-plates.md) is made of photographs like the sea. `lionLayout.ts` has the places, `lionCues.ts` the sounds, and `PhotoPage.ts` is what these books share. Open [it](http://localhost:5199/#lion) to try it.
- [The Tortoise and the Hare](studio/shots/hare-plates.md) is made of photographs like the sea. `hareLayout.ts` has the places, `hareCues.ts` the sounds, and `PhotoPage.ts` is what these books share. Open [it](http://localhost:5199/#hare) to try it.
- `src/data/files.ts` lists the film pages. The farm, the sea, Coco's garden, the lion's savannah and the hare's race (`NATIVE_BOOKS`) keep their films on a software renderer. Other 3D films
  switch to pop-ups. With WebGL disabled entirely, `src/app/NativeShelf.ts` shows these three covers, their scenes and a sliding page turn.

```bash
export FOUND=studio/places/.found           # the models in THIRD-PARTY.md, each with a model.glb: a-suit, a-glove11, a-helmet11, a-headd, a-complex, a-sls, a-wheelbot, a-marte, m-lander, m-wheel, m-hubble, m-saturn and m-saturn2,
                                            # a-train, a-sailboat and a-scooter, a-excavator, a-dump and a-mixer, a-devine and a-police,
                                            # and npm-globe, which is the package three-globe
# Pip: her head and its expressions, the cap round it, skin and eyes and lashes, the folds of her suit, her boots, and then all of it on one skeleton
python3 studio/shots/head.py <microsoft-rocketbox> made/pip/head.blend && python3 studio/shots/cap.py made/pip/head.blend made/pip/cap.blend
python3 studio/shots/face.py <microsoft-rocketbox> made/pip/cap.blend made/pip/face.blend && python3 studio/shots/cloth.py made/pip && python3 studio/shots/boots.py made/pip
python3 studio/shots/pip.py <microsoft-rocketbox> made/pip made/pip.glb      # and bot.py, rocket.py, smoke.py, sound.py
python3 studio/shots/evening.py made/evening.exr 8192                       # the sky over the airfield, and then the airfield itself
python3 studio/shots/airfield.py made/air/plate.exr 4104 2972 56 --plate --sky=made/evening.exr    # and --around
python3 studio/shots/biplane.py made/cast/biplane.glb 2048 && python3 studio/shots/basket.py made/cast/basket.glb 1024
python3 studio/shots/launch.py made/shot/plate 4104 2356 56 --plate # and --near, --pool, --fire, --high, --around
python3 studio/shots/print.py made/shot public/films/space-1/full   # and .../small .5 for phones
node studio/shots/pack.mjs made public/films/space-1 pip bot rocket
node tools/dev/shot.mjs strip.png --film=space-1 --tap=rocket --at=1,3,6,10,14     # pictures of a scene (needs `npm run dev -- --port 5199`)

# the other pages. Everybody who is on more than one of them is in public/films/cast
python3 studio/shots/countdown.py made/night/plate 4104 2850 48 --plate  # and --near, --fire, --high, --around; print it with --night --stars --haze=.03,.042,.075
python3 studio/shots/tubes.py made/tube.glb                                # five tubes that glow one after the other
python3 studio/shots/moon.py made/moon/plate.exr 4104 2888 40 --plate      # and --near, --around; print it with --night --black --haze=0,0,0 --far=9e9
python3 studio/shots/rover.py made/rover.glb && python3 studio/shots/pack.py made/pack.glb && python3 studio/shots/alien.py made/alien.glb
python3 studio/shots/ship.py made/rocket.glb made/ship.glb && python3 studio/shots/telescope.py made/telescope.glb && python3 studio/shots/asteroid.py made/asteroid.glb
python3 studio/shots/heavens.py public/films                               # planets, rings and the Milky Way
python3 studio/shots/town.py made/town/plate.exr 4104 2972 26 --plate      # and --pool, --around; print it with --flat --black --haze=.62,.66,.74 --far=1500 --quality=92 --dry=.49,.66,.16,.38
python3 studio/shots/bus.py made/bus.glb && python3 studio/shots/traffic.py made/signal.glb && python3 studio/shots/suitcase.py made/suitcase.glb
python3 studio/shots/river.py made/river/plate.exr 4104 2972 26 --plate    # and --pool, --around; print it like the town, without --dry
python3 studio/shots/train.py made/train.glb && python3 studio/shots/boat.py made/boat.glb && python3 studio/shots/scooter.py made/scooter.glb && python3 studio/shots/bear.py made/bear.glb
python3 studio/shots/works.py made/works/plate.exr 4104 2972 72 --plate    # and --pool, --around; print it like the river
python3 studio/shots/digger.py made/digger.glb && python3 studio/shots/dumper.py made/dumper.glb && python3 studio/shots/mixer.py made/mixer.glb && python3 studio/shots/soil.py made
python3 studio/shots/square.py made/square/plate.exr 4104 2972 30 --plate  # and --pool, --around; print it like the river
python3 studio/shots/engine.py made/engine.glb 3072 && python3 studio/shots/copter.py made/copter.glb && python3 studio/shots/police.py made/police.glb
python3 studio/shots/bunny.py made/bunny.glb                               # grown with flesh.py, which is there for every animal
python3 studio/shots/prop.py wooden_crate_02 made/crate.glb --tall=.46     # any scan from Poly Haven
```

## Real animals and people

Most of the characters began as something real: a scan of an animal in a museum, a model made by an artist who gives it away, or
one of the people of Microsoft's Rocketbox.

```bash
python3 studio/tame.py frog model.glb           # poses it, makes it simpler and remembers its colours: studio/found/frog.npz
npm run models -- frog-green                    # gives it a coat, living eyes and a few strong bones
node tools/dev/film.mjs frames wolf:2:baker --port=5203   # films a scene, to check how somebody moves
```

- `studio/beasts.py` says how each of them stands, and gives a skeleton to those that came without one.
- `studio/pelt.py` turns one into a character: paint, fur, bare skin, eyes. The characters are in `studio/cast`: `alive.py`,
  `meadow.py`, `wild.py`, `folk.py` and part of `fable.py`.
- People are posed by saying where their hands and feet go (`Folk.reach` and `Folk.step` in `studio/cast/folk.py`), so a hand
  closes round a crook, a rung or a hose.
- What is real does not squash, hop or turn somersaults, and paper stars and hearts stay out of real places
  (`src/scene/Show.ts`).

Use only work whose maker allows it, and write their name in [THIRD-PARTY.md](THIRD-PARTY.md).

## How everybody moves

Nobody slides, and hardly anything is a fixed animation. The app works out every step as it happens, from what the real thing does.

- **Animals** have their real joints. `src/core/gaits.ts` knows how tall, quick and springy each kind is, and how it changes from a
  walk to a trot to a gallop as it hurries. `src/core/walker.ts` puts each foot down in one place and keeps it there,
  `src/core/legs.ts` bends the leg to reach it, and `src/scene/Carriage.ts` moves the back, shoulders, neck, ears and tail along.
- **People** move the way real people did when they were recorded: `studio/motion.py` turns the recordings of Rocketbox into
  `src/data/motion.json`. `src/scene/Person.ts` blends them by speed, keeps the feet on the ground, and plays gestures.
- **What swims** has its own stroke (`src/core/strokes.ts`). Crabs go sideways on eight legs, and the ladybird on six, three at a time
  (`src/scene/Scuttler.ts`). The snail reaches forwards and hauls its shell after it (`src/scene/Crawler.ts`).
- **Vehicles** sit on springs and steer (`src/core/chassis.ts`), and a scooter leans into its bends. Helicopters, planes, boats and balloons have weight
  (`src/core/craft.ts`): they tip to go forwards, bank or heel in a turn, and rock when they stop.
- `studio/frames.py` says where the joints of each kind of skeleton are. `studio/stance.py` lets an animal that was scanned sitting
  or lying down stand up.

```bash
node tools/dev/walk.mjs strip.png dog,cat --speed=0.5,1.2,2.5    # film strips from the side (needs `npm run dev -- --port 5199`)
```

## How it stays quick

- Each character is one mesh with one material, face and all. Repeated scenery is drawn in one go.
- Models and pictures go to the graphics chip one per frame (`src/core/print-queue.ts`), before the page they belong to is
  turned.
- `src/core/tempo.ts` keeps laptops cool. It decides when the next picture is due: 60 a second while a page turns or the
  bookcase scrolls, 30 while everybody only breathes and looks about, and none at all once nobody has touched anything for
  a while (15 seconds at the bookcase, 30 in a book). A minute later the music stops too, so that the computer can go to sleep.
- `src/core/pace.ts` chooses the look. It steps down if the device cannot keep up, and also if the graphics chip needs more
  than 12 ms for a picture (`src/scene/strain.ts`), because that makes a laptop hot however smooth it is: first a softer
  picture with thinner fur, then no lens effects, then simpler shadows and no fur. Add `?look=0` (everything) to `?look=3`
  (plainest) to the
  address to choose for yourself.
- The light of the sky is worked out again only when it has visibly changed (`Stage.ts`), because that is dear.
- For the 3D pop-ups, a computer without a graphics chip gets smooth models in a softer picture, without surfaces, fur or reflections
  (`drawing.byHand` in `src/scene/matter.ts`).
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
Music. The photorealistic edition follows the method of
[Squirrel View](https://github.com/Zambrini/squirrel-view-opus-5-6) by Zambrini (see [THIRD-PARTY.md](THIRD-PARTY.md)). The
pictures of the first edition, in `art/paper-edition`, were made with Muse.

## License

The code and the words of the stories are under the [MIT License](LICENSE). The pictures and recordings have their own
terms, in [ASSETS.md](ASSETS.md).
