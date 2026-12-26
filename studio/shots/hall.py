"""The hall of an old fire station, early in the morning, for the first page of the book about the fire engine: brick, steel beams, a polished floor, coats and
helmets on their pegs, the pole that comes down through a hole in the ceiling, and the engine that is waiting. Metres; the camera stands in the open gate at the
origin and looks in along +y. The sun is low behind it, on the right. src/film/hall.ts has the same numbers. Everything here is built by this file.
python3 studio/shots/hall.py <out> <width> <height> <samples> [--plate|--around|--shine] [--alarm=0|1] [--crop=left,right,bottom,top] [--kit=<firefighter.blend>] [--engine=<engine, unpacked .glb>] [--bare]"""
import math
import sys
from functools import cache
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
from kit import *  # noqa: F403

EYE = 1.4
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
SUN, HIGH = math.radians(158), math.radians(15)
#: The pole, and the hole in the ceiling that it comes through. How high the floor upstairs is, and where it ends on the right.
POLE, HOLE, UP, SLAB = (-1.15, 5.2), .56, 3.95, 1.15
#: The walls: left, right, back, and the gate behind us.
W0, W1, BACK, GATE, ROOF = -5.4, 7.6, 21.0, -3.2, 7.2
ENGINE = (3.05, 13.6, math.radians(-7))
ARG = lambda k, d=None: next((a[len(k) + 3:] for a in sys.argv if a.startswith(f'--{k}=')), d)


# --- what it is made of ---------------------------------------------------------------------------


def flat(n):
    """Bricks lie level on every wall, whichever way it runs."""
    s, c, k = n.new('SeparateXYZ'), n.new('CombineXYZ'), n.new('TexCoord'); n.link(k.outputs['Object'], s.inputs[0]); n.link(n.maths('ADD', s.outputs[0], s.outputs[1]), c.inputs[0]).link(s.outputs[2], c.inputs[1]); return c.outputs[0], s


@cache
def brick(name, a, b, joint, wide=.225, high=.075, gap=.010, gloss=.85, old=1.0):
    n = Nodes(name); at, xyz = flat(n); t = n.new('TexBrick'); n.link(at, t.inputs['Vector']); [setattr(t.inputs[k], 'default_value', v) for k, v in (('Scale', 1), ('Mortar Size', gap / 2), ('Mortar Smooth', .15), ('Bias', 0), ('Brick Width', wide), ('Row Height', high))]; t.inputs['Color1'].default_value = (*a, 1); t.inputs['Color2'].default_value = (*b, 1); t.inputs['Mortar'].default_value = (*joint, 1)
    p = n.place(); blot, fine, dirt = n.noise(p, .7, 8, .65, (.35, .72)), n.noise(p, 26, 8, .7), n.noise(n.place((1.3, 1.3, .16)), 1.0, 7, .6, (.45, .75)); c = n.mix(n.maths('MULTIPLY', blot, .45 * old), t.outputs[0], tuple(q * .45 for q in a)); c = n.mix(n.maths('MULTIPLY', dirt, .35 * old), c, (.06, .05, .045)); h = n.maths('ADD', n.maths('MULTIPLY', t.outputs['Fac'], -1.0), n.maths('MULTIPLY', fine, .35 * old))
    return n.set(colour=c, rough=n.ramp(n.maths('ADD', n.maths('MULTIPLY', t.outputs['Fac'], .5), fine), .3, 1.0, gloss - .12, min(1, gloss + .25)), normal=n.bump(h, .9, .006))


def floor():
    """Concrete under grey paint that has been washed ten thousand times. It shines, and here and there it is still wet."""
    n = Nodes('floor'); at = n.place(); s = n.new('SeparateXYZ'); k = n.new('TexCoord'); n.link(k.outputs['Object'], s.inputs[0]); x, y = s.outputs[0], s.outputs[1]
    big, fine, worn = n.noise(at, .45, 8, .62, (.32, .70)), n.noise(at, 9, 9, .7), n.noise(at, 1.7, 10, .72, (.50, .66)); c = n.mix(big, (.150, .150, .145), (.205, .200, .188)); c = n.mix(n.maths('MULTIPLY', worn, .7), c, (.30, .285, .26))
    between = lambda v, a, b, e=.006: n.maths('MULTIPLY', n.ramp(v, a - e, a + e), n.ramp(v, b + e, b - e))
    # Yellow lines on either side of where the engine stands, and a red one along the coats.
    lines = n.maths('ADD', n.maths('ADD', between(x, 1.30, 1.40), between(x, 4.92, 5.02)), 0); lines = n.maths('MULTIPLY', lines, n.ramp(y, 5.6, 5.62)); lines = n.maths('ADD', lines, n.maths('MULTIPLY', between(y, 5.52, 5.62), between(x, 1.30, 5.02))); rubbed = n.maths('MULTIPLY', lines, n.ramp(n.noise(at, 5, 10, .75), .64, .50)); c = n.mix(rubbed, c, (.62, .40, .035))
    walk = n.maths('MULTIPLY', between(x, -3.86, -3.78), n.ramp(n.noise(at, 4, 10, .75), .66, .52)); c = n.mix(walk, c, (.42, .045, .030))
    # Where the tyres go, there is black.
    tracks = n.maths('ADD', between(x, 1.95, 2.25, .09), between(x, 3.85, 4.15, .09)); tracks = n.maths('MULTIPLY', tracks, n.noise(n.place((3, .25, 1)), 1.0, 8, .7, (.38, .72))); c = n.mix(n.maths('MULTIPLY', tracks, .55), c, (.045, .043, .042))
    scuff = n.noise(n.place((1.1, 4.5, 1)), 1.3, 9, .7, (.60, .70)); c = n.mix(n.maths('MULTIPLY', scuff, .35), c, (.08, .078, .075)); crack = n.new('TexVoronoi'); crack.feature = 'DISTANCE_TO_EDGE'; crack.inputs['Scale'].default_value = .28; w = n.new('Mix'); w.data_type = 'RGBA'; w.inputs[0].default_value = .18; q = n.new('TexNoise'); q.inputs['Scale'].default_value = 1.4; q.inputs['Detail'].default_value = 8; n.link(at, q.inputs[0]); n.link(at, w.inputs[6]).link(q.outputs[1], w.inputs[7]).link(w.outputs[2], crack.inputs[0]); line = n.ramp(crack.outputs[0], .0035, .0008); c = n.mix(n.maths('MULTIPLY', line, .75), c, (.035, .034, .033))
    # Water: it has just been washed near the engine, and runs to the drain.
    low = n.maths('ADD', n.noise(at, .55, 5, .5), n.maths('MULTIPLY', fine, .035))
    for px, py, pw, pd in ((1.55, 6.9, 1.1, .55), (.2, 5.6, .9, .35), (-1.9, 6.6, 1.0, .5), (3.0, 7.3, 1.6, .6), (.9, 10.5, .6, 1.6), (-.35, 8.4, .7, .8)): m = n.new('Mapping'); m.vector_type = 'TEXTURE'; m.inputs['Location'].default_value = (px, py, 0); m.inputs['Scale'].default_value = (pw, pd, 1); t = n.new('TexCoord'); n.link(t.outputs['Object'], m.inputs[0]); r = n.new('VectorMath'); r.operation = 'LENGTH'; n.link(m.outputs[0], r.inputs[0]); low = n.maths('SUBTRACT', low, n.ramp(r.outputs['Value'], 1.2, .1, 0, .16))
    pool, damp = n.ramp(low, .425, .405), n.ramp(low, .50, .41); c = n.mix(n.maths('MULTIPLY', damp, .55), c, n.mix(.7, c, (.012, .013, .015))); polish = n.ramp(n.maths('ADD', n.maths('MULTIPLY', worn, .5), n.maths('ADD', n.maths('MULTIPLY', scuff, .3), fine)), .35, 1.15, .13, .42); r = n.new('Mix'); r.data_type = 'FLOAT'; n.link(pool, r.inputs[0]).link(polish, r.inputs[2]); r.inputs[3].default_value = .012
    shine = n.maths('ADD', n.maths('MULTIPLY', pool, .5), n.ramp(r.outputs[0], .40, .10, .10, .5)); shine.node.name = 'pool'; h = n.maths('MULTIPLY', n.maths('SUBTRACT', 1.0, pool), n.maths('ADD', n.maths('MULTIPLY', fine, .25), n.maths('MULTIPLY', line, -1.0)))
    return n.set(colour=c, rough=r.outputs[0], normal=n.bump(h, .35, .004), spec=.5)


@cache
def steel(name, colour, rough=.38, chip=(.62, .72)):
    """Painted steel beams: gloss, brush marks, and rust where the paint has come off."""
    n = Nodes(name); at = n.place(); gone = n.noise(at, 3.2, 11, .74, chip); streak = n.noise(n.place((2, 2, .25)), 1.0, 7, .6, (.45, .78)); c = n.mix(n.maths('MULTIPLY', streak, .5), colour, tuple(q * .45 for q in colour)); return n.set(colour=n.mix(gone, c, (.11, .050, .028)), rough=n.ramp(gone, 0, 1, rough, .85), normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', gone, -.7), n.maths('MULTIPLY', n.noise(at, 24, 5), .2)), .35, .004), coat=.1)


@cache
def wood(name, a, b, along='X', rough=.5):
    n = Nodes(name); scale = {'X': (.9, 11, 11), 'Y': (11, .9, 11), 'Z': (11, 11, .9)}[along]; g = n.noise(n.place(scale), 1.0, 9, .66, (.30, .72)); fine = n.noise(n.place(tuple(q * 5 for q in scale)), 1.0, 6, .7); c = n.mix(g, a, b); return n.set(colour=c, rough=n.ramp(fine, .3, .7, rough - .1, rough + .15), normal=n.bump(n.maths('ADD', g, fine), .25, .003))


@cache
def glass(name='pane', tint=(.80, .88, .90)):
    n = Nodes(name); m = n.set(colour=tint, rough=.04); t, x, f = n.new('BsdfTransparent'), n.new('MixShader'), n.new('Fresnel'); t.inputs[0].default_value = (*tint, 1); f.inputs[0].default_value = 1.45; n.p.inputs['Base Color'].default_value = (.02, .02, .02, 1); n.link(f.outputs[0], x.inputs[0]).link(t.outputs[0], x.inputs[1]).link(n.p.outputs[0], x.inputs[2]).link(x.outputs[0], n.out.inputs[0]); return m


def soft(o, w=.006, seg=2):
    b = o.modifiers.new('soft', 'BEVEL'); b.width, b.segments, b.limit_method = w, seg, 'ANGLE'; return o


def pipe(name, line, r, mat, sides=20):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; s = c.splines.new('POLY'); s.points.add(len(line) - 1); [setattr(p, 'co', (*q, 1)) for p, q in zip(s.points, line)]; c.bevel_depth, c.bevel_resolution, c.use_fill_caps = r, sides // 4, True; c.materials.append(mat); return link(bpy.data.objects.new(name, c))


def drum(name, at, r, h, mat, turn=None, seg=48):
    m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h, matrix=turn.to_4x4() if turn else Matrix()); o = mesh_of(name, m, mat); o.location = at; o.data.shade_smooth(); q = o.modifiers.new('e', 'EDGE_SPLIT'); q.split_angle = .6; return soft(o, min(.004, r * .2, h * .2))


def beam(name, a, b, w, h, mat, web=.014, up=(0, 0, 1)):
    """A steel beam: two flanges and a web."""
    a, b, up = Vector(a), Vector(b), Vector(up); d = b - a; q = d.normalized(); side = q.cross(up).normalized(); up = side.cross(q); line = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + web * 1.4), (web / 2, -h / 2 + web * 1.4), (web / 2, h / 2 - web * 1.4), (w / 2, h / 2 - web * 1.4), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, h / 2 - web * 1.4), (-web / 2, h / 2 - web * 1.4), (-web / 2, -h / 2 + web * 1.4), (-w / 2, -h / 2 + web * 1.4)]
    m = bmesh.new(); ends = [[m.verts.new(p + side * x + up * z) for x, z in line] for p in (a, b)]; n = len(line)
    for i in range(n): m.faces.new((ends[0][i], ends[0][(i + 1) % n], ends[1][(i + 1) % n], ends[1][i]))
    m.faces.new(ends[0][::-1]); m.faces.new(ends[1]); bmesh.ops.recalc_face_normals(m, faces=m.faces); return soft(mesh_of(name, m, mat), .002, 1)


def again(o, at, turn=0.0, k=1.0):
    c = bpy.data.objects.new('again', o.data); [c.modifiers.new(q.name, q.type) for q in ()]; c.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(k, 4) @ o.matrix_world.to_3x3().to_4x4(); return link(c)


# --- the building ---------------------------------------------------------------------------------


def walls():
    red = brick('red', (.33, .085, .045), (.24, .060, .036), (.40, .36, .31)); tile = brick('tile', (.62, .60, .53), (.70, .68, .60), (.30, .28, .25), .15, .15, .005, .14, .35); band = brick('band', (.030, .085, .065), (.036, .100, .075), (.22, .21, .19), .15, .075, .005, .14, .3); high = 1.65
    def wall(name, at, size, holes=()): # noqa: E306
        o = box(name, at, size, red)
        for a, s in holes: c = box('cut', a, s, red); c.hide_render = True; c.display_type = 'WIRE'; q = o.modifiers.new('cut', 'BOOLEAN'); q.object, q.solver = c, 'EXACT'
        return o
    windows = [(x, BACK, 4.9) for x in (-3.4, -.6, 2.2, 5.0)]
    wall('back', ((W0 + W1) / 2, BACK + .2, ROOF / 2), (W1 - W0 + .8, .4, ROOF + .6), [((x, y, z), (1.7, 1.0, 2.3)) for x, y, z in windows]); wall('left', (W0 - .2, (GATE + BACK) / 2, ROOF / 2), (.4, BACK - GATE, ROOF + .6)); wall('right', (W1 + .2, (GATE + BACK) / 2, ROOF / 2), (.4, BACK - GATE, ROOF + .6), [((W1 + .2, y, 4.7), (1.2, 2.4, 2.6)) for y in (6.5, 10.7, 14.9)])
    for name, at, size in (('t-back', ((W0 + W1) / 2, BACK - .012, high / 2), (W1 - W0, .024, high)), ('t-left', (W0 + .012, (GATE + BACK) / 2, high / 2), (.024, BACK - GATE, high)), ('t-right', (W1 - .012, (GATE + BACK) / 2, high / 2), (.024, BACK - GATE, high))): box(name, at, size, tile); s = list(size); s[2] = .15; s = [q + .012 if q < .1 else q for q in s]; soft(box(name + '-band', (at[0], at[1], high), s, band), .01)
    iron = steel('window', (.045, .060, .055), .4)
    for x, y, z in windows: [box('bar', (x + dx, y + .12, z), (.045, .05, 2.3), iron) for dx in (-.85, -.42, 0, .42, .85)]; [box('bar', (x, y + .12, z + dz), (1.7, .05, .045), iron) for dz in (-1.15, -.57, 0, .57, 1.15)]; box('pane', (x, y + .13, z), (1.7, .006, 2.3), glass()); soft(box('sill', (x, y - .05, z - 1.19), (1.95, .28, .09), painted('stone', (.46, .43, .38), .8)), .01)
    for y in (6.5, 10.7, 14.9): [box('bar', (W1 + .12, y + dy, 4.7), (.05, .045, 2.6), iron) for dy in (-1.2, -.6, 0, .6, 1.2)]; [box('bar', (W1 + .12, y, 4.7 + dz), (.05, 2.4, .045), iron) for dz in (-1.3, -.65, 0, .65, 1.3)]; box('pane', (W1 + .13, y, 4.7), (.006, 2.4, 2.6), glass())
    # The gate that we stand in: a pillar on either side and a lintel. It is as large as the sun can make use of.
    for x0, x1 in ((W0 - .4, -4.2), (W1 - .15, W1 + .4)): box('pier', ((x0 + x1) / 2, GATE - .2, ROOF / 2), (x1 - x0, .5, ROOF + .6), red)
    box('lintel', ((W0 + W1) / 2, GATE - .2, 5.6 + (ROOF - 5.6) / 2 + .15), (W1 - W0 + .8, .5, ROOF - 5.6 + .3), red)


def ceiling():
    """Upstairs is where they sleep. Its floor covers the left half of the hall, on beams, with a hole for the pole. On the right one sees the roof."""
    white, paint = painted('ceiling', (.60, .57, .50), .75), steel('beam', (.36, .035, .022), .32); y0, y1 = -.6, BACK
    o = box('slab', ((W0 + SLAB) / 2, (y0 + y1) / 2, UP + .11), (SLAB - W0, y1 - y0, .22), white); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=96, radius1=HOLE, radius2=HOLE, depth=1); c = mesh_of('hole', m, white); c.location = (*POLE, UP + .1); c.hide_render = True; q = o.modifiers.new('hole', 'BOOLEAN'); q.object, q.solver = c, 'EXACT'
    beam('edge', (SLAB, y0, UP - .02), (SLAB, y1, UP - .02), .16, .32, paint)
    for y in (.2, 3.2, 6.3, 8.8, 11.6, 14.4, 17.2): beam('joist', (W0, y, UP - .11), (SLAB - .02, y, UP - .11), .13, .21, paint)
    for y in (11.6, 17.2): beam('column', (SLAB, y, 0), (SLAB, y, UP - .18), .16, .18, paint, up=(0, 1, 0)); soft(box('foot', (SLAB, y, .012), (.30, .32, .024), paint)); [drum('bolt', (SLAB + dx, y + dy, .03), .014, .03, steel('bolt', (.3, .3, .3), .4)) for dx in (-.11, .11) for dy in (-.12, .12)]
    # Round the hole: a brass ring, and rails upstairs so that nobody falls down by mistake.
    brass = steel('brass', (.72, .46, .14), .22, (.9, .99)); brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1; ring = lambda r, z, w, mat, a0=0, a1=2 * math.pi: pipe('ring', [(POLE[0] + r * math.cos(a), POLE[1] + r * math.sin(a), z) for a in np.linspace(a0, a1, 90)], w, mat); ring(HOLE + .004, UP - .004, .022, brass); ring(HOLE - .002, UP + .11, .012, painted('dark', (.03, .03, .03), .6))
    for z in (.55, 1.05): ring(HOLE + .16, UP + .22 + z, .021, brass, math.radians(-60), math.radians(240))
    for a in range(-60, 241, 50): p = (POLE[0] + (HOLE + .16) * math.cos(math.radians(a)), POLE[1] + (HOLE + .16) * math.sin(math.radians(a))); pipe('post', [(*p, UP + .2), (*p, UP + 1.28)], .017, brass)
    plate = drum('mat', (*POLE, .035), .62, .07, painted('rubber', (.018, .018, .019), .7)); plate.name = 'mat'; ring(.62, .055, .012, painted('matrim', (.60, .40, .03), .6))
    box('up-wall', (POLE[0] - 1.4, POLE[1] + 3.2, UP + 1.6), (9, .1, 3), painted('cream', (.62, .52, .36), .8)); box('up-roof', ((W0 + SLAB) / 2, 9, UP + 3.0), (SLAB - W0, 22, .1), white)
    # The rail upstairs, along the edge.
    for z in (.5, 1.0): pipe('rail', [(SLAB - .05, y0, UP + .22 + z), (SLAB - .05, y1, UP + .22 + z)], .022, paint)
    for y in np.arange(y0, y1, 1.4): pipe('rail', [(SLAB - .05, y, UP + .2), (SLAB - .05, y, UP + 1.24)], .018, paint)
    # The roof over the engine: boards on steel, with long windows in it.
    boards = wood('boards', (.34, .22, .12), (.22, .13, .07), 'Y', .7); [box('board', (x, (GATE + BACK) / 2, ROOF + .15), (.193, BACK - GATE, .04), boards) for x in np.arange(SLAB + .3, W1, .2) if not (3.3 < x < 5.3)]; box('skyglass', (4.3, 9.5, ROOF + .2), (2.2, 20, .01), glass()); [box('skybar', (4.3, y, ROOF + .16), (2.2, .05, .08), paint) for y in np.arange(0, 20, 1.2)]
    for y in (3.2, 7.4, 11.6, 15.8): beam('truss', (SLAB, y, ROOF - .45), (W1, y, ROOF - .45), .14, .28, paint); [beam('tie', (x, y, ROOF - .3), (x + .55, y, ROOF + .1), .06, .06, paint) for x in np.arange(SLAB + .4, W1 - .6, 1.1)]
    for x in (2.2, 6.2): pipe('duct', [(x, 0, ROOF - .75), (x, BACK, ROOF - .75)], .055, steel('ductpaint', (.40, .035, .025), .35))
    [drum('head', (2.2, y, ROOF - .86), .022, .09, brass) for y in np.arange(2, 20, 2.8)]


def lamps():
    """Round enamel shades on long rods over the engine, and tubes under the low ceiling."""
    enamel, inside, bulb, tube_ = steel('enamel', (.030, .075, .060), .2, (.9, .99)), painted('white', (.8, .8, .77), .4), glowing('bulb', (1, .72, .42), 260), glowing('tube', (1, .86, .66), 46)
    for y in (7.4, 11.6, 15.8):
        x, z = 4.4 if y > 8 else 2.6, 4.9; n = 40; m = bmesh.new(); line = [(.03, .24), (.05, .20), (.055, .13), (.13, .09), (.24, .02), (.262, -.02), (.255, -.022), (.235, .012), (.125, .078), (.05, .12)]; rows = [[m.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, h in line]
        for i, (p, q) in enumerate(zip(rows, rows[1:])):
            for j in range(n): f = m.faces.new((p[j], p[(j + 1) % n], q[(j + 1) % n], q[j])); f.material_index = int(i > 4)
        bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('shade', m, enamel); o.data.materials.append(inside); o.location = (x, y, z); o.data.shade_smooth(); pipe('rod', [(x, y, z + .2), (x, y, ROOF)], .010, enamel); ball('bulb', (x, y, z + .035), .045, bulb)
    for y in (4.35, 7.5, 10.2, 13.0, 15.8): x = -3.4; soft(box('case', (x, y, UP - .10), (.14, 1.3, .07), inside), .01); pipe('tube', [(x, y - .58, UP - .155), (x, y + .58, UP - .155)], .014, tube_)


def coats(kit):
    """Everybody's things, ready to jump into: a steel frame with a place for each, a helmet on the shelf, a coat on the hook, and boots below."""
    frame, shelf = steel('frame', (.42, .040, .026), .3), painted('sheet', (.30, .31, .31), .42, .6); x0, deep, wide, tall = W0 + .06, .52, .66, 2.08; parts = {}
    if kit:
        with bpy.data.libraries.load(kit) as (src, dst): dst.objects = [n for n in src.objects if n in ('coat', 'coat-tan', 'peg-helmet', 'peg-boots')]
        for o in dst.objects: link(o); o.location = (0, 0, -40); parts[o.name] = o
    r = np.random.default_rng(3); y = 4.9; k = 0; bpy.context.view_layer.update()
    while y < 18.3:
        for dy in (0, wide): [box('upright', (x0 + dx, y + dy, tall / 2), (.035, .035, tall), frame) for dx in (0, deep)]
        for z in (.12, 1.72, tall): box('shelf', (x0 + deep / 2, y + wide / 2, z), (deep, wide, .018), shelf)
        [box('mesh', (x0 + deep / 2, y, z), (deep, .008, .012), frame) for z in (.6, 1.15)]; pipe('hanger', [(x0 + .24, y, 1.62), (x0 + .24, y + wide, 1.62)], .011, shelf); plate = soft(box('name', (x0 + deep + .014, y + wide / 2, 1.735), (.012, .34, .062), painted('nameplate', (.68, .62, .48), .5)), .004)
        m = y + wide / 2
        if parts and k % 7 != 4:
            again(parts['coat-tan' if r.random() < .38 else 'coat'], (x0 + .25, m, 1.60), math.pi / 2 + r.normal(0, .07), .97); again(parts['peg-helmet'], (x0 + .27, m + r.normal(0, .02), 1.735), math.pi / 2 + r.normal(0, .25)); again(parts['peg-boots'], (x0 + .30, m, .13), math.pi / 2 + r.normal(0, .08))
        y += wide; k += 1
    # In front of them, a bench of old oak.
    oak = wood('oak', (.40, .23, .10), (.24, .125, .05), 'Y', .35)
    for y in (7.0, 11.3): [soft(box('plank', (x0 + 1.12 + dx, y, .45), (.135, 2.6, .035), oak), .006) for dx in (-.145, 0, .145)]; [soft(box('leg', (x0 + 1.12, y + dy, .215), (.36, .045, .43), frame), .004) for dy in (-1.0, 1.0)]


def things():
    """What else stands about in a fire station."""
    red, oak, chrome, dark = steel('chest', (.27, .016, .012), .24, (.74, .82)), wood('crate', (.46, .30, .15), (.30, .18, .085), 'X', .55), painted('chrome', (.72, .72, .72), .12, 1.0), painted('black', (.02, .02, .021), .5)
    x, y = CHEST; soft(box('tools', (x, y, .47), (.72, .46, .78), red), .012); soft(box('toolslid', (x, y, .885), (.74, .48, .05), dark), .012); [soft(box('drawer', (x, y - .236, z), (.66, .014, h), red), .004) for z, h in ((.74, .15), (.58, .13), (.43, .13), (.23, .23))]; [pipe('pull', [(x - .24, y - .24, z), (x - .23, y - .262, z), (x + .23, y - .262, z), (x + .24, y - .24, z)], .007, chrome) for z in (.785, .62, .47, .31)]; [drum('wheel', (x + dx, y + dy, .045), .045, .03, dark, Matrix.Rotation(math.pi / 2, 3, 'Y')) for dx in (-.29, .29) for dy in (-.17, .17)]
    # Hoses, rolled up, on a rack at the back wall.
    cloth = [painted(f'hose{i}', c, .85) for i, c in enumerate(((.62, .56, .42), (.50, .10, .055), (.66, .60, .50), (.60, .46, .10)))]; r = np.random.default_rng(8); [box('rack', (-1.2, BACK - .30, z), (4.4, .55, .03), steel('rack', (.05, .06, .06), .5)) for z in (.35, .95, 1.55)]; [box('rackpost', (x, BACK - .30, .95), (.04, .5, 1.9), steel('rack', (.05, .06, .06), .5)) for x in (-3.4, -1.2, 1.0)]
    for z in (.35, .95, 1.55):
        for x in np.arange(-3.1, .9, .47): roll((x, BACK - .33, z + .23), cloth[r.integers(4)], math.radians(90 + r.normal(0, 5)))
    roll((.42, 6.9, .032), cloth[1], 0, lying=True); roll((-2.75, 5.35, .032), cloth[0], .4, lying=True)
    # A fire extinguisher or two, a ladder on the wall on the right, and a clock that says it is early.
    for x, y in ((SLAB - .02, 9.05), (W1 - .2, 5.0)): drum('bottle', (x, y, .40), .078, .52, red); ball('top', (x, y, .655), .075, red); drum('valve', (x, y, .755), .022, .07, chrome); pipe('hose', [(x, y, .76), (x + .05, y + .03, .78), (x + .10, y + .02, .66), (x + .095, y, .42)], .010, dark)
    alu = painted('alu', (.62, .63, .64), .3, 1.0)
    for z in (2.25, 2.68): beam('stile', (W1 - .16, 5.2, z), (W1 - .16, 13.4, z), .05, .075, alu)
    [pipe('rung', [(W1 - .16, y, 2.25), (W1 - .16, y, 2.68)], .016, alu) for y in np.arange(5.4, 13.3, .30)]; [box('hook', (W1 - .12, y, 2.2), (.2, .05, .06), dark) for y in (6.2, 9.3, 12.4)]
    c = (1.55, BACK - .06, 2.75); up = Matrix.Rotation(math.pi / 2, 3, 'X'); drum('clock', c, .34, .09, dark, up); drum('dial', (c[0], c[1] - .046, c[2]), .30, .01, painted('dial', (.80, .78, .70), .4), up)
    for a, long, w in ((math.radians(6.4 * 30), .16, .022), (math.radians(24 * 6), .235, .014)): o = box('hand', (c[0] + math.sin(a) * long / 2, c[1] - .056, c[2] + math.cos(a) * long / 2), (w, .006, long), dark); o.rotation_euler.y = a
    [box('mark', (c[0] + math.sin(a) * .262, c[1] - .053, c[2] + math.cos(a) * .262), (.014, .004, .045), dark).__setattr__('rotation_euler', (0, a, 0)) for a in np.arange(12) * math.pi / 6]
    # A door at the back, a chest for tools, a bucket, and cones.
    door = steel('door', (.055, .12, .095), .35); soft(box('door', (3.7, BACK - .04, 1.1), (1.05, .08, 2.2), door), .008); soft(box('doorframe', (3.7, BACK - .02, 1.13), (1.25, .06, 2.34), oak), .01); ball('doorknob', (3.3, BACK - .12, 1.05), .035, chrome)
    soft(box('chest', (6.75, 7.6, .46), (.62, 1.1, .86), red), .012); [soft(box('drawer', (6.43, 7.6, z), (.02, 1.02, .14), red), .006) for z in (.16, .33, .50, .67)]; [pipe('pull', [(6.40, 7.25, z + .04), (6.385, 7.28, z + .04), (6.385, 7.92, z + .04), (6.40, 7.95, z + .04)], .007, chrome) for z in (.16, .33, .50, .67)]
    for x, y in ((5.6, 6.3), (5.85, 6.75)): m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=40, radius1=.15, radius2=.025, depth=.62); o = mesh_of('cone', m, painted('cone', (.85, .13, .02), .45)); o.location = (x, y, .34); o.data.shade_smooth(); soft(box('conefoot', (x, y, .015), (.40, .40, .03), painted('conefoot', (.03, .03, .03), .7)), .01); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=False, segments=40, radius1=.112, radius2=.075, depth=.18); o = mesh_of('conering', m, painted('conering', (.85, .85, .83), .3)); o.location = (x, y, .36); o.data.shade_smooth()
    # The drain that runs across the floor.
    n = 60; [box('grate', (W0 + (i + .5) * (W1 - W0) / n, 8.15, .004), ((W1 - W0) / n * .62, .16, .008), painted('grate', (.10, .10, .10), .45, .8)) for i in range(n)]; [box('gratebar', ((W0 + W1) / 2, 8.15 + s * .088, .004), (W1 - W0, .02, .01), painted('grate', (.10, .10, .10), .45, .8)) for s in (-1, 1)]


#: The chest of tools that her helmet stands on.
CHEST = (1.08, 5.25)


def roll(at, mat, turn, lying=False):
    """A hose, rolled up flat: a spiral of cloth, with a brass end."""
    a = np.linspace(0, 2 * math.pi * 8.5, 620); r0 = .045 + a / (2 * math.pi) * .021; m = bmesh.new(); rows = []
    for q, r in zip(a, r0): rows.append([m.verts.new((math.cos(q) * (r + d), math.sin(q) * (r + d), z)) for d, z in ((-.0085, -.026), (-.0095, 0), (-.0085, .026), (0, .032), (.0085, .026), (.0095, 0), (.0085, -.026), (0, -.032))])
    for p, q in zip(rows, rows[1:]): [m.faces.new((p[i], p[(i + 1) % 8], q[(i + 1) % 8], q[i])) for i in range(8)]
    bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('roll', m, mat); o.data.shade_smooth(); e = drum('end', (r0[-1] * math.cos(a[-1]), r0[-1] * math.sin(a[-1]) + .05, 0), .034, .10, painted('endbrass', (.70, .52, .22), .25, 1.0), Matrix.Rotation(math.pi / 2, 3, 'X')); e.parent = o; o.location = at; o.rotation_euler = (0, 0, turn) if lying else (math.pi / 2, 0, turn - math.pi / 2)


def engine(file):
    """The same engine that drives out on the next page."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=file); new = [o for o in bpy.data.objects if o not in before]; root = link(bpy.data.objects.new('engine', None)); bpy.context.view_layer.update()
    for o in new:
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o); continue
        if o.parent is None: keep_world_parent(o, root)
    x, y, t = ENGINE; root.location = (x, y, 0); root.rotation_euler.z = t


def alarm_lamps():
    """The red lamps, one near and one far."""
    out = []; base, hood = painted('alarm-base', (.03, .03, .032), .5), None
    for k, (x, y, z) in enumerate(ALARMS): drum('alarm-foot', (x, y, z + .10), .075, .05, base); n = Nodes(f'alarm{k}'); m = n.set(colour=(.35, .01, .006), rough=.15, glow=(1, .035, .012), power=0); o = ball('alarm-dome', (x, y, z), .062, m); o.scale.z = 1.25; out.append((m, (x, y, z)))
    return out


ALARMS = ((SLAB - .55, 4.9, UP - .10), (.2, 13.0, UP - .33))


def day():
    """Early sun through the gate, and a clear sky."""
    w = bpy.data.worlds.new('sky'); s = bpy.context.scene; s.world = w; w.use_nodes = True; t = w.node_tree; g, m, c, b = t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeMix'), t.nodes.new('ShaderNodeTexCoord'), t.nodes['Background']; r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = -.02, .55; m.data_type = 'RGBA'; t.links.new(c.outputs['Generated'], g.inputs[0]); t.links.new(g.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], m.inputs[0]); m.inputs[6].default_value, m.inputs[7].default_value = (1.0, .74, .50, 1), (.36, .55, .92, 1); t.links.new(m.outputs[2], b.inputs[0]); b.inputs[1].default_value = 4.2
    sunlight(SUN, HIGH, 21, (1, .72, .45), wide=.7); plane('yard', -60, 60, -80, GATE + .01, painted('yard', (.30, .27, .24), .85), -.02)
    # Light from the sky comes in through the gate and the roof. This helps the rays to find the way.
    for at, size, turn in (((1.0, GATE - .5, 2.4), (10.2, 4.7), (math.radians(90), 0, 0)), ((4.3, 9.5, ROOF + .5), (2.1, 19), (0, 0, 0))): l = bpy.data.lights.new('portal', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.cycles.is_portal = True; o = link(bpy.data.objects.new('portal', l)); o.location = at; o.rotation_euler = turn
    l = bpy.data.lights.new('upstairs', 'POINT'); l.energy, l.color, l.shadow_soft_size = 160, (1, .72, .42), .15; o = link(bpy.data.objects.new('upstairs', l)); o.location = (POLE[0] + .9, POLE[1] + .9, UP + 2.3)


def stand_ins():
    a, b = painted('s-dark', (.03, .035, .05), .7), painted('s-yellow', (.8, .5, .02), .3); pole_()
    for x, y, h in ((*POLE, .9), (.15, 4.7, 0)): c = box('body', (x + .02, y - .16, h + .72), (.42, .26, 1.44), a); soft(c, .1, 4); ball('head', (x + .02, y - .16, h + 1.62), .15, b)
    box('bell', (-2.6, 5.4, 1.9), (.32, .12, .32), b)


def pole_(): pipe('pole', [(*POLE, .05), (*POLE, UP + 2.8)], .038, painted('polebrass', (.80, .56, .22), .12, 1.0))


def site():
    start(); bpy.context.scene.cycles.max_bounces = 7; plane('floor', W0 - .3, W1 + .3, GATE, BACK + .3, floor()); walls(); ceiling(); lamps(); coats(ARG('kit')); things(); lit = alarm_lamps()
    if ARG('engine'): engine(ARG('engine'))
    day(); return lit


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around', '--shine')), 'look'); red = site(); s = bpy.context.scene
    if ARG('alarm') is not None:  # Only the light of one of the red lamps.
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
        for m in bpy.data.materials:
            if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
        m, at = red[int(ARG('alarm'))]; m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 60; l = bpy.data.lights.new('alarm', 'POINT'); l.energy, l.color, l.shadow_soft_size = 420, (1, .045, .016), .06; o = link(bpy.data.objects.new('alarm', l)); o.location = (at[0], at[1], at[2] - .10)
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view((0, 0, EYE), top=22, bottom=-16.5, width=width, height=high)
    if what in ('plate', 'shine'): L.all_round((0, 0, EYE), width, high, **PLATE)
    if what == 'around': L.all_round((-.3, 4.7, 1.35), width, high)
    if what == 'shine':  # How much of whoever stands on it the floor shows.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); e.inputs[0].default_value = (0, 0, 0, 1)
            if 'pool' in t.nodes: t.links.new(t.nodes['pool'].outputs[0], e.inputs[0])
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    shoot(out, samples)
