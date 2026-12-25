"""An old town and its edges: the rest of Beep Beep, Big Red Bus!, and How a Fire Engine Works."""
import math

from kit import METRE, any_of, at, box, bpy, feet, mixed, paint, register, slab, stand, wavy
from meadow import fence
from space import beam

PLACES, place = register()
STONE, WHITE = ['h-nivelles8', 'h-dijon1', 'h-nivelles9', 'h-nivelles2'], ['h-brussels', 'h-troyes3', 'h-troyes4', 'h-troyes6']

def house(p, n): return p.get(n, kind='house')
def size(p, n): lo, hi = box(house(p, n)); return (hi.x - lo.x) * METRE, (hi.y - lo.y) * METRE
def terrace(p, names, x, z, way):
    """A row of houses side by side. `way`: 0 faces the reader, 1 lines the left of a street and -1 the right."""
    for n in names:
        w, d = size(p, n)
        if way == 0: stand(house(p, n), x + w / 2, z - d / 2, scale=METRE); x += w + 0.01
        else: stand(house(p, n), x - way * d / 2, z - w / 2, scale=METRE, turn=90 * way); z -= w + 0.01

def markings(p, z, x0=-34, x1=35):
    line = paint('line', (.7, .68, .62), 0.75)
    for i in range(x0, x1):
        x = i * 1.0 + 0.2; on = abs(x) < p.wide - 0.25
        if abs(abs(x) - 3) > 0.3: slab(x - 0.29, x + 0.29, z - .022, z + .022, (p.top + .002 if on else -0.018), line, 0.002)

def street(p, left, right, gap=(-3.75, 2.95), lane=True, verge=True, road=(-0.8, 1.2), seed=1, trees=True, church=-33):
    """A road past the page, houses behind it, and a lane that runs back between them to the church."""
    road_, walk, cobble, lawn = (mixed('road', ['asphalt_02', 'asphalt_02'], 2.1, patch=3), mixed('walk', ['pavement_02'], 0.9, patch=9), mixed('cobble', ['cobblestone_floor_04'], 0.75, patch=9), mixed('lawn', ['leafy_grass', 'grass_path_2'], 1.4, tint=(.34, .42, .2), far=(.05, .085, .022)))
    p.height = lambda x, z: -0.02 if road[0] < z < road[1] else 0.03 if -3.3 < z < 2.25 else 0.0
    slab(-40, 40, *road, -0.02, road_); slab(-40, 40, -3.3, road[0], 0.03, walk, 0.1, 0.01); slab(-40, 40, road[1], 2.25, 0.03, walk, 0.1, 0.01); slab(-60, 60, 2.25, 30, 0.0, lawn if verge else cobble); slab(-120, 120, -260, -3.2, -0.05, lawn); slab(gap[0], gap[1], -36, -3.3, -0.01, cobble)
    for o in p.book(walk, (.35, .03, .02)): pass
    slab(.005 - p.wide, p.wide - .005, road[0], road[1], p.top + .0005, road_, 0.004); markings(p, (road[0] + road[1]) / 2)
    wl = sum(size(p, n)[0] + .01 for n in left[:3]); terrace(p, left[:3], gap[0] - wl, -3.35, 0); terrace(p, right[:3], gap[1], -3.35, 0)
    if lane:
        terrace(p, left[3:], gap[0], -3.35 - size(p, left[2])[1], 1); terrace(p, right[3:], gap[1], -3.35 - size(p, right[0])[1], -1); stand(house(p, 'church-fagnolle'), -1.3, church, scale=METRE * 1.3)
    if trees:
        for x, z, h, t in ((-4.6, -2.3, 3.1, 0), (4.5, -2.35, 2.7, 130), (1.9, -13, 3, 20)): p.put('tree_small_02', x, z, tall=h, turn=t, tint=(.85, 1, .7))
        p.put('island_tree_02', -2.6, -9, tall=2.6, turn=50, tint=(.85, 1, .7))
    p.strew(['tree_small_02', 'island_tree_02'], 40, -45, 45, -95, -40, (3.5, 6.5), tint=(.8, .95, .7), sink=.1)
    for x, z in ((-3.35, -1.15), (3.4, -1.15), (-3.3, -7.5), (2.5, -7.5), (-3.3, -13), (2.5, -13)): p.put('lamp-victorian', x, z, tall=1.6, kind='house')
    if verge:
        p.turf(['grass_medium_01', 'grass_medium_02'], 1100, tall=1.05, thin=lambda x, z: 1 if z > 2.4 else 0, seed=seed, tint=(.9, 1.15, .6), z0=2, x0=-9, x1=9); p.turf(['dandelion_01', 'flower_ursinia'], 12, tall=.9, thin=lambda x, z: .8 if z > 2.6 else 0, seed=seed + 1, z0=2, x0=-9, x1=9, cell=1.0, kinds=6)

def river_street(p, stand_clear, seed=1, viaduct=False, high=1.44):
    """Water across the page, a towpath in front of it, and the town on the far bank."""
    lawn = ['leafy_grass', 'grass_path_2']; soil = mixed('soil', lawn, 1.5, tint=(.34, .42, .2), far=(.05, .085, .022)); page = mixed('page', lawn, 1.2, tint=(.42, .5, .26), patch=1.0); river = lambda x: 0.05 + .12 * math.sin(x * .6)
    p.land(soil, rise=0.35, seed=seed, far=.3, shape=lambda x, z: -.5 * math.exp(-((z - river(x)) / .75) ** 4) if abs(x) > p.wide + .05 else 0); p.book(page, (.35, .03, .02)); p.water(-.16, -50, -3.02, -1.1, 1.2, deep=(.02, .045, .04), waves=.18); p.water(-.16, 3.02, 50, -1.1, 1.2, deep=(.02, .045, .04), waves=.18); p.water(p.top + .003, -2.99, 2.99, -.62, .72, deep=(.02, .045, .04), waves=.18)
    wet = lambda x, z: -.72 < z < .82; path = lambda x: 1.18 + .06 * math.sin(x); p.track(mixed('dirt', ['gravel_ground_01', 'dry_mud_field_001'], 1.1, tint=(.85, .78, .68)), path, .36)
    clear = lambda x, z: wet(x, z) or abs(z - path(x)) < .3 or (p.on_page(x, z) and stand_clear(x, z))
    p.turf(['grass_medium_01', 'grass_medium_02'], 1300, tall=1.0, thin=lambda x, z: 0 if clear(x, z) else .9, seed=seed, tint=(.9, 1.2, .55), z0=-13, x0=-13, x1=13, page=.6); p.turf(['nettle_plant', 'weed_plant_02'], 60, tall=1.1, thin=lambda x, z: .8 if -1.15 < z < -.7 or .75 < z < .95 else 0, seed=seed + 2, tint=(.9, 1.1, .5), z0=-1.5, z1=1.25, x0=-12, x1=12, cell=.25, page=.6)
    p.turf(['dandelion_01'], 14, tall=1.0, thin=lambda x, z: 0 if clear(x, z) else .6, seed=seed + 3, z0=-6, x0=-11, x1=11, cell=1.0, kinds=6, front=4.8); p.strew(['rock_07', 'rock_09'], 12, -9, 9, -1.1, -.75, (.1, .28), clear=lambda x, z: abs(x) < 3.1, sink=.05, alive_=False)
    if viaduct:
        stone = mixed('stone', ['white_sandstone_blocks_02', 'sandstone_blocks_05'], 1.0, tint=(.72, .64, .54)); z0, z1, top = -1.62, -1.0, p.top + high
        for i in range(-16, 17):
            x = i * 2.0 + 1.0; y = p.ground(x, -1.3); slab(x - .2, x + .2, z0, z1, top - .5, stone, top - .5 - y + .3, .015)
            for k in range(12):  # The arch between two piers, stone by stone.
                a, b = math.pi * k / 12, math.pi * (k + 1) / 12; xa, xb = x + 1 - .8 * math.cos(a), x + 1 - .8 * math.cos(b); y_ = top - 1.02 + .8 * math.sin((a + b) / 2); slab(min(xa, xb) - .003, max(xa, xb) + .003, z0, z1, top - .1, stone, max(.05, top - .1 - y_))
        slab(-40, 40, z0 - .04, z1 + .04, top, stone, .12, .012); rail, wood = paint('rail', (.3, .22, .17), .35, .9), mixed('sleepers', ['weathered_planks', 'rough_wood'], .6, tint=(.4, .33, .27))
        for x in range(-120, 121): slab(x * .16 - .035, x * .16 + .035, z0 + .1, z1 - .1, top + .018, wood, .02)
        for z in (-1.42, -1.2): slab(-40, 40, z - .009, z + .009, top + .045, rail, .03)
        for x in range(-20, 21): slab(x * 1.0 - .03, x * 1.0 + .03, z1 - .01, z1 + .03, top + .2, stone, .2, .006)
    else: terrace(p, ['h-brussels', 'h-nivelles8', 'h-troyes3', 'h-dijon1', 'h-nivelles9', 'h-troyes4', 'h-nivelles2'], -11.5, -3.6, 0)
    if viaduct: terrace(p, ['h-dijon1', 'h-nivelles8'], -10.5, -7.5, 0); terrace(p, ['h-nivelles9', 'h-troyes6'], 5.2, -8.5, 0); stand(house(p, 'church-fagnolle'), 1.6, -16, scale=METRE * 1.2)
    for x, z, h, t in ((-7.4, -4.4, 4.2, 0), (7.6, -4.8, 4.6, 200), (-2.2, -6.4, 3.8, 90)): p.put('tree_small_02', x, z if viaduct else -2.7, tall=h if viaduct else h * .7, turn=t, tint=(.85, 1.05, .65), sink=.05)
    p.strew(['tree_small_02', 'island_tree_02'], 30, -46, 46, -90, -26, (3.4, 6.5), tint=(.8, .95, .7), sink=.1)

@place('bus-1')
def bus_stop(p):
    # Wide screens show the first town, from studio/places/town.py. This is the same square for upright ones.
    p.sky('golden_gate_hills', look=0.3, ev=.95, sun=2.8, colour=(1, .94, .82)); street(p, ['h-nivelles2', 'h-troyes3', 'h-nivelles8', 'h-brussels'], ['h-dijon1', 'h-nivelles9', 'h-troyes6', 'h-troyes4'], gap=(-3.2, 3.0), seed=3)

@place('bus-2')
def bridge(p):
    p.sky('golden_gate_hills', look=0.3, ev=.95, sun=2.8, colour=(1, .94, .82)); river_street(p, feet((-0.4, 0.62, 0.55)), seed=2, viaduct=True)

@place('fire-4')
def ladder(p):
    p.sky('clarens_midday', look=0.3, ev=.95, sun=2.8); street(p, WHITE[:2] + ['h-dijon1', 'h-nivelles8', 'h-troyes6', 'h-nivelles9'], ['h-nivelles2', 'h-troyes4', 'h-nivelles8', 'h-brussels', 'h-dijon1'], gap=(-4.6, 2.2), seed=4, trees=False); p.put('tree_small_02', -4.2, -2.2, tall=2.9, turn=70, tint=(.85, 1.05, .65)); p.put('tree_small_02', 4.8, -2.3, tall=2.8, turn=200, tint=(.85, 1.05, .65))

@place('bus-4')
def hurry(p):
    p.sky('golden_gate_hills', look=0.3, ev=.95, sun=2.8, colour=(1, .94, .82)); street(p, ['h-nivelles9', 'h-troyes4', 'h-nivelles8', 'h-brussels', 'h-dijon1', 'h-troyes3'], ['h-troyes3', 'h-brussels', 'h-nivelles2', 'h-nivelles8', 'h-troyes6'], gap=(-2.4, 4.0), seed=6, church=-38)

@place('fire-2')
def make_way(p):
    p.sky('clarens_midday', look=0.12, ev=.95, sun=2.8); street(p, ['h-troyes6', 'h-nivelles2', 'h-brussels', 'h-dijon1', 'h-nivelles9'], ['h-nivelles8', 'h-troyes4', 'h-dijon1', 'h-troyes3', 'h-brussels'], gap=(-3.2, 3.4), seed=8, church=-36)

@place('fire-5')
def put_out(p):
    p.sky('kloppenheim_06', look=0.52, ev=1.6, sun=2.4, colour=(1, .68, .38), photo_sun=1.4); p.haze, p.mist, p.thick = [.96, .74, .52], 52, 0.42; street(p, ['h-nivelles2', 'h-troyes3', 'h-brussels', 'h-nivelles8', 'h-dijon1', 'h-troyes6'], ['h-dijon1', 'h-nivelles9', 'h-troyes6', 'h-troyes4', 'h-nivelles8'], seed=10, verge=False)

@place('bus-5')
def goodbye(p):
    p.sky('kloppenheim_06', look=0.36, ev=1.55, sun=2.4, colour=(1, .7, .42), photo_sun=1.4); p.haze, p.mist, p.thick = [.97, .78, .56], 60, 0.42
    turf = ['leafy_grass', 'grass_path_2']; soil = mixed('soil', turf, 1.5, tint=(.4, .42, .2), far=(.07, .08, .022)); road_ = mixed('road', ['asphalt_02', 'asphalt_02'], 2.2, patch=3); page = mixed('page', turf, 1.2, tint=(.5, .52, .26), patch=1.0); p.land(soil, rise=.3, seed=5, far=.2); p.book(page, (.35, .03, .02))
    slab(-50, -p.wide - .03, .1, 1.72, .03, road_, .06, .01); slab(p.wide + .03, 50, .1, 1.72, .03, road_, .06, .01); slab(.005 - p.wide, p.wide - .005, .1, 1.72, p.top + .002, road_, .01); markings(p, .92); tar = lambda x, z: .04 < z < 1.78; clear = lambda x, z: tar(x, z) or -9.4 < z < -6.2
    slab(-70, 70, -9.2, -6.4, .22, road_, .4); line = paint('line2', (.75, .73, .68), .7); [slab(x * 2.2 - .5, x * 2.2 + .5, -7.86, -7.74, .223, line, .002) for x in range(-20, 21)]
    p.turf(['grass_medium_01', 'grass_medium_02'], 1200, tall=1.1, thin=lambda x, z: 0 if clear(x, z) else .85, seed=5, tint=(1.35, 1.25, .5), z0=-14, x0=-14, x1=14, page=.6); p.turf(['dandelion_01', 'flower_ursinia'], 12, tall=.9, thin=lambda x, z: 0 if clear(x, z) else .6, seed=9, z0=-6, x0=-11, x1=11, cell=1.0, kinds=6, front=4.8)
    fence(p, -14, 14, -3.6, 4); p.strew(['tree_small_02', 'island_tree_02'], 34, -46, 46, -90, -18, (3.4, 6), tint=(.95, .95, .6), sink=.1); p.put('tree_small_02', -8.4, -4.8, tall=4.4, turn=40, tint=(1, 1.05, .6))

@place('bus-3')
def digging(p):
    p.sky('ludwikowice_farmland', look=0.68, ev=1.05, sun=2.8, colour=(1, .92, .78)); mud = ['brown_mud_03', 'dry_mud_field_001']; soil = mixed('soil', mud, 1.7, tint=(.72, .6, .46), far=(.1, .1, .05), bump=1.5); page = mixed('page', mud, 1.3, tint=(.85, .7, .54), patch=1.0, bump=1.5)
    heaps = ((-5.4, -3.6, 1.5, 1.2), (6.6, -4.4, 2.0, 1.5), (1.6, -5.6, 1.7, 1.0), (-9.5, -7, 2.6, 1.7), (4.8, 3.8, .8, .35)); p.land(soil, rise=.35, seed=7, far=.3, shape=lambda x, z: sum(h * math.exp(-(math.hypot(x - a, z - b) / r) ** 2) * (1 + .12 * math.sin(x * 7) * math.cos(z * 6)) for a, b, r, h in heaps if abs(x) > 3.1 or abs(z) > 1.95)); p.book(page, (.35, .03, .02))
    steel, yellow = paint('steel', (.3, .3, .32), .5, .8), paint('crane', (.75, .46, .03), .45, .2); beam((8.2, 0, -10), (8.2, 9, -10), .22, yellow)
    for i in range(18): beam((7.95, i * .5, -9.75), (8.45, i * .5 + .5, -9.75), .04, yellow); beam((8.45, i * .5, -9.75), (7.95, i * .5 + .5, -9.75), .04, yellow)
    beam((3.0, 8.7, -10), (10.6, 8.7, -10), .2, yellow); beam((8.2, 9.9, -10), (3.6, 8.8, -10), .04, steel); beam((8.2, 9.9, -10), (10.4, 8.8, -10), .04, steel); beam((8.2, 9, -10), (8.2, 9.9, -10), .14, yellow); beam((4.4, 8.6, -10), (4.4, 5.6, -10), .025, steel)
    brick = mixed('brick', ['red_brick_03'], 1.0, patch=9)
    for f in range(3): slab(-4.6, 1.4, -13, -9, 1.35 * (f + 1), mixed('slab', ['concrete_floor_02'], 1.6, tint=(.8, .8, .8), patch=9) if not f else bpy.data.materials['slab'], .16); [slab(x - .11, x + .11, z - .11, z + .11, 1.35 * (f + 1), bpy.data.materials['slab'], 1.35) for x in (-4.4, -2.4, -.8, 1.2) for z in (-9.2, -12.8)]
    slab(-4.6, -1.6, -9.15, -9.0, 1.2, brick, 1.2); slab(-4.6, -3.0, -9.15, -9.0, 2.5, brick, 1.15)
    for x, z, t in ((-4.4, -2.5, 6), (-3.4, -2.6, -3), (4.6, -2.6, 4), (5.6, -2.4, -8)): p.put('concrete_road_barrier', x, z, tall=.42, turn=t, alive_=False)
    p.strew(['cement_bag', 'wooden_crate_01', 'wooden_crate_02', 'plastic_crate_01'], 9, -6.5, 6.5, -3.3, -2.7, (.2, .45), sink=.01, alive_=False, clear=lambda x, z: abs(x) < 3.2); p.strew(['rock_07', 'rock_09', 'stone_01'], 34, -10, 10, -4, 7, (.06, .26), sink=.03, alive_=False, clear=lambda x, z: p.on_page(x, z) or (abs(x) < 3.4 and abs(z) < 2.3))
    p.turf(['weed_plant_02', 'grass_medium_02'], 130, tall=1.1, thin=lambda x, z: 0 if p.on_page(x, z) else max(0, .7 * wavy(x, z, 4)), seed=4, tint=(1, 1.15, .55), z0=-12, x0=-12, x1=12); p.strew(['tree_small_02', 'island_tree_02'], 24, -46, 46, -80, -24, (3.4, 6), tint=(.85, .95, .65), sink=.1)

@place('fire-3')
def yard(p):
    p.sky('alps_field', look=0.3, ev=1.0, sun=2.8, colour=(1, .95, .86)); tar, page = mixed('yard', ['asphalt_02', 'concrete_floor_02'], 2.0, patch=2.4), mixed('page', ['asphalt_02', 'concrete_floor_02'], 1.6, patch=1.6); lawn = mixed('lawn', ['leafy_grass'], 1.4, tint=(.34, .42, .2), far=(.05, .085, .022)); p.height = lambda x, z: 0; slab(-60, 60, -8, 30, 0, tar); slab(-120, 120, -200, -7.9, -.03, lawn); p.book(page, (.35, .03, .02))
    station(p, -3.6); p.put('fire_hydrant', 4.3, -2.6, tall=.5, turn=20, alive_=False); p.strew(['tree_small_02', 'island_tree_02'], 26, -40, 40, -60, -14, (3.6, 6.5), tint=(.8, .95, .7), sink=.1); p.put('tree_small_02', -9.6, -4.4, tall=4.2, turn=10, tint=(.85, 1, .65)); p.put('tree_small_02', 10.4, -5, tall=4.6, turn=90, tint=(.85, 1, .65))

def station(p, z, open_=False):
    """A fire station of red brick, with three big doors."""
    brick, trim, red, dark = mixed('brick', ['red_brick_03'], 1.0, tint=(.9, .8, .76), patch=9), mixed('trim', ['white_sandstone_blocks_02'], 1.2, patch=9), paint('door', (.42, .02, .015), .32), paint('glass', (.02, .025, .03), .05)
    doors = (-4.4, 0, 4.4); wide = 1.55; slab(-7, 7, z - 6, z - .3, 5.2, brick, 1.9); slab(-7.1, 7.1, z - 6, z - .2, 3.4, trim, .14, .02); slab(-7.15, 7.15, z - 6, z - .16, 5.36, trim, .18, .02)
    for x0, x1 in ((-7, doors[0] - wide), (doors[0] + wide, doors[1] - wide), (doors[1] + wide, doors[2] - wide), (doors[2] + wide, 7)): slab(x0, x1, z - 6, z - .3, 3.3, brick, 3.3); slab(x0 - .02, x1 + .02, z - .34, z - .24, .3, trim, .3, .01)
    for x in doors:
        slab(x - wide, x + wide, z - .5, z - .42, 3.0, red, 3.0)
        for k in range(4):
            a = x - wide + .1 + k * (2 * wide - .1) / 4; b = a + (2 * wide - .1) / 4 - .1; slab(a, b, z - .43, z - .4, 2.75, dark, .75, .008); slab(a, b, z - .43, z - .395, 1.85, red, 1.6, .02)
        slab(x - wide, x + wide, z - .45, z - .22, 3.28, trim, .28, .02)
        for w in (-.7, .7): slab(x + w - .32, x + w + .32, z - .32, z - .26, 4.75, dark, .95, .01); slab(x + w - .38, x + w + .38, z - .34, z - .2, 3.8, trim, .08, .01)
    lamp = paint('lamp', (1, .82, .5), .3, glow=6); [slab(x - .06, x + .06, z - .26, z - .1, 3.05, lamp, .16, .02) for x in (-2.2, 2.2)]

@place('fire-1')
def pole(p):
    """Inside the station: brick walls, lockers, and light from the open doors."""
    p.sky('alps_field', look=0.3, ev=1.6, sun=3.4, colour=(1, .94, .84), high=30, strength=1.3); floor, page = mixed('floor', ['concrete_floor_02'], 2.0, patch=4), mixed('page', ['concrete_floor_02'], 1.6, patch=2); brick, white = mixed('brick', ['red_brick_03'], 1.0, tint=(.95, .86, .8), patch=9), paint('wall', (.72, .7, .64), .7); p.height = lambda x, z: 0; slab(-14, 14, -5.4, 14, 0, floor); p.book(page, (.35, .03, .02))
    slab(-14, 14, -5.6, -5.4, 1.7, brick, 1.7); slab(-14, 14, -5.6, -5.4, 7.5, white, 5.8); slab(-14, 14, -5.42, -5.36, 1.76, paint('rail', (.42, .02, .015), .4), .07); steel, red, brass = paint('steel', (.55, .56, .58), .35, .9), paint('locker', (.36, .02, .015), .36), paint('brass', (.8, .56, .2), .16, 1)
    for i in range(12): x = -10.4 + i * .82; (abs(x) > .9) and (slab(x - .38, x + .38, -5.36, -4.8, 2.3, red, 2.2, .012), slab(x - .3, x + .3, -4.81, -4.79, 2.15, steel, .05), slab(x + .22, x + .26, -4.8, -4.77, 1.2, steel, .22))
    for x in (-4.6, 6.4): slab(x - .7, x + .7, -5.38, -5.34, 5.6, paint('sky window', (.7, .85, 1), .2, glow=2.4) if 'sky window' not in bpy.data.materials else bpy.data.materials['sky window'], 2.4); [slab(x + k * .7 - .03, x + k * .7 + .03, -5.35, -5.3, 5.6, steel, 2.4) for k in (-1, 0, 1)]
    slab(-14, 14, -5.4, 3, 7.5, white, .1); [slab(-14, 14, z - .09, z + .09, 7.35, steel, .3) for z in (-4, -2, 0, 2)]
    p.put('metal_tool_chest', 5.4, -4.2, tall=1.2, turn=0, alive_=False); p.put('ladder_sectioned_01', -7.2, -4.6, tall=3.6, turn=0, alive_=False); p.strew(['old_tyre', 'metal_jerrycan', 'wooden_crate_02'], 6, -9, 9, -4.4, -3.2, (.35, .6), sink=0, alive_=False, clear=lambda x, z: abs(x) < 3.6)
