"""The meadow where the tortoise and the hare have their race: a path from the start to the finish, with an old oak half way. X runs along the path, Y away from us, in metres.
Every page has its own place to stand and its own hour: `PAGES`. In the picture the camera is at the origin and looks along +y, as always. src/film/racetrack.ts has the same numbers.
Everything is grown by this file: nothing here is a scan or a photograph.
python3 studio/shots/racetrack.py <out> <width> <height> <samples> --page=1 --sky=<sky.exr> [--plate|--around] [--crop=left,right,bottom,top] [--bare] [--light]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airfield as A  # noqa: E402
import jungle as J  # noqa: E402
import launch as L  # noqa: E402
import street as S  # noqa: E402
from hall import ARG  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
EYE = .50
#: Where one stands on each page, which way one looks (to the right of north); where the sun is, to the right of what one looks at, and how high.
PAGES = {1: dict(at=(.35, -2.12), way=6, sun=(-52, 24), power=11.0, tint=(1, .84, .62), strength=1.15),
         2: dict(at=(8.0, -.55), way=64, sun=(128, 38), power=11.5, tint=(1, .93, .82), strength=1.1),
         3: dict(at=(30.0, -.98), way=0, sun=(38, 58), power=12.0, tint=(1, .95, .86), strength=1.75),
         4: dict(at=(30.35, -.92), way=-7, sun=(-66, 30), power=11.5, tint=(1, .84, .62), strength=1.15),
         5: dict(at=(55.0, -4.30), way=4, sun=(-34, 11), power=12.5, tint=(1, .66, .40), strength=1.2)}
N_ = int(ARG('page', '1')); PAGE = PAGES[N_]; WAY = math.radians(PAGE['way']); PX, PY = PAGE['at']
#: Half as wide as the path is, where the oak stands, and how thick it is.
HALF, OAK, TRUNK = .62, (30.95, 2.75), .40
#: As one sees them: right, ahead, high. The post of the robin, the hill of the mole, and the flat stone.
POSTS = {1: (.98, 2.30, .40), 5: (1.02, 2.45, .40)}
MOUNDS = {3: (-.82, 2.16), 4: (-.86, 2.30)}
STONES = {2: (.88, 1.62, .085, .20), 3: (-.24, 1.40, .055, .12), 4: (.62, 1.42, .060, .13)}


def centre(x): return 2.2 * np.sin(np.asarray(x, float) * .085)
def slope(x): return 2.2 * .085 * np.cos(np.asarray(x, float) * .085)
def world(x, y): return x * math.cos(WAY) + y * math.sin(WAY) + PX, -x * math.sin(WAY) + y * math.cos(WAY) + PY
def seen(x, y): a, b = x - PX, y - PY; return a * math.cos(WAY) - b * math.sin(WAY), a * math.sin(WAY) + b * math.cos(WAY)
def soft_(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def height(x, y):
    """Flat where somebody runs. Around that the meadow goes up and down, and there are hills behind it, each bluer than the last."""
    x, y = np.asarray(x, float), np.asarray(y, float); r = A.rough; u, v = seen(x, y); d = np.hypot(u, v); far = soft_((d - 60) / 220); off = np.abs(y - centre(x)); climb = (3.4 * soft_((v - 9) / 46) + 2.0 * np.sin(np.clip((v - 14) / 26, 0, 9)) * soft_((v - 14) / 20)) if N_ == 2 else 1.2 * soft_((v - 12) / 60)
    h = 20 * np.exp(-((d - 330) / 120) ** 2) * (1 + r(x, y, 420, 4)) + 46 * np.exp(-((d - 820) / 230) ** 2) * (1 + .8 * r(x, y, 760, 5)) + 105 * np.exp(-((d - 1800) / 480) ** 2) * (1 + .6 * r(x, y, 1300, 6)) + 235 * np.exp(-((d - 3700) / 800) ** 2) * (1 + .55 * r(x, y, 2300, 7)); town = 24 * np.exp(-(((x - 40) / 130) ** 2 + ((y - 470) / 90) ** 2))
    return climb + (h + town - 14) * far + 2.0 * r(x, y, 60, 3) * soft_((d - 16) / 50) + .30 * r(x, y, 11, 21) * soft_((d - 6) / 6) + .05 * r(x, y, 2.4, 16) * soft_((off - .9) / .8) * soft_((d - 3.2) / 3)


def bare(x, y):
    """1 where feet and paws have worn the grass away: on the path, under the oak, and where the mole has been."""
    x, y = np.asarray(x, float), np.asarray(y, float); jag = .20 * A.rough(x, y, 1.1, 1) + .10 * A.rough(x, y, .33, 2); off = np.abs(y - centre(x)) / np.sqrt(1 + slope(x) ** 2) + jag * .7; worn = 1 - np.clip((off - HALF + .10) / .22, 0, 1); q = np.hypot((x - OAK[0]) / 1.25, (y - OAK[1] + .3) / .95) + jag; worn = np.maximum(worn, (1 - np.clip((q - .55) / .45, 0, 1)) * .75)
    if N_ in MOUNDS: a, b = world(*MOUNDS[N_]); worn = np.maximum(worn, 1 - np.clip((np.hypot(x - a, y - b) - .30) / .12, 0, 1))
    if N_ == 5: worn = np.maximum(worn, (1 - np.clip((np.hypot((x - 55.2) / 1.9, (y - centre(55)) / 1.05) + jag - .8) / .25, 0, 1)))
    green = np.clip((A.rough(x, y, .62, 18) + .5 * A.rough(x, y, .21, 19) - .70) / .22, 0, 1) * .8; return np.clip(worn * (1 - green), 0, 1)


def ready():
    old = A.places
    def places(*a, **k): x, y, d, r = old(*a, **k); x, y = world(x, y); return x, y, d, r
    A.places, A.height, A.bare, A.YARD, A.in_strip = places, height, bare, (900, 900, 1, 1), lambda x, y: np.zeros(np.shape(x), bool); A.off_lane = lambda x, y: np.abs(y - centre(x)) + A.WIDE / 2 - HALF + .25
    J.height = height


def earth():
    def read(n, img, spot_):
        c = n.new('TexCoord'); m = n.new('Mapping'); m.inputs['Location'].default_value = (.5 - spot_[0] / spot_[2], .5 - spot_[1] / spot_[3], 0); m.inputs['Scale'].default_value = (1 / spot_[2], 1 / spot_[3], 1); i = n.new('TexImage'); i.image = img; i.extension = 'EXTEND'; n.link(c.outputs['Object'], m.inputs[0]).link(m.outputs[0], i.inputs[0]); return i.outputs[0]
    w = 11.0 if N_ == 2 else 9.0; cx, cy = world(0, 6.0 if N_ == 2 else 1.5); gx, gy = np.linspace(cx - w, cx + w, 2200), np.linspace(cy - w, cy + w, 2200); X, Y = np.meshgrid(gx, gy); near = A.painting('near', bare(X, Y).astype(np.float32), cx - w, cx + w, cy - w, cy + w)
    n = Nodes('soil'); at = n.place(); b = read(n, *near); fine, mid = n.noise(at, 60, 8, .7), n.noise(at, 5, 8, .65); v = n.new('TexVoronoi'); v.inputs['Scale'].default_value = 62; n.link(at, v.inputs['Vector']); stones = n.ramp(v.outputs['Distance'], .1, .55, 1, 0); dirt = n.mix(mid, (.165, .108, .064), (.345, .245, .155)); dirt = n.mix(n.noise(at, .8, 6, .6, (.45, .75)), dirt, (.110, .076, .050)); dirt = n.mix(n.maths('MULTIPLY', v.outputs['Color'], .28), dirt, (.38, .30, .22)); under = n.mix(mid, (.040, .038, .016), (.085, .070, .030)); hgt = n.maths('ADD', n.maths('MULTIPLY', stones, .4), n.maths('ADD', n.maths('MULTIPLY', fine, .5), n.maths('MULTIPLY', mid, 1.6))); m = n.set(colour=n.mix(b, under, dirt), rough=.93, normal=n.bump(hgt, .8, .012), spec=.2)
    k = 901; g0, g1 = np.linspace(cx - w, cx + w, k), np.linspace(cy - w, cy + w, k); X, Y = np.meshgrid(g0, g1); off = np.abs(Y - centre(X)); z = height(X, Y) + (.010 * A.rough(X, Y, .8, 80) + .006 * A.rough(X, Y, .25, 81)) - .008 + .020 * np.exp(-((off - HALF - .10) / .12) ** 2); i = np.arange(k * k).reshape(k, k); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(A.many('yard', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, smooth=True))
    n = Nodes('land'); a = n.new('Attribute'); a.attribute_name = 'tint'; at = n.place(); m = n.set(colour=n.mix(.3, a.outputs[0], (.060, .066, .020)), rough=.95, normal=n.bump(n.noise(at, .5, 8, .75), .6, .5), spec=.1)
    rr = np.concatenate([np.linspace(0, 300, 300), np.geomspace(302, 6500, 420)]); aa = np.radians(np.linspace(-180, 180, 1441)); R, T = np.meshgrid(rr, aa); X, Y = np.sin(T) * R + PX, np.cos(T) * R + PY; z = height(X, Y) - .03; inside = np.maximum(np.abs(X - cx), np.abs(Y - cy)) < w - .3; z = z - inside * .12; tint = A.fields(X, Y); meadow = soft_((150 - R) / 60)[..., None]; tint = tint * (1 - meadow) + np.array((.080, .105, .024)) * meadow; path = np.clip(1 - (np.abs(Y - centre(X)) - HALF) / .5, 0, 1)[..., None] * (R < 160)[..., None]; tint = tint * (1 - path) + np.array((.33, .24, .155)) * path; i = np.arange(R.size).reshape(R.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); link(A.many('land', np.stack([X.ravel(), Y.ravel(), z.ravel()], 1), f, m, tint.reshape(-1, 3), True))
    if N_ == 2:  # The path further away, over the hills.
        s = np.linspace(PX + 9, PX + 120, 700); c = np.stack([s, centre(s)], 1); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; side = np.stack([-d[:, 1], d[:, 0]], 1); v = np.concatenate([np.concatenate([c + side * q, height(*(c + side * q).T)[:, None] + .035], 1) for q in np.linspace(-HALF, HALF, 5)]); nn = len(s); f = np.concatenate([np.stack([np.arange(nn - 1) + q * nn, np.arange(nn - 1) + 1 + q * nn, np.arange(nn - 1) + 1 + (q + 1) * nn, np.arange(nn - 1) + (q + 1) * nn], 1) for q in range(4)]); link(A.many('ribbon', v, f, m, np.tile(np.array((.33, .24, .155)), (len(v), 1)), True))


def wood_(name, size=40):
    q = Nodes(name); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place((size, size, size / 8)); return q.set(colour=q.mix(q.noise(at, 1.0, 8, .7, (.3, .7)), (.15, .115, .080), (.40, .33, .245)), rough=.93, normal=q.bump(q.noise(at, 1.1, 9, .75), 1, .005), spec=.2)


def flags(a, b, sag, seed, n=22):
    """Little flags on a string, for a day that is not like the others."""
    r = np.random.default_rng(seed); a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 60)[:, None]; line = a + (b - a) * t - np.array((0, 0, 1)) * sag * 4 * t * (1 - t); S.pipe('string', [tuple(p) for p in line[::4]] + [tuple(line[-1])], .0030, painted('string', (.55, .50, .40), .8), 6); tones = ((.62, .035, .020), (.80, .46, .025), (.045, .20, .52), (.80, .77, .68), (.06, .32, .085)); along = (b - a) / np.linalg.norm(b - a); v, f, c = [], [], []
    for i in range(n):
        u = (i + .5) / n; p = a + (b - a) * u - np.array((0, 0, 1)) * sag * 4 * u * (1 - u); w, h = .060, .145; tone = np.array(tones[i % 5]) * r.uniform(.9, 1.1); swing = r.normal(.10, .12); rows = 7
        for k in range(rows):
            q = k / (rows - 1); half = w * (1 - q) + .001; z = -h * q; out = np.array((0, -1, 0)) * (math.sin(swing) * h * q + .010 * math.sin(q * 5 + i))
            for e in (-1, 0, 1): v.append(p + along * half * e + (0, 0, z) + out + np.array((0, -.006, 0)) * (1 - e * e) * math.sin(q * 7 + i)); c.append(tone)
        o = len(v) - rows * 3; f += [(o + 3 * k + j, o + 3 * k + j + 1, o + 3 * k + j + 4, o + 3 * k + j + 3) for k in range(rows - 1) for j in range(2)]
    link(A.many(f'flags{seed}', np.array(v), np.array(f), A.living('cloth', .45, .7), np.array(c), True))


def post(x, y, h, w, seed, mat): x, y = world(x, y); z = float(height(x, y)); S.limb('post', [(x + .012, y, z - .2), (x + .006, y + .004, z + h * .4), (x, y, z + h * .8), (x, y, z + h)], (w * 1.12, w * 1.05, w, w * .97), mat, seed, 96, .005, .07); cap = ball('cap', (x, y, z + h - .004), w * .965, mat); cap.scale.z = .16; return x, y, z + h


def furniture():
    mat = wood_('oldwood')
    if N_ in POSTS: x, y, h = POSTS[N_]; post(x, y, h, .062, 90, mat)
    if N_ in (1, 5):
        far = [post(x, y, h, .034, 91 + i, mat) for i, (x, y, h) in enumerate(((-1.75, 3.35, 1.42), (.10, 3.75, 1.50), (2.05, 3.50, 1.44)))]; tie = lambda q: (q[0], q[1] - .03, q[2] - .05); flags(tie(far[0]), tie(far[1]), .17, 1, 15); flags(tie(far[1]), tie(far[2]), .19, 2, 16)
        # A line of chalk across the path. Somebody has already stepped on it.
        lx = world(.52 if N_ == 1 else -.42, 2.1)[0]; r = np.random.default_rng(5); q = Nodes('chalk'); at = q.place(); q.set(colour=(.80, .78, .72), rough=.95); q.link(q.maths('MULTIPLY', q.noise(at, 34, 8, .75, (.40, .52)), 1.0), q.p.inputs['Alpha']); u = np.linspace(-HALF - .02, HALF + .02, 60); X = lx + np.array([[-.034], [.034]]) + .006 * A.rough(np.tile(u, (2, 1)), np.zeros((2, 60)) + np.array([[0], [9]]), .12, 3); Y = centre(lx) + np.tile(u, (2, 1)); Z = height(X, Y) + .0055; i = np.arange(120).reshape(2, 60); link(A.many('chalk', np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), np.stack([i[0, :-1], i[1, :-1], i[1, 1:], i[0, 1:]], -1), q.m))
    if N_ in STONES:
        x, y, h, w = STONES[N_]; x, y = world(x, y); r = np.random.default_rng(8); m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=6, radius=1); v = np.array([p.co[:] for p in m.verts]); f = np.array([[p.index for p in t.verts] for t in m.faces]); m.free(); k = 1 + .10 * np.sin(v @ r.uniform(-3, 3, 3) + 1) + .06 * np.sin(v @ r.uniform(-7, 7, 3)); v = v * k[:, None] * (w * 1.15, w, h * 1.25); v[:, 2] = np.minimum(v[:, 2], h - .02 * h * (v[:, 0] / w) ** 2 + .04 * h * np.sin(v[:, 0] * 40 / 1.0) * np.sin(v[:, 1] * 33)); q = Nodes('stone'); at = q.place(); link(A.many('flatstone', v + (x, y, float(height(x, y))), f, q.set(colour=q.mix(q.noise(at, 40, 8, .7, (.6, .75)), q.mix(q.noise(at, 14, 9, .7), (.17, .155, .135), (.36, .335, .30)), (.12, .15, .045)), rough=.9, normal=q.bump(q.noise(at, 60, 10, .75), .8, .006), spec=.3), smooth=True))
    if N_ in MOUNDS:
        x, y = world(*MOUNDS[N_]); r = np.random.default_rng(6); a = np.linspace(0, 2 * math.pi, 220); t = np.linspace(0, 1, 90); T, B = np.meshgrid(t, a); R = .40 * T; z = .150 * np.exp(-((R - .155) / .085) ** 2) * (R > .155) + .150 * (R <= .155) * (1 - 2.6 * (1 - R / .155) ** 1.4); X, Y = np.cos(B) * R + x, np.sin(B) * R + y; z = z + (.022 * A.rough(X, Y, .07, 31) + .014 * A.rough(X, Y, .03, 32)) * soft_((.40 - R) / .06) * (R > .10); i = np.arange(T.size).reshape(T.shape); q = Nodes('mole'); at = q.place(); m = q.set(colour=q.mix(q.noise(at, 30, 8, .7), (.075, .048, .030), (.185, .125, .080)), rough=.97, normal=q.bump(q.noise(at, 70, 10, .8), 1, .010), spec=.1); link(A.many('mound', np.stack([X.ravel(), Y.ravel(), (height(X, Y) + z).ravel()], 1), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), m, smooth=True)); n = 420; b, d = r.uniform(0, 6.283, n), .16 + .30 * r.beta(1.4, 2.2, n)
        for k in range(n): s = r.uniform(.004, .017) * (1 - .4 * (d[k] > .36)); px, py = x + math.cos(b[k]) * d[k], y + math.sin(b[k]) * d[k]; o = ball('crumb', (px, py, float(height(px, py)) + .150 * math.exp(-((d[k] - .155) / .085) ** 2) + s * .4), s, m); o.scale = r.uniform(.7, 1.2, 3)


def oak():
    """As old as four grandmothers, one after the other. Its roots are the best bed there is."""
    r = np.random.default_rng(33); ox, oy = OAK; z = float(height(ox, oy)); q = Nodes('oakbark'); a = q.new('Attribute'); a.attribute_name = 'tint'; at = q.place(); bark = q.set(colour=q.mix(q.noise(at, 3, 8, .7, (.45, .75)), a.outputs[0], (.115, .125, .060)), rough=.95, normal=q.bump(q.noise(at, 46, 10, .8), .8, .010), spec=.15); S.limb('oaktrunk', [(ox, oy, z - .3), (ox, oy, z + .15), (ox + .03, oy + .02, z + .7), (ox - .02, oy + .05, z + 1.8), (ox + .06, oy + .1, z + 3.4), (ox + .1, oy + .1, z + 5)], (TRUNK * 1.65, TRUNK * 1.32, TRUNK, TRUNK * .90, TRUNK * .80, TRUNK * .55), bark, 5, 260, .012, .16, 30)
    for i, a_ in enumerate((-2.75, -2.05, -1.30, -.55, .3, 1.4, 2.4)):
        c, s = math.cos(a_), math.sin(a_); long = r.uniform(.75, 1.15); w = r.uniform(.10, .15); p = lambda d, h: (ox + c * d - s * .12 * math.sin(d * 4 + i), oy + s * d + c * .12 * math.sin(d * 4 + i), z + h); S.limb('root', [p(.22, .42), p(.42, .20), p(.70, .055), p(.70 + long * .5, .015), p(.70 + long, -.07)], (w * 1.3, w * 1.05, w * .8, w * .5, w * .25), bark, 40 + i, 90, .008, .14, 12)
    boughs = (((0, 2.35), (-.9, -.5, 2.75), (-2.0, -1.0, 2.95), (-3.3, -1.4, 2.80), (.20, .15, .11, .05)), ((0, 2.7), (.9, -.7, 3.1), (1.9, -1.5, 3.25), (3.0, -2.1, 3.05), (.19, .14, .10, .05)), ((0, 3.2), (.1, -1.2, 3.7), (-.1, -2.4, 3.9), (.1, -3.6, 3.7), (.17, .13, .09, .04)), ((0, 3.4), (-1.1, .8, 4.0), (-2.4, 1.5, 4.3), (-3.6, 2.0, 4.3), (.17, .13, .09, .04)), ((0, 3.6), (1.2, .7, 4.2), (2.4, 1.3, 4.5), (3.6, 1.6, 4.5), (.17, .13, .09, .04))); tips = []
    for i, ((_, h), a_, b_, c_, w) in enumerate(boughs):
        _, f = S.limb('oakbough', [(ox, oy, z + h)] + [(ox + q_[0], oy + q_[1], z + q_[2]) for q_ in (a_, b_, c_)], w, bark, 60 + i, 90, .012, .12, 14); tips += [np.array(f(t)) for t in np.linspace(.28, 1, 26)]
    at, way, size = [], [], []; twig = painted('oaktwig', (.13, .10, .070), .85)
    for k, p in enumerate(tips):
        for _ in range(5):
            d = np.array((r.normal(0, 1), r.normal(0, 1), r.normal(.05, .55))); d /= np.linalg.norm(d); long = r.uniform(.35, .95); line = [p]
            for _ in range(6): d = d + r.normal(0, .20, 3) + (0, 0, -.10); d /= np.linalg.norm(d); line.append(line[-1] + d * long / 6)
            line = np.array(line); u, v = seen(line[-1][0], line[-1][1]); S.pipe('oaktwig', [tuple(q_) for q_ in line], .0055, twig, 5)
            for j in range(1, 7):
                for _ in range(5): e = r.normal(0, 1, 3) + (0, 0, -.2); e /= np.linalg.norm(e); at.append(line[j] + e * .02); way.append((line[j] - line[j - 1]) / (long / 6) * .6 + e); size.append(r.uniform(.070, .115))
    at, way, size = np.array(at), np.array(way), np.array(size); print('oak leaves', len(at)); S.foliage('oakleaves', at, way, size, 4); crowns = [J.crown(700 + i, 2.4, 9000) for i in range(3)]
    for k in range(34):
        a_, d = r.uniform(0, 6.283), 4.2 * r.uniform(.05, 1) ** .6; x, y = ox + math.cos(a_) * d, oy + math.sin(a_) * d; J.put(crowns[k % 3], x, y, r.uniform(.6, .95), r.uniform(0, 6), z + 4.6 + r.uniform(0, 2.2) - d * .22)
    n = 260; x, y = ox + r.normal(0, 1.4, n), oy - .4 + r.normal(0, 1.2, n); up = height(x, y) + .012; S.foliage('oldleaves', np.stack([x, y, up], 1), np.stack([r.normal(0, 1, n), r.normal(0, 1, n), r.normal(.05, .1, n)], 1), r.uniform(.05, .09, n), 6)


def woods():
    r = np.random.default_rng(130); oaks = [A.tree(f'oak{i}', 10, 100 + i, 'oak', 32000) for i in range(3)]; bushes = [A.tree(f'bush{i}', 2.2, 120 + i, 'bush', 9000) for i in range(3)]; see = lambda k, u, v, s, q=1.0: A.plant(k, *world(u, v), s, r.uniform(0, 6.28), q)
    for u, v, s in ({1: ((-15, 24, .62), (-21, 28, .7), (13, 31, .60), (22, 26, .75), (34, 40, .8), (-34, 44, .8), (3, 62, .7)), 2: ((-13, 22, .6), (-20, 34, .75), (15, 27, .6), (24, 40, .8), (-8, 52, .7), (30, 70, .9), (-32, 60, .9)), 3: ((-14, 26, .62), (-24, 34, .75), (19, 30, .6), (-6, 58, .75), (30, 50, .85)), 4: ((-13, 28, .62), (-25, 36, .75), (20, 32, .6), (-4, 60, .75), (33, 50, .85)), 5: ((-19, 30, .62), (-27, 33, .7), (15, 26, .62), (25, 33, .8), (6, 60, .7), (-40, 60, .9), (38, 58, .9))}[N_]): see(oaks[r.integers(3)], u, v, s)
    if N_ != 3 and N_ != 4 and N_ != 2: pass
    for u, v, s in ((-9.8, 15, .55), (-11.5, 14, .7), (10.8, 14.5, .6), (-15, 9, .7), (14, 7, .6), (-7.4, 19.5, .5), (7.6, 21.5, .55), (17, 16, .8), (-20, 19, .8)): see(bushes[r.integers(3)], u, v, s, 1.2)
    n = 0
    while n < 1500:
        a = r.uniform(-math.pi, math.pi); e = 130 + 2600 * r.random() ** 1.6; x, y = math.sin(a) * e + PX, math.cos(a) * e + PY; u, w = x * .92 + y * .38 + 40 * A.rough(x, y, 700, 90), -x * .38 + y * .92 + 40 * A.rough(x, y, 650, 91); hedge = min(abs(u / 170 - round(u / 170)) * 170, abs(w / 120 - round(w / 120)) * 120) < 3.5; wood = A.rough(x, y, 420, 131) > .50
        if not (hedge or wood) or (abs(x - 34) < 100 and 380 < y < 540): continue
        A.plant(oaks[r.integers(3)], x, y, r.uniform(.6, 1.15), r.uniform(0, 6.28), 1.15); n += 1


def stand_ins():
    c = lambda name, tone: painted(name, tone, .6)
    def put_(name, u, v, size, tone): x, y = world(u, v); o = box(name, (x, y, size[2] / 2), size, c(name, tone)); o.rotation_euler.z = -WAY
    put_('hare', -.62, 2.25, (.55, .22, .62), (.4, .25, .1)); put_('tortoise', .10, 1.95, (.60, .42, .38), (.12, .14, .07))


def site():
    start(); ready(); earth(); furniture(); oak()
    if '--light' not in sys.argv: A.grass(.55); A.stalks(); A.flowers(1.9); A.pebbles(.18)
    woods(); A.glowing = lambda name, c, p: painted('pane', (.02, .022, .028), .15); A.town()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around')): stand_ins()
    bpy.context.view_layer.update(); root = link(bpy.data.objects.new('world', None))
    for o in [o for o in bpy.data.objects if o.parent is None and o is not root]: o.parent = root
    root.rotation_euler.z = WAY; root.location = Matrix.Rotation(WAY, 3, 'Z') @ -Vector((PX, PY, 0)); A.heaven(ARG('sky'), PAGE.get('strength', 1.0)); s, h = PAGE['sun']; sunlight(math.radians(s), math.radians(h), PAGE['power'], PAGE['tint'], wide=PAGE.get('soft', .6))


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around')), 'look'); site(); at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-22, width=width, height=high)
    if what == 'plate': L.all_round(at, width, high, **PLATE)
    if what == 'around': L.all_round((0, 2.0, .7), width, high)
    shoot(out, samples)
