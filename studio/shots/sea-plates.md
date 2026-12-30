# One, Two, Splash!

The counting book is five photographs of the sea in which everybody has a film of their own. The photographs were made with Google Flow, the films on a Mac from those photographs. All the animals and their movements are synthetic. The words, voices, sounds and the counting lesson are the ones the book always had.

## Playing the book

Start `npm run dev -- --port 5199` and open [the sea](http://localhost:5199/#sea). The first page opens in the ocean: a humpback whale swims up from the deep, and the story begins on her way, so that she blows when it says "Whoosh!" Touch her again and she leaps. Every animal can be touched at any time, also while others are busy. Touch the open water for bubbles. Find everybody on a page, and they all perform together.

## Making a page

- Start with the landscape. Everything else is an edit of it, so that nothing else in the picture changes: the page before it begins, and the highest moment of every action (the blow, the leap, claws in the air, the open chest, five fish above the water). Model: Nano Banana 3 at 2K, 2720 × 1530. Measure every edit against the landscape before using it. Outside the animals the difference should be about 1 of 255.
- `plate-ANIMAL` is the landscape in which only one animal has moved. It is cut from the edit with soft edges, so that neighbours stay where they are.
- Film each action in two halves with MiniMax H3 FL2VA in MLX: from the landscape to the highest moment, and back. The photograph in the middle is what makes the spray, the spines and the gold look real. Settings: 8-bit pruned transformer, Qwen 8-bit, the v4 step 600 turbo adapter and four inference steps. The boxes below are pixels of the 1920 × 1080 landscape. Everything that is not at rest starts and ends on a photograph, so any film can follow any other.
- Develop the takes: twice the size with [Real-ESRGAN general x4v3](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0), the photograph itself wherever nothing moves, and a slow correction of colour towards the photograph at either end. Join the halves and drop the picture they share.
- Somebody who passes in front of others, or in front of moving water, is cut out: the film is twice as high, with the picture above and its outline, white on black, below. `src/film/CutOut.ts` puts the two together on the graphics chip, so whatever is behind them goes on moving. Without a graphics chip the whole upper half is shown.
- The longer journeys (jellyfish, and the fish at rest) are made afterwards. Whatever is different from the photograph without anybody is moved along a path and put back into the empty water, so even veils and fins stay see-through.
- An animal in front of moving water never gets a rectangle. The dolphin is cut out sharply against the sky and with a wide, soft piece of water on the sea, and that water gets the colour of the page.
- Splashes come out of the film model as woven nets. The fish leap in the film, but their water comes from two photographs: the column under a fish that has just come out, and the crown around one that has just dived in. They rise, fall back and fade.
- An animal that goes under and comes up again is filmed in separate shots with an empty sea in between. In one shot, the model lets a second animal come up while the first is still diving.
- A cut-out film always covers the still animal in the photograph, in the sky and on the water, even where the film animal has moved away. `overlay.py` measures how much is left of it (at most 3 of 255 steps).
- Shots are made faster with true in-between pictures that follow the motion. Blending two pictures shows everything twice.
- Big bubbles come out of the film model as white lumps. They keep the shape and the way that they have in the film, but are drawn as clear bubbles with a bright rim.
- Everybody who is cut out shares one connection to the graphics chip. Android browsers allow a page about eight, and take the oldest away.
- The evening sea is one film across the whole page. Only its two big waves are filmed. A gentle swell, small at the horizon and wide in front, moves all of it, and the glints of the sun come and go in gold.
- The same net, which repeats every four pixels, also turns up in fine ripples and bubbles. It is searched for in every film and taken out by its own frequencies, so that everything else stays sharp.
- Animals of one kind each have a `pace` of their own in `src/film/seaLayout.ts`. Otherwise they all move in step.
- A film has to say what its colours are: BT.709 with the sRGB curve, limited range, also in a `colr` atom of the MP4. Without it browsers show the film up to 10 of 255 brighter than the photograph around it. `tests/unit/sea.test.ts` checks this for every film.
- Look for what does not belong before a film goes into the book: a second claw, slivers that come off a jellyfish, streaks at the edges, pearls falling through wood. Cover it with the photograph, play the good half backwards, or film it again.
- Export silent 24 fps H.264 MP4 and VP9 WebM to `public/films/sea-N/full/`: 1280 × 720 for the whole page, and the size of the box for one animal. `tall.webp` is the landscape in the middle of a much taller picture, for upright screens.
- The boxes, the touch areas and the words that set somebody off are in `src/film/seaLayout.ts`, the sounds in `src/film/seaCues.ts`. Time the sounds against the film, not against the prompt.

## Cover

One single real photograph for the cover of a toddler's picture book, vertical 9:16, by a National Geographic photographer. An over-under split shot in the open tropical ocean on a bright sunny morning. The whole UPPER HALF of the picture is only wide open soft blue sky with a few thin golden clouds, empty, kept free for a title. All the action is in the LOWER HALF. In the middle, at 66 percent down from the top, a happy young humpback whale leaps up out of the sea, head and white-grooved throat and both long white fins out of the water, body turned towards us, friendly dark eye clearly visible, the tip of its nose no higher than 53 percent down from the top, surrounded by one huge joyful sparkling white SPLASH with drops of water flying in the sunlight. The curved waterline crosses the picture at 80 percent down. Under the water, in clear turquoise light with sun rays, one real green sea turtle at the lower left and three little bright orange fish in a row at the lower right, all looking up at the splash, all complete and well inside the picture. Everything sits comfortably inside the frame with room at both sides. Joyful, fresh, luminous, crisp, readable even as a tiny thumbnail. Exactly one whale, one turtle, three orange fish. Natural anatomy, real water, real photograph. No illustration, no CGI look, no text, no letters, no border.

Then: Same photograph with the camera pulled back and tilted up, so that the whole scene sits lower and there is more empty sky for a title. The horizon is now at 70 percent down from the top. The tip of the leaping whale's nose is at 57 percent down from the top, the whale is a little smaller but still the big star in the middle, with an even bigger, more joyful sparkling white splash all round it. The curved waterline is at 84 percent down. The sea turtle at the lower left is a clear fresh green, green shell and green flippers, and the three orange fish at the lower right are a bit bigger, all fully visible between 86 and 97 percent down. Everything above 55 percent is only soft blue morning sky with thin golden clouds. Real photograph, no text.

## sea-1: One big whale

### Main frame

One single real photograph by a National Geographic underwater photographer, horizontal 16:9. A breathtaking over-under split shot in the open tropical ocean, taken with a dome port half in and half out of the water, 16 mm lens at f/11, everything crisp. The softly curved natural waterline crosses the whole picture 38 percent down from the top. ABOVE the water: clean open morning sky, soft blue with a few thin golden clouds, calm sparkling open sea to the horizon, no land. BELOW the water: luminous clear turquoise to deep cobalt blue ocean with long shafts of sunlight fanning down. ONE enormous gentle humpback whale floats just under the surface in the middle of the picture, whole body visible from nose to tail flukes, about 60 percent of the picture width, head on the RIGHT, seen from the side and slightly from the front, tail receding to the left into the blue. The very top of its back and its blowhole just break the surface. Its kind dark eye is clearly visible and looks at us, throat grooves, little bumps on its nose, long white pectoral fin hanging down, rippling sunlight patterns dancing on its grey skin. No spout, no splash yet. At the bottom edge, close to the camera, a sunlit coral reef ledge: at bottom LEFT, 16 percent from the left edge and 76 percent down, one big bright orange-red five-armed starfish lying on the ledge; at bottom RIGHT, 85 percent from the left edge and 76 percent down, one giant clam half open with wavy electric blue and violet lips. The bottom CENTRE is just soft sand and low coral in shadow, empty. Clear blue water between all three. Exactly one whale, one starfish, one clam, no other animals, no fish, no people, no boat. Natural anatomy, natural light, real water, real photograph. No illustration, no CGI look, no text, no border.

### Before the page begins

Keep this exact photograph: same camera, same lens, same sky, same reef ledge, same orange starfish, same giant clam, same sand, same colours and same light rays, all in precisely the same positions. Change only the whale: the whale is now far away and deep down in the blue distance, small, about 14 percent of the picture width, a soft blue hazy silhouette of the same humpback seen in the open water left of centre at 40 percent from the left and 60 percent down, swimming towards us and upwards with its long fins spread. The water where the large whale was is now empty clear blue ocean with sun rays, and the sea surface above is unbroken, no back and no fin at the surface. Real photograph.

### The highest moment of the blow

Keep this exact photograph: same camera, same lens, same framing, same sky, same waterline, same whale in the same place and pose, same reef, same orange starfish, same giant clam, same light. Change only one thing: the whale is breathing out. From the blowhole on top of its head, right above its eye, where the top of the head just breaks the surface, a real whale blow shoots straight up into the air: a bushy, heart-shaped fountain of dense white water spray, thousands of separate sharp white droplets and streaks of water frozen by a very fast shutter, brilliant white and clearly visible against the blue sky, narrow at the bottom and wide at the top, with drops falling off its edges. The whole fountain fits in the sky and ends well below the top edge of the picture, with clear blue sky above it. Little splashes and rings on the sea around the blowhole. It is water, not light: no glow, no sunbeam, no haze, no lens flare. A real wildlife photograph.

### The highest moment of the leap

Keep this exact photograph: same camera, same lens, same framing, same sky, same horizon, same waterline height, same reef ledge, same orange starfish, same giant clam, same sunbeams under water, same light. Only the whale has moved: the same humpback whale is leaping up out of the sea, seen a little further away so that it fits. Its body stands steeply in the middle of the picture, leaning to the right: head, long grooved white throat and both long white fins are up in the air against the sky, water streaming off them in white curtains, while the lower half of its body and its broad tail fluke are still under water, clearly visible in the blue below the surface, driving it upwards. The tip of its nose is well below the top edge of the picture, with blue sky above it: nothing is cut off. A ring of white splashing water where it breaks the surface, and a trail of silver bubbles under water behind it. Starfish and clam are not covered. Correct humpback anatomy, one single whale, crisp real skin with barnacles. A real wildlife photograph, very fast shutter, every drop sharp.

### The leap, with the horizon of the page

Keep this exact photograph, the same leaping whale, the same splash, the same reef, starfish and clam. Change only the height of the sea: raise the horizon and the waterline together, so that the horizon is a straight line exactly one quarter of the way down from the top edge of the picture, and the wavy waterline runs just below it, a third of the way down from the top. Make the whale smaller to match, about three quarters of its size, and further up, still leaping steeply out of the water in the middle, with its nose just below the top edge and not cut off, half of its body in the air and its lower body and tail fluke visible under water. The starfish, the clam and the reef do not move or change at all.

### Starfish and clam

Keep this exact photograph: same camera, same lens, same framing, same sky, same waterline, same whale in the same place and pose, same reef, same corals, same light. Only two animals have moved. 1) The orange starfish is still in the same place on the same rock, same size and colour, but it waves: its top arm and its upper right arm are lifted off the rock and curl up and outwards in a lively wave, showing their pale undersides with rows of tiny tube feet; its other three arms still hold on to the rock. 2) The giant clam is still in the same place, same size, but it has snapped shut: its two heavy, wavy, ridged shell halves are closed tightly together in a zigzag line, no blue lips visible any more, and a burst of round silver air bubbles rises up from it through the water. A real underwater photograph, sharp everywhere.

### Without the whale

Remove the whale completely. Where it was there is only clear blue open water with the same soft shafts of sunlight. Keep everything else in this photograph exactly the same: same camera, same sky, same waterline, same reef, same orange starfish, same giant clam, same light.

### In the middle of a stroke

Keep this exact photograph: same camera, same lens, same framing, same sky, same waterline, same sun rays, same reef, same orange starfish, same giant clam, same humpback whale in the same place at the same size with the same head, same eye and same skin markings. Only the pose of her swimming stroke changes, one second later in the same stroke: her tail stock is bent and her tail flukes are swept clearly upward, close under the surface, seen from below. Her long near pectoral fin is swept forward and raised, pointing forward to the lower right instead of backward. Her far fin is swept back. Her body is arched slightly. Real wildlife photograph, natural anatomy, one whale, two pectoral fins, one tail with two flukes. Nothing else changes.

### Far away

Keep this exact photograph: same camera, same framing, same sky, same waterline, same sun rays, same reef, same starfish, same giant clam. Add only one thing: far away in the open blue water, in the middle of the picture, half way between the waterline and the sea floor, the humpback whale swims past in the distance. She is seen exactly from the side with her head to the LEFT and her tail to the right, small because she is far away, only about one sixth of the picture width long, softened and tinted blue by the water in between, tail flukes swept down in mid stroke, one long white pectoral fin visible. Real underwater wildlife photograph, natural anatomy, exactly one whale. Nothing else changes.

### Films

**spout-a**: `1` to `1-spout`, box 860, 0, 1340, 480, 480 × 480, 1.6 s, seed 2083.
Locked wildlife documentary shot of the sea surface above a humpback whale. The whale breathes out: from its blowhole at the waterline one quick powerful burst of dense white water spray shoots straight up and opens into a bushy fountain of sharp white droplets against the blue sky. It is water, not light. Small waves roll past. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**spout-b**: `1-spout` to `1`, box 860, 0, 1340, 480, 480 × 480, 2.3 s, seed 2083.
Locked wildlife documentary shot of the sea surface above a humpback whale. The white fountain of spray stops rising, the droplets hang for a moment, fall back into the sea as white rain and drift away to the left, and the sky is clear and blue again. It is water, not light. Small waves roll past. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**swim-a**: `1` to `1-swim`, box 0, 220, 1920, 940, 1280 × 480, 2.3 s, seed 2083.
Locked over-under wildlife documentary shot in the open tropical ocean. A real humpback whale swims: with one slow strong stroke her tail flukes sweep upward, her back arches and she sinks a little deeper below the surface, her long white pectoral fins scull through the water. Small waves roll along the waterline in front of the lens and rock softly, sunlight glitters on the open sea, shafts of sunlight sway under water, nets of light slide over her back. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**swim-b**: `1-swim` to `1`, box 0, 220, 1920, 940, 1280 × 480, 2.3 s, seed 2083.
Locked over-under wildlife documentary shot in the open tropical ocean. A real humpback whale swims: with one slow strong stroke her tail flukes sweep downward, her back straightens and she rises gently until it breaks the surface again, her long white pectoral fins scull through the water. Small waves roll along the waterline in front of the lens and rock softly, sunlight glitters on the open sea, shafts of sunlight sway under water, nets of light slide over her back. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**leave**: `1-swim` to `1-empty`, box 0, 220, 1920, 940, 1280 × 480, 2.9 s, seed 2083.
Locked over-under wildlife documentary shot in the open tropical ocean. A real humpback whale sweeps her huge tail flukes down in one powerful stroke and swims away to the right: her whole long body glides past the camera under water, head first, then her fins, then her tail, and leaves the picture at the right edge. Behind her only the empty blue ocean remains, with a few bubbles and swirls in the water. Small waves roll along the waterline in front of the lens and rock softly, sunlight glitters on the open sea, shafts of sunlight sway under water, nets of light slide over her back. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**far-a**: `1-empty` to `1-far`, box 0, 440, 1920, 760, 1344 × 224, 1.6 s, seed 2083.
Wildlife documentary shot in clear blue open ocean. Empty water at first. Then, far away in the blue haze, a humpback whale swims into the picture from the right edge and glides smoothly to the left with slow beats of her tail until she is in the middle. She is small and soft and blue because she is far away. Shafts of sunlight sway slowly. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**far-b**: `1-far` to `1-empty`, box 0, 440, 1920, 760, 1344 × 224, 1.6 s, seed 2083.
Wildlife documentary shot in clear blue open ocean. Far away in the blue haze a humpback whale glides smoothly to the left with slow beats of her tail and leaves the picture at the left edge. Only empty blue water remains. She is small and soft and blue because she is far away. Shafts of sunlight sway slowly. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**return**: `1-enter` to `1`, box 0, 220, 1920, 940, 1280 × 480, 2.9 s, seed 2083.
Locked over-under wildlife documentary shot in the open tropical ocean. Only the head of a real humpback whale is in the picture at first, at the left edge, under water. She swims steadily to the right into the picture: her head, her long white fins, her whole long body and at last her tail glide in from the left edge, she keeps her size, stays under water, slows down, spreads her fins, rises gently until her back breaks the surface, and stays in the middle of the picture. Small waves roll along the waterline in front of the lens and rock softly, sunlight glitters on the open sea, shafts of sunlight sway under water, nets of light slide over her back. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**clam-rest**: `1` to itself, box 1408, 584, 1856, 1064, 448 × 480, 2.3 s, seed 2083.
Close-up under water of one real giant clam with electric blue and violet wavy lips on a coral reef. It breathes: its blue lips ripple strongly in a wave from left to right and back, the two shells close halfway and open wide again. The corals do not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**starfish-rest**: `1` to itself, box 160, 740, 608, 1060, 448 × 320, 2.3 s, seed 411.
Close-up under water of one real orange-red starfish on a sunlit coral rock. It is alive and moves slowly on the spot: a gentle wave runs round the star, one arm after the other bends a little sideways, its tip lifts slightly and lies down again. Under the tips it is pale cream with tiny white tube feet, bright in the sunlight, nothing on it is dark or black. The rock does not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**clam-a**: `1` to `clam`, box 1408, 584, 1856, 1064, 448 × 480, 1.6 s, seed 2083.
Close-up under water of one real giant clam with electric blue and violet wavy lips on a coral reef. It snaps its two heavy ridged shells shut, the blue lips pull inside, and a burst of silver bubbles pops out and wobbles upwards. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**clam-b**: `clam` to `1`, box 1408, 584, 1856, 1064, 448 × 480, 2.3 s, seed 2083.
Close-up under water of one real giant clam with electric blue and violet wavy lips on a coral reef. It is tightly shut, the last silver bubbles wobble upwards. Then the shells open wide and the shimmering blue lips unfold. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**starfish-a**: `1` to `starfish`, box 160, 740, 608, 1060, 448 × 320, 1.6 s, seed 2083.
Close-up under water of one real orange-red starfish on a sunlit coral rock. It lifts its top arm and its upper right arm off the rock and curls them up in a lively wave, showing hundreds of tiny pale tube feet. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**starfish-b**: `starfish` to `1`, box 160, 740, 608, 1060, 448 × 320, 1.6 s, seed 2083.
Close-up under water of one real orange-red starfish on a sunlit coral rock. It waves its two lifted arms once more from side to side, then lays them flat on the rock again, tip last. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

## sea-2: Two green turtles

### Main frame

One single real photograph by a National Geographic underwater photographer, horizontal 16:9, fully underwater in a shallow sunlit tropical lagoon, 20 mm lens at f/11, everything crisp. Luminous clear turquoise water, bright rippling surface high above, long soft shafts of sunlight, dancing net of light on white sand. EXACTLY TWO real green sea turtles swim in open water, both whole bodies visible, beautiful olive-green and honey coloured shells and scaly flippers, gentle dark eyes, friendly faces turned to us. The first turtle is on the LEFT, centre at 27 percent from the left edge and 36 percent down, about 30 percent of the picture width, swimming towards the right with both front flippers spread wide like wings. The second turtle is on the RIGHT, centre at 72 percent from the left edge and 45 percent down, about 27 percent of the picture width, swimming towards the left, front flippers sweeping down. A wide gap of clear blue water between them, they do not touch or overlap. In the foreground, near the bottom centre, at 48 percent from the left and 72 percent down, ONE real golden yellow seahorse stands upright, about 26 percent of the picture height, its tail curled around a single blade of green seagrass, in profile facing left, in perfect focus. Low seagrass and a few soft corals along the very bottom edge, white sand. Exactly two turtles, one seahorse, no other animals, no fish, no people. Natural anatomy, natural light, real photograph. No illustration, no CGI look, no text, no border.

### Greener turtles

Keep this exact photograph: same camera, same water, same light, same sand, same golden seahorse and same poses, all in precisely the same positions. Change only the colour of the two sea turtles so that a small child would call them green at first sight: rich natural mossy green and emerald shells with honey-gold rays, soft sage green skin and flipper scales with pale edges, like real green sea turtles covered in fresh algae sheen in bright sunlight. Real photograph, natural texture.

### Greener still

Recolour both sea turtles GREEN. The shells become vivid leaf green and emerald green with golden-lime streaks. The heads, necks and all flippers become clearly green too: bright moss green scales outlined in pale lime. No brown and no grey left on the turtles. Everything else in the photograph stays exactly the same and in exactly the same place: turtle poses, faces, eyes, the golden seahorse, seagrass, sand, water, light. It still looks like a real photograph of living turtles with natural scale texture.

### Flippers up

Keep this exact photograph: same camera, same lens, same framing, same water, same light rays, same sand, same seagrass and corals, the same two green sea turtles in the same places at the same size with the same shells and the same skin markings, the same golden seahorse. Only their swimming poses change, one second later in the same stroke. The left turtle has beaten both long front flippers down: they now sweep down and back below its body, its head is stretched a little forward. The right turtle has lifted both long front flippers up and out like wings, above its shell, its head turned slightly towards us. The seahorse sways a little to the right with its head tilted down, its tail still curled round the same blade of grass. Real wildlife photograph, natural anatomy, each turtle has two front flippers and two back flippers. Nothing else changes.

### Without the turtles

Remove both sea turtles completely. Where they were there is only clear turquoise open water with the same soft shafts of sunlight and the same distant sand and seagrass behind. Keep everything else exactly the same: same camera, same framing, same surface of the water above, same white sand, same seagrass and corals, same golden seahorse in the same place and pose. No turtles, no shadows of turtles. Real underwater photograph.

### Films

**turtle-1-rest-a**: `2` to `2-swim`, box 72, 196, 908, 728, 704 × 448, 2.3 s, seed 2083.
Under water in a sunlit tropical lagoon, one real green sea turtle. It swims calmly on the spot: both long front flippers sweep down through the water in one slow graceful stroke, its head stretches forward, sunlight ripples on its shell. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-1-rest-b**: `2-swim` to `2`, box 72, 196, 908, 728, 704 × 448, 2.3 s, seed 2083.
Under water in a sunlit tropical lagoon, one real green sea turtle. It swims calmly on the spot: both long front flippers glide up and out again like wings in one slow graceful stroke, sunlight ripples on its shell. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-2-rest-a**: `2` to `2-swim`, box 1036, 262, 1916, 822, 704 × 448, 2.3 s, seed 937.
Under water in a sunlit tropical lagoon, one real green sea turtle. It swims calmly on the spot: both long front flippers lift up and out like wings in one slow graceful stroke, it turns its head towards us, sunlight ripples on its shell. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-2-rest-b**: `2-swim` to `2`, box 1036, 262, 1916, 822, 704 × 448, 2.3 s, seed 937.
Under water in a sunlit tropical lagoon, one real green sea turtle. It swims calmly on the spot: both long front flippers sweep down through the water in one slow graceful stroke, sunlight ripples on its shell. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**seahorse-rest**: `2` to itself, box 816, 576, 1168, 1056, 352 × 480, 2.9 s, seed 2083.
Close-up under water of one real golden yellow seahorse beside a blade of seagrass. It sways to the right with the current, bows its head deeply, sways to the left, lifts its head again; its little back fin flutters very fast all the time and the seagrass bends with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**surface-2**: `2` to itself, box 0, 0, 1920, 240, 1280 × 160, 2.9 s, seed 2083.
Seen from under water, the bright surface of a tropical lagoon ripples and rolls, silver reflections stretch, break and flow, shafts of sunlight flicker. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**grass-2**: `2` to itself, box 0, 800, 800, 1080, 640 × 224, 2.9 s, seed 2083.
Close-up under water of green seagrass and little corals on white sand. A gentle current bends all the blades of seagrass far to the right and lets them swing back to the left. Sand and corals do not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-1-a**: `2-first` to `2-empty`, box 0, 0, 1260, 720, 896 × 512, 2.3 s, seed 2083.
Under water in a sunlit tropical lagoon, one real green sea turtle. It beats both long front flippers down hard like wings, flip, flap, and shoots off: it tilts up steeply and swims straight up to the bright surface in the left half of the picture, gets out of the picture over the top edge with its whole body, and only clear turquoise water and a few bubbles remain. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-1-b**: `2-empty` to `2-first`, box 0, 0, 1260, 720, 896 × 512, 2.3 s, seed 2083.
Under water in a sunlit tropical lagoon, one real green sea turtle. Clear turquoise water at first. Then the turtle dives into the picture from the top in the left half, sweeps down in a wide elegant curve with beating flippers, tilts, slows down and glides into its place, both front flippers spread out and up like wings, its head to the right. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-2-a**: `2-second-swim` to `2-empty`, box 685, 0, 1920, 838, 896 × 608, 2.3 s, seed 937.
Under water in a sunlit tropical lagoon, one real green sea turtle. It beats both long front flippers down hard like wings, flip, flap, and shoots off: it tilts up steeply and swims straight up to the bright surface in the right half of the picture, gets out of the picture over the top edge with its whole body, and only clear turquoise water and a few bubbles remain. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**turtle-2-b**: `2-empty` to `2-second`, box 685, 0, 1920, 838, 896 × 608, 2.3 s, seed 937.
Under water in a sunlit tropical lagoon, one real green sea turtle. Clear turquoise water at first. Then the turtle dives into the picture from the top in the right half, sweeps down in a wide elegant curve with beating flippers, tilts, slows down and glides into its place, both front flippers hanging down, its head to the left. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**seahorse**: `2` to itself, box 816, 416, 1168, 1056, 352 × 640, 2.9 s, seed 2083.
Close-up under water of one real golden yellow seahorse beside a blade of seagrass. It lets go of the grass, bobs a little way straight up, its head always in the picture, bounces down and up again twice like on a spring, its tail uncurls and curls, then it settles back and wraps its tail round the same blade of grass. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

## sea-3: Three red crabs

### Main frame

One single real photograph by a National Geographic wildlife photographer, horizontal 16:9, on a tropical beach at the water's edge in warm morning sun, camera on the sand at crab eye height, 24 mm lens at f/13, everything crisp. EXACTLY THREE real bright red crabs, red all over with glossy shells, eight jointed legs, two strong raised claws and small dark stalked eyes looking at us, stand in a wide row on smooth wet golden sand, whole bodies and all feet visible with soft contact shadows and mirror-like reflections in the wet sand. First crab centre at 18 percent from the left edge and 64 percent down. Second crab centre at 43 percent from the left and 71 percent down, closest to us. Third crab centre at 67 percent from the left and 66 percent down. Each crab is about 19 percent of the picture width, clear gaps of sand between them, no touching. On the right, centre at 87 percent from the left and 50 percent down, ONE old wooden treasure chest with iron bands and a rounded lid, closed, half sunk in dry sand, about 21 percent of the picture width, weathered and real. Behind them a gentle turquoise sea with one small foamy wave rolling in, a clean sky with small soft white clouds, a hint of green palm leaves only at the far top left corner. The lowest sixth of the picture is only smooth wet sand with a few tiny shells. Exactly three crabs, one chest, no other animals, no people, no footprints. Natural anatomy, natural light, real photograph. No illustration, no CGI look, no text, no border.

### The highest moment of the dance

Keep this exact photograph: same camera, same lens, same framing, same sky, same palm leaf, same sea and waves, same wet sand and puddles, same light and shadows. Exactly the same three red crabs in exactly the same three places, same size. Only two things have changed. 1) The three crabs are dancing: each one stands up tall on straightened legs, tilted a little to its left, with BOTH claws stretched straight up high above its eyes and wide open like someone cheering. 2) The old wooden treasure chest stands in exactly the same place, but its rounded lid is now open, tipped back on its hinges, and the chest is filled to the brim with real shining gold coins, a string of pearls and a few red and green jewels, glinting in the sunlight. The front and sides of the chest have not changed. Real gold, no magic glow. The lid is not cut off by the edge of the picture. A real wildlife photograph, sharp everywhere.

### Claws lowered

Keep this exact photograph: same camera, same lens, same framing, same sky, same horizon, same beach, same closed wooden treasure chest, the same three red crabs in the same places at the same size with the same colours. Only small things change, one second later. The left crab leans to the left on bent legs, its left claw lowered and closed in front of its mouth, its right claw a little higher. The middle crab leans to the right on bent legs, its right claw lowered and closed in front of its mouth, its left claw a little higher and open. The right crab crouches a little lower with both claws folded in front of its body. Their reflections and shadows follow them. The foaming wave behind them has rolled further up the beach and spread into a thin lace of white foam on the wet sand. The palm leaf at the top left has swung a little in the wind. Real wildlife photograph, natural anatomy, every crab has two claws and eight legs. Nothing else changes.

### Run off to the sides

Keep this exact photograph: same camera, same lens, same framing, same sky, same palm leaf, same sea and waves, same beach, same closed treasure chest, same light, same shells. The crab in the middle stays exactly as it is, not one pixel different. Only the other two crabs have run sideways, each away from the middle: the left crab is now at the far left of the beach, its whole body and all its legs still completely inside the picture close to the left edge, standing at the same height in the picture and just as big as before, in mid-stride, legs stretched wide, both claws half raised. The right crab has run to the right along the sand in front of the treasure chest and stands below the right end of the chest, at the same height in the picture and just as big as before, in mid-stride, legs stretched wide, both claws half raised. Their reflections and shadows have moved with them. Where they stood before there is only smooth wet sand with the soft reflection of the sky, no footprints. Three crabs in all. Photorealistic, sharp, no text.

### The wave runs up the sand

Keep this exact photograph: same camera, same lens, same framing, same sky, same horizon line, same palm leaf, same beach, same closed treasure chest, same light, same shells. All three crabs stay exactly as they are, not one pixel different, on the same wet sand with the same reflections. Only the sea has changed, as in the same shot taken two seconds later: the small breaking wave has collapsed and has run up the beach as a thin, flat, clear sheet of water with a fine lacy edge of white foam, which ends well behind the crabs and does not touch them. Where the wave was breaking before there is now smooth pale green water, and a new low smooth wave is just rising further out. The small ripples on the sea are different ones. Photorealistic, sharp, no text.

### Films

**waves-3-a**: `3` to `3-wave`, box 0, 300, 1216, 604, 1280 × 320, 1.6 s, seed 411.
A calm tropical beach in the morning sun. The small breaking wave rolls in, collapses and runs up over the smooth wet sand as a thin flat sheet of clear water with a fine lacy white edge, while a new low smooth wave rises further out. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**waves-3-b**: `3-wave` to `3`, box 0, 300, 1216, 604, 1280 × 320, 1.6 s, seed 411.
A calm tropical beach in the morning sun. The thin sheet of clear water slides back down the wet sand into the sea, the low smooth wave comes nearer, rises and just begins to break in a line of white foam. It ends exactly in the starting pose and place. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-1-rest-a**: `3` to `3-swim`, box 160, 536, 640, 920, 480 × 384, 1.6 s, seed 2083.
Close-up of one real red crab on smooth wet sand by the sea. It lowers one claw slowly to its mouth and leans over on its bent legs, its stalked eyes twitch, its small mouth parts move. Its reflection moves with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-1-rest-b**: `3-swim` to `3`, box 160, 536, 640, 920, 480 × 384, 1.6 s, seed 2083.
Close-up of one real red crab on smooth wet sand by the sea. It lifts its claw again and straightens its legs, opens and closes both claws a little, its stalked eyes twitch. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-2-rest-a**: `3` to `3-swim`, box 576, 584, 1088, 968, 512 × 384, 1.6 s, seed 77.
Close-up of one real red crab on smooth wet sand by the sea. It lowers one claw slowly to its mouth and leans over on its bent legs, its stalked eyes twitch, its small mouth parts move. Its reflection moves with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-2-rest-b**: `3-swim` to `3`, box 576, 584, 1088, 968, 512 × 384, 1.6 s, seed 77.
Close-up of one real red crab on smooth wet sand by the sea. It lifts its claw again and straightens its legs, opens and closes both claws a little, its stalked eyes twitch. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-3-rest-a**: `3` to `3-swim`, box 1064, 552, 1480, 840, 416 × 288, 1.6 s, seed 411.
Close-up of one real red crab on smooth wet sand by the sea. It lowers one claw slowly to its mouth and leans over on its bent legs, its stalked eyes twitch, its small mouth parts move. Its reflection moves with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-3-rest-b**: `3-swim` to `3`, box 1064, 552, 1480, 840, 416 × 288, 1.6 s, seed 411.
Close-up of one real red crab on smooth wet sand by the sea. It lifts its claw again and straightens its legs, opens and closes both claws a little, its stalked eyes twitch. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**chest-rest**: `3` to itself, box 1200, 40, 1880, 600, 544 × 448, 2.3 s, seed 2083.
An old wooden treasure chest with iron bands on a sunny beach. The heavy rounded lid lifts a hand's width by itself, warm golden light and glittering gold coins show in the gap, then the lid drops shut again with a small puff of dust. The chest itself does not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-1-a**: `3` to `3-run`, box 0, 440, 640, 952, 640 × 512, 1.6 s, seed 2083.
Close-up of one real red crab on smooth wet sand by the sea. It scuttles sideways very fast to the left over the wet sand, all its jointed legs trip quickly one after the other, its claws half raised, and stops at the left. Its reflection and shadow run with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-1-b**: `3-run` to `crab-1`, box 0, 440, 640, 952, 640 × 512, 1.6 s, seed 2083.
Close-up of one real red crab on smooth wet sand by the sea. It scuttles sideways very fast back to the right over the wet sand, all its jointed legs trip quickly one after the other, stops, stands up tall on straight legs and throws both claws up high. Its reflection and shadow run with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-1-c**: `crab-1` to `3`, box 0, 440, 640, 952, 640 × 512, 1.6 s, seed 2083.
Close-up of one real red crab on smooth wet sand by the sea. Standing tall with both claws high in the air, it snaps them shut and open twice, click, clack, sways to the left and to the right, then lowers its claws and settles down on its legs. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-2-a**: `3` to `crab-2`, box 560, 440, 1104, 984, 544 × 544, 1.6 s, seed 77.
Close-up of one real red crab on smooth wet sand by the sea. It dances on the spot: it bounces up and down on its bent jointed legs, sways to the left and to the right, and stands up tall on straight legs with both claws thrown up high, snapping them open. Its reflection moves with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-2-b**: `crab-2` to `3`, box 560, 440, 1104, 984, 544 × 544, 1.6 s, seed 77.
Close-up of one real red crab on smooth wet sand by the sea. Standing tall with both claws high in the air, it snaps them shut and open twice, click, clack, sways to the left and to the right, then lowers its claws and settles down on its legs. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-3-a**: `3` to `3-run`, box 1056, 440, 1856, 888, 800 × 448, 1.6 s, seed 411.
Close-up of one real red crab on smooth wet sand by the sea. It scuttles sideways very fast to the right over the wet sand, all its jointed legs trip quickly one after the other, its claws half raised, and stops at the right. Its reflection and shadow run with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-3-b**: `3-run` to `crab-3`, box 1056, 440, 1856, 888, 800 × 448, 1.6 s, seed 411.
Close-up of one real red crab on smooth wet sand by the sea. It scuttles sideways very fast back to the left over the wet sand, all its jointed legs trip quickly one after the other, stops, stands up tall on straight legs and throws both claws up high. Its reflection and shadow run with it. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**crab-3-c**: `crab-3` to `3`, box 1056, 440, 1856, 888, 800 × 448, 1.6 s, seed 411.
Close-up of one real red crab on smooth wet sand by the sea. Standing tall with both claws high in the air, it snaps them shut and open twice, click, clack, sways to the left and to the right, then lowers its claws and settles down on its legs. Its reflection moves with it. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**chest-a**: `3` to `chest`, box 1200, 40, 1880, 600, 544 × 448, 1.6 s, seed 2083.
An old wooden treasure chest with iron bands on a sunny beach. The heavy rounded lid creaks open upwards on its hinges at the back and shows a glittering heap of real gold coins, pearls and jewels inside. The chest itself does not move. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**chest-b**: `chest` to `3`, box 1200, 40, 1880, 600, 544 × 448, 2.3 s, seed 2083.
An old wooden treasure chest with iron bands on a sunny beach. The lid is open over a glittering heap of gold coins, pearls and jewels that sparkle in the sun. A coin slides down the heap. Then the lid falls shut, a little dust puffs from the wood. The chest itself does not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

## sea-4: Four pink jellyfish

### Main frame

One single real photograph by a National Geographic deep-sea photographer, horizontal 16:9, underwater in the calm deep blue ocean, 24 mm lens at f/11, everything crisp. Rich dark sapphire and midnight blue water, gently lighter blue at the very top, magical but cosy and friendly, not scary, tiny drifting sparkles of plankton. EXACTLY FOUR real pink jellyfish float in a wide row, glowing softly from inside with warm pink and rose light, translucent round bells with delicate frilly arms and fine trailing tentacles, each one complete. Jellyfish one centre at 14 percent from the left edge and 33 percent down. Jellyfish two centre at 37 percent from the left and 43 percent down. Jellyfish three centre at 62 percent from the left and 28 percent down. Jellyfish four centre at 86 percent from the left and 40 percent down. Each bell is about 13 percent of the picture width and each jellyfish with tentacles about 36 percent of the picture height. Wide gaps of dark clear water between them, tentacles never touch or overlap. At the bottom, slightly right of centre, at 56 percent from the left and 75 percent down, ONE real friendly orange-red octopus rests on a low rock, about 22 percent of the picture width, big golden eyes with horizontal pupils looking at us, curled arms with clear pale suckers, lit by the pink glow. Low dark rocks with a few small soft corals along the bottom edge only. Exactly four jellyfish, one octopus, no fish, no other animals, no people. Natural anatomy, real photograph. No illustration, no CGI look, no text, no border.

### Hide and seek

Keep this exact photograph: same camera, same lens, same framing, same deep blue water, same rock and corals, same light. The same four pink jellyfish in the same four places, same size. Only two things have changed. 1) The octopus is playing hide and seek: it still sits in the same place on the rock, but it has curled up small and round, and two of its arms are folded over its face so that they completely cover both eyes, like a shy child hiding behind its hands. The other arms are tucked in tightly around it. Same orange-red colour, same skin, same suckers. 2) Each jellyfish has just pulsed: its pink bell is squeezed narrower and taller, and its frilly tentacles sweep out sideways in a big soft S-shaped wave, first and third to the left, second and fourth to the right, and its bell shines brighter pink from inside. A real deep-sea photograph, sharp everywhere.

### Breathing

Keep this exact photograph: same camera, same lens, same framing, same deep blue water, same light, same rock and corals, the same four pink jellyfish with the same colour and the same octopus in the same place at the same size. Only the poses change, one second later while they swim. All four jellyfish have just squeezed their bells to push themselves up: each bell is narrower, taller and more closed at the bottom, a little higher in the water than before, and the frilly arms and long thin tentacles trail straight down behind it, close together and stretched long. The octopus breathes in: its round mantle is a little bigger and leans slightly to the left, its golden eyes look up at the jellyfish, and the tips of its arms are curled differently, two of them lifted. Real wildlife photograph, natural anatomy, exactly four jellyfish and one octopus with eight arms. Nothing else changes.

### Waving

Keep this exact photograph: same camera, same lens, same framing, same deep blue water, same light, same rock and corals, the same four pink jellyfish and the same orange octopus at the same size. Their poses clearly change. Every jellyfish is caught at the strongest moment of its swimming stroke: the bell is squeezed tightly together, clearly narrower and taller like a closed tulip, its lower rim drawn in, and it has moved up by a third of its bell height; the tentacles hang below in a long thin bundle. The octopus sits on the same spot but its pose is clearly different: its head and mantle are raised up tall and lean to the left, its arm on the left side is lifted off the rock and reaches up with a curled tip as if it waves, its arm on the right side is stretched out flat along the rock, the front arms are uncurled with their pale suckers showing. Real wildlife photograph, natural anatomy, exactly four jellyfish and one octopus with eight arms. The background does not change.

### Without the jellyfish

Remove all four pink jellyfish completely, with every one of their long thin tentacles. Where they were there is only the same empty deep blue water, with the same smooth change from teal at the top to dark blue at the bottom and the same tiny drifting specks. Keep everything else exactly the same, not one pixel different: same camera, same framing, same light at the surface, same octopus in the same pose, same rock, same corals and anemones. No jellyfish, no glow, no shadows of jellyfish. Real underwater photograph, no text.

### Films

**octopus-rest-a**: `4` to `4-wave`, box 816, 560, 1616, 1080, 640 × 416, 2.3 s, seed 2083.
Close-up in the deep sea of one real orange-red octopus on a rock. It raises its head, lifts one long arm off the rock at the left and reaches up with it, the tip curls as if it waves, another arm stretches out flat to the right along the rock. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**octopus-rest-b**: `4-wave` to `4`, box 816, 560, 1616, 1080, 640 × 416, 2.3 s, seed 2083.
Close-up in the deep sea of one real orange-red octopus on a rock. It lowers the raised arm at the left and curls it up on the rock, its other arm slides back and rolls up in a spiral, its head sinks, its golden eye moves. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-1-rest-a**: `4` to `4-swim`, box 36, 108, 556, 748, 416 × 512, 1.6 s, seed 2083.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell squeezes together strongly and pushes it up a little, its frilly arms and long fine tentacles stretch down and trail behind. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-1-rest-b**: `4-swim` to `4`, box 36, 108, 556, 748, 416 × 512, 2.3 s, seed 2083.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell opens wide again and it sinks a little, its frilly arms and long fine tentacles spread and ripple softly. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-2-rest-a**: `4` to `4-swim`, box 508, 232, 948, 872, 352 × 512, 1.6 s, seed 77.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell squeezes together strongly and pushes it up a little, its frilly arms and long fine tentacles stretch down and trail behind. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-2-rest-b**: `4-swim` to `4`, box 508, 232, 948, 872, 352 × 512, 2.3 s, seed 77.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell opens wide again and it sinks a little, its frilly arms and long fine tentacles spread and ripple softly. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-3-rest-a**: `4` to `4-swim`, box 1004, 60, 1444, 700, 352 × 512, 1.6 s, seed 411.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell squeezes together strongly and pushes it up a little, its frilly arms and long fine tentacles stretch down and trail behind. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-3-rest-b**: `4-swim` to `4`, box 1004, 60, 1444, 700, 352 × 512, 2.3 s, seed 411.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell opens wide again and it sinks a little, its frilly arms and long fine tentacles spread and ripple softly. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-4-rest-a**: `4` to `4-swim`, box 1372, 180, 1812, 820, 352 × 512, 1.6 s, seed 937.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell squeezes together strongly and pushes it up a little, its frilly arms and long fine tentacles stretch down and trail behind. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-4-rest-b**: `4-swim` to `4`, box 1372, 180, 1812, 820, 352 × 512, 2.3 s, seed 937.
Close-up in the dark blue deep sea of one real pink jellyfish. It swims: its round translucent bell opens wide again and it sinks a little, its frilly arms and long fine tentacles spread and ripple softly. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**octopus-a**: `4` to `octopus`, box 832, 696, 1472, 1080, 640 × 384, 1.6 s, seed 2083.
Close-up in the deep sea of one real orange-red octopus on a rock. It plays peekaboo: it curls up small, pulls its arms in and folds two of them over its face until both eyes are hidden. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**octopus-b**: `octopus` to `4`, box 832, 696, 1472, 1080, 640 × 384, 2.3 s, seed 2083.
Close-up in the deep sea of one real orange-red octopus on a rock. It hides behind its folded arms and keeps still for a moment. Then, peekaboo, it whips the arms away from its face, pops up with wide golden eyes and unrolls its arms with their round pale suckers. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-1-a**: `4` to `jellyfish-1`, box 36, 108, 556, 748, 416 × 512, 1.6 s, seed 2083.
Close-up in the dark blue deep sea of one real pink jellyfish. Its round translucent bell squeezes and opens, wobble, wobble, a bright warm pink glow lights up inside it, and its frilly arms and long fine tentacles sweep out sideways in a soft wave. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-1-b**: `jellyfish-1` to `4`, box 36, 108, 556, 748, 416 × 512, 2.3 s, seed 2083.
Close-up in the dark blue deep sea of one real pink jellyfish. Glowing bright pink, its bell wobbles once more, its frilly arms and long tentacles stream back down and ripple out, the glow softens and it hangs quietly again. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-2-a**: `4` to `jellyfish-2`, box 474, 232, 954, 872, 384 × 512, 1.6 s, seed 77.
Close-up in the dark blue deep sea of one real pink jellyfish. Its round translucent bell squeezes and opens, wobble, wobble, a bright warm pink glow lights up inside it, and its frilly arms and long fine tentacles sweep out sideways in a soft wave. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-2-b**: `jellyfish-2` to `4`, box 474, 232, 954, 872, 384 × 512, 2.3 s, seed 77.
Close-up in the dark blue deep sea of one real pink jellyfish. Glowing bright pink, its bell wobbles once more, its frilly arms and long tentacles stream back down and ripple out, the glow softens and it hangs quietly again. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-3-a**: `4` to `jellyfish-3`, box 1004, 60, 1444, 700, 352 × 512, 1.6 s, seed 411.
Close-up in the dark blue deep sea of one real pink jellyfish. Its round translucent bell squeezes and opens, wobble, wobble, a bright warm pink glow lights up inside it, and its frilly arms and long fine tentacles sweep out sideways in a soft wave. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-3-b**: `jellyfish-3` to `4`, box 1004, 60, 1444, 700, 352 × 512, 2.3 s, seed 411.
Close-up in the dark blue deep sea of one real pink jellyfish. Glowing bright pink, its bell wobbles once more, its frilly arms and long tentacles stream back down and ripple out, the glow softens and it hangs quietly again. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-4-a**: `4` to `jellyfish-4`, box 1372, 180, 1892, 820, 416 × 512, 1.6 s, seed 937.
Close-up in the dark blue deep sea of one real pink jellyfish. Its round translucent bell squeezes and opens, wobble, wobble, a bright warm pink glow lights up inside it, and its frilly arms and long fine tentacles sweep out sideways in a soft wave. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**jellyfish-4-b**: `jellyfish-4` to `4`, box 1372, 180, 1892, 820, 416 × 512, 2.3 s, seed 937.
Close-up in the dark blue deep sea of one real pink jellyfish. Glowing bright pink, its bell wobbles once more, its frilly arms and long tentacles stream back down and ripple out, the glow softens and it hangs quietly again. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

## sea-5: Five little fish

### Main frame

One single real photograph by a National Geographic underwater photographer, horizontal 16:9. A breathtaking over-under split shot in the open tropical ocean at golden sunset, taken with a dome port half in and half out of the water, 18 mm lens at f/11, everything crisp. The softly curved natural waterline crosses the whole picture 47 percent down from the top. ABOVE the water: a wide clear peach, gold and soft pink sunset sky with thin glowing clouds, calm glittering sea to the horizon, no land, no birds. BELOW the water: luminous clear blue-green ocean with warm golden shafts of light. Just under the surface, in one loose wide row, EXACTLY FIVE little bright orange and gold fish swim, all the same kind, real tropical anthias goldfish-like shape with shiny scales, big round eyes, flowing fins, each one whole and separate, seen from the side facing right. Fish centres at 10, 27, 44, 61 and 78 percent from the left edge, between 58 and 66 percent down, each about 11 percent of the picture width, with clear blue gaps between them, never overlapping. ABOVE the water at the RIGHT, further back, at 84 percent from the left edge and 35 percent down, ONE real smiling grey bottlenose dolphin holds its head and chest up out of the sea, looking at us, about 15 percent of the picture width, with small ripples around it. At the bottom LEFT, close to the camera, at 28 percent from the left and 80 percent down, ONE small real round yellow and white pufferfish hovers over a low coral, about 11 percent of the picture width, big funny eyes, not inflated. A low sunlit coral reef along the bottom edge only. Exactly five orange fish, one dolphin, one pufferfish, no other animals, no people, no boat. No splashes yet. Natural anatomy, natural light, real photograph. No illustration, no CGI look, no text, no border.

### Without a second tail

Remove the dark dolphin tail and body shape that is under the water at the far right edge, to the right of the fifth orange fish. Replace it with plain clear blue-green water. Everything else in the photograph stays exactly the same and in exactly the same place: the dolphin above the water, the waterline, all five orange fish, the pufferfish, the corals, the sunset and the light.

### The dolphin further away

Move only the dolphin: it is now further away and further to the RIGHT, its body centre at 90 percent of the picture width from the left edge, about 70 percent of its present size, so that all of it lies to the right of the fifth orange fish. Same friendly face looking left towards us, head and chest up out of the sea, small ripples round it. Where it was before there is now just open golden sea and sky. No part of a dolphin under the waterline. Everything else in the photograph stays exactly the same and in exactly the same place: waterline, all five orange fish, pufferfish, corals, sunset, light.

### The highest moment of the leap

Keep this exact photograph: same camera, same lens, same framing, same golden sky, same horizon, same waterline, same coral reef, same light. Only the animals have moved. 1) The five orange fish have all just jumped straight up out of the water, each one directly above the place where it was swimming, same size as before, same order from left to right, evenly spread: all five are in the air at the same time, above the wavy waterline and below the horizon clouds, bodies curved with the nose up and to the right, fins spread, shining wet, each with a small trail of sharp glittering water drops below it and a little white splash on the water where it came out. There are no orange fish left under water: exactly five orange fish in the whole picture. 2) The pufferfish stays in the same place on the reef but has puffed itself up into a big perfectly round spiky ball, all its short spines standing out, tiny fins, round surprised eyes. 3) The dolphin has leapt up at the same place on the right: its whole grey body is out of the water in a high arc, nose up to the left, tail just above a white splash, not cut off by the edge. A real wildlife photograph, very fast shutter, every drop sharp.

### A moment later

Keep this exact photograph: same camera, same lens, same framing, same sunset sky, same horizon, same waterline, same reef and corals, the same five little orange fish in the same row at the same size, the same dolphin at the right and the same yellow and white pufferfish. Only the swimming poses change, a moment later. Each of the five orange fish has flicked its tail: its tail fin is bent the other way towards us, its body is gently curved, its side fins are spread wide, and it is a little further forward to the right or a little higher than before, each one differently. The dolphin has sunk a little lower in the sea with its beak open in a smile, and fresh ripples spread around it. The pufferfish has turned a little towards us, its small fins fanned out, its mouth open, a few bubbles rising from it. Real wildlife photograph, natural anatomy, exactly five orange fish, one dolphin, one pufferfish. Nothing else changes.

### Other waves

Keep this exact photograph: same camera, same lens, same framing, same sky and clouds, same horizon line, same low sun, same light, same waterline across the picture, same dolphin in the same place with the same size, same five orange fish, same pufferfish, same corals, not one pixel different in them. Only the open sea between the horizon and the waterline has changed, as in the same shot taken two seconds later: the small waves have rolled on, so every wave and ripple is in a different place, one low smooth wave rises in the middle distance on the left, another one in the middle, and the path of golden sunlight on the water glitters in other places. Calm sea, no foam. Photorealistic, sharp, no text.

### Without the fish

Remove the five orange fish completely. Where they were there is only the same clear blue-green water with the same soft shafts of sunlight and the same distant reef behind. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same sun, same waves, same waterline across the picture, same dolphin, same yellow and white pufferfish with its bubbles, same corals. No orange fish. Real photograph, no text.

### The open sea

Remove the dolphin completely, with its fins, its dark green reflection, its foam and the ripples round it. Where it was there is only the same open golden evening sea with the same small natural waves, the same straight horizon and the same peach and pink sky. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky and clouds, same sun, same waves, same waterline across the picture, same yellow and white pufferfish, same corals. No dolphin, no other animals above the water. Real photograph, no text.

### A real dolphin

Add one real wild bottlenose dolphin to this photograph, as if a National Geographic wildlife photographer had caught it in this very moment. It has just come up to breathe on the right side of the sea, its head centred 82 percent across the picture from the left, well above the waterline of the lens and away from every edge of the picture. It is seen from the side, swimming to the LEFT: head, eye, long smiling beak and the wet arched back with its curved dorsal fin are above the water, the belly, the flippers and the tail are hidden under the surface. From beak to dorsal fin it is about 17 percent of the picture width long. True dolphin anatomy and proportions: sleek streamlined body, smooth dark blue-grey back, paler sides, small dark eye close to the corner of the mouth, a blowhole, a few fine natural scratches. It is lit by this same low golden sunset from behind and from the left: a warm orange-gold rim along its back, beak and fin, warm peach light reflected on its wet skin, soft cool shadow below. Water runs off its back in thin sheets, a small natural bow wave and a little foam where the body meets the sea, a soft broken dark reflection on the waves below it, ripples that fade into the sea around it. Same sharpness, same grain and same colours as the rest of the photograph. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waves, same waterline, same pufferfish, same corals. Real photograph, not a drawing, not a toy, not a computer picture, no text.

### The dolphin further out

Move only the dolphin: the same real dolphin in the same pose, swimming to the left, is now further away from the camera and further to the RIGHT. It is only half as big as now. The tip of its beak is at 72 percent of the picture width from the left edge, its dorsal fin at 85 percent, and the foam behind it ends at 92 percent. Its back is just below the horizon line and only the dorsal fin rises above the horizon. Its bow wave, foam, broken reflection and ripples move with it and are smaller too. The low golden sun behind it on the left gives it a warm orange-gold rim of light along the top of its head, back and fin and a warm peach shine on its wet skin. Where it was before there is now just open golden sea with small natural waves. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waterline, same pufferfish, same corals. Exactly one dolphin. Real photograph, no text.

### It dips its head

The very same photograph one second later. The dolphin has only sunk a little deeper into the sea: it is exactly as big as before, not bigger, not closer, in exactly the same place, but the water now stands higher on its body. Its beak and its eye are just under the surface, only the smooth top of its head with the blowhole, its low wet back and its dorsal fin still look out of the water, all a little lower than before, so that its back is clearly below the horizon and the fin just reaches the horizon. The bow wave and a little foam close over its head, small ripples spread. Same warm evening light, same soft reflection. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waves, same waterline, same pufferfish, same corals. Exactly one dolphin. Real wildlife photograph, no text.

### It leaps

The very same photograph a moment later. The same real dolphin, exactly as far away and exactly as big as before, has just leapt right out of the sea in one elegant high arc to the LEFT: its whole sleek body is in the air against the golden sky, above the horizon, gently curved like a bow, seen from the side. The tip of its beak is at 68 percent of the picture width from the left edge and the end of its tail flukes at 90 percent; the top of its back is 13 percent below the upper edge of the picture. Beak, eye, curved dorsal fin, one pointed flipper, pale belly and horizontal tail flukes are all clearly visible, true dolphin anatomy. The low sun gives its back, fin and beak a warm orange-gold rim and lights the drops. Thin veils and strings of sharp glittering water stream off its belly and tail, and on the sea under it, at 88 percent of the width, is one natural white splash where it came out, with a few ripples and its soft reflection. There is no dolphin left in the water: exactly one dolphin. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waves, same waterline, same pufferfish, same corals. Real wildlife photograph frozen at 1/4000 second, no text.

### It dives

The very same photograph half a second later. The dolphin, far out on the open sea at exactly the same distance as before and exactly the same small size, now finishes its arc and dives nose first into the distant sea surface to the LEFT. The place where it goes into the water is far out, at 71 percent of the picture width from the left edge and 33 percent of the picture height from the top, only a little below the horizon. Its head and flippers have already vanished into the sea there and cannot be seen at all; only the back half of its body with the dorsal fin near the water, and the horizontal tail flukes up in the air at 82 percent of the width, just above the horizon, are still out. Round the place where it dives in, a small natural crown of clear white water and sharp glittering drops bursts up, about as high as its body is thick. The splash of the jump at the right has fallen back to a little foam and a few ripples. Under the curved waterline of the lens there is NO dolphin at all, only the same clear blue water, reef and pufferfish as before. Exactly one dolphin, only in the upper half of the picture. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waves, same waterline, same corals. Real wildlife photograph frozen at 1/4000 second, no text.

### The sea a moment later

The very same photograph one and a half seconds later. Only the open sea above the waterline has moved, most of all in the right half: the small smooth waves there have rolled on a little towards us, some of the low crests have risen and others have sunk, one gentle rounded wave has risen in the middle of the right half, the soft reflections of the evening sky on them have changed shape. The horizon stays perfectly straight and at the same height. No foam, no splashes, no animals above the water. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky and clouds, same sun, same curved waterline across the picture, same pufferfish, same corals. Real photograph, no text.

### Five splashes

The very same photograph a moment later. Five small fish, each as long as 9 percent of the picture width, have just dived back into the open sea one beside the other, and have already disappeared under the surface. No fish can be seen any more, only their five separate splashes on the sea, far from each other, in one loose row from left to right: their middles are at 19, 35, 50, 65 and 80 percent of the picture width, and all at 40 percent of the picture height from the top. Each splash is a natural crown of clear white water that bursts straight up out of the sea, about 8 percent of the picture width wide and 11 percent of the picture height tall, with thin sheets, fine jets and many sharp single drops flying up and outwards, frozen in mid air, lit gold from behind by the low sun, and a ring of small ripples round its foot. Every splash looks a little different. Between the splashes the sea is as calm as before. Keep everything else exactly the same, not one pixel different: same camera, same framing, same sky, same horizon, same sun, same waves, same curved waterline, same pufferfish, same corals. No animals above the water. Real high speed photograph at 1/4000 second, no text.

### Films

**waves-5-a**: `5` to `5-wave`, box 0, 240, 1344, 576, 1280 × 320, 1.6 s, seed 2083.
The open sea at golden sunset. Small smooth waves roll slowly towards us, one of them rises on the left and one in the middle, the reflection of the low sun glitters and dances on the water. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**waves-5-b**: `5-wave` to `5`, box 0, 240, 1344, 576, 1280 × 320, 1.6 s, seed 2083.
The open sea at golden sunset. The small smooth waves sink and roll on slowly towards us, others rise behind them, the reflection of the low sun glitters and dances on the water. It ends exactly in the starting pose and place. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-rest-a**: `5-new` to `5-new-low`, box 1184, 208, 1888, 496, 704 × 288, 2.3 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. One real grey bottlenose dolphin swims slowly to the left at the surface. It sinks a little, its beak and its forehead dip under a small wave, water runs over its head, its back and its fin glide along, small ripples and a little foam. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-rest-b**: `5-new-low` to `5-new`, box 1184, 208, 1888, 496, 704 × 288, 2.3 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. One real grey bottlenose dolphin swims slowly to the left at the surface. It rises a little, its forehead, its eye and its smiling beak come up out of a small wave, water runs off its head, its back and its fin glide along, small ripples. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-b**: `5-new-jump` to `5-new-dive`, box 1088, 40, 1920, 552, 832 × 512, 1.6 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. One real grey bottlenose dolphin hangs in the air at the top of its high leap, tips over and dives down nose first in an arc to the left. Its head and its flippers go into the sea, white water and drops burst up round it, its tail flukes point up into the air, the water that streamed off it falls back into the sea at the right. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-up**: `5-none` to `5-new-jump`, box 1088, 40, 1920, 552, 832 × 512, 1.6 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. The sea is empty and calm. Then one single grey bottlenose dolphin bursts up out of the water at the right and leaps high into the golden air in one arc to the left, its whole body curved, white water and drops streaming off its belly and its tail. There is only one dolphin. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-in**: `5-new-dive` to `5-none`, box 1088, 40, 1920, 552, 832 × 512, 1.6 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. One real grey bottlenose dolphin dives into the sea nose first, its back and its tail flukes slide under after it and are gone, the white water falls back in drops, the ripples fade and the empty sea is calm again. It does not come up again. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-dip**: `5-new` to `5-none`, box 1184, 208, 1888, 496, 704 × 288, 1.6 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. One real grey bottlenose dolphin swims to the left at the surface, dips its head and dives down: its head, its back and last of all its fin sink under the water and are gone, the sea closes over it, a few ripples fade and the sea is empty. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**dolphin-back**: `5-none` to `5-new`, box 1184, 208, 1888, 496, 704 × 288, 1.6 s, seed 2083.
The open sea at golden sunset, filmed by a wildlife photographer with a long lens, the camera does not move. The sea is empty and calm. Then the head, the smiling beak, the back and the fin of one single grey bottlenose dolphin rise up out of the water, water runs off its skin, and it swims calmly to the left at the surface. There is only one dolphin. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**waves-5-right-a**: `5-sea` to `5-sea-wave`, box 1024, 240, 1920, 688, 896 × 448, 1.6 s, seed 2083.
The open sea at golden sunset. Small smooth waves roll slowly towards us, one gentle rounded wave rises in the middle, the soft reflections of the evening sky dance on the water. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**waves-5-right-b**: `5-sea-wave` to `5-sea`, box 1024, 240, 1920, 688, 896 × 448, 1.6 s, seed 2083.
The open sea at golden sunset. The small smooth waves sink and roll on slowly towards us, others rise behind them, the soft reflections of the evening sky dance on the water. It ends exactly in the starting pose and place. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**pufferfish-rest-a**: `5` to `5-swim`, box 376, 728, 824, 1080, 448 × 352, 1.6 s, seed 2083.
Close-up under water of one real yellow and white pufferfish above a coral reef. It turns its round face slowly towards us, fans out its little side fins, opens its mouth and lets a few bubbles rise. The corals do not move. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**pufferfish-rest-b**: `5-swim` to `5`, box 376, 728, 824, 1080, 448 × 352, 1.6 s, seed 2083.
Close-up under water of one real yellow and white pufferfish above a coral reef. It flutters its little side fins fast, closes its mouth, rolls its eyes and turns slowly back to the side. The corals do not move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-1-rest-a**: `5` to `5-swim`, box 112, 576, 432, 800, 320 × 224, 1.6 s, seed 2083.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot with quick strong flicks of its tail from side to side, drifts a little forward and up, its side fins flutter. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-1-rest-b**: `5-swim` to `5`, box 112, 576, 432, 800, 320 × 224, 1.6 s, seed 2083.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot, flicks its tail from side to side, spreads its fins and drifts back a little, its gills move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-2-rest-a**: `5` to `5-swim`, box 432, 560, 752, 784, 320 × 224, 1.6 s, seed 77.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot with quick strong flicks of its tail from side to side, drifts a little forward and up, its side fins flutter. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-2-rest-b**: `5-swim` to `5`, box 432, 560, 752, 784, 320 × 224, 1.6 s, seed 77.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot, flicks its tail from side to side, spreads its fins and drifts back a little, its gills move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-3-rest-a**: `5` to `5-swim`, box 712, 600, 1032, 824, 320 × 224, 1.6 s, seed 411.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot with quick strong flicks of its tail from side to side, drifts a little forward and up, its side fins flutter. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-3-rest-b**: `5-swim` to `5`, box 712, 600, 1032, 824, 320 × 224, 1.6 s, seed 411.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot, flicks its tail from side to side, spreads its fins and drifts back a little, its gills move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-4-rest-a**: `5` to `5-swim`, box 1000, 648, 1320, 872, 320 × 224, 1.6 s, seed 937.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot with quick strong flicks of its tail from side to side, drifts a little forward and up, its side fins flutter. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-4-rest-b**: `5-swim` to `5`, box 1000, 648, 1320, 872, 320 × 224, 1.6 s, seed 937.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot, flicks its tail from side to side, spreads its fins and drifts back a little, its gills move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-5-rest-a**: `5` to `5-swim`, box 1300, 632, 1620, 856, 320 × 224, 1.6 s, seed 318.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot with quick strong flicks of its tail from side to side, drifts a little forward and up, its side fins flutter. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-5-rest-b**: `5-swim` to `5`, box 1300, 632, 1620, 856, 320 × 224, 1.6 s, seed 318.
Close-up under water at golden sunset of one single little orange fish. It swims on the spot, flicks its tail from side to side, spreads its fins and drifts back a little, its gills move. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-1-a**: `5` to `fish-1`, box 106, 196, 458, 836, 352 × 640, 1.6 s, seed 2083.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish dips, flicks its tail hard, darts straight up under water, shoots through the surface with a burst of white drops and flies up into the golden air, body curved, fins spread, water streaming off its tail. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-1-b**: `fish-1` to `5`, box 106, 196, 458, 836, 352 × 640, 1.6 s, seed 2083.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish at the top of its leap tips over, dives head first back into the sea with a bright white splash and a swirl of bubbles, and swims calmly back to its place under water. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-2-a**: `5` to `fish-2`, box 416, 196, 768, 836, 352 × 640, 1.6 s, seed 77.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish dips, flicks its tail hard, darts straight up under water, shoots through the surface with a burst of white drops and flies up into the golden air, body curved, fins spread, water streaming off its tail. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-2-b**: `fish-2` to `5`, box 416, 196, 768, 836, 352 × 640, 1.6 s, seed 77.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish at the top of its leap tips over, dives head first back into the sea with a bright white splash and a swirl of bubbles, and swims calmly back to its place under water. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-3-a**: `5` to `fish-3`, box 696, 196, 1048, 836, 352 × 640, 1.6 s, seed 411.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish dips, flicks its tail hard, darts straight up under water, shoots through the surface with a burst of white drops and flies up into the golden air, body curved, fins spread, water streaming off its tail. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-3-b**: `fish-3` to `5`, box 696, 196, 1048, 836, 352 × 640, 1.6 s, seed 411.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish at the top of its leap tips over, dives head first back into the sea with a bright white splash and a swirl of bubbles, and swims calmly back to its place under water. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-4-a**: `5` to `fish-4`, box 976, 232, 1328, 872, 352 × 640, 1.6 s, seed 937.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish dips, flicks its tail hard, darts straight up under water, shoots through the surface with a burst of white drops and flies up into the golden air, body curved, fins spread, water streaming off its tail. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-4-b**: `fish-4` to `5`, box 976, 232, 1328, 872, 352 × 640, 1.6 s, seed 937.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish at the top of its leap tips over, dives head first back into the sea with a bright white splash and a swirl of bubbles, and swims calmly back to its place under water. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-5-a**: `5-none` to `fish-5-none`, box 1264, 196, 1616, 836, 352 × 640, 1.6 s, seed 318.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish dips, flicks its tail hard, darts straight up under water, shoots through the surface with a burst of white drops and flies up into the golden air, body curved, fins spread, water streaming off its tail. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**fish-5-b**: `fish-5-none` to `5-none`, box 1264, 196, 1616, 836, 352 × 640, 1.6 s, seed 318.
Over-under shot in the ocean at golden sunset, the waterline in the middle. One single little orange fish at the top of its leap tips over, dives head first back into the sea with a bright white splash and a swirl of bubbles, and swims calmly back to its place under water. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**pufferfish-a**: `5` to `pufferfish`, box 376, 728, 824, 1080, 448 × 352, 1.6 s, seed 2083.
Close-up under water of one real yellow and white pufferfish above a coral reef. It gulps and gulps and swells up into a big perfectly round spiky ball, its spines stand out, its eyes look surprised. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.

**pufferfish-b**: `pufferfish` to `5`, box 376, 728, 824, 1080, 448 × 352, 2.3 s, seed 2083.
Close-up under water of one real yellow and white pufferfish above a coral reef. Round as a ball, it wobbles and flutters its tiny fins helplessly, lets a stream of bubbles out of its mouth and shrinks back to its normal size. It ends exactly in the starting pose and place. Same single animal, correct anatomy. Camera, framing, focus, background and light stay locked. Real wildlife documentary footage at real speed. Silent, no cuts, no text.
