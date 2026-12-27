"""A small airfield in the evening, for the last page of the bus book: a lane, a mown strip, a wooden shed, and the old town far away. Metres; the camera stands
at the origin and looks along +y. The sun is low on the right, just outside the picture. src/film/airfield.ts has the same numbers.
Everything here is grown or built by this file, and its sky by evening.py: no scans and no photographs go in.
python3 studio/shots/airfield.py <out> <width> <height> <samples> --sky=<evening.exr> [--plate|--around] [--crop=left,right,bottom,top] [--bare] [--light]"""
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

EYE = 1.5
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
SUN, HIGH = math.radians(64), math.radians(8)
#: The lane, from the town to where it leaves us on the left, and how wide it is.
LANE = ((34, 420), (12, 262), (-10, 160), (-13, 92), (-6, 52), (1.6, 34), (3.4, 25), (2.6, 20.8), (-.2, 17.8), (-3.6, 15.5), (-8, 12.6), (-14, 8.8), (-22, 4.6), (-36, -2))
WIDE = 3.7
#: The strip that is mown for planes: where it begins, and which way it goes.
STRIP, ALONG = (12.0, 17.0), (.64, .77)
#: Where the bus stops the ground is bare: right, ahead, how wide, how deep.
YARD = (-.1, 4.3, 3.5, 3.1)
#: A path that feet have made, from there to the lane.
PATH = ((-.6, 6.4), (-1.5, 9), (-1.2, 12), (-2.2, 15))


@cache
def curve():
    """The lane as many places close to each other."""
    p = np.array(LANE, float); p = np.concatenate([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]]); out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]; t = np.linspace(0, 1, 60, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def off_lane(x, y):
    """How far a place is from the middle of the lane."""
    from scipy.spatial import cKDTree
    c = curve(); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); t = np.arange(0, s[-1], .05); c = np.stack([np.interp(t, s, c[:, k]) for k in (0, 1)], 1); return cKDTree(c).query(np.stack([np.ravel(x), np.ravel(y)], 1), workers=-1)[0].reshape(np.shape(x))


@cache
def waves(seed=0):
    r = np.random.default_rng(seed); return [(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 6.28)) for _ in range(9)]
def rough(x, y, size, seed=0):
    """Smooth noise between -1 and 1, whose lumps are about so large."""
    out = 0
    for i, (a, b, c) in enumerate(waves(seed)): k = 6.28 / size * (.6 + .28 * i); n = math.hypot(a, b); out = out + np.sin((x * a / n + y * b / n) * k + c + 1.3 * np.sin((x * b / n - y * a / n) * k * .7 + c * 2)) / (1 + i * .5)
    return out / 3.2


def bare(x, y):
    """1 where nothing grows: the tracks of the lane, and the place where the bus stops."""
    d = off_lane(x, y); jag = .22 * rough(x, y, 1.1, 1) + .10 * rough(x, y, .33, 2); lane = 1 - np.clip((d + jag - WIDE / 2 + .15) / .35, 0, 1); middle = np.clip(1 - np.abs(d) / .42 + jag * 1.6, 0, 1) * np.clip((y - 15) / 6, 0, 1); a, b, w, h = YARD; q = np.hypot((x - a) / w, (y - b) / h) + .16 * rough(x, y, 2.6, 3) + jag * .25; p = np.array(PATH, float); foot = np.min([np.hypot(*((lambda t: (x - u[0] - (w_[0] - u[0]) * t, y - u[1] - (w_[1] - u[1]) * t))(np.clip(((x - u[0]) * (w_[0] - u[0]) + (y - u[1]) * (w_[1] - u[1])) / ((w_ - u) ** 2).sum(), 0, 1)))) for u, w_ in zip(p, p[1:])], axis=0); foot = 1 - np.clip((foot + jag * .8 - .32) / .3, 0, 1); return np.clip(np.max([lane - middle, 1 - np.clip((q - .96) / .09, 0, 1), foot * .92], axis=0), 0, 1)


def height(x, y):
    """Flat where planes land, and hills behind."""
    d = np.hypot(x, y); az = np.arctan2(x, y); far = np.clip((d - 230) / 260, 0, 1); far = far * far * (3 - 2 * far); right = 1 - .72 * np.clip((az - .35) / .45, 0, 1)
    h = 17 * np.exp(-((d - 520) / 150) ** 2) * (1 + rough(x, y, 520, 4)) + 34 * np.exp(-((d - 960) / 240) ** 2) * (1 + .8 * rough(x, y, 760, 5)) + 78 * np.exp(-((d - 1900) / 480) ** 2) * (1 + .6 * rough(x, y, 1300, 6)) + 165 * np.exp(-((d - 3700) / 800) ** 2) * (1 + .5 * rough(x, y, 2300, 7)); return h * far * right - 2.2 * far


# --- meshes made of very many small things --------------------------------------------------------


def many(name, v, f, mat, tint=None, smooth=False):
    """Makes one mesh out of arrays: corners, faces with three or four corners each, and a colour for every corner."""
    me = bpy.data.meshes.new(name); n, k = f.shape; me.vertices.add(len(v)); me.vertices.foreach_set('co', np.ascontiguousarray(v, np.float32).ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', np.ascontiguousarray(f, np.int32).ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32))
    if tint is not None: a = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([tint, np.ones((len(tint), 1))], 1).astype(np.float32).ravel())
    me.materials.append(mat); me.update(calc_edges=True)
    if smooth: me.shade_smooth()
    return bpy.data.objects.new(name, me)


def living(name, through=.45, rough_=.5):
    """Leaves, blades and petals: their colour is in the mesh, and light gets through them."""
    q = Nodes(name); a = q.new('Attribute'); a.attribute_name = 'tint'; m = q.set(colour=a.outputs[0], rough=rough_, spec=.35); tr, mx, bright = q.new('BsdfTranslucent'), q.new('MixShader'), q.new('Mix'); bright.data_type = 'RGBA'; bright.blend_type = 'MULTIPLY'; bright.inputs[0].default_value = 1; q.link(a.outputs[0], bright.inputs[6]); bright.inputs[7].default_value = (1.9, 1.75, .75, 1); q.link(bright.outputs[2], tr.inputs[0]); mx.inputs[0].default_value = through; q.link(q.p.outputs[0], mx.inputs[1]).link(tr.outputs[0], mx.inputs[2]).link(mx.outputs[0], q.out.inputs[0]); return m


def blades(x, y, tall, wide, colour, seed, bend=.45, parts=3):
    """Grass: a blade at every place, as tall and as wide as it says there. The wind has come from the left all day."""
    r = np.random.default_rng(seed); n = len(x); a = r.uniform(0, 6.283, n); lean = tall * r.uniform(.05, bend, n); dx, dy = np.cos(a) * lean + tall * .16, np.sin(a) * lean + tall * .05; t = r.uniform(0, 6.283, n); sx, sy = np.cos(t) * wide, np.sin(t) * wide; z = height(x, y) - .004; v, c = [], []
    for k in range(parts + 1):
        u = k / parts; w = (1 - u) ** .7 if k < parts else .04
        for s in (-1, 1): v.append(np.stack([x + dx * u ** 1.9 + s * sx * w, y + dy * u ** 1.9 + s * sy * w, z + tall * u * (1 - .16 * u * (lean / tall))], 1)); c.append(colour * (.42 + .75 * u ** .8))
    v = np.stack(v, 1).reshape(-1, 3); c = np.stack(c, 1).reshape(-1, 3); b = np.arange(n)[:, None] * (2 * parts + 2); f = np.concatenate([b + np.array([[2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2]]) for k in range(parts)]); return v, f, c


def places(near, far, many_, seed, fall=1.0, wide=60):
    """Places on the ground in what one can see, closer together where they are close to us."""
    r = np.random.default_rng(seed); u = r.uniform(0, 1, many_); k = 2 - fall * 1.0; d = (near ** k + (far ** k - near ** k) * u) ** (1 / k) if abs(k) > .01 else near * (far / near) ** u; a = np.radians(r.uniform(-wide, wide, many_)); return np.sin(a) * d, np.cos(a) * d, d, r


def in_strip(x, y):
    a, b = x - STRIP[0], y - STRIP[1]; along = a * ALONG[0] + b * ALONG[1]; side = np.abs(-a * ALONG[1] + b * ALONG[0]); return (along > -9) & (along < 330) & (side < 10.5 + .5 * np.sin(along * .4))


GREEN, OLIVE, STRAW = np.array((.052, .092, .016)), np.array((.10, .115, .028)), np.array((.30, .225, .095))


def grass(from_=1.6):
    mat = living('grass', .5)
    for i, (near, far, n, fall, thick, parts) in enumerate(((from_, 9, 620000, 1.35, .0019, 3), (9, 26, 620000, 1.35, .0040, 3), (26, 85, 520000, 1.35, .011, 2), (85, 260, 300000, 1.3, .034, 1))):
        x, y, d, r = places(near, far, n, 11 + i, fall); tuft = rough(x, y, .55, 8) * .5 + rough(x, y, .21, 9) * .5; b = bare(x, y); keep = ((b < r.uniform(.05, 1, n) * .9) & (r.uniform(-1, .55, n) < tuft + .5)) | (rough(x, y, .42, 14) + .35 * rough(x, y, 1.9, 15) > 1.02 + .1 * r.uniform(-1, 1, n)); x, y, d, tuft, b = x[keep], y[keep], d[keep], tuft[keep], b[keep]; n = len(x); mown = in_strip(x, y); verge = np.exp(-((off_lane(x, y) - WIDE / 2 - .7) / .9) ** 2) if near < 80 else 0
        tall = np.where(mown, .035, .085 + .11 * np.clip(rough(x, y, 7, 10) + .15, 0, 1) + .20 * verge * np.clip((d - 7) / 5, 0, 1)) * r.uniform(.5, 1.25, n) * (1 + .5 * tuft) * (1 - .5 * b); tall *= 1 + (d > 26) * .25
        dry = np.clip(.18 + .30 * rough(x, y, 5, 12) + .22 * rough(x, y, 31, 13) + r.normal(0, .17, n) + .22 * mown * 0, 0, 1)[:, None]; k = r.uniform(0, 1, n)[:, None] ** 1.5; stripe = np.where(mown, np.sign(np.sin((-(x - STRIP[0]) * ALONG[1] + (y - STRIP[1]) * ALONG[0]) * 6.283 / 5.2)) * .16, 0)[:, None]; colour = (GREEN * (1 - k) + OLIVE * k) * (1 - dry) + STRAW * dry; colour = colour * (1 + stripe) * r.uniform(.75, 1.25, n)[:, None]
        v, f, c = blades(x, y, tall, thick * r.uniform(.6, 1.5, n), colour, 21 + i, .35 if parts > 1 else .2, parts); link(many(f'grass{i}', v, f, mat, c))


def stalks():
    """Tall grass that has gone to seed, along the lane and in the meadow."""
    x, y, d, r = places(5.2, 70, 24000, 40, 1.2); o = off_lane(x, y); q = np.hypot((x - YARD[0]) / (YARD[2] + .8), (y - YARD[1]) / (YARD[3] + .5)); patch = rough(x, y, 4.2, 41); keep = ~in_strip(x, y) & (bare(x, y) < .05) & (q > 1) & ((r.uniform(0, 1, len(x)) < np.exp(-((o - WIDE / 2 - .8) / .7) ** 2) * .8) | (patch > r.uniform(.2, 1.2, len(x)))) & ~((np.abs(np.degrees(np.arctan2(x, y))) < 24) & (d < 12)); x, y, d = x[keep], y[keep], d[keep]; n = len(x); tall = r.uniform(.28, .62, n); wide = .0011 + d * .00010; colour = STRAW * r.uniform(.8, 1.35, n)[:, None]; mat = living('stalk', .4); v, f, c = blades(x, y, tall, wide, colour, 42, .3, 4); link(many('stalks', v, f, mat, c)); tip = v.reshape(n, -1, 3)[:, -2:].mean(1); last = v.reshape(n, -1, 3)[:, -4:-2].mean(1); way = tip - last; way /= np.linalg.norm(way, axis=1)[:, None]
    # Its ear: small grains all round the end of the stalk.
    m = 26; t = r.uniform(0, 1, (n, m)); a = r.uniform(0, 6.283, (n, m)); out = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1); at = tip[:, None] - way[:, None] * (t * .105)[..., None] + out * ((1 - t) * .4 + .6)[..., None] * (.0045 + wide)[:, None, None] * 1.2; size = (.0042 + wide)[:, None, None]; up = way[:, None] * size * 2.6; side = np.stack([-np.sin(a), np.cos(a), np.zeros_like(a)], -1) * size * .55; q = np.stack([at - up, at + side, at + up, at - side], 2).reshape(-1, 3); g = np.repeat(colour * 1.25, m * 4, 0) * r.uniform(.8, 1.2, (n * m, 1)).repeat(4, 0); link(many('ears', q, np.arange(len(q)).reshape(-1, 4), mat, g))


def flowers(from_=4.4):
    """Poppies that the sun shines through, daisies, and buttercups."""
    mat = living('petal', .55, .45); stem = living('stem', .3)
    kinds = (('poppy', 1000, (.62, .030, .012), .030, 4, .34, .85), ('daisy', 2600, (.82, .80, .74), .0135, 13, .16, .15), ('butter', 2200, (.80, .50, .02), .0105, 5, .22, .5))
    for i, (name, n, colour, size, petals, tall, cup) in enumerate(kinds):
        x, y, d, r = places(from_, 46, n * 7, 50 + i, 1.15); p = rough(x, y, 3.4 + i, 51 + i); keep = np.flatnonzero((p > r.uniform(.12, 1.1, len(x))) & (bare(x, y) < .02) & ~in_strip(x, y) & (np.hypot((x - YARD[0]) / (YARD[2] + .3), (y - YARD[1]) / (YARD[3] + .2)) > 1))[:n]; x, y, d = x[keep], y[keep], d[keep]; n = len(x); h = tall * r.uniform(.7, 1.3, n); k = 1 + d * .022
        v, f, c = blades(x, y, h, (.0011 + d * .00006), np.tile(np.array((.07, .12, .02)), (n, 1)), 60 + i, .2, 3); link(many(f'{name}-stem', v, f, stem, c)); top = v.reshape(n, -1, 3)[:, -2:].mean(1); lean = r.normal(0, .32, (n, 2)) + np.array((.45, .15)); up = np.concatenate([lean, np.ones((n, 1))], 1); up /= np.linalg.norm(up, axis=1)[:, None]; e = np.cross(up, np.array((0, 1.0, 0))); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(up, e); s = size * k * r.uniform(.8, 1.2, n); vs, cs = [], []; spin = r.uniform(0, 6.28, n)
        for j in range(petals):
            a = spin + j * 6.2832 / petals; half = 3.1416 / petals * (1.25 if petals < 8 else .8)
            for q, (rr, hh, w) in enumerate(((.12, 0, .35), (.62, cup * .30, 1.0), (1.0, cup * .72, .75))):
                for side in (-1, 1): b = a + side * half * w * (1 if petals < 8 else 1 / max(.3, rr) * .5); vs.append(top + (e * (np.cos(b) * rr * s)[:, None] + g * (np.sin(b) * rr * s)[:, None] + up * (hh * s)[:, None])); cs.append(np.tile(np.array(colour) * (.22 if name == 'poppy' and q == 0 else .85 + .15 * q), (n, 1)))
        v = np.stack(vs, 1); c = np.stack(cs, 1); m = v.shape[1]; b = np.arange(n)[:, None] * m; f = np.concatenate([b + np.array([[6 * j + 2 * q, 6 * j + 2 * q + 1, 6 * j + 2 * q + 3, 6 * j + 2 * q + 2]]) for j in range(petals) for q in range(2)]); link(many(name, v.reshape(-1, 3), f, mat, c.reshape(-1, 3), True))
        a = np.linspace(0, 6.2832, 8, endpoint=False); disc = np.stack([top + up * (.05 * s)[:, None] + (e * (np.cos(b) * .27 * s)[:, None] + g * (np.sin(b) * .27 * s)[:, None]) for b in a], 1).reshape(-1, 3); link(many(f'{name}-eye', disc, np.arange(n * 8).reshape(-1, 8)[:, [0, 1, 2, 3, 4, 5, 6, 7]], mat, np.tile(np.array((.03, .02, .02) if name == 'poppy' else (.72, .40, .02)), (n * 8, 1))))


def pebbles(share=1.0):
    """Gravel, stone by stone."""
    r = np.random.default_rng(70); shapes = []
    for i in range(24): m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=2 if i < 8 else 1, radius=1); v = np.array([q.co[:] for q in m.verts]); f = np.array([[q.index for q in p.verts] for p in m.faces]); m.free(); k = np.random.default_rng(i); shapes.append((v * k.uniform((.75, .6, .38), (1.25, 1.0, .72)) * (1 + .16 * np.sin(v @ k.uniform(-3, 3, 3) + 1)[:, None]) * (1 + .10 * k.normal(size=(len(v), 1))), f))
    q = Nodes('pebble'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); mat = q.set(colour=q.mix(q.noise(at, 90, 5, .6, (.35, .7)), (.10, .085, .07), a.outputs[0]), rough=.82, normal=q.bump(q.noise(at, 260, 4, .6), .35, .001), spec=.3); q.link(a.outputs[0], q.m.node_tree.nodes[-1].inputs[0]) if False else None
    x, y, d, _ = places(2.0, 13, 520000, 71, 1.25); b = bare(x, y); size = np.clip(.0021 * r.pareto(2.2, len(x)) + .0026, 0, .024) * (1 + d * .05); drift = share * np.clip(.16 + .75 * rough(x, y, .9, 72) + .4 * rough(x, y, .3, 73), .03, .9); keep = (b > .55) & (r.uniform(0, 1, len(x)) < drift); x, y, size = x[keep], y[keep], size[keep]; kind = np.where(size > .0085, r.integers(0, 8, len(x)), r.integers(8, 24, len(x)))
    tones = np.array(((.36, .30, .235), (.25, .215, .18), (.44, .385, .31), (.30, .225, .16), (.17, .155, .145), (.50, .46, .40)))
    for i, (v, f) in enumerate(shapes):
        k = np.flatnonzero(kind == i); n = len(k)
        if not n: continue
        t = r.uniform(0, 6.283, n); c, s = np.cos(t), np.sin(t); w = np.stack([v[None, :, 0] * c[:, None] - v[None, :, 1] * s[:, None], v[None, :, 0] * s[:, None] + v[None, :, 1] * c[:, None], np.tile(v[None, :, 2], (n, 1))], -1) * size[k][:, None, None] + np.stack([x[k], y[k], size[k] * .12], 1)[:, None]; colour = tones[r.integers(0, 6, n)] * r.uniform(.8, 1.2, (n, 1)); link(many(f'pebble{i}', w.reshape(-1, 3), (np.arange(n)[:, None, None] * len(v) + f[None]).reshape(-1, 3), mat, np.repeat(colour, len(v), 0), True))
    print('pebbles', len(x))


# --- ground ---------------------------------------------------------------------------------------


def painting(name, value, x0, x1, y0, y1):
    """A picture of one value over a part of the ground."""
    h, w = value.shape; i = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True); a = np.ones((h, w, 4), np.float32); a[..., :3] = value[..., None]; i.pixels.foreach_set(a.ravel()); i.update(); i.pack(); return i, ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)


def earth():
    def read(n, img, spot_):
        c = n.new('TexCoord'); m = n.new('Mapping'); m.inputs['Location'].default_value = (.5 - spot_[0] / spot_[2], .5 - spot_[1] / spot_[3], 0); m.inputs['Scale'].default_value = (1 / spot_[2], 1 / spot_[3], 1); i = n.new('TexImage'); i.image = img; i.extension = 'EXTEND'; n.link(c.outputs['Object'], m.inputs[0]).link(m.outputs[0], i.inputs[0]); return i.outputs[0]
    x0, x1, y0, y1 = -26, 14, 0, 40; X, Y = np.meshgrid(np.linspace(x0, x1, 2000), np.linspace(y0, y1, 2000)); near = painting('near', bare(X, Y), x0, x1, y0, y1); d = off_lane(X, Y); ruts = np.exp(-((d - .82) / .24) ** 2) + .9 * np.exp(-((np.hypot(X + .6, Y - 6.2) - 3.9) / .22) ** 2) * (X < 2); wheel = painting('ruts', ruts.astype(np.float32), x0, x1, y0, y1)
    n = Nodes('soil'); at = n.place(); b = read(n, *near); rut = read(n, *wheel); fine, mid = n.noise(at, 60, 8, .7), n.noise(at, 5, 8, .65); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 75; n.link(at, v.inputs['Vector']); stones = n.ramp(v.outputs['Distance'], .1, .55, 1, 0)
    dirt = n.mix(mid, (.150, .112, .078), (.33, .262, .188)); dirt = n.mix(n.maths('MULTIPLY', rut, .55), dirt, (.40, .325, .24)); dirt = n.mix(n.noise(at, .55, 6, .6, (.45, .75)), dirt, (.105, .082, .060)); dirt = n.mix(n.maths('MULTIPLY', v.outputs['Color'], .35), dirt, (.36, .31, .25)); under = n.mix(mid, (.040, .038, .016), (.085, .070, .030)); hgt = n.maths('ADD', n.maths('MULTIPLY', stones, .5), n.maths('ADD', n.maths('MULTIPLY', fine, .5), n.maths('MULTIPLY', mid, 1.6))); m = n.set(colour=n.mix(b, under, dirt), rough=.93, normal=n.bump(hgt, .8, .012), spec=.2)
    # The ground close to us sinks a little where wheels go. Nothing that stands on it needs to know.
    xs, ys = np.linspace(x0, x1, 801), np.linspace(y0, y1, 801); X, Y = np.meshgrid(xs, ys); d = off_lane(X, Y); z = -.02 * np.exp(-((d - .82) / .24) ** 2) + .012 * rough(X, Y, .8, 80) + .006 * rough(X, Y, .25, 81) - .008; i = np.arange(801 * 801).reshape(801, 801); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(many('yard', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, smooth=True))
    # Everything else: meadows, then fields between hedges, each with its own colour.
    n = Nodes('land'); a = n.new('Attribute'); a.attribute_name = 'tint'; at = n.place(); fine = n.noise(at, 1.3, 8, .7, (.3, .7)); m = n.set(colour=n.mix(fine, a.outputs[0], (.060, .060, .020)), rough=.95, normal=n.bump(n.noise(at, .5, 8, .75), .6, .5), spec=.1); n.p.inputs['Base Color'].links[0].from_node.inputs[0].default_value = .3
    rr = np.concatenate([np.linspace(0, 300, 260), np.geomspace(302, 6500, 420)]); aa = np.radians(np.linspace(-180, 180, 1441)); R, A = np.meshgrid(rr, aa); X, Y = np.sin(A) * R, np.cos(A) * R; z = height(X, Y) - .03; inside = (X > x0 + .2) & (X < x1 - .2) & (Y > y0 + .2) & (Y < y1 - .2); z = z - inside * .12; tint = fields(X, Y); lane = np.clip(1 - (off_lane(X, Y) - WIDE / 2) / .4, 0, 1)[..., None] * (Y > 0)[..., None]; tint = tint * (1 - lane) + np.array((.33, .265, .19)) * lane; i = np.arange(R.size).reshape(R.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); link(many('land', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, tint.reshape(-1, 3), True))
    ribbon()


def ribbon():
    """The lane further away, where the ground round it is too coarse for its edges."""
    c = curve(); c = c[(c[:, 1] > 38)]; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; s = np.stack([d[:, 1], -d[:, 0]], 1); v = np.concatenate([np.concatenate([c + s * k, height(*(c + s * k).T)[:, None] + .02], 1) for k in (-1.75, -.45, .45, 1.75)]); n = len(c); f = np.concatenate([np.stack([np.arange(n - 1) + k * n, np.arange(n - 1) + 1 + k * n, np.arange(n - 1) + 1 + (k + 1) * n, np.arange(n - 1) + (k + 1) * n], 1) for k in (0, 2)]); q = Nodes('lane'); at = q.place(); link(many('lane', v, f, q.set(colour=q.mix(q.noise(at, 1.2, 8, .7, (.3, .7)), (.24, .185, .13), (.42, .34, .25)), rough=.95, normal=q.bump(q.noise(at, 8, 8, .7), .5, .03))))


def fields(x, y):
    """Fields between hedges: bent squares, each with a crop of its own."""
    d = np.hypot(x, y); u, w = x * .92 + y * .38 + 40 * rough(x, y, 700, 90), -x * .38 + y * .92 + 40 * rough(x, y, 650, 91); i, j = np.floor(u / 170).astype(int), np.floor(w / 120).astype(int); k = (i * 7919 + j * 104729 + 13) % 7; crops = np.array(((.095, .115, .028), (.30, .22, .085), (.075, .105, .022), (.17, .15, .045), (.34, .265, .11), (.060, .095, .020), (.13, .125, .036))); rows = 1 + .10 * np.sin((u if True else w) * 6.283 / 3.4) * (d > 250); home = np.array((.088, .098, .026)) * (1 + .25 * rough(x, y, 34, 92))[..., None]; far = np.clip((d - 230) / 40, 0, 1)[..., None]; return home * (1 - far) + crops[k] * rows[..., None] * far


# --- trees ----------------------------------------------------------------------------------------


def tree(name, tall, seed, kind='oak', leaves=26000):
    """Grows one: a trunk, boughs that part and part again, and leaves in tufts at the ends of the twigs."""
    r = np.random.default_rng(seed); v, f, ends = [], [], []
    def limb(a, way, long, thick, deep):
        n = 5; sides = 7 if deep < 2 else 4; p = np.array(a, float); d = np.array(way, float); rings = []
        for k in range(n + 1):
            t = k / n; w = thick * (1 - .45 * t) * (1 + (.9 * (1 - t * 5) ** 2 if deep == 0 and t < .2 else 0)); e = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); g = np.cross(d, e); base = len(v)
            for q in range(sides): s = q * 6.2832 / sides; v.append(p + (e * math.cos(s) + g * math.sin(s)) * w)
            rings.append(base)
            if k < n: p = p + d * long / n; d = d + r.normal(0, .11 + .03 * deep, 3) + np.array((0, 0, .05 if kind != 'poplar' else .12)); d /= np.linalg.norm(d)
        for a_, b_ in zip(rings, rings[1:]): f.extend((a_ + q, a_ + (q + 1) % sides, b_ + (q + 1) % sides, b_ + q) for q in range(sides))
        if deep >= (4 if kind == 'oak' else 3): ends.append((p, d)); return
        many_ = {'oak': (6, 4, 3, 3), 'poplar': (15, 3, 3), 'bush': (7, 4, 3)}[kind][deep]
        for q in range(many_):
            s = r.uniform(.30, 1) if deep == 0 else r.uniform(.35, 1); s = max(s, .16) if kind == 'poplar' else s; at = np.array(a, float) + (p - np.array(a, float)) * s; e = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); g = np.cross(d, e); s2 = q * 2.4 + r.uniform(-.5, .5); open_ = {'oak': r.uniform(.6, 1.15), 'poplar': r.uniform(.22, .42), 'bush': r.uniform(.5, 1.2)}[kind]; w = d * math.cos(open_) + (e * math.cos(s2) + g * math.sin(s2)) * math.sin(open_); limb(at, w / np.linalg.norm(w), long * {'oak': r.uniform(.58, .82), 'poplar': r.uniform(.20, .32) if deep == 0 else r.uniform(.5, .7), 'bush': r.uniform(.5, .8)}[kind], thick * r.uniform(.38, .55), deep + 1)
        ends.append((p, d))
    limb((0, 0, -.2), (0, 0, 1), {'oak': .44, 'poplar': .92, 'bush': .35}[kind], {'oak': .030, 'poplar': .018, 'bush': .02}[kind], 0); v = np.array(v); e = np.array([q[0] for q in ends]); top = e[:, 2].max(); v *= tall / top; e *= tall / top
    q = Nodes(f'bark-{name}'); at = q.place((3, 3, .7)); bark = q.set(colour=q.mix(q.noise(at, 2.2, 8, .7, (.35, .65)), (.055, .042, .032), (.17, .135, .10)), rough=.95, normal=q.bump(q.noise(at, 3, 8, .7), .8, .05)); trunk = many(f'{name}-wood', v, np.array(f), bark, smooth=True)
    spread = tall * {'oak': .060, 'poplar': .030, 'bush': .10}[kind]; pick = r.integers(0, len(e), leaves); at = e[pick] + r.normal(0, 1, (leaves, 3)) * spread * r.uniform(.3, 1.15, (leaves, 1)) * np.array((1, 1, .72)); at[:, 2] = np.maximum(at[:, 2], .05 * tall); mid = at.mean(0); out = at - mid; out /= np.linalg.norm(out, axis=1)[:, None]; nrm = out * .7 + r.normal(0, .7, (leaves, 3)) + (0, 0, .35); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; a = np.cross(nrm, r.normal(size=(leaves, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(nrm, a); s = tall * {'oak': .0125, 'poplar': .0085, 'bush': .02}[kind] * r.uniform(.65, 1.35, (leaves, 1)); q = np.stack([at - a * s, at + b * s * .55 + nrm * s * .12, at + a * s, at - b * s * .55 + nrm * s * .12], 1).reshape(-1, 3)
    clump = .8 + .35 * np.sin(pick * 12.9898) ; tone = np.array({'oak': (.052, .085, .018), 'poplar': (.075, .10, .022), 'bush': (.045, .075, .016)}[kind]) * (clump * r.uniform(.75, 1.25, leaves))[:, None]; tone = tone * (1 - .12 * r.uniform(0, 1, (leaves, 1))) + np.array((.16, .10, .02)) * .12 * r.uniform(0, 1, (leaves, 1)); crown = many(f'{name}-crown', q, np.arange(leaves * 4).reshape(-1, 4), living(f'leaf-{name}', .42, .55), np.repeat(tone, 4, 0)); return trunk, crown


def plant(kind, x, y, k=1.0, turn=0.0, squash=1.0):
    for o in kind: c = link(bpy.data.objects.new('copy', o.data)); c.location = (x, y, float(height(np.array(x, float), np.array(y, float))) - .05); c.scale = (k * squash, k * squash, k); c.rotation_euler.z = turn


def woods():
    oaks = [tree(f'oak{i}', 11, 100 + i, 'oak') for i in range(4)]; poplars = [tree(f'poplar{i}', 19, 110 + i, 'poplar', 22000) for i in range(3)]; bushes = [tree(f'bush{i}', 2.6, 120 + i, 'bush', 9000) for i in range(3)]; r = np.random.default_rng(130)
    c = curve(); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    for t in np.arange(0, s[-1], 11.5):  # Poplars along the lane to the town.
        p = np.array([np.interp(t, s, c[:, k]) for k in (0, 1)]); q = np.array([np.interp(t, s, d[:, k]) for k in (0, 1)])
        if p[1] < 84: continue
        for side in (-1, 1):
            if r.random() < .93: a = p + np.array((q[1], -q[0])) * side * 4.6 + r.normal(0, .35, 2); plant(poplars[r.integers(3)], *a, k=r.uniform(.78, 1.08), turn=r.uniform(0, 6.28))
    # Oaks: some to frame the field, the others in the hedges and in small woods.
    for x, y, k, i in ((-31, 40, 1.25, 0), (-39, 52, 1.05, 1), (-27, 62, .95, 2), (-46, 33, 1.3, 3), (-52, 70, 1.2, 0), (46, 150, 1.0, 1), (-34, 142, 1.1, 2), (-48, 150, 1.0, 3), (-24, 138, .9, 0)): plant(oaks[i], x, y, k, r.uniform(0, 6.28))
    n = 0
    while n < 1500:
        a = math.radians(r.uniform(-64, 66)); e = 190 + 2600 * r.random() ** 1.6; x, y = math.sin(a) * e, math.cos(a) * e; u, w = x * .92 + y * .38 + 40 * rough(x, y, 700, 90), -x * .38 + y * .92 + 40 * rough(x, y, 650, 91); hedge = min(abs(u / 170 - round(u / 170)) * 170, abs(w / 120 - round(w / 120)) * 120) < 3.5; wood = rough(x, y, 420, 131) > .62; ahead = (x - STRIP[0]) * ALONG[0] + (y - STRIP[1]) * ALONG[1]; side = abs(-(x - STRIP[0]) * ALONG[1] + (y - STRIP[1]) * ALONG[0])
        if not (hedge or wood) or (0 < ahead < 520 and side < 24 + ahead * .06) or float(off_lane(np.array(x), np.array(y))) < 9 or (-.10 < a < .21 and e < 520): continue
        plant(oaks[r.integers(4)], x, y, r.uniform(.6, 1.15) * (1 if hedge else 1.15), r.uniform(0, 6.28), 1.15); n += 1
    n = 0
    while n < 900:  # Bushes that make the hedges.
        a = math.radians(r.uniform(-64, 66)); e = 150 + 900 * r.random() ** 1.5; x, y = math.sin(a) * e, math.cos(a) * e; u, w = x * .92 + y * .38 + 40 * rough(x, y, 700, 90), -x * .38 + y * .92 + 40 * rough(x, y, 650, 91); du, dw = u / 170 - round(u / 170), w / 120 - round(w / 120)
        if min(abs(du) * 170, abs(dw) * 120) > 2 or float(off_lane(np.array(x), np.array(y))) < 6: continue
        plant(bushes[r.integers(3)], x, y, r.uniform(.8, 1.4), r.uniform(0, 6.28), 1.6); n += 1
    for x, y, k in ((-20.5, 47, 1.2), (-23.5, 45, 1.0), (-9.5, 48.5, .8), (-26, 36, 1.1), (-29, 33, .9), (-24, 26, .8), (-33, 24, 1.1)): plant(bushes[r.integers(3)], x, y, k, r.uniform(0, 6.28), 1.3)


# --- what people built ----------------------------------------------------------------------------


@cache
def planks(name, a, b, wear=.5):
    """Boards that have been out in the rain: each has its own shade, and paint that comes off."""
    n = Nodes(name); at = n.place(); g = n.new('ObjectInfo'); grain = n.noise(n.place((14, 14, .8)), 1.0, 8, .65, (.3, .7)); t = n.new('Attribute'); t.attribute_name = 'tint'; own = n.new('Mix'); own.data_type = 'RGBA'; own.blend_type = 'MULTIPLY'; own.inputs[0].default_value = 1; n.link(n.mix(grain, a, b), own.inputs[6]).link(t.outputs[0], own.inputs[7]); off = n.noise(n.place((2.2, 2.2, .5)), 1.0, 9, .7, (.66 - wear * .3, .72 - wear * .22)); s = n.new('SeparateXYZ'); c = n.new('TexCoord'); n.link(c.outputs['Object'], s.inputs[0]); low = n.ramp(s.outputs[2], .1, 1.1, .55, 0); return n.set(colour=n.mix(low, n.mix(off, own.outputs[2], (.21, .185, .155)), (.055, .050, .035)), rough=n.ramp(off, 0, 1, .55, .9), normal=n.bump(n.maths('SUBTRACT', grain, n.maths('MULTIPLY', off, .6)), .35, .008))


def boards(name, x0, x1, z0, tops, mat, wide=.17, seed=0, deep=.022):
    """A wall of upright boards along x; `tops(x)` is how high it is there."""
    r = np.random.default_rng(seed); v, f, c = [], [], []; x = x0
    while x < x1 - .02:
        w = min(wide * r.uniform(.92, 1.08), x1 - x); b = r.normal(0, .003); g = r.uniform(.72, 1.18); a = len(v); za, zb = tops(x + .004), tops(x + w - .004)
        for yy in (b, b + deep): v += [(x + .004, yy, z0 - r.uniform(0, .02)), (x + w - .004, yy, z0), (x + w - .004, yy, zb), (x + .004, yy, za)]
        f += [(a, a + 1, a + 2, a + 3), (a + 5, a + 4, a + 7, a + 6), (a + 1, a + 5, a + 6, a + 2), (a + 4, a, a + 3, a + 7), (a + 3, a + 2, a + 6, a + 7)]; c += [(g, g * r.uniform(.96, 1.02), g * .98)] * 8; x += w
    return link(many(name, np.array(v), np.array(f), mat, np.array(c)))


def shed(x, y, turn):
    """Where the planes sleep: boards on a frame, a roof of bent iron, and doors that stand open."""
    W, D, H, R = 11.0, 13.0, 3.7, 1.9; root = link(bpy.data.objects.new('shed', None)); wall = planks('wall', (.105, .155, .13), (.15, .21, .175), .55); frame = planks('frame', (.42, .39, .33), (.50, .47, .40), .5); parts = []; top = lambda u: H + R * (1 - (u / (W / 2)) ** 2) ** .8 * .98
    dw = 4.1  # Half the width of the door.
    parts.append(boards('left', -W / 2, -dw, 0, top, wall, seed=1)); parts.append(boards('right', dw, W / 2, 0, top, wall, seed=2)); parts.append(boards('over', -dw, dw, 3.35, top, wall, seed=3))
    for s in (-1, 1): o = boards('side', 0, D, 0, lambda u: H, wall, seed=4 + s); o.rotation_euler.z = math.pi / 2; o.location = (s * W / 2 + (.02 if s < 0 else 0), 0, 0); parts.append(o)
    for s, turn_ in ((-1, 0), (1, 0)):  # The doors, slid to the side.
        o = boards('door', -2.05, 2.05, .06, lambda u: 3.42, wall, seed=8 + s); o.location = (s * (dw + 1.35), -.10, 0); parts.append(o)
        for a, b in (((-2, .3), (2, 3.2)), ((-2, 3.2), (2, .3)), ((-2, .3), (2, .3)), ((-2, 3.2), (2, 3.2))): q = Vector((b[0] - a[0], 0, b[1] - a[1])); e = box('brace', (0, 0, 0), (q.length, .03, .14), frame); e.rotation_euler.y = -math.atan2(q.z, q.x); e.location = (s * (dw + 1.35) + (a[0] + b[0]) / 2, -.13, (a[1] + b[1]) / 2); parts.append(e)
    parts += [box('rail', (0, -.15, 3.5), (W + 4.4, .06, .09), painted('iron', (.05, .048, .045), .5, .7)), box('post', (-dw, -.02, 1.7), (.16, .1, 3.4), frame), box('post', (dw, -.02, 1.7), (.16, .1, 3.4), frame)]
    # The roof: iron sheets with waves in them, rusty at the seams.
    n = Nodes('sheets'); at = n.place(); rust = n.noise(n.place((.5, 1.6, .5)), 1.0, 9, .7, (.44, .66)); tin = n.set(colour=n.mix(rust, n.mix(n.noise(at, .8, 6), (.30, .30, .295), (.42, .415, .40)), (.21, .085, .038)), rough=n.ramp(rust, 0, 1, .42, .9), metal=n.ramp(rust, 0, 1, .55, 0), normal=n.bump(n.noise(at, 5, 6), .2, .01)); a = np.linspace(-1, 1, 42); ys = np.linspace(-.45, D + .3, 960); X = a * (W / 2 + .30); Z = np.array([top(np.clip(q, -W / 2 + .01, W / 2 - .01)) for q in X]) + .05; Z[0] -= .16; Z[-1] -= .16; YY, XX = np.meshgrid(ys, X, indexing='ij'); ZZ = Z[None] + .016 * np.sin(YY * 6.283 / .076 / 1.4); i = np.arange(YY.size).reshape(YY.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); parts.append(link(many('roof', np.stack([XX.ravel(), YY.ravel(), ZZ.ravel()], 1), f, tin, smooth=True)))
    # Inside: beams, a bench, drums, and a lamp that is already on.
    parts += [box('back', (0, D - .05, 2.4), (W, .05, 5.2), planks('inside', (.10, .08, .06), (.14, .11, .08), 0)), box('floor', (0, D / 2, .02), (W - .1, D, .05), painted('floor', (.16, .14, .12), .9)), box('bench', (-3.6, D - 1.4, .45), (3, .8, .9), planks('bench', (.24, .16, .10), (.3, .2, .12), 0))]; drum = painted('drum', (.22, .05, .03), .45, .3)
    for q, w in ((3.7, 1.2), (4.35, 1.6), (3.9, 2.0), (-4.7, .9)): m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=32, radius1=.29, radius2=.29, depth=.88); o = mesh_of('drum', m, drum); o.location = (q, w, .46); parts.append(o)
    parts.append(ball('bulb', (0, 4.2, 4.3), .13, glowing('bulb', (1, .60, .26), 1900)))
    parts.append(ball('bulb2', (-5.2, -.32, 3.05), .075, glowing('bulb2', (1, .60, .26), 120)))
    bpy.context.view_layer.update(); [keep_world_parent(o, root) for o in parts]
    root.location = (x, y, 0); root.rotation_euler.z = turn


def fence():
    """Old posts along the lane, with two rails."""
    c = curve(); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; wood = planks('fence', (.23, .20, .165), (.33, .29, .24), 0); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); r = np.random.default_rng(140); last = None; posts = []; v, f, t = [], [], []
    def bar(a, b, w, h): # noqa: E306
        a, b = np.array(a), np.array(b); q = b - a; q /= np.linalg.norm(q); e = np.cross(q, (0, 0, 1) if abs(q[2]) < .9 else (0, 1, 0)); e /= np.linalg.norm(e); g = np.cross(q, e); i = len(v); v.extend(p + e * m * w / 2 + g * k * h / 2 for p in (a, b) for m, k in ((1, 1), (-1, 1), (-1, -1), (1, -1))); f.extend([(i, i + 1, i + 5, i + 4), (i + 1, i + 2, i + 6, i + 5), (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7), (i, i + 3, i + 2, i + 1), (i + 4, i + 5, i + 6, i + 7)]); z = r.uniform(.75, 1.15); t.extend([(z, z, z)] * 8)
    for q in np.arange(0, s[-1], 2.6):
        p = np.array([np.interp(q, s, c[:, k]) for k in (0, 1)]); w = np.array([np.interp(q, s, d[:, k]) for k in (0, 1)]); a = p + np.array((-w[1], w[0])) * -4.3
        if not (17 < a[1] < 92 and a[0] < 0): last = None; continue
        z = float(height(*a)); lean = r.normal(0, .025, 2); top = np.array((a[0] + lean[0], a[1] + lean[1], z + 1.12 + r.normal(0, .03))); bar((*a, z - .2), top, .12, .12); posts.append((round(float(a[0]), 2), round(float(a[1]), 2)))
        if last is not None: bar(last + (0, 0, -.16), top + (0, 0, -.16 + r.normal(0, .02)), .035, .11); bar(last + (0, 0, -.58), top + (0, 0, -.58 + r.normal(0, .02)), .035, .11)
        last = top
    print('POSTS', posts)  # src/film/airfield.ts needs them: they hide the bus.
    if v: link(many('fence', np.array(v), np.array(f), wood, np.array(t)))


def bales():
    """Rolls of straw that have not been brought in yet."""
    n = Nodes('straw'); at = n.place((1, 1, 1)); s = n.noise(n.place((9, 60, 60)), 1.0, 6, .7, (.3, .7)); straw = n.set(colour=n.mix(s, (.24, .165, .06), (.52, .39, .17)), rough=.95, normal=n.bump(s, .9, .03))
    for x, y, t in ((-34, 84, .4), (-21, 104, 1.2), (-43, 100, 2.0), (-52, 120, .7), (-16, 122, .1), (36, 112, .5), (24, 158, 1.4), (-70, 105, 1.8), (68, 130, .3), (80, 160, 1.1)): m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=48, radius1=.75, radius2=.75, depth=1.3, matrix=Matrix.Rotation(math.pi / 2, 4, 'X')); o = mesh_of('bale', m, straw); b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = .08, 3; o.location = (x, y, float(height(np.array(float(x)), np.array(float(y)))) + .72); o.rotation_euler.z = t; o.data.shade_smooth()


def town():
    """The old town, where the bus has come from: roofs, a church, and the first windows with light in them."""
    r = np.random.default_rng(150); wall = [painted(f'plaster{i}', c, .9) for i, c in enumerate(((.55, .46, .35), (.50, .38, .27), (.60, .55, .47), (.44, .33, .25), (.48, .42, .36)))]; tile = [painted(f'tile{i}', c, .85) for i, c in enumerate(((.24, .075, .040), (.19, .065, .04), (.13, .085, .07)))]; lit = glowing('window', (1, .55, .20), 7); dark = painted('pane', (.02, .022, .028), .15)
    def house(x, y, w, d, h, roof, turn): # noqa: E306
        z = float(height(np.array(x), np.array(y))) - .5; root = link(bpy.data.objects.new('house', None)); m = bmesh.new(); a = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + roof), (-w / 2, h)]; fr, bk = [m.verts.new((u, -d / 2, q)) for u, q in a], [m.verts.new((u, d / 2, q)) for u, q in a]; m.faces.new(fr); m.faces.new(bk[::-1]); [m.faces.new((fr[(k + 1) % 5], fr[k], bk[k], bk[(k + 1) % 5])) for k in (0, 1, 4)]; o = mesh_of('walls', m, wall[r.integers(5)]); o.parent = root; m = bmesh.new()
        for s in (-1, 1): p = [m.verts.new(q) for q in ((s * (w / 2 + .3), -d / 2 - .3, h - .25), (s * (w / 2 + .3), d / 2 + .3, h - .25), (0, d / 2 + .3, h + roof + .12), (0, -d / 2 - .3, h + roof + .12))]; m.faces.new(p if s < 0 else p[::-1])
        o = mesh_of('roof', m, tile[r.integers(3)]); o.parent = root; o = box('stack', (w * .2, d * .15, h + roof * .9), (.7, .7, 2.0), tile[2]); o.parent = root
        for u in np.arange(-w / 2 + 1.1, w / 2 - .6, 1.7):
            for q in np.arange(1.7, h - .6, 2.7): o = box('window', (u, -d / 2 - .02, q), (.8, .06, 1.25), lit if r.random() < .34 else dark); o.parent = root
        for u in np.arange(-d / 2 + 1.2, d / 2 - .6, 2.1):
            for q in np.arange(1.7, h - .6, 2.7): o = box('window', (w / 2 + .02, u, q), (.06, .8, 1.25), lit if r.random() < .25 else dark); o.parent = root
        root.location = (x, y, z); root.rotation_euler.z = turn
    for k in range(78): a, b = r.uniform(-1, 1), r.uniform(0, 1); x, y = 34 + a * 78, 430 + b * 85 + 22 * a * a; house(x, y, r.uniform(7, 10), r.uniform(8, 13), r.uniform(5.4, 9.4), r.uniform(3.2, 5.0), r.normal(0, .35) + (1.57 if r.random() < .35 else 0))
    x, y = 44, 452; z = float(height(np.array(float(x)), np.array(float(y)))); stone = painted('church', (.46, .40, .32), .9); house(x + 13, y + 3, 13, 26, 11, 8, 1.4); box('tower', (x, y, z + 13), (7.4, 7.4, 28), stone); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=5.4, radius2=.05, depth=24); o = mesh_of('spire', m, painted('slate', (.085, .10, .105), .6)); o.location = (x, y, z + 39); [box('clock', (x + dx, y + dy, z + 22), s, glowing('clock', (1, .75, .42), 2.2)) for dx, dy, s in ((0, -3.72, (2.6, .05, 2.6)), (3.72, 0, (.05, 2.6, 2.6)))]


# --- all of it ------------------------------------------------------------------------------------


def heaven(file, strength=1.0):
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(str(Path(file).resolve())); e.interpolation = 'Cubic'; c, m = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value = (0, 0, -math.pi / 2); t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = strength


def stand_ins():
    """How much room everybody takes: the bus, the plane, the balloon and the bunny, as plain shapes."""
    red, blue, grey = painted('s-red', (.5, .02, .02), .3), painted('s-blue', (.05, .15, .4), .3), painted('s-grey', (.4, .4, .4), .5); a = math.radians(-56)
    o = box('bus', (-3.6, 15.5, 2.2), (2.4, 8.2, 4.4), red); o.rotation_euler.z = a; o = box('plane', (7, 23, 1.5), (1, 6, 1), blue); o.rotation_euler.z = math.radians(-40)
    for z in (1.0, 2.5): o = box('wing', (6.6, 22.4, z), (8.4, 1.3, .1), blue); o.rotation_euler.z = math.radians(-40)
    b = ball('balloon', (8.5, 80, 17), 8.5, red); b.scale.z = 1.15; box('basket', (8.5, 80, 4), (1.6, 1.6, 1.2), grey); ball('bunny', (-.2, 4.2, .6), .3, grey).scale.z = 2


def site(file, light=False):
    start(); earth()
    if not light: grass(); stalks(); flowers(); pebbles()
    woods(); shed(-15.5, 34, math.radians(18)); fence(); bales(); town(); heaven(file); sunlight(SUN, HIGH, 15, (1, .62, .34), wide=.55)


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around')), 'look'); file = next(a[6:] for a in sys.argv if a.startswith('--sky=')); site(file, '--light' in sys.argv)
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view((0, 0, EYE), top=22, bottom=-16.5, width=width, height=high)
    if what == 'plate': L.all_round((0, 0, EYE), width, high, **PLATE)
    if what == 'around': L.all_round((1, 12, 1.6), width, high)
    shoot(out, samples)
