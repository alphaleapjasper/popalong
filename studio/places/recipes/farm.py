"""The farm: Wake Up, Sun!, from the middle of the night to breakfast, and the end of The North Wind and the Sun."""
import math

from kit import any_of, feet, METRE, mixed, oval, register, wavy
from meadow import fence

PLACES, place = register()
FRESH = (0.85, 1.25, 0.5)

def farmyard(p, stand_clear, seed=1, green=FRESH, side=1):
    """A barn, a cottage, hay and fences round a yard of trodden earth. `side` swaps left and right."""
    s = side; earth = ['brown_mud_leaves_01', 'dry_mud_field_001']; turf = ['leafy_grass', 'grass_path_2']
    soil = mixed('soil', turf, 1.5, tint=(0.34, 0.42, 0.2), far=(0.05, 0.085, 0.022)); page = mixed('page', earth, 1.3, tint=(0.62, 0.52, 0.4), patch=1.2)
    p.land(soil, rise=0.6, seed=seed, far=0.4); p.book(page, (.36, .2, .04)); p.track(mixed('dirt', earth, 1.4, tint=(0.62, 0.52, 0.4)), lambda x: 0.1 + 0.2 * math.sin(x * 0.4 + seed), 1.9, soft=0.6)
    yard = lambda x, z: abs(z - 0.1 - 0.2 * math.sin(x * 0.4 + seed)) < 1.55
    clear = lambda x, z: p.on_page(x, z) and stand_clear(x, z)
    grown = lambda x, z: 0.0 if clear(x, z) else 0.16 if yard(x, z) else min(1, max(0.2, 0.8 + 0.4 * wavy(x * 1.4, z * 1.6, seed + 5)))
    p.turf(['grass_medium_01', 'grass_medium_02'], 1500, tall=1.1, thin=grown, seed=seed, tint=green, z0=-13, x0=-14, x1=14, page=0.6)
    p.turf(['grass_medium_01', 'grass_medium_02'], 140, tall=1.9, thin=lambda x, z: 0 if p.on_page(x, z) or yard(x, z) else 1, seed=seed + 9, tint=green, z0=-46, x0=-32, x1=32, cell=1.4)
    p.turf(['dandelion_01'], 14, tall=1.0, thin=lambda x, z: 0 if yard(x, z) else max(0, 0.4 + 0.7 * wavy(x, z, seed)), seed=seed + 20, z0=-9, x0=-11, x1=11, cell=1.0, kinds=6, front=4.8)
    p.put('barn', -6.6 * s, -6.6, tall=4.0, turn=28 * s, kind='house', sink=0.05); p.put('barn2', 8.6 * s, -12.5, tall=5.2, turn=-24 * s, kind='house', sink=0.05)
    p.put('wooden_bucket_01', 3.7 * s, -2.2, tall=0.4, alive_=False); p.put('wine_barrel_01', 4.4 * s, -2.7, tall=0.62, turn=30, alive_=False); p.put('wooden_crate_01', -3.6 * s, -2.7, tall=0.36, turn=20, alive_=False)
    fence(p, *sorted((-3.2 * s, 2.5 * s)), -3.3, seed); fence(p, *sorted((8 * s, 15 * s)), -5.6, seed + 1)
    for x, z, high, turn in ((-10.5, -9.5, 5.4, 30), (2.2, -8.6, 4.8, 190), (10.8, -12, 5.6, 90), (-2.4, -14, 5.2, 250)): p.put('tree_small_02', x * s, z, tall=high, turn=turn, tint=(0.85, 1.05, 0.65), sink=0.05)
    p.strew(['tree_small_02', 'island_tree_02'], 22, -46, 46, -90, -30, (3.4, 6.5), tint=(0.8, 0.95, 0.7), sink=0.1)
    p.strew(['shrub_02'], 9, -13, 13, -9, -3.6, (0.4, 0.8), tint=(0.8, 1.0, 0.6))

@place('sun-1')
def midnight(p):
    p.sky('moonlit_golf', look=0.2, ev=1.5, sun=1.1, colour=(.5, .66, 1), photo_sun=0.4, high=38); p.thick = 0.42; p.night, p.haze, p.mist = 1.0, [0.12, 0.17, 0.3], 40
    farmyard(p, feet((0.02, 0.1, 0.55), (-0.55, 0.66, 0.45), (0.52, 0.58, 0.45)), seed=2)

@place('sun-2')
def before_dawn(p):
    p.sky('kiara_1_dawn', look=0.6, ev=1.35, sun=0.8, colour=(.86, .72, 1), photo_sun=0.6, high=20); p.thick = 0.42; p.night, p.haze, p.mist = 0.55, [0.62, 0.48, 0.66], 44
    farmyard(p, feet((0.5, 0.08, 0.5), (-0.42, 0.5, 0.55), (0.16, 0.78, 0.35), (0.62, 0.62, 0.45)), seed=5)

@place('sun-3')
def dawn(p):
    p.sky('citrus_orchard', look=0.5, ev=1.45, sun=1.6, colour=(1, .66, .5), photo_sun=0.8, high=12); p.thick = 0.42; p.night, p.haze, p.mist = 0.2, [0.92, 0.7, 0.62], 46
    farmyard(p, feet((-0.5, 0.08, 0.5), (0.38, 0.42, 0.8), (-0.6, 0.62, 0.5), (-0.08, 0.8, 0.4)), seed=8, side=-1)

@place('sun-4')
def sunrise(p):
    p.sky('spruit_sunrise', look=0.4, ev=1.5, sun=2.4, colour=(1, .7, .4), photo_sun=1.4); p.haze, p.mist, p.thick = [1.0, 0.82, 0.58], 44, 0.42
    farmyard(p, feet((0.02, 0.08, 0.55), (0.1, 0.72, 0.55), (-0.58, 0.5, 0.6), (0.64, 0.4, 0.75)), seed=11, green=(1.2, 1.3, 0.5))

@place('sun-5')
def morning(p):
    p.sky('spruit_sunrise', look=0.3, ev=1.25, sun=3.0, colour=(1, .8, .54), high=20); p.haze, p.mist, p.thick = [1.0, 0.88, 0.68], 56, 0.42
    farmyard(p, feet((-0.33, 0.05, 0.6), (-0.72, 0.46, 0.45), (0.68, 0.4, 0.7), (-0.24, 0.66, 0.5), (0.24, 0.66, 0.55), (0.62, 0.86, 0.35)), seed=14, side=-1, green=(1.0, 1.3, 0.5))

@place('wind-5')
def friends(p):
    p.sky('ludwikowice_farmland', look=0.68, ev=1.0, sun=2.8)
    farmyard(p, feet((0.54, 0.06, 0.45), (-0.56, 0.06, 0.45), (0, 0.3, 0.4), (-0.12, 0.74, 0.5)), seed=17)
