"""The top of a hill with an old arbour on it, for the book of the fox and the grapes. A vine has climbed over it, and its grapes hang just too high.
X runs to the right along the arbour, Y away from us, in metres. Every page has its own place to stand and its own hour: `PAGES`. In the picture the camera is at the
origin and looks along +y, as always. src/film/vineyard.ts has the same numbers. Everything is grown by this file: nothing here is a scan or a photograph.
python3 studio/shots/vineyard.py <out> <width> <height> <samples> --page=1 --sky=<sky.exr> [--plate|--around] [--crop=left,right,bottom,top] [--bare] [--light]"""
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
EYE = .60
#: The arbour: how far its posts are from its middle, how deep it is, how high its beams are. And where the bunch hangs that everybody wants.
HALF, DEEP, HIGH = 1.75, 1.55, 1.78
BUNCH = (.42, -.05)
#: Where one stands on each page, which way one looks (to the right of north); where the sun is, to the right of what one looks at, and how high; and the old post that the crow likes, as one sees it: right, ahead, high.
PAGES = {1: dict(at=(.10, -2.75), way=0, sun=(-126, 30), power=11.5, tint=(1, .86, .68)),
         2: dict(at=(-.45, -2.70), way=9, sun=(142, 50), power=12.0, tint=(1, .94, .86), post=(.66, 2.25, .46)),
         3: dict(at=(.95, -2.80), way=-13, sun=(112, 34), power=11.5, tint=(1, .87, .70), post=(.72, 2.15, .46)),
         4: dict(at=(2.75, -1.95), way=-50, sun=(70, 50), power=3.4, strength=1.75, tint=(1, .98, .95), post=(.72, 2.35, .46), soft=14),
         5: dict(at=(-.66, -2.45), way=16, sun=(47, 13), power=13.0, tint=(1, .64, .37), post=(-.76, 2.65, .46), sag=True)}
PAGE = PAGES[int(ARG('page', '1'))]
WAY = math.radians(PAGE['way'])


def world(x, y):
    """From what one sees to where it is: right and ahead become x and y."""
    return x * math.cos(WAY) + y * math.sin(WAY) + PAGE['at'][0], -x * math.sin(WAY) + y * math.cos(WAY) + PAGE['at'][1]
def seen(x, y): a, b = x - PAGE['at'][0], y - PAGE['at'][1]; return a * math.cos(WAY) - b * math.sin(WAY), a * math.sin(WAY) + b * math.cos(WAY)


def soft_(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def height(x, y):
    """Flat round the arbour. Then the hill goes down on every side, and there are others behind it, each bluer than the last."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.hypot(x, y); r = A.rough; down = -25 * soft_((d - 11) / 150) - .9 * soft_((d - 6) / 16); far = soft_((d - 60) / 220)
    h = 13 * np.exp(-((d - 330) / 120) ** 2) * (1 + r(x, y, 420, 4)) + 34 * np.exp(-((d - 820) / 230) ** 2) * (1 + .8 * r(x, y, 760, 5)) + 88 * np.exp(-((d - 1800) / 480) ** 2) * (1 + .6 * r(x, y, 1300, 6)) + 210 * np.exp(-((d - 3700) / 800) ** 2) * (1 + .55 * r(x, y, 2300, 7)); town = 30 * np.exp(-(((x - 40) / 130) ** 2 + ((y - 470) / 90) ** 2))
    return down + (h + town) * far + 1.6 * r(x, y, 60, 3) * soft_((d - 14) / 50) + .02 * r(x, y, 2.4, 16) * soft_((d - 3) / 3)


def bare(x, y):
    """1 where feet and paws have worn the grass away: under the arbour, and on the way to it."""
    x, y = np.asarray(x, float), np.asarray(y, float); jag = .20 * A.rough(x, y, 1.1, 1) + .10 * A.rough(x, y, .33, 2); q = np.hypot((x - .05) / 2.55, (y + .55) / 1.75) + jag * .5; u, v = seen(x, y); w = np.abs(u + .12 * np.sin(v * 1.3)) + jag * .5; path = 1 - np.clip((w - .62) / .30, 0, 1); path = path * (v < 3.0) * (v > -30)
    worn = np.maximum(1 - np.clip((q - .84) / .20, 0, 1), path); green = np.clip((A.rough(x, y, .62, 18) + .5 * A.rough(x, y, .21, 19) - .62) / .22, 0, 1) * .8; return np.clip(worn * (1 - green), 0, 1)


def ready():
    """What grows on the airfield grows here too, only on another hill."""
    old = A.places
    def places(*a, **k): x, y, d, r = old(*a, **k); x, y = world(x, y); return x, y, d, r
    A.places, A.height, A.bare, A.YARD, A.in_strip, A.off_lane = places, height, bare, (900, 900, 1, 1), lambda x, y: np.zeros(np.shape(x), bool), lambda x, y: np.full(np.shape(x), 1e3)


# --- the ground -----------------------------------------------------------------------------------


def earth():
    def read(n, img, spot_):
        c = n.new('TexCoord'); m = n.new('Mapping'); m.inputs['Location'].default_value = (.5 - spot_[0] / spot_[2], .5 - spot_[1] / spot_[3], 0); m.inputs['Scale'].default_value = (1 / spot_[2], 1 / spot_[3], 1); i = n.new('TexImage'); i.image = img; i.extension = 'EXTEND'; n.link(c.outputs['Object'], m.inputs[0]).link(m.outputs[0], i.inputs[0]); return i.outputs[0]
    w = 9.0; g = np.linspace(-w, w, 2000); X, Y = np.meshgrid(g, g); near = A.painting('near', bare(X, Y).astype(np.float32), -w, w, -w, w)
    n = Nodes('soil'); at = n.place(); b = read(n, *near); fine, mid = n.noise(at, 60, 8, .7), n.noise(at, 5, 8, .65); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 62; n.link(at, v.inputs['Vector']); stones = n.ramp(v.outputs['Distance'], .1, .55, 1, 0); dirt = n.mix(mid, (.135, .088, .056), (.30, .215, .145)); dirt = n.mix(n.noise(at, .8, 6, .6, (.45, .75)), dirt, (.095, .066, .045)); dirt = n.mix(n.maths('MULTIPLY', v.outputs['Color'], .28), dirt, (.36, .29, .22)); under = n.mix(mid, (.040, .038, .016), (.085, .070, .030)); hgt = n.maths('ADD', n.maths('MULTIPLY', stones, .4), n.maths('ADD', n.maths('MULTIPLY', fine, .5), n.maths('MULTIPLY', mid, 1.6))); m = n.set(colour=n.mix(b, under, dirt), rough=.93, normal=n.bump(hgt, .8, .012), spec=.2)
    k = 721; g = np.linspace(-w, w, k); X, Y = np.meshgrid(g, g); z = height(X, Y) + .011 * A.rough(X, Y, .8, 80) + .006 * A.rough(X, Y, .25, 81) - .008; i = np.arange(k * k).reshape(k, k); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(A.many('yard', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, smooth=True))
    n = Nodes('land'); a = n.new('Attribute'); a.attribute_name = 'tint'; at = n.place(); m = n.set(colour=n.mix(.3, a.outputs[0], (.060, .060, .020)), rough=.95, normal=n.bump(n.noise(at, .5, 8, .75), .6, .5), spec=.1)
    rr = np.concatenate([np.linspace(0, 300, 260), np.geomspace(302, 6500, 420)]); aa = np.radians(np.linspace(-180, 180, 1441)); R, T = np.meshgrid(rr, aa); X, Y = np.sin(T) * R, np.cos(T) * R; z = height(X, Y) - .03; inside = np.maximum(np.abs(X), np.abs(Y)) < w - .3; z = z - inside * .12; tint = A.fields(X, Y); i = np.arange(R.size).reshape(R.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); link(A.many('land', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, tint.reshape(-1, 3), True))


def fallen():
    """Leaves of the vine that have come down already."""
    r = np.random.default_rng(77); n = 210; x, y = r.uniform(-2.6, 2.6, n), r.normal(-.1, 1.0, n); keep = bare(x, y) > .2; x, y = x[keep], y[keep]; n = len(x); a = r.uniform(0, 6.283, n); way = np.stack([np.cos(a), np.sin(a), r.normal(.02, .10, n)], 1); up = np.stack([r.normal(0, .22, n), r.normal(0, .22, n), np.ones(n)], 1); vine_leaves('fallen', np.stack([x, y, height(x, y) + .012], 1), way, up, r.uniform(.035, .062, n), 6, tones=((.30, .17, .035), (.24, .10, .030), (.17, .13, .035), (.13, .075, .035)), curl=.55)


# --- the vine -------------------------------------------------------------------------------------


def vine_leaves(name, at, way, up, size, seed=1, tones=((.060, .115, .018), (.075, .130, .020), (.050, .098, .020), (.100, .145, .024)), curl=.22):
    """Leaves with five points and teeth all round, as only a vine has them. `way` is where the tip of each is, `up` its bright side, and `size` how long it is from its stalk to its tip."""
    r = np.random.default_rng(seed); n = len(at); K = 46; t = np.linspace(-1, 1, K) * math.radians(166); tips = np.radians((0, 62, -62, 122, -122)); long = (1.0, .84, .84, .60, .60); wide = np.radians((25, 23, 23, 24, 24)); edge = np.max([l_ * (.50 + .50 * np.exp(-(np.abs(t - a) / w) ** 1.55)) for a, l_, w in zip(tips, long, wide)], axis=0); edge = edge * (1 + .055 * np.abs(((np.arange(K) * .5) % 1) * 2 - 1) * 2 - .05); edge[[0, -1]] *= .72; rings = np.array((.0, .34, .68, 1.0))
    way = way / np.linalg.norm(way, axis=1)[:, None]; up = up - way * (up * way).sum(1)[:, None]; up /= np.linalg.norm(up, axis=1)[:, None]; side = np.cross(way, up); tones = np.array(tones); base = tones[r.integers(0, len(tones), n)] * r.uniform(.75, 1.25, (n, 1)); fold, droop, wave = r.uniform(.0, .30, n), r.uniform(.0, 1, n) * curl * 2, r.uniform(0, 6.28, n); v, c = [], []; vein = np.max([np.exp(-(np.abs(t - a) / .055) ** 2) for a in tips], axis=0); old = r.uniform(0, 1, n) < .16
    for q in rings:
        for j in range(K):
            e = edge[j] * q; x, y = math.sin(t[j]) * e, math.cos(t[j]) * e; z = fold * abs(x) - droop * (max(y, 0) ** 2 + .6 * x * x) * .55 + .05 * np.sin(t[j] * 5 + wave) * q ** 2; z = z - .05 * vein[j] * q * (1 - q) * 2; v.append(at + (way * y + side * x + up * z[:, None]) * size[:, None]); k = 1 + .28 * vein[j] * (1 - q * .7) - .10 * q; tone = base * k; rim = np.array((.32, .16, .03)) * (.8 + .4 * r.uniform()); far = (old * .75 * max(0, q - .55) / .45)[:, None]; c.append(tone * (1 - far) + rim * far)
    v = np.stack(v, 1).reshape(-1, 3); c = np.stack(c, 1).reshape(-1, 3); b = np.arange(n)[:, None] * K * len(rings); f = np.concatenate([b + np.array([[i * K + j, i * K + j + 1, (i + 1) * K + j + 1, (i + 1) * K + j]]) for i in range(len(rings) - 1) for j in range(K - 1)]); return link(A.many(name, v, f, A.living('vineleaf', .46, .38), c, smooth=True))


def berries(seed, many=112, long=.26, r0=.0150):
    """Where the grapes of one bunch are: they push each other away until each has its own room. The same rule is in src/film/Grapes.ts."""
    r = np.random.default_rng(seed); t = np.sort(r.uniform(0, 1, many)) ** .85; a = np.arange(many) * 2.39996 + r.uniform(0, .6, many); wide = .066 * r0 / .0128 * np.sin(np.pi * np.clip(.30 + .62 * t, 0, 1)) ** .8 * (1 - .42 * t) * np.where(np.arange(many) % 4, 1, .35); p = np.stack([np.cos(a) * wide, np.sin(a) * wide, -.035 - t * long], 1); size = r0 * r.uniform(.86, 1.12, many)
    for _ in range(90):
        d = p[:, None] - p[None]; l_ = np.linalg.norm(d, axis=2) + np.eye(many); want = (size[:, None] + size[None]) * .965; push = np.clip(want - l_, 0, None) * (1 - np.eye(many)); p += (d / l_[..., None] * push[..., None]).sum(1) * .32; p[:, :2] *= .995
    return p, size


@cache
def grape():
    n = Nodes('grape'); at = n.place(); g = n.new('ObjectInfo'); own = g.outputs['Random']; bloom = n.noise(at, 1.1, 5, .6, (.38, .66)); fine = n.noise(at, 9, 5, .7, (.35, .7)); skin_ = n.mix(own, (.042, .008, .052), (.085, .011, .040)); m = n.set(colour=n.mix(n.maths('MULTIPLY', bloom, n.maths('ADD', .28, n.maths('MULTIPLY', fine, .34))), skin_, (.24, .23, .40)), rough=n.ramp(bloom, 0, 1, .20, .52), spec=.5); n.p.inputs['Subsurface Weight'].default_value = .55; n.p.inputs['Subsurface Radius'].default_value = (1.0, .10, .22); n.p.inputs['Subsurface Scale'].default_value = .010; return m


@cache
def one_berry():
    m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=26, v_segments=16, radius=1); me = bpy.data.meshes.new('berry'); m.to_mesh(me); m.free(); me.materials.append(grape()); me.shade_smooth(); return me


def bunch(at, seed, k=1.0, turn=0.0):
    p, size = berries(seed, int(112 * k ** 1.5), .26 * k); r = np.random.default_rng(seed); c, s = math.cos(turn), math.sin(turn); stalk = painted('stalk', (.17, .20, .055), .7); at = np.array(at, float)
    for q, w in zip(p, size): o = link(bpy.data.objects.new('berry', one_berry())); o.location = at + (q[0] * c - q[1] * s, q[0] * s + q[1] * c, q[2]); o.scale = (w, w, w * r.uniform(1.0, 1.14)); o.rotation_euler = r.uniform(0, 6.28, 3)
    S.pipe('peduncle', [tuple(at + (0, 0, .07)), tuple(at + (.004, .003, .02)), tuple(at + (0, 0, -.10 * k)), tuple(at + (0, 0, -.22 * k))], .0028, stalk, 8)


def arbour():
    """Posts and beams of chestnut, as they came out of the wood, and an old vine that has made itself at home."""
    r = np.random.default_rng(21); q = Nodes('chestnut'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); wood = q.set(colour=q.mix(q.noise(at, 1.4, 8, .7, (.35, .7)), a.outputs[0], (.20, .175, .145)), rough=.92, normal=q.bump(q.noise(at, 90, 9, .75), .5, .003), spec=.25); q = Nodes('vinebark'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place((60, 60, 7)); bark = q.set(colour=q.mix(q.noise(at, 1.0, 8, .7, (.35, .7)), a.outputs[0], (.24, .165, .105)), rough=.95, normal=q.bump(q.noise(at, 1.2, 9, .75), .8, .006), spec=.15); log = lambda name, line, w, seed, m=wood, deep=.045: S.limb(name, line, w, m, seed, 96, .006, deep)
    for i, (x, y) in enumerate(((-HALF, 0), (HALF, 0), (-HALF, DEEP), (HALF, DEEP))): log('post', [(x, y, -.15), (x + r.normal(0, .012), y + r.normal(0, .012), .6), (x + r.normal(0, .012), y + r.normal(0, .012), 1.2), (x, y, HIGH - .03)], (.062, .056, .054, .050), 40 + i)
    for i, y in enumerate((0, DEEP)): log('beam', [(-HALF - .42, y - .01, HIGH + .015), (-.6, y + .012, HIGH + .005), (.7, y - .008, HIGH + .012), (HALF + .45, y + .01, HIGH + .02)], (.046, .050, .050, .043), 50 + i)
    for i, x in enumerate(np.linspace(-HALF - .25, HALF + .25, 9)): x += r.normal(0, .02); log('lath', [(x, -.38, HIGH + .075), (x + r.normal(0, .015), .6, HIGH + .080), (x + r.normal(0, .02), DEEP + .36, HIGH + .078)], (.022, .026, .021), 60 + i)
    for sx in (-1, 1): log('strut', [(sx * HALF, 0, HIGH - .52), (sx * (HALF - .25), 0, HIGH - .24), (sx * (HALF - .50), 0, HIGH - .03)], (.027, .028, .026), 70 + sx)
    # The trunk winds round its post, and its arms lie on the beams.
    turn = np.linspace(0, 1, 11); line = [(HALF + .02 + (.16 - .05 * t) * math.cos(-1.9 + t * 5.4), (.15 - .05 * t) * math.sin(-1.9 + t * 5.4) - .01, -.1 + t * (HIGH + .16)) for t in turn]; log('trunk', line, np.linspace(.066, .040, 11), 80, bark, .16); top = line[-1]; canes = []
    for i, (pts, w) in enumerate(((((top), (1.2, -.03, HIGH + .10), (.5, .03, HIGH + .12), (-.4, -.04, HIGH + .11), (-1.2, .03, HIGH + .13), (-2.1, -.05, HIGH + .10)), .030), ((top, (1.4, .5, HIGH + .13), (.8, 1.0, HIGH + .14), (0, 1.35, HIGH + .13), (-1.0, 1.5, HIGH + .13), (-2.0, 1.4, HIGH + .12)), .026), ((top, (1.1, .3, HIGH + .14), (.2, .6, HIGH + .15), (-.8, .8, HIGH + .13), (-1.7, .7, HIGH + .13)), .022), ((top, (1.95, .3, HIGH + .13), (2.05, .9, HIGH + .10), (1.95, 1.6, HIGH + .12)), .022))): log('arm', pts, np.linspace(w, w * .4, len(pts)), 84 + i, bark, .13); canes.append((np.array(pts), w))
    from scipy.interpolate import make_interp_spline as spline
    at, way, up, size = [], [], [], []; green = painted('cane', (.19, .13, .050), .75); shoots = []
    for (pts, w), many in zip(canes, (30, 24, 20, 12)):
        f = spline(np.linspace(0, 1, len(pts)), pts, k=3)
        for t in np.sort(r.uniform(.03, 1, many)):  # Shoots: they climb a little, and then they hang.
            p = f(t); d = np.array((r.normal(0, .7), r.normal(-.15 if len(pts) == 6 and p[1] < .3 else .1, .7), r.uniform(.05, .5))); d /= np.linalg.norm(d); long = r.uniform(.35, .85); pts_ = [p]
            for i in range(9): d = d + r.normal(0, .16, 3) + (0, 0, -.10); d /= np.linalg.norm(d); e = pts_[-1] + d * long / 9; e[2] = max(e[2], HIGH + (.10 if -.10 < e[1] < DEEP + .1 and abs(e[0]) < HALF + .2 else -.30 - .22 * math.sin(e[0] * 5) ** 2)); pts_.append(e)
            shoots.append(pts_)
    for x in np.concatenate([np.arange(-2.15, 2.2, .155), np.arange(-2.1, 2.2, .40)]):  # And those that hang over the front beam, like a fringe. None is before the bunch that everybody wants.
        x += r.normal(0, .04); long = r.uniform(.16, .46) * (.45 if abs(x - BUNCH[0]) < .26 else 1); p = np.array((x, -.04 + r.normal(0, .03), HIGH + .12)); pts_ = [p]; d = np.array((r.normal(0, .3), -.9, .1))
        for i in range(8): d = d + (r.normal(0, .14), .10, -.34); d /= np.linalg.norm(d); pts_.append(pts_[-1] + d * long / 8)
        shoots.append(pts_)
    for y in np.arange(.1, DEEP + .3, .20):  # Over its ends.
        for sx in (-1, 1): p = np.array((sx * (HALF + .30), y, HIGH + .10)); d = np.array((sx, 0, .1)); pts_ = [p]; long = r.uniform(.2, .6); [(d := d + (r.normal(0, .12), r.normal(0, .12), -.32), d := d / np.linalg.norm(d), pts_.append(pts_[-1] + d * long / 8)) for i in range(8)]; shoots.append(pts_)
    for j, pts_ in enumerate(shoots):
        pts_ = np.array(pts_); S.pipe('shoot', [tuple(p) for p in pts_], .0030, green, 6)
        for i in range(1, len(pts_)):
            for _ in range(2):
                d = pts_[i] - pts_[i - 1]; d /= np.linalg.norm(d); e = np.cross(d, r.normal(size=3)); e /= np.linalg.norm(e); s = r.uniform(.055, .098); stalk = pts_[i] + e * s * r.uniform(.4, .9) + (0, 0, .02); lit = np.array((r.normal(0, .45), -.35 + r.normal(0, .45), .8)); w_ = e * .8 + np.array((0, -.15, -.75)) + r.normal(0, .3, 3); at.append(stalk); way.append(w_); up.append(lit); size.append(s)
    n = 1500; x, y = r.uniform(-2.15, 2.15, n), r.uniform(-.36, DEEP + .36, n)  # The roof itself.
    for k in range(n): at.append((x[k], y[k], HIGH + r.uniform(.12, .27))); w_ = r.normal(size=3) * (1, 1, .35) + (0, 0, -.25); way.append(w_); up.append((r.normal(0, .35), r.normal(0, .35), 1)); size.append(r.uniform(.060, .105))
    at, way, up, size = np.array(at), np.array(way), np.array(up), np.array(size)
    # One can see the bunch, whole, from wherever one stands.
    clear = np.hypot(at[:, 0] - BUNCH[0], (at[:, 1] - BUNCH[1])) < .17; clear &= at[:, 2] < HIGH - .02; ox, oy = PAGE['at']; line = np.array((BUNCH[0] - ox, BUNCH[1] - oy, .86)); far = np.linalg.norm(line); line /= far; rel = at - (ox, oy, EYE); t = rel @ line; clear |= (np.linalg.norm(rel - t[:, None] * line, axis=1) < .19) & (t < far + .12) & (at[:, 2] < HIGH - .05); at, way, up, size = at[~clear], way[~clear], up[~clear], size[~clear]; vine_leaves('leaves', at, way, up, size, 4); print('leaves', len(at))
    for i, (x, y, k, z) in enumerate(((-1.42, -.04, .95, -.06), (-.98, .10, .8, -.02), (-.62, -.06, 1.0, -.05), (-.20, .30, .85, .0), (.98, .02, .9, -.05), (1.36, -.08, 1.0, -.06), (.70, .62, .9, .02), (-.75, .75, 1.0, .02), (.15, .95, .85, .02), (1.30, .85, .9, .02), (-1.45, .95, .9, .02), (-.35, 1.45, 1.0, -.02), (.55, 1.50, .9, -.02), (1.1, 1.52, 1.0, -.02), (-1.1, 1.50, .9, -.02), (-2.02, .25, .85, -.10), (2.08, .6, .85, -.10))): bunch((x, y, HIGH + z), 100 + i, k, r.uniform(0, 6))


#: On the last page an arm of the vine has come down under its own weight: x, y, high, and how thick it is. The squirrel sits on it. src/film/vineyard.ts has it as well.
SAG = ((-1.72, -.06, 1.42, .034), (-.9, -.14, 1.17, .029), (.1, -.15, 1.075, .026), (.9, -.12, 1.16, .028), (1.80, -.10, 1.42, .036))


def sag():
    if 'sag' not in PAGE: return
    r = np.random.default_rng(55); q = Nodes('sagbark'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place((60, 60, 60)); bark = q.set(colour=q.mix(q.noise(at, .5, 8, .7, (.35, .7)), a.outputs[0], (.24, .165, .105)), rough=.95, normal=q.bump(q.noise(at, 1.0, 9, .75), .7, .004), spec=.15); _, f = S.limb('sag', [p[:3] for p in SAG], [p[3] for p in SAG], bark, 91, 110, .0045, .12, 9); at, way, up, size = [], [], [], []; green = painted('cane', (.19, .13, .050), .75)
    for t in (.03, .08, .13, .19, .25, .31, .83, .88, .92, .97):
        p = np.array(f(t)); d = np.array((r.normal(0, .5), r.normal(-.2, .5), r.choice((-1, .9)))); d /= np.linalg.norm(d); pts = [p]
        for _ in range(6): d = d + r.normal(0, .15, 3) + (0, 0, -.12); d /= np.linalg.norm(d); pts.append(pts[-1] + d * r.uniform(.03, .05))
        S.pipe('sprig', [tuple(q_) for q_ in pts], .0024, green, 6)
        for k in range(1, 7): e = np.cross(pts[k] - pts[k - 1], r.normal(size=3)); e /= np.linalg.norm(e); s_ = r.uniform(.045, .080); at.append(pts[k] + e * s_ * .5); way.append(e * .8 + (0, -.1, -.6)); up.append((r.normal(0, .4), -.5 + r.normal(0, .3), .7)); size.append(s_)
    vine_leaves('sagleaves', np.array(at), np.array(way), np.array(up), np.array(size), 9)


def old_post():
    """What is left of a fence. The crow thinks it is there for crows."""
    if 'post' not in PAGE: return
    x, y, h = PAGE['post']; x, y = world(x, y); q = Nodes('grey'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place((40, 40, 5)); m = q.set(colour=q.mix(q.noise(at, 1.0, 8, .7, (.3, .7)), (.13, .115, .10), (.36, .33, .29)), rough=.95, normal=q.bump(q.noise(at, 1.1, 9, .75), 1, .006), spec=.2); S.limb('oldpost', [(x + .02, y, -.2), (x + .008, y + .004, h * .4), (x, y, h * .8), (x, y, h)], (.074, .069, .066, .064), m, 90, 120, .005, .09); q = Nodes('rings'); g = q.new('TexCoord'); at = q.place(); ln = q.new('VectorMath'); ln.operation = 'LENGTH'; q.link(at, ln.inputs[0]); ring = q.maths('SINE', q.maths('MULTIPLY', q.maths('ADD', ln.outputs['Value'], q.maths('MULTIPLY', q.noise(at, 14, 4), .02)), 1100)); d = S.drum('posttop', (x, y, h - .004), .0625, .010, q.set(colour=q.mix(q.ramp(ring, -1, 1), (.17, .145, .115), (.33, .295, .25)), rough=.9, normal=q.bump(ring, .4, .002)))


# --- further away ---------------------------------------------------------------------------------


def cypress(name, tall, seed):
    r = np.random.default_rng(seed); n = 26000; t = r.uniform(0, 1, n) ** .8; a = r.uniform(0, 6.283, n); wide = tall * .075 * np.sin(np.pi * np.clip(.10 + .90 * t, 0, 1)) ** .7 * (1 + .16 * np.sin(a * 5 + t * 17) + .10 * np.sin(a * 11 - t * 31)); d = np.stack([np.cos(a), np.sin(a), np.full(n, .55)], 1); at = np.stack([np.cos(a) * wide, np.sin(a) * wide, t * tall], 1) + r.normal(0, .05, (n, 3)); e = np.cross(d, (0, 0, 1)); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.array((0, 0, 1.0)) + d * .35; s = tall * .011 * r.uniform(.6, 1.4, (n, 1)); q = np.stack([at - e * s, at + g * s * 2.4, at + e * s, at - g * s], 1).reshape(-1, 3); c = np.array((.020, .036, .014)) * r.uniform(.6, 1.5, (n, 1)); return (A.many(name, q, np.arange(n * 4).reshape(-1, 4), A.living('cypress', .12, .7), np.repeat(c, 4, 0)),)


def rows():
    """Vineyards on the slopes: row after row, each with its posts."""
    r = np.random.default_rng(31); kinds = []
    for i in range(4):
        n = 2600; x = r.uniform(-3.1, 3.1, n); z = r.beta(2.2, 1.6, n) * 1.35 + .45; y = r.normal(0, .19, n) * (1.15 - .3 * (z - .45)); at = np.stack([x, y, z + .10 * np.sin(x * 3 + i)], 1); nrm = np.stack([r.normal(0, .5, n), np.sign(y) * .6 + r.normal(0, .5, n), r.uniform(.1, 1, n)], 1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; e = np.cross(nrm, r.normal(size=(n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(nrm, e); s = r.uniform(.07, .14, (n, 1)); q = np.stack([at - e * s, at + g * s * .8, at + e * s, at - g * s * .8], 1).reshape(-1, 3); c = np.array((.075, .110, .022)) * r.uniform(.6, 1.45, (n, 1)); c = np.where(r.uniform(0, 1, (n, 1)) < .08, np.array((.22, .15, .03)), c); kinds.append(A.many(f'row{i}', q, np.arange(n * 4).reshape(-1, 4), A.living('rowleaf', .4, .5), np.repeat(c, 4, 0)))
    many = 0
    for cx, cy, turn, w, d in ((-52, 62, .35, 46, 60), (38, 74, -.25, 50, 58), (-70, -20, 1.35, 50, 60), (-130, 90, .9, 70, 80), (110, 130, .5, 80, 80), (70, 5, 1.0, 50, 50), (-20, 160, .1, 80, 70), (-150, 10, 1.7, 70, 80)):
        c, s = math.cos(turn), math.sin(turn)
        for u in np.arange(-w / 2, w / 2, 2.6):
            for v in np.arange(-d / 2, d / 2, 6.0):
                x, y = cx + u * c - v * s, cy + u * s + v * c
                if math.hypot(x, y) < 24: continue
                z0, z1 = float(height(x + s * 3, y - c * 3)), float(height(x - s * 3, y + c * 3)); o = link(bpy.data.objects.new('row', kinds[r.integers(4)].data)); o.location = (x, y, (z0 + z1) / 2 - .1); o.rotation_euler = (0, -math.atan2(z1 - z0, 6.0), turn + math.pi / 2); o.scale.z = r.uniform(.9, 1.1); many += 1
    print('rows', many)


def woods():
    r = np.random.default_rng(130); oaks = [A.tree(f'oak{i}', 10, 100 + i, 'oak', 30000) for i in range(3)]; bushes = [A.tree(f'bush{i}', 2.2, 120 + i, 'bush', 9000) for i in range(3)]; dark = [cypress(f'cypress{i}', 13, 140 + i) for i in range(3)]
    for x, y, k in ((-15, 23, .62), (-18.5, 26, .55), (14.5, 30, .60), (-29, 9, .7), (27, 13, .55), (-26, -12, .6), (24, -14, .6)): A.plant(oaks[r.integers(3)], x, y, k, r.uniform(0, 6.28))
    for x, y, k in ((-9.8, 14, .55), (-11.5, 13, .7), (9.8, 13.5, .6), (-14, 5, .7), (-13, 7.5, .5), (13, 3, .6), (12, 6, .5), (-6.8, 16.5, .5), (6.6, 17.5, .55)): A.plant(bushes[r.integers(3)], x, y, k, r.uniform(0, 6.28), 1.2)
    for i in range(16): t = i / 15; A.plant(dark[i % 3], 26 - 44 * t + r.normal(0, .5), 128 + 62 * t, r.uniform(.8, 1.1), r.uniform(0, 6))  # Along the way to a farm.
    for i in range(12): t = i / 11; A.plant(dark[i % 3], -78 - 60 * t, 40 + 34 * t, r.uniform(.8, 1.1), r.uniform(0, 6))
    for x, y in ((20, 44), (22.5, 45.5), (-33, 45), (52, 40), (-46, 22), (-49, 20), (60, 96), (-88, 130), (86, 60)): A.plant(dark[r.integers(3)], x, y, r.uniform(.6, 1.0), r.uniform(0, 6))
    n = 0
    while n < 1500:
        a = r.uniform(-math.pi, math.pi); e = 200 + 2600 * r.random() ** 1.6; x, y = math.sin(a) * e, math.cos(a) * e; u, w = x * .92 + y * .38 + 40 * A.rough(x, y, 700, 90), -x * .38 + y * .92 + 40 * A.rough(x, y, 650, 91); hedge = min(abs(u / 170 - round(u / 170)) * 170, abs(w / 120 - round(w / 120)) * 120) < 3.5; wood = A.rough(x, y, 420, 131) > .52
        if not (hedge or wood) or (abs(x - 34) < 100 and 380 < y < 540): continue
        A.plant(oaks[r.integers(3)] if r.random() < .8 else dark[r.integers(3)], x, y, r.uniform(.6, 1.15), r.uniform(0, 6.28), 1.15); n += 1


def stand_ins():
    grape_ = painted('s-grape', (.12, .02, .14), .3); ball('bunch', (*BUNCH, HIGH - .32), .09, grape_).scale.z = 1.7; x, y = world(-.42, 1.72); o = box('fox', (x, y, .30), (.20, .5, .56), painted('s-fox', (.6, .2, .05), .6)); o.rotation_euler.z = -.6 - WAY
    if 'post' in PAGE: x, y, h = PAGE['post']; x, y = world(x, y); ball('crow', (x, y, h + .14), .10, painted('s-crow', (.02, .02, .025), .4)).scale.z = 1.4


def site():
    start(); ready(); earth(); arbour(); sag(); old_post()
    if '--light' not in sys.argv: A.grass(.55); A.stalks(); A.flowers(1.9); A.pebbles(.22); fallen()
    woods(); rows(); A.glowing = lambda name, c, p: painted('pane', (.02, .022, .028), .15); A.town()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around')): stand_ins()
    bpy.context.view_layer.update(); root = link(bpy.data.objects.new('world', None))
    for o in [o for o in bpy.data.objects if o.parent is None and o is not root]: o.parent = root
    root.rotation_euler.z = WAY; root.location = Matrix.Rotation(WAY, 3, 'Z') @ -Vector((*PAGE['at'], 0)); A.heaven(ARG('sky'), PAGE.get('strength', 1.0)); s, h = PAGE['sun']; sunlight(math.radians(s), math.radians(h), PAGE['power'], PAGE['tint'], wide=PAGE.get('soft', .6))


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around')), 'look'); site(); at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-22, width=width, height=high)
    if what == 'plate': L.all_round(at, width, high, **PLATE)
    if what == 'around': L.all_round((0, 2.0, .7), width, high)
    shoot(out, samples)
