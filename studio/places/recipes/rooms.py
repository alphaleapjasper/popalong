"""Indoors, and the playground: How Do You Feel?"""
import math

from kit import any_of, at, bpy, feet, mixed, paint, register, slab, wavy

PLACES, place = register()

def room(p, wall, floor, lit, rug=None, night=False):
    """Three walls, a wooden floor, a skirting board, and a tall window on the left for the light to come in by."""
    boards = mixed('floor', [floor], 1.6, tint=(.95, .85, .74), patch=9); page = mixed('page', ['quatrefoil_jacquard_fabric'] if rug else [floor], .9, tint=rug or (.95, .85, .74), patch=9); paper, white = paint('wallpaper', wall, .85), paint('white', (.76, .74, .7), .5); p.height = lambda x, z: 0; slab(-9, 9, -5, 12, 0, boards)
    if rug: slab(-4.3, 4.3, -2.7, 2.9, .02, page, .03, .01)
    p.book(page, (.3, .12, .2)); slab(-9, 9, -5.2, -5, 6.4, paper, 6.4); slab(9, 9.2, -5, 12, 6.4, paper, 6.4); slab(-9.2, -9, -5, -3.6, 6.4, paper, 6.4); slab(-9.2, -9, .6, 12, 6.4, paper, 6.4); slab(-9.2, -9, -3.6, .6, 1.0, paper, 1.0); slab(-9.2, -9, -3.6, .6, 6.4, paper, 1.2); slab(-9, 9, -5, -4.93, .3, white, .3, .015); slab(-9, 9, -5, -4.95, 5.9, white, .12, .02); slab(-9.2, 9.2, -5.2, 12, 6.5, white, .1)
    for x0, x1 in ((-4.6, -2.0),):  # A window in the back wall, with the sky in it.
        slab(x0, x1, -4.99, -4.965, 4.9, paint('pane', lit, .2, glow=5 if not night else .5), 2.9); [slab(x - .05, x + .05, -4.97, -4.88, 5.0, white, 3.1, .01) for x in (x0, (x0 + x1) / 2, x1)]; [slab(x0 - .05, x1 + .05, -4.97, -4.88, y, white, .1, .01) for y in (5.0, 3.5, 2.05)]
        cloth = paint('curtain', (.5, .16, .12) if not night else (.12, .16, .34), .9); [slab(x + k * .085, x + k * .085 + .07, -4.86 + .05 * math.sin(k * 1.9), -4.79 + .05 * math.sin(k * 1.9), 5.3, cloth, 5.1, .03) for x in (x0 - .75, x1 + .12) for k in range(8)]
    l = bpy.data.lights.new('window', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 4.0, 3.8; l.energy = 420 if not night else 42; l.color = (1, .95, .86) if not night else (.5, .64, 1); o = bpy.data.objects.new('window', l); o.location = at(-8.9, 3.2, -1.5); o.rotation_euler = (at(1, 1.2, 0) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
    # The reader's side of the room has a window too.
    f = bpy.data.lights.new('behind', 'AREA'); f.shape = 'RECTANGLE'; f.size, f.size_y = 7, 3; f.energy = 520 if not night else 60; f.color = (1, .93, .82) if not night else (.42, .56, 1); o = bpy.data.objects.new('behind', f); o.location = at(-4.5, 5.2, 11.5); o.rotation_euler = (at(0, .4, -1) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
    w = bpy.data.worlds.new('room'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, .95, .88, 1) if not night else (.3, .42, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .22 if not night else .035
    p.lamp = (-8.4, 4.6, 1.2); p.thick = 0; p.photo_sun = 0

@place('feel-1')
def playground(p):
    p.sky('air_museum_playground', look=0.24, ev=1.0, sun=2.8); turf = ['leafy_grass', 'grass_path_2']; soil = mixed('soil', turf, 1.5, tint=(.34, .42, .2), far=(.05, .085, .022)); page = mixed('page', turf, 1.2, tint=(.42, .5, .26), patch=1.0); p.land(soil, rise=.12, seed=3, back=16); p.book(page, (.6, .3, .05)); clear = lambda x, z: p.on_page(x, z) and feet((-0.16, 0.5, 0.75), (0.52, 0.7, 0.5), (-0.62, 0.3, 0.4))(x, z)
    p.turf(['grass_bermuda_01', 'grass_medium_02'], 1700, tall=.85, thin=lambda x, z: 0 if clear(x, z) else 1, seed=3, tint=(.85, 1.25, .5), z0=-14, x0=-14, x1=14, page=.6); p.turf(['dandelion_01', 'flower_empodium'], 16, tall=.8, thin=lambda x, z: 0 if clear(x, z) else .7, seed=8, z0=-9, x0=-11, x1=11, cell=1, kinds=6, front=4.8)
    p.put('wooden_picnic_table', 6.2, -4.2, tall=.85, turn=24, alive_=False); p.put('painted_wooden_bench', -6.2, -4.0, tall=.9, turn=-16, alive_=False); steel, seat = paint('frame', (.5, .05, .03), .35, .3), paint('seat', (.05, .16, .42), .5)
    from space import beam
    for x in (-3.2, .6): beam((x - .7, 0, -5.4), (x, 3, -5.4), .09, steel); beam((x + .7, 0, -5.4), (x, 3, -5.4), .09, steel); beam((x, 0, -6.2), (x, 3, -5.4), .09, steel)
    beam((-3.2, 3, -5.4), (.6, 3, -5.4), .09, steel)
    for x in (-2.2, -.4): [beam((x + k, 3, -5.4), (x + k, .75, -5.35), .022, steel) for k in (-.2, .2)]; slab(x - .26, x + .26, -5.5, -5.2, .78, seat, .05, .01)
    for x, z, h, t in ((-8.4, -6, 4.8, 20), (8.8, -7, 5, 100)): p.put('tree_small_02', x, z, tall=h, turn=t, tint=(.85, 1.05, .65), sink=.05)

@place('feel-3')
def playroom(p):
    room(p, (.46, .56, .5), 'wood_floor', (.72, .88, 1), rug=(.42, 1.5, 1.35)); p.exposure, p.sun_power, p.sun_colour = 1.1, 2.4, '#fff0d8'
    for thing, x, z, tall, turn in (('wooden_bookshelf_worn', 3.6, -4.6, 3.2, 0), ('painted_wooden_chair_01', -6.3, -3.6, 1.6, 30), ('round_wooden_table_01', 6.7, -2.6, 1.3, 0), ('wicker_basket_01', 5.2, -3.6, .6, 40), ('wicker_basket_02', -5.0, -3.8, .55, 10), ('rubber_duck_toy', 6.6, -2.4, .3, 200), ('football', -4.4, -2.5, .36, 0), ('Ukulele_01', 7.6, -4.4, 1.3, 20), ('carved_wooden_elephant', 3.2, -4.4, .4, 0)): p.put(thing, x, z, tall=tall, turn=turn, alive_=False)
    for i, c in enumerate(((.55, .06, .04), (.06, .2, .5), (.75, .5, .06), (.08, .36, .14), (.55, .06, .04), (.06, .2, .5))): x, z = -5.6 + (i % 3) * .34 + (i // 3) * .17, -2.2; slab(x, x + .3, z, z + .3, .3 + (i // 3) * .3, paint(f'block{i}', c, .55), .3, .02)

@place('feel-4')
def bedroom(p):
    room(p, (.24, .3, .44), 'wood_floor', (.2, .32, .7), rug=(.7, .74, 1.0), night=True); p.exposure, p.sun_power, p.sun_colour, p.night = 2.7, .5, '#8fb0ff', .8; p.photo_sun, p.fill = .2, 1.6
    for thing, x, z, tall, turn in (('GothicBed_01', 4.6, -3.2, 3.2, -90), ('painted_wooden_nightstand', -4.6, -4.4, 1.3, 0), ('vintage_oil_lamp', -4.6, -4.4, .6, 0), ('wooden_bookshelf_worn', -7.2, -4.6, 3.0, 0), ('painted_wooden_chair_02', 7.8, -1.8, 1.6, -60), ('wicker_basket_01', -3.4, -4.2, .5, 0)): p.put(thing, x, z, tall=tall, turn=turn, alive_=False, sink=-1.3 if thing == 'vintage_oil_lamp' else 0)
    l = bpy.data.lights.new('bedside', 'POINT'); l.energy = 130; l.color = (1, .62, .28); l.shadow_soft_size = .16; o = bpy.data.objects.new('bedside', l); o.location = at(-4.5, 2.15, -4.0); bpy.context.scene.collection.objects.link(o)
