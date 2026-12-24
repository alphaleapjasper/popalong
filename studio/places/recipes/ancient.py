"""A valley a hundred million years ago: Stomp, Stomp, Dinosaurs!"""
import math

from kit import any_of, feet, mixed, paint, register, wavy

PLACES, place = register()
OLD = (0.95, 1.08, 0.5)

def valley(p, stand_clear, seed=1, river=None, sea=False, green=OLD, trees=True):
    floor = ['forest_ground_04', 'dry_mud_field_001']; soil = mixed('soil', floor, 1.6, tint=(0.62, 0.5, 0.34), far=(0.06, 0.07, 0.025)); page = mixed('page', floor, 1.3, tint=(0.78, 0.64, 0.44), patch=1.1)
    dip = (lambda x, z: -0.55 * math.exp(-((z - river(x)) / 1.1) ** 2)) if river else (lambda x, z: -min(1, max(0, -z - 4.6) / 2.6) * 0.9) if sea else None
    p.land(soil, rise=0.9, seed=seed, far=0 if sea else 0.7, shape=dip); p.book(page, (.2, .13, .04)); r = p.dice
    if river: p.water(-0.24, -40, 40, river(0) - 3, river(0) + 3, deep=(.03, .05, .035), waves=0.2)
    if sea: p.water(-0.3, -120, 120, -220, -3.5, deep=(.012, .05, .06), waves=0.32, scale=1.4)
    wet = lambda x, z: (river is not None and abs(z - river(x)) < 1.3) or (sea and z < -5)
    clear = lambda x, z: wet(x, z) or (p.on_page(x, z) and stand_clear(x, z)); near = lambda x, z: wet(x, z) or p.on_page(x, z) or (abs(x) < 3.6 and -2.1 < z < 2.7)
    p.turf(['fern_02', 'weed_plant_02'], 40, tall=1.5, thin=lambda x, z: 0 if near(x, z) else max(0, 0.45 + 0.6 * wavy(x, z, seed)), seed=seed, tint=green, z0=-12, x0=-12, x1=12, z1=9, cell=1.0, through=0.5, front=4.8)
    p.turf(['grass_bermuda_01', 'shrub_sorrel_01'], 170, tall=1.0, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 + 0.6 * wavy(x * 1.5, z * 1.7, seed + 3)), seed=seed + 1, tint=green, z0=-10, x0=-11, x1=11, page=0.7)
    p.strew(['calathea_orbifolia_01', 'anthurium_botany_01', 'fern_02'], 26, -11, 11, -9, -2.6, (0.6, 1.5), clear=near, tint=green, through=0.5)
    if trees:
        for x, z, high, turn in ((-6.4, -4.4, 5.6, 0), (6.6, -5.0, 6.2, 120), (-9.6, -7.6, 7.0, 200), (10.4, -8.4, 7.4, 40), (-3.6, -9.4, 5.4, 300)):
            if not wet(x, z): p.put('quiver_tree_02', x, z, tall=high, turn=turn, tint=green, sink=0.06)
        p.strew(['quiver_tree_02', 'island_tree_02'], 14, -26, 26, -44, -12, (3.6, 7), clear=wet, tint=green, sink=0.1)
    p.strew(['namaqualand_boulder_02', 'namaqualand_boulder_03', 'namaqualand_boulder_05', 'namaqualand_cliff_02'], 14, -16, 16, -24, -3.8, (0.5, 2.0), clear=near, sink=0.14, alive_=False)
    p.strew(['rock_07', 'rock_09', 'boulder_01'], 12, -10, 10, -5, 5, (0.12, 0.4), clear=near, sink=0.05, alive_=False); p.strew(['fern_02'], 6, -2.9, 2.9, -1.65, -1.1, (0.2, 0.4), clear=clear, tint=green, sink=0.01)
    for side in (-1, 1): p.strew(['fern_02', 'calathea_orbifolia_01'], 5, side * 4.8 - 1.1, side * 4.8 + 1.5, 4.4, 7.2, (0.7, 1.2), tint=green, through=0.5)

@place('dino-1')
def stomp(p):
    p.sky('goegap', look=0.2, ev=1.15, sun=2.8, colour=(1, .88, .68), high=34); p.haze, p.mist, p.thick = [0.86, 0.82, 0.7], 50, 0.42; valley(p, feet((0.4, 0.42, 1.0), (-0.46, 0.5, 0.95), (-0.02, 0.84, 0.35)), seed=2)

@place('dino-2')
def tall(p):
    p.sky('noga', look=0.62, ev=1.35, sun=2.8, colour=(1, .84, .58), high=26); p.haze, p.mist, p.thick = [0.92, 0.86, 0.66], 46, 0.42; valley(p, feet((-0.24, 0.36, 1.1), (0.54, 0.52, 0.95), (0.1, 0.84, 0.4)), seed=5)

@place('dino-3')
def river(p):
    p.sky('kiara_3_morning', look=0.72, ev=1.3, sun=2.8, colour=(1, .88, .68)); valley(p, feet((-0.22, 0.48, 1.1), (0.58, 0.54, 0.9), (0.2, 0.86, 0.4)), seed=8, river=lambda x: -4.6 + 0.5 * math.sin(x * 0.4))

@place('dino-4')
def shore(p):
    p.sky('lakeside', look=0.72, ev=1.05, sun=2.8, colour=(1, .92, .76)); valley(p, feet((-0.2, 0.14, 0.5), (0.5, 0.44, 0.9), (-0.52, 0.7, 0.85)), seed=11, sea=True, trees=False)

@place('dino-5')
def evening(p):
    p.sky('kiara_8_sunset', look=0.68, ev=1.75, sun=2.2, colour=(1, .56, .28), photo_sun=1.8); p.haze, p.mist, p.thick = [0.96, 0.58, 0.36], 40, 0.42; valley(p, feet((-0.4, 0.44, 1.0), (0.14, 0.76, 0.5), (0.6, 0.16, 0.6), (0.62, 0.7, 0.75)), seed=14)
