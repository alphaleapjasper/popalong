"""What Coco likes: python3 studio/shots/fruit.py <out folder> [name ...]
A strawberry, blueberries, an orange, a pear and a sunflower. Each hangs from its stalk, which ends at the origin, or grows out of the ground there. The app swings it."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth, srgb  # noqa: E402

OUT = Path(sys.argv[1]); NAMES = [a for a in sys.argv[2:] if not a.startswith('--')]; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0010))
bald = lambda x: np.concatenate([np.stack([x * 0, x * 0 + 1, x * 0], 1), 0 * x[:, None]], 1)
def spiral(n, k=2.399963): i = np.arange(n) + .5; return i / n, i * k


def pores(scale, strength, far, wet=False, invert=True):
    def bumps(t, p):
        g, v, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeBump'); v.inputs['Scale'].default_value = scale; t.links.new(g.outputs['Position'], v.inputs['Vector']); b.invert = invert; b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = strength, far; t.links.new(v.outputs['Distance'], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])
    return bumps


def leaf_sheet(work, name, tone, vein, n=512, waves=9):
    """The upper side of a leaf, from its stalk (below) to its tip."""
    y, x = np.mgrid[0:n, 0:n] / (n - 1); u, t = x * 2 - 1, 1 - y; g = np.random.default_rng(3); cloud = nd.gaussian_filter(g.standard_normal((n, n)), 18); cloud /= cloud.std(); fine = nd.gaussian_filter(g.standard_normal((n, n)), 1.5); fine /= fine.std(); rib = np.exp(-(u / .030) ** 2); side = np.exp(-((((t * waves - np.abs(u) * 2.2) % 1) - .5) / .075) ** 2) * (np.abs(u) > .02); lines = np.maximum(rib, side * .65); c = np.array(tone) * (1 + .10 * cloud + .05 * fine)[..., None]; c = c * (1 - lines[..., None] * .55) + np.array(vein) * lines[..., None] * .55; Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(work / f'{name}.png')


def blade(m, at, way, up, long, wide, curl=.25, fold=.20, rows=14, cols=6, shape=lambda t: math.sin(math.pi * min(1, t * .92 + .06)) ** .75, teeth=0.0):
    """One leaf or petal, that bends as it gets longer. `way` is where it points, and `up` is its bright side."""
    uv = m.loops.layers.uv.verify(); way, up = Vector(way).normalized(), Vector(up); up = (up - way * up.dot(way)).normalized(); side = way.cross(up); p = Vector(at); g = []
    for i in range(rows + 1):
        t = i / rows; w = wide * shape(t) * (1 + teeth * (i % 2)); a = curl * t; d = way * math.cos(a) - up * math.sin(a); n_ = up * math.cos(a) + way * math.sin(a); g.append([m.verts.new(p + side * u * w + n_ * (abs(u) * w * fold)) for u in np.linspace(-1, 1, cols + 1)]); p = p + d * long / rows
    for i in range(rows):
        for j in range(cols):
            f = m.faces.new((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uv].uv = (a / cols, b / rows)
    return p


def stalk(m, line, r):
    line = [Vector(p) for p in line]; prev = None
    for i, p in enumerate(line):
        d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized(); a = d.orthogonal().normalized(); b = d.cross(a); w = r if isinstance(r, float) else r[i]; ring = [m.verts.new(p + (a * math.cos(q) + b * math.sin(q)) * w) for q in np.linspace(0, 2 * math.pi, 11)[:-1]]
        if prev: [setattr(m.faces.new((prev[j], prev[(j + 1) % 10], ring[(j + 1) % 10], ring[j])), 'smooth', True) for j in range(10)]
        prev = ring


def two_sided(mat): mat.use_backface_culling = False; return mat


def strawberry():
    """Large and ripe, with its seeds in small hollows, and a green collar."""
    work = OUT / 'strawberry'; H, W = .115, .050; J = {'stem': (0, 0, 0), 'fruit': (0, 0, -.045)}
    def wide(t): return W * np.clip(np.sin(np.clip(t * .93 + .10, 0, 1) ** .62 * math.pi), 0, 1) ** .80 * 1.02
    t_, a_ = spiral(190); t_ = .04 + .93 * t_; r_ = wide(t_); seeds = np.stack([np.cos(a_) * r_, np.sin(a_) * r_, -.040 - t_ * H], 1)
    def shape(P):
        s = Space(np.stack(P)); x, y, z = s.x, s.y, s.z; t = np.clip((-.040 - z) / H, 0, 1); r = np.sqrt(x * x + y * y); lump = 1 + .035 * np.sin(np.arctan2(y, x) * 3 + 1) * (1 - t); d = np.maximum((r - wide(t) * lump) * .80, np.maximum(z + .040, -.040 - H - z)); return smax(d, z + .046 - .2 * np.clip(.03 - r, 0, 1), .010), {'fruit': d, 'stem': r + 1}
    from scipy.spatial import cKDTree; tree = cKDTree(seeds)
    def skin(v, n, parts):
        x, y, z = v.T; d, _ = tree.query(v); a = noise(v, .03, 1); t = np.clip((-.040 - z) / H, 0, 1); c = np.array([.62, .014, .012]) * (1 + .14 * a)[:, None]; pale = smooth(.13, .02, t); c = c * (1 - pale[:, None] * .6) + np.array([.85, .42, .18]) * pale[:, None] * .6; pit = np.exp(-(d / .0042) ** 2); c = c * (1 - pit[:, None] * .45); seed = smooth(.0021, .0014, d); c = c * (1 - seed[:, None]) + np.array([.80, .52, .12]) * seed[:, None]; return c, .24 + .18 * seed, bald(x)
    fine = shape
    def pitted(P): d, parts = fine(P); Q = np.stack([q.ravel() for q in P], 1); near = np.full(len(Q), 1.0); k = np.abs(d.ravel()) < .010; near[k] = tree.query(Q[k])[0]; near = near.reshape(d.shape); return d + .0026 * np.exp(-(near / .0036) ** 2) - .0019 * np.exp(-(near / .0015) ** 2), parts
    b = Body('strawberry', work, J, {'fruit': 'stem'}, pitted, skin, (-.062, -.062, -.164), (.062, .062, -.026), STEP, 9000, 1024, .02, cage=(.0012, .0036)); m = bmesh.new(); r = np.random.default_rng(5)
    for i in range(11): a = i * 2.399 + r.normal(0, .1); w = Vector((math.cos(a), math.sin(a), .10 + r.normal(0, .14))); blade(m, w * .004 + Vector((0, 0, -.0405)), w, (0, 0, 1), r.uniform(.040, .052), r.uniform(.0085, .0115), r.uniform(.5, 1.5) * (1 if i % 3 else -.5), .25)
    leaf_sheet(work, 'collar', (.105, .285, .040), (.30, .46, .12)); b.add('collar', m, two_sided(paint(work, 'leaf', rough=.55, colour='collar.png')), 'fruit'); m = bmesh.new(); stalk(m, [(0, 0, 0), (.002, .001, -.014), (.001, 0, -.028), (0, 0, -.042)], .0032); b.add('stalk', m, paint(work, 'stalk', (.16, .30, .06), .55), 'stem', None); b.save(OUT / 'strawberry.glb')


def orange():
    work = OUT / 'orange'; R = .058; J = {'stem': (0, 0, 0), 'fruit': (0, 0, -.03)}; C = -.030 - R
    def shape(P): s = Space(np.stack(P)); r = np.sqrt(s.x ** 2 + s.y ** 2); d = np.sqrt(s.x ** 2 + s.y ** 2 + ((s.z - C) / .965) ** 2) - R; d = d + .0045 * np.exp(-(r / .012) ** 2) * (np.abs(s.z - C) > R * .5); return d, {'fruit': d, 'stem': r + 1}
    def skin(v, n, parts): x, y, z = v.T; a, b = noise(v, .035, 1), noise(v, .0035, 2); c = np.array([.86, .255, .008]) * (1 + .09 * a + .05 * b)[:, None]; green = smooth(.026, .006, np.hypot(x, y)) * (z > C) * .5; c = c * (1 - green[:, None]) + np.array([.30, .30, .02]) * green[:, None]; return np.clip(c, 0, 1), .30 + .04 * a, bald(x)
    b = Body('orange', work, J, {'fruit': 'stem'}, shape, skin, (-.064, -.064, -.152), (.064, .064, -.022), STEP * 1.1, 5000, 1024, .02, bumps=pores(420, .55, .0009, invert=False), cage=(.0012, .0036)); m = bmesh.new(); r = np.random.default_rng(6)
    for i in range(5): a = i * 1.2566; w = Vector((math.cos(a), math.sin(a), -.05)); blade(m, Vector((0, 0, -.0325)), w, (0, 0, 1), .010, .0040, .6, .1, 4, 2)
    b.add('star', m, two_sided(paint(work, 'star', (.13, .20, .035), .6)), 'fruit'); m = bmesh.new()
    for a, long, tip in ((.4, .092, .15), (3.3, .078, -.05)): w = Vector((math.cos(a), math.sin(a) * .7, tip)); blade(m, w * .006 + Vector((0, 0, -.008)), w, (-.1, -.35, 1), long, .0205, .55, .22)
    leaf_sheet(work, 'leaf', (.030, .150, .018), (.16, .30, .05)); b.add('leaves', m, two_sided(paint(work, 'leaf', rough=.30, colour='leaf.png')), 'stem'); m = bmesh.new(); stalk(m, [(0, 0, 0), (.001, 0, -.012), (0, 0, -.024), (0, 0, -.034)], .0036); b.add('stalk', m, paint(work, 'stalk', (.15, .17, .05), .7), 'stem'); b.save(OUT / 'orange.glb')


def pear():
    work = OUT / 'pear'; J = {'stem': (0, 0, 0), 'fruit': (0, 0, -.03)}
    def shape(P): s = Space(np.stack(P)); r = np.sqrt(s.x ** 2 + s.y ** 2); d = smin(s.ball((0, 0, -.118), (.0530, .0530, .0490)), s.ball((.0, 0, -.060), (.0270, .0270, .0330)), .038); d = d + .0055 * np.exp(-(r / .010) ** 2); d = d + .0016 * np.sin(np.arctan2(s.y, s.x) * 5) * smooth(-.14, -.17, s.z); return d, {'fruit': d, 'stem': r + 1}
    def skin(v, n, parts): x, y, z = v.T; a, b = noise(v, .04, 1), noise(v, .012, 2); c = np.array([.36, .52, .045]) * (1 + .10 * a + .05 * b)[:, None]; sun = smooth(.0, .9, n[:, 0] * .7 - n[:, 1] * .4 + .2 * a) * .38; c = c * (1 - sun[:, None]) + np.array([.68, .52, .05]) * sun[:, None]; spots = smooth(1.55, 1.9, noise(v, .0032, 5)); c = c * (1 - spots[:, None] * .6) + np.array([.22, .22, .05]) * spots[:, None] * .6; rust = smooth(.018, .004, np.hypot(x, y)) * (.5 + .3 * b).clip(0, 1); c = c * (1 - rust[:, None]) + np.array([.26, .16, .05]) * rust[:, None]; return np.clip(c, 0, 1), .34 + .05 * b, bald(x)
    b = Body('pear', work, J, {'fruit': 'stem'}, shape, skin, (-.060, -.060, -.174), (.060, .060, -.020), STEP * 1.1, 6000, 1024, .02, bumps=pores(800, .15, .0004), cage=(.0012, .0036)); m = bmesh.new(); stalk(m, [(0, 0, 0), (.004, 0, -.010), (.0035, 0, -.022), (0, 0, -.034)], [.0040, .0030, .0028, .0036]); b.add('stalk', m, paint(work, 'stalk', (.13, .085, .035), .8), 'stem'); m = bmesh.new()
    for a, long, tip in ((-.3, .085, -.05), (2.7, .070, .10)): w = Vector((math.cos(a), math.sin(a) * .6, tip)); blade(m, w * .005 + Vector((0, 0, -.004)), w, (.1, -.4, 1), long, .0215, .7, .20, teeth=.02)
    leaf_sheet(work, 'leaf', (.055, .195, .020), (.22, .36, .07)); b.add('leaves', m, two_sided(paint(work, 'leaf', rough=.36, colour='leaf.png')), 'stem'); b.save(OUT / 'pear.glb')


def blueberries():
    """A twig of them, each with its little crown and a bloom on its skin."""
    work = OUT / 'blueberries'; J = {'stem': (0, 0, 0), 'fruit': (0, 0, -.03)}; r = np.random.default_rng(12); at = np.array([(0, -.010, -.060), (.033, -.004, -.052), (-.032, -.008, -.055), (.017, -.024, -.088), (-.018, -.022, -.090), (.045, .006, -.086), (-.046, .004, -.088), (.002, -.018, -.119), (.030, .002, -.116), (-.030, .0, -.118), (.0, .020, -.080), (.012, .012, -.140)]); size = r.uniform(.0175, .0210, len(at)); down = np.stack([at[:, 0] * 7, at[:, 1] * 9 - .55, -.8 + 0 * at[:, 0]], 1); down /= np.linalg.norm(down, axis=1)[:, None]
    for _ in range(60):
        d = at[:, None] - at[None]; l_ = np.linalg.norm(d, axis=2) + np.eye(len(at)); push = np.clip((size[:, None] + size[None]) * .985 - l_, 0, None) * (1 - np.eye(len(at))); at += (d / l_[..., None] * push[..., None]).sum(1) * .3
    def parts_of(P):
        s = Space(np.stack(P)); ds = []
        for c, k, w in zip(at, size, down):
            q = np.stack([s.x - c[0], s.y - c[1], s.z - c[2]]); l_ = np.sqrt((q ** 2).sum(0)); h = (q * w.reshape(3, *[1] * (q.ndim - 1))).sum(0); side = np.sqrt(np.maximum(l_ ** 2 - h ** 2, 0)); body = l_ - k * (1 - .05 * smooth(k * .5, k, np.abs(h))); a = np.arctan2(s.x - c[0], s.y - c[1]); crown = np.maximum(np.abs(side - k * .36) - k * .055, np.abs(h - k * .98) - k * (.17 + .07 * np.cos(a * 5))); hollow = np.sqrt(side ** 2 + (h - k * 1.05) ** 2) - k * .36; ds.append(np.minimum(smax(body, -hollow, .0012), crown))
        return np.stack(ds)
    def shape(P): d = parts_of(P).min(0); return d, {'fruit': d, 'stem': d + 1}
    def skin(v, n, parts):
        i = parts_of(v.T).argmin(0); c0, k, w = at[i], size[i], down[i]; q = v - c0; h = (q * w).sum(1) / k; own = np.random.default_rng(3).uniform(.75, 1.2, len(at))[i]; bloom = np.clip(.52 + .30 * noise(v, .010, 1) + .16 * noise(v, .003, 2), 0, 1); c = np.array([.018, .026, .115])[None] * own[:, None]; c = c * (1 - bloom[:, None] * .62) + np.array([.135, .205, .50]) * bloom[:, None] * .62; inside = smooth(.72, .95, h) * smooth(.45, .30, np.sqrt(np.maximum((q ** 2).sum(1) / k ** 2 - h ** 2, 0))); return np.clip(c * (1 - inside[:, None] * .7), 0, 1), .62 - .18 * (1 - bloom), bald(v[:, 0])
    b = Body('blueberries', work, J, {'fruit': 'stem'}, shape, skin, (-.080, -.060, -.178), (.080, .056, -.026), STEP * .9, 13000, 1024, .02, cage=(.0008, .0026)); m = bmesh.new(); stalk(m, [(0, .006, 0), (.002, .006, -.02), (0, .004, -.05), (0, .004, -.10)], [.0036, .0032, .0026, .0018]); [stalk(m, [(0, .005, -.018 - .004 * i), tuple((np.array((0, .005, -.03 - .004 * i)) + c) / 2 + (0, .004, .008)), tuple(c - w * k * .9)], .0014) for i, (c, k, w) in enumerate(zip(at, size, down))]; b.add('stalk', m, paint(work, 'stalk', (.20, .22, .08), .6), 'stem'); m = bmesh.new()
    for a, long, tip in ((.1, .088, .10), (3.0, .080, .22), (1.7, .07, .3), (-1.2, .060, .35)): w = Vector((math.cos(a), math.sin(a) * .7, tip)); blade(m, w * .004 + Vector((0, .006, -.010)), w, (0, -.35, 1), long, .0170, .6, .18)
    leaf_sheet(work, 'leaf', (.060, .175, .045), (.20, .34, .12)); b.add('leaves', m, two_sided(paint(work, 'leaf', rough=.42, colour='leaf.png')), 'stem'); b.save(OUT / 'blueberries.glb')


def sunflower():
    """As tall as a child, and its face is as large as a plate. It is grown at half its size, because so is everything here."""
    work = OUT / 'sunflower'; TALL = .62; F = np.array((0, -.028, TALL)); W = Vector((0, -.95, .30)).normalized(); J = {'stem': (0, 0, 0), 'middle': (0, .002, .30), 'fruit': (0, 0, TALL - .02)}; R = .062; q_ = np.array(W); u_ = np.array((1.0, 0, 0)); v_ = np.cross(q_, u_)
    t_, a_ = spiral(620); rr = R * np.sqrt(t_); from scipy.spatial import cKDTree; tree = cKDTree(np.stack([np.cos(a_) * rr, np.sin(a_) * rr], 1))
    def flat(P): P = [p - c for p, c in zip(P, F)]; dot = lambda w: P[0] * w[0] + P[1] * w[1] + P[2] * w[2]; return dot(u_), dot(v_), dot(q_)
    def shape(P):
        a, b, h = flat(P); r = np.sqrt(a * a + b * b); near = np.full(r.shape, .01); k = (r < R * 1.1) & (np.abs(h) < .04); near[k] = tree.query(np.stack([a[k], b[k]], 1))[0]; top = .013 * np.sqrt(np.clip(1 - (r / (R * 1.06)) ** 2, 0, 1)) - .006 * np.exp(-(r / .020) ** 2) + .0038 * np.exp(-(near / .0014) ** 2) * (.5 + .8 * smooth(.35, .8, r / R)); d = np.maximum(h - top, np.maximum(r - R * 1.05, -h - .016 * np.sqrt(np.clip(1 - (r / (R * 1.08)) ** 2, 0, 1)))); return d * .8, {'fruit': d, 'middle': d + 1, 'stem': d + 1}
    def skin(v, n, parts):
        a, b, h = flat(v.T); r = np.sqrt(a * a + b * b) / R; near = tree.query(np.stack([a, b], 1))[0]; knob = np.exp(-(near / .0014) ** 2)[:, None]; inner, ring, outer = np.array([.12, .13, .025]), np.array([.055, .024, .010]), np.array([.42, .19, .022]); c = inner * smooth(.40, .25, r)[:, None] + ring * (smooth(.25, .40, r) * smooth(.80, .66, r))[:, None] + outer * smooth(.66, .80, r)[:, None]; c = c * (.45 + 1.1 * knob); back = (h < -.002)[:, None]; return np.clip(np.where(back, np.array([.10, .20, .035]), c), 0, 1), .75 + 0 * r, bald(v[:, 0])
    lo, hi = F - .078, F + .078; b = Body('sunflower', work, J, {'middle': 'stem', 'fruit': 'middle'}, shape, skin, lo, hi, STEP * .85, 14000, 1024, .02, cage=(.0012, .0040)); r = np.random.default_rng(8); m = bmesh.new(); up = Vector(q_); U, V = Vector(u_), Vector(v_)
    for ring_, (n, rad, lift, long) in enumerate(((19, .056, .000, .078), (19, .055, .005, .072), (13, .054, .009, .058))):
        for i in range(n): a = (i + .5 * ring_ + r.normal(0, .10)) / n * 2 * math.pi; w = U * math.cos(a) + V * math.sin(a); blade(m, Vector(F) + w * rad + up * (lift - .003), w + up * (.10 + .20 * ring_ + r.normal(0, .08)), up, long * r.uniform(.88, 1.12), .0150 * r.uniform(.85, 1.1), r.uniform(-.1, .75), .30, 10, 4, lambda t: math.sin(math.pi * min(1, t * .86 + .13)) ** .70)
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n - 1); t = 1 - y; line = .5 + .5 * np.sin(x * 60 + np.sin(t * 4)); c = np.array([.90, .47, .012]) * (1 - .10 * line)[..., None] * (.86 + .22 * t)[..., None]; k = smooth(.30, .0, t)[..., None]; c = c * (1 - k * .75) + np.array([.72, .20, .006]) * k * .75; Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(work / 'petal.png'); b.add('petals', m, two_sided(paint(work, 'petal', rough=.5, colour='petal.png')), 'fruit'); m = bmesh.new()
    for i in range(26): a = i * 2.399; w = U * math.cos(a) + V * math.sin(a); blade(m, Vector(F) + w * .036 - up * .012, w - up * .15, -up, r.uniform(.042, .060), .011, -.5, .2, 7, 3)
    leaf_sheet(work, 'leaf', (.075, .215, .028), (.27, .42, .10), waves=6); leaf = two_sided(paint(work, 'leaf', rough=.6, colour='leaf.png')); b.add('sepals', m, leaf, 'fruit'); line = [(0, 0, 0), (.004, .003, .12), (-.003, .006, .26), (.002, .010, .40), (0, .016, .53), (0, .010, .590), (0, -.012, .612)]; w = [.0115, .0110, .0100, .0092, .0085, .0085, .0100]; from scipy.interpolate import CubicSpline; f = CubicSpline(np.linspace(0, 1, 7), np.array(line)); g = CubicSpline(np.linspace(0, 1, 7), w); k = np.linspace(0, 1, 30); m = bmesh.new(); stalk(m, [tuple(p) for p in f(k)], [float(x) for x in g(k)]); z = np.array([v.co.z for v in m.verts]); mid = np.clip(1 - np.abs(z - .30) / .28, 0, 1); b.add('stalk', m, paint(work, 'stalk', (.15, .27, .045), .7), None, {'middle': np.where(z > .30, 1 - np.clip((z - .30) / .28, 0, 1), mid), 'stem': np.clip(1 - z / .30, 0, 1), 'fruit': np.clip((z - .30) / .28, 0, 1)}); m = bmesh.new()
    for z, a, long, wide in ((.16, .5, .20, .072), (.24, 2.9, .19, .068), (.36, .1, .155, .056), (.42, 3.5, .14, .050)): w = Vector((math.cos(a), math.sin(a) * .55 - .15, .35)); p = Vector((0, .006, z)); e = p + w.normalized() * .05; stalk(m, [p, (p + e) / 2 + Vector((0, 0, .004)), e], .0036); blade(m, e, w + Vector((0, 0, -.1)), (0, -.45, 1), long, wide, .95, .22, 14, 6, lambda t: (math.sin(math.pi * min(1, t ** .62 * .97 + .02)) ** .85), .03)
    b.add('leaves', m, leaf, 'middle'); b.save(OUT / 'sunflower.glb')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES or ('strawberry', 'orange', 'pear', 'blueberries', 'sunflower'): globals()[name](); print('made', name)
