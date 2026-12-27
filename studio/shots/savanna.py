"""Where the big lion lives: a clearing of red earth in golden grass, under an old umbrella thorn, with a mountain far behind it. X is east and Y north, in metres.
Every page looks at the same clearing from another side, at another hour: `PAGES`. In the picture the camera is at the origin and looks along +y, as always. src/film/plains.ts has the same numbers.
Everything is grown by this file: nothing here is a scan or a photograph.
python3 studio/shots/savanna.py <out> <width> <height> <samples> --page=1 --sky=<sky.exr> [--plate|--around] [--crop=left,right,bottom,top] [--bare] [--light]"""
import inspect
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airfield as A  # noqa: E402
import launch as L  # noqa: E402
import racetrack as R  # noqa: E402
import street as S  # noqa: E402
from hall import ARG  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
EYE, BACK = .78, 3.3
#: Which way one looks (to the right of north); where the sun is, to the right of that, and how high.
PAGES = {1: dict(way=0, sun=(22, 58), power=12.5, tint=(1, .93, .80), strength=1.35), 2: dict(way=75, sun=(-62, 30), power=11.5, tint=(1, .86, .66), strength=1.2), 3: dict(way=-100, sun=(58, 36), power=11.5, tint=(1, .90, .74), strength=1.2),
         4: dict(way=-40, sun=(-70, 22), power=9.5, tint=(1, .78, .56), strength=1.15), 5: dict(way=35, sun=(13, 8), power=12.0, tint=(1, .60, .32), strength=1.2)}
N_ = int(ARG('page', '1')); PAGE = PAGES[N_]; WAY = math.radians(PAGE['way']); PX, PY = -BACK * math.sin(WAY), -BACK * math.cos(WAY)
#: The old tree, and as one sees it (right, ahead, high) the hill of the termites, on which the meerkat keeps its watch.
TREE = (-1.2, 3.7)
HILLS = {1: (1.12, 2.95, .34), 2: (-1.18, 3.05, .30), 3: (1.20, 3.00, .32), 4: (-1.20, 3.05, .34), 5: (-1.16, 3.00, .32)}
PEAK = (math.sin(math.radians(20)) * 6200, math.cos(math.radians(20)) * 6200)


def soft_(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def world(x, y): return x * math.cos(WAY) + y * math.sin(WAY) + PX, -x * math.sin(WAY) + y * math.cos(WAY) + PY
def seen(x, y): a, b = x - PX, y - PY; return a * math.cos(WAY) - b * math.sin(WAY), a * math.sin(WAY) + b * math.cos(WAY)


def height(x, y):
    """Flat for a very long way. Then low hills, and behind them the mountain with snow on it, though it is so hot here."""
    x, y = np.asarray(x, float), np.asarray(y, float); r = A.rough; d = np.hypot(x, y); q = np.hypot(x - PEAK[0], y - PEAK[1]); far = soft_((d - 500) / 1500)
    hills = 60 * np.exp(-((d - 2600) / 500) ** 2) * np.clip(.35 + r(x, y, 900, 5), 0, 3) + 120 * np.exp(-((d - 5200) / 900) ** 2) * np.clip(.4 + .8 * r(x, y, 1900, 6), 0, 3); peak = 820 * np.exp(-(q / 1500) ** 1.35) * (1 + .10 * r(x, y, 500, 7) * np.clip(q / 900, 0, 1)) - 60 * np.exp(-(q / 330) ** 2)
    return 1.4 * r(x, y, 90, 3) * soft_((d - 18) / 60) + .22 * r(x, y, 13, 21) * soft_((d - 6) / 6) + .035 * r(x, y, 2.4, 16) * soft_((d - 3.5) / 3) + (hills + peak) * far


def bare(x, y):
    """1 where nothing grows: in the clearing, along the way to the water, and here and there."""
    x, y = np.asarray(x, float), np.asarray(y, float); jag = .22 * A.rough(x, y, 1.1, 1) + .10 * A.rough(x, y, .33, 2); q = np.hypot(x / 4.6, y / 3.5) + jag * .55; worn = 1 - np.clip((q - .82) / .26, 0, 1); t = x * .5 + y * .87; off = np.abs(x * .87 - y * .5 + 1.2 * np.sin(t * .11)); worn = np.maximum(worn, (1 - np.clip((off - .5 + jag) / .35, 0, 1)) * (np.hypot(x, y) > 3)); spots = np.clip((A.rough(x, y, 4.5, 18) + .4 * A.rough(x, y, 1.2, 19) - .95) / .3, 0, 1) * .9
    tufts = np.clip((A.rough(x, y, .62, 23) + .5 * A.rough(x, y, .21, 24) - 1.05) / .2, 0, 1) * .85; return np.clip(np.maximum(worn, spots) * (1 - tufts), 0, 1)


def ready():
    """The meadow of the race lends its tools, with other numbers and other colours."""
    for k, v in dict(PAGE=PAGE, WAY=WAY, PX=PX, PY=PY, N_=0, height=height, bare=bare, centre=lambda x: np.asarray(x, float) * 0 + 900, world=world, seen=seen).items(): setattr(R, k, v)
    old = A.places
    def places(*a, **k): x, y, d, r = old(*a, **k); x, y = world(x, y); return x, y, d, r
    A.places, A.height, A.bare, A.YARD, A.in_strip = places, height, bare, (900, 900, 1, 1), lambda x, y: np.zeros(np.shape(x), bool); A.off_lane = lambda x, y: np.full(np.shape(x), 60.0); A.GREEN, A.OLIVE, A.STRAW = np.array((.200, .138, .056)), np.array((.330, .212, .098)), np.array((.500, .345, .185)); grow = A.blades; A.blades = lambda x, y, tall, wide, *a, **k: grow(x, y, tall * 1.9, wide, *a, **k)
    A.fields = lambda x, y: np.array((.255, .185, .068)) * (1 + .22 * A.rough(x, y, 60, 92) + .20 * A.rough(x, y, 420, 93))[..., None]
    text = inspect.getsource(A.pebbles); old_ = '((.36, .30, .235), (.25, .215, .18), (.44, .385, .31), (.30, .225, .16), (.17, .155, .145), (.50, .46, .40))'; assert old_ in text; exec(text.replace(old_, '((.40, .235, .135), (.28, .150, .085), (.48, .325, .215), (.34, .170, .085), (.20, .130, .095), (.55, .42, .31))').replace('(.10, .085, .07)', '(.13, .075, .05)'), A.__dict__)
    text = inspect.getsource(R.earth)
    for a, b in (('(.165, .108, .064), (.345, .245, .155)', '(.235, .098, .040), (.450, .225, .100)'), ('(.110, .076, .050)', '(.170, .078, .034)'), ('(.38, .30, .22)', '(.50, .30, .17)'), ('(.040, .038, .016), (.085, .070, .030)', '(.110, .070, .026), (.190, .120, .046)'), ('(.060, .066, .020)', '(.150, .105, .038)'), ('np.array((.080, .105, .024)) * meadow', 'np.array((.270, .195, .074)) * meadow')): assert a in text, a; text = text.replace(a, b)
    exec(text, R.__dict__)


def thorn(name, tall, seed, leaves, wood, at_=None):
    """An umbrella thorn: it parts low down, and all its leaves are in one flat roof, or in two or three, one above the other."""
    r = np.random.default_rng(seed); v, f, tips = [], [], []
    def limb(a, b, wa, wb, bend, n=9):
        a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n)[:, None]; side = r.normal(0, 1, 3); mid = np.sin(math.pi * t) * side * bend * np.linalg.norm(b - a); up = np.array((0, 0, 1)) * (np.sin(math.pi * t) * np.linalg.norm(b - a) * -.10); line = a + (b - a) * t + mid + up; line[1:-1] += r.normal(0, .012 * tall, (n - 2, 3)) * .5; o = len(v); sides = 9
        if at_ and wa > .0065 * tall:  # One that stands so near is grown with all its bark.
            x, y, k, turn = at_; c, s = math.cos(turn), math.sin(turn); z = float(height(x, y)) - .05; q = line[:, :] * k; S.limb('oldwood', [(x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2]) for p in q[::2]], [(wa + (wb - wa) * i / (len(q[::2]) - 1)) * k * (1.35 if i == 0 and a[2] < 0 else 1) for i in range(len(q[::2]))], wood, seed + len(tips) + int(wa * 1e4), 150 if wa > .02 * tall else 60, .012 if wa > .02 * tall else .03, .13, 9); return line
        for k in range(n):
            d = line[min(k + 1, n - 1)] - line[max(k - 1, 0)]; d /= np.linalg.norm(d); e = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); g = np.cross(d, e); w = wa + (wb - wa) * t[k, 0]; w *= 1 + .10 * r.normal(); v.extend(line[k] + (e * math.cos(q * 6.2832 / sides) + g * math.sin(q * 6.2832 / sides)) * w * (1 + .10 * math.sin(q * 3)) for q in range(sides))
        f.extend((o + k * sides + q, o + k * sides + (q + 1) % sides, o + (k + 1) * sides + (q + 1) % sides, o + (k + 1) * sides + q) for k in range(n - 1) for q in range(sides)); return line
    fork = np.array((r.normal(0, .03), r.normal(0, .03), .27)) * tall; limb((0, 0, -.03 * tall), fork, .042 * tall, .032 * tall, .05)
    roofs = [(0, 0, .93, .62)] + [(math.cos(a) * .34, math.sin(a) * .34, h, .34) for a, h in ((r.uniform(0, 6), .80), (r.uniform(0, 6), .72))]
    for i in range(6):
        a = i * 1.047 + r.uniform(-.3, .3); out = r.uniform(.17, .30); knee = fork + np.array((math.cos(a) * out * .45, math.sin(a) * out * .45, .24)) * tall; end = np.array((math.cos(a) * out * 1.3, math.sin(a) * out * 1.3, r.uniform(.74, .86))) * tall; limb(fork, knee, .021 * tall, .014 * tall, .06); grown = limb(knee, end, .014 * tall, .007 * tall, .06)
        for _ in range(5): b = r.uniform(0, 6.283); s = grown[int(r.integers(2, len(grown)))]; t = np.array((s[0] + math.cos(b) * r.uniform(.08, .22) * tall, s[1] + math.sin(b) * r.uniform(.08, .22) * tall, r.uniform(.82, .90) * tall)); limb(s, t, .006 * tall, .0022 * tall, .08, 6); tips.append(t)
    trunk = A.many(f'{name}-wood', np.array(v), np.array(f), wood, smooth=True); n = leaves; which = r.choice(len(roofs), n, p=(.62, .20, .18)); q = np.array(roofs)[which]; a = r.uniform(0, 6.283, n); d = np.sqrt(r.uniform(0, 1, n)); lump = 1 + .16 * np.sin(a * 5 + which) + .10 * np.sin(a * 11 + 2 * which); rr = d * q[:, 3] * lump; dome = .085 * (1 - d ** 2); clump = np.sin(rr * 55 + a * 9) * .012 + np.sin(a * 23 + rr * 31) * .010; at = np.stack([q[:, 0] + np.cos(a) * rr, q[:, 1] + np.sin(a) * rr, q[:, 2] + dome * r.uniform(.15, 1, n) + clump - .02 * r.random(n)], 1) * tall
    nrm = r.normal(0, .6, (n, 3)) + (0, 0, .9); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; e = np.cross(nrm, r.normal(size=(n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(nrm, e); s = tall * .0085 * (26000 / n) ** .4 * r.uniform(.6, 1.4, (n, 1)); quad = np.stack([at - e * s, at + g * s * .5, at + e * s, at - g * s * .5], 1).reshape(-1, 3); tone = np.array((.090, .098, .026)) * r.uniform(.65, 1.35, (n, 1)); tone = tone * .8 + np.array((.20, .15, .04)) * .2 * r.random((n, 1)); return trunk, A.many(f'{name}-crown', quad, np.arange(n * 4).reshape(-1, 4), A.living(f'leaf-{name}', .42, .55), np.repeat(tone, 4, 0))


def bark_(): q = Nodes('thornbark'); at = q.place((6, 6, 1.2)); return q.set(colour=q.mix(q.noise(at, 2.4, 9, .75, (.35, .65)), (.085, .058, .040), (.27, .20, .145)), rough=.95, normal=q.bump(q.noise(at, 5, 10, .8), 1, .03), spec=.15)


def stones():
    """Round old rocks, some as large as a house, that the wind has been polishing since long before there were lions."""
    r = np.random.default_rng(77); q = Nodes('kopje'); at = q.place(); m = q.set(colour=q.mix(q.noise(at, 1.1, 9, .7, (.4, .7)), q.mix(q.noise(at, 9, 9, .7), (.20, .135, .095), (.42, .315, .235)), (.12, .095, .075)), rough=.92, normal=q.bump(q.noise(at, 16, 11, .75), .8, .03), spec=.2)
    def rock(x, y, size, flat_=.75):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=5, radius=1); v = np.array([p.co[:] for p in b.verts]); f = np.array([[p.index for p in t.verts] for t in b.faces]); b.free(); k = 1 + sum(.13 / (i + 1) * np.sin(v @ r.uniform(-2.2 * (i + 1), 2.2 * (i + 1), 3) + r.uniform(0, 6)) for i in range(5)); v = v * k[:, None] * (size * r.uniform(.85, 1.25), size * r.uniform(.8, 1.1), size * flat_); link(A.many('rock', v + (x, y, float(height(x, y)) + size * flat_ * .45), f, m, smooth=True))
    for u, v, s in {1: ((9, 26, 2.6), (12.5, 27, 3.4), (11, 23.5, 1.4), (-20, 50, 4)), 2: ((-9, 34, 3), (-5.5, 35, 4.2), (-7, 31, 1.6), (18, 60, 5)), 3: ((-11, 28, 2.6), (-14, 30, 3.6), (4, 70, 5)), 4: ((-10, 30, 2.8), (-13, 31, 3.8), (-9.4, 27, 1.3)), 5: ((13, 30, 2.6), (16.5, 31, 3.8), (14, 26.5, 1.2))}[N_]: rock(*world(u, v), s)
    for _ in range(46): a, d = r.uniform(0, 6.283), r.uniform(3.3, 9); rock(math.cos(a) * d, math.sin(a) * d * .8, r.uniform(.02, .085))
    # The hill that the termites have built, and the meerkat borrows.
    x, y, h = HILLS[N_]; x, y = world(x, y); z = float(height(x, y)); q = Nodes('termites'); at = q.place(); m = q.set(colour=q.mix(q.noise(at, 9, 9, .7), (.235, .095, .040), (.43, .205, .092)), rough=.97, normal=q.bump(q.noise(at, 42, 10, .8), 1, .014), spec=.1); a, t = np.meshgrid(np.linspace(0, 6.2832, 260), np.linspace(0, 1, 150)); prof = np.interp(t, (0, .25, .55, .80, .90, .965, 1), (.34, .235, .175, .140, .115, .070, 0)); up = np.interp(t, (0, .25, .55, .80, .90, .965, 1), (-.02, .22, .58, .90, .985, 1.0, 1.0)) * h; rr = prof * (1 + (.16 * np.sin(a * 3 + 1 + 3 * up) + .10 * np.sin(a * 7 + 9 * up) + .05 * np.sin(a * 13 - 20 * up)) * np.clip((1 - t) * 4, 0, 1)); i = np.arange(a.size).reshape(a.shape); X, Y = x + np.cos(a) * rr, y + np.sin(a) * rr; link(A.many('termites', np.stack([X.ravel(), Y.ravel(), (z + up).ravel()], 1), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), m, smooth=True))


def trees():
    r = np.random.default_rng(131); bark = bark_(); kinds = [thorn(f'thorn{i}', 7, 200 + i, 26000, bark) for i in range(3)]; far = [thorn(f'far{i}', 7, 210 + i, 5000, bark) for i in range(3)]; bushes = [A.tree(f'bush{i}', 2.2, 120 + i, 'bush', 9000) for i in range(3)]; old = thorn('old', 7.6, 231, 170000, bark, (*TREE, .92, .4)); put = lambda k, x, y, s, a=0.0: A.plant(k, x, y, s, a)
    put(old, *TREE, .92, .4)
    for u, v, s in {1: ((-16, 38, .95), (17, 46, 1.0), (4, 62, .9), (-30, 60, 1.1)), 2: ((9, 34, .95), (17, 42, 1.1), (-17, 52, 1.0), (30, 70, 1)), 3: ((-20, 44, 1.0), (8, 40, .95), (24, 58, 1.1), (-4, 75, 1)), 4: ((-22, 42, 1.0), (-4, 48, .9), (13, 60, 1.0)), 5: ((9, 42, 1.0), (22, 52, 1.1), (-3, 66, .95), (30, 40, .8), (-24, 60, 1.0))}[N_]: put(kinds[r.integers(3)], *world(u, v), s, r.uniform(0, 6.28))
    for u, v, s in ((-10.5, 15, .5), (-13, 13, .7), (11.5, 14, .55), (-16, 8, .7), (15, 7, .6), (7.6, 22, .5), (18, 16, .8), (-7, 24, .45)): put(bushes[r.integers(3)], *world(u, v), s, r.uniform(0, 6.28))
    n = 0
    while n < 620:
        a = r.uniform(-math.pi, math.pi); e = 80 + 2300 * r.random() ** 1.5; x, y = math.sin(a) * e, math.cos(a) * e
        if A.rough(x, y, 300, 131) < -.15: continue
        put((far if e > 260 else kinds)[r.integers(3)], x, y, r.uniform(.6, 1.15), r.uniform(0, 6.28)); n += 1
    # What the old tree has dropped.
    n = 340; x, y = r.normal(-.3, 1.7, n), r.normal(.8, 1.6, n); up = height(x, y) + .010; S.foliage('dropped', np.stack([x, y, up], 1), np.stack([r.normal(0, 1, n), r.normal(0, 1, n), r.normal(.05, .1, n)], 1), r.uniform(.018, .042, n), 6)


def snow():
    """On the top of the mountain, where one can not see that it is white earth."""
    rr, aa = np.meshgrid(np.linspace(0, 1500, 160), np.linspace(0, 6.2832, 360)); x, y = PEAK[0] + np.cos(aa) * rr, PEAK[1] + np.sin(aa) * rr; z = height(x, y) + 2; on = z > 560 + 60 * A.rough(x, y, 160, 9) + 40 * A.rough(x, y, 60, 10); i = np.arange(rr.size).reshape(rr.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); f = f[on.ravel()[f].all(1)]
    if len(f): link(A.many('snow', np.stack([x.ravel(), y.ravel(), z.ravel()], 1), f, painted('snow', (.80, .82, .86), .7), smooth=True))


def stand_ins():
    def put_(name, u, v, size, tone): x, y = world(u, v); o = box(name, (x, y, size[2] / 2), size, painted(name, tone, .6)); o.rotation_euler.z = -WAY
    put_('lion', .30, 3.2, (1.5, .45, .62), (.45, .26, .1)); put_('mouse', -.42, 2.2, (.12, .12, .28), (.3, .2, .12)); x, y, h = HILLS[N_]; X, Y = world(x, y); box('meerkat', (X, Y, h + .3), (.16, .16, .6), painted('meerkat', (.4, .3, .2), .6))


def site():
    start(); ready(); R.earth(); stones(); snow()
    if '--light' not in sys.argv: A.grass(.55); A.stalks(); A.pebbles(.22)
    trees()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around')): stand_ins()
    bpy.context.view_layer.update(); root = link(bpy.data.objects.new('world', None))
    for o in [o for o in bpy.data.objects if o.parent is None and o is not root]: o.parent = root
    root.rotation_euler.z = WAY; root.location = Matrix.Rotation(WAY, 3, 'Z') @ -Vector((PX, PY, 0)); A.heaven(ARG('sky'), PAGE.get('strength', 1.0)); s, h = PAGE['sun']; sunlight(math.radians(s), math.radians(h), PAGE['power'], PAGE['tint'], wide=.6)


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around')), 'look'); site(); at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-22, width=width, height=high)
    if what == 'plate': L.all_round(at, width, high, **PLATE)
    if what == 'around': L.all_round((0, 2.4, .8), width, high)
    shoot(out, samples)
