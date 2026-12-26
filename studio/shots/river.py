"""The river, for the second page of the bus book: a quay in the sun, a viaduct of sandstone over the water, and the old town on both banks.
Metres; the camera stands on the quay at the origin and looks along +y. src/film/river.ts has the same numbers.
python3 studio/shots/river.py <out> <width> <height> <samples> [--plate|--pool|--around] [--crop=left,right,bottom,top]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
import town as T  # noqa: E402
from kit import *  # noqa: F403

EYE = 1.65
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
#: Where the quay ends, how high the water stands, and the bridge: how far away its near side is, how far it turns, how high the rails are, and how wide it is.
EDGE, WATER = 7.6, -.95
FAR, SLANT, RAILS, DEEP = 38.6, math.radians(5), 9.6, 4.6
SUN, HIGH = math.radians(-113), math.radians(35)


def river(y):
    """Where the middle of the river is, and half its width: a wide basin in front of the quay, and a narrow river that comes from the hills."""
    return 3 + 9 * np.sin((y - 40) / 62) * np.clip((y - 40) / 40, 0, 1), 9.5 + 60 / (1 + np.exp((y - 25) / 4.2)) - 3 * np.clip((y - 60) / 60, 0, 1)


def height(x, y):
    c, w = river(y); d = np.abs(x - c) - w; land = np.clip(d / 3.2, 0, 1); land = land * land * (3 - 2 * land); hills = 26 * np.exp(-((y - 300) / 130) ** 2) * (.55 + .45 * np.sin(x / 90 + 1.3)) + 9 * np.clip((np.abs(x) - 40) / 80, 0, 1) * np.clip((y - 50) / 60, 0, 1); rough = .35 * np.sin(x * .13 + y * .07) + .22 * np.sin(x * .31 - y * .19) + .1 * np.sin(x * .9 + y * .7)
    far = np.clip(d / 85, 0, 1); return WATER - 1.2 + (2.35 + rough) * land + hills * far * far * (3 - 2 * far) + .5 * np.clip(d / 14, 0, 1)


def land():
    xs, ys = np.concatenate([np.linspace(-420, -70, 60), np.linspace(-69, 69, 277), np.linspace(70, 420, 60)]), np.concatenate([np.linspace(17, 90, 180), np.linspace(91, 700, 130)]); X, Y = np.meshgrid(xs, ys); h = height(X, Y); v = np.stack([X.ravel(), Y.ravel(), h.ravel()], 1).astype(np.float32); i = np.arange(len(xs) * len(ys)).reshape(len(ys), len(xs)); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    n = Nodes('meadow'); a, b, e = pictures(n, 'leafy_grass', 3.4), pictures(n, 'grass_path_2', 4.2), pictures(n, 'brown_mud_leaves_01', 2.6); at = n.place(); c = n.mix(n.noise(at, .10, 7, .6, (.38, .62)), a['Diffuse'], b['Diffuse']); tone = n.new('Mix'); tone.data_type = 'RGBA'; tone.blend_type = 'MULTIPLY'; tone.inputs[0].default_value = 1; n.link(c, tone.inputs[6]); tone.inputs[7].default_value = (.70, .92, .42, 1); z = n.new('NewGeometry'); s = n.new('SeparateXYZ'); n.link(z.outputs['Position'], s.inputs[0]); mud = n.ramp(s.outputs[2], WATER + .10, WATER + .55, 1, 0); m = n.set(colour=n.mix(mud, tone.outputs[2], e['Diffuse']), rough=.95, normal=a['normal'], spec=.2)
    me = bpy.data.meshes.new('land'); me.from_pydata(v.tolist(), [], f.tolist()); me.materials.append(m); me.shade_smooth(); link(bpy.data.objects.new('land', me))


def water():
    n = Nodes('river'); at = n.place((1, .75, 1)); fine = n.maths('ADD', n.noise(at, 1.6, 6, .55), n.maths('MULTIPLY', n.noise(at, .22, 4, .5), 1.2)); calm = n.noise(n.place((.05, .12, 1)), 1.0, 4, .5, (.36, .66)); m = n.set(colour=(.012, .030, .027), rough=n.ramp(calm, 0, 1, .02, .075), normal=n.bump(fine, .10, .05), spec=.55); plane('water', -500, 500, EDGE - .1, 700, m, WATER)


def stone(name, tint, size=2.4):
    """Blocks of sandstone, laid the way they were laid: by the direction a wall looks in. A hundred and fifty years of rain have run down them."""
    n = Nodes(name); out = {}
    for part, space in (('Diffuse', 'sRGB'), ('Rough', 'Non-Color'), ('Displacement', 'Non-Color')): i = n.new('TexImage'); i.image = bpy.data.images.load(str(next(FOUND.glob(f'sandstone_blocks_05/{part}.*'))), check_existing=True); i.image.colorspace_settings.name = space; i.projection, i.projection_blend = 'BOX', .12; n.link(n.place(1 / size), i.inputs[0]); out[part] = i.outputs[0]
    at = n.place(); streak = n.noise(n.place((1.6, 1.6, .10)), 1.0, 7, .62, (.46, .72)); patch = n.noise(at, .22, 6, .6, (.35, .68)); g = n.new('NewGeometry'); s = n.new('SeparateXYZ'); n.link(g.outputs['Position'], s.inputs[0]); low = n.ramp(s.outputs[2], WATER + .1, WATER + 1.7, 1, 0); t = n.new('Mix'); t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'; t.inputs[0].default_value = 1; n.link(out['Diffuse'], t.inputs[6]); t.inputs[7].default_value = (*tint, 1)
    c = n.mix(n.maths('MULTIPLY', patch, .30), t.outputs[2], (.36, .27, .17)); c = n.mix(n.maths('MULTIPLY', streak, .50), c, (.075, .066, .055)); c = n.mix(n.maths('MULTIPLY', low, .75), c, (.045, .058, .030)); return n.set(colour=c, rough=.92, normal=n.bump(n.maths('ADD', out['Displacement'], n.maths('MULTIPLY', n.noise(at, 9, 8, .7), .10)), .8, .05), spec=.25)


def bridge():
    """Round arches on tall piers. One part between two piers is made with care, and stands there many times."""
    bay, pier, spring, rise = 12.4, 2.5, 2.9, 4.95; wall, trim = stone('viaduct', (1.05, .92, .74)), stone('trim', (1.18, 1.05, .86), 1.5); top = RAILS - .52; r = (bay - pier) / 2; bottom = WATER - 3; m = bmesh.new(); n = 26
    arch = [(pier / 2 + r - math.cos(a) * r, spring + math.sin(a) * rise) for a in np.linspace(0, math.pi, n + 1)]
    def quad(*p): m.faces.new([m.verts.new(q) for q in p])
    for y, flip in ((0, 1), (DEEP, -1)):
        def face(*p): p = [(x, y, z) for x, z in p]; quad(*(p if flip > 0 else p[::-1]))
        for x0, x1 in ((0, pier / 2), (bay - pier / 2, bay)): face((x0, bottom), (x1, bottom), (x1, spring), (x0, spring)); face((x0, spring), (x1, spring), (x1, top), (x0, top))
        for (xa, za), (xb, zb) in zip(arch, arch[1:]): face((xa, za), (xb, zb), (xb, top), (xa, top))
    for (xa, za), (xb, zb) in zip([(pier / 2, bottom), *arch], [*arch, (bay - pier / 2, bottom)]): quad((xa, 0, za), (xa, DEEP, za), (xb, DEEP, zb), (xb, 0, zb))
    parts = [mesh_of('bay', m, wall)]; m = bmesh.new()
    for i, (a, b) in enumerate(zip(np.linspace(0, math.pi, 26), np.linspace(0, math.pi, 26)[1:])):  # Stones round the arch, one by one.
        a, b = a + .004, b - .004; deep = .62 + (.06 if i % 2 else 0) + (.18 if i == 12 else 0); c = lambda t, k: (pier / 2 + r - math.cos(t) * (r + k), spring + math.sin(t) * (rise + k)); p = [c(a, 0), c(b, 0), c(b, deep), c(a, deep)]
        for y0, y1 in ((-.07, .10), (DEEP - .10, DEEP + .07)): f = [m.verts.new((x, y0, z)) for x, z in p]; g = [m.verts.new((x, y1, z)) for x, z in p]; m.faces.new(f); m.faces.new(g[::-1]); [m.faces.new((f[k], f[(k + 1) % 4], g[(k + 1) % 4], g[k])) for k in range(4)]
    parts.append(mesh_of('ring', m, trim))
    def block(x0, x1, y0, y1, z0, z1, mat, bevel=.03): o = box('block', ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat); b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = bevel, 2; parts.append(o)
    for x0, x1 in ((0, pier / 2 + .14), (bay - pier / 2 - .14, bay)): block(x0, x1, -.16, DEEP + .16, spring - .34, spring, trim); block(x0 - (0 if x0 else 0), x1, -.10, DEEP + .10, spring - .56, spring - .36, trim, .02); block(x0, x1, -.42, DEEP + .42, bottom, WATER + .55, trim, .05)
    block(0, bay, -.22, DEEP + .22, top, top + .20, trim); block(0, bay, -.10, DEEP + .10, top - .30, top - .06, trim, .02); block(0, bay, -.14, .26, top + .20, top + .44, wall, .02); block(0, bay, DEEP - .26, DEEP + .14, top + .20, top + .44, wall, .02); block(0, bay, .26, DEEP - .26, top + .18, top + .34, scan('gravelly_sand', 1.4, tint=(.62, .56, .5)), .01)
    iron = painted('railing', (.035, .045, .040), .5, .3); bars = []
    for y in (.06, DEEP - .06):
        for x in np.arange(0, bay, bay / 8): bars.append((Vector((x, y, top + .42)), Vector((x, y, top + 1.42)), .045))
        for z, w in ((top + 1.42, .05), (top + .95, .03)): bars.append((Vector((0, y, z)), Vector((bay, y, z)), w))
    rods('fence', bars, iron); parts.append(bpy.data.objects['fence']); rail = painted('rail', (.30, .22, .17), .3, .9); parts += [box('rail', (bay / 2, DEEP / 2 + s * .7525, RAILS - .06), (bay, .07, .12), rail) for s in (-1, 1)]; wood = scan('weathered_planks', .8, tint=(.42, .34, .27)); parts += [box('sleeper', (x, DEEP / 2, RAILS - .16), (.25, 2.6, .12), wood) for x in np.arange(.31, bay, .62)]
    root = link(bpy.data.objects.new('viaduct', None)); bpy.context.view_layer.update()
    for o in parts: keep_world_parent(o, root)
    root.location = (0, 0, -400)
    for i in range(-13, 14): x = (i - .5) * bay + 3.0; T.again(root, x * math.cos(SLANT), FAR + x * math.sin(SLANT), 0, turn=SLANT)


def quay():
    n = Nodes('quay'); p, q = pictures(n, 'cobblestone_floor_04', 2.2), pictures(n, 'cobblestone_floor_08', 2.6); at = n.place(); walk = n.set(colour=n.mix(n.noise(at, .35, 7, .6, (.42, .66)), p['Diffuse'], q['Diffuse']), rough=.8, normal=p['normal'], spec=.35); plane('quay', -90, 90, -40, EDGE - .52, walk, 0); granite = Nodes('granite'); at = granite.place(); granite = granite.set(colour=granite.mix(granite.noise(at, 2.4, 8, .65, (.35, .7)), (.27, .25, .22), (.44, .41, .36)), rough=granite.ramp(granite.noise(at, 1.1, 5), .35, .65, .45, .8), normal=granite.bump(granite.noise(at, 24, 8, .7), .3, .01)); r = np.random.default_rng(4); m = bmesh.new(); x = -80.0
    while x < 80: w = r.uniform(1.1, 1.7); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((x + w / 2, EDGE - .26 + r.normal() * .005, -.17 + r.uniform(-.006, .006))) @ Matrix.Diagonal((w - .014, .52, .40, 1))); x += w
    o = mesh_of('edge', m, granite); b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = .022, 2; o.data.shade_smooth(); box('wall', (0, EDGE - .35, -2.2), (180, .5, 4.0), stone('quaywall', (.9, .82, .7), 2.0)); iron = painted('iron', (.030, .034, .036), .45, .4)
    for x in (-13.5, -8.6, 9.4, 14.2, 20, -19): m = bmesh.new(); line = [(.17, 0), (.17, .05), (.11, .09), (.095, .34), (.15, .42), (.16, .50), (.11, .56), (0, .575)]; rows = [[m.verts.new((math.cos(a) * q, math.sin(a) * q, z)) for q, z in line[:-1]] for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]; [m.faces.new((rows[i][j], rows[(i + 1) % 28][j], rows[(i + 1) % 28][j + 1], rows[i][j + 1])) for i in range(28) for j in range(6)]; m.faces.new([q[-1] for q in rows]); o = mesh_of('bollard', m, iron); o.location = (x, EDGE - .75, 0); o.data.shade_smooth()
    lamp = T.models('lamp-victorian', 4.4); T.far_away(lamp); [T.again(lamp, x, EDGE - .85, 0) for x in (-11.4, 12.0, 27, -27)]; bench = T.models('painted_wooden_bench', .92); T.far_away(bench); T.again(bench, 10.7, EDGE - 1.35, 0, turn=.0); barrel = T.models('wine_barrel_01', .92); T.far_away(barrel); [T.again(barrel, x, y, 0, turn=t) for x, y, t in ((-9.9, EDGE - 1.2, .4), (-10.6, EDGE - 1.35, 2.1))]; crate = T.models('wooden_crate_01', .55); T.far_away(crate); [T.again(crate, x, y, z, turn=t) for x, y, z, t in ((-12.5, EDGE - 1.3, 0, .3), (-12.4, EDGE - 1.35, .56, .7), (15.6, EDGE - 1.2, 0, .1))]


def banks():
    """Houses, a church and trees on both sides, beyond the bridge, and a few beside it."""
    known = {n: T.house(n) for n in ('h-nivelles2', 'h-troyes3', 'h-brussels', 'h-dijon1', 'h-nivelles9', 'h-troyes4', 'h-york', 'h-troyes6', 'h-nivelles8', 'h-conwy', 'h-angers2')}; g = lambda x, y: float(height(np.array(x), np.array(y)))
    def put(n, x, y, turn, k=1.0): T.again(known[n][0], x, y, g(x, y) - .35, turn=math.radians(turn), k=k)
    x = -13.5
    for n in ('h-troyes6', 'h-brussels', 'h-nivelles2', 'h-troyes4', 'h-dijon1', 'h-york', 'h-troyes3', 'h-nivelles9'): w = known[n][1]; x -= w / 2; put(n, x, 60 + .06 * abs(x), 0); x -= w / 2 + .05
    x = 20.5
    for n in ('h-nivelles8', 'h-conwy', 'h-troyes3', 'h-nivelles9', 'h-angers2', 'h-troyes6', 'h-dijon1', 'h-nivelles2'): w = known[n][1]; x += w / 2; put(n, x, 62 + .05 * abs(x), 0); x += w / 2 + .05
    for n, x, y, t in (('h-dijon1', -20, 84, 8), ('h-troyes4', -33, 88, 0), ('h-nivelles2', -48, 92, 0), ('h-york', 34, 90, -6), ('h-brussels', 45, 92, 0), ('h-troyes3', 58, 96, 0), ('h-conwy', -9, 118, 10), ('h-nivelles9', 26, 122, -8)): put(n, x, y, t)
    church = T.house('church-fagnolle')[0]; church.location = (21, 206, g(21, 206) - .4); church.scale = (1.4,) * 3; church.rotation_euler.z = math.radians(-20)
    for r_, _, _ in known.values(): T.far_away(r_)
    kinds = [T.models('tree_small_02', 6.4), T.models('jacaranda_tree', 8.5), T.models('island_tree_02', 7.5)]; [T.far_away(k) for k in kinds]; r = np.random.default_rng(8); done = 0
    for x, y, k, t in ((-19.5, 53, 0, .4), (-31, 54, 1, 2), (-44, 55, 0, 3), (24, 55, 1, 1.2), (37, 56, 0, 4), (50, 56, 2, 5), (-14.8, 47.5, 2, 1.0), (19.6, 48.5, 0, 2.2)): T.again(kinds[k], x, y, g(x, y) - .1, turn=t, k=r.uniform(.85, 1.15))
    while done < 150:
        y = 75 + 420 * r.random() ** 1.7; x = r.uniform(-1, 1) * (40 + y * .95); c, w = river(np.array(y))
        if abs(x - c) < w + 5 or (y < 215 and -4 < x - y * .06 < 15) or (y < 130 and abs(x) < 62 and r.random() < .55): continue
        T.again(kinds[r.integers(3)], x, y, g(x, y) - .2, turn=r.uniform(0, 6.28), k=r.uniform(.8, 1.7)); done += 1
    n = 900; y = r.uniform(26, 140, n); c, w = river(y); side = r.choice([-1, 1], n); x = c + side * (w + r.uniform(.4, 2.2, n)); keep = np.abs(x) < 75; pos = np.stack([x, y, height(x, y) - .05], 1)[keep]; strew([_clump(f'reed{i}', 46, 1.25, .42, q, i) for i, q in enumerate(((.10, .13, .035), (.075, .10, .03), (.13, .13, .045)))], pos, r.uniform(.6, 1.25, n)[keep], 5)


def stand_ins():
    parts = bring('a-train'); r = link(bpy.data.objects.new('train', None))
    for o in parts: keep_world_parent(o, r)
    r.rotation_euler.z = math.radians(90) + SLANT; x = 2.0; r.location = (x, FAR + math.tan(SLANT) * x + DEEP / 2 / math.cos(SLANT), RAILS - .47)
    parts = bring('a-sailboat'); b = link(bpy.data.objects.new('boat', None))
    for o in parts: keep_world_parent(o, b)
    b.scale = (.30,) * 3; b.rotation_euler.z = math.radians(-70); b.location = (4.4, 18, WATER - .95)
    parts = [o for o in bring('a-scooter') if len(o.data.polygons) != 144]; s = link(bpy.data.objects.new('scooter', None))
    for o in parts: keep_world_parent(o, s)
    s.scale = (.47,) * 3; s.location = (-2.3, 5.3, 0); s.rotation_euler.z = math.radians(205)


def site():
    start(); quay(); water(); land(); bridge(); banks(); sky(SKY, to_right=SUN, strength=1.2); sunlight(SUN, HIGH, 8.6, (1, .90, .76), wide=.6)


SKY = 'golden_gate_hills/golden_gate_hills_8k.exr'


if __name__ == '__main__':
    from kit import _clump  # noqa: F401
    out, width, height_, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--pool', '--around')), 'look'); site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=height_, across=(l, r))
        else: view((0, 0, EYE), top=22, bottom=-16.5, width=width, height=height_)
    if what in ('plate', 'pool'): L.all_round((0, 0, EYE), width, height_, **PLATE)
    if what == 'around': L.all_round((0, 5, 1.5), width, height_)
    if what == 'pool':  # White where the river is, and black everywhere else.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 1, 1, 1) if m.name.startswith('river') else (0, 0, 0, 1); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    shoot(out, samples)
