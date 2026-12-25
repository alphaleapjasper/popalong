"""A vineyard at the end of summer: The Fox and the Grapes."""
import math

from kit import any_of, feet, mixed, paint, register, slab, wavy

PLACES, place = register()
GOLD = (1.35, 1.25, 0.5)

def vineyard(p, stand_clear, seed=1, vine=0.36, green=GOLD):
    turf = ['leafy_grass', 'dry_mud_field_001']; soil = mixed('soil', turf, 1.5, tint=(0.46, 0.44, 0.24), far=(0.075, 0.085, 0.022)); page = mixed('page', turf, 1.2, tint=(0.62, 0.56, 0.34), patch=1.0)
    p.land(soil, rise=0.45, seed=seed, far=0.4); p.book(page, (.2, .08, .24)); r = p.dice
    clear = lambda x, z: p.on_page(x, z) and stand_clear(x, z)
    p.turf(['grass_medium_01', 'grass_medium_02'], 1300, tall=1.1, thin=lambda x, z: 0 if clear(x, z) else min(1, max(0.1, 0.62 + 0.5 * wavy(x * 1.4, z * 1.6, seed + 5))), seed=seed, tint=green, z0=-13, x0=-14, x1=14, page=0.6)
    p.turf(['grass_medium_01', 'grass_medium_02'], 120, tall=1.8, thin=lambda x, z: 0 if p.on_page(x, z) else 1, seed=seed + 9, tint=green, z0=-46, x0=-32, x1=32, cell=1.4)
    p.turf(['dandelion_01', 'flower_ursinia'], 12, tall=0.8, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 + 0.7 * wavy(x, z, seed)), seed=seed + 20, z0=-9, x0=-11, x1=11, cell=1.0, kinds=6, front=4.8)
    post, wire = mixed('post', ['weathered_planks', 'rough_wood'], 0.5, tint=(0.75, 0.66, 0.55)), paint('wire', (.3, .3, .3), 0.4, 0.9)
    def row(z, x0, x1, high, step):
        x = x0
        while x <= x1:
            if not p.on_page(x, z): y = p.ground(x, z); slab(x - 0.035, x + 0.035, z - 0.035, z + 0.035, y + high, post, high + 0.1, 0.008)
            p.put(r.choice(['shrub_02', 'searsia_lucida', 'shrub_04']), x + r.uniform(-.1, .1), z, tall=high * r.uniform(0.95, 1.2), turn=r.uniform(0, 360), tint=(0.85, 1.05, 0.5), through=0.5, sink=0.02); x += step
        for up in (0.5, 0.82): slab(x0, x1, z - 0.006, z + 0.006, up * high + p.ground(x0, z), wire, 0.012)
    for i, z in enumerate((-3.3, -5.0, -7.0, -9.4, -12.4, -16)): row(z, -11 - i * 2.5, 11 + i * 2.5, 1.05, 0.62 + i * 0.1)
    for x, z, high, turn in ((-7.6, -4.2, 4.6, 40), (8.4, -6, 5.0, 210)): p.put('tree_small_02', x, z, tall=high, turn=turn, tint=(1.0, 1.05, 0.6), sink=0.05)
    p.strew(['tree_small_02', 'island_tree_02'], 24, -46, 46, -95, -30, (3.4, 6.5), tint=(0.95, 0.95, 0.65), sink=0.1)

@place('grapes-1')
def hungry(p):
    p.sky('flower_road', look=0.66, ev=1.0, sun=2.8, colour=(1, .92, .76)); vineyard(p, feet((-0.34, 0.58, 0.6), (0.36, 0.06, 0.45), (0.62, 0.6, 0.35)), seed=2)

@place('grapes-2')
def jump(p):
    p.sky('flower_road', look=0.8, ev=1.0, sun=2.8, colour=(1, .92, .76)); vineyard(p, feet((-0.06, 0.56, 0.8), (0.66, 0.56, 0.45)), seed=5)

@place('grapes-3')
def bump(p):
    p.sky('waterkloof_farm', look=0.42, ev=1.05, sun=2.8, colour=(1, .84, .62)); vineyard(p, feet((-0.24, 0.62, 0.75), (0.3, 0.06, 0.45), (0.64, 0.54, 0.45)), seed=8)

@place('grapes-4')
def cross(p):
    p.sky('ludwikowice_farmland', look=0.12, ev=1.25, sun=0.8, colour=(.9, .94, 1), photo_sun=1.0); vineyard(p, feet((-0.22, 0.6, 0.6), (0.36, 0.06, 0.45), (0.64, 0.56, 0.45)), seed=11, green=(1.05, 1.15, 0.6))

@place('grapes-5')
def sweet(p):
    p.sky('spruit_sunrise', look=0.38, ev=1.45, sun=2.6, colour=(1, .72, .42), photo_sun=1.4); p.haze, p.mist, p.thick = [1.0, 0.84, 0.6], 50, 0.42
    vineyard(p, feet((0.36, 0.1, 0.45), (-0.1, 0.6, 0.6), (-0.66, 0.56, 0.45), (0.66, 0.68, 0.35)), seed=14, green=(1.5, 1.25, 0.5))
