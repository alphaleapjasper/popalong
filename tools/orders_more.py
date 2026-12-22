"""Art for the second set of ten books. Same layout as the lists in make_brief.py."""

from __future__ import annotations

Cell = tuple[str, str, str, str]

SHEETS: dict[str, list[Cell]] = {
    # The Tortoise and the Hare
    "chars-hare-1": [
        ("hare-ready", "a tall brown hare in a red scarf", "hands on hips, proud smile", "bouncing on the spot and laughing, mouth open"),
        ("tortoise-ready", "a small green tortoise in a blue cap", "standing, calm smile", "waving one foot, mouth open"),
        ("robin-flag", "a round robin holding a small chequered flag", "flag lowered", "flag swung up high, beak wide open"),
    ],
    "chars-hare-2": [
        ("hare-run", "the same brown hare in a red scarf, seen from the side, running to the right", "mid run", "at top speed, ears and scarf streaming back, puffs of paper dust"),
        ("tortoise-walk", "the same green tortoise in a blue cap, seen from the side, walking to the right", "one slow step", "big determined step, small sweat drop, smiling"),
        ("hedgehog-cheer", "a small hedgehog holding two yellow pom-poms", "pom-poms down", "jumping, pom-poms up, cheering"),
    ],
    "chars-hare-3": [
        ("hare-nap", "the same brown hare in a red scarf, lying on its back on grass", "asleep, smiling, paws behind head", "snoring, mouth open, a big snore bubble"),
        ("ladybird", "a red ladybird with black spots and a friendly face", "wings closed", "wings open, flying"),
        ("mole", "a small velvety mole with round glasses in a molehill", "only the head peeking out", "popped right up, arms wide, surprised smile"),
    ],
    "chars-hare-4": [
        ("tortoise-win", "the same green tortoise in a blue cap with a gold winner's cup", "holding the cup, smiling", "lifting the cup high, laughing, confetti"),
        ("hare-late", "the same brown hare in a red scarf", "out of breath, hands on knees", "clapping and smiling"),
        ("party-balloons", "a bunch of five bright party balloons tied together, each with a tiny smile", "upright", "one balloon popping into paper confetti, the others surprised"),
    ],
    # The Fox and the Grapes
    "chars-grapes-1": [
        ("fox-hungry", "an orange fox in a green waistcoat", "rubbing its tummy, looking up", "licking its lips, paws up"),
        ("fox-jump", "the same fox in a green waistcoat", "crouching, ready to jump", "leaping straight up, arms stretched, mouth open"),
        ("fox-fall", "the same fox in a green waistcoat", "running to the right", "sitting on its bottom on the ground, dizzy, small paper stars around its head"),
    ],
    "chars-grapes-2": [
        ("fox-cross", "the same fox in a green waistcoat", "arms folded, frowning", "nose in the air, eyes closed, turning away"),
        ("fox-happy", "the same fox in a green waistcoat", "smiling, one paw held out", "happily eating purple grapes, cheeks full"),
        ("grape-bunch", "a big bunch of purple grapes hanging from a leafy vine branch, no face", "hanging straight", "swinging to one side, leaves flying"),
    ],
    "chars-grapes-3": [
        ("crow", "a glossy black crow with a yellow beak", "standing", "laughing, wings open, beak wide open"),
        ("bee", "a round fuzzy bee with a smile", "hovering", "looping, dotted flight trail behind it, mouth open"),
        ("squirrel-helper", "a red squirrel sitting on a branch with a bunch of purple grapes", "holding the grapes", "dropping the grapes down, laughing"),
    ],
    # The Boy Who Cried Wolf
    "chars-wolf-1": [
        ("shepherd", "a shepherd boy with curly dark hair, a straw hat, a blue tunic and a wooden crook", "standing, looking bored", "a huge yawn, stretching"),
        ("shepherd-shout", "the same shepherd boy", "hands cupped round his mouth, cheeky smile", "shouting with his mouth wide open, laughing"),
        ("shepherd-scared", "the same shepherd boy", "worried, holding his hat", "calling for help, both arms waving"),
    ],
    "chars-wolf-2": [
        ("shepherd-sorry", "the same shepherd boy", "head bowed, hands together, sorry", "hugging a small white lamb, smiling"),
        ("lamb", "a tiny white lamb with a pink nose", "standing", "bleating, little jump"),
        ("wolf", "a grey wolf, sly but not frightening, with a bushy tail", "tiptoeing to the left", "howling, head thrown back"),
    ],
    "chars-wolf-3": [
        ("baker", "a round friendly woman baker with a white hat and apron", "running, holding a rolling pin", "hands on hips, cross, eyebrows down"),
        ("farmer", "a tall farmer with a grey beard, green hat and boots", "running, holding a broom", "scratching his head, puzzled"),
        ("sheepdog", "a black and white sheepdog", "sitting", "barking, one paw up"),
    ],
    # The Lion and the Mouse
    "chars-lion-1": [
        ("lion-sleep", "a big golden lion with a fluffy orange mane, lying down", "fast asleep, smiling", "snoring, mouth open, mane blown forward"),
        ("lion-roar", "the same lion, sitting up", "grumpy, just woken, eyebrows down", "a giant roar, mouth wide open, mane spread"),
        ("lion-laugh", "the same lion, sitting", "smiling kindly", "laughing, eyes closed, paws on tummy"),
    ],
    "chars-lion-2": [
        ("lion-net", "the same lion caught under a brown rope net", "sad, looking out through the net", "struggling, calling for help"),
        ("lion-friends", "the same lion with a tiny grey mouse in a red neckerchief standing on his head", "both smiling", "both cheering, arms up"),
        ("mouse-run", "a tiny grey mouse in a red neckerchief", "running to the right", "jumping in surprise, squeaking"),
    ],
    "chars-lion-3": [
        ("mouse-plead", "the same tiny grey mouse in a red neckerchief", "paws together, asking nicely", "one paw raised in a promise, smiling"),
        ("mouse-nibble", "the same tiny grey mouse with a thick brown rope", "holding the rope", "nibbling the rope, bits flying, the rope snapping"),
        ("meerkat", "a slim sandy meerkat", "standing tall, looking out", "ducking down, paws over eyes"),
    ],
    # The North Wind and the Sun
    "chars-wind-1": [
        ("wind", "the North Wind as a big blue-grey cloud with a face, bushy eyebrows and swirls", "proud smile", "cheeks puffed out, blowing white paper swirls to the left"),
        ("wind-puff", "the same wind cloud, tired and pink in the face", "taking a deep breath", "blowing as hard as it can, eyes shut, huge swirls to the left"),
        ("wind-friend", "the same wind cloud, soft and pale blue", "shy smile", "blowing a gentle little breeze with tiny leaves"),
    ],
    "chars-wind-2": [
        ("traveller", "a cheerful man with a moustache in a long red buttoned coat and yellow scarf, walking to the right", "walking", "waving, mouth open"),
        ("traveller-cold", "the same man in the red coat", "shivering, holding his collar", "hugging the coat very tightly, scarf blown sideways, eyes shut"),
        ("traveller-warm", "the same man", "red coat still on, wiping his forehead", "coat off and over his arm, white shirt, big happy smile"),
    ],
    "chars-wind-3": [
        ("hat", "a brown felt hat with a feather, no face", "resting", "tumbling in the air, small swirl lines"),
        ("kite", "a diamond kite in red, yellow and blue with a smiling face and a ribbon tail", "upright", "swooping, tail curled, laughing"),
        ("flower-bud", "a pink tulip with a sleepy face", "closed bud, eyes shut", "wide open bloom, happy face"),
    ],
    # Stomp, Stomp, Dinosaurs!
    "chars-dino-1": [
        ("trex", "a friendly green Tyrannosaurus rex with tiny arms", "standing, smiling", "roaring, mouth wide open, one foot stamping"),
        ("triceratops", "an orange Triceratops with three cream horns and a frill", "standing", "stamping, mouth open, head up"),
        ("dino-egg", "a big cream egg with blue spots in a nest of twigs", "whole egg", "cracked open, a tiny blue baby dinosaur popping out, smiling"),
    ],
    "chars-dino-2": [
        ("brachiosaurus", "a very tall teal Brachiosaurus with a long neck", "neck lowered, smiling", "neck stretched right up, munching a leafy branch"),
        ("stegosaurus", "a purple Stegosaurus with a row of yellow plates on its back and a spiked tail", "standing", "tail swinging, mouth open"),
        ("ankylosaurus", "a chunky brown Ankylosaurus with armour and a club tail", "standing", "tail club raised, laughing"),
    ],
    "chars-dino-3": [
        ("baby-trike", "a tiny yellow baby Triceratops", "sitting", "jumping, mouth open"),
        ("pteranodon", "a red and cream Pteranodon with a long crest", "gliding, wings wide", "wings raised, beak open"),
        ("plesiosaur", "a blue Plesiosaur with a long neck and flippers, in a little paper wave", "swimming, smiling", "splashing, neck up, mouth open"),
    ],
    "chars-dino-4": [
        ("parasaurolophus", "a pink Parasaurolophus with a long curved crest", "standing", "tooting like a trumpet, head up, mouth open"),
        ("baby-rex", "a tiny green baby Tyrannosaurus with a blue blanket", "awake, holding the blanket", "curled up asleep under the blanket"),
        ("volcano", "a round friendly volcano with a sleepy face", "a small puff of smoke", "erupting red and orange paper streamers, surprised happy face"),
    ],
    # How a Fire Engine Works
    "chars-fire-1": [
        ("firefighter-pole", "a woman firefighter in a yellow and navy uniform on a shiny brass pole", "sliding down the pole", "landed at the bottom, saluting, smiling"),
        ("alarm-bell", "a round red alarm bell with a face", "still", "ringing hard, zigzag sound lines, mouth open"),
        ("helmet-boots", "a yellow firefighter helmet sitting on top of a pair of big black boots with yellow trim", "standing neatly", "helmet jumping up, boots kicking"),
    ],
    "chars-fire-2": [
        ("dalmatian", "a white Dalmatian puppy with black spots and a red collar", "sitting", "barking, ears up"),
        ("siren", "a big blue flashing siren light with a face", "light off", "light flashing, blue and yellow rays, mouth open"),
        ("engine-tank", "a red fire engine seen from the side, heading right, with one side cut away to show a big blue water tank and a pump with pipes inside", "tank full and still", "water rushing from the tank through the pump, arrows of water"),
    ],
    "chars-fire-3": [
        ("hose", "a firefighter's hose with a brass nozzle and a small smiling face on the nozzle", "rolled up in a neat coil", "unrolled, spraying a big arc of blue paper water"),
        ("ladder-truck", "a red ladder truck seen from the side, heading right, with a friendly face", "ladder folded flat", "ladder stretched very high, up to the top right"),
        ("firefighter-climb", "a man firefighter with a beard in a yellow and navy uniform on a piece of silver ladder", "standing on the ladder", "climbing, waving one hand"),
    ],
    "chars-fire-4": [
        ("cat-tree", "a small grey kitten on a leafy branch", "holding on tight, worried", "jumping down, happy, paws out"),
        ("flame", "a small orange flame with a cheeky face on a pile of leaves", "burning", "gone out: only a white puff of steam with a surprised face"),
        ("firefighter-hose", "the same woman firefighter holding a hose", "ready, hose pointing right", "spraying a big arc of blue paper water to the right"),
    ],
    # Zoom to the Moon
    "chars-space-1": [
        ("astronaut", "a girl astronaut with dark plaits in a white and orange space suit", "helmet under one arm, smiling", "helmet on, both thumbs up"),
        ("rocket", "a red and white rocket with round windows and a friendly face, standing upright on its fins", "standing still", "shaking, orange flames and big smoke puffs at the bottom, mouth open"),
        ("robot", "a small square silver robot with round yellow eyes", "arms down", "arms up, antenna flashing, mouth open"),
    ],
    "chars-space-2": [
        ("count-light", "a round lamp on a short stand, no number on it", "lamp off, grey", "lamp glowing bright yellow with rays"),
        ("rocket-fly", "the same red and white rocket flying up to the right", "small flame", "big flame, star trail, laughing"),
        ("earth", "the planet Earth with blue seas, green land, white clouds and a face", "smiling", "winking and laughing"),
    ],
    "chars-space-3": [
        ("satellite", "a silver satellite with two blue solar panels and a face", "floating", "sending yellow signal waves, mouth open"),
        ("astronaut-bounce", "the same girl astronaut with her helmet on, holding a small plain orange flag", "standing", "jumping very high, knees up, laughing"),
        ("moon-buggy", "a white moon buggy with four big wheels and a friendly face, seen from the side, heading right", "parked", "bouncing, wheels off the ground, laughing"),
    ],
    "chars-space-4": [
        ("alien", "a small friendly lime green alien with three eyes, in a grey moon crater", "only its eyes peeking out", "popped up, waving four arms, smiling"),
        ("saturn", "the planet Saturn, golden with wide rings and a face", "smiling", "rings tilted, laughing"),
        ("mars", "the planet Mars, rusty red with craters and a face", "smiling", "laughing, small dust swirl"),
    ],
    # The Little Seed
    "chars-seed-1": [
        ("seed", "a striped sunflower seed with a face in a small mound of brown soil", "fast asleep", "awake, yawning and stretching two tiny arms"),
        ("worm", "a pink earthworm with a smile, half out of the soil", "resting", "wiggling in an S shape, laughing"),
        ("rain-cloud", "a soft grey cloud with a kind face", "no rain", "raining big blue paper drops, mouth open"),
    ],
    "chars-seed-2": [
        ("seed-root", "the same striped seed cut away under the soil", "one tiny white root", "long white roots spreading down, drinking happily"),
        ("sprout", "a small green shoot in a mound of soil, with a face", "bent over, just out of the soil", "standing up straight with two open leaves, smiling"),
        ("sunflower-bud", "a sunflower plant with a closed green bud and a face", "short stem, two leaves", "a very tall stem, at least twice as high, many leaves, bud at the top"),
    ],
    "chars-seed-3": [
        ("gardener", "a small girl with short black hair, green overalls and red wellies", "holding a yellow watering can", "pouring water from the can, amazed face"),
        ("gardener-seeds", "the same small girl", "holding sunflower seeds in her open hands", "scattering seeds in the air, laughing"),
        ("puddle-duck", "a yellow duckling in a red rain hat in a small blue puddle", "standing", "jumping, big splash"),
    ],
    # How Do You Feel?
    "chars-feel-1": [
        ("elephant-happy", "a small blue elephant", "smiling", "dancing, ears spread wide, trunk up, laughing"),
        ("ball", "a big beach ball in red, yellow and blue with a smile", "on the ground", "squashed in a bounce, laughing"),
        ("penguin-sad", "a small penguin", "sad, one tear, an ice cream cone dropped on the ground", "smiling again, wings open wide for a hug"),
    ],
    "chars-feel-2": [
        ("teddy", "a soft brown teddy bear with a patch", "sitting", "arms wide open for a hug, smiling"),
        ("tiger-angry", "a small orange tiger", "angry, red cheeks, fists tight, steam from its ears", "calm, eyes closed, one paw on its tummy, breathing out"),
        ("toy-windmill", "a toy paper windmill on a stick in four colours", "still", "spinning fast, curved motion lines"),
    ],
    "chars-feel-3": [
        ("bunny-scared", "a small white bunny", "scared, hiding under a blue blanket with only its eyes and ears showing", "blanket down, relieved smile, holding the blanket"),
        ("lamp", "a small bedside lamp with a yellow shade and a face", "off, sleepy", "on, glowing with warm yellow rays, smiling"),
        ("coat-stand", "a coat stand with a long coat and hat", "dark blue and grey, looking like a spooky shadow with two glowing eyes", "in bright colours, plainly just a coat and hat, with a friendly smile"),
    ],
}

SCENES: dict[str, tuple[str, str]] = {
    "scene-hare-1": ("a sunny village green with thatched cottages, bunting and a wooden start arch without writing in the middle", "a low hedge with daisies and small flags"),
    "scene-hare-2": ("a winding country path over rolling green hills with round trees and a blue sky", "long grass, poppies and a wooden fence"),
    "scene-hare-3": ("a quiet meadow under one huge shady oak tree on the right, warm afternoon sky", "clover, dandelions and mushrooms"),
    "scene-hare-4": ("a hilltop path at golden hour with a stone bridge and far away flags", "ferns, stones and yellow flowers"),
    "scene-hare-5": ("a finish line with a big red ribbon arch without writing, tents and bunting, bright sky with clouds", "a hedge covered in flowers and rosettes"),
    "scene-grapes-1": ("a sunny vineyard on a hill with a stone farmhouse on the left and rows of green vines", "grass with small purple flowers and stones"),
    "scene-grapes-2": ("a tall wooden trellis covered in vine leaves along the top against a bright blue sky", "wild flowers and curly vine shoots"),
    "scene-grapes-3": ("a leafy vineyard path with a wooden gate and warm yellow sky", "tufts of grass, pebbles and fallen vine leaves"),
    "scene-grapes-4": ("the same vineyard under a cool grey-green cloudy sky", "thistles, long grass and a wooden bucket"),
    "scene-grapes-5": ("a golden evening vineyard with lanterns hanging from the trellis", "baskets full of purple and green grapes with leaves"),
    "scene-wolf-1": ("green mountain meadows with a small village and a church tower far away, blue sky", "a dry stone wall with grass and buttercups"),
    "scene-wolf-2": ("a hillside with a path up from village houses with red roofs", "a wooden sheep fence with grass"),
    "scene-wolf-3": ("the same hillside in the afternoon with long shadows and orange clouds", "a wooden sheep fence with thistles"),
    "scene-wolf-4": ("a dusky purple pine forest at the edge of a meadow", "dark bushes, ferns and stones"),
    "scene-wolf-5": ("a cosy evening village square with lit windows and a warm pink sky", "a low hedge with lanterns and flowers"),
    "scene-lion-1": ("a golden savannah with flat-topped acacia trees and far blue hills", "tall yellow grass and round rocks"),
    "scene-lion-2": ("a rocky lion den in warm orange stone with acacia trees at both ends", "dry grass, pebbles and small cactus flowers"),
    "scene-lion-3": ("an open savannah with a blue waterhole and zebras tiny in the distance", "reeds, grass and white flowers"),
    "scene-lion-4": ("a leafy jungle edge with hanging vines and tall trees in deep green", "big leaves, roots and ferns"),
    "scene-lion-5": ("a glowing pink and orange savannah sunset with acacia trees", "tall grass with red and yellow flowers"),
    "scene-wind-1": ("a wide pale blue sky with small clouds over a winding road and hills", "a grassy bank with milestones without writing"),
    "scene-wind-2": ("a windy grey-blue sky with swirling clouds and trees bent to the left", "bent grass and flying autumn leaves"),
    "scene-wind-3": ("a stormy dark blue sky with big paper swirls and bare trees bent to the left", "bushes blown to the left, puddles and leaves"),
    "scene-wind-4": ("a clear warm yellow and blue sky over green hills and an orchard", "closed and open tulips in every colour"),
    "scene-wind-5": ("a gentle spring sky with soft clouds, blossom trees at both ends and a lake", "a flowery meadow with a picnic rug and basket"),
    "scene-dino-1": ("a prehistoric jungle with giant tree ferns, palms and rocky cliffs", "ferns, cycads and round stones"),
    "scene-dino-2": ("very tall prehistoric trees with leaves only at the top, a waterfall on the left", "horsetail plants and big leaves"),
    "scene-dino-3": ("a sunny prehistoric plain with orange rocks and a wide river", "tufts of fern, red flowers and stones"),
    "scene-dino-4": ("a prehistoric sea with white chalk cliffs at both ends and a wide sky", "blue waves with white foam and shells"),
    "scene-dino-5": ("a deep violet evening with giant ferns, hills and stars", "sleepy ferns, moss and small glowing mushrooms"),
    "scene-fire-1": ("the inside of a fire station with red lockers, hooks with coats, a round window and big doors", "a low shelf with helmets, buckets and rolled hoses"),
    "scene-fire-2": ("a city street with tall colourful buildings, shops without writing and trees", "a pavement with parked bicycles, bushes and lamp posts"),
    "scene-fire-3": ("a fire station yard with a big red door, a tower and a blue sky", "a low brick wall with a fire hydrant and flower pots"),
    "scene-fire-4": ("a leafy park with one very tall tree on the left and town houses behind", "flower beds, a park bench and grass"),
    "scene-fire-5": ("a town square in soft evening light with a fountain and happy houses with lit windows", "a hedge with flowers and small flags"),
    "scene-space-1": ("a rocket launch site at dawn with a tall orange launch tower and round white buildings", "a low fence, control boxes and tufts of grass"),
    "scene-space-2": ("a launch pad with a big orange tower on the right and a purple dawn sky with stars", "big soft white smoke puffs"),
    "scene-space-3": ("deep blue space with stars, a swirling galaxy and small comets", "the curved top of a blue and white atmosphere with thin clouds"),
    "scene-space-4": ("the grey Moon with mountains and craters under a black starry sky", "a strip of grey Moon craters and rocks"),
    "scene-space-5": ("purple and pink space with a glowing nebula, stars and small comets", "golden star dust and small asteroids"),
    "scene-seed-1": ("a cut-away garden: a thin strip of green grass and pale sky at the top, and deep brown soil layers below with stones and roots", "dark soil with pebbles, a snail shell and tiny roots"),
    "scene-seed-2": ("a rainy garden with grey-blue sky, a shed on the left and wet green hedges", "puddles, wet grass and big leaves with drops"),
    "scene-seed-3": ("a fresh spring garden with a white fence, a shed on the left and clear blue sky", "small green shoots, grass and white daisies"),
    "scene-seed-4": ("a summer vegetable garden with bean poles, a greenhouse on the right and blue sky", "lettuces, carrots, strawberries and flower pots"),
    "scene-seed-5": ("a field of tall yellow sunflowers without faces under a golden sky", "sunflower leaves, poppies and cornflowers"),
    "scene-feel-1": ("a bright playground with a slide, swings and rainbow bunting", "grass with toy blocks and yellow flowers"),
    "scene-feel-2": ("a seaside promenade with an ice cream cart on the left, pale blue rainy sky", "sand with shells and a small red bucket"),
    "scene-feel-3": ("a playroom with warm red and orange walls, shelves of toys and a window", "a row of toy building blocks and books without writing"),
    "scene-feel-4": ("a dark blue bedroom at night with a bed, a window with stars and a round rug", "soft toys and slippers in dark blue light"),
    "scene-feel-5": ("a sunny hill with a big friendly tree and a soft rainbow", "flowers in every colour with butterflies"),
}

GROUNDS: dict[str, str] = {
    "ground-hare": "a sandy race track curving gently from left to right over soft green grass",
    "ground-grapes": "warm dry earth and pale green grass patches with a few painted vine leaves",
    "ground-wolf": "a mountain meadow in fresh soft greens with tiny white flower dots",
    "ground-lion": "golden savannah earth with straw yellow grass patches",
    "ground-wind": "a pale winding road over soft green grass",
    "ground-dino": "prehistoric earth in mossy green and warm brown with a few big faint three-toed footprints",
    "ground-fire": "a pale grey station yard with one wide yellow painted stripe",
    "ground-space": "the grey surface of the Moon with a few soft round craters",
    "ground-seed": "rich brown garden soil with soft green grass patches",
    "ground-feel": "a soft playroom rug in pale pastel patches of yellow, pink, blue and green",
}

COVERS: dict[str, str] = {
    "cover-hare": "the green tortoise in a blue cap walking calmly past the brown hare in a red scarf, who is asleep under a tree; fresh green and sky blue",
    "cover-grapes": "the orange fox in a green waistcoat leaping up towards a big bunch of purple grapes on a vine; warm lilac background",
    "cover-wolf": "the shepherd boy in a straw hat shouting with his hands round his mouth, white sheep around him, a grey wolf's tail behind a bush; meadow green and orange sky",
    "cover-lion": "the big golden lion lying down with the tiny grey mouse in a red neckerchief standing on his nose; warm orange background",
    "cover-wind": "a big blue cloud with a face blowing from one side and a smiling golden sun on the other, the man in a red coat walking between them; pale blue background",
    "cover-dino": "the friendly green Tyrannosaurus stamping through giant ferns with an orange Triceratops and a red Pteranodon flying above; teal background",
    "cover-fire": "a red fire engine with a friendly face and its ladder raised, the woman firefighter waving, a Dalmatian puppy beside it; bright yellow background",
    "cover-space": "the red and white rocket with a face flying past a big cream moon, the girl astronaut waving from the window; deep violet background with stars",
    "cover-seed": "a small green sprout with a smiling face standing in brown soil, a bee and a watering can beside it; sunny pale yellow background",
    "cover-feel": "the blue elephant, the penguin, the orange tiger and the white bunny side by side, each with a different feeling on its face; soft coral pink background",
}
