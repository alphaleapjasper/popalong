"""The forest at night: Sleepy Little Forest, and the evening the real wolf comes."""
import math

from kit import any_of, feet, mixed, oval, register, wavy

PLACES, place = register()
MOONLIT = (0.62, 0.72, 1.0)

def woods(p, stand_clear, seed=1, firs=(), pond=False, mushrooms=True):
    floor = ['forest_ground_04', 'brown_mud_leaves_01']; soil = mixed('soil', floor, 1.3, tint=(0.4, 0.4, 0.36), far=(0.02, 0.028, 0.02)); page = mixed('page', floor, 1.0, tint=(0.5, 0.49, 0.44), patch=1.0)
    p.land(soil, rise=0.7, seed=seed, back=30); p.book(page, (.05, .06, .13)); r = p.dice
    if pond: p.water(-0.06, 3.6, 13, -5.6, 1.6, deep=(.006, .012, .02), waves=0.08)
    wet = lambda x, z: pond and x > 3.5 and -5.7 < z < 1.7
    clear = lambda x, z: wet(x, z) or (p.on_page(x, z) and stand_clear(x, z)); near = lambda x, z: p.on_page(x, z) or (abs(x) < 3.5 and -2.1 < z < 2.6)
    p.turf(['grass_medium_01', 'grass_bermuda_01'], 520, tall=0.9, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.4 + 0.6 * wavy(x * 1.3, z * 1.5, seed)), seed=seed, tint=(0.8, 1.0, 0.7), z0=-10, x0=-10, x1=10, page=0.6)
    p.turf(['fern_02'], 34, tall=1.6, thin=lambda x, z: 0 if clear(x, z) or near(x, z) else max(0, 0.45 + 0.6 * wavy(x, z, seed + 3)), seed=seed + 1, tint=(0.8, 1.0, 0.75), z0=-12, x0=-11, x1=11, z1=9, cell=1.0, front=4.8)
    p.turf(['moss_01'], 14, tall=1.0, thin=lambda x, z: 0 if clear(x, z) else max(0, 0.5 - 0.7 * wavy(x, z, seed + 6)), seed=seed + 2, z0=-8, x0=-8, x1=8, cell=1.0, page=0.6, front=4.8)
    for x, z, high, turn in firs: p.put('fir_sapling_medium', x, z, tall=high, turn=turn, tint=(0.75, 0.95, 0.85), sink=0.05)
    p.strew(['fir_sapling_medium'], 26, -22, 22, -34, -8, (5.5, 9.5), tint=(0.75, 0.95, 0.85), sink=0.05)
    p.strew(['fir_sapling'], 10, -9, 9, -8, -2.5, (0.7, 1.7), clear=near, tint=(0.75, 0.95, 0.85))
    p.strew(['rock_moss_set_01', 'rock_moss_set_02', 'boulder_01'], 7, -9, 9, -8, -2.6, (0.35, 0.9), clear=near, sink=0.1, alive_=False)
    p.strew(['tree_stump_01', 'tree_stump_02', 'dead_tree_trunk', 'dead_tree_trunk_02'], 5, -8, 8, -7, -2.6, (0.35, 0.7), clear=near, sink=0.05, alive_=False)
    p.strew(['fern_02'], 5, -2.9, 2.9, -1.65, -1.2, (0.22, 0.36), clear=clear, sink=0.01)
    p.strew(['tree_stump_01'], 1, -2.6, -1.9, -1.5, -1.3, 0.28, sink=0.02, alive_=False)
    for side in (-1, 1): p.strew(['fern_02'], 5, side * 4.7 - 1.2, side * 4.7 + 1.4, 4.2, 7.2, (0.6, 1.0))

def moon(p, look, ev, power=2.4, high=34, photo='misty_pines', strength=0.22, colour=MOONLIT, night=1.0, mist=(0.1, 0.16, 0.32), tint=(0.3, 0.52, 1.1)):
    """A real misty wood, photographed by day and shown the way film makers show night: dim, blue, with one hard light."""
    import bpy
    p.sky(photo, look=look, ev=ev, sun=power, colour=colour, photo_sun=0.4, strength=strength, high=high); p.night = night; p.haze, p.mist = list(mist), 34
    t = bpy.context.scene.world.node_tree; back = t.nodes['Background']; link = back.inputs[0].links[0].from_socket; x = t.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tint; t.links.new(link, x.inputs[0]); t.links.new(x.outputs[0], back.inputs[0])

FIRS = ((-5.4, -3.8, 6.4, 20), (5.8, -4.6, 7.2, 100), (-8.4, -5.6, 7.8, 240), (3.4, -7.2, 7.4, 320), (-2.8, -7.6, 8.0, 60), (9.2, -6.4, 8.4, 180))

@place('night-1')
def dusk(p):
    moon(p, 0.2, 1.2, power=1.8, strength=0.36, colour=(1, .62, .5), night=0.7, mist=(0.42, 0.3, 0.42), high=16, tint=(0.95, 0.62, 0.9)); woods(p, feet((-0.42, 0.44, 0.55), (0.4, 0.72, 0.6), (0.55, 0.03, 0.4)), seed=2, firs=FIRS)

@place('night-2')
def houses(p):
    moon(p, 0.34, 1.95, power=2.2, strength=0.2); woods(p, feet((-0.52, 0.52, 0.6), (0.04, 0.8, 0.4), (0.58, 0.6, 0.5)), seed=5, firs=FIRS[1:] + ((-6.4, -4.4, 6.8, 200),))

@place('night-3')
def yawn(p):
    moon(p, 0.55, 2.0, power=2.4, strength=0.16, high=40); woods(p, feet((-0.3, 0.42, 0.8), (0.54, 0.52, 0.5), (0.2, 0.82, 0.4)), seed=8, firs=FIRS[:4] + ((7.4, -3.6, 6.6, 10),))

@place('night-4')
def by_the_pond(p):
    moon(p, 0.72, 2.3, power=2.6, strength=0.14, high=30); woods(p, feet((-0.56, 0.72, 0.45), (0.02, 0.84, 0.4), (0.42, 0.42, 0.6)), seed=11, pond=True, firs=((-5.4, -3.8, 6.4, 20), (-8.4, -5.6, 7.8, 240), (2.4, -7.2, 7.4, 320), (-2.8, -7.6, 8.0, 60), (12.2, -7.4, 8.4, 180)))

@place('night-5')
def asleep(p):
    moon(p, 0.12, 2.0, power=2.6, strength=0.11, high=44); woods(p, feet((-0.7, 0.3, 0.4), (-0.18, 0.5, 0.75), (0.36, 0.66, 0.5), (0.74, 0.54, 0.5), (-0.56, 0.84, 0.35), (0.46, 0.03, 0.4)), seed=14, firs=FIRS)

@place('wolf-4')
def the_wolf(p):
    moon(p, 0.46, 1.2, power=2.0, strength=0.26, high=22, colour=(.7, .74, 1), night=0.6, mist=(0.3, 0.32, 0.44)); woods(p, feet((0.52, 0.34, 0.75), (-0.24, 0.52, 0.5), (-0.68, 0.66, 0.5)), seed=17, firs=FIRS)
