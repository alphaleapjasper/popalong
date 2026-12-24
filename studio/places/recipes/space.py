"""Zoom to the Moon!: a launch pad before dawn, the sky above the air, and the Moon."""
import math, random, subprocess

from kit import Matrix, any_of, at, bpy, feet, mixed, paint, register, slab, wavy

PLACES, place = register()

def beam(a, b, thick, mat):
    """One steel bar from here to there."""
    from kit import Vector
    a, b = at(*a), at(*b); d = b - a; o = slab(-.5, .5, -.5, .5, .5, mat, 1); o.matrix_world = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((thick, thick, d.length, 1)); return o

def tower(p, x, z, high, wide, mat, lamps):
    """The launch tower: four legs, a floor at every level, and a zigzag up each side."""
    y0 = p.height(x, z); step = 0.62; n = int(high / step)
    for sx in (-1, 1):
        for sz in (-1, 1): beam((x + sx * wide, y0, z + sz * wide), (x + sx * wide, y0 + n * step, z + sz * wide), 0.075, mat)
    for i in range(n + 1):
        y = y0 + i * step
        for s in (-1, 1): beam((x - wide, y, z + s * wide), (x + wide, y, z + s * wide), 0.045, mat); beam((x + s * wide, y, z - wide), (x + s * wide, y, z + wide), 0.045, mat)
        if i < n:
            q = 1 if i % 2 else -1
            for s in (-1, 1): beam((x - q * wide, y, z + s * wide), (x + q * wide, y + step, z + s * wide), 0.032, mat); beam((x + s * wide, y, z - q * wide), (x + s * wide, y + step, z + q * wide), 0.032, mat)
        if i % 2: slab(x - wide * .9, x + wide * .9, z - wide * .9, z + wide * .9, y + 0.02, mat, 0.03)
        if i % 3 == 1: beam((x + wide, y + .3, z + wide), (x + wide + .04, y + .3, z + wide + .04), 0.07, lamps)

def pad(p, seed, stand_clear):
    concrete = ['concrete_floor_02', 'asphalt_02']; soil = mixed('soil', ['dry_ground_01', 'gravelly_sand'], 1.7, tint=(0.6, 0.55, 0.48), far=(0.05, 0.045, 0.04)); page = mixed('page', concrete, 1.6, tint=(0.62, 0.62, 0.62), patch=1.4)
    p.land(soil, rise=0.2, seed=seed, far=0.1, near=13.6, shape=lambda x, z: -0.03); apron = mixed('apron', concrete, 2.2, tint=(0.55, 0.55, 0.55)); slab(-13, 13, -10, 11, 0.012, apron, 0.05); p.height = lambda x, z: 0.012 if abs(x) < 13 and -10 < z < 11 else 0; p.book(page, (.08, .1, .2))
    steel, lamp, warm = paint('steel', (.34, .12, .07), 0.5, 0.7), paint('lamp', (1, .08, .03), 0.3, glow=30), paint('flood', (1, .92, .74), 0.3, glow=60); line = paint('line', (.75, .6, .12), 0.7)
    tower(p, 4.9, -5.2, 7.6, 0.62, steel, lamp); tower(p, -6.4, -8.0, 5.0, 0.5, steel, lamp); beam((4.3, 5.2, -5.2), (1.9, 5.2, -5.2), 0.09, steel); beam((4.3, 4.6, -5.2), (1.9, 5.2, -5.2), 0.05, steel)
    for x, z in ((-4.6, -4.4), (7.4, -3.4), (-8.6, -5)):
        beam((x, 0, z), (x, 3.0, z), 0.07, steel)
        for k in (-.16, 0, .16): slab(x + k - .06, x + k + .06, z, z + .05, 3.1, warm, .12)
        l = bpy.data.lights.new('flood', 'SPOT'); l.energy = 260; l.color = (1, .9, .72); l.spot_size = 1.5; l.shadow_soft_size = .12; o = bpy.data.objects.new('flood', l); o.location = at(x, 3.05, z + .1); o.rotation_euler = (at(0, 0, 0) - o.location).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
    for a in range(0, 360, 12): x, z = 4.6 * math.cos(math.radians(a)), 3.1 * math.sin(math.radians(a)); (abs(x) > 3.2 or abs(z) > 2.0) and slab(x - .13, x + .13, z - .035, z + .035, 0.018, line, .004)
    p.strew(['metal_jerrycan', 'wooden_crate_02', 'plastic_crate_01'], 7, -7, 7, -3.6, -2.6, (0.25, 0.45), sink=0, alive_=False); p.put('concrete_road_barrier', -4.7, -2.4, tall=0.42, turn=8, alive_=False); p.put('concrete_road_barrier', 4.6, -2.6, tall=0.42, turn=-6, alive_=False)

@place('space-1')
def suit_up(p):
    p.sky('kiara_1_dawn', look=0.6, ev=0.95, sun=0.8, colour=(1, .7, .6), photo_sun=0.6, high=14); p.thick = 0.42; p.night, p.haze, p.mist = 0.5, [0.7, 0.5, 0.6], 46; pad(p, 2, feet((-0.34, 0.56, 0.5), (0.36, 0.34, 0.6), (0.72, 0.78, 0.4)))

@place('space-2')
def countdown(p):
    p.sky('rogland_clear_night', look=0.5, ev=0.9, sun=0.4, colour=(.7, .8, 1), photo_sun=0.2, high=40, strength=0.22); p.thick = 0.42; p.night, p.haze, p.mist = 0.9, [0.16, 0.14, 0.2], 46; pad(p, 5, feet((0, 0.3, 0.7), (0, 0.8, 2.4)))

def stars(strength=1.0, tint=(1, 1, 1), nebula=None, seed=1):
    """A clear sky without air: hard little stars, and the faint band of the Milky Way."""
    w = bpy.data.worlds.new('space'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; co = t.nodes.new('ShaderNodeTexCoord'); total = None
    def add(a, b):
        if a is None: return b
        x = t.nodes.new('ShaderNodeVectorMath'); x.operation = 'ADD'; t.links.new(a, x.inputs[0]); t.links.new(b, x.inputs[1]); return x.outputs[0]
    for scale, size, power in ((90, .045, 9), (210, .05, 3.2), (420, .07, 1.1)):
        v = t.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = scale; t.links.new(co.outputs['Generated'], v.inputs['Vector']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 0, size, 1, 0; t.links.new(v.outputs['Distance'], r.inputs[0])
        k = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(v.outputs['Color'], k.inputs[0]); m = t.nodes.new('ShaderNodeMath'); m.operation = 'POWER'; m.inputs[1].default_value = 7; t.links.new(k.outputs[0], m.inputs[0]); q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; t.links.new(r.outputs[0], q.inputs[0]); t.links.new(m.outputs[0], q.inputs[1])
        c = t.nodes.new('ShaderNodeMix'); c.data_type = 'RGBA'; t.links.new(k.outputs[1], c.inputs[0]); c.inputs[6].default_value, c.inputs[7].default_value = (.7, .82, 1, 1), (1, .86, .66, 1); s = t.nodes.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; t.links.new(c.outputs[2], s.inputs[0]); g = t.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = power * strength; t.links.new(q.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], s.inputs[3]); total = add(total, s.outputs[0])
    # Dust and glowing gas: soft clouds, folded over themselves.
    for scale, colour, power, off in (nebula or ((1.6, (.10, .12, .2), .16, 0), (2.6, (.2, .15, .13), .1, 4))):
        mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (off + seed, off * 1.7, off * .6); mp.inputs['Scale'].default_value = (1, 1, 2.2); t.links.new(co.outputs['Generated'], mp.inputs[0]); n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 12; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = 1.1; t.links.new(mp.outputs[0], n.inputs['Vector'])
        r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .46, .8; t.links.new(n.outputs[0], r.inputs[0]); m = t.nodes.new('ShaderNodeMath'); m.operation = 'POWER'; m.inputs[1].default_value = 1.7; t.links.new(r.outputs[0], m.inputs[0]); g = t.nodes.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = power * strength; t.links.new(m.outputs[0], g.inputs[0])
        s = t.nodes.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; s.inputs[0].default_value = colour; t.links.new(g.outputs[0], s.inputs[3]); total = add(total, s.outputs[0])
    t.links.new(total, bg.inputs[0]); bg.inputs[1].default_value = 1.0

def light(p, power, colour, stands, ev):
    from kit import sun
    p.lamp, p.sun_power, p.photo_sun, p.exposure, p.sun_colour = stands, power, 0.4, ev, '#%02x%02x%02x' % tuple(int(255 * c ** .4545) for c in colour); sun(power, colour, stands, soft=0.5); p.thick = 0.0

@place('space-4')
def on_the_moon(p):
    stars(0.5, nebula=((1.6, (.05, .06, .1), .03, 0),)); light(p, 5.2, (1, .97, .92), (-7.6, 4.2, 3.4), 0.75); p.night = 0.5
    dust = ['moon_01', 'moon_dusted_01']; soil = mixed('soil', dust, 2.4, tint=(0.98, 1.06, 1.2), bump=1.5, far=(0.2, 0.2, 0.2)); page = mixed('page', dust, 1.8, tint=(1.1, 1.19, 1.34), patch=1.4, bump=1.5)
    r = random.Random(4); pits = [(r.uniform(-24, 24), r.uniform(-34, -3.4), r.uniform(.5, 3.0)) for _ in range(46)] + [(r.uniform(-9, 9), r.uniform(3.4, 8), r.uniform(.4, 1.1)) for _ in range(9)]; pits = [q for q in pits if abs(q[0]) > 3.4 + q[2] or abs(q[1]) > 2.3 + q[2]]
    def craters(x, z):
        h = 0
        for cx, cz, size in pits:
            d = math.hypot(x - cx, z - cz) / size
            if d < 1.6: h += size * (.16 * math.exp(-((d - 1) / .22) ** 2) - (.24 * (1 - d * d) if d < 1 else 0))
        return h
    p.land(soil, rise=0.9, seed=3, far=1.2, shape=craters); p.book(page, (.1, .1, .14))
    rocks = ['moon_rock_01', 'moon_rock_02', 'moon_rock_03', 'moon_rock_05', 'moon_rock_07']; clear = feet((-0.2, 0.52, 0.6), (0.48, 0.46, 0.7), (-0.66, 0.76, 0.4))
    p.strew(rocks, 30, -20, 20, -26, -2.8, (0.2, 1.3), sink=0.08, alive_=False); p.strew(rocks, 26, -9, 9, 2.6, 8, (0.06, 0.3), sink=0.03, alive_=False); p.strew(rocks, 9, -2.9, 2.9, -1.65, 1.65, (0.06, 0.2), sink=0.02, clear=clear, alive_=False)
    planet(p, (13, 15.5, -52), 5.2)

def planet(p, where, r):
    """The Earth over the Moon: the photograph taken on the way there in 1972, by the crew of Apollo 17."""
    from kit import S, os
    path = f'{S}/earth/earth.jpg'
    if not os.path.exists(path): os.makedirs(os.path.dirname(path), exist_ok=True); subprocess.run(['curl', '-sfL', '-A', 'studio-build/1.0', '-o', path, 'https://upload.wikimedia.org/wikipedia/commons/9/97/The_Earth_seen_from_Apollo_17.jpg'], check=True)
    x, y, z = where; n = 96; v = [(0, 0, 0)] + [(r * math.cos(k / n * 2 * math.pi), 0, r * math.sin(k / n * 2 * math.pi)) for k in range(n)]; me = bpy.data.meshes.new('earth'); me.from_pydata(v, [], [(0, k + 1, (k + 1) % n + 1) for k in range(n)]); uv = me.uv_layers.new(); f = 0.478
    for loop in me.loops: a = me.vertices[loop.vertex_index].co; uv.data[loop.index].uv = (0.5 + a.x / r * f, 0.5 + a.z / r * f)
    m = bpy.data.materials.new('earth'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(path); e = t.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 1.5; out = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(q.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], out.inputs[0]); me.materials.append(m)
    o = bpy.data.objects.new('earth', me); o.location = at(x, y, z); d = at(0, 2.1, 12.2) - o.location; o.rotation_euler = d.to_track_quat('-Y', 'Z').to_euler(); bpy.context.scene.collection.objects.link(o); return o

def real_sky(look, strength=1.0, tint=(1, 1, 1), tilt=0.0):
    """The Milky Way, photographed over a desert, and turned until there is nothing but sky. `look` is which part of it is behind the book."""
    from kit import fetched
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; co = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(fetched('hdri', 'aarfontein_night', '8k')); e.interpolation = 'Cubic'; mp.inputs['Rotation'].default_value = (math.radians(tilt), 0, -(look - .5) * 2 * math.pi - math.pi / 2)
    # Above the air there is no glow between the stars.
    less = t.nodes.new('ShaderNodeVectorMath'); less.operation = 'SUBTRACT'; less.inputs[1].default_value = (.2, .197, .195); more = t.nodes.new('ShaderNodeVectorMath'); more.operation = 'MAXIMUM'; more.inputs[1].default_value = (0, 0, 0); x = t.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tuple(strength * c for c in tint)
    for a, b in ((co.outputs['Generated'], mp.inputs[0]), (mp.outputs[0], e.inputs[0]), (e.outputs[0], less.inputs[0]), (less.outputs[0], more.inputs[0]), (more.outputs[0], x.inputs[0]), (x.outputs[0], t.nodes['Background'].inputs[0])): t.links.new(a, b)

def drifting(p, look, tilt, strength, tint, ev, colour):
    """There is no ground here. The pages themselves are a window on the sky."""
    real_sky(look, strength, tint, tilt); light(p, 3.4, colour, (-6.4, 5.0, 5.2), ev); p.night = 0.8; p.height = lambda x, z: 0; glassy = paint('window', (.006, .008, .02), 0.06); glassy.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 1.0; p.book(glassy, (.06, .07, .18))

@place('space-3')
def blue_planet(p): drifting(p, 0.64, 42, 1.3, (.7, .9, 1.4), 1.0, (1, .96, .9))

@place('space-5')
def goodnight_stars(p): drifting(p, 0.54, 33, 1.5, (1.25, .9, 1.2), 1.0, (1, .92, .86))
