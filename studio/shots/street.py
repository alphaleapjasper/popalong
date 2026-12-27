"""The street of the fire station, for the book about the fire engine: the station with its tower, its forecourt, a road with houses, and the park on the other side.
X runs to the right along the road, Y away from the park towards the station, in metres. Every page has its own place to stand, its own hour, and looks its own way:
`PAGES`. In the picture the camera is at the origin and looks along +y, as always. src/film/street.ts has the same numbers. Nothing here is a scan or a photograph.
python3 studio/shots/street.py <out> <width> <height> <samples> --page=2 --sky=<sky.exr> [--plate|--around|--shine] [--crop=left,right,bottom,top] [--bare] [--light]"""
import math
import sys
from functools import cache
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airfield as A  # noqa: E402
import launch as L  # noqa: E402
from hall import ARG, beam, brick, drum, flat, glass, pipe, soft, steel, wood  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
#: Where the front of the station is, how wide it is, and its gates: the middle of each, and which one stands open.
FRONT, HALF, GATES, OPEN = 21.0, 11.0, (-7.0, 0.0, 7.0), 0
GATE = (4.3, 4.3, .75)  # How wide, how high at its sides, and how much higher in the middle.
YARD = (-12.6, 16.6)  # The forecourt, from side to side.
ROAD = (4.2, 11.2)
#: Where one stands on each page: right, ahead, which way one looks (to the right of north), how high one's eyes are; and where the sun is: to the right of what one looks at, and how high.
PAGES = {2: dict(at=(0, 0), way=0, dry=.10, pools=(), eye=1.35, sun=(-128, 30), power=11.5, tint=(1, .90, .76)), 3: dict(at=(1.5, 19.4), way=168, dry=.10, pools=(), eye=1.35, sun=(-52, 34), power=11.5, tint=(1, .92, .80)),
         4: dict(at=(-16.2, 13.6), way=90, dry=.10, pools=(), eye=7.4, sun=(120, 38), power=11.5, tint=(1, .92, .80), plate=dict(left=-58, right=58, bottom=-54, top=30), middle=(0, 2.6), tall=7.2),
         5: dict(at=(16.0, 2.9), way=-86, dry=.10, pools=(), eye=1.35, sun=(-42, 13), power=13.0, tint=(1, .64, .37), wet=((.2, 5.3, .9, .32), (-1.0, 4.35, .55, .22), (1.9, 6.6, .8, .30), (-.5, 7.6, .8, .3)), middle=(0, 5.5))}
PAGE = PAGES.get(int(ARG('page', '2')))
R = np.random.default_rng(5)


def group(name, make, at=(0, 0, 0), turn=0.0):
    """Everything that `make` builds hangs on one thing, and that is put where it belongs."""
    before = set(bpy.data.objects); make(); root = link(bpy.data.objects.new(name, None)); bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o not in before and o is not root and o.parent is None]: keep_world_parent(o, root)
    root.location = at; root.rotation_euler.z = turn; return root


def copy_of(root, at, turn=0.0, k=1.0):
    """The same once more, somewhere else."""
    bpy.context.view_layer.update(); inv = root.matrix_world.inverted(); m = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(k, 4)
    for o in root.children_recursive:
        if o.type == 'EMPTY' or o.hide_render: continue
        c = link(o.copy()); c.parent = None; c.matrix_world = m @ inv @ o.matrix_world


# --- what it is made of ---------------------------------------------------------------------------


@cache
def stone(name='stone', a=(.52, .47, .38), b=(.40, .36, .29)):
    n = Nodes(name); at = n.place(); c = n.mix(n.noise(at, 1.1, 8, .65, (.3, .7)), a, b); c = n.mix(n.maths('MULTIPLY', n.noise(n.place((1.5, 1.5, .2)), 1.0, 7, .6, (.5, .8)), .5), c, (.12, .11, .095)); return n.set(colour=c, rough=.86, normal=n.bump(n.noise(at, 30, 9, .75), .35, .006))


@cache
def plaster(name, colour):
    n = Nodes(name); at = n.place(); rain = n.noise(n.place((1.2, 1.2, .13)), 1.0, 7, .6, (.45, .8)); c = n.mix(n.maths('MULTIPLY', rain, .28), colour, tuple(q * .55 for q in colour)); return n.set(colour=c, rough=.88, normal=n.bump(n.noise(at, 22, 9, .7), .25, .006))


@cache
def tiles(name, a, b, wide=.24, high=.21):
    """A roof: every row lies on the one below it."""
    n = Nodes(name); at = n.place(); t = n.new('TexBrick'); n.link(at, t.inputs['Vector']); [setattr(t.inputs[k], 'default_value', v) for k, v in (('Scale', 1), ('Mortar Size', .006), ('Mortar Smooth', .3), ('Bias', 0), ('Brick Width', wide), ('Row Height', high))]; t.inputs['Color1'].default_value = (*a, 1); t.inputs['Color2'].default_value = (*b, 1); t.inputs['Mortar'].default_value = (*(q * .25 for q in a), 1)
    s = n.new('SeparateXYZ'); n.link(at, s.inputs[0]); step = n.maths('SUBTRACT', 1.0, n.maths('FRACT', n.maths('DIVIDE', s.outputs[1], high))); moss = n.noise(at, .8, 9, .7, (.52, .74)); c = n.mix(n.maths('MULTIPLY', n.noise(at, .5, 7, .6, (.35, .7)), .45), t.outputs[0], tuple(q * .45 for q in a)); c = n.mix(n.maths('MULTIPLY', moss, .5), c, (.075, .080, .040))
    return n.set(colour=c, rough=.82, normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', step, 1.0), n.maths('MULTIPLY', t.outputs['Fac'], -.7)), .9, .03))


def spots(n, low, pools, deep=.16):
    for x, y, w, d in pools: m = n.new('Mapping'); m.vector_type = 'TEXTURE'; m.inputs['Location'].default_value = (x, y, 0); m.inputs['Scale'].default_value = (w, d, 1); t = n.new('TexCoord'); n.link(t.outputs['Object'], m.inputs[0]); r = n.new('VectorMath'); r.operation = 'LENGTH'; n.link(m.outputs[0], r.inputs[0]); low = n.maths('SUBTRACT', low, n.ramp(r.outputs['Value'], 1.25, .1, 0, deep))
    return low


between = lambda n, v, a, b, e=.008: n.maths('MULTIPLY', n.ramp(v, a - e, a + e), n.ramp(v, b + e, b - e))


def forecourt(pools):
    """Large slabs of concrete that heavy wheels have polished, with yellow lines in front of the gates. Somebody has washed the engine here."""
    n = Nodes('forecourt'); at = n.place(); s = n.new('SeparateXYZ'); n.link(at, s.inputs[0]); x, y = s.outputs[0], s.outputs[1]; big, mid, fine = n.noise(at, .28, 8, .62, (.32, .70)), n.noise(at, 2.3, 9, .7), n.noise(at, 34, 8, .72)
    c = n.mix(big, (.30, .285, .255), (.205, .197, .180)); c = n.mix(n.maths('MULTIPLY', n.ramp(mid, .45, .7), .4), c, (.38, .36, .32)); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 95; n.link(at, v.inputs['Vector']); c = n.mix(n.maths('MULTIPLY', v.outputs['Color'], .16), c, (.12, .115, .105))
    # Joints between the slabs, filled with tar, and cracks at some of their corners.
    joint = lambda q, size, off: n.ramp(n.maths('ABSOLUTE', n.maths('SUBTRACT', n.maths('FRACT', n.maths('ADD', n.maths('DIVIDE', q, size), off)), .5)), .4965, .4985); lines = n.maths('MAXIMUM', joint(x, 3.5, .0), joint(y, 3.25, .22)); crack = n.new('TexVoronoi'); crack.feature = 'DISTANCE_TO_EDGE'; crack.inputs['Scale'].default_value = .17; w = n.new('Mix'); w.data_type = 'RGBA'; w.inputs[0].default_value = .10; q = n.new('TexNoise'); q.inputs['Scale'].default_value = 1.1; q.inputs['Detail'].default_value = 9; n.link(at, q.inputs[0]); n.link(at, w.inputs[6]).link(q.outputs[1], w.inputs[7]).link(w.outputs[2], crack.inputs[0]); broken = n.maths('MULTIPLY', n.ramp(crack.outputs[0], .0022, .0006), n.ramp(n.noise(at, .16, 3), .50, .56)); gap = n.maths('MAXIMUM', lines, broken); c = n.mix(n.maths('MULTIPLY', gap, .88), c, (.028, .027, .026))
    # Yellow boxes in front of the gates, that wheels have worn.
    worn = n.ramp(n.noise(at, 3.1, 11, .76), .66, .49); mark = 0
    for g in GATES: mark = n.maths('MAXIMUM', mark, n.maths('MULTIPLY', n.maths('MAXIMUM', between(n, x, g - 2.32, g - 2.18), between(n, x, g + 2.18, g + 2.32)), between(n, y, ROAD[1] + .5, FRONT - .3)))
    mark = n.maths('MAXIMUM', mark, n.maths('MULTIPLY', between(n, y, ROAD[1] + .42, ROAD[1] + .58), between(n, x, YARD[0] + .8, YARD[1] - .8))); c = n.mix(n.maths('MULTIPLY', mark, n.maths('MULTIPLY', worn, .85)), c, (.60, .39, .035))
    # Tyres, oil, and water.
    for g in GATES: tracks = n.maths('MAXIMUM', between(n, x, g - 1.22, g - .84, .12), between(n, x, g + .84, g + 1.22, .12)); c = n.mix(n.maths('MULTIPLY', n.maths('MULTIPLY', tracks, n.noise(n.place((3, .22, 1)), 1.0, 8, .7, (.35, .75))), .42), c, (.045, .043, .042))
    c = n.mix(n.maths('MULTIPLY', n.noise(at, .75, 6, .55, (.66, .78)), .6), c, (.045, .042, .038)); low = spots(n, n.maths('ADD', n.noise(at, .42, 6, .55), n.maths('ADD', n.maths('MULTIPLY', mid, .07), PAGE.get('dry', 0))), pools); pool, damp = n.ramp(low, .375, .345), n.ramp(low, .49, .37); pool.node.name = 'pool'; c = n.mix(n.maths('MULTIPLY', damp, .62), c, n.mix(.75, c, (.010, .011, .012))); rough = n.ramp(n.maths('ADD', pool, n.maths('MULTIPLY', damp, .22)), 0, 1.15, .80, .02)
    return n.set(colour=n.mix(pool, c, (.014, .015, .016)), rough=rough, normal=n.bump(n.maths('MULTIPLY', n.maths('SUBTRACT', 1.0, pool), n.maths('ADD', n.maths('MULTIPLY', fine, .5), n.maths('ADD', n.maths('MULTIPLY', gap, -1.6), n.maths('MULTIPLY', mid, .5)))), .55, .008), spec=.5)


def asphalt():
    n = Nodes('asphalt'); at = n.place(); s = n.new('SeparateXYZ'); n.link(at, s.inputs[0]); x, y = s.outputs[0], s.outputs[1]; mid, fine = n.noise(at, 1.1, 9, .7), n.noise(at, 60, 7, .7); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 120; n.link(at, v.inputs['Vector']); c = n.mix(n.noise(n.place((.10, .5, 1)), 1.0, 8, .65, (.35, .7)), (.078, .077, .077), (.125, .121, .115)); c = n.mix(n.maths('MULTIPLY', v.outputs['Color'], .42), c, (.23, .22, .205))
    # Mended here and there, with black seams.
    patch = n.maths('MULTIPLY', between(n, x, -9.5, -5.2), between(n, y, 8.2, 10.4)); patch = n.maths('MAXIMUM', patch, n.maths('MULTIPLY', between(n, x, 9.0, 11.2), between(n, y, 4.9, 7.3))); c = n.mix(n.maths('MULTIPLY', patch, .6), c, (.045, .045, .046)); m = (ROAD[0] + ROAD[1]) / 2; worn = n.ramp(n.noise(at, 4.2, 11, .76), .70, .47); dash = n.maths('MULTIPLY', between(n, y, m - .055, m + .055), n.ramp(n.maths('FRACT', n.maths('DIVIDE', n.maths('ADD', x, 1.0), 6.0)), .335, .33)); side = n.maths('MAXIMUM', between(n, y, ROAD[0] + .30, ROAD[0] + .40), between(n, y, ROAD[1] - .40, ROAD[1] - .30)); c = n.mix(n.maths('MULTIPLY', n.maths('MAXIMUM', dash, side), n.maths('MULTIPLY', worn, .9)), c, (.66, .65, .60))
    crack = n.new('TexVoronoi'); crack.feature = 'DISTANCE_TO_EDGE'; crack.inputs['Scale'].default_value = .33; w = n.new('Mix'); w.data_type = 'RGBA'; w.inputs[0].default_value = .14; q = n.new('TexNoise'); q.inputs['Scale'].default_value = 1.6; q.inputs['Detail'].default_value = 9; n.link(at, q.inputs[0]); n.link(at, w.inputs[6]).link(q.outputs[1], w.inputs[7]).link(w.outputs[2], crack.inputs[0]); gap = n.maths('MULTIPLY', n.ramp(crack.outputs[0], .0045, .0012), n.ramp(n.noise(at, .22, 3), .52, .58)); c = n.mix(n.maths('MULTIPLY', gap, .8), c, (.018, .018, .018))
    return n.set(colour=c, rough=n.ramp(n.noise(n.place((.12, 1.6, 1)), 1.0, 7, .6), .35, .7, .62, .90), normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', v.outputs['Distance'], .9), n.maths('ADD', n.maths('MULTIPLY', mid, .5), n.maths('MULTIPLY', gap, -2.0))), .75, .006), spec=.4)


def slabs(name='slabs', size=.60):
    n = Nodes(name); at = n.place(); t = n.new('TexBrick'); n.link(at, t.inputs['Vector']); [setattr(t.inputs[k], 'default_value', v) for k, v in (('Scale', 1), ('Mortar Size', .005), ('Mortar Smooth', .2), ('Bias', 0), ('Brick Width', size), ('Row Height', size * .75))]; t.inputs['Color1'].default_value = (.30, .285, .25, 1); t.inputs['Color2'].default_value = (.225, .215, .195, 1); t.inputs['Mortar'].default_value = (.055, .055, .035, 1)
    c = n.mix(n.maths('MULTIPLY', n.noise(at, .9, 9, .68, (.4, .72)), .5), t.outputs[0], (.125, .118, .10)); c = n.mix(n.noise(at, 13, 5, .5, (.70, .73)), c, (.055, .052, .048))
    if 'wet' in PAGE:  # Water from the hoses: puddles where the stones have sunk, and damp all round them. Where they are is seen from the camera.
        a = math.radians(PAGE['way']); low = n.maths('ADD', n.maths('MULTIPLY', n.noise(at, 1.6, 8, .62), 1.35), -.02)
        for x, y, w, d in PAGE['wet']: m = n.new('Mapping'); m.vector_type = 'TEXTURE'; m.inputs['Location'].default_value = (PAGE['at'][0] + x * math.cos(a) + y * math.sin(a), PAGE['at'][1] - x * math.sin(a) + y * math.cos(a), 0); m.inputs['Rotation'].default_value[2] = -a; m.inputs['Scale'].default_value = (w, d, 1); q = n.new('TexCoord'); n.link(q.outputs['Object'], m.inputs[0]); r = n.new('VectorMath'); r.operation = 'LENGTH'; n.link(m.outputs[0], r.inputs[0]); low = n.maths('SUBTRACT', low, n.ramp(r.outputs['Value'], 1.5, .1, 0, .34))
        low = n.maths('ADD', low, n.maths('MULTIPLY', t.outputs['Fac'], -.03)); pool, damp = n.ramp(low, .385, .355), n.ramp(low, .62, .40); pool.node.name = 'pool'; c = n.mix(n.maths('MULTIPLY', damp, .60), c, n.mix(.78, c, (.012, .012, .012))); c = n.mix(pool, c, (.014, .014, .015)); return n.set(colour=c, rough=n.ramp(n.maths('ADD', pool, n.maths('MULTIPLY', damp, .30)), 0, 1.15, .80, .02), normal=n.bump(n.maths('MULTIPLY', n.maths('SUBTRACT', 1.0, pool), n.maths('ADD', n.maths('MULTIPLY', t.outputs['Fac'], -1.4), n.maths('MULTIPLY', n.noise(at, 28, 8, .72), .6))), .6, .006), spec=.5)
    return n.set(colour=c, rough=.84, normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', t.outputs['Fac'], -1.4), n.maths('MULTIPLY', n.noise(at, 28, 8, .72), .6)), .6, .006))


def gravel(name='gravel'):
    n = Nodes(name); at = n.place(); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 62; n.link(at, v.inputs['Vector']); c = n.mix(v.outputs['Color'], (.40, .33, .23), (.24, .195, .14)); c = n.mix(n.maths('MULTIPLY', n.noise(at, .6, 8, .65, (.35, .7)), .5), c, (.17, .13, .09)); return n.set(colour=c, rough=.93, normal=n.bump(n.maths('SUBTRACT', 1.0, v.outputs['Distance']), .8, .008))


# --- the station ----------------------------------------------------------------------------------


def arch(w, h, rise, out=0.0, many=28):
    """The line of an opening with a flat arch on top, from its left foot to its right one."""
    r = (w * w / 4 + rise * rise) / (2 * rise); a = math.asin(w / 2 / r); return [(-w / 2 - out, 0), *(((r + out) * math.sin(t), h + rise - r + (r + out) * math.cos(t)) for t in np.linspace(-a, a, many)), (w / 2 + out, 0)]


def solid(name, line, y0, y1, mat, inner=None):
    """An outline in x and z, as thick as from y0 to y1. With `inner` only the band between the two."""
    m = bmesh.new()
    if inner is None: a = [m.verts.new((x, y0, z)) for x, z in line]; b = [m.verts.new((x, y1, z)) for x, z in line]; n = len(line); m.faces.new(a); m.faces.new(b[::-1]); [m.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n])) for i in range(n)]
    else:
        rows = [[m.verts.new((x, y, z)) for x, z in q] for q, y in ((line, y0), (inner, y0), (inner, y1), (line, y1))]; n = len(line)
        for k in range(4):
            p, q = rows[k], rows[(k + 1) % 4]; [m.faces.new((p[i], p[i + 1], q[i + 1], q[i])) for i in range(n - 1)]
        [m.faces.new([rows[k][i] for k in range(4)]) for i in (0, n - 1)]
    bmesh.ops.recalc_face_normals(m, faces=m.faces); return mesh_of(name, m, mat)


def sash(x, y, z, w, h, frame, panes=(2, 4), lit=None, curtain=None):
    """A window in a wall that looks towards -y: a frame, bars, glass, and something behind it."""
    [soft(box('jamb', (x + s * (w / 2 - .035), y - .02, z), (.07, .12, h), frame), .006) for s in (-1, 1)]; [soft(box('rail', (x, y - .02, z + s * (h / 2 - .035)), (w, .12, .07), frame), .006) for s in (-1, 1)]; box('meet', (x, y - .035, z), (w, .06, .055), frame)
    [box('bar', (x - w / 2 + w * i / panes[0], y - .02, z), (.024, .035, h), frame) for i in range(1, panes[0])]; [box('bar', (x, y - .02, z - h / 2 + h * i / panes[1]), (w, .035, .024), frame) for i in range(1, panes[1])]; box('pane', (x, y - .010, z), (w, .006, h), glass('housepane', (.55, .60, .60))); box('dark', (x, y + .34, z), (w * 1.2, .02, h * 1.1), lit or painted('room', (.035, .030, .026), .9))
    if curtain: [box('curtain', (x + s * w * .36, y + .07, z), (w * .24, .03, h), curtain) for s in (-1, 1)]


def station():
    red = brick('station', (.33, .070, .034), (.22, .046, .026), (.36, .32, .26), old=.9); trim, dark = stone(), brick('plinth', (.12, .075, .062), (.095, .062, .054), (.18, .17, .15)); gate = steel('gate', (.36, .010, .008), .24, (.72, .80)); iron, brass, cream = steel('iron', (.028, .032, .032), .42), painted('brass', (.78, .54, .20), .2, 1.0), painted('sashpaint', (.72, .69, .60), .4); w, h, rise = GATE; top = 9.6; deep = 13.0
    front = box('front', (0, .22, top / 2), (2 * HALF, .44, top), red)
    def cut(shape): shape.hide_render = True; q = front.modifiers.new('cut', 'BOOLEAN'); q.object, q.solver = shape, 'EXACT'  # noqa: E306
    for g in GATES: c = solid('cut', arch(w, h, rise), -.5, 1.0, red); c.location.x = g; cut(c)
    windows = [-9.2, -6.9, -4.6, -2.3, 0, 2.3, 4.6, 6.9, 9.2]
    for x in windows: cut(box('cut', (x, .2, 7.75), (1.25, 1.2, 2.1), red))
    # Stone: round the gates, a band with the name of the house, sills, lintels and a cornice.
    for g in GATES:
        line, wide = arch(w, h, rise), arch(w, h, rise, .34); o = solid('surround', wide, -.07, .10, trim, inner=line); o.location.x = g; soft(o, .014); k = soft(box('key', (g, -.05, h + rise + .20), (.40, .20, .62), trim), .02)
        for s in (-1, 1): soft(box('foot', (g + s * (w / 2 + .17), -.06, .35), (.46, .26, .70), trim), .02); b = drum('guard', (g + s * (w / 2 + .12), -.42, .42), .085, .84, painted('guard', (.62, .60, .55), .5)); [drum('guardring', (g + s * (w / 2 + .12), -.42, z), .088, .10, painted('guardred', (.50, .02, .014), .4)) for z in (.32, .62)]
    soft(box('band', (0, -.04, 5.93), (2 * HALF + .06, .16, .78), trim), .012); soft(box('bandtop', (0, -.09, 6.36), (2 * HALF + .16, .28, .10), trim), .02); soft(box('bandlow', (0, -.07, 5.51), (2 * HALF + .12, .22, .08), trim), .02)
    c = bpy.data.curves.new('name', 'FONT'); c.body = 'FIRE STATION'; c.size, c.extrude, c.bevel_depth, c.align_x, c.align_y, c.space_character = .62, .035, .006, 'CENTER', 'CENTER', 1.35; c.materials.append(steel('letters', (.30, .016, .012), .3, (.8, .9))); o = link(bpy.data.objects.new('name', c)); o.location = (0, -.15, 5.93); o.rotation_euler.x = math.pi / 2
    for x in windows: sash(x, .20, 7.75, 1.25, 2.1, cream, curtain=plaster('curtain', (.55, .50, .42)) if abs(x) < 5 else None); soft(box('sill', (x, -.06, 6.64), (1.55, .30, .11), trim), .015); solid('lintel', [(-.80, 0), (.80, 0), (.90, .34), (-.90, .34)], -.05, .1, trim).location = (x, 0, 8.82)
    for z, o, t in ((9.45, .16, .14), (9.62, .32, .16), (9.79, .42, .10)): soft(box('cornice', (0, .1, z), (2 * HALF + 2 * o, .5 + 2 * o - .2, t), trim), .02)
    [box('tooth', (x, -.16, 9.51), (.12, .16, .12), trim) for x in np.arange(-HALF + .1, HALF, .30)]; box('parapet', (0, .3, 10.2), (2 * HALF, .3, .76), red); soft(box('coping', (0, .3, 10.62), (2 * HALF + .2, .46, .10), trim), .02)
    for s, a, b in ((-1, -HALF, GATES[0] - w / 2 - .34), (1, GATES[2] + w / 2 + .34, HALF), (0, GATES[0] + w / 2 + .34, GATES[1] - w / 2 - .34), (0, GATES[1] + w / 2 + .34, GATES[2] - w / 2 - .34)): box('plinth', ((a + b) / 2, -.02, .42), (b - a, .12, .84), dark); soft(box('plinthtop', ((a + b) / 2, -.03, .87), (b - a, .16, .08), trim), .012)
    # The gates themselves: four leaves each, with windows. One stands open, folded against its sides.
    for k, g in enumerate(GATES):
        def leaf(at, turn):  # noqa: E306
            lw = w / 4 - .012; parts = [soft(box('leaf', (0, 0, 2.28), (lw, .055, 4.52), gate), .004)]; [parts.append(soft(box('leafstile', (s * (lw / 2 - .06), -.035, 2.28), (.12, .03, 4.52), gate), .004)) for s in (-1, 1)]; [parts.append(soft(box('leafrail', (0, -.033, z), (lw - .02, .030, t), gate), .004)) for z, t in ((.14, .26), (1.55, .16), (2.70, .14), (4.42, .24))]
            parts += [box('leafpane', (0, -.030, 3.55), (lw - .24, .012, 1.52), glass('gatepane', (.35, .40, .40))), box('leafdark', (0, -.026, 3.55), (lw - .24, .004, 1.52), painted('gatedark', (.018, .018, .018), .4))]; [parts.append(box('leafbar', (0, -.036, z), (lw - .2, .022, .03), gate)) for z in (3.17, 3.55, 3.93)]; parts.append(box('leafbar', (0, -.036, 3.55), (.03, .022, 1.5), gate)); [parts.append(soft(box('hinge', (lw / 2 - .13, -.055, z), (.26, .016, .06), iron), .004)) for z in (.5, 2.1, 3.9)]; m = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z')
            for o in parts: o.matrix_world = m @ Matrix.Translation(o.location)
        if k != OPEN:
            [leaf((g - w / 2 + w / 4 * (i + .5), .17, .02), 0) for i in range(4)]; box('fan', (g, .22, h + .36), (w, .05, .76), painted('gatedark', (.018, .018, .018), .4)); [pipe('handle', [(g + s * .09, .06, 1.05), (g + s * .09, .02, 1.08), (g + s * .09, .02, 1.42), (g + s * .09, .06, 1.45)], .014, brass) for s in (-1, 1)]
        else:
            for s in (-1, 1): [leaf((g + s * (w / 2 + .02 + .07 * i), -.06 - w / 8, .02), s * math.radians(90 + 4 * i)) for i in range(2)]
    # Lamps on brackets between the gates, and a pipe down each corner.
    for x in (-3.5, 3.5): pipe('bracket', [(x, 0, 4.72), (x, -.30, 4.80), (x, -.42, 4.72), (x, -.42, 4.62)], .018, iron); drum('cap', (x, -.42, 4.60), .13, .05, iron); ball('globe', (x, -.42, 4.44), .15, glowing('globe', (1, .86, .62), 1.4))
    for x in (-HALF + .18, HALF - .18): pipe('downpipe', [(x, -.09, .1), (x, -.09, 9.3)], .055, iron); [box('clip', (x, -.05, z), (.16, .1, .05), iron) for z in np.arange(1, 9.3, 1.8)]
    # Behind the open gate: a hall that goes right through the house. The engine comes in at the back.
    hall = plaster('inhall', (.44, .42, .37)); g = GATES[OPEN]; [box('hallwall', (g + s * 3.2, deep / 2 + .4, 2.6), (.2, deep, 5.2), hall) for s in (-1, 1)]; box('hallroof', (g, deep / 2 + .4, 5.25), (6.6, deep, .1), hall); [box('hallbeam', (g, y, 5.05), (6.4, .16, .30), gate) for y in (3, 6, 9, 12)]; [soft(box('halllamp', (g + dx, y, 4.92), (.2, 1.3, .06), glowing('tube', (1, .88, .70), 14)), .01) for y in (2.2, 5.2, 8.2) for dx in (-1.6, 1.6)]; [box('hallback', (g + s * 2.75, deep + .3, 2.6), (.9, .2, 5.2), red) for s in (-1, 1)]; box('hallbacktop', (g, deep + .3, 4.9), (4.6, .2, .7), red); plane('hallfloor', g - 3.2, g + 3.2, .3, deep + .4, painted('hallfloor', (.16, .155, .145), .35), .012)
    # The rest of the house, and its roof.
    [box('side', (s * (HALF - .2), deep / 2 + .3, top / 2), (.4, deep, top), red) for s in (-1, 1)]; box('back', (3.6, deep + .2, top / 2), (2 * HALF - 7.2, .4, top), red); box('backtop', (g, deep + .2, 7.4), (7.2, .4, 4.4), red); slate = tiles('slate', (.085, .092, .105), (.115, .122, .135), .30, .20)
    for s in (0, 1): long = math.hypot(deep / 2 + .2, 2.6); o = box('roof', (0, .6 + deep / 4 + s * deep / 2, 9.85 + 1.3), (2 * HALF - .4, long, .12), slate); o.rotation_euler = (math.atan2(2.6, deep / 2) * (1 if s == 0 else -1), 0, 0)
    [box('gable', (s * (HALF - .4), .3 + deep / 2, 10.4), (.3, deep - 3, 1.4), red) for s in (-1, 1)]; [(box('stack', (x, 6.8, 12.8), (.9, .62, 2.2), red), soft(box('stacktop', (x, 6.8, 13.95), (1.06, .78, .16), trim), .02), [drum('pot', (x + dx, 6.8, 14.25), .11, .46, painted('pot', (.42, .17, .09), .8)) for dx in (-.24, .24)]) for x in (-7.5, 6.2)]
    tower(red, trim, iron)


def tower(red, trim, iron):
    """Where wet hoses hang to dry, and where somebody used to look out for smoke."""
    x, y, w, top = HALF + 1.95, 2.1, 3.9, 17.4; o = box('tower', (x, y, top / 2), (w, w, top), red)
    for z in (13.9,):
        for turn in (0, math.pi / 2): c = solid('cut', arch(1.5, 2.1, .5), -4, 4, red); c.location, c.rotation_euler.z, c.hide_render = (x, y, z), turn, True; q = o.modifiers.new('cut', 'BOOLEAN'); q.object, q.solver = c, 'EXACT'
    c = box('cut', (x, y, 15), (w - .7, w - .7, 3.6), red); c.hide_render = True; q = o.modifiers.new('hollow', 'BOOLEAN'); q.object, q.solver = c, 'EXACT'; o = solid('surround', arch(1.5, 2.1, .5, .22), -.06, .08, trim, inner=arch(1.5, 2.1, .5)); o.location = (x, y - w / 2, 13.9)
    for z, out, t in ((5.93, .04, .78), (10.6, .10, .16), (13.4, .08, .22), (17.3, .20, .18), (17.5, .34, .16)): soft(box('towerband', (x, y, z), (w + 2 * out, w + 2 * out, t), trim), .02)
    for z in (3.2, 8.3): soft(box('slit', (x, y - w / 2 - .03, z), (.75, .12, 1.7), trim), .015); box('slitpane', (x, y - w / 2 - .095, z), (.50, .01, 1.42), glass('gatepane', (.35, .40, .40))); box('slitdark', (x, y - w / 2 - .092, z), (.50, .004, 1.42), painted('gatedark', (.018, .018, .018), .4))
    [soft(box('quoin', (x + s * (w / 2 + .03 - q / 2), y - w / 2 - .03 + q / 2, z), (q, q, .30), trim), .015) for s in (-1, 1) for i, z in enumerate(np.arange(.3, 13.2, .42)) if not 5.4 < z < 6.5 and not 10.3 < z < 10.8 for q in ((.46 if i % 2 else .34),)]
    # A clock. It is a quarter to nine.
    up = Matrix.Rotation(math.pi / 2, 3, 'X'); f = y - w / 2; drum('dialrim', (x, f - .05, 12.0), .98, .14, trim, up, 72); drum('dial', (x, f - .12, 12.0), .84, .03, painted('dial', (.80, .77, .68), .35), up, 72); a = [t * math.pi / 6 for t in range(12)]
    for i, t in enumerate(a): o = box('mark', (x + math.sin(t) * .70, f - .145, 12.0 + math.cos(t) * .70), (.05 if i % 3 else .08, .012, .16), iron); o.rotation_euler.y = t
    for t, long, wide in ((math.radians(262), .42, .07), (math.radians(270), .64, .05)): o = box('hand', (x + math.sin(t) * long * .42, f - .16, 12.0 + math.cos(t) * long * .42), (wide, .012, long), iron); o.rotation_euler.y = t
    copper = Nodes('copper'); at = copper.place(); copper = copper.set(colour=copper.mix(copper.noise(copper.place((3, 3, .4)), 1.0, 8, .65, (.35, .7)), (.16, .33, .26), (.10, .20, .165)), rough=.6); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=4, radius1=(w / 2 + .42) * math.sqrt(2), radius2=.04, depth=2.6, matrix=Matrix.Rotation(math.pi / 4, 4, 'Z')); o = mesh_of('spire', m, copper); o.location = (x, y, 18.85); pipe('vane', [(x, y, 20.0), (x, y, 21.7)], .03, iron); ball('vaneball', (x, y, 20.7), .10, painted('brass', (.78, .54, .20), .2, 1.0)); box('arrow', (x, y, 21.3), (1.0, .015, .07), iron)


# --- houses ---------------------------------------------------------------------------------------


KINDS = (('plaster', (.74, .66, .50)), ('plaster', (.60, .70, .68)), ('brick', (.40, .13, .075)), ('plaster', (.78, .50, .36)), ('plaster', (.76, .74, .68)), ('brick', (.46, .24, .13)), ('plaster', (.52, .60, .72)))
ROOFS = (((.34, .115, .06), (.42, .16, .085)), ((.10, .105, .115), (.13, .135, .145)), ((.27, .105, .065), (.20, .080, .052)))
DOORS = ((.030, .10, .20), (.32, .025, .02), (.035, .14, .08), (.50, .30, .04), (.05, .05, .055))


def house(i, w=7.4, d=8.6, high=5.6):
    """A house for one family, with its front at y = 0."""
    r = np.random.default_rng(40 + i); kind, colour = KINDS[i % len(KINDS)]; wall = plaster(f'house{i}', colour) if kind == 'plaster' else brick(f'house{i}', colour, tuple(q * .75 for q in colour), (.42, .39, .33), old=.6); trim = painted('housetrim', (.76, .74, .68), .5); a, b = ROOFS[i % 3]; roof = tiles(f'roof{i % 3}', a, b); rise = r.uniform(2.6, 3.4)
    box('wall', (0, d / 2, high / 2), (w, d, high), wall); box('base', (0, d / 2 - .02, .22), (w + .06, d + .06, .44), stone()); long = math.hypot(d / 2 + .45, rise * (d / 2 + .45) / (d / 2))
    for s in (-1, 1): o = box('roof', (0, d / 2 + s * (d / 4 + .20), high + rise / 2 - .05), (w + .5, long, .13), roof); o.rotation_euler = ((-1 if s > 0 else 1) * math.atan2(rise, d / 2), 0, 0)
    for s in (-1, 1): o = solid('gable', [(-d / 2, 0), (d / 2, 0), (0, rise)], -.12, .12, wall); o.location, o.rotation_euler.z = (s * (w / 2 - .12), d / 2, high), math.pi / 2
    box('ridge', (0, d / 2, high + rise + .03), (w + .5, .20, .12), painted('ridge', tuple(q * .7 for q in a), .8)); box('gutter', (0, -.42, high - .16), (w + .4, .12, .10), painted('gutter', (.60, .58, .52), .5)); many = 3 if w > 6.5 else 2; xs = [(-w / 2 + w * (k + .5) / many) for k in range(many)]; at = int(r.integers(many)); curtain = plaster(f'curtain{i % 3}', ((.62, .56, .46), (.55, .30, .24), (.42, .50, .56))[i % 3])
    for k, x in enumerate(xs):
        sash(x, -.03, high * .76, 1.05, 1.45, trim, (2, 2), curtain=curtain); soft(box('sill', (x, -.12, high * .76 - .80), (1.25, .26, .08), trim), .01); box('sur', (x, -.012, high * .76), (1.29, .03, 1.69), trim)
        if k == at: soft(box('door', (x, -.05, 1.33), (.95, .08, 2.1), painted(f'door{i % 5}', DOORS[i % 5], .25)), .008); box('doorsur', (x, -.012, 1.42), (1.25, .05, 2.42), trim); [soft(box('step', (x, -.30 - .28 * q, .20 - .13 * q), (1.5, .60, .13), stone()), .012) for q in (0, 1)]; ball('knob', (x + .34, -.12, 1.30), .035, painted('brass', (.78, .54, .20), .2, 1.0)); [soft(box('panel', (x + dx, -.095, z), (.32, .012, zz), painted(f'door{i % 5}', DOORS[i % 5], .25)), .004) for dx in (-.21, .21) for z, zz in ((.85, .70), (1.85, .75))]; soft(box('hood', (x, -.30, 2.72), (1.5, .62, .10), trim), .012)
        else: sash(x, -.03, 1.65, 1.35, 1.55, trim, (3, 2), curtain=curtain); soft(box('sill', (x, -.12, .82), (1.55, .26, .08), trim), .01); box('sur', (x, -.012, 1.65), (1.59, .03, 1.79), trim)
    box('chimney', (w * .30, d * .5, high + rise + .35), (.95, .55, 1.6), brick('chimneys', (.36, .13, .08), (.28, .10, .06), (.40, .36, .31))); [drum('pot', (w * .30 + dx, d * .5, high + rise + 1.35), .10, .42, painted('pot', (.42, .17, .09), .8)) for dx in (-.22, .22)]


def rows():
    """Houses along the street on both sides, and behind the park."""
    kinds = [group(f'house{i}', lambda i=i: house(i), (0, 0, -300)) for i in range(7)]; k = 0
    for y, turn, spans in ((22.5, 0, ((-104, -31.5), (24.5, 104))), (-46, math.pi, ((-90, 96),)), (62, 0, ((-90, 90),))):
        for a, b in spans:
            x = a
            while x < b: copy_of(kinds[(k * 3 + int(R.integers(2))) % 7], (x + 3.7, y + R.uniform(-.5, .8), 0), turn, R.uniform(.96, 1.05)); x += 7.4 + (0 if R.random() < .6 else R.uniform(1.2, 4.5)); k += 1


# --- what grows -----------------------------------------------------------------------------------


def lawn(x0, x1, y0, y1, eye, near=26, thick=1.0, seed=1, tall=.055):
    """Short grass, thick where one is close to it."""
    r = np.random.default_rng(seed); a, b = np.array(eye); area = (x1 - x0) * (y1 - y0); n = int(min(area * 5200, 2600000) * thick); x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); d = np.hypot(x - a, y - b); keep = r.uniform(0, 1, n) < np.clip((5.0 / np.maximum(d, 3)) ** 1.55, 0, 1) * (d < 70); x, y, d = x[keep], y[keep], d[keep]; n = len(x)
    wide = .0021 * np.clip(d / 5, 1, 9); clump = A.rough(x, y, .5, 8 + seed); high = tall * r.uniform(.55, 1.35, n) * (1 + .35 * clump) * np.clip(1 + (d - 10) / 60, 1, 1.5); dry = np.clip(.14 + .22 * A.rough(x, y, 4, 12) + r.normal(0, .14, n), 0, 1)[:, None]; k = r.uniform(0, 1, n)[:, None] ** 1.5; colour = (A.GREEN * 1.35 * (1 - k) + A.OLIVE * 1.2 * k) * (1 - dry) + A.STRAW * dry * .9; stripe = np.sign(np.sin(x * 6.283 / 1.7 + .4))[:, None]; colour = colour * (1 + .07 * stripe) * r.uniform(.75, 1.25, n)[:, None]
    v, f, c = A.blades(x, y, high, wide * r.uniform(.6, 1.5, n), colour, 21 + seed, .5, 3 if near else 2); link(A.many('lawn', v, f, A.living('lawn', .5), c))


@cache
def turf():
    n = Nodes('turf'); at = n.place(); c = n.mix(n.noise(at, 2.2, 9, .7, (.3, .7)), (.052, .078, .020), (.088, .098, .030)); c = n.mix(n.maths('MULTIPLY', n.noise(at, .12, 6, .6, (.4, .7)), .6), c, (.040, .062, .016)); return n.set(colour=c, rough=.95, normal=n.bump(n.noise(at, 26, 9, .8), .9, .03), spec=.1)


@cache
def trees(): return dict(big=[A.tree(f'big{i}', 11.5, 300 + i, 'oak', 62000) for i in range(3)], small=[A.tree(f'small{i}', 6.4, 320 + i, 'oak', 30000) for i in range(3)], bush=[A.tree(f'shrub{i}', 1.5, 340 + i, 'bush', 9000) for i in range(3)])


def hedge(x0, y0, x1, y1, high=1.05, seed=3):
    """Clipped by somebody who is proud of it."""
    r = np.random.default_rng(seed); a, b = np.array((x0, y0), float), np.array((x1, y1), float); long = np.linalg.norm(b - a); d = (b - a) / long; s = np.array((d[1], -d[0])); n = int(long * 7000); t, deep = r.uniform(0, long, n), .32; face = r.integers(0, 3, n); u = np.where(face == 0, r.uniform(-deep, deep, n), np.where(face == 1, deep, -deep)) + r.normal(0, .028, n); z = np.where(face == 0, high + r.normal(0, .022, n), r.uniform(.05, high, n)); p = a + d * t[:, None] + s * u[:, None]; at = np.stack([p[:, 0], p[:, 1], z + .02 * np.sin(t * 2.1)], 1)
    nrm = np.where(face[:, None] == 0, np.array((0, 0, 1.0)), np.concatenate([s * np.sign(u)[:, None], np.zeros((n, 1))], 1)) * .9 + r.normal(0, .55, (n, 3)); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; e = np.cross(nrm, r.normal(size=(n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(nrm, e); w = r.uniform(.013, .024, n)[:, None]; q = np.stack([at - e * w, at + g * w * .7, at + e * w, at - g * w * .7], 1).reshape(-1, 3); tone = np.array((.045, .078, .020)) * r.uniform(.6, 1.45, n)[:, None]; link(A.many('hedge', q, np.arange(n * 4).reshape(-1, 4), A.living('hedge', .3, .5), np.repeat(tone, 4, 0))); o = box('hedgeheart', ((x0 + x1) / 2, (y0 + y1) / 2, high / 2 - .03), (long, deep * 2 - .06, high - .06), painted('heart', (.018, .026, .010), .95)); o.rotation_euler.z = math.atan2(d[1], d[0])


def bed(x, y, w, d, seed=1):
    """Flowers in a box of stone."""
    r = np.random.default_rng(seed); [soft(box('trough', (x + dx, y + dy, .22), (ww, dd, .44), stone()), .02) for dx, dy, ww, dd in ((0, -d / 2, w, .09), (0, d / 2, w, .09), (-w / 2, 0, .09, d), (w / 2, 0, .09, d))]; box('soil', (x, y, .18), (w - .1, d - .1, .36), painted('soil', (.045, .030, .020), .95)); n = int(w * d * 900); px, py = r.uniform(-w / 2 + .08, w / 2 - .08, n), r.uniform(-d / 2 + .08, d / 2 - .08, n); h = r.uniform(.10, .26, n); green = A.living('bedleaf', .4)
    v, f, c = A.blades(x + px, y + py, h, np.full(n, .011), np.array((.05, .095, .022)) * r.uniform(.7, 1.4, n)[:, None], seed + 5, .8, 3); o = link(A.many('bedgreen', v, f, green, c)); o.location.z = .36; m = int(w * d * 130); px, py = r.uniform(-w / 2 + .06, w / 2 - .06, m), r.uniform(-d / 2 + .06, d / 2 - .06, m); z = .36 + r.uniform(.15, .28, m); kinds = np.array(((.72, .030, .022), (.80, .42, .02), (.78, .74, .66), (.55, .06, .20))); tone = kinds[r.integers(0, 4, m)]; vs, cs = [], []
    for j in range(6): a = j * math.pi / 3 + r.uniform(0, 6.28, m) * (j == 0); q = np.stack([np.cos(a), np.sin(a), np.full(m, .35)], 1) * .030; s = np.stack([-np.sin(a), np.cos(a), np.zeros(m)], 1) * .014; o_ = np.stack([x + px, y + py, z], 1); vs.append(np.stack([o_, o_ + q * .55 + s, o_ + q, o_ + q * .55 - s], 1)); cs.append(np.repeat(tone[:, None], 4, 1) * r.uniform(.8, 1.15, (m, 1, 1)))
    v = np.concatenate(vs).reshape(-1, 3); link(A.many('blossom', v, np.arange(len(v)).reshape(-1, 4), A.living('blossom', .5, .5), np.concatenate(cs).reshape(-1, 3)))


# --- the street -----------------------------------------------------------------------------------


def ground(eye):
    plane('land', -900, 900, -900, 900, turf(), -.03); plane('road', -260, 260, *ROAD, asphalt(), 0); plane('yard', *YARD, ROAD[1], FRONT + .4, forecourt(PAGE.get('pools', ((1.8, 13.4, 1.5, .7), (-3.4, 15.2, 1.2, .6), (6.5, 12.6, 1.0, .5), (-1.0, 12.0, 1.3, .32)))), .004); walk = slabs(); [plane('walk', a, b, y0, y1, walk, .11) for a, b, y0, y1 in ((-260, 260, 1.2, ROAD[0] - .14), (-260, YARD[0] - 1.2, ROAD[1] + .14, ROAD[1] + 2.4), (YARD[1] + 1.2, 260, ROAD[1] + .14, ROAD[1] + 2.4))]
    m = bmesh.new(); r = np.random.default_rng(3)  # Kerbstones. They go down where the engine comes out.
    for y, spans in ((ROAD[0] - .07, ((-60, 60),)), (ROAD[1] + .07, ((-60, YARD[0] - 1.2), (YARD[1] + 1.2, 60)))):
        for a, b in spans:
            x = a
            while x < b: w = r.uniform(.86, .96); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((x + w / 2, y + r.normal() * .003, .035 + r.normal() * .002)) @ Matrix.Diagonal((w - .010, .14, .16, 1))); x += w
    o = mesh_of('kerb', m, stone('kerbstone', (.36, .34, .30), (.27, .255, .225))); soft(o, .012); [box('kerbend', (x, ROAD[1] + 1.2, .05), (.14, 2.3, .13), stone('kerbstone', (.36, .34, .30), (.27, .255, .225))) for x in (YARD[0] - 1.13, YARD[1] + 1.13)]
    for x in (-9.5, 8.3): [box('drain', (x, ROAD[0] + .22 + .035 * i, .003), (.42, .018, .008), painted('drain', (.05, .05, .05), .5, .7)) for i in range(8)]
    lawn(-34, YARD[0] - 1.25, ROAD[1] + 2.45, 22, eye, seed=1); lawn(-40, 40, -24, 1.15, eye, seed=2)


def lamp_post(x, y, side=1):
    iron = steel('lampiron', (.030, .055, .045), .35); [drum('foot', (x, y, z), r, h, iron) for z, r, h in ((.12, .14, .24), (.40, .095, .34), (.62, .12, .06))]; pipe('post', [(x, y, .5), (x, y, 4.3)], .045, iron); pipe('arm', [(x, y, 4.1), (x, y, 4.5)], .06, iron); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=.13, radius2=.21, depth=.42); o = mesh_of('lantern', m, glass('lantern', (.86, .88, .82))); o.location = (x, y, 4.75); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=.26, radius2=.05, depth=.22); o = mesh_of('hat', m, iron); o.location = (x, y, 5.07); ball('bulb', (x, y, 4.75), .06, glowing('street', (1, .85, .6), 3)); [pipe('rib', [(x + .13 * math.cos(a), y + .13 * math.sin(a), 4.54), (x + .21 * math.cos(a), y + .21 * math.sin(a), 4.96)], .009, iron) for a in np.arange(8) * math.pi / 4 + math.pi / 8]


def hydrant(x, y):
    red, brass = steel('hydrant', (.50, .020, .014), .28, (.74, .82)), painted('brass', (.78, .54, .20), .2, 1.0); [drum('h', (x, y, z), r, h, red) for z, r, h in ((.03, .16, .06), (.33, .10, .56), (.10, .125, .07), (.60, .135, .05), (.66, .11, .09))]; ball('dome', (x, y, .70), .105, red); drum('nut', (x, y, .82), .028, .06, brass); side = Matrix.Rotation(math.pi / 2, 3, 'Y'); drum('arm', (x, y, .46), .052, .34, red, side); [drum('cap', (x + s * .175, y, .46), .062, .05, brass, side) for s in (-1, 1)]; drum('mouth', (x, y - .13, .46), .066, .14, red, Matrix.Rotation(math.pi / 2, 3, 'X')); drum('mouthcap', (x, y - .21, .46), .076, .05, brass, Matrix.Rotation(math.pi / 2, 3, 'X'))


def furniture():
    for x, y in ((-15.2, 12.4), (19.6, 12.4), (-31, 12.4), (36, 12.4), (-52, 12.4), (56, 12.4), (-23, 2.0), (27, 2.0)): lamp_post(x, y)
    hydrant(-9.8, 3.55); bed(-11.6, FRONT - 1.0, 1.7, .8, 2); bed(3.5, FRONT - .75, 1.5, .7, 3); bed(-3.5, FRONT - .75, 1.5, .7, 4)
    # A red flag with a white edge, on a pole of its own.
    x, y = -12.2, 17.5; pipe('flagpole', [(x, y, 0), (x, y, 9.4)], .045, painted('flagpole', (.74, .73, .70), .35)); ball('flagball', (x, y, 9.45), .09, painted('brass', (.78, .54, .20), .2, 1.0)); drum('flagfoot', (x, y, .15), .28, .30, stone())
    v = [(x + .05 + 2.1 * u, y + (.05 + .20 * u) * math.sin(u * 7.5 + w * .7), 9.2 - 1.25 * w - .10 * u * u) for w in np.linspace(0, 1, 14) for u in np.linspace(0, 1, 40)]; f = [(j * 40 + i, j * 40 + i + 1, (j + 1) * 40 + i + 1, (j + 1) * 40 + i) for j in range(13) for i in range(39)]; me = bpy.data.meshes.new('flag'); me.from_pydata(v, [], f); [me.materials.append(m) for m in (painted('flagred', (.55, .022, .016), .75), painted('flagwhite', (.74, .72, .66), .75))]; [setattr(p, 'material_index', int(p.index % 39 < 5)) for p in me.polygons]; me.shade_smooth(); link(bpy.data.objects.new('flag', me))
    # A bench beside the garden, and a bin.
    oak, iron = wood('benchoak', (.36, .20, .09), (.24, .125, .055), 'X', .5), steel('lampiron', (.030, .055, .045), .35); [soft(box('slat', (-19.0, 14.55 + .10 * i, .46), (1.7, .075, .03), oak), .006) for i in range(4)]; [soft(box('slatback', (-19.0, 14.98, .62 + .12 * i), (1.7, .03, .085), oak), .006) for i in range(3)]; [soft(box('benchleg', (-19.0 + s * .72, 14.75, .24), (.06, .48, .46), iron), .006) for s in (-1, 1)]


def green(eye):
    t = trees(); spot = lambda kind, i, x, y, k=1.0: A.plant(t[kind][i % 3], x, y, k, R.uniform(0, 6.28))
    for i, (x, y, k) in enumerate((((-20.5, 17.5, 1.0) if PAGE is not PAGES[4] else (-26.5, 20.5, 1.0)), (-27.5, 25, 1.1), (-41, 15.8, .75), (30, 15.5, .72), (47, 15.8, .7), (66, 15.8, .75), (-62, 15.8, .7), *(((-14, -9, 1.0),) if PAGE not in (PAGES[2], PAGES[5]) else ((-27, -3, 1.0),)), (13, -13, 1.05), (-30, -17, 1.1), (30, -10, 1.0), (4, -31, 1.1), *(((-19, -34, 1.0),) if PAGE is not PAGES[5] else ()), (24, -33, 1.05), (46, -24, 1.0), (-48, -22, 1.05), (-20.5, .6, .62), *(((12.8, .8, .60),) if PAGE is not PAGES[5] else ()))): spot('big', i, x, y, k)
    for i in range(170):  # What one sees over the roofs.
        a, d = R.uniform(0, 6.283), R.uniform(85, 420); x, y = math.sin(a) * d, math.cos(a) * d
        if abs(y - 8) > 24 and not -52 < y < 0 and not (PAGE is PAGES[5] and -260 < math.degrees(math.atan2(x - 16, y - 2.9)) % 360 - 360 < -110 and y < 0 and -145 < math.degrees(math.atan2(x - 16, y - 2.9)) < -115): spot('big', i, x, y, R.uniform(.9, 1.5))
    if PAGE is PAGES[4]:  # And at the end of the road.
        for i in range(90): d = R.uniform(108, 420); y = R.uniform(-60, 70); spot('big', i, d, y if abs(y - 8) > 8 else y + 18, R.uniform(.8, 1.3))
    for i, (x, y, k) in enumerate(((-13.8, 20.2, 1.0), (-15.4, 21.0, 1.2), (17.6, 19.8, 1.1), (18.6, 18.4, .9), (19.8, 20.6, 1.3), (-24, 20.6, 1.2), (-6, -1.6, .8), (-8, -2.4, 1.0), (9, -3.4, 1.0))): spot('bush', i, x, y, k)
    hedge(-34, 13.75, -21.4, 13.75); hedge(-17.0, 13.75, -14.4, 13.75, seed=4); hedge(24.8, 14.2, 60, 14.2, seed=5)


def limb(name, line, thick, mat, seed=1, around=96, along=.007, deep=.10, tall=5.0):
    """Wood that has grown: a thick line whose bark has split into long ridges."""
    r = np.random.default_rng(seed); p = np.array(line, float); t = np.linspace(0, 1, len(p)); from scipy.interpolate import make_interp_spline as spline; from scipy import ndimage as nd
    f = spline(t, p, k=min(3, len(p) - 1)); g = spline(t, np.array(thick, float), k=min(3, len(p) - 1)); u = np.linspace(0, 1, 400); long = np.linalg.norm(np.diff(f(u), axis=0), axis=1).sum(); n = max(24, int(long / along)); u = np.linspace(0, 1, n); c, w = f(u), g(u); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, (0, 0, 1)); flat_ = np.linalg.norm(e, axis=1) < .35; e[flat_] = np.cross(d[flat_], (1, 0, 0)) if flat_.any() else e[flat_]
    if flat_.mean() > .5: e = np.cross(d, (1, 0, 0))
    e /= np.linalg.norm(e, axis=1)[:, None]; k = np.cross(d, e); a = np.arange(around) * 2 * math.pi / around
    def grain(cells, stretch, soft_): q = nd.gaussian_filter(r.standard_normal((n, around)), (stretch, cells), mode=('nearest', 'wrap')); return q / q.std() * soft_
    ridge = 1 - np.abs(grain(around / 70, tall * .007 / along, 1)) * .9; ridge = np.clip(ridge, -1.2, 1); lumps = grain(around / 9, 22, 1); fine = grain(.7, .9, 1); q = w[:, None] * (1 + deep * .55 * ridge + deep * .45 * lumps + deep * .10 * fine); v = c[:, None] + (np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * k[:, None]) * q[..., None]; up = (np.cos(a)[None] * e[:, 2:3] + np.sin(a)[None] * k[:, 2:3])
    tone = np.clip(.5 + .42 * ridge + .10 * fine, 0, 1)[..., None]; tint = np.array((.040, .030, .022)) * (1 - tone) + np.array((.235, .185, .135)) * tone; green_ = (np.clip((up - .15) * 1.3, 0, 1) * np.clip(grain(around / 14, 16, 1) * .8 + .35, 0, 1) * .55)[..., None]; tint = tint * (1 - green_) + np.array((.088, .100, .034)) * green_ * (.5 + tone * .8); i = np.arange(n - 1)[:, None] * around + np.arange(around)[None]; j = np.arange(n - 1)[:, None] * around + (np.arange(around)[None] + 1) % around
    o = link(A.many(name, v.reshape(-1, 3), np.stack([i, j, j + around, i + around], -1).reshape(-1, 4), mat, tint.reshape(-1, 3), smooth=True)); return o, f


def foliage(name, at, way, size, seed=1):
    """Leaves one can count: each with a stalk, a rib, waves at its edge, and a bend of its own. `way` is where each of them points."""
    r = np.random.default_rng(seed); n = len(at); rows, cols = 9, 5; t = np.linspace(0, 1, rows); half = np.array([0, .15, .23, .245, .29, .25, .27, .17, .012]) * 1.05; u = np.linspace(-1, 1, cols); way = way / np.linalg.norm(way, axis=1)[:, None]; side = np.cross(way, r.normal(0, .55, (n, 3)) + (0, 0, 1)); side /= np.linalg.norm(side, axis=1)[:, None]; nrm = np.cross(side, way); bend, cup, twist = r.uniform(-.05, .55, n), r.uniform(-.1, .5, n), r.normal(0, .35, n); v, c = [], []; base = np.array((.060, .108, .020)) * r.uniform(.70, 1.35, (n, 1)); base = np.where(r.uniform(0, 1, (n, 1)) < .06, np.array((.20, .17, .025)), base)
    for i in range(rows):
        for j in range(cols):
            x = u[j] * half[i]; z = -bend * t[i] ** 2 * .5 + cup * abs(u[j]) * half[i] * .8 + .012 * np.sin(t[i] * 24 + u[j] * 3) * abs(u[j]); tw = twist * t[i]; sx = side * np.cos(tw)[:, None] + nrm * np.sin(tw)[:, None]; nz = nrm * np.cos(tw)[:, None] - side * np.sin(tw)[:, None]; v.append(at + (way * t[i] + sx * x + nz * z[:, None]) * size[:, None]); rib = math.exp(-(u[j] / .16) ** 2); vein = .10 * math.cos(t[i] * 40 - abs(u[j]) * 6); c.append(base * (1 + vein + .10 * (1 - abs(u[j]))) + np.array((.05, .06, .015)) * rib)
    v = np.stack(v, 1).reshape(-1, 3); c = np.stack(c, 1).reshape(-1, 3); b = np.arange(n)[:, None] * rows * cols; f = np.concatenate([b + np.array([[i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j]]) for i in range(rows - 1) for j in range(cols - 1)]); link(A.many(name, v, f, A.living('bigleaf', .42, .36), c, smooth=True))


#: The bough that the kitten has climbed to, as one sees it from where the camera is: right, ahead, and above one's eyes. src/film/street.ts has the same line.
BOUGH = ((1.98, 2.98, -.50), (1.55, 2.80, -.40), (1.05, 2.60, -.36), (.55, 2.42, -.355), (.15, 2.32, -.33), (-.16, 2.27, -.27))
THICK = (.135, .100, .082, .068, .046, .007)


def bough():
    """A plane tree on the pavement. One is up in it, and looks along one of its boughs."""
    r = np.random.default_rng(12); h = PAGE['eye']; q = Nodes('bigbark'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); bark = q.set(colour=a.outputs[0], rough=.92, normal=q.bump(q.noise(at, 90, 9, .75), .5, .004), spec=.25); lift_ = lambda p: [(x, y, z + h) for x, y, z in p]
    limb('trunk', lift_([(2.45, 3.45, -h - .1), (2.42, 3.40, -h + .8), (2.35, 3.30, -4), (2.20, 3.15, -1.6), (2.10, 3.10, -.2), (2.20, 3.20, 1.6), (2.5, 3.3, 3.6)]), (.46, .36, .31, .29, .26, .21, .15), bark, 2, 220, .012, .11, 26); _, f = limb('bough', lift_(BOUGH), THICK, bark, 3, 130, .0045, .085); twigs = []
    def twig(p, d, long, thick, deep, seed):
        rr = np.random.default_rng(seed); p, d = np.array(p, float), np.array(d, float) / np.linalg.norm(d); line = [p]
        for i in range(5): d = d + rr.normal(0, .13, 3) + np.array((0, 0, .03)); d /= np.linalg.norm(d); line.append(line[-1] + d * long / 5)
        line = np.array(line); limb('twig', line, np.linspace(thick, thick * .35, 6), bark, seed, 14 if thick < .012 else 26, .02 if thick < .012 else .012, .06)
        for i in range(1, 6): twigs.append((line[i], line[i] - line[i - 1], long))
        if deep:
            for i in range(1, 6): e = np.cross(d, rr.normal(size=3)); e /= np.linalg.norm(e); twig(line[i], d * .7 + e * rr.uniform(.5, .95), long * rr.uniform(.45, .65), thick * .5, deep - 1, seed * 7 + i)
    # Where the leaves are: all round the trunk, above on the right, and below. Never where the ladder comes past, which is to the left of the bough and over it.
    for i, (p, d, long, thick) in enumerate((((2.0, 3.0, .10), (-.35, .30, .75), .95, .022), ((2.05, 3.05, .65), (-.25, .55, .55), 1.15, .024), ((1.62, 2.84, -.42), (.05, -.35, -.75), .70, .016), ((1.15, 2.64, -.40), (.10, .55, -.62), .72, .014), ((1.40, 2.74, -.36), (.10, .75, .48), .80, .015), ((2.05, 3.0, -.9), (-.45, .25, -.35), 1.0, .020), ((2.0, 3.0, -1.3), (-.25, -.5, -.5), .9, .018), ((.62, 2.44, -.40), (-.05, .30, -.85), .42, .009), ((.12, 2.31, -.34), (-.45, .10, -.45), .30, .007), ((-.08, 2.28, -.29), (-.8, .15, -.10), .20, .006), ((2.1, 3.1, 1.2), (-.4, .6, .5), 1.2, .02))): twig(np.array(p) + (0, 0, h), d, long, thick, 1 if long < .5 else 2, 30 + i)
    p, d, w = [np.array(x) for x in zip(*twigs)]; pick = np.repeat(np.arange(len(p)), 3); e = r.normal(size=(len(pick), 3)); way = d[pick] / np.linalg.norm(d[pick], axis=1)[:, None] * .7 + e * .55 + np.array((0, 0, -.22)); s = r.uniform(.055, .105, len(pick)); at = p[pick] + way / np.linalg.norm(way, axis=1)[:, None] * .02; x, y, z = at.T; z = z - h
    line = np.array(BOUGH); clear = np.min([np.linalg.norm(at - np.array(q_) - (0, 0, h + .20), axis=1) for q_ in ((.95, 2.55, -.36), (.70, 2.46, -.355), (.40, 2.38, -.35), (1.2, 2.66, -.37))], axis=0); keep = (clear > .30) & ~((x < 1.05 + .30 * np.clip(z, 0, 2)) & (z > -.30)); foliage('leaves', at[keep], way[keep], s[keep], 5); print('leaves', keep.sum())


#: Where the little fire is on the fifth page: right and ahead. src/film/street.ts has it as well.
FIRE = (-1.35, 5.4)


def hearth():
    """What burns: old branches that somebody has piled up, black and white with ash where they have burnt already."""
    r = np.random.default_rng(8); q = Nodes('charred'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); burnt = q.noise(at, 7, 8, .7, (.35, .62)); ash = q.noise(at, 11, 8, .75, (.60, .74)); c = q.mix(q.maths('MULTIPLY', burnt, .93), a.outputs[0], (.010, .009, .008)); c = q.mix(q.maths('MULTIPLY', ash, .75), c, (.42, .40, .38)); wood_ = q.set(colour=c, rough=.9, normal=q.bump(q.noise(at, 60, 9, .75), .7, .006)); x0, y0 = FIRE
    for i in range(17):  # They lean on each other, like a tent that has fallen in.
        t = i * 2.4 + r.normal(0, .2); far = r.uniform(.24, .44); up = r.uniform(.10, .34) if i < 11 else r.uniform(.02, .05); a_ = np.array((x0 + math.cos(t) * far, y0 + math.sin(t) * far, .11 + .025)); b_ = np.array((x0 - math.cos(t + .3) * far * r.uniform(.1, .5), y0 - math.sin(t + .3) * far * r.uniform(.1, .5), .11 + up)); m = (a_ + b_) / 2 + r.normal(0, .02, 3); w = r.uniform(.016, .036); limb('stick', [a_, m, b_], (w, w * .95, w * .8), wood_, 60 + i, 26, .010, .13)
    n = 900; t, d = r.uniform(0, 6.283, n), np.abs(r.normal(0, .26, n)); p = np.stack([x0 + np.cos(t) * d, y0 + np.sin(t) * d, .112 + .03 * np.exp(-(d / .2) ** 2)], 1); coal = painted('coal', (.020, .018, .017), .95); pale = painted('ash', (.36, .345, .33), .95); m, k = bmesh.new(), bmesh.new()
    for i in range(n): bmesh.ops.create_icosphere(m if i % 3 else k, subdivisions=1, radius=1, matrix=Matrix.Translation(p[i]) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z') @ Matrix.Diagonal((*(r.uniform(.004, .017, 3) * (1, .8, .6)), 1)))
    mesh_of('coals', m, coal); mesh_of('ashes', k, pale)
    # Soot on the stones.
    q = Nodes('soot'); g = q.new('TexCoord'); mp = q.new('Mapping'); mp.vector_type = 'TEXTURE'; mp.inputs['Location'].default_value = (x0, y0, 0); mp.inputs['Scale'].default_value = (.80, .80, 5); q.link(g.outputs['Object'], mp.inputs[0]); r_ = q.new('VectorMath'); r_.operation = 'LENGTH'; q.link(mp.outputs[0], r_.inputs[0]); much = q.maths('MULTIPLY', q.ramp(q.maths('ADD', r_.outputs['Value'], q.maths('MULTIPLY', q.noise(at := q.place(), 5, 8, .7), .5)), 1.15, .55), .9); mat = q.set(colour=(.014, .012, .011), rough=.95); tr, mx = q.new('BsdfTransparent'), q.new('MixShader'); q.link(much, mx.inputs[0]).link(tr.outputs[0], mx.inputs[1]).link(q.p.outputs[0], mx.inputs[2]).link(mx.outputs[0], q.out.inputs[0]); plane('sootplane', x0 - 1.2, x0 + 1.2, y0 - 1.2, y0 + 1.2, mat, .1115)


def stand_ins():
    """How much room everybody takes, as plain shapes."""
    red, grey = painted('s-red', (.5, .02, .02), .3), painted('s-grey', (.4, .4, .4), .5)
    if PAGE is PAGES[2]: o = box('engine', (.2, 12.4, 1.55), (2.4, 8.6, 2.9), red); o.rotation_euler.z = math.radians(48); ball('dog', (-1.9, 5.6, .28), .25, grey); box('crew', (2.9, 8.6, .8), (.45, .3, 1.6), grey)
    if PAGE is PAGES[3]: o = box('engine', (1.5 - 1.9, 19.4 - 8.8, 1.55), (8.6, 2.4, 2.9), red); ball('dog', (.2, 14.2, .28), .25, grey); box('crew', (-3.2, 13.6, .8), (.45, .3, 1.6), grey)


def heaven(file, turn):
    A.heaven(file); w = bpy.context.scene.world.node_tree; m = next(n for n in w.nodes if n.bl_idname == 'ShaderNodeMapping'); m.inputs['Rotation'].default_value[2] += turn


def site():
    start(); eye = PAGE['at']; ground(eye); group('station', station, (0, FRONT, 0)); rows(); furniture(); green(eye)
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around', '--shine')): stand_ins()
    # Everything is turned round the camera, so that it stands at the origin and looks along +y.
    bpy.context.view_layer.update(); root = link(bpy.data.objects.new('world', None))
    for o in [o for o in bpy.data.objects if o.parent is None and o is not root]: o.parent = root
    a = math.radians(PAGE['way']); root.rotation_euler.z = a; root.location = Matrix.Rotation(a, 3, 'Z') @ -Vector((*eye, 0)); heaven(ARG('sky'), 0); bough() if PAGE is PAGES[4] else hearth() if PAGE is PAGES[5] else None; s, h = PAGE['sun']; sunlight(math.radians(s), math.radians(h), PAGE['power'], PAGE['tint'], wide=.6)


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around', '--shine')), 'look'); site(); s = bpy.context.scene; at = (0, 0, PAGE['eye'])
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-16.5, width=width, height=high)
    if what in ('plate', 'shine'): L.all_round(at, width, high, **PAGE.get('plate', PLATE))
    if what == 'around': L.all_round((*PAGE.get('middle', (0, 9)), PAGE.get('tall', 1.5)), width, high)
    if what == 'shine':  # How much of whoever stands on it the ground shows.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); e.inputs[0].default_value = (0, 0, 0, 1)
            if 'pool' in t.nodes: t.links.new(t.nodes['pool'].outputs[0], e.inputs[0])
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    if ARG('part'):  # Only a part of the picture, from 0 to 1: left, right, bottom, top. The rest stays black.
        r = s.render; r.use_border, r.use_crop_to_border = True, False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (float(q) for q in ARG('part').split(','))
    shoot(out, samples)
