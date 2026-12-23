# The launch film

Sixty-three seconds, 1920 by 1080, 60 frames a second. Everything on screen is the app's own scenes and characters, shot in a
browser by a small film studio in `core.js`: a cinema camera with real depth of field, clay lettering, and words that appear
as they are spoken. All of it is cut to 120 beats a minute, so every half second is a beat.

| Seconds | File | What happens |
| --- | --- | --- |
| 0 to 12 | `shots/flat.js` | A pencil drawing on a flat page swells, tears, and the farm bursts out |
| 12 to 16 | `shots/title.js` | The name falls out of the sky, one letter to a note |
| 16 to 25.4 | `shots/worlds.js` | One book, four worlds, a page turned on every bar, and a rocket that fills the picture with smoke |
| 25.4 to 38 | `shots/tablet.js` | The smoke blows away. Tap, turn, and read along |
| 38 to 42 | `shots/advert.js` | No adverts, nothing to buy, just stories |
| 42 to 50 | `shots/numbers.js` | 15 stories, 75 worlds, 253 friends |
| 50 to 63 | `shots/night.js` | Goodnight, the end card, and one last pop |

The rocket was given one more bar after the rest was finished, so the shots after it still count from the old beginning: their
own clocks are two seconds behind the film's (`LATE` in `smoke.js` and `mix.py`). `shoot.mjs` always uses the film's clock.

## Make it again

```bash
python3 film/props.py                                    # the clay alphabet, the hand, the tablet, the smoke and the billboard
npx vite --port 5199 &
node film/stills.mjs shelf sun sea coco bus night hare grapes wolf lion wind dino fire space seed feel   # 75 pages and the bookcase
node film/shoot.mjs /tmp/film --at=8.5,14.9,46 --scale=0.5     # a few frames, to have a look
node film/shoot.mjs /tmp/film                                  # every frame, about an hour and a half on four cores
python3 film/mix.py /tmp/film.wav
ffmpeg -framerate 60 -i /tmp/film/f%05d.jpg -i /tmp/film.wav -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart popalong.mp4
```

Shots can be filmed at the same time: give each its own `--from` and `--to`. Never split a shot in two, because everybody
sways out of step with the other half. Do not edit the project while the cameras roll, because the page reloads.

## The vertical film

`--tall` makes a second film for phones, 1080 by 1920 and 61 seconds long. It is not a crop. It opens the books the way a
phone does, with narrower pages and taller scenery, and every shot is staged again: the name is stacked, the tablet is a
phone showing the app's real words and buttons, and the wall of 75 is seven columns of bricks. In the code, `pick(wide, tall)`
holds the two versions of anything that differs.

The story starts two seconds in, and the last half second melts into the first frame, so that it can play round and round.
Words stay out of the way of the buttons that video apps draw at the top, at the bottom and down the right.

```bash
node film/stills.mjs --tall shelf screen-coco-2 screen-lion-3 sun sea coco bus night hare grapes wolf lion wind dino fire space seed feel
node film/shoot.mjs /tmp/tall --tall
python3 film/mix.py /tmp/tall.wav --tall
ffmpeg -framerate 60 -start_number 120 -i /tmp/tall/f%05d.jpg -loop 1 -framerate 60 -t 0.5 -i /tmp/tall/f00120.jpg -i /tmp/tall.wav \
  -filter_complex "[0]settb=1/60[film];[1]settb=1/60[first];[film][first]xfade=fade:duration=0.5:offset=60.5,format=yuv420p[v]" \
  -map "[v]" -map 2:a -t 61 -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 256k -movflags +faststart popalong-vertical.mp4
```

## Sound

`sound/` has the raw score and narration, made with ElevenLabs in the same voice as the books. `mix.py` splices the two
takes of the score on the beat, ducks it under the voice, and makes the booms, rips and risers from scratch. The terms in
`ASSETS.md` apply.
