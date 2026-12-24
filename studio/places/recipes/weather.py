"""The road over the moor: The North Wind and the Sun."""
import math

from kit import any_of, feet, mixed, register, wavy
from meadow import fence

PLACES, place = register()

def moor(p, stand_clear, seed=1, green=(1.0, 1.15, 0.6), wet=0.0, lean=10, trees=()):
    turf = ['leafy_grass', 'rocky_terrain_02']; soil = mixed('soil', turf, 1.5, tint=(0.38, 0.4, 0.24), far=(0.075, 0.095, 0.035), wet=wet); page = mixed('page', turf, 1.2, tint=(0.5, 0.52, 0.34), patch=1.0, wet=wet)
    p.land(soil, rise=0.9, seed=seed, far=0.7); p.book(page, (.08, .14, .24))
    way = lambda x: 0.95 + 0.16 * math.sin(x * 0.7 + seed); p.track(mixed('dirt', ['gravel_ground_01', 'dry_mud_field_001'], 1.1, tint=(0.8, 0.74, 0.66), wet=wet), way, 0.5)
    clear = lambda x, z: abs(z - way(x)) < 0.42 or (p.on_page(x, z) and stand_clear(x, z))
    p.turf(['grass_medium_01', 'grass_medium_02'], 1500, tall=1.35, thin=lambda x, z: 0 if clear(x, z) else min(1, max(0.12, 0.7 + 0.5 * wavy(x * 1.4, z * 1.6, seed + 5))), seed=seed, tint=green, z0=-14, x0=-14, x1=14, page=0.55, lean=lean)
    p.turf(['grass_medium_01', 'grass_medium_02'], 130, tall=2.1, thin=lambda x, z: 0 if p.on_page(x, z) or clear(x, z) else 1, seed=seed + 9, tint=green, z0=-46, x0=-32, x1=32, cell=1.4, lean=lean)
    p.turf(['flower_heliophila', 'dandelion_01'], 9, tall=1.6, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 + 0.7 * wavy(x, z, seed)), seed=seed + 20, z0=-9, x0=-11, x1=11, cell=1.0, kinds=6, front=4.8)
    for x, z, high, turn in trees: p.put('island_tree_02', x, z, tall=high, turn=turn, tint=(0.8, 0.95, 0.6), sink=0.05)
    p.strew(['boulder_01', 'rock_07', 'rock_09', 'namaqualand_boulder_03'], 18, -16, 16, -26, -3.6, (0.25, 1.1), sink=0.12)
    p.strew(['shrub_02', 'searsia_lucida'], 22, -20, 20, -34, -4, (0.4, 0.9), tint=(0.8, 0.95, 0.6)); fence(p, -13, -4, -3.8, seed)

@place('wind-1')
def boasting(p):
    p.sky('rural_landscape', look=0.3, ev=1.1, sun=2.6, colour=(1, .92, .78)); moor(p, feet((0, 0.62, 0.5), (0.5, 0.06, 0.45), (-0.5, 0.06, 0.45)), seed=2, trees=((-6.2, -5.4, 3.6, 30), (7.4, -9, 4.2, 200)))

@place('wind-2')
def blowing(p):
    p.sky('ostrich_road', look=0.42, ev=1.0, sun=0.9, colour=(.9, .95, 1), photo_sun=0.9, high=30); p.haze, p.mist, p.thick = [0.68, 0.73, 0.78], 44, 0.42
    moor(p, feet((0.52, 0.06, 0.45), (-0.18, 0.58, 0.5), (-0.66, 0.72, 0.35)), seed=5, lean=26, trees=((-6.2, -5.4, 3.4, 30), (7.4, -9, 4.0, 200)))

@place('wind-3')
def storm(p):
    p.sky('overcast_soil', look=0.4, ev=0.75, sun=0.5, colour=(.82, .9, 1), photo_sun=0.6, high=40); p.haze, p.mist, p.thick = [0.42, 0.46, 0.52], 34, 0.42
    moor(p, feet((0.48, 0.06, 0.5), (-0.28, 0.58, 0.5), (0.36, 0.8, 0.35)), seed=8, wet=0.45, lean=34, green=(0.8, 1.0, 0.62), trees=((-6.2, -5.4, 3.4, 30), (7.4, -9, 4.0, 200)))

@place('wind-4')
def warm(p):
    p.sky('golden_gate_hills', look=0.3, ev=1.0, sun=3.2, colour=(1, .9, .7)); moor(p, feet((-0.4, 0.06, 0.5), (0.18, 0.56, 0.5), (0.7, 0.72, 0.4)), seed=11, green=(1.0, 1.3, 0.5), trees=((-6.2, -5.4, 3.8, 30), (7.4, -9, 4.4, 200)))
