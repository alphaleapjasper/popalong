"""Rainforest: What Colour Is Coco?, and the river where Lion is caught."""
import math

from kit import any_of, feet, mixed, oval, register, wavy

PLACES, place = register()
BROAD = ['calathea_orbifolia_01', 'anthurium_botany_01']; LUSH = (0.85, 1.05, 0.7)

def undergrowth(p, stand_clear, seed=1, stream=None, open_=0.0):
    floor = ['brown_mud_leaves_01', 'forest_ground_04']; soil = mixed('soil', floor, 1.3, tint=(0.5, 0.46, 0.38), far=(0.012, 0.022, 0.008)); page = mixed('page', floor, 1.0, tint=(0.62, 0.56, 0.46), patch=1.0)
    dip = (lambda x, z: -0.5 * math.exp(-((z - stream(x)) / 0.9) ** 2)) if stream else None
    p.land(soil, rise=0.6, seed=seed, back=24, shape=dip); p.book(page, (.08, .16, .05)); r = p.dice
    if stream: p.water(-0.2, -30, 30, stream(0) - 2.4, stream(0) + 2.4, deep=(.02, .035, .02), waves=0.2)
    wet = lambda x, z: stream is not None and abs(z - stream(x)) < 1.15
    clear = lambda x, z: wet(x, z) or (p.on_page(x, z) and stand_clear(x, z))
    away = lambda x, z: clear(x, z) or p.on_page(x, z) or (abs(x) < 3.5 and -2.1 < z < 2.6)
    p.turf(['fern_02'], 60, tall=1.9, thin=lambda x, z: 0 if away(x, z) else min(1, 0.7 + 0.5 * wavy(x, z, seed)), seed=seed, tint=LUSH, z0=-13, x0=-12, x1=12, z1=9, cell=1.0, through=0.5, front=4.8)
    p.turf(['fern_02', 'nettle_plant'], 44, tall=0.7, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 + 0.6 * wavy(x * 2, z * 2.2, seed + 3)), seed=seed + 1, tint=LUSH, x0=-3, x1=3, z0=-1.75, z1=1.75, cell=0.5, page=1, through=0.5)
    p.turf(['periwinkle_plant', 'shrub_sorrel_01', 'weed_plant_02'], 170, tall=1.3, thin=lambda x, z: 0 if clear(x, z) else 0.8, seed=seed + 2, tint=LUSH, z0=-9, x0=-9, x1=9, z1=8, cell=0.5, page=0.8)
    p.strew(BROAD, 26, -9, 9, -7.5, -2.4, (0.6, 1.3), clear=away, tint=LUSH, through=0.5)
    p.strew(BROAD, 9, -2.9, 2.9, -1.65, -1.05, (0.24, 0.5), clear=clear, tint=LUSH, through=0.5, sink=0.01)
    for side in (-1, 1): p.strew(BROAD + ['fern_02'], 5, side * 4.6 - 1.0, side * 4.6 + 1.4, 4.4, 7.4, (0.7, 1.2), tint=LUSH, through=0.5)
    p.strew(['pachira_aquatica_01', 'calathea_orbifolia_01'], 34, -18, 18, -21, -9, (2.2, 5.0), tint=LUSH, through=0.5, sink=0.05); p.strew(['pachira_aquatica_01'], 14, -13, 13, -10, -4.4, (2.4, 4.4), clear=away, tint=LUSH, through=0.5)
    for x, z, high, turn in ((-5.6, -4.6, 6.5, 20), (6.0, -5.4, 7.0, 210), (-9.4, -8, 8, 100), (3.0, -9.4, 7.5, 300), (10.5, -9.5, 8.5, 50), (-2.6, -12.5, 8.5, 170)):
        if not open_ or abs(x) > open_: p.put('island_tree_02' if turn % 4 else 'tree_small_02', x, z, tall=high, turn=turn, tint=(0.75, 0.95, 0.65), through=0.5, sink=0.1)
    p.strew(['rock_moss_set_01', 'rock_moss_set_02'], 7, -9, 9, -8, -2.6, (0.4, 0.9), clear=away, sink=0.1, alive_=False)
    p.strew(['tree_stump_01', 'dead_tree_trunk_02', 'root_cluster_01'], 4, -7, 7, -6, -2.8, (0.4, 0.8), clear=away, sink=0.08, alive_=False)

@place('coco-1')
def morning(p):
    p.sky('river_walk_1', look=0.4, ev=1.5, sun=3.2, colour=(1, .93, .76), high=46); p.haze, p.mist, p.thick = [0.62, 0.74, 0.5], 40, 0.42
    undergrowth(p, feet((0, 0.56, 0.9), (-0.64, 0.7, 0.5), (0.6, 0.36, 0.5)), seed=2)

@place('coco-2')
def garden(p):
    p.sky('mossy_forest', look=0.3, ev=1.5, sun=3.4, colour=(1, .94, .8), high=50); p.haze, p.mist, p.thick = [0.68, 0.78, 0.56], 40, 0.42
    undergrowth(p, feet((0.02, 0.72, 0.8), (-0.64, 0.52, 0.55), (0.36, 0.26, 0.5), (0.7, 0.64, 0.5)), seed=5)

@place('coco-3')
def fruit(p):
    p.sky('monks_forest', look=0.45, ev=1.5, sun=3.2, colour=(1, .86, .62), high=38); p.haze, p.mist, p.thick = [0.82, 0.78, 0.5], 40, 0.42
    undergrowth(p, feet((-0.08, 0.74, 0.8), (-0.66, 0.5, 0.55), (0.24, 0.34, 0.5), (0.68, 0.58, 0.55)), seed=9)

@place('coco-4')
def waterfall(p):
    p.sky('blue_grotto', look=0.36, ev=1.7, sun=3.0, colour=(1, .95, .84), high=52); p.haze, p.mist, p.thick = [0.6, 0.74, 0.66], 46, 0.42
    undergrowth(p, feet((0.08, 0.74, 0.8), (-0.5, 0.44, 0.5), (0.34, 0.22, 0.45), (0.7, 0.66, 0.5)), seed=12, stream=lambda x: -4.2 + 0.4 * math.sin(x * 0.5), open_=5)

@place('coco-5')
def rainbow(p):
    p.sky('river_walk_1', look=0.72, ev=1.5, sun=3.4, colour=(1, .92, .74), high=44); p.haze, p.mist, p.thick = [0.66, 0.76, 0.6], 40, 0.42
    undergrowth(p, feet((0, 0.5, 0.95), (-0.72, 0.52, 0.45), (0.66, 0.3, 0.45), (-0.4, 0.84, 0.4), (0.48, 0.82, 0.4)), seed=15)

@place('lion-4')
def net(p):
    p.sky('blue_grotto', look=0.62, ev=1.7, sun=3.0, colour=(1, .92, .76), high=46); p.haze, p.mist, p.thick = [0.62, 0.72, 0.54], 44, 0.42
    undergrowth(p, feet((0.22, 0.42, 1.0), (-0.36, 0.72, 0.45), (-0.72, 0.44, 0.42)), seed=19, stream=lambda x: -4.6 + 0.3 * math.sin(x * 0.4 + 1), open_=5)
