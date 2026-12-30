# Wake Up, Sun!

All five pages use generated farm imagery and silent animal films. The reader adds narration, animal calls, contact sounds and a storybook sun. The animals and their movements are synthetic. The following prompts describe the intended shots.

## Playing the book

Start `npm run dev -- --port 5199` and open [the farm](http://localhost:5199/#sun). Watch for small movements as each page opens. Tap an animal, then tap it again when it settles. On the porch, touch the kitten’s paws or the boards under the hen. Try a kernel of corn, the grass in front of the dog and duck, the piglet’s patch of dirt, the horse’s hooves and the grass below the sheep. Touch the running horse to follow it. Touch the sun on the last page to hear the greeting.

## Making a page

- The landscapes and vertical extensions use OpenAI ImageGen. Start with the landscape, then give it to the extension prompt. Export a 1672 × 941 `plate.webp` and a 941 × 1672 `extend.webp` for each page. Both screen sizes share these files. The reader prints the landscape and sun on the physical sheets.
- For each performance, use the indicated crop of the landscape as both keyframes of a locked shot. These clips used MiniMax H3 FL2VA in MLX with an 8-bit pruned transformer, Qwen 8-bit, the v4 step 600 turbo adapter and four inference steps. The prompts below list the source rectangle in pixels from the upper left, inference resolution and seed. The default duration request was 2.4 seconds on page one and 2.22 seconds elsewhere. Retain only the clean motion and discard the generated audio.
- Scale the moving areas to the output bounds from `src/film/farmLayout.ts`. Match the source frame by comparing local differences in brightness and colour against the first frame. Preserve still detail from the original photograph. A second pass supplies moving tails on the porch, on the two cows and for the standing horse. The wide horse films use [Real-ESRGAN general x4v3](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) before compositing. The running shot holds the exposed fence and background steady and keeps all three animals in a single film.
- Export silent 24 fps YUV 4:2:0 H.264 MP4 with fast start and a VP9 WebM alternative at the same resolution in `public/films/sun-N/full/`. The browser selects one encoding. The layouts, asset list and sound cues are in `src/film/farmLayout.ts`, `src/data/files.ts`, `src/data/noises.ts` and `src/film/farmActions.ts`. Inspect the clips at full stretch and during simultaneous taps, especially where the duck and cow meet. Verify the sound cues against the media clock and the moving tap areas against the animals’ positions.

## Cover

Make a new, unlettered front-cover photograph for a toddler's book using the attached farm photograph for character and location continuity. A TALL PORTRAIT photograph for the cover, width to height about 3:5. Only two animals: the exact magnificent red-and-gold rooster from the left of the reference and its one fluffy yellow chick. The two are close to each other in the BOTTOM HALF, low camera almost at chick eye level. Remove the brown hen. The chick is a little closer to the viewer and looks up at the rooster, little open orange beak, two feet firmly grounded. The rooster is crowing towards the right with his head lifted, bright amber round eye, natural fleshy red comb and wattles, both claws planted, the whole graceful curve of the long iridescent green black tail visible, and copper neck feathers with stunning individual barbs. The rooster stands to the left of centre, the tiny chick to the lower right. It is a luminous real sunrise in the green Vermont hills at the same farm as the reference. A little real warm pearly white sun glows through low valley mist on the right half of the photograph, above the fields near the horizon. Gentle dappled peach rim light comes from the right on the edge of each exquisitely detailed feather and on the chick's halo of down. Soft cool sky fill shows excellent detail in the shadows. Golden straw-strewn dirt in foreground and a few grains of corn, a soft-focus rustic rail fence and a hint of the weathered red coop at far right. Out-of-focus real green leaves frame only the very outer edges. It should feel like a gorgeous, warm, natural, living wildlife photograph taken at golden hour, joyful, expressive and very readable even as a tiny thumbnail. Natural anatomy, no illustration, absolutely no cartoon, no cutouts, no 3D look.
Framing is essential. Leave the entire upper HALF of the picture as a beautiful open dawn sky, graduated from quiet blue through soft glowing apricot streaks of cloud for the future title. No objects or sun disc in the upper half. Place the top of the rooster's comb halfway down the photograph (y=52% height), golden sun at y=58% and slightly right, the rooster's feet at 92% and chick's feet at 94%. Keep both animals entirely in frame with clear space around and below each foot. No text at all, no designs or letters, no border. This is one single photograph.

## sun-1

### Main frame

A single photorealistic live-action shot in a beloved wildlife documentary, horizontal 16:9. The most breathtakingly real, gentle, clear animal portrait imaginable. Locked off camera at paw level, 40mm lens at f/5.6, morning blue hour just before sunrise on a Vermont farm, low weathered wide oak front porch. On the LEFT at 30% of width sits one small very real fluffy young orange tabby kitten with white socks and bib, lovely expressive natural greenish amber eyes, tiny pink nose, visible individual whiskers and fur, tail curled around feet, head facing mostly the viewer and very slightly right, relaxed. On the RIGHT at 70% of width stands a single living healthy russet red Rhode Island Red laying hen, facing 3/4 left with fine scalloped copper and brown feathers, correct small red comb, wattles, detailed scaly toes resting solidly on the boards, her eye is incredibly sharp. Her head is a little higher than kitten's ears. A generous gap between animals. Both FULL bodies visible and entirely in focus, compact composition: their eyes about 42 percent from top. Their feet at about 77 percent down. The lowest fifth of the picture shows only wood, warm light and a few real straw stems. Light from a lantern at left off camera gently illuminates their faces, clear moist sparkling eyes. Cinematic softness in the distance ONLY. Far behind them at the left edge is a weathered red barn with one warm amber window, at right an apple tree, a fence and mist over rolling fields. Top third beautiful deep cobalt blue twilight sky, a streak of peach toward the horizon, an empty clear patch of sky top CENTER for the sun to be added later. NO sun, NO moon. Genuine natural lighting with rich deep shadows under their paws, sweet comfortable and quiet. Real-world candid footage, no fake CGI or illustration, no other animals, no people, no words, no watermarks, no text, absolutely no borders.

### Upright extension

Outpaint the attached landscape farm photograph into a very tall vertical phone wallpaper 9:16. Add a LOT of extra scenery ABOVE and BELOW. PRESERVE THE ENTIRE original image, in exactly the middle third of the new tall composition. Keep its scale unchanged width-wise, with ALL of the original photo from left edge to right edge and no cropping or moving anything. The kitten and hen should now look proportionally SMALL and occupy the middle and lower mid part of frame, feet at about 63% height. Upper 40% entirely broad expanse of cobalt blue hour sky with few faint stars and wispy high clouds lit by dawn, foliage only at outer right edge. Ground from 62% down is mostly empty weathered oak boards running horizontally with a few scattered straws, soft out-of-focus close foreground and warm lantern light at left. No new objects, no sun, no moon, no other animals and no text. Seamless photorealism.

### Animal performances

#### cat (Kitten)

Crop 148, 132, 670, 655. Render 448 × 448 with seed 2083.

Intimate natural wildlife footage of a real orange striped tabby kitten on a porch at blue hour. It looks right toward us with beautiful open amber eyes, briefly drops its lower jaw for one tiny, soft kitten meow with the tip of a pink tongue visible. It closes its mouth, then softly blinks once and swivels one ear. Quiet breathing in its chest. Fine white whiskers and individual fur strands catch the light. Gentle natural expression, mouth small, relaxed and neutral. Stays seated. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cat-rest (Blink)

Crop 148, 132, 670, 655. Render 448 × 448 with seed 151.

A very quiet natural history close-up of an adorable real ginger tabby kitten. The seated kitten gazes straight at the lens, lowers both eyelids together in a soft slow cat blink, fully opens his warm amber eyes again. One tiny ear twitch with his whiskers moving a hair. His small mouth stays shut. Faint movement in chest fur from breathing. Calm stillness. No head turn. Beautiful individual hairs. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### hen (Gossip)

Crop 762, 40, 1282, 564. Render 448 × 448 with seed 2027.

A live action animal close-up. A very real russet domestic laying hen facing left clucks twice, parting the tip of its little yellow beak twice with two little jerks of the lower jaw. Slight movement of her comb and wattles in response. The hen looks towards something on the left then settles. Fine neck feathers with copper iridescence in the morning light, tiny round amber eye with wet highlight and a closed beak at rest. The neck stays upright and in frame. Body still. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### hen-rest (Look)

Crop 788, 42, 1258, 531. Render 384 × 416 with seed 151.

An intimate, real farm wildlife documentary portrait of a russet laying hen facing towards the left. One quick natural inquisitive sideways head tilt, she blinks and looks forward attentively. Bright amber eye, soft moving red wattles, scarlet comb, sharply pointed beak stays closed and beautiful layered copper feathers. The hen stands perfectly still otherwise. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cat-look (ListenUp)

Crop 144, 114, 686, 658. Render 448 × 448 with seed 1693.

A quiet documentary portrait of a real ginger tabby kitten sitting and looking at the camera. A hen is making a little sound just off to the right. Both ears swivel, then the kitten naturally turns its eyes and head to look at the right edge of the screen for a moment, and looks back towards us. The nose, ears, closed mouth and eyes remain clear. Its white whiskers move as the head turns, fine long white hairs. Shoulders and paws stay still. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### hen-peck (Peck)

Crop 702, 48, 1572, 918. Render 576 × 576 with seed 318.

A real hen pecking a single crumb of grain off a weathered plank floor. The red hen looks down, then bends through her ankles, knees and hips, extends her neck down, taps the floor once with the tip of her tiny hard yellow beak, quickly lifts her head and looks at the camera, clucks, and returns to her original still pose. Wings held folded in place, rusty red feathers, comb and wattles moving with the bird. Two reptilian feet remain firmly planted in exactly the same place on the boards. A real-time live documentary on a farm. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cat-wash (Paws)

Crop 80, 130, 788, 838. Render 512 × 512 with seed 965.

A real adorable ginger striped tabby kitten sitting on a wooden porch peacefully washes its face, looking at the camera then lifting one of its small white front paws. It bends its head forward toward the paw. A small pink tongue gives the soft raised white paw two natural little licks. It lowers the paw again and sits up quietly as before. Keep soft fluffy white toes together like a kitten paw, the other paw stays on the boards. Tail curled and still beside its paws, hindquarters resting. Exquisite subtle detail of the golden eyes, very long white whiskers, wet nose, supple front leg, and ginger striped fur. One single natural movement, grooming. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### Kitten tail (Curl)

Crop 82, 386, 590, 894. Render 384 × 384 with seed 937.

Detailed wildlife closeup. Just the striped fluffy tail of a sitting ginger kitten moves. The ringed tail lies curled on the porch around two tiny white front paws. Its furry tip gives one gentle flick up to touch the front legs then curls back softly to the floor. The rump, front legs and soft white toes remain exactly as they are, kitten sitting perfectly still. Smooth soft subtle organic movement. Natural breathing. Nothing else moves. Still clean air. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

## sun-2

### Main frame

A genuine farm documentary still, a single unbroken photograph. Widescreen 16:9 ultra-real, one natural photograph captured by a professional National Geographic wildlife photographer at a Vermont hill farm, late spring. Camera locked off at low animal-eye height, 40 mm rectilinear lens f/7.1, captivating true-to-life detail, sharp, crisp, luminous expressive animal eyes with beautiful natural catchlights, raking warm light from the left catching individual strands, soft believable contact shadows. All animals are living animals photographed in focus in the same plane. Endearing calm comfortable animals. With a generous gap of clear background between every animal, NO overlapping. All facing the viewer in three-quarter portrait or gentle profile, visible FULL bodies and feet. Composition for a very wide film screen: the upper third of image across the center must be EMPTY pristine sky above low distant green hills with a touch of mist and low fence. Keep the feet on a line about 74% down the frame with AMPLE ground covering all of the bottom quarter and leave margins on both sides. Lower quarter clear, textured ground only. No sun disc, no moon, no words, no frame or UI, no drawn elements, no CGI, no other animals except listed, no people. Three animals in the courtyard of the henhouse. A great handsome red and gold rooster on left (x=22%), glossy dark green-black arched tail, upright red comb, facing inwards in profile, beak slightly open to crow, a very small single fluffy yellow chick in the center (x=50%) close to camera and a beautiful chestnut russet laying hen at right (x=77%) with red wattles and a small comb, facing slightly to left. Peach-pink dawn sky with hints of lavender and pale blue. Old red wooden chicken coop at far right edge with short ramp, deep green foliage at the left edge only. A low rail fence in distance behind the yard. The ground is golden earth with bits of natural scattered straw and a few grains of cracked corn. World of a little chick.

### Upright extension

Outpaint this exact landscape farm photograph into a very tall vertical 9:16 phone wallpaper. Add a LOT of extra scenery ABOVE and BELOW only. Preserve the ENTIRE original image, in exactly the middle third of the new tall composition. Keep its scale unchanged width-wise, with ALL of the original photo from left edge to right edge and no cropping or moving anything. All the animals should now look proportionally SMALL and occupy the middle third of frame with feet at about 61% height. Upper 40% entirely broad expanse of lovely peach-pink early dawn sky with wispy lavender high clouds. Ground from 62% down is mostly empty textured compacted golden earth with a few real scattered straws, very softly out-of-focus foreground, same beautiful light. No new objects, no sun, no moon, no extra animals and no text. A seamless photorealistic extension.

### Animal performances

#### rooster (Bigbird)

Crop 190, 64, 690, 620. Render 384 × 416 with seed 2083.

Live documentary close-up of a barnyard rooster with bright red comb, wattles, crisp alert golden eye, gold and russet feathers. The bird extends his neck up slightly as he crows. His lower beak hinges downward to open, the upper bill points a bit higher, his throat moves and wattles quiver, then he eases back to rest. The eye and beak stay sharp. Wings folded and posture steady. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### rooster-rest (Roost)

Crop 276, 64, 676, 510. Render 416 × 448 with seed 937.

Real farm rooster in a quiet natural wildlife documentary. This handsome bird has just finished a call. He closes his open beak for a moment, blinks once and looks a little to the right. His red comb, golden eye, paired red wattles and golden feathers are clearly visible. Stands tall and still in a calm natural stance. Only slight movements of his head. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### chick (Peep)

Crop 660, 485, 968, 793. Render 352 × 320 with seed 2083.

Real farm wildlife documentary. Close-up of a tiny fluffy yellow chick on the ground. It lifts its head and opens the tiny orange beak twice with quick soft cheeps, then tilts its head inquisitively. Fine strands of down on its head and wings move with the body. Small bright alert black eye, sharp beak. The chick stands in one spot, both little orange feet planted. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### chick-rest (Biddy)

Crop 696, 500, 936, 736. Render 352 × 352 with seed 786.

Natural motion of one little fluffy yellow chick standing still on brown earth with bright clear eyes. The chick tilts its small head slightly toward the camera, blinking naturally. Short orange beak closed. Both feet remain firmly planted, upper body only sways a little with the motion of looking up, tiny chick wings held still against sides, fluffy down rippling in the breeze. Documentary shot, very clear focus on chick. The fence, soil and all the scenery remain completely unchanged. Clean clear foreground. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### hen (Cluck)

Crop 944, 191, 1456, 695. Render 384 × 384 with seed 2083.

Wildlife documentary close-up of a true red hen facing left next to a chicken coop just before sunrise. The hen bobs her head and opens and closes her beak in two gentle clucks, the soft red wattles under the beak quiver. A quick blink and a small inquisitive tilt of the head. Preserve the alert bright golden eye, pointed two-part beak, intense russet feather detail and small red comb. She stands in place. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### hen-rest (Watch)

Crop 946, 202, 1412, 654. Render 352 × 352 with seed 926.

Real wildlife documentary close-up of a small red hen looking left. The bird turns her eye slightly DOWN towards her chick at lower left, tilts her head to see the baby clearly, slowly straightens up. Her wattles move softly in response, no change in her quiet stance. Small neat beak remains closed throughout. Beautiful layer of reddish feathers moving faintly with her breath. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### chick-peck (Grain)

Crop 518, 392, 1094, 888. Render 448 × 384 with seed 972 for 3.45 seconds.

A very small, fluffy yellow chick turns and runs a few tiny quick steps to the LEFT, using its two little orange feet, towards a yellow grain of corn lying on the ground just left of its toes. It bends down to peck a kernel once with its small orange beak, then springs upright, turns round to the right and takes two little running steps back to its original spot. Two tiny wings flutter by its sides. Show one little chick with its whole body in view, clear lifelike footfalls on the dirt, a soft moving shadow under the feet. No new objects. Real-time, photoreal farm documentary. Single completely locked tripod shot. Return to the same starting place. Keep all markings, size, legs, light, background objects and shadows consistent, with correct weight, realistic anatomy, natural motion. Camera remains absolutely still, no cuts, no text or music.

## sun-3

### Main frame

A genuine farm documentary still, a single unbroken photograph. Widescreen 16:9 ultra-real, one natural photograph captured by a professional National Geographic wildlife photographer at a Vermont hill farm, late spring. Camera locked off at low animal-eye height, 40 mm rectilinear lens f/7.1, captivating true-to-life detail, sharp, crisp, luminous expressive animal eyes with beautiful natural catchlights, raking warm light from the left catching individual strands, soft believable contact shadows. All animals are living animals photographed in focus in the same plane. Endearing calm comfortable animals. With a generous gap of clear background between every animal, NO overlapping. All facing the viewer in three-quarter portrait or gentle profile, visible FULL bodies and feet. Composition for a very wide film screen: the upper third of image across the center must be EMPTY pristine sky above low distant green hills with a touch of mist and low fence. Keep the feet on a line about 74% down the frame with AMPLE ground covering all of the bottom quarter and leave margins on both sides. Lower quarter clear, textured ground only. No sun disc, no moon, no words, no frame or UI, no drawn elements, no CGI, no other animals except listed, no people. Three real animals in a beautiful green pasture, depth and scale as in real life. Off to left an adorable young golden Shiba Inu dog with a cream chest stands (x=20%) facing slightly towards camera, happy with perky ears and curled tail. Nearer at center (x=46%) a full body poised mallard duck in profile, glossy emerald green head, yellow bill, iridescent blue wing patch, orange webbed feet, faces left. Behind on right at x=76% a single large beautiful brown and white Ayrshire dairy cow with a large white blaze and a pink muzzle stands in 3/4 view facing slightly left, all four hooves visible. A clear gap of pasture between them. Soft airy pink, gold and pale blue sky. A distant red timber dairy barn and stone silo at very left edge, wood fence low along field, dewy fresh very short meadow grass with a few tiny white daisies. Real farm atmosphere.

### Upright extension

Outpaint this exact landscape farm photograph into a very tall vertical 9:16 phone wallpaper. Add a LOT of extra scenery ABOVE and BELOW only. Preserve the ENTIRE original image, in exactly the middle third of the new tall composition. Keep its scale unchanged width-wise, with ALL of the original photo from left edge to right edge and no cropping or moving anything. All the animals should now look proportionally SMALL and occupy the middle third of frame with feet at about 61% height. Upper 40% entirely broad expanse of lovely pale blue hour morning sky and pink natural thin clouds. Ground from 62% down is mostly empty soft meadow grass with tiny daisy flower heads in the foreground, very softly out-of-focus foreground, same beautiful light. No new objects, no sun, no moon, no extra animals and no text. A seamless photorealistic extension.

### Animal performances

#### dog (Dog)

Crop 118, 330, 568, 778. Render 384 × 384 with seed 2083.

A live-action animal documentary close view, a red Shiba Inu dog standing in a sunlit pasture. The happy dog is panting lightly and looks towards the camera. He pulls in his tongue, opens his mouth and gives two quick friendly low barks, slight head lift, his ears swivel before he settles back into panting. His tail wags gently from the base. Four paws firmly planted, no stepping. The eyes, nose and muzzle are realistic, with clean separate features and fine soft fur. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### dog-rest (Friend)

Crop 118, 330, 568, 778. Render 384 × 384 with seed 937.

A live-action animal portrait of a sweet red Shiba Inu dog standing planted in a sunlit pasture. Subtle panting with pink tongue hanging out. The curled tail gives one friendly wag from the base. His head stays still, and his ears swivel. Each eye has its own sharp catchlight. Natural fine fur, realistic nose and lips. The four legs remain motionless in their original positions. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### duck (Mallard)

Crop 548, 390, 960, 802. Render 352 × 320 with seed 2083.

Live wildlife documentary footage of a real male mallard standing still on the ground, side view facing left. The duck raises its head just a little, opens the yellow bill and gives two brief quacks, closes the bill and settles. Tiny lower bill hinges down away from upper bill. The round dark glossy eye with a white catchlight, emerald iridescent feathers, clean white collar, natural neck and wing markings remain clear throughout. Feet firmly planted. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### duck-rest (Bob)

Crop 548, 390, 960, 802. Render 352 × 352 with seed 867.

Live real nature documentary, male mallard standing in the pasture in profile facing left. He looks at something a little to the left and a slight inquisitive lift of his head, slightly ruffles his folded wing feathers then eases back into his resting stance. A blink, yellow bill closed. The white ring around his green neck and bright glossy eye stay clearly visible. His feet rest on ground without moving. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cow (Redcow)

Crop 850, 120, 1320, 592. Render 416 × 384 with seed 903.

A close-up wildlife documentary portrait of a real brown and white dairy cow in a field. She lifts her head just slightly for a low moo, gently drops her lower jaw and opens and closes her lips. Both long ears visible, move independently. She flicks one ear, blinks naturally, and breathes. Moist pink muzzle, dark gentle eyes, individual hairs. Her markings, white blaze, nostrils and the shape of her head stay the same. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cow-rest (Cud)

Crop 850, 120, 1320, 592. Render 384 × 384 with seed 932.

Live close-up portrait from a wildlife film of a quiet red and white dairy cow in a pasture. Still, gently chewing the cud in slow small lateral movements of her closed lips and jaw, swallows, flicks one ear and blinks her long lashes. Her nose is pink and moist with two large defined nostrils. Keep the white blaze on her dark face, both ears and eyes clearly visible. Very calm. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### dog-look (Curious)

Crop 182, 328, 580, 726. Render 384 × 384 with seed 1693.

Animal documentary, close-up portrait of a fluffy orange Shiba Inu dog. The dog hears a soft quacking sound. Both ears prick up and the dog tilts its head inquisitively toward the right edge of the screen as it listens. The head tilts back to level with a blink. Its dark nose, black eyes and pink tongue are clear. The tail swishes slightly at the base. Paws stay firmly on the ground. No jumping, no barking. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### dog-bow (Bow)

Crop 32, 232, 628, 864. Render 416 × 448 with seed 903 for 2.95 seconds.

One adorable lively golden Shiba Inu dog, its whole body in view on a green lawn, is excited to play. Facing the camera it bounces forward onto its front paws and drops into a deep play bow, both forelegs stretched out together on the grass with its white chest and face low down between the front legs and rump held high, its curled tail wagging enthusiastically. Then it springs playfully back up with a quick little hop and lands, looking up happily and panting. Show the elastic natural spring of the four legs and the weight on the grass. Keep face, breed, curled cream-coloured tail, paws and fur identical. Real-time, photoreal farm documentary. Single completely locked tripod shot. Return to the same starting place. Keep all markings, size, legs, light, background objects and shadows consistent, with correct weight, realistic anatomy, natural motion. Camera remains absolutely still, no cuts, no text or music.

#### duck-flap (Flap)

Crop 502, 258, 1094, 850. Render 448 × 448 with seed 786 for 2.95 seconds.

Full body profile of a wild male mallard duck on green grass. The adult drake stands tall, stretches his chest upright and opens both wings wide. A lively burst of two vigorous wing beats, the beautiful blue-purple and white wing panels and long individual grey flight feathers unfold clearly for a moment, then the wings fold neatly back against its flanks. Settles back down on both orange webbed feet in one spot. Its head is emerald green with a bright yellow bill and a thin white neck ring. Small areas of forest, pasture and the cow behind remain completely unchanged. Real-time, photoreal farm documentary. Single completely locked tripod shot. Return to the same starting place. Keep all markings, size, legs, light, background objects and shadows consistent, with correct weight, realistic anatomy, natural motion. Camera remains absolutely still, no cuts, no text or music.

#### Cow tail (Swish)

Crop 1150, 194, 1672, 716. Render 384 × 384 with seed 2027.

A close view of a real white and chestnut dairy cow standing motionless in a meadow, her rear leg, flank and the brown and white markings in clear detail. She flicks her long thin tail from its base in one small whip toward the right, with the tuft of hair following the swing, and it hangs back down against the leg again. Detailed swaying hair at the tip. All four legs stay planted, no steps, no leg motion. The wooden fence, grass, sky and everything in the background stay absolutely still throughout. No particles. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

## sun-4

### Main frame

A genuine farm documentary still, a single unbroken photograph. Widescreen 16:9 ultra-real, one natural photograph captured by a professional National Geographic wildlife photographer at a Vermont hill farm, late spring. Camera locked off at low animal-eye height, 40 mm rectilinear lens f/7.1, captivating true-to-life detail, sharp, crisp, luminous expressive animal eyes with beautiful natural catchlights, raking warm light from the left catching individual strands, soft believable contact shadows. All animals are living animals photographed in focus in the same plane. Endearing calm comfortable animals. With a generous gap of clear background between every animal, NO overlapping. All facing the viewer in three-quarter portrait or gentle profile, visible FULL bodies and feet. Composition for a very wide film screen: the upper third of image across the center must be EMPTY pristine sky above low distant green hills with a touch of mist and low fence. Keep the feet on a line about 74% down the frame with AMPLE ground covering all of the bottom quarter and leave margins on both sides. Lower quarter clear, textured ground only. No sun disc, no moon, no words, no frame or UI, no drawn elements, no CGI, no other animals except listed, no people. Three real animals in the warm earthy paddock. At left (x=19%) a fluffy white woolly sheep with a gentle off-white face, small pink nose, soft light ears and dark eyes faces the camera. Closer at center (x=46%) stands a young chunky pink piglet with big ears, moist snout and curly tail, body turned 3/4 facing viewer. At right (x=76%) a beautiful real chestnut horse with a white blaze, sleek golden brown coat and dark mane and tail faces slightly left, looking at the viewer. Natural sizes and proportions, every hoof firmly on the ground. Enough space between each animal to see all four legs of each. At left edge a red timber stable, at right edge an apple tree, distant fence. Coral apricot sunrise, rays softly backlighting the outlines of their fur. Ochre brown dirt with a few wisps of scattered straw.

### Upright extension

Outpaint this exact landscape farm photograph into a very tall vertical 9:16 phone wallpaper. Add a LOT of extra scenery ABOVE and BELOW only. Preserve the ENTIRE original image, in exactly the middle third of the new tall composition. Keep its scale unchanged width-wise, with ALL of the original photo from left edge to right edge and no cropping or moving anything. All the animals should now look proportionally SMALL and occupy the middle third of frame with feet at about 61% height. Upper 40% entirely broad expanse of lovely apricot sunrise sky with golden clouds against peach-pink. Ground from 62% down is mostly empty textured compacted golden earth with a few real scattered straws, very softly out-of-focus foreground, same beautiful light. No new objects, no sun, no moon, no extra animals and no text. A seamless photorealistic extension.

### Animal performances

#### sheep (Lamb)

Crop 188, 241, 580, 633. Render 352 × 320 with seed 2083.

Documentary footage close-up of a real calm woolly sheep, a young white ewe in a field at golden sunrise. She tips her nose gently up with one soft bleat. The lower jaw drops a little then closes, ears move independently outward and settle. One quick blink. Clear pink nose, moist lips, alert open eyes, individual white wool curls, real sheep anatomy. Subtle and gentle. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep-rest (Fleece)

Crop 188, 241, 580, 633. Render 352 × 352 with seed 917.

Documentary portrait of a young woolly ewe facing the camera in early morning light. The pretty woolly sheep blinks and gently swivels both ears to listen. Closed mouth and relaxed jaw. Dark wet eyes with catchlights, pink snout, feathery wool curls moving with calm breathing. Calm, almost motionless. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig (Muzzle)

Crop 602, 316, 1014, 728. Render 384 × 384 with seed 2027.

Cinematic close up of a real small healthy pink piglet with a curly tail on a farm, facing slightly right. It makes two audible little grunts and raises and wrinkles its snout, parting and closing its jaws twice very distinctly. It perks both large pink ears, gives a little flick of the curly tail, stops and looks ahead. The two real nostrils expand. Dark round shiny eyes, fine pig bristles. Standing securely on the dirt. No walking. Nothing rises from the ground. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig-rest (Sniff)

Crop 552, 308, 1016, 732. Render 384 × 352 with seed 932.

Live-action animal documentary. A pink piglet quietly sniffs with its nose tipped up as it catches a smell. Barely visible quick nose movement and one ear twitches. It blinks with its head mostly still and facing forwards, mouth stays closed, nostrils move as it sniffs. Soft translucent pink ears and fine pale hairs with light behind. Alert, relaxed, still body. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### horse (Nicker)

Crop 944, 62, 1392, 512. Render 448 × 448 with seed 972.

A calm chestnut horse in soft morning light facing the camera, close detail. The real horse quietly nickers to a friend. A natural equine lip vibration, very small opening of the mouth, slight head lift. Nostrils gently expand. Warm brown eyes blink. The two pointed ears quietly pivot in different directions, mane moves like real hairs and settles. Maintain the elongated head and the shape of the muzzle, white blaze, dark nose, lips relaxed with teeth hidden. Quiet and natural. Tiny movements. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### horse-rest (Ears)

Crop 962, 65, 1416, 537. Render 384 × 416 with seed 1067.

A calm live-action detail of an alert real chestnut horse at sunrise. The ears swivel gently forward, one slow gentle blink of the long eyelashes, breathing through its dark velvety nostrils, one tiny independent ear flick. Perfectly still head, lips stay closed throughout. Fine hairs and dark expressive eyes. Real white blaze, tack free, gentle and quiet. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep-look (Attention)

Crop 186, 242, 578, 634. Render 352 × 352 with seed 1792.

Close-up of a real ewe on a farm. Her curly white wool has warm highlights. Both long ears turn toward the right of the screen. She gently turns her head slightly to the right to face her neighbour offscreen who just grunted. She looks back at us with a slow relaxed blink. Mouth closed, moist dark eyes. No chewing. Body remains planted, only the head and ears move. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig-look (Snout)

Crop 552, 308, 1016, 732. Render 384 × 352 with seed 827.

Close-up farm portrait, real live action. A curious pink piglet turns its head slightly toward the left side of the screen, wiggles its snout and twitches its ears to listen. Slight automatic blink. The piglet smells the air with its soft nose, then faces the camera with its mouth closed, bright eyes and both ears pointing up. All four legs remain planted. Warm sunrise behind the hairs on its pink ears. Tiny translucent bristles. Absolutely no stepping, jumping, digging or flying debris. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### horse-run (Canter)

Crop 0, 0, 1672, 941. Render 640 × 352 with seed 975 for 4.9 seconds.

Photoreal farm documentary, one continuous wide tripod shot. A lively chestnut horse on the RIGHT with a white stripe on its forehead springs into a real run. It turns LEFT and canters in a broad arc away from us across the open paddock BEHIND the pink piglet, near the fence, then turns and canters back to its starting place at the right, slowing to a gentle stop. Show the horse actually travelling a considerable distance, full body in side view running. Its hind legs drive off the dirt, neck stretched, legs reach forward with each natural canter stride, flowing mane and long tail, little puffs of golden dust under its hooves. The piglet and the woolly sheep stay at the front, calmly turning their heads to watch the horse pass behind them. Exactly three animals throughout, one horse, one piglet, one sheep. Everything else including the wooden fence, barn and tree stays perfectly still. Light is steady warm sunrise, precise anatomy and natural speed. Absolutely stationary camera. No pan, no zoom, no cuts, no people, no text, no music.

#### pig-root (Root)

Crop 520, 284, 1080, 844. Render 448 × 448 with seed 1693 for 2.9 seconds.

The entire body of one cute pink piglet with a curly tail standing on a farm. The piglet hurries its little front feet forward, dips its head right down to the earth and roots and pushes the soil enthusiastically side to side with its round pink nose. A few tiny crumbs of dirt fall away as its nose nudges the loose soil, then the piglet lifts its chin, sniffs the air and looks back up at the viewer. Its curly tail twitches. Keep two distinct nostrils and the delicate fine hairs on the piglet. Real-time, photoreal farm documentary. Single completely locked tripod shot. Return to the same starting place. Keep all markings, size, legs, light, background objects and shadows consistent, with correct weight, realistic anatomy, natural motion. Camera remains absolutely still, no cuts, no text or music.

#### Standing horse and tail

Full landscape. Render 672 × 384 with seed 318 for 56 frames.

Live action farm documentary in one continuous locked shot on a stationary tripod. The sheep at the left lifts its chin and opens its mouth to bleat while wiggling its ears. In the middle the baby pig sniffs, raises its snout to oink and twitches its pink ears. At right the horse lifts its head a little and gives a gentle whinny, flicks its ears forward and swishes its long tail once. All the animals stay in place. Natural animal movement at normal speed. Their feet remain planted, they look around then settle back to their starting poses. The camera, framing, background and lighting stay perfectly still, no camera movement, no cuts, no music or speech.

## sun-5

### Main frame

A genuine farm documentary still, a single unbroken photograph. Widescreen 16:9 ultra-real, one natural photograph captured by a professional National Geographic wildlife photographer at a Vermont hill farm, late spring. Camera locked off at low animal-eye height, 40 mm rectilinear lens f/7.1, captivating true-to-life detail, sharp, crisp, luminous expressive animal eyes with beautiful natural catchlights, raking warm light from the left catching individual strands, soft believable contact shadows. All animals are living animals photographed in focus in the same plane. Endearing calm comfortable animals. With a generous gap of clear background between every animal, NO overlapping. All facing the viewer in three-quarter portrait or gentle profile, visible FULL bodies and feet. Composition for a very wide film screen: the upper third of image across the center must be EMPTY pristine sky above low distant green hills with a touch of mist and low fence. Keep the feet on a line about 74% down the frame with AMPLE ground covering all of the bottom quarter and leave margins on both sides. Lower quarter clear, textured ground only. No sun disc, no moon, no words, no frame or UI, no drawn elements, no CGI, no other animals except listed, no people. Exactly five animals posing with comfortable gaps in a wide row in a green flowering meadow. From left to right: an upright red and gold rooster with arched black tail in left foreground (x=13%), a single small pink piglet with big ears (x=31%), one woolly white sheep (x=48%), a single emerald-headed mallard drake with orange feet at x=64% in the foreground, and a beautiful large brown and white Ayrshire dairy cow with a large white blaze and pink muzzle standing at the right at x=81%. Realistic proportions with the smaller animals closer to us and larger animals further back, little creatures in front are nice and big enough to see. No animal touches any other. Early morning, joyful bright golden low sunlight with soft blue sky and wispy peach clouds. Short green grass, tiny daisies scattered in near meadow. Low white fence, distant red barn and silo at far left, apple tree at far right. A joyous morning.

### Upright extension

Outpaint this exact landscape farm photograph into a very tall vertical 9:16 phone wallpaper. Add a LOT of extra scenery ABOVE and BELOW only. Preserve the ENTIRE original image, in exactly the middle third of the new tall composition. Keep its scale unchanged width-wise, with ALL of the original photo from left edge to right edge and no cropping or moving anything. All the animals should now look proportionally SMALL and occupy the middle third of frame with feet at about 61% height. Upper 40% entirely broad expanse of lovely sunny blue sky with a few white feathery clouds. Ground from 62% down is mostly empty soft meadow grass with tiny daisy flower heads in the foreground, very softly out-of-focus foreground, same beautiful light. No new objects, no sun, no moon, no extra animals and no text. A seamless photorealistic extension.

### Animal performances

#### rooster (Crow)

Crop 114, 305, 430, 621. Render 352 × 320 with seed 2083.

This is a photoreal wildlife documentary from a stationary tripod. Close-up of a real farm rooster with a bright red textured comb, pointed yellow beak, glossy eye, fine golden neck feathers and wattles. He raises his head slightly and opens his two-part beak to crow, closes his beak and settles again. Clear eye, distinct red comb, visible yellow beak. A very fine small natural movement only. Head stays nearly still. The coat markings, proportions, light and background are consistent. The camera, lens and framing stay absolutely stationary throughout. No cuts or zooms.

#### rooster-rest (Sunrise)

Crop 112, 294, 442, 626. Render 352 × 352 with seed 937.

Natural documentary footage of a stationary real bright red rooster with two golden eyes, alert, facing right. He gently turns and tips his head ever so slightly and blinks. Slight jiggle of the wattle and comb. Beautiful soft red neck feathers move gently against one another with each breath. Keep the beak closed and the comb fully visible, do not raise the head. Quiet. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig (Piglet)

Crop 344, 430, 664, 755. Render 352 × 352 with seed 1126.

An intimate natural documentary close-up of a small baby pink piglet standing in grass facing straight ahead. It sniffs the air twice, gives two tiny oinks with a small motion of its lower lip and wiggles the soft snout up and down. Ear flick and one brief blink. Fine backlit pink hair, little dark shiny eyes, true round pig nose and two clear nostrils, head facing straight ahead. Four feet absolutely still. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig-rest (Wiggle)

Crop 344, 430, 664, 755. Render 352 × 352 with seed 188.

A real little piglet standing quite still on grass facing us in a beautiful natural history close-up. Its pink ears flick outward gently, and the little pig smells the air, a tiny upward twitch of its snout as its nostrils move. Calm blink. Soft pale hairs on his forehead. No stepping. Keep the face looking forwards. Real nose, clear nostrils and dark eyes with catchlights. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep (Bleat)

Crop 654, 232, 1006, 584. Render 384 × 384 with seed 2027.

Live action closeup of a white sheep with natural curly ivory wool facing the camera in the morning. The ewe raises its chin slightly, gently opens its lower jaw to bleat for a moment, showing a hint of a pink tongue in the open mouth. Its two ears flick. It closes its jaw and relaxes and watches ahead again. Detailed wool, pink nostrils, dark moist eyes. Real anatomy. No foot or shoulder movement, stays in place. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep-rest (Wool)

Crop 695, 252, 1012, 570. Render 352 × 352 with seed 937.

A small adult white ewe with thick curly wool in a farm close-up. Quietly observing ahead, she blinks once and flicks an ear as she listens. The nose and mouth are very still. Clear dark oval eyes, distinct horizontal ears and pink snout with individual textured tiny ringlets of off-white wool. Soft subtle breeze. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### duck (Drake2)

Crop 908, 396, 1260, 748. Render 384 × 384 with seed 2027.

Close-up on a real male mallard duck with a bright reflective green head and golden yellow beak facing the right. He makes two clear natural quacks by opening his bill a little, then closing it and opening it again. His head gives a little bob with each quack. Glossy green head, white neck ring, brown breast and finely patterned feathers. Head facing right, relaxed wing. He stays in place. The fence, grass and air remain perfectly still and clear. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### duck-rest (Shine)

Crop 906, 395, 1260, 745. Render 352 × 352 with seed 732.

Authentic wild bird close-up. A beautifully marked male duck stands with both feet planted firmly on grass, beak pointing to the right and always closed. He lifts his head slightly, blinks once and resettles his wing feathers. A little movement of his breast feathers with his breathing. Sunlight shimmers on his dark green head. Very gentle, calm almost motionless. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cow (Poppy)

Crop 1040, 130, 1424, 514. Render 416 × 416 with seed 972.

Closeup of a real red and white cow on a farm calmly looking ahead, her pink wet nose with distinct little dark freckles in clear focus. The brown eyes blink once. Her lower jaw drops and her lips part into a relaxed oval as she lets out one gentle low sustained moo and closes her mouth again. Ears remain spread wide, one soft flick of her right ear. Maintain her white blaze on her forehead, individual black spots on her nose, fine chestnut fur and both eyes brown throughout the shot. Stable upright neck, no walking, no steps. Absolutely fixed cloudless blue sky behind the head. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### cow-rest (Calf)

Crop 1056, 148, 1404, 496. Render 352 × 352 with seed 1067.

Documentary portrait of a calm real brown dairy cow, her beautiful large eyes look ahead. A single slow gentle blink and tiny movements of her ears, one ear flick followed by a soft breath. Wet pink speckled nose, white blaze, soft ears with wet dark eyes and long eyelashes. Essentially motionless, mouth always closed and jaw relaxed. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### pig-look (Sorrel)

Crop 342, 418, 676, 752. Render 352 × 352 with seed 740.

Tight live action closeup of a real little pink piglet, quiet and curious. Its large delicate triangular ears swivel. It turns its head slightly toward the right edge of the screen and sniffs the breeze twice with its round snout and nostrils, then faces the camera again. Soft translucent pink ears, real skin and short white bristles. Clear soft dark eyes and two nostrils, mouth shut. Still legs and shoulders, neck movement only. No debris. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep-look (Ewe)

Crop 676, 244, 1028, 596. Render 352 × 352 with seed 1693.

A real fluffy white sheep in warm daylight in a wildlife film. Her ears turn first. The sheep turns its face a little toward screen left, listens to the tiny pig on the left out of frame, and turns forward again. The corners of her eyes crinkle, a slow blink. Detailed white curly fleece catches the light. Mouth closed, body at rest, only the head and ears move. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.

#### sheep-hop (Spring)

Crop 590, 182, 974, 770. Render 352 × 512 with seed 937 for 2.95 seconds.

A single woolly young sheep on four sturdy legs standing on green grass makes one lively playful spring into the air like a lamb. It bends its legs, takes off from the ground with all four hooves, shows a clear gap under all four feet with the little legs folded slightly, lands firmly back on the grass, knees gently absorbing the landing, and lifts its chin. The fleece ripples softly, ears lift and flop. Real gravity. A small hop on the spot, not a high jump. The nose, two ears and four legs remain distinct. No other animals arrive. Real-time, photoreal farm documentary. Single completely locked tripod shot. Return to the same starting place. Keep all markings, size, legs, light, background objects and shadows consistent, with correct weight, realistic anatomy, natural motion. Camera remains absolutely still, no cuts, no text or music.

#### Cow tail (Sway)

Crop 1178, 181, 1672, 675. Render 384 × 384 with seed 903.

In a close farm documentary shot of a standing brown and white dairy cow the thin blond tail at the right of her hind leg swishes once to the right to brush away a fly then hangs straight down behind her leg as before. A delicate slow movement of the tuft at the tip. The legs and hooves stay absolutely still on the turf. The cow is calmly standing at rest and the distinctive markings on her coat and shape of her body are unchanged. The grass, fence and tree remain absolutely still. No particles or extra objects. Photorealism, normal real time, very small natural movements as in a real animal. Return to the original resting pose. Lighting and distant scenery remain absolutely still. Locked camera on a tripod, no cuts, no lens or frame changes. No text, voice or music.
