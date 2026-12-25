"""The launch site, for the first page of the space book. Everything is as large as it really is, in metres: the camera stands at the
origin, a little under a metre above the ground, and looks along +y. The rocket is 420 metres away, on the other side of a lagoon."""
import math, sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: F403

EYE = 0.95
PAD = Vector((23, 385, 0))
TALL = 98.0
#: Where the rain is still standing. The largest one lies just where it mirrors the rocket.
POOLS = ((.34, 5.0, .95, 1.7), (2.6, 6.6, 1.3, 1.1), (-3.4, 7.4, 1.6, 1.0), (4.6, 4.0, .9, .6), (-2.7, 3.6, .7, .4))
SUN = math.radians(52)  # How far to the right of the view the sun is.


def lattice(name, at, height, foot, top, bays, mat, thick=0.22, dish=True):
    """A lattice mast: four legs, and crossed braces that get smaller on the way up."""
    bars = []
    def corner(i, t):
        w = foot + (top - foot) * t ** 0.8
        return Vector((w * (1 if i in (0, 3) else -1), w * (1 if i < 2 else -1), height * t))
    levels = [1 - (1 - k / bays) ** 1.18 for k in range(bays + 1)]
    for a, b in zip(levels, levels[1:]):
        for i in range(4):
            j = (i + 1) % 4
            bars += [(corner(i, a), corner(i, b), thick), (corner(i, a), corner(j, b), thick * 0.5), (corner(j, a), corner(i, b), thick * 0.5), (corner(i, b), corner(j, b), thick * 0.55)]
    bars.append((Vector((0, 0, height)), Vector((0, 0, height * 1.12)), thick * 0.5))
    o = rods(name, bars, mat)
    o.location = at
    return o


def rocket(at, tall=TALL, turn=0.0):
    """After the Space Launch System by clarence365. Painted anew: orange foam, white boosters, soot and frost."""
    parts = bring('a-sls')
    root = bpy.data.objects.new('rocket', None); link(root)
    foam, white, dark, metal = foam_orange(), rocket_white(), painted('soot', (.03, .03, .032), .55), painted('nozzle', (.18, .17, .17), .35, metal=.9)
    for o in parts:
        for s in o.material_slots:
            c = colour_of(s.material)
            r, g, b = c
            s.material = foam if r > .6 and g < .5 and b < .25 else white if min(c) > .55 else metal if .2 < max(c) <= .55 else dark
        o.matrix_world = Matrix.Scale(tall / 12.71, 4) @ o.matrix_world
        keep_world_parent(o, root)
    root.location = at
    root.rotation_euler.z = turn
    return root


def complex_(at, turn):
    """The gantry and its platform, after the Saturn V launch complex by adastra, without the rocket."""
    k = 2.47
    parts = bring('a-complex')
    gone = ('BLACK_CONES', 'Default_inner', 'MAIN_BLK', 'RED_TEXT', 'UPPER_STAGES')
    steel, dull, rail, deck = weathered((.115, .11, .108), .42), weathered((.07, .07, .075), .2), painted('rail', (.62, .42, .05), .5), weathered((.2, .2, .2), .2)
    root = bpy.data.objects.new('complex', None); link(root)
    for o in list(parts):
        if any(g in o.name for g in gone):
            bpy.data.objects.remove(o); continue
        m = rail if 'YELLOW' in o.name or 'RAILING' in o.name else dull if 'CONDUITS' in o.name or 'CORE' in o.name else deck if 'DEC' in o.name else steel
        for s in o.material_slots: s.material = m
        o.matrix_world = Matrix.Scale(k, 4) @ Matrix.Translation((-11, -.1, 23.84)) @ o.matrix_world
        keep_world_parent(o, root)
    root.location = at
    root.rotation_euler.z = turn
    return root


def ground():
    plane('apron', -60, 60, -12, 15.5, wet_concrete(POOLS))
    # Joints between the slabs, and a painted line.
    joint, line = painted('joint', (.012, .012, .012), .8), worn_paint((.62, .4, .03))
    for x in range(-57, 60, 6): plane(f'jx{x}', x - .009, x + .009, -12, 15.5, joint, .002)
    for y in (1.9, 7.9, 13.2): plane(f'jy{y}', -60, 60, y - .009, y + .009, joint, .002)
    plane('line', -60, 60, 11.9, 12.05, line, .0025); plane('line2', -60, 60, 12.2, 12.35, line, .0025)
    # A crash barrier along the water.
    galvanised = weathered((.20, .20, .205), .3); bars = []
    for x in range(-58, 60, 2): bars.append((Vector((x, 15.2, 0)), Vector((x, 15.2, .62)), .11))
    for z, w in ((.36, .1), (.56, .1)): bars.append((Vector((-60, 15.1, z)), Vector((60, 15.1, z)), w))
    rods('barrier', bars, galvanised)
    plane('bank', -400, 400, 15.5, 25, scan('forrest_ground_01', 3.0, tint=(.34, .34, .28)), -.1)
    plane('lagoon', -2600, 2600, 21, 300, lagoon(), -.35)
    plane('land', -5000, 5000, 296, 7000, scan('forrest_ground_01', 14, tint=(.16, .18, .12)), .1)


def pad_hill(at):
    """The mound that the pad is on, with its flame trench."""
    m = bmesh.new()
    top, foot, h = 62, 98, 9.0
    ring = lambda w, d, z: [m.verts.new((sx * w, sy * d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo, hi = ring(foot, foot, 0), ring(top, top * .8, h)
    m.faces.new(hi)
    for i in range(4): m.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    o = mesh_of('hill', m, scan('forrest_ground_01', 9, tint=(.2, .22, .14))); o.location = at
    box('deck', (at.x, at.y, h + .3), (top * 1.9, top * 1.5, .9), weathered_concrete(5))
    box('ramp', (at.x + 6, at.y - 70, h * .5), (34, 40, h * 1.01), weathered_concrete(5))
    box('trench', (at.x + 6, at.y - 80, h * .46), (15, 44, h * .9), painted('trench', (.02, .019, .018), .9))
    return h


def dress(h, grey, pale, concrete):
    """What stands about at a launch pad: tanks, pipes on racks, stairs, lamps, a van, and rocks along the water."""
    rng = np.random.default_rng(12); x0, y0 = PAD.x, PAD.y; front = y0 - 99; warm = glowing('warm', (1, .62, .28), 90); white = painted('tank', (.62, .62, .60), .35); bars = []
    for x, r in ((-74, 8.5), (-52, 6), (86, 9.5)):
        ball(f'fuel{x}', (x0 + x, y0 - 78, r + 3), r, white)
        for a in np.linspace(0, 6.28, 9)[:-1]: bars.append((Vector((x0 + x + math.cos(a) * r * .9, y0 - 78 + math.sin(a) * r * .9, 0)), Vector((x0 + x + math.cos(a) * r * .95, y0 - 78 + math.sin(a) * r * .95, r + 3)), .5))
        bars += [(Vector((x0 + x - r, y0 - 78 - r, 0)), Vector((x0 + x + r * .2, y0 - 78 - r * 1.0, r * 2 + 4)), .35), (Vector((x0 + x - 2, y0 - 78, r * 2 + 3)), Vector((x0 + x + 2, y0 - 78, r * 2 + 3)), 1.6)]
    for z, w in ((3.4, .7), (4.4, .45), (5.2, .5)): bars.append((Vector((x0 - 92, front + 4, z)), Vector((x0 - 14, front + 6, z)), w)); bars.append((Vector((x0 + 28, front + 6, z)), Vector((x0 + 100, front + 4, z)), w))
    for x in (*range(-92, -10, 9), *range(28, 104, 9)): bars += [(Vector((x0 + x, front + 5, 0)), Vector((x0 + x, front + 5, 5.6)), .35), (Vector((x0 + x - 1.4, front + 5, 4.9)), Vector((x0 + x + 1.4, front + 5, 4.9)), .3)]
    for x in range(-58, 60, 4): bars.append((Vector((x0 + x, y0 - 46, h + .7)), Vector((x0 + x, y0 - 46, h + 2)), .12))
    for z in (h + 1.3, h + 2): bars.append((Vector((x0 - 58, y0 - 46, z)), Vector((x0 + 58, y0 - 46, z)), .14))
    rods('pipes', bars, grey)
    for x in (-88, -61, -37, -19, 31, 52, 74, 97): rods(f'post{x}', [(Vector((x0 + x, front, 0)), Vector((x0 + x, front, 7)), .22)], grey); ball(f'bulb{x}', (x0 + x, front - .3, 7), .42, warm)
    for i, (x, y, w, d, z) in enumerate(((-105, -92, 13, 8, 5), (-34, -97, 9, 6, 4), (58, -96, 16, 8, 5.5), (112, -90, 12, 9, 7), (40, -100, 5, 4, 3.4))): box(f'hut{i}', (x0 + x, y0 + y, z / 2), (w, d, z), pale if i % 2 else siding((.21, .20, .19), 1)); box(f'window{i}', (x0 + x + w * .2, y0 + y - d / 2 - .05, z * .6), (1.6, .1, .8), warm)
    # The mouth of the flame trench: thick walls, blackened, and a steel deflector inside.
    soot = painted('blackened', (.045, .042, .04), .95)
    for x in (-9.5, 21.5): box(f'cheek{x}', (x0 + x, y0 - 92, 5), (4, 20, 11), weathered_concrete(4))
    box('lintel', (x0 + 6, y0 - 83, 10.2), (35, 6, 2.4), weathered_concrete(4)); box('throat', (x0 + 6, y0 - 84, 4.4), (27, 1, 9), soot)
    stone = weathered_concrete(1.6); rocks = []
    for i in range(6):
        m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=3, radius=1); r = np.random.default_rng(i)
        for v in m.verts: v.co *= 1 + .5 * float(np.sin(v.co @ Vector(r.normal(size=3)) * 3 + i)) * .5 + r.normal() * .03
        me = bpy.data.meshes.new(f'rock{i}'); m.to_mesh(me); m.free(); me.materials.append(stone); rocks.append(bpy.data.objects.new(f'rock{i}', me))
    n = 900; strew(rocks, np.stack([rng.uniform(-420, 420, n), 294 + rng.uniform(-3, 4, n), rng.uniform(-.4, .2, n)], 1), rng.uniform(.4, 1.6, n), 2)


def exhaust(at, power, high=False):
    """Only its light: the fire itself is alive, and drawn by the app."""
    s = bpy.context.scene; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if m.name in ('xenon', 'red', 'warm'): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
    for o in list(bpy.data.objects):  # Water throws the sun about, but this has to be free of sparks.
        pass
    def lamp(p, r, w):
        l = bpy.data.lights.new('fire', 'POINT'); l.energy = w; l.color = (1, .50, .17); l.shadow_soft_size = r; o = link(bpy.data.objects.new('fire', l)); o.location = p
    if high: lamp(at + Vector((0, 0, 250)), 16, power)
    else:
        for z, w in ((24, .3), (12, .3)): lamp(at + Vector((6, -60 if z < 20 else -14, z)), 7, power * w)
        lamp(at + Vector((6, -112, 8)), 10, power * .4)


def site():
    start()
    sky('skies/belfast_8k.hdr', to_right=SUN, strength=1.0)
    ground()
    h = pad_hill(PAD)
    turn = math.radians(-24)
    complex_(PAD + Vector((0, 0, h)), turn)
    grey = weathered((.17, .17, .175), .15)
    sunlight(SUN, math.radians(6), 17, (1, .50, .20))
    for x, y, t in ((-92, 372, 150), (128, 360, 150), (60, 520, 150)): lattice(f'mast{x}', (x, y, 0), t, 7, 1.0, 17, grey, .5)
    # The assembly building far away, a water tower, sheds, and a line of trees.
    concrete, pale = siding((.30, .29, .28), 6), siding((.26, .27, .28), 1.4)
    # The hall where rockets are put together: doors as high as the sky, ribs, and lower halls beside it.
    hall, door = siding((.24, .235, .23), 9), siding((.10, .10, .105), 5)
    box('assembly', (-520, 1500, 80), (158, 130, 160), hall); box('wing', (-398, 1500, 33), (90, 110, 66), hall); box('wing2', (-640, 1500, 20), (86, 90, 40), siding((.2, .2, .2), 4))
    for k in (-1, 1):
        box(f'door{k}', (-520 + k * 38, 1433.5, 68), (27, 3, 136), door)
        for j in range(8): box(f'leaf{k}{j}', (-520 + k * 38, 1432, 10 + j * 17), (29, 2, .9), pale)
    for x in (-78, -60, -16, 16, 60, 78): box(f'rib{x}', (-520 + x, 1433, 80), (2.2, 5, 161), pale)
    for x, y, w, z in ((-236, 470, 46, 10), (-300, 520, 30, 7), (250, 500, 52, 9), (330, 560, 36, 13)): box(f'shed{x}', (x, y, z / 2), (w, 22, z), pale)
    ball('tank', (176, 440, 44), 11, pale); rods('tanklegs', [(Vector((176 + a, 440 + b, 0)), Vector((176 + a * .5, 440 + b * .5, 36)), .8) for a in (-7, 7) for b in (-7, 7)], grey)
    lights = []
    for x, y, z in ((-34, 372, 26), (92, 368, 26), (-60, 455, 30), (118, 450, 30)):
        rods(f'pole{x}{y}', [(Vector((x, y, 0)), Vector((x, y, z)), .5)], grey)
        lamp = box(f'lamp{x}{y}', (x, y - .5, z), (5, .6, 2.2), glowing('xenon', (1, .93, .8), 160))
        lights.append(lamp)
        s = bpy.data.lights.new(f's{x}{y}', 'SPOT'); s.energy = 5.5e6; s.color = (1, .9, .74); s.spot_size = math.radians(70); s.shadow_soft_size = 1.5
        so = bpy.data.objects.new(f's{x}{y}', s); link(so); so.location = (x, y - 1, z); so.rotation_euler = (PAD + Vector((0, 0, 55)) - so.location).to_track_quat('-Z', 'Y').to_euler()
    reds = glowing('red', (1, .05, .02), 220)
    for x, y, t in ((-92, 372, 168), (128, 360, 168), (60, 520, 168)): ball(f'red{x}', (x, y, t), .9, reds)
    dress(h, grey, pale, concrete)
    trees('trees', y0=700, y1=1300, x=1500, many=900)
    reeds('reeds', y0=15.9, y1=27, many=5200)
    return h


def stand_ins(h):
    r = rocket(PAD + Vector((0, 0, h + 16.6)), turn=math.radians(-24 + 90))
    suit = bring('a-suit')
    root = bpy.data.objects.new('suit', None); link(root)
    for o in suit: keep_world_parent(o, root)
    root.location = (-1.02, 4.5, .91 * .98); root.rotation_euler.z = math.radians(14); root.scale = (.98,) * 3
    bot = bring('a-wheelbot'); b = bpy.data.objects.new('bot', None); link(b)
    for o in bot: keep_world_parent(o, b)
    b.location = (1.32, 4.75, 0); b.scale = (.6,) * 3; b.rotation_euler.z = math.radians(-22)
    return r


PLATE = dict(left=-54, right=54, bottom=-35, top=27)


def all_round(at, wide, high, left=-180, right=180, bottom=-90, top=90):
    s = bpy.context.scene; c = bpy.data.objects.new('round', bpy.data.cameras.new('round')); link(c); s.camera = c; c.location = at; c.rotation_euler = (math.pi / 2, 0, 0); d = c.data; d.type = 'PANO'; d.clip_start, d.clip_end = .05, 9000
    own = d if hasattr(d, 'latitude_min') else d.cycles
    d.panorama_type = 'EQUIRECTANGULAR'
    own.latitude_min, own.latitude_max, own.longitude_min, own.longitude_max = (math.radians(q) for q in (bottom, top, left, right))
    s.render.resolution_x, s.render.resolution_y = wide, high


if __name__ == '__main__':
    out, width, height, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--pool', '--near', '--fire', '--high', '--around', '--around-fire', '--around-high')), 'look')
    h = site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins(h)
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)  # left,right,bottom,top in degrees
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=height, across=(l, r))
        else: view((0, 0, EYE), top=21.5, bottom=-17.3, width=width, height=height)
    if what in ('plate', 'pool', 'near', 'fire', 'high'): all_round((0, 0, EYE), width, height, **PLATE)
    if what.startswith('around'): all_round((0, 4.6, 1.15), width, height)
    if what == 'near':
        s.render.film_transparent = True
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and not (o.name.startswith(('apron', 'barrier', 'line', 'j')) or (o.name.startswith('copy') and o.location.y < 40)): o.hide_render = True
    if what == 'pool':  # White where water stands, and black everywhere else.
        exhaust(PAD, 0); black = painted('black', (0, 0, 0), 1); t = bpy.data.materials['wet'].node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(t.nodes['pool'].outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); s.cycles.max_bounces = 0; s.cycles.use_denoising = False
        for m in bpy.data.materials:
            if m.name not in ('wet', 'black') and m.node_tree and 'Material Output' in m.node_tree.nodes: q = m.node_tree.nodes.new('ShaderNodeEmission'); q.inputs[0].default_value = (0, 0, 0, 1); m.node_tree.links.new(q.outputs[0], m.node_tree.nodes['Material Output'].inputs[0])
    if what in ('fire', 'around-fire'): exhaust(PAD, 6e8)
    if what in ('high', 'around-high'): exhaust(PAD, 6e8, True)
    shoot(out, samples)
