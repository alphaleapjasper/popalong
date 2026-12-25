"""Green hills: The Tortoise and the Hare, The Boy Who Cried Wolf, and the hillside where everybody meets."""
import math

from kit import alive, any_of, bring, feet, METRE, mixed, oval, register, wavy

PLACES, place = register()
FRESH, SUMMER, LATE = (0.85, 1.3, 0.5), (1.1, 1.3, 0.5), (1.5, 1.3, 0.5)

def hills(p, stand_clear, seed=1, trees=(), green=FRESH, path=True, flowers=(0.9, 0.9), far=(0.05, 0.085, 0.022), tall=1.15, page_grass=0.5, rise=0.75, back=0.5):
    turf = ['leafy_grass', 'grass_path_2']; soil = mixed('soil', turf, 1.5, tint=(0.34, 0.42, 0.2), far=far); page = mixed('page', turf, 1.2, tint=(0.42, 0.5, 0.26), patch=1.0)
    p.land(soil, rise=rise, seed=seed, far=back); p.book(page, (.1, .2, .06))
    way = lambda x: 0.62 + 0.14 * math.sin(x * 0.8 + seed) + max(0, abs(x) - 4) * 0.05 * math.sin(seed)
    if path: p.track(mixed('dirt', ['dry_mud_field_001', 'gravelly_sand'], 1.1, tint=(0.95, 0.85, 0.72)), way, 0.46)
    on_path = lambda x, z: path and abs(z - way(x)) < 0.4
    clear = lambda x, z: on_path(x, z) or (p.on_page(x, z) and stand_clear(x, z))
    grown = lambda x, z: 0.0 if clear(x, z) else min(1, max(0.12, 0.8 + 0.4 * wavy(x * 1.4, z * 1.6, seed + 5)))
    p.turf(['grass_medium_01', 'grass_medium_02'], 1900, tall=tall, thin=grown, seed=seed, tint=green, z0=-15, x0=-14, x1=14, page=page_grass)
    p.turf(['grass_medium_01', 'grass_medium_02'], 150, tall=tall * 1.7, thin=lambda x, z: 0 if p.on_page(x, z) or clear(x, z) else 1, seed=seed + 9, tint=green, z0=-46, x0=-32, x1=32, cell=1.4)
    bloom = lambda x, z: 0 if clear(x, z) else max(0, 0.45 + 0.7 * wavy(x * 0.9, z * 1.1, seed + 2))
    p.turf(['dandelion_01'], 16 * flowers[0], tall=1.0, thin=bloom, seed=seed + 20, z0=-9, x0=-11, x1=11, cell=1.0, page=0.7, kinds=6, front=4.8)
    p.turf(['flower_gazania', 'flower_ursinia'], 12 * flowers[1], tall=0.62, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 - 0.8 * wavy(x * 0.8, z, seed + 4)), seed=seed + 21, z0=-9, x0=-11, x1=11, cell=1.0, page=0.7, kinds=6, front=4.8)
    for kind, x, z, high, turn in trees: p.put(kind, x, z, tall=high, turn=turn, tint=(0.95, 1.05, 0.75))
    p.strew(['tree_small_02', 'island_tree_02'], 26, -46, 46, -100, -34, (3.4, 6.5), tint=(0.8, 0.95, 0.7), sink=0.1)
    p.strew(['shrub_02', 'searsia_lucida'], 16, -20, 20, -30, -6, (0.4, 0.9), tint=(0.8, 1.0, 0.6))
    p.strew(['boulder_01', 'rock_07'], 7, -15, 15, -20, -4.5, (0.25, 0.8), sink=0.12)

def fence(p, x0, x1, z, seed=0):
    """Posts and rails, a little crooked, as they get."""
    from kit import paint, slab
    import random
    r = random.Random(seed); wood = mixed('fence', ['weathered_planks', 'rough_wood'], 0.5, tint=(0.8, 0.75, 0.68)); x = x0
    while x < x1 + 0.01:
        y = p.ground(x, z); slab(x - 0.035, x + 0.035, z - 0.035, z + 0.035, y + 0.42 + r.uniform(-.02, .02), wood, 0.5, 0.008)
        if x + 0.9 < x1 + 0.01:
            for high in (0.14, 0.27): slab(x, x + 0.9, z - 0.018, z + 0.012, y + high + 0.05 + r.uniform(-.012, .012), wood, 0.055, 0.006)
        x += 0.9

@place('hare-1')
def start_line(p):
    p.sky('golden_gate_hills', look=0.86, ev=0.95, sun=2.8)
    hills(p, feet((-0.5, 0.5, 0.6), (0.14, 0.68, 0.6), (0.68, 0.5, 0.42)), seed=2, trees=(('tree_small_02', -5.4, -4.6, 4.4, 20), ('tree_small_02', 6.6, -7.4, 4.8, 200), ('island_tree_02', 3.6, -12, 3.8, 70)))

@place('hare-2')
def far_ahead(p):
    p.sky('spaichingen_hill', look=0.4, ev=1.0, sun=2.6)
    hills(p, feet((0.42, 0.36, 0.75), (-0.4, 0.62, 0.6), (0.66, 0.84, 0.36)), seed=5, green=SUMMER, trees=(('island_tree_02', -6.2, -6.4, 3.8, 130), ('tree_small_02', 5.2, -10.5, 4.6, 40), ('tree_small_02', 9.5, -7, 4.8, 300)))

@place('hare-3')
def under_the_tree(p):
    p.sky('lilienstein', look=0.92, ev=1.2, sun=2.8, colour=(1, .86, .66))
    hills(p, feet((0.3, 0.5, 0.9), (-0.2, 0.82, 0.3), (-0.62, 0.56, 0.5)), seed=8, green=SUMMER, trees=(('tree_small_02', 2.3, -2.9, 4.6, 80), ('tree_small_02', -7.4, -8.6, 5, 0), ('island_tree_02', -3.4, -14, 4, 200)))

@place('hare-4')
def tiptoe(p):
    p.sky('drackenstein_quarry', look=0.44, ev=1.55, sun=2.6, colour=(1, .74, .46), photo_sun=1.6)
    p.haze, p.mist, p.thick = [0.95, 0.8, 0.62], 60, 0.42
    hills(p, feet((-0.18, 0.72, 0.6), (0.42, 0.36, 0.9), (-0.68, 0.46, 0.46), (0.7, 0.84, 0.28)), seed=8, green=LATE, trees=(('tree_small_02', 2.6, -2.9, 4.6, 80), ('tree_small_02', -7.4, -8.6, 5, 0), ('island_tree_02', -4.4, -12, 4, 200)))

@place('hare-5')
def finish_line(p):
    p.sky('kloppenheim_06', look=0.42, ev=1.55, sun=2.6, colour=(1, .72, .42), photo_sun=1.6)
    p.haze, p.mist, p.thick = [0.96, 0.8, 0.6], 60, 0.42
    hills(p, feet((0, 0.5, 0.75), (-0.6, 0.46, 0.55), (0.7, 0.5, 0.4), (0.4, 0.84, 0.34)), seed=11, green=LATE, trees=(('tree_small_02', -5.8, -4.8, 4.6, 150), ('tree_small_02', 6.4, -5.6, 4.4, 260)))

@place('wolf-1')
def pasture(p):
    p.sky('ludwikowice_farmland', look=0.68, ev=1.0, sun=2.6)
    hills(p, feet((-0.36, 0.48, 0.5), (0.44, 0.46, 0.75), (0.12, 0.82, 0.45)), seed=14, path=False, trees=(('tree_small_02', -6.4, -5.6, 4.4, 45), ('tree_small_02', 7.8, -10, 5, 10))); fence(p, 3.9, 9.4, -3.4, 1); fence(p, -14, -4.2, -8.2, 2)

@place('wolf-2')
def alarm(p):
    p.sky('alps_field', look=0.55, ev=0.95, sun=2.6)
    hills(p, feet((-0.52, 0.46, 0.5), (0.18, 0.5, 0.5), (0.68, 0.42, 0.45), (-0.12, 0.86, 0.5)), seed=17, path=False, trees=(('tree_small_02', 6.8, -5.8, 4.5, 90), ('tree_small_02', -7.2, -11, 5, 170))); fence(p, -9.6, -3.9, -3.6, 3)

@place('wolf-3')
def again(p):
    p.sky('belfast_farmhouse', look=0.62, ev=1.1, sun=2.6, colour=(1, .88, .7))
    hills(p, feet((-0.56, 0.48, 0.5), (0.08, 0.56, 0.5), (0.6, 0.44, 0.5)), seed=14, path=False, green=SUMMER, trees=(('tree_small_02', -6.4, -5.6, 4.4, 45), ('tree_small_02', 7.8, -10, 5, 10))); fence(p, 3.9, 9.4, -3.4, 1)

@place('wolf-5')
def sorry(p):
    p.sky('hilly_terrain_01', look=0.56, ev=1.5, sun=2.6, colour=(1, .74, .46), photo_sun=1.6)
    p.haze, p.mist, p.thick = [0.95, 0.82, 0.62], 60, 0.42
    hills(p, feet((-0.04, 0.5, 0.5), (0.54, 0.42, 0.5), (-0.62, 0.48, 0.7), (0.36, 0.84, 0.42)), seed=20, path=False, green=LATE, trees=(('tree_small_02', -7, -6.4, 4.6, 25), ('tree_small_02', 5.8, -7.8, 4.6, 200))); fence(p, 3.8, 9.2, -3.7, 5)

@place('feel-5')
def everybody(p):
    p.sky('clarens_midday', look=0.72, ev=0.9, sun=2.8)
    hills(p, feet((-0.66, 0.44, 0.6), (-0.26, 0.68, 0.5), (0.24, 0.52, 0.55), (0.66, 0.7, 0.46)), seed=23, path=False, flowers=(1.6, 2.2), trees=(('tree_small_02', -5.6, -5, 4.4, 110), ('tree_small_02', 7.4, -6.6, 4.6, 0), ('island_tree_02', 2.6, -11, 4, 30)))
