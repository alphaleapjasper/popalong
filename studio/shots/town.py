"""An old town on a morning after rain, for the bus book: a cobbled street between houses that really stand in Troyes, York, Cork, Conwy, Dijon, Mons, Nivelles
and Brussels. Metres; the camera stands on the pavement at the origin and looks along +y. The street has directions of its own: `s` runs along it, away
from us, and `p` across it, towards the other side. src/film/town.ts has the same numbers.
python3 studio/shots/town.py <out> <width> <height> <samples> [--plate|--pool|--around] [--crop=left,right,bottom,top]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
from kit import *  # noqa: F403

EYE = 1.25
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
#: How far to the right the street runs away from us.
BEND = math.radians(26)
#: Across the street: our kerb, the other kerb, and the houses on the other side and on ours.
KERB, OTHER, FACES, OURS = 3.0, 10.4, 13.0, -1.7
SUN, HIGH = math.radians(131), math.radians(41)
#: Where the rain is still standing: along, across, how long and how wide.
POOLS = ((3.2, 4.6, 2.6, .9), (7.4, 3.5, 1.7, .42), (9.6, 7.0, 2.6, .8), (15.5, 5.0, 2.4, .9), (5.0, 9.4, 1.9, .5), (1.6, 1.5, .75, .40), (24, 7.5, 4, 1.0))


def wet_stones(name, first, size, second, size2, pools=(), much=1.0, deep=.20, wetter=0.0):
    """Paving after rain. It shines, it is darker than it was, and in every dip there is still some water."""
    n = Nodes(name); p, q = pictures(n, first, size), pictures(n, second, size2); at = n.place(); worn = n.noise(at, .35, 7, .6, (.45, .68)); c = n.mix(worn, p['Diffuse'], q['Diffuse']); low = n.maths('ADD', n.noise(at, .42, 5, .5), n.maths('MULTIPLY', p['Displacement'], .16 * much))
    for x, y, w, d in pools:
        m = n.new('Mapping'); m.vector_type = 'TEXTURE'; m.inputs['Location'].default_value = (x, y, 0); m.inputs['Scale'].default_value = (w, d, 1); t = n.new('TexCoord'); n.link(t.outputs['Object'], m.inputs[0]); r = n.new('VectorMath'); r.operation = 'LENGTH'; n.link(m.outputs[0], r.inputs[0]); low = n.maths('SUBTRACT', low, n.ramp(r.outputs['Value'], 1.3, .1, 0, deep))
    if wetter: low = n.maths('SUBTRACT', low, wetter)
    pool, damp = n.ramp(low, .455, .425), n.ramp(low, .66, .47); pool.node.name = 'pool'; dark = n.mix(damp, c, n.mix(.52, c, (.012, .012, .014))); n.link(n.ramp(pool, 0, 1, 1.0, .0), p['strength'])
    return n.set(colour=n.mix(pool, dark, (.012, .012, .013)), rough=n.ramp(n.maths('ADD', pool, n.maths('MULTIPLY', damp, .5)), 0, 1.4, .62, .02), normal=p['normal'], spec=.5)


def ground():
    road = wet_stones('wet', 'cobblestone_floor_04', 2.2, 'cobblestone_floor_08', 2.6, POOLS); walk = wet_stones('wet-walk', 'pavement_02', 1.7, 'cobblestone_floor_08', 2.0, POOLS, .6)
    plane('road', -60, 170, KERB, OTHER, road, 0); plane('ours', -60, 170, -30, KERB - .16, walk, .012); plane('theirs', -60, 170, OTHER + .16, 40, walk, .012); plane('earth', -400, 600, -400, 400, painted('earth', (.09, .085, .07), .95), -.05)
    # Kerbstones, a gutter of flat ones, and two lines worn by a hundred years of wheels.
    stone = Nodes('kerb'); at = stone.place(); stone = stone.set(colour=stone.mix(stone.noise(at, 3, 8, .65, (.35, .7)), (.20, .19, .175), (.33, .31, .285)), rough=stone.ramp(stone.noise(at, 1.1, 5), .35, .65, .22, .6), normal=stone.bump(stone.noise(at, 24, 8, .7), .25, .01)); r = np.random.default_rng(3)
    for y in (KERB - .08, OTHER + .08):
        m = bmesh.new(); x = -40.0
        while x < 120: w = r.uniform(.75, 1.15); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((x + w / 2, y + r.normal() * .004, .004 + r.uniform(-.004, .004))) @ Matrix.Rotation(r.normal() * .004, 4, 'Z') @ Matrix.Diagonal((w - .012, .16, .07, 1))); x += w
        o = mesh_of('kerb', m, stone); b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = .012, 2; o.data.shade_smooth()
    # Where the bus stops.
    line = worn_paint((.62, .50, .08)); [plane('line', *q, line, .004) for q in ((4.9, 13.6, KERB + .42, KERB + .50),)]


def house(name):
    """One whole house, with its middle at 0, its face towards -y at y = 0, and how wide it is."""
    parts = bring(name); bpy.context.view_layer.update(); v = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in parts]); lo, hi = v.min(0), v.max(0); root = link(bpy.data.objects.new(name, None))
    for o in parts: o.matrix_world = Matrix.Translation((-(lo[0] + hi[0]) / 2, -lo[1], -lo[2])) @ o.matrix_world; keep_world_parent(o, root)
    return root, hi[0] - lo[0], hi[2] - lo[2]


def again(root, *at, turn=0.0, k=1.0):
    r = link(bpy.data.objects.new('again', None))
    for o in root.children: c = link(o.copy()); c.parent = r; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    r.location = at; r.rotation_euler.z = turn; r.scale = (k,) * 3; return r


def row(names, s, face, way, gaps=()):
    """Houses side by side from `s` on. `way` is 1 on the other side of the street, and -1 on ours."""
    for i, n in enumerate(names):
        if n is None: s += 7.5; continue
        if n not in row.known: row.known[n] = house(n)
        root, wide, _ = row.known[n]; back = .0 if i % 3 else .12; again(root, s + wide / 2, face + back * way, 0, turn=0 if way > 0 else math.pi); s += wide + .02
    return s


row.known = {}


def models(name, tall=None):
    """A scan from Poly Haven, as one thing that can be put down many times."""
    parts = bring(name); bpy.context.view_layer.update(); v = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in parts]); lo, hi = v.min(0), v.max(0); root = link(bpy.data.objects.new(name, None)); k = 1 if tall is None else tall / (hi[2] - lo[2])
    for o in parts: o.matrix_world = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ o.matrix_world; keep_world_parent(o, root)
    return root


def far_away(root): root.location = (0, 0, -300)


def bus_stop():
    """A pole, a sign and a timetable. All the words on it are ours."""
    from PIL import Image, ImageDraw, ImageFont
    k = 3; i = Image.new('RGB', (300 * k, 360 * k), (238, 236, 228)); d = ImageDraw.Draw(i); c = lambda *p: [q * k for q in p]; font = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', z * k)
    # A bus from the front: its two rows of windows, its lamps and its wheels.
    red, blue, white, dark = (190, 30, 28), (30, 74, 128), (246, 244, 236), (30, 30, 34); d.rectangle(c(0, 0, 300, 360), outline=red, width=10 * k); d.rounded_rectangle(c(74, 34, 226, 214), 22 * k, fill=blue)
    d.rounded_rectangle(c(102, 52, 198, 184), 14 * k, fill=white); [d.rounded_rectangle(c(112, y, 188, y + h), 5 * k, fill=blue) for y, h in ((64, 30), (108, 36))]; [d.ellipse(c(x - 7, 158, x + 7, 172), fill=blue) for x in (120, 180)]; [d.rounded_rectangle(c(x, 180, x + 18, 200), 4 * k, fill=white) for x in (108, 174)]
    d.text((150 * k, 256 * k), 'BUS STOP', font=font(42), fill=dark, anchor='mm'); d.rounded_rectangle(c(58, 298, 118, 336), 8 * k, fill=red); d.text((88 * k, 317 * k), '5', font=font(28), fill=white, anchor='mm'); d.text((192 * k, 317 * k), 'beep beep!', font=font(17), fill=(60, 60, 64), anchor='mm')
    f = Path(bpy.app.tempdir) / 'stop.png'; i.resize((600, 720), Image.LANCZOS).save(f); n = Nodes('sign'); t = n.new('TexImage'); t.image = bpy.data.images.load(str(f)); t.image.pack(); enamel = n.set(colour=t.outputs[0], rough=.22, coat=.4)
    s, p = STOP; steel = weathered((.16, .16, .165), .12); rods('pole', [(Vector((s, p, 0)), Vector((s, p, 2.72)), .055)], steel); bpy.data.objects['pole'].data.materials[0] = painted('pole-paint', (.55, .05, .04), .3)
    # Turned towards us, so that it can be read.
    turn = math.radians(-24); m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); w, h = .25, .30; ax = Vector((math.cos(turn), math.sin(turn), 0)); out = Vector((ax.y, -ax.x, 0)); mid = Vector((s, p, 2.42)) + ax * .30
    for side in (1, -1):
        vs = [m.verts.new(mid + ax * (x * w * side) + Vector((0, 0, y * h)) + out * side * .014) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f_ = m.faces.new(vs)
        for q, uv in zip(f_.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): q[l].uv = uv
    mesh_of('plate', m, enamel); o = box('rim', tuple(mid), (w * 2 + .03, .024, h * 2 + .03), steel); o.rotation_euler.z = turn


#: Where the bus stop is.
STOP = (12.4, 2.62)


def furniture():
    lamp = models('lamp-victorian', 4.6); far_away(lamp)
    for s, p in ((21, 2.45), (36, 2.45), (54, 2.45), (4.0, 11.0), (18, 11.0), (32, 11.0), (47, 11.0), (64, 11.0)): again(lamp, s, p, 0, turn=0 if p > 5 else math.pi)
    tree = models('tree_small_02', 5.4); far_away(tree); other = models('jacaranda_tree', 7.0); far_away(other)
    for s, p, k, t, kind in ((11.2, 11.7, .92, .4, tree), (25, 11.7, 1.05, 2.0, tree), (40, 11.7, 1.1, 3.4, tree), (29, 1.0, .9, 1.0, tree), (-8, -10, 1.2, .4, other), (6, -13, 1.1, 2.6, other), (17, -11, 1.0, 4, other)): again(kind, s, p, 0, turn=t, k=k)
    bench = models('painted_wooden_bench', .92); far_away(bench); [again(bench, s, p, 0, turn=t) for s, p, t in ((14.6, 12.4, 0), (22.0, 12.4, 0))]
    pot = models('planter_box_01', .5); far_away(pot); [again(pot, s, p, 0, turn=t) for s, p, t in ((7.6, 12.45, 0), (17.6, 12.45, 0), (28.2, 12.45, .1), (21.4, .1, 0))]
    barrel = models('wine_barrel_01', .9); far_away(barrel); [again(barrel, s, p, 0, turn=t) for s, p, t in ((26.6, 12.3, .6), (27.2, 12.5, 2))]
    # Leaves that the rain has brought down, stuck to the stones.
    rng = np.random.default_rng(6); leaves = []
    for i, c in enumerate(((.30, .17, .03), (.22, .10, .02), (.16, .17, .03), (.34, .22, .05))):
        m = bmesh.new(); vs = [m.verts.new((math.cos(a) * .034 * (1.35 if j % 2 == 0 else .8), math.sin(a) * .022 * (1.35 if j % 2 == 0 else .8), .003 * math.sin(a * 2))) for j, a in enumerate(np.linspace(0, 6.283, 10, endpoint=False))]; m.faces.new(vs); me = bpy.data.meshes.new(f'leaf{i}'); m.to_mesh(me); m.free(); me.materials.append(painted(f'leaf{i}', c, .35)); leaves.append(bpy.data.objects.new(f'leaf{i}', me))
    n = 520; s = rng.uniform(-6, 34, n); p = np.where(rng.random(n) < .55, KERB + rng.exponential(.35, n) * rng.choice([-1, 1], n), rng.uniform(-3, 12.6, n)); strew(leaves, np.stack([s, p, np.full(n, .018)], 1), rng.uniform(.7, 1.5, n), 4)
    bus_stop()


def stand_ins():
    """The bus at its stop, only to see how much room it takes."""
    parts = bring('bus-regent'); r = link(bpy.data.objects.new('bus', None))
    for o in parts: keep_world_parent(o, r)
    r.rotation_euler.z = math.pi / 2 - BEND + math.pi / 2; d = Vector((math.sin(BEND), math.cos(BEND), 0)); q = Vector((-math.cos(BEND), math.sin(BEND), 0)); r.location = d * 10.2 + q * (KERB + 1.72)


def site():
    start(); ground()
    end = row(['h-conwy', 'h-troyes4', 'h-cork', 'h-troyes3', 'h-brussels', 'h-dijon1', 'h-troyes6', 'h-york', 'h-nivelles9', 'h-troyes3', 'h-nivelles8', 'h-angers2', 'h-troyes4', 'h-brussels', 'h-dijon1'], -17.5, FACES, 1); print('ends at', round(end, 1))
    row(['h-troyes8', 'h-nivelles2', 'h-york', None, 'h-dijon1', 'h-troyes6', 'h-nivelles9', 'h-mons2'], 19.4, OURS, -1); row(['h-nivelles9', 'h-troyes3', 'h-brussels', 'h-nivelles2', 'h-mons2'], -34, -21, -1); church = house('church-fagnolle')[0]; church.location = (128, 6.5, 0); church.rotation_euler.z = math.radians(-90); church.scale = (1.35,) * 3
    for root, _, _ in row.known.values(): far_away(root)
    furniture(); turn = bpy.data.objects.new('street', None); link(turn); bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.parent is None and o is not turn: o.parent = turn
    turn.rotation_euler.z = math.pi / 2 - BEND
    sky(SKY, to_right=SUN, strength=1.25); sunlight(SUN, HIGH, 9.0, (1, .92, .80), wide=.6)


SKY = 'golden_gate_hills/golden_gate_hills_8k.exr'


if __name__ == '__main__':
    out, width, height, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--pool', '--around')), 'look'); site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=height, across=(l, r))
        else: view((0, 0, EYE), top=22, bottom=-16, width=width, height=height)
    if what in ('plate', 'pool'): L.all_round((0, 0, EYE), width, height, **PLATE)
    only = next((a[7:] for a in sys.argv if a.startswith('--only=')), None)
    if only:  # A part of the plate again: call it patch.exr, and print.py puts it into the plate.
        l, r, b, t = (float(q) for q in only.split(',')); q = s.render; w, h = PLATE['right'] - PLATE['left'], PLATE['top'] - PLATE['bottom']; q.use_border, q.use_crop_to_border = True, False
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = (l - PLATE['left']) / w, (r - PLATE['left']) / w, (b - PLATE['bottom']) / h, (t - PLATE['bottom']) / h
    if what == 'around': L.all_round((.2, 10.5, 1.5), width, height)
    if what == 'pool':  # White where water stands, and black everywhere else.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
            if 'pool' in t.nodes: t.links.new(t.nodes['pool'].outputs[0], e.inputs[0])
            else: e.inputs[0].default_value = (0, 0, 0, 1)
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    shoot(out, samples)
