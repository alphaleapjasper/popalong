"""Coco's jungle: old trees with moss on them, ferns, leaves as large as umbrellas, and one bough right in front of us, which is where Coco lives.
The camera is at the origin of the ground plan, EYE above the ground, and looks along +y; x runs to the right. src/film/jungle.ts has the same numbers. Everything is grown by this file.
python3 studio/shots/jungle.py <out> <width> <height> <samples> --page=1 --sky=<sky.exr> [--plate|--around|--shine] [--crop=left,right,bottom,top] [--bare] [--light] [--fruit=<folder>]"""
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
import street as S  # noqa: E402
from hall import ARG  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
EYE = 1.20
#: The bough on each page: x, y, how high its middle is, and how thick it is. Then the sun: how far to the right, how high, how strong; and what is there besides.
PAGES = {
    1: dict(bough=((-2.4, 1.55, .72, .062), (-1.3, 1.22, .90, .046), (-.5, 1.07, .955, .037), (.25, 1.03, .965, .034), (1.0, 1.13, 1.01, .030), (2.2, 1.55, 1.16, .022)), sun=(-38, 42), power=9.0, tint=(1, .88, .66), strength=1.35, seed=3),
    2: dict(bough=((-2.4, 1.40, 1.02, .058), (-1.2, 1.18, .955, .044), (-.4, 1.06, .935, .037), (.3, 1.03, .940, .035), (1.1, 1.12, .905, .032), (2.3, 1.45, .80, .026)), sun=(48, 46), power=10.0, tint=(1, .93, .78), strength=1.5, seed=11, garden=True),
    3: dict(bough=((-2.3, 1.62, 1.16, .024), (-1.1, 1.18, 1.00, .031), (-.3, 1.04, .955, .035), (.5, 1.06, .945, .037), (1.3, 1.22, .90, .046), (2.4, 1.60, .74, .060)), sun=(-62, 38), power=10.0, tint=(1, .86, .62), strength=1.75, seed=23, orchard=True),
    4: dict(bough=((-2.5, 1.20, .74, .060), (-1.2, 1.10, .84, .048), (-.3, 1.04, .895, .039), (.5, 1.03, .905, .036), (1.3, 1.12, .93, .031), (2.4, 1.45, 1.02, .024)), sun=(64, 36), power=10.5, tint=(1, .87, .66), strength=1.5, seed=31, river=True),
    5: dict(bough=((-2.4, 1.50, .80, .058), (-1.2, 1.18, .91, .045), (-.4, 1.05, .945, .037), (.3, 1.03, .945, .036), (1.1, 1.14, .915, .040), (2.3, 1.50, .80, .054)), sun=(-152, 15), power=10.0, tint=(1, .72, .46), strength=1.2, seed=47, valley=True),
}
#: Where the fruit hangs, and where the sunflower grows: the same numbers are in src/film/jungle.ts.
HOOKS = {2: dict(strawberry=(-.35, 1.12, 1.65), blueberries=(.36, 1.10, 1.62)), 3: dict(orange=(-.35, 1.12, 1.66), pear=(.03, 1.30, 1.74), grapes=(.37, 1.14, 1.66)), 4: dict(bluebird=(.33, 1.16, 1.34)), 5: dict(strawberry=(-.35, 1.14, 1.64), blueberries=(.36, 1.12, 1.62))}
N_ = int(ARG('page', '1')); PAGE = PAGES[N_]; R_ = np.random.default_rng(PAGE['seed'])
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bank(x, y):
    """How deep the river is cut into the ground: 0 on land, and 1 in the middle of it."""
    if 'river' not in PAGE: return np.zeros(np.broadcast(x, y).shape)
    x, y = np.asarray(x, float), np.asarray(y, float); mid = 4.3 + .10 * x + .5 * np.sin(x * .35 + .6); return smooth(2.9, 1.5, np.abs(y - mid) + .30 * A.rough(x, y, 1.6, 5))


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.hypot(x, y); h = .10 * A.rough(x, y, 5, 1) + .035 * A.rough(x, y, 1.1, 2) + .9 * smooth(8, 30, d) * (1 + A.rough(x, y, 22, 3)) - .62 * bank(x, y)
    if 'valley' in PAGE: out = smooth(3.2, 9, y) * smooth(-46, -30, np.degrees(np.arctan2(x, np.maximum(y, .01)))); far = np.maximum(d - 60, 0); h = h * (1 - out) - out * (1.2 + 26 * smooth(6, 70, d)) + smooth(120, 900, d) * (52 + 70 * A.rough(x, y, 900, 6) + 26 * A.rough(x, y, 330, 7)) + smooth(700, 2600, d) * 240 * (1 + .6 * A.rough(x, y, 1700, 8)); h = h + 0 * far
    return h


# --- leaves ---------------------------------------------------------------------------------------


@cache
def leaf_stuff(name, veins=9, through=.42, rough_=.44, slant=2.0):
    """A leaf with a rib, veins that leave it at an angle, and wax on its upper side. Light gets through it. Where on the leaf something is, is written into its corners."""
    q = Nodes(name); a, w = q.new('Attribute'), q.new('Attribute'); a.attribute_name, w.attribute_name = 'tint', 'where'; s = q.new('SeparateColor'); q.link(w.outputs[0], s.inputs[0]); u, t = q.maths('ABSOLUTE', q.maths('SUBTRACT', q.maths('MULTIPLY', s.outputs[0], 2.0), 1.0)), s.outputs[1]; rib = q.ramp(u, .015, .06, 1, 0); f = q.maths('FRACT', q.maths('SUBTRACT', q.maths('MULTIPLY', t, veins), q.maths('MULTIPLY', u, slant))); side = q.ramp(q.maths('ABSOLUTE', q.maths('SUBTRACT', f, .5)), .035, .13, 1, 0); line = q.maths('MAXIMUM', rib, q.maths('MULTIPLY', side, .6)); swell = q.maths('ADD', q.maths('SINE', q.maths('MULTIPLY', f, 3.14159)), q.maths('MULTIPLY', q.noise(q.place(), 90, 5, .6), .35)); pale = q.mix(.55, a.outputs[0], (.30, .42, .12)); c = q.mix(q.maths('MULTIPLY', line, .55), a.outputs[0], pale); c = q.mix(q.noise(q.place(), 7, 5, .6, (.45, .75)), c, q.mix(.35, c, (.10, .11, .02))); nrm = q.bump(q.maths('SUBTRACT', swell, q.maths('MULTIPLY', line, .8)), .35, .004); m = q.set(colour=c, rough=rough_, normal=nrm, spec=.32)
    tr, mx, br = q.new('BsdfTranslucent'), q.new('MixShader'), q.new('Mix'); br.data_type = 'RGBA'; br.blend_type = 'MULTIPLY'; br.inputs[0].default_value = 1; q.link(c, br.inputs[6]); br.inputs[7].default_value = (2.1, 2.0, .7, 1); q.link(br.outputs[2], tr.inputs[0]); mx.inputs[0].default_value = through; q.link(q.p.outputs[0], mx.inputs[1]).link(tr.outputs[0], mx.inputs[2]).link(mx.outputs[0], q.out.inputs[0]); return m


SHAPES = {
    'oval': lambda t: np.sin(np.pi * np.clip(t * .97 + .015, 0, 1) ** .85) ** .85,
    'heart': lambda t: np.where(t < .16, .80 + 1.2 * t, 1.0) * np.clip(1 - np.clip((t - .10) / .90, 0, 1) ** 1.9, 0, 1) ** .80 * 1.02,
    'strap': lambda t: np.clip(t / .10, .12, 1) ** .7 * np.clip(1 - np.clip((t - .55) / .45, 0, 1) ** 2.2, 0, 1) ** .7,
    'needle': lambda t: np.clip(t / .15, .3, 1) * (1 - np.clip(t, 0, 1) ** 1.6) ** .9,
}


def sheets(at, way, up, long, wide, shape='oval', rows=8, cols=4, droop=.5, fold=.18, slits=0, tones=((.030, .105, .012), (.045, .130, .016), (.022, .080, .014)), seed=1, ripple=.03):
    """Many leaves at once: each begins at `at`, points along `way`, turns its bright side `up`, and bends down as it gets longer. Returns corners, faces, colours, and where on its leaf each corner is."""
    r = np.random.default_rng(seed); at, way, up = (np.asarray(q, float) for q in (at, way, up)); n = len(at); long, wide, droop, fold = (np.broadcast_to(np.asarray(q, float), n) for q in (long, wide, droop, fold)); way = way / np.linalg.norm(way, axis=1)[:, None]; up = up - way * (up * way).sum(1)[:, None]; up /= np.maximum(np.linalg.norm(up, axis=1), 1e-6)[:, None]; side = np.cross(way, up); tones = np.array(tones); base = tones[r.integers(0, len(tones), n)] * r.uniform(.72, 1.30, (n, 1)); old = r.uniform(0, 1, n) < .05; base = np.where(old[:, None], np.array((.22, .15, .025)), base); phase = r.uniform(0, 6.28, n); v, c, w = [], [], []; p = at.copy(); ts = np.linspace(0, 1, rows + 1); half = SHAPES[shape](ts); cut = np.ones((rows + 1, n))
    if slits: cut = 1 - .72 * (np.abs(((ts[:, None] * slits + r.uniform(0, 1, n)) % 1) - .5) < .11) * (ts[:, None] > .12) * (ts[:, None] < .93)
    for i, t in enumerate(ts):
        a = droop * t ** 1.3; d = way * np.cos(a)[:, None] - up * np.sin(a)[:, None]; k = up * np.cos(a)[:, None] + way * np.sin(a)[:, None]
        for u in np.linspace(-1, 1, cols + 1):
            e = half[i] * np.where(abs(u) > .45, cut[i], 1); z = np.abs(u) * fold * wide * half[i] + ripple * wide * np.sin(t * 21 + phase + 2 * u) * abs(u); v.append(p + side * (u * e * wide)[:, None] + k * z[:, None]); c.append(base * (.90 + .16 * (1 - abs(u)))); w.append(np.tile((u * .5 + .5, t, 0), (n, 1)))
        p = p + d * (long / rows)[:, None]
    m = (rows + 1) * (cols + 1); v, c, w = (np.stack(q, 1).reshape(-1, 3) for q in (v, c, w)); b = np.arange(n)[:, None] * m; f = np.concatenate([b + np.array([[i * (cols + 1) + j, i * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j]]) for i in range(rows) for j in range(cols)]); return v, f, c, w


def join(parts):
    v, f, c, w, k = [], [], [], [], 0
    for a, b, d, e in parts: v.append(a); f.append(b + k); c.append(d); w.append(e); k += len(a)
    return tuple(np.concatenate(q) for q in (v, f, c, w))


def grown(name, parts, mat):
    v, f, c, w = parts if not isinstance(parts, list) else join(parts); o = A.many(name, v, f, mat, c, smooth=True); a = o.data.color_attributes.new('where', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([w, np.ones((len(w), 1))], 1).astype(np.float32).ravel()); return o


def tubes(lines, thick, tone=(.05, .10, .02), sides=6):
    """Stalks, as part of a plant."""
    parts = []
    for line, w in zip(lines, thick):
        p = np.asarray(line, float); n = len(p); w = np.broadcast_to(np.asarray(w, float), n); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, (.13, .31, .94)); e /= np.linalg.norm(e, axis=1)[:, None]; k = np.cross(d, e); a = np.arange(sides) * 2 * np.pi / sides; v = p[:, None] + (np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * k[:, None]) * w[:, None, None]; i = np.arange(n - 1)[:, None] * sides + np.arange(sides)[None]; j = np.arange(n - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides; f = np.stack([i, j, j + sides, i + sides], -1).reshape(-1, 4); parts.append((v.reshape(-1, 3), f, np.tile(tone, (n * sides, 1)).astype(float), np.tile((.3, .5, 0), (n * sides, 1)).astype(float)))
    return join(parts)


def arch(a, way, long, rise, fall, n=9):
    """A stalk that goes up and then over."""
    t = np.linspace(0, 1, n); way = np.array(way, float); way[2] = 0; way /= np.linalg.norm(way); p = np.array(a, float) + np.outer(t, way) * long + np.outer(rise * np.sin(np.pi * .5 * t ** .8) - fall * t ** 2.4, (0, 0, 1)); return p


# --- plants ---------------------------------------------------------------------------------------


def fern(seed, k=1.0):
    r = np.random.default_rng(seed); parts = []; many_ = r.integers(11, 16)
    for i in range(many_):
        a = i * 2.399 + r.normal(0, .2); long = k * r.uniform(.45, .75); line = arch((0, 0, 0), (math.cos(a), math.sin(a), 0), long * r.uniform(.75, 1), long * r.uniform(.55, .95), long * r.uniform(.25, .65), 26); parts.append(tubes([line], [np.linspace(.0045, .0010, 26) * k], (.10, .12, .03), 4)); d = np.gradient(line, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; up = np.cross(np.cross(d, (0, 0, 1)), d); up /= np.maximum(np.linalg.norm(up, axis=1), 1e-6)[:, None]; side = np.cross(d, up); t = np.linspace(0, 1, 26); size = long * .30 * np.sin(np.pi * np.clip(t * .93 + .09, 0, 1)) ** .8 * (1.05 - .55 * t)
        for sx in (-1, 1): j = slice(2, 26); parts.append(sheets(line[j], side[j] * sx + d[j] * .45 - up[j] * .12, up[j], size[j], size[j] * .13 + .004 * k, 'needle', 5, 2, .5, .15, 0, ((.045, .150, .014), (.060, .170, .018), (.035, .120, .014)), seed * 31 + i * 2 + (sx > 0), .10))
    return grown(f'fern{seed}', parts, leaf_stuff('fernleaf', 14, .45, .5, 1.0))


def umbrella(seed, k=1.0, slits=0):
    """Leaves like hearts, on stalks as tall as a child. Some have slits, so that the wind goes through."""
    r = np.random.default_rng(seed); parts = []; many_ = r.integers(6, 10)
    for i in range(many_):
        a = i * 2.399 + r.normal(0, .3); h = k * r.uniform(.45, .95); line = arch((0, 0, 0), (math.cos(a), math.sin(a), 0), h * r.uniform(.35, .7), h, h * .10, 10); parts.append(tubes([line], [np.linspace(.011, .006, 10) * k], (.06, .13, .03), 7)); e = np.array((math.cos(a), math.sin(a), -.35 + r.normal(0, .25))); s = k * r.uniform(.30, .48); parts.append(sheets([line[-1] - e * s * .10], [e], [(r.normal(0, .25), r.normal(0, .25), 1)], [s], [s * .40], 'heart', 34 if slits else 16, 8, r.uniform(.3, .9), r.uniform(.10, .28), slits, ((.022, .098, .014), (.030, .120, .016), (.040, .125, .018)), seed * 17 + i, .035))
    return grown(f'umbrella{seed}', parts, leaf_stuff('umbrellaleaf', 9, .36, .36, 1.6))


def banana(seed, k=1.0):
    r = np.random.default_rng(seed); parts = []; stem = np.array([(0, 0, 0), (.01, 0, .5), (0, .01, 1.0), (0, 0, 1.5)]) * k; parts.append(tubes([stem], [np.array((.10, .085, .070, .045)) * k], (.13, .16, .05), 10))
    for i in range(9): a = i * 2.399 + r.normal(0, .3); w = np.array((math.cos(a), math.sin(a), r.uniform(.7, 1.9))); long = k * r.uniform(1.2, 1.9); parts.append(sheets([(0, 0, 1.40 * k)], [w], [(-w[0] * .8, -w[1] * .8, 1.0)], [long], [long * .125], 'strap', 46, 6, r.uniform(1.1, 2.0), .30, r.integers(3, 9), ((.060, .165, .018), (.075, .185, .022)), seed * 13 + i, .05))
    return grown(f'banana{seed}', parts, leaf_stuff('bananaleaf', 34, .50, .32, .5))


def bush(seed, k=1.0, leaves=1500, long=.085):
    r = np.random.default_rng(seed); d = r.normal(size=(leaves, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; at = d * (r.uniform(.35, 1, (leaves, 1)) ** .5) * (.55, .55, .50) * k + (0, 0, .45 * k); keep = at[:, 2] > 0; at, d = at[keep], d[keep]; n = len(at); w = d + r.normal(0, .5, (n, 3)) + (0, 0, -.1); return grown(f'bush{seed}', sheets(at, w, r.normal(0, .5, (n, 3)) + (0, 0, 1.2) + d * .6, long * r.uniform(.7, 1.4, n), long * .30, 'oval', 4, 2, .6, .2, 0, ((.030, .100, .014), (.045, .125, .016), (.024, .078, .014), (.070, .150, .020)), seed), leaf_stuff('bushleaf', 8, .42, .36, 1.6))


def crown(seed, wide=2.6, leaves=9000):
    """The top of a tree: tufts of leaves on twigs, seen from below."""
    r = np.random.default_rng(seed); tufts = 130; c = r.normal(0, 1, (tufts, 3)); c /= np.linalg.norm(c, axis=1)[:, None]; c *= r.uniform(.4, 1, (tufts, 1)) ** .5; c = c * (wide, wide, wide * .34); pick = r.integers(0, tufts, leaves); at = c[pick] + r.normal(0, .23, (leaves, 3)) * (1, 1, .55); d = at - c[pick] + r.normal(0, .12, (leaves, 3)) + (0, 0, -.05); parts = [sheets(at, d, r.normal(0, .5, (leaves, 3)) + (0, 0, 1), r.uniform(.10, .20, leaves), .036, 'oval', 3, 2, .6, .2, 0, ((.040, .115, .012), (.055, .140, .016), (.030, .085, .012), (.085, .165, .020)), seed)]
    parts.append(tubes([[np.zeros(3), q * .5 + r.normal(0, .15, 3), q] for q in c[:60]], [np.array((.045, .022, .008))] * 60, (.10, .085, .06), 5)); return grown(f'crown{seed}', parts, leaf_stuff('crownleaf', 6, .52, .42, 1.6))


def put(o, x, y, k=1.0, turn=0.0, z=None, tip=0.0): c = link(bpy.data.objects.new('copy', o.data)); c.location = (x, y, float(height(x, y)) - .02 if z is None else z); c.scale = (k,) * 3; c.rotation_euler = (tip, 0, turn); return c


# --- wood -----------------------------------------------------------------------------------------


@cache
def mossy(name='mossy', much=.5, size=1.0):
    q = Nodes(name); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); g = q.new('NewGeometry'); s = q.new('SeparateXYZ'); q.link(g.outputs['Normal'], s.inputs[0]); up = q.ramp(s.outputs[2], -.5, .8); patch = q.noise(at, 3.2 / size, 7, .65, (.40, .62)); on = q.maths('MULTIPLY', q.ramp(q.maths('ADD', patch, q.maths('MULTIPLY', up, .6)), 1.25 - much, 1.7 - much), 1.0); tuft = q.noise(at, 160 / size, 5, .7); green = q.mix(tuft, (.030, .062, .008), (.120, .175, .022)); spots = q.noise(at, 11 / size, 6, .7, (.60, .72)); bark = q.mix(q.maths('MULTIPLY', spots, .6), a.outputs[0], (.24, .26, .20)); h = q.maths('ADD', q.maths('MULTIPLY', q.noise(at, 70 / size, 9, .75), q.maths('SUBTRACT', 1.0, on)), q.maths('MULTIPLY', q.maths('MULTIPLY', tuft, on), 2.2)); return q.set(colour=q.mix(on, bark, green), rough=.92, normal=q.bump(h, .75, .006 * size), spec=.22)


def moss(f, thick, name, many_=26000, low=-.2, long=.011, seed=5, span=(0, 1)):
    """Real moss, tuft by tuft, along a bough: thick on its sides and thin where somebody walks."""
    from scipy.interpolate import make_interp_spline as spline; r = np.random.default_rng(seed); t = r.uniform(*span, many_); c = f(t); g = spline(np.linspace(0, 1, len(thick)), np.array(thick, float), k=3); d = f(np.clip(t + .002, 0, 1)) - f(np.clip(t - .002, 0, 1)); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, (0, 0, 1)); e /= np.linalg.norm(e, axis=1)[:, None]; k = np.cross(e, d); a = r.uniform(0, 6.283, many_); o = np.cos(a)[:, None] * e + np.sin(a)[:, None] * k; patch = .5 + .5 * np.sin(t * 41 + 2 * np.sin(a * 2 + t * 17)) * np.sin(t * 97 + a * 3); keep = (np.sin(a) < .86) & (patch * .9 + .45 * (np.sin(a) > low) > r.uniform(.15, .95, many_)); at = c + o * (g(t) * 1.0)[:, None]; n = int(keep.sum()); w = o[keep] + r.normal(0, .55, (n, 3)) + (0, 0, .25); return link(grown(name, sheets(at[keep], w, r.normal(size=(n, 3)), long * r.uniform(.5, 1.7, n), long * .16, 'needle', 2, 1, .5, .1, 0, ((.055, .100, .010), (.090, .145, .016), (.120, .165, .024), (.040, .075, .010)), seed), leaf_stuff('mossleaf', 3, .40, .7, 1.0)))


def bough():
    p = np.array(PAGE['bough']); _, f = S.limb('bough', [tuple(q[:3]) for q in p], [q[3] for q in p], mossy('boughbark', .62, .5), 7 + N_, 150, .0040, .085, 9); moss(f, p[:, 3], 'boughmoss', 52000, long=.014); r = np.random.default_rng(80 + N_); parts = []; stuff = leaf_stuff('sprigleaf', 8, .42, .30, 1.6)
    for t, sx in ((.07, 1), (.13, -1), (.19, 1), (.83, -1), (.90, 1), (.96, -1)):  # Twigs near its ends, where they are in nobody's way.
        a = np.array(f(t)); line = arch(a, (r.normal(0, .6), -.35 + r.normal(0, .5), 0), r.uniform(.14, .26), r.uniform(.05, .20), r.uniform(.02, .16), 9); parts.append(tubes([line], [np.linspace(.0050, .0018, 9)], (.09, .085, .035), 6)); k = np.arange(2, 9).repeat(2); d = np.gradient(line, axis=0)[k]; n = len(k); parts.append(sheets(line[k], d * 22 + np.where(np.arange(n) % 2, 1, -1)[:, None] * np.cross(d, (0, 0, 1)) * 40 + r.normal(0, .15, (n, 3)), r.normal(0, .3, (n, 3)) + (0, -.5, 1), r.uniform(.070, .115, n), .021, 'oval', 9, 4, .7, .2, 0, seed=int(t * 100)))
    link(grown('sprigs', parts, stuff)); small = [fern(900 + i, .34) for i in range(2)]
    for i, t in enumerate((.04, .10, .165, .87, .94)): a = f(t); put(small[i % 2], a[0], a[1] + .02, r.uniform(.8, 1.25), r.uniform(0, 6), a[2] + .01)
    return f


def liana(a, b, sag, w, seed):
    r = np.random.default_rng(seed); a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 7)[:, None]; p = a + (b - a) * t - np.array((0, 0, 1)) * sag * 4 * t * (1 - t) + r.normal(0, .05, (7, 3)) * np.sin(np.pi * t); S.limb('liana', [tuple(q) for q in p], [w] * 7, mossy('lianabark', .45, .7), seed, 28, .02, .16, 6)


def forest():
    r = R_; trees = []; bark = mossy('treebark', .52, 2.2); gap = 34 if 'valley' in PAGE else 15; side = 1 if PAGE['seed'] % 2 else -1; tries = 0
    while len(trees) < 46 and tries < 4000:
        tries += 1; az = r.uniform(-72, 72); d = 3.6 + 26 * r.uniform() ** 1.25; near = abs(az - 3 * side) < gap
        if near and d < 15: continue
        if 'valley' in PAGE and az > -34 and d > 5: continue
        x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d
        if bank(x, y) > .05: continue
        w = r.uniform(.10, .34) * (1 + .4 * (d > 12)); w = min(w, d * .055)
        if any(math.hypot(x - a, y - b) < 1.0 + (w + q) * 2 for a, b, q in trees): continue
        trees.append((x, y, w)); z = float(height(x, y)); lean = r.normal(0, .35, 2); S.limb('trunk', [(x, y, z - .3), (x + lean[0] * .1, y + lean[1] * .1, z + .35), (x + lean[0] * .4, y + lean[1] * .4, z + 2.4), (x + lean[0], y + lean[1], z + 6.5), (x + lean[0] * 1.6, y + lean[1] * 1.6, z + 12), (x + lean[0] * 2.4, y + lean[1] * 2.4, z + max(18, d * 1.30))], (w * 2.0, w * 1.35, w, w * .88, w * .74, w * .50), bark, 200 + len(trees), int(np.clip(150 / d ** .5, 28, 110)), .010 + .0035 * d, .16, 6)
    print('trees', len(trees)); crowns = [crown(300 + i) for i in range(4)]
    for i in range(120):  # The roof, with a hole in it, through which the sun gets in.
        az = r.uniform(-180, 180); d = 26 * r.uniform(.02, 1) ** .6; x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; s_, h_ = PAGE['sun']; z = r.uniform(5.2, 11.5); hx, hy = math.sin(math.radians(s_)) * z / math.tan(math.radians(h_)), math.cos(math.radians(s_)) * z / math.tan(math.radians(h_)); hole = math.hypot(x - hx, (y - 1.2) - hy) < 3.0
        if hole or (abs(az) < gap and 5 < d < 20) or ('valley' in PAGE and -30 < az < 100): continue
        put(crowns[i % 4], x, y, r.uniform(.8, 1.35), r.uniform(0, 6), z)
    for i in range(16):
        a, b = (trees[r.integers(len(trees))] for _ in range(2))
        if a is b or min(math.hypot(*a[:2]), math.hypot(*b[:2])) > 17: continue
        liana((a[0], a[1], r.uniform(3, 6.5)), (b[0], b[1], r.uniform(3, 6.5)), r.uniform(1.0, 2.8), r.uniform(.012, .035), 400 + i)
    for i in range(9):
        az = r.uniform(18, 55) * r.choice((-1, 1)); d = r.uniform(2.6, 7)
        if 'valley' in PAGE and az > 0: continue
        x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; liana((x, y, 7), (x + r.normal(0, .3), y + r.normal(0, .3), r.uniform(.6, 1.9)), -.05, r.uniform(.010, .024), 430 + i)


def heliconia(seed, k=1.0):
    """Red and yellow boats, one above the other, between leaves like oars."""
    r = np.random.default_rng(seed); parts = []
    for i in range(7): a = i * 2.399 + r.normal(0, .3); w = np.array((math.cos(a), math.sin(a), 2.2)); parts.append(sheets([(0, 0, .05)], [w], [(-w[0], -w[1], .6)], [k * r.uniform(.8, 1.2)], [k * .085], 'strap', 26, 6, r.uniform(.5, 1.1), .25, 0, ((.040, .130, .016), (.055, .150, .018)), seed * 7 + i, .04))
    for j in range(2):
        line = arch((0, 0, 0), (r.normal(), r.normal(), 0), .16 * k, k * r.uniform(.95, 1.2), .04, 14); parts.append(tubes([line], [np.linspace(.010, .005, 14) * k], (.36, .05, .02), 7)); q = line[7:]; n = len(q); a = np.arange(n) * np.pi + r.uniform(0, 6); w = np.stack([np.cos(a), np.sin(a), np.full(n, .75)], 1); parts.append(sheets(q, w, np.stack([-np.cos(a) * .7, -np.sin(a) * .7, np.ones(n)], 1), np.linspace(.17, .07, n) * k, .022 * k, 'needle', 9, 4, -.3, .9, 0, ((.62, .035, .012), (.70, .060, .014)), seed + j, .0))
    return grown(f'heliconia{seed}', parts, leaf_stuff('heliconialeaf', 24, .34, .38, .6))


def undergrowth():
    r = R_; ferns, umbrellas, bananas, bushes = [fern(100 + i) for i in range(5)], [umbrella(110 + i, 1.0, (0, 6, 0, 7)[i]) for i in range(4)], [banana(120 + i) for i in range(3)], [bush(130 + i) for i in range(4)]; flowers = [heliconia(140 + i) for i in range(2)]; many_ = 0; gap = 40 if 'valley' in PAGE else 13
    for kinds, count, lo, hi, far, tall in ((ferns, 330, .7, 1.35, 20, .7), (umbrellas, 150, .75, 1.5, 22, .95), (bushes, 260, .6, 1.7, 26, 1.0), (bananas, 34, .8, 1.35, 20, 2.4), (flowers, 16, .8, 1.1, 11, 1.1)):
        n = 0; tries = 0
        while n < count and tries < 9000:
            tries += 1; az = r.uniform(-75, 75); d = 1.9 + (far - 1.9) * r.uniform() ** 1.45; k = r.uniform(lo, hi); x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; z = float(height(x, y)); up = math.degrees(math.atan2(z + tall * k - EYE, d))
            # Behind Coco one can look far into the forest.
            limit = -7 if abs(az) < gap else 4 if abs(az) < gap + 9 else 60
            if up > limit or bank(x, y) > .12 or (kinds is bananas and d < 4.5) or (kinds is flowers and (d < 3.2 or abs(az) < 16)) or ('valley' in PAGE and az > -40 and d > 3.6): continue
            put(kinds[r.integers(len(kinds))], x, y, k, r.uniform(0, 6.283)); n += 1
        many_ += n
    print('plants', many_); n = 5200; x, y = r.uniform(-9, 9, n), r.uniform(.4, 13, n); keep = bank(x, y) < .1; x, y = x[keep], y[keep]; n = len(x); a = r.uniform(0, 6.283, n); link(grown('litter', sheets(np.stack([x, y, height(x, y) + .008], 1), np.stack([np.cos(a), np.sin(a), r.normal(.02, .12, n)], 1), np.stack([r.normal(0, .3, n), r.normal(0, .3, n), np.ones(n)], 1), r.uniform(.05, .15, n), .028, 'oval', 5, 2, r.uniform(-.5, .8, n), .25, 0, ((.17, .085, .025), (.11, .055, .022), (.22, .13, .035), (.08, .050, .024)), 9), leaf_stuff('deadleaf', 8, .12, .7, 1.6)))


#: Mushrooms that grow out of the bough like shelves: x, y, how high their upper side is, and how large they are. The frog likes the first one.
SHELVES = {1: ((-.45, 1.01, 1.008, .145), (-.64, 1.03, .955, .085), (-.57, 1.00, .905, .060)), 4: ((.45, .985, .950, .145), (.63, .99, .900, .080)), 5: ((-.44, 1.01, .992, .145), (-.62, 1.02, .940, .080))}


#: A thinner bough below the other one, for pages with a frog: upright screens show it, and there the frog sits on its mushroom.
LOW = {1: 1, 4: 1, 5: 1}
LOW_SHELF = (-.17, .945, .775, .125)


def low_bough():
    if N_ not in LOW: return
    line = ((-2.1, 1.42, .34), (-1.2, 1.12, .60), (-.55, 1.00, .715), (-.10, .985, .735), (.35, 1.00, .775), (.95, 1.08, .895), (1.35, 1.17, .985)); thick = (.036, .031, .027, .025, .023, .021, .020)
    _, f = S.limb('lowbough', line, thick, mossy('lowbark', .62, .5), 27 + N_, 130, .0045, .085, 8); moss(f, np.array(thick), 'lowmoss', 24000, long=.012)


def shelves():
    for i, (x, y, z, s) in enumerate(SHELVES.get(N_, ()) + ((LOW_SHELF,) if N_ in LOW else ())):
        q = Nodes('shelf'); at = q.place(); ln = q.new('VectorMath'); ln.operation = 'LENGTH'; q.link(at, ln.inputs[0]); r_ = q.maths('ADD', ln.outputs['Value'], q.maths('MULTIPLY', q.noise(at, 18, 5, .6), .012)); ring = q.maths('ADD', .5, q.maths('MULTIPLY', q.maths('SINE', q.maths('MULTIPLY', r_, 330.0)), .5)); edge = q.ramp(r_, s * .82, s * .98); c = q.mix(ring, (.30, .13, .045), (.46, .25, .10)); c = q.mix(edge, c, (.80, .66, .42)); m = q.set(colour=c, rough=.62, normal=q.bump(q.maths('ADD', ring, q.noise(at, 160, 6, .7)), .35, .003), spec=.3); n, k = 26, 96; v, f = [], []; g = np.random.default_rng(i); ph = g.uniform(0, 6, 3)
        for side in (1, -1):
            for a in range(n + 1):
                t = a / n
                for b in range(k): w = b / k * 2 * math.pi; e = s * (1 + .05 * math.sin(w * 3 + ph[0]) + .03 * math.sin(w * 7 + ph[1]) + .012 * math.sin(w * 13 + ph[2])); v.append((math.cos(w) * e * t, math.sin(w) * e * t * .80, (-.004 * t * t + .003 * math.sin(t * 16) * (t > .3)) if side > 0 else -.034 * (1 - t ** 2.2) - .004 * t * t - .004 * (1 - t)))
        for side in range(2):
            o_ = side * (n + 1) * k
            for a in range(n):
                for b in range(k): q_ = (o_ + a * k + b, o_ + a * k + (b + 1) % k, o_ + (a + 1) * k + (b + 1) % k, o_ + (a + 1) * k + b); f.append(q_ if side == 0 else q_[::-1])
        o = link(A.many('shelf', np.array(v), np.array(f), m, smooth=True)); o.location = (x, y, z)


def frame_():
    """Leaves right beside us, so that one looks into the jungle from inside."""
    r = np.random.default_rng(60 + N_); parts, stalks = [], []
    for x, y, z, a, s, slits in ((-1.32, .86, 1.98, -.35, .46, 6), (-1.46, 1.02, 1.60, .15, .40, 0), (1.34, .90, 1.96, 3.5, .44, 7), (1.52, 1.12, 1.64, 2.9, .36, 0), (-1.25, .78, .56, .5, .36, 0), (1.22, .80, .60, 2.6, .38, 6)):
        w = np.array((math.cos(a), .25 + r.normal(0, .1), -.45 + r.normal(0, .15))); at = np.array((x, y, z)); parts.append(sheets([at], [w], [(-.2 * math.cos(a), -.75, .75)], [s], [s * .39], 'heart', 44 if slits else 22, 10, r.uniform(.4, .8), .16, slits, ((.030, .115, .016),), 70 + int(x * 10), .035)); stalks.append(np.array([at + w / np.linalg.norm(w) * s * .02, at - w * .16 + (0, 0, .03), at - w * .40 + (0, .05, -.15), at - w * .5 + (0, .1, -.7)]))
    parts.append(tubes(stalks, [.007] * len(stalks), (.07, .14, .03), 8)); link(grown('frame', parts, leaf_stuff('umbrellaleaf', 9, .36, .36, 1.6)))


def ground():
    n = Nodes('floor'); at = n.place(); m = n.set(colour=n.mix(n.noise(at, 3, 8, .7, (.35, .65)), n.mix(n.noise(at, 28, 6, .7), (.030, .020, .012), (.095, .062, .034)), (.040, .060, .014)), rough=.95, normal=n.bump(n.noise(at, 24, 9, .75), .9, .03), spec=.15); r_ = np.concatenate([np.linspace(0, 14, 160), np.geomspace(14.2, 40 if 'valley' not in PAGE else 5200, 60 if 'valley' not in PAGE else 420)]); a = np.radians(np.linspace(-180, 180, 721)); R, T = np.meshgrid(r_, a); X, Y = np.sin(T) * R, np.cos(T) * R; i = np.arange(R.size).reshape(R.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); link(A.many('floor', np.stack([X.ravel(), Y.ravel(), height(X, Y).ravel()], 1), f, m, smooth=True))


def far_wall():
    """Where one cannot see any further, there is still more forest."""
    if 'valley' in PAGE: return
    r = R_; crowns = [crown(320 + i, 3.4, 7000) for i in range(3)]
    for i in range(150): az = r.uniform(-85, 85); d = r.uniform(24, 36); put(crowns[i % 3], math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d, r.uniform(.9, 1.5), r.uniform(0, 6), r.uniform(.5, 13), r.uniform(-.6, .6))


# --- what is only on one page ---------------------------------------------------------------------


def twig(line, w, seed, leaf=(.085, .024), every=1, tones=((.030, .115, .016), (.045, .140, .018)), stuff='sprigleaf', wood=(.12, .095, .055), clear=.10, end=None):
    """A branch that something hangs from, with leaves along it. None is in front of what hangs there."""
    from scipy.interpolate import CubicSpline; r = np.random.default_rng(seed); p = np.array(line, float); f = CubicSpline(np.linspace(0, 1, len(p)), p); t = np.linspace(0, 1, 30); q = f(t); parts = [tubes([q], [np.linspace(w, w * .28, 30)], wood, 8)]; k = np.arange(3, 30, every).repeat(2); d = np.gradient(q, axis=0)[k]; d /= np.linalg.norm(d, axis=1)[:, None]; n = len(k); e = np.cross(d, r.normal(0, 1, (n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; at = q[k]; long = leaf[0] * r.uniform(.7, 1.3, n); way = e + d * .5 + (0, 0, -.25); end = p[-1] if end is None else np.array(end); tip = at + way / np.linalg.norm(way, axis=1)[:, None] * long[:, None]; keep = ~((np.hypot(tip[:, 0] - end[0], tip[:, 1] - end[1]) < clear) & (np.minimum(tip[:, 2], at[:, 2]) < end[2] + .01)); parts.append(sheets(at[keep], way[keep], r.normal(0, .35, (n, 3))[keep] + (0, -.6, 1), long[keep], leaf[1], 'oval', 9, 4, .7, .2, 0, tones, seed)); return link(grown('twig', parts, leaf_stuff(stuff, 8, .42, .30, 1.6)))


def extra(name, spots):
    """More of the same fruit, further back on the same branches. They are the ones the app has."""
    folder = ARG('fruit')
    if not folder: return
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(Path(folder) / f'{name}.glb')); new = [o for o in bpy.data.objects if o not in before]; meshes = [o for o in new if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    for o in meshes:
        if o.data.shape_keys: o.shape_key_clear()
    for at, k, turn in spots:
        for o in meshes: c = link(bpy.data.objects.new(f'more-{name}', o.data)); c.location = at; c.scale = (k,) * 3; c.rotation_euler = (0, 0, turn)
    for o in new: bpy.data.objects.remove(o)


def berry_twig(x, y, z): twig([(1.95, 1.60, 1.0), (1.45, 1.42, 1.62), (.95, 1.26, 1.83), (x + .14, y + .03, z + .13), (x + .02, y, z + .055), (x, y, z)], .012, 5, (.075, .021), 1, ((.055, .150, .040), (.070, .165, .050), (.045, .120, .040)))


def garden():
    if 'garden' not in PAGE: return
    r = np.random.default_rng(70); hook = HOOKS[2]; x, y, z = hook['strawberry']; root = np.array((-1.10, 1.50, 1.02)); S.limb('stump', [(-1.12, 1.56, -.2), (-1.12, 1.55, .4), (-1.10, 1.52, .98)], (.21, .17, .16), mossy('stumpbark', .75, 1.0), 91, 110, .006, .12); parts = []
    for i in range(17):  # A strawberry plant lives on an old stump.
        a = i * 2.399; h = r.uniform(.10, .24); line = arch(root, (math.cos(a), math.sin(a) * .8 - .15, 0), r.uniform(.08, .20), h, .02, 8); parts.append(tubes([line], [.0030], (.12, .19, .05), 6))
        for q in (-1.0, 0, 1.0): b = a + q; parts.append(sheets([line[-1]], [(math.cos(b), math.sin(b) - .1, -.10)], [(0, -.35, 1)], [r.uniform(.075, .10)], [.036], 'oval', 12, 6, .6, .22, 0, ((.040, .150, .018), (.055, .170, .022)), i * 9 + int(q) + 50, .05))
    parts.append(tubes([np.array([root, root + (.05, -.08, .42), root + (.26, -.20, .70), np.array((x - .12, y - .01, z + .125)), np.array((x - .025, y, z + .080)), np.array((x, y, z + .028)), np.array((x, y, z - .004))])], [np.array((.0054, .0050, .0046, .0042, .0038, .0036, .0034))], (.13, .22, .06), 8)); link(grown('strawberryplant', parts, leaf_stuff('berryleaf', 8, .42, .42, 1.5)))
    for i in range(3): a = 2.1 + i * 1.1; parts_ = [tubes([arch(root + (0, 0, .02), (math.cos(a), math.sin(a) - .3, 0), .16, .20, .16, 8)], [.0028], (.13, .22, .06), 6)]; link(grown('runner', parts_, leaf_stuff('berryleaf', 8, .42, .42, 1.5)))
    x, y, z = hook['blueberries']; berry_twig(x, y, z); extra('strawberry', (((-1.28, 1.42, 1.20), .55, 1.0), ((-1.02, 1.36, 1.14), .48, 2.0))); extra('blueberries', (((1.10, 1.34, 1.66), .75, 1.0), ((1.46, 1.44, 1.46), .8, 2.2), ((.86, 1.50, 1.80), .7, 3.1)))


def orchard():
    if 'orchard' not in PAGE: return
    h = HOOKS[3]; x, y, z = h['orange']; twig([(-1.8, 1.5, 2.35), (-1.3, 1.36, 2.02), (-.80, 1.20, 1.98), (x - .06, y, z + .15), (x, y, z)], .020, 5, (.105, .028)); twig([(-1.7, 2.0, 2.45), (-1.3, 1.9, 2.1), (-1.0, 1.8, 1.92), (-.85, 1.75, 1.74)], .016, 6, (.105, .028)); twig([(-1.3, 1.36, 2.02), (-1.25, 1.3, 1.85), (-1.12, 1.28, 1.72)], .009, 7, (.10, .027))
    x, y, z = h['pear']; twig([(.75, 2.0, 2.75), (.45, 1.65, 2.25), (.20, 1.42, 2.02), (x + .03, y + .02, z + .12), (x, y, z)], .018, 8, (.090, .030), 1, ((.060, .165, .020), (.075, .185, .024))); twig([(.45, 1.65, 2.25), (.10, 1.80, 2.12), (-.22, 1.90, 1.96)], .011, 9, (.09, .030), 1, ((.060, .165, .020), (.075, .185, .024)))
    x, y, z = h['grapes']; twig([(1.9, 1.5, 2.2), (1.3, 1.36, 2.12), (.85, 1.24, 2.00), (x + .06, y + .01, z + .14), (x, y, z)], .014, 10, (.13, .058), 2, ((.055, .125, .020), (.075, .145, .022)), clear=.14); extra('orange', (((-1.12, 1.28, 1.70), .95, 1.0), ((-.85, 1.75, 1.73), .95, 2.0), ((-1.02, 1.83, 1.98), .9, 3.0), ((-1.45, 1.42, 2.08), .9, 4.0))); extra('pear', (((-.22, 1.90, 1.95), .95, 1.0), ((.62, 1.80, 2.30), .9, 2.4)))


def river():
    if 'river' not in PAGE: return
    x, y, z = HOOKS[4]['bluebird']; twig([(1.95, 1.5, 1.08), (1.35, 1.36, 1.27), (.80, 1.22, 1.34), (x, y, z - .010), (x - .16, y - .02, z + .02), (x - .26, y - .02, z + .06)], .013, 15, (.085, .026), 1, end=(x, y, z + .20), clear=.17)
    q = Nodes('river'); at = q.place((1, .55, 1)); ripple = q.maths('ADD', q.maths('MULTIPLY', q.noise(at, 3.5, 3, .5), 1.0), q.maths('MULTIPLY', q.noise(at, 16, 4, .55), .22)); m = q.set(colour=(.030, .050, .030), rough=.045, normal=q.bump(ripple, .30, .05), spec=.5); q.p.inputs['Transmission Weight'].default_value = .35; q.p.inputs['IOR'].default_value = 1.33; o = plane('water', -40, 40, .5, 12, m, -.17); r = np.random.default_rng(12); stone = mossy('rivermoss', .55, .8)
    for i in range(46):
        x = r.uniform(-7, 7); y = 4.3 + .10 * x + .5 * math.sin(x * .35 + .6) + r.choice((-1, 1)) * r.uniform(1.5, 2.6); w = r.uniform(.08, .34); m_ = bmesh.new(); bmesh.ops.create_icosphere(m_, subdivisions=4, radius=1)
        for v in m_.verts: p = v.co; k = 1 + .16 * math.sin(p.x * 3 + i) + .12 * math.sin(p.y * 4 + i * 2) + .06 * math.sin(p.z * 9 + p.x * 7); v.co = p * k
        s_ = mesh_of('stone', m_, stone); s_.data.shade_smooth(); s_.location = (x, y, float(height(x, y)) + w * .05); s_.scale = (w * r.uniform(1, 1.6), w * r.uniform(.8, 1.2), w * r.uniform(.45, .75)); s_.rotation_euler.z = r.uniform(0, 6); a = s_.data.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile((.16, .155, .14, 1), (len(s_.data.vertices), 1)).astype(np.float32).ravel())
    parts = []
    for x, y, s in PADS + tuple((r.uniform(-3.5, 3.8), r.uniform(3.0, 5.4), r.uniform(.08, .16)) for _ in range(22)):  # Lily pads, each with its slit.
        t = np.linspace(.12, 6.16, 34); g = r.uniform(0, 6.28); v = [(x, y, -.158)] + [(x + math.cos(a + g) * s * q, y + math.sin(a + g) * s * q, -.160 + .012 * q ** 6 * (1 + .4 * math.sin(a * 7))) for q in (.5, 1.0) for a in t]; f = [(0, 1 + i, 2 + i, 2 + i) for i in range(33)] + [(1 + i, 35 + i, 36 + i, 2 + i) for i in range(33)]; c = np.tile(np.array((.060, .150, .024)) * r.uniform(.8, 1.2), (len(v), 1)); w_ = [(.5, .5, 0)] + [(.5 + .5 * q, (a / 6.28), 0) for q in (.5, 1.0) for a in t]; parts.append((np.array(v), np.array(f), c, np.array(w_, float)))
    for kind in range(1): link(grown('pads', [(v, f, c, w) for v, f, c, w in parts], leaf_stuff('padleaf', 11, .25, .28, 0.0)))


#: The lily pad that the frog likes, and two more: x, y, and how large.
PADS = ((.52, 1.95, .16), (.92, 2.35, .13), (-.30, 2.6, .11))


def valley():
    if 'valley' not in PAGE: return
    x, y, z = HOOKS[5]['strawberry']; twig([(-1.5, 1.6, 1.5), (-1.1, 1.36, 1.80), (-.72, 1.22, 1.86), (x - .06, y, z + .13), (x, y, z)], .008, 21, (.075, .034), 1, ((.040, .150, .018), (.055, .170, .022)), wood=(.13, .22, .06)); berry_twig(*HOOKS[5]['blueberries'])
    r = np.random.default_rng(90); kinds = [crown(340 + i, 5.5, 5200) for i in range(4)]; n = 0
    while n < 5200:
        az = r.uniform(-50, 64); d = 30 + 1700 * r.uniform() ** 2.3; x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; z = float(height(x, y)); put(kinds[n % 4], x, y, r.uniform(.8, 1.6) * (1 + d / 900), r.uniform(0, 6), z + r.uniform(.5, 3) * (1 + d / 900), r.normal(0, .12)); n += 1
    # A cliff on the left, and a river that falls from it.
    q = Nodes('cliff'); at = q.place((.05, .05, .02)); col = q.place((.42, .42, .030)); bed = q.place((.02, .02, .55)); streak = q.noise(col, 2.2, 8, .65, (.30, .70)); layer = q.noise(bed, 1.6, 6, .6, (.36, .64)); s_ = q.new('SeparateXYZ'); q.link(q.new('NewGeometry').outputs['Normal'], s_.inputs[0]); ledge = q.ramp(q.maths('ADD', s_.outputs[2], q.maths('MULTIPLY', q.noise(at, 5, 8, .7), .7)), .55, .85); stone = q.mix(streak, q.mix(layer, (.085, .070, .056), (.235, .195, .150)), (.050, .046, .040)); rock = q.set(colour=q.mix(ledge, stone, (.050, .085, .020)), rough=.95, normal=q.bump(q.maths('ADD', q.maths('MULTIPLY', streak, .8), q.maths('ADD', q.maths('MULTIPLY', layer, .6), q.noise(at, 14, 10, .75))), 1.0, 1.6)); g = np.linspace(-1, 1, 420); h = np.linspace(0, 1, 240); G, H = np.meshgrid(g, h); cx, cy = -46, 118; X = cx + G * 44; Y = cy - 10 * (1 - G ** 2) + 5 * A.rough(X, H * 60, 17, 2) + 2.2 * A.rough(X, H * 60, 5, 3) + 6 * (1 - H) - 3.4 * np.abs(A.rough(X, H * 9, 3.1, 7)) - 2.0 * np.abs(A.rough(X, H * 14, 1.4, 8)) - 1.6 * np.abs(np.sin(H * 11 + 1.5 * A.rough(X, H * 60, 20, 9))); side_ = smooth(.42, 1.0, G + .10 * A.rough(X, H * 60, 9, 10)); Y = Y + side_ ** 1.5 * 46; Z = -30 + H * (62 - 40 * side_ ** 1.6 + 7 * A.rough(X, X * 0, 13, 12) * (1 - side_)) + 3 * A.rough(X, Y, 25, 4) * H; i = np.arange(G.size).reshape(G.shape); link(A.many('cliff', np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), rock, smooth=True))
    for k in range(46): x = cx + r.uniform(-44, 44); put(kinds[k % 4], x, cy + r.uniform(-5, 12), r.uniform(.9, 1.5), r.uniform(0, 6), 33 + r.uniform(-1, 4) + 3 * float(A.rough(x, cy, 25, 4)) + 7 * float(A.rough(x, 0, 13, 12)) - 40 * float(smooth(.42, 1.0, (x - cx) / 44)) ** 1.6)
    for k in range(150): h_ = r.uniform(.05, .95); x = cx + r.uniform(-44, 44); put(kinds[k % 4], x, cy - 13 + 10 * ((x - cx) / 44) ** 2 + 6 * (1 - h_) - r.uniform(0, 2), r.uniform(.25, .62), r.uniform(0, 6), -30 + h_ * 62) if abs(x - FALL[0]) > 5.5 else None
    q = Nodes('fall'); at = q.place((3.2, 3.2, .050)); foam = q.set(colour=(.86, .90, .94), rough=.6, glow=(.75, .85, 1.0), power=.10); lines = q.noise(at, 2.0, 7, .70, (.42, .66)); q.link(lines, q.p.inputs['Alpha']); X, H = np.meshgrid(np.linspace(-1, 1, 24), np.linspace(0, 1, 60)); w = 1.9 + 2.6 * (1 - H) ** 1.8; x = FALL[0] + X * w; y = FALL[1] - 14 - 5 * (1 - H) ** .6 - 1.2 * np.cos(X * 1.5); z = -30 + H * 63; i = np.arange(X.size).reshape(X.shape); link(A.many('fall', np.stack([x.ravel(), y.ravel(), z.ravel()], 1), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), foam, smooth=True))


FALL = (-40, 118)


def stand_ins():
    c = painted('s-coco', (.10, .34, .03), .5); f = next(o for o in bpy.data.objects if o.name.startswith('bough')); del f; o = ball('coco', (0, 1.04, 1.13), .08, c); o.scale = (2.2, .6, .9)
    for i, (n, h) in enumerate(HOOKS.get(N_, {}).items()): ball(n, (h[0], h[1], h[2] - .10), .055, painted(f's-{n}', ((.6, .02, .02), (.03, .06, .4), (.1, .03, .2))[i % 3], .4))


def shining():
    """Only where water is, for the app: white there, and black everywhere else."""
    white, black = glowing('white', (1, 1, 1), 1.0), painted('black', (0, 0, 0), 1.0)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials: o.data.materials[0] = white if o.name.startswith('water') else black
    bpy.context.scene.world = None


def site():
    start(); bpy.context.scene.cycles.max_bounces = 8; bpy.context.scene.cycles.transparent_max_bounces = 12; ground(); bough(); forest(); far_wall(); river(); garden(); orchard(); valley(); shelves(); low_bough()
    if '--light' not in sys.argv: undergrowth(); frame_()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around', '--shine')): stand_ins()
    A.heaven(ARG('sky'), PAGE['strength']); s, h = PAGE['sun']; sunlight(math.radians(s), math.radians(h), PAGE['power'], PAGE['tint'], wide=1.2); d = bpy.data.lights.new('sky-behind-us', 'AREA'); d.shape, d.size, d.size_y, d.energy, d.color = 'RECTANGLE', 3.4, 2.0, PAGE.get('fill', 62), (.93, 1, .86); o = link(bpy.data.objects.new('sky-behind-us', d)); o.location = (.5, -1.7, 3.0); o.rotation_euler = (math.radians(52), 0, math.radians(8))


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around', '--shine')), 'look'); site(); at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-22, width=width, height=high)
    if what in ('plate', 'shine'): L.all_round(at, width, high, **PLATE)
    if what == 'shine': shining()
    if what == 'around': L.all_round((0, .95, EYE), width, high)
    shoot(out, samples)
