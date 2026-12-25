"""The sea, from above and from below: One, Two, Splash!, and Penguin's beach."""
import math

from kit import any_of, at, bpy, camera, feet, mixed, paint, register, slab, wavy, Matrix

PLACES, place = register()

def ocean(p, level=0.0, size=70, waves=1.0, wind=6.0, seed=1, deep=(.006, .03, .04), foam=0.6, front=9, calm=2.2, page=False):
    """Open water with real waves, worked out from the wind. Round the book it lies calmer, or it would wash over the pages."""
    me = bpy.data.meshes.new('sea'); me.from_pydata([(0, 0, 0)], [], []); o = bpy.data.objects.new('sea', me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('sea', 'OCEAN'); m.geometry_mode = 'GENERATE'; m.repeat_x = m.repeat_y = 3; m.resolution = m.viewport_resolution = 18; m.spatial_size = 24; m.size = size / 72; m.wave_scale = waves; m.wind_velocity = wind; m.choppiness = 1.1; m.wave_alignment = 0.35; m.random_seed = seed; m.time = 4.0; m.use_foam = True; m.foam_coverage = foam; m.foam_layer_name = 'foam'
    water = paint('sea water', deep, 0.04); t = water.node_tree; b = t.nodes['Principled BSDF']; b.inputs['IOR'].default_value = 1.333; f = t.nodes.new('ShaderNodeAttribute'); f.attribute_name = 'foam'; r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = 0.25, 0.9; t.links.new(f.outputs['Fac'], r.inputs[0])
    x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; t.links.new(r.outputs[0], x.inputs[0]); x.inputs[6].default_value = (*deep, 1); x.inputs[7].default_value = (.82, .88, .9, 1); t.links.new(x.outputs[2], b.inputs['Base Color']); q = t.nodes.new('ShaderNodeMapRange'); q.inputs[3].default_value, q.inputs[4].default_value = 0.04, 0.7; t.links.new(r.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Roughness'])
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 7; bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.18; bump.inputs['Distance'].default_value = 0.05; co = t.nodes.new('ShaderNodeTexCoord'); t.links.new(co.outputs['Object'], nz.inputs['Vector']); t.links.new(nz.outputs[0], bump.inputs['Height']); t.links.new(bump.outputs[0], b.inputs['Normal'])
    o.data.materials.append(water); o.location = (-size / 2 + size / 6, -front + size / 6, level); return o, water  # Its first tile lies round its middle, and the others follow.

@place('sea-1')
def surface(p):
    p.sky('simons_town_rocks', look=0.56, ev=1.75, sun=2.8, colour=(1, .93, .8)); p.fill = 2.4; p.haze, p.mist, p.thick = [0.78, 0.86, 0.9], 70, 0.42
    sea, water = ocean(p, waves=0.34, wind=7, seed=2); p.height = lambda x, z: 0; p.book(water, (.02, .1, .2))
    p.strew(['coast_rocks_01', 'coast_rocks_05'], 7, -15, 15, -20, -6, (1.0, 2.6), sink=0.35, alive_=False, clear=lambda x, z: abs(x) < 4)

@place('sea-5')
def leap(p):
    p.sky('umhlanga_sunrise', look=0.6, ev=1.7, sun=2.2, colour=(1, .62, .34), photo_sun=1.4, high=11); p.haze, p.mist, p.thick = [0.98, 0.74, 0.54], 60, 0.42
    sea, water = ocean(p, waves=0.4, wind=8, seed=6, deep=(.01, .03, .04)); p.height = lambda x, z: 0; p.book(water, (.02, .1, .2))

def seabed(p, stand_clear, seed=1, light=(.32, .78, .86), deep=(.012, .11, .17), ev=1.4, sun=3.0, corals=44, weeds=1.2, tone=(0.75, 0.95, 0.95)):
    """Under water there is no horizon: everything fades into blue, and the light comes down in a net of bright lines."""
    w = bpy.data.worlds.new('water'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; co = t.nodes.new('ShaderNodeTexCoord'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); ramp = t.nodes.new('ShaderNodeValToRGB'); mr = t.nodes.new('ShaderNodeMapRange')
    t.links.new(co.outputs['Generated'], sep.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value = -0.12, 0.62; t.links.new(sep.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], ramp.inputs[0]); ramp.color_ramp.elements[0].color = (*deep, 1); ramp.color_ramp.elements[1].color = (*light, 1); t.links.new(ramp.outputs[0], bg.inputs[0])
    from kit import sun as lamp
    p.lamp = (-3.2, 8.6, 2.4); p.sun_power, p.sun_colour, p.photo_sun, p.exposure = sun, '#d8fbff', 0.4, ev; lamp(sun, (.75, 1, 1), p.lamp, soft=3)
    floor = ['coast_sand_01', 'sand_01']; soil = mixed('soil', floor, 1.7, tint=tone, bump=1.5); page = mixed('page', floor, 1.3, tint=tone, patch=1.0, bump=1.5)
    for m in (soil, page):  # The bright net, moving over the sand.
        n = m.node_tree; q = n.nodes['Principled BSDF']; c = n.nodes.new('ShaderNodeTexCoord'); wob = n.nodes.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 1.6; n.links.new(c.outputs['Object'], wob.inputs['Vector']); mixv = n.nodes.new('ShaderNodeMix'); mixv.data_type = 'VECTOR'; mixv.inputs[0].default_value = 0.36; n.links.new(c.outputs['Object'], mixv.inputs[4]); n.links.new(wob.outputs['Color'], mixv.inputs[5])
        v = n.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 2.3; v.inputs['Randomness'].default_value = 1.0; n.links.new(mixv.outputs[1], v.inputs['Vector']); k = n.nodes.new('ShaderNodeMapRange'); k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[3].default_value, k.inputs[4].default_value = 0.0, 0.085, 1.65, 0.9; n.links.new(v.outputs['Distance'], k.inputs[0])
        s = n.nodes.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; n.links.new(q.inputs['Base Color'].links[0].from_socket, s.inputs[0]); n.links.new(k.outputs[0], s.inputs[3]); n.links.new(s.outputs[0], q.inputs['Base Color'])
    p.land(soil, rise=0.55, seed=seed, back=60, far=0.6); p.book(page, (.02, .1, .2)); near = lambda x, z: p.on_page(x, z) or (abs(x) < 3.7 and -2.1 < z < 3.2); clear = lambda x, z: p.on_page(x, z) and stand_clear(x, z)
    p.strew(['namaqualand_boulder_02', 'namaqualand_boulder_03', 'namaqualand_boulder_05', 'boulder_01', 'rock_moss_set_01'], 18, -15, 15, -22, -7, (0.8, 2.6), clear=near, sink=0.16, alive_=False); p.strew(['namaqualand_boulder_05', 'boulder_01', 'rock_moss_set_01'], 12, -11, 11, -6.5, -3, (0.25, 0.8), clear=near, sink=0.08, alive_=False)
    for col in ('coral1',): p.strew([col], corals, -10, 10, -9, 6, (0.25, 0.7), clear=near, sink=0.04, kind='house'); p.strew([col], 7, -2.9, 2.9, -1.65, -0.9, (0.14, 0.32), clear=clear, sink=0.02, kind='house')
    p.strew(['rock_07', 'rock_09'], 14, -9, 9, -7, 6, (0.1, 0.4), clear=near, sink=0.05, alive_=False); p.strew(['rock_09'], 5, -2.9, 2.9, -1.6, 1.6, (0.06, 0.12), clear=clear, sink=0.01, alive_=False)
    p.turf(['nettle_plant', 'weed_plant_02'], 40 * weeds, tall=2.6, thin=lambda x, z: 0 if near(x, z) else max(0, 0.2 + 0.8 * wavy(x, z, seed + 2)), seed=seed, tint=(0.7, 1.0, 0.45), z0=-11, x0=-12, x1=12, z1=8, cell=1.0, through=0.6, lean=24, front=5)
    p.strew(['pachira_aquatica_01'], 9, -13, 13, -12, -3.6, (1.6, 3.4), clear=near, tint=(0.75, 0.9, 0.35), through=0.6)
    p.haze, p.mist, p.thick, p.clear_to = [0.10, 0.42, 0.52], 9, 0.97, 11

@place('sea-2')
def shallow(p): seabed(p, feet((-0.1, 0.8, 0.5), (0.4, 0.3, 0.6), (-0.5, 0.3, 0.6)), seed=2)

@place('sea-3')
def sand(p): seabed(p, feet((0.52, 0.36, 0.7), (-0.4, 0.5, 1.0), (0, 0.8, 0.8)), seed=5, light=(.26, .7, .8), corals=16, weeds=0.5); p.haze = [0.08, 0.38, 0.48]

@place('sea-4')
def deep(p): seabed(p, feet((0.12, 0.78, 0.6), (0, 0.2, 1.4)), seed=8, light=(.03, .2, .34), deep=(.002, .022, .05), ev=1.9, sun=1.3, weeds=0.6); p.haze, p.mist, p.night = [0.02, 0.13, 0.24], 7, 0.6

@place('feel-2')
def beach(p):
    p.sky('umhlanga_sunrise', look=0.62, ev=0.95, sun=2.4, colour=(1, .82, .62), photo_sun=1.6, high=20); p.haze, p.mist, p.thick = [0.86, 0.84, 0.82], 70, 0.42
    sand_ = mixed('soil', ['coast_sand_01', 'sand_01'], 1.8, tint=(0.95, 0.88, 0.76)); page = mixed('page', ['coast_sand_01', 'sand_01'], 1.3, tint=(1, 0.93, 0.8), patch=1.0)
    p.land(sand_, rise=0.25, seed=4, back=26, shape=lambda x, z: -min(1.0, max(0, -z - 5.4) * 0.1)); p.book(page, (.1, .22, .3)); ocean(p, level=-0.14, waves=0.24, wind=6, seed=3, front=-5.4, deep=(.02, .07, .08), foam=0.9)
    p.strew(['namaqualand_boulder_03', 'boulder_01', 'namaqualand_boulder_05'], 9, -14, 14, -7, -3.4, (0.3, 1.0), sink=0.16, alive_=False, clear=lambda x, z: abs(x) < 4.4); p.turf(['grass_medium_01', 'grass_medium_02'], 500, tall=1.7, thin=lambda x, z: max(0, 0.9 * wavy(x, z, 3)) if abs(x) > 4.6 and z > -4 else 0, seed=4, tint=(1.3, 1.25, 0.7), z0=-4, x0=-12, x1=12)
    p.put('lifebuoy', -4.3, -1.8, tall=0.5, turn=30, alive_=False); p.put('wooden_bucket_01', 4.2, -1.6, tall=0.36, turn=0, alive_=False)
