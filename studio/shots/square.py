"""A square in the old town, right after a thunderstorm, for the bus book: a chimney is smoking, and the fire engine is on its way. Metres; the camera stands
at the origin and looks along +y. The sun is low behind us and the dark clouds have moved on, so that there is a rainbow wherever water is in the air: its middle
is opposite the sun, SUN + 180 degrees round and HIGH below the horizon. src/film/square.ts has the same numbers.
python3 studio/shots/square.py <out> <width> <height> <samples> [--plate|--pool|--around] [--crop=left,right,bottom,top] [--only=left,right,bottom,top]
--only draws a part of the plate again: call it patch.exr, and print.py puts it into the plate"""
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

EYE = 1.45
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
SUN, HIGH = math.radians(-164), math.radians(21)
#: Where the rain is still standing: right, ahead, how wide and how deep.
POOLS = ((-1.4, 6.5, 2.5, .75), (3.0, 5.6, 1.9, .55), (-5.4, 7.2, 1.3, .5), (.7, 9.3, 2.4, .6), (6.6, 10.6, 2.8, .9), (-4.6, 14.6, 2.6, .8), (-3.4, 20, 3.2, 1.1), (-7.5, 28, 2.6, 1.6), (4.6, 23, 3.6, 1.1), (-1.2, 3.5, 1.0, .30), (10.5, 17, 2.6, 1.0), (-10, 41, 2.0, 3.0))
#: The chimney that smokes: the middle of its top. It stands on the roof of the third house at the back.
CHIMNEY = (7.6, 35.6, 13.1)
#: The houses: which, the middle of its face, how it is turned (0 looks at us, 90 to the right, -90 to the left), and how large.
HOUSES = (
    # At the back, on the right of the street that goes away from us.
    ('h-troyes4', 1.2, 33.4, 0, 1.0), ('h-nivelles9', 9.3, 33.4, 0, 1.0), ('h-york', 18.05, 33.4, 0, 1.0), ('h-brussels', 25.85, 33.4, 0, .92),
    # Up that street, on both sides.
    ('h-dijon1', -2.35, 38.4, -84, 1.0), ('h-nivelles8', -3.35, 46.2, -83, 1.0), ('h-troyes6', -4.35, 53.6, -83, 1.0), ('h-nivelles2', -5.7, 63.4, -83, 1.0),
    ('h-troyes3', -13.4, 24.4, 82, 1.0), ('h-nivelles2', -14.8, 34.6, 82, 1.0), ('h-dijon1', -16.3, 44.8, 82, 1.0), ('h-conwy', -17.4, 53, 82, 1.0), ('h-nivelles9', -18.7, 62.2, 82, 1.0),
    # On the left, next to us, and on the right.
    ('h-brussels', -17.4, 18.6, 0, .95), ('h-nivelles8', -21.2, 12.0, 90, 1.0), ('h-angers2', -21.2, 3.4, 90, 1.0),
    ('h-troyes8', 21.4, 24.6, -90, .95), ('h-nivelles2', 21.4, 11.2, -90, 1.0),
)


def ground():
    stones = T.wet_stones('wet', 'cobblestone_floor_04', 2.2, 'cobblestone_floor_08', 2.6, POOLS, deep=.31, wetter=.022); walk = T.wet_stones('wet-walk', 'pavement_02', 1.7, 'cobblestone_floor_08', 2.0, POOLS, .6)
    plane('square', -80, 80, -60, 160, stones, 0); plane('earth', -600, 600, -500, 900, painted('earth', (.09, .085, .07), .95), -.05)
    # A pavement along the houses, with a kerb of flat old stones.
    n = Nodes('kerb'); at = n.place(); stone = n.set(colour=n.mix(n.noise(at, 3, 8, .65, (.35, .7)), (.17, .16, .15), (.30, .285, .26)), rough=n.ramp(n.noise(at, 1.1, 5), .35, .65, .18, .55), normal=n.bump(n.noise(at, 24, 8, .7), .25, .01)); r = np.random.default_rng(3)
    for (ax, ay), (bx, by), wide in (((-2.0, 31.2), (30, 31.2), 2.4), ((-9.6, 21.8), (-17.4, 77), -4.2), ((-4.4, 33.4), (-9.6, 77), 2.4), ((19.0, 4), (19.0, 31.2), 2.6), ((-18.9, 16.2), (-9.6, 16.2), 6)):
        a, b = Vector((ax, ay, 0)), Vector((bx, by, 0)); d = (b - a).normalized(); side = Vector((-d.y, d.x, 0)) if wide > 0 and ay == by else Vector((d.y, -d.x, 0)) * (1 if wide > 0 else -1); long = (b - a).length; m = bmesh.new(); m.faces.new([m.verts.new(v) for v in ((a.x, a.y, .07), (b.x, b.y, .07), (*(b + side * abs(wide)).xy, .07), (*(a + side * abs(wide)).xy, .07))]); bmesh.ops.recalc_face_normals(m, faces=m.faces)
        if m.faces[:][0].normal.z < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
        mesh_of('walk', m, walk); m = bmesh.new(); x = 0.0; turn = Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z')
        while x < long: w = r.uniform(.8, 1.2); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation(a + d * (x + w / 2) + Vector((0, 0, .038 + r.uniform(-.004, .004)))) @ turn @ Matrix.Rotation(r.normal() * .004, 4, 'Z') @ Matrix.Diagonal((w - .012, .18, .09, 1))); x += w
        o = mesh_of('kerb', m, stone); b_ = o.modifiers.new('b', 'BEVEL'); b_.width, b_.segments = .012, 2; o.data.shade_smooth()


def bricks():
    n = Nodes('chimney'); t = n.new('TexBrick'); n.link(n.place(1.0), t.inputs[0]); c = n.new('Mapping')
    for k, v in (('Scale', 1.0), ('Brick Width', .23), ('Row Height', .075), ('Mortar Size', .006)): t.inputs[k].default_value = v
    # The rows run round it, whichever side one looks at.
    g = n.new('TexCoord'); s = n.new('SeparateXYZ'); n.link(g.outputs['Object'], s.inputs[0]); j = n.new('CombineXYZ'); n.link(n.maths('ADD', s.outputs[0], s.outputs[1]), j.inputs[0]).link(s.outputs[2], j.inputs[1]).link(j.outputs[0], t.inputs[0])
    t.inputs['Color1'].default_value, t.inputs['Color2'].default_value, t.inputs['Mortar'].default_value = (.125, .050, .034, 1), (.075, .032, .024, 1), (.13, .12, .105, 1); at = n.place(); soot = n.maths('MULTIPLY', n.ramp(s.outputs[2], -.6, 1.9), n.noise(at, 1.6, 7, .6, (.2, .6))); return n.set(colour=n.mix(soot, t.outputs[0], (.018, .016, .015)), rough=.8, normal=n.bump(t.outputs[1], -.5, .012))


def chimney():
    """An old stack with two clay pots. What is wrong with it is up to the app."""
    x, y, z = CHIMNEY; b = bricks(); stack = box('stack', (x, y, z - 2.4), (1.15, .75, 4.0), b); lip = box('lip', (x, y, z - .44), (1.31, .91, .16), b); [setattr(o.modifiers.new('b', 'BEVEL'), 'width', .012) for o in (stack, lip)]; box('cement', (x, y, z - .345), (1.12, .72, .05), weathered_concrete(.5)); clay = Nodes('clay'); at = clay.place(); clay = clay.set(colour=clay.mix(clay.noise(at, 5, 7, .6, (.35, .7)), (.24, .085, .045), (.05, .032, .026)), rough=.75)
    for dx in (-.29, .29):
        m = bmesh.new(); n = 28; line = ((.15, -.36), (.185, -.33), (.165, -.28), (.145, -.06), (.175, -.03), (.175, 0), (.125, 0), (.115, -.3)); s = [[m.verts.new((math.cos(a) * r, math.sin(a) * r, h)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, h in line]; [m.faces.new((s[k][i], s[k][(i + 1) % n], s[k + 1][(i + 1) % n], s[k + 1][i])) for k in range(len(line) - 1) for i in range(n)]; m.faces.new(s[-1]); bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('pot', m, clay); o.data.shade_smooth(); o.location = (x + dx, y, z)


def houses():
    known = {}
    for n, x, y, turn, k in HOUSES:
        if n not in known: known[n] = T.house(n)
        T.again(known[n][0], x, y, .0, turn=math.radians(turn), k=k)
    # Behind them the town goes on.
    for n, x, y, k in (('h-troyes3', 15, 60, 1.0), ('h-york', 26, 58, 1.0), ('h-brussels', 38, 62, 1.0), ('h-troyes6', -32, 50, 1.0), ('h-dijon1', -40, 62, 1.0), ('h-brussels', -30, 74, 1.0), ('h-troyes4', -2, 92, 1.0), ('h-dijon1', 6, 96, 1.0)): T.again(known.get(n, known['h-york'])[0], x, y, 0, k=k)
    church = T.house('church-fagnolle')[0]; church.location = (-15.8, 108, 0); church.rotation_euler.z = math.radians(-24); church.scale = (1.25,) * 3
    for r, _, _ in known.values(): T.far_away(r)


def board():
    """The shop below the third house on the right is ours."""
    from PIL import Image, ImageDraw, ImageFont
    i = Image.new('RGB', (1536, 144), (24, 60, 52)); d = ImageDraw.Draw(i); d.rectangle((10, 10, 1525, 133), outline=(214, 178, 96), width=5); d.text((768, 70), 'BOOKS  &  TOYS', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', 84), fill=(236, 206, 130), anchor='mm'); f = Path(bpy.app.tempdir) / 'board.png'; i.save(f)
    n = Nodes('board'); t = n.new('TexImage'); t.image = bpy.data.images.load(str(f)); t.image.pack(); look = n.set(colour=t.outputs[0], rough=.35, coat=.3); m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); q = m.faces.new([m.verts.new(v) for v in ((15.0, 33.18, 2.52), (21.1, 33.18, 2.52), (21.1, 33.18, 3.10), (15.0, 33.18, 3.10))])
    for k, uv in zip(q.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): k[l].uv = uv
    mesh_of('board', m, look); box('behind', (18.05, 33.26, 2.81), (6.16, .14, .64), painted('board-side', (.03, .08, .07), .4))


def furniture():
    lamp = T.models('lamp-victorian', 4.6); T.far_away(lamp); [T.again(lamp, x, y, .07, turn=t) for x, y, t in ((-9.4, 21.3, 0), (2.4, 31.5, 0), (14.6, 31.5, 0), (-11.8, 38, 0), (-14.0, 54, 0), (-6.6, 50, 0), (18.7, 17.5, 0))]
    tree, other = T.models('tree_small_02', 5.4), T.models('jacaranda_tree', 7.0); T.far_away(tree); T.far_away(other)
    for x, y, k, t, kind in ((-11.5, 18.2, 1.35, .4, tree), (13.6, 29.6, 1.05, 2.0, tree), (18.1, 21.6, 1.0, 3.4, tree), (-15.4, 58, 1.1, 1.0, tree), (-24, 92, 1.5, .4, other), (-4.4, 88, 1.3, 2.6, other), (-10.2, 84, 1.0, 4, tree)): T.again(kind, x, y, .05, turn=t, k=k)
    bench = T.models('painted_wooden_bench', .92); T.far_away(bench); [T.again(bench, x, y, .07, turn=t) for x, y, t in ((5.0, 32.3, 0), (-13.2, 16.9, .1), (18.6, 14.6, -1.57))]
    pot = T.models('planter_box_01', .5); T.far_away(pot); [T.again(pot, x, y, .07, turn=t) for x, y, t in ((-1.3, 32.6, 0), (12.0, 32.6, 0), (19.0, 25.2, 1.57), (-10.6, 17.4, 0))]
    water = T.models('fire_hydrant', .82); [bpy.data.objects.remove(o) for o in water.children[1:]]; T.far_away(water); T.again(water, 8.6, 13.2, 0, turn=2.4)
    rng = np.random.default_rng(6); leaves = []
    for i, c in enumerate(((.34, .17, .03), (.26, .09, .02), (.18, .17, .03), (.42, .24, .05))):
        m = bmesh.new(); vs = [m.verts.new((math.cos(a) * .040 * (1.35 if j % 2 == 0 else .8), math.sin(a) * .026 * (1.35 if j % 2 == 0 else .8), .003 * math.sin(a * 2))) for j, a in enumerate(np.linspace(0, 6.283, 10, endpoint=False))]; m.faces.new(vs); me = bpy.data.meshes.new(f'leaf{i}'); m.to_mesh(me); m.free(); me.materials.append(painted(f'leaf{i}', c, .3)); leaves.append(bpy.data.objects.new(f'leaf{i}', me))
    n = 900; a = np.radians(rng.uniform(-60, 60, n)); d = 2.2 + rng.exponential(9, n); strew(leaves, np.stack([np.sin(a) * d, np.cos(a) * d, np.full(n, .016)], 1), rng.uniform(.7, 1.5, n), 4)


#: Where they stand while nothing happens: right, ahead, and which way they look, in degrees to the right of towards us.
ENGINE, CAR, COPTER = (.35, 13.4, 40), (-3.7, 9.5, 27), (-7.2, 42, 11.5, 62)


def stand_ins():
    """The fire engine, the police car and the helicopter, only to see how much room they take."""
    S = Path(next(a[7:] for a in sys.argv if a.startswith('--made=')))
    with bpy.data.libraries.load(str(S / 'work/devine1.blend')) as (a, b): b.objects = ['source']
    o = link(b.objects[0]); o.matrix_world = Matrix.Translation((ENGINE[0], ENGINE[1], 0)) @ Matrix.Rotation(math.radians(ENGINE[2]), 4, 'Z') @ Matrix.Scale(.4, 4) @ Matrix.Translation((-.57, -1.3, -.5))
    for name, (x, y, z), turn, k, mid in (('a-police', (*CAR[:2], 0), math.radians(CAR[2] + 90), 1, (0, 0)), ('a-heli', COPTER[:3], math.radians(COPTER[3]), 21, (0, 0))):
        parts = bring(name); bpy.context.view_layer.update(); v = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in parts]); lo, hi = v.min(0), v.max(0); r = link(bpy.data.objects.new(name, None))
        for o in parts: o.matrix_world = Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ o.matrix_world; keep_world_parent(o, r)
        r.location = (x, y, z); r.rotation_euler.z = turn


def site():
    start(); ground(); houses(); chimney(); board(); furniture(); sky(SKY, to_right=SUN, strength=.82); sunlight(SUN, HIGH, 10.5, (1, .81, .58), wide=.6)


SKY = 'table_mountain_2_puresky/table_mountain_2_puresky_8k.exr'


if __name__ == '__main__':
    out, width, height, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--pool', '--around')), 'look'); site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=height, across=(l, r))
        else: view((0, 0, EYE), top=22, bottom=-15, width=width, height=height)
    if what in ('plate', 'pool'): L.all_round((0, 0, EYE), width, height, **PLATE)
    only = next((a[7:] for a in sys.argv if a.startswith('--only=')), None)
    if only:
        l, r, b, t = (float(q) for q in only.split(',')); q = s.render; w, h = PLATE['right'] - PLATE['left'], PLATE['top'] - PLATE['bottom']; q.use_border, q.use_crop_to_border = True, False
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = (l - PLATE['left']) / w, (r - PLATE['left']) / w, (b - PLATE['bottom']) / h, (t - PLATE['bottom']) / h
    if what == 'around': L.all_round((-.8, 11, 1.7), width, height)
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
