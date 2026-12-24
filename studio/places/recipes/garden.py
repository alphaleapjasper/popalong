"""A corner of a real garden, from bare earth to harvest: The Little Seed."""
import math

from kit import any_of, feet, mixed, paint, register, slab, wavy

PLACES, place = register()

def bed(p, stand_clear, seed=1, wet=0.0, growth=0.3, bloom=0.0, green=(0.85, 1.25, 0.5)):
    """A flower bed with a lawn behind it. `growth` is how much has come up, and `bloom` how much is in flower."""
    earth = ['farm_soil', 'brown_mud_03']; soil = mixed('soil', ['leafy_grass', 'grass_path_2'], 1.5, tint=(0.34, 0.42, 0.2), far=(0.05, 0.085, 0.022), wet=wet); page = mixed('page', earth, 0.9, tint=(0.62, 0.52, 0.42), patch=0.8, bump=1.6, wet=wet)
    p.land(soil, rise=0.25, seed=seed, back=11.5); p.book(page, (.2, .12, .05)); dug = mixed('dug', earth, 1.0, tint=(0.62, 0.52, 0.42), bump=1.6, wet=wet); p.track(dug, lambda x: 0.3, 2.3, x0=-9.5, x1=9.5, soft=0.35)
    in_bed = lambda x, z: abs(z - 0.3) < 2.6 and abs(x) < 9.2
    clear = lambda x, z: p.on_page(x, z) and stand_clear(x, z)
    p.turf(['grass_bermuda_01', 'grass_medium_02'], 1500, tall=0.9, thin=lambda x, z: 0 if in_bed(x, z) else 1, seed=seed, tint=green, z0=-13, x0=-14, x1=14)
    p.turf(['grass_medium_01', 'grass_medium_02'], 110, tall=1.2, thin=lambda x, z: 0 if in_bed(x, z) else 1, seed=seed + 9, tint=green, z0=-11, x0=-24, x1=24, cell=1.4)
    sprouts = ['weed_plant_02', 'shrub_sorrel_01', 'periwinkle_plant']; p.turf(sprouts, 26 + 60 * growth, tall=0.55 + 1.3 * growth, thin=lambda x, z: 0 if clear(x, z) or not in_bed(x, z) else max(0, growth + 0.5 * wavy(x * 1.6, z * 2.1, seed + 3)), seed=seed + 1, tint=green, x0=-9.5, x1=9.5, z0=-2.4, z1=3.2, page=0.8, through=0.5)
    if bloom: p.turf(['flower_gazania', 'flower_ursinia', 'flower_empodium', 'dandelion_01'], 40 * bloom, tall=1.9, thin=lambda x, z: 0 if clear(x, z) or not in_bed(x, z) else max(0, 0.6 + 0.5 * wavy(x, z, seed + 7)), seed=seed + 2, x0=-9.5, x1=9.5, z0=-2.4, z1=3.2, page=0.8, kinds=7)
    if growth > 0.5: p.strew(['calathea_orbifolia_01', 'nettle_plant', 'shrub_04'], 12, -8, 8, -2.7, -2.0, (0.5, 1.1), tint=green, clear=lambda x, z: p.on_page(x, z))
    p.strew(['stone_01', 'rock_09'], 16, -9, 9, -2.0, 2.4, (0.05, 0.14), clear=lambda x, z: clear(x, z) or p.on_page(x, z), sink=0.01, alive_=False); p.strew(['rock_09'], 7, -2.9, 2.9, -1.6, 1.6, (0.04, 0.09), clear=clear, sink=0.01, alive_=False)
    # What the gardener has left about.
    p.put('watering_can_metal_01', -4.1, -1.5, tall=0.62, turn=40, alive_=False); p.put('wooden_bucket_01', 4.3, -1.7, tall=0.5, turn=10, alive_=False); p.put('planter_box_01', 5.8, -2.6, tall=0.5, turn=8, alive_=False); p.put('garden_gnome', -5.6, -2.7, tall=0.85, turn=20, alive_=False); p.put('planter_pot_clay', 5.0, -1.4, tall=0.42, alive_=False); p.put('wicker_basket_01', -5.0, -1.2, tall=0.4, turn=70, alive_=False)
    wood = mixed('fence', ['weathered_planks', 'rough_wood'], 0.7, tint=(0.8, 0.72, 0.62)); r = p.dice; x = -16
    while x < 16: w = r.uniform(0.24, 0.29); slab(x, x + w - 0.015, -6.72, -6.66, 1.6 + r.uniform(-.03, .03) + p.ground(x, -6.7), wood, 1.75, 0.006); x += w
    for y in (0.4, 1.3): slab(-16, 16, -6.66, -6.6, y, wood, 0.09, 0.005)
    p.strew(['shrub_02', 'shrub_04', 'shrub_03', 'searsia_lucida'], 16, -13, 13, -6.3, -5.4, (0.6, 1.3), tint=green)
    for x, z, high, turn in ((-7.4, -8.2, 5.2, 40), (7.0, -8.6, 5.4, 210), (1.4, -10.5, 5.0, 100), (-13, -10, 6, 0), (13.5, -10, 6, 300)): p.put('tree_small_02', x, z, tall=high, turn=turn, tint=(0.85, 1.05, 0.6), sink=0.05)

@place('seed-1')
def asleep(p):
    p.sky('garden_nook', look=0.16, ev=1.2, sun=1.8, colour=(1, .86, .66), high=24); bed(p, feet((-0.06, 0.6, 0.6), (0.56, 0.7, 0.45), (-0.64, 0.5, 0.5)), seed=2, growth=0.08)

@place('seed-2')
def rain(p):
    p.sky('overcast_soil', look=0.62, ev=1.45, sun=0.5, colour=(.86, .93, 1), photo_sun=0.7, high=48); p.haze, p.mist, p.thick = [0.55, 0.6, 0.64], 40, 0.42; bed(p, feet((0.24, 0.08, 0.4), (-0.24, 0.56, 0.5), (0.6, 0.76, 0.45)), seed=2, growth=0.14, wet=0.6)

@place('seed-3')
def shoot(p):
    p.sky('suburban_garden', look=0.24, ev=1.0, sun=2.8, colour=(1, .92, .74)); bed(p, feet((0.44, 0.06, 0.5), (-0.12, 0.6, 0.5), (-0.62, 0.66, 0.35)), seed=2, growth=0.4, bloom=0.25)

@place('seed-4')
def growing(p):
    p.sky('garden_nook', look=0.3, ev=1.1, sun=2.8, colour=(1, .93, .78), high=42); bed(p, feet((0.1, 0.4, 0.45), (-0.5, 0.56, 0.5), (0.6, 0.82, 0.35)), seed=2, growth=0.75, bloom=0.9)

@place('seed-5')
def harvest(p):
    p.sky('spaichingen_hill', look=0.34, ev=1.2, sun=2.8, colour=(1, .8, .52), high=22); bed(p, feet((0.18, 0.34, 0.5), (-0.46, 0.58, 0.5), (0.62, 0.5, 0.35), (0.66, 0.82, 0.35)), seed=2, growth=1.0, bloom=1.8, green=(1.0, 1.25, 0.5))
