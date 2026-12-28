"""The sleepy little forest: a clearing between old oaks, by moonlight. Moss, ferns, last year's leaves, a hollow tree somebody lives in, a den under a bank, and a pond.
The camera is at the origin of the ground plan, EYE above the ground, and looks along +y; x runs to the right. src/film/glade.ts has the same numbers. Everything is grown by this file.
python3 studio/shots/forest.py <out> <width> <height> <samples> --page=1 --sky=<sky.exr> [--plate|--around] [--crop=left,right,bottom,top] [--bare] [--light]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airfield as A  # noqa: E402
import jungle as J  # noqa: E402
import launch as L  # noqa: E402
import street as S  # noqa: E402
from hall import ARG  # noqa: E402
from jungle import arch, bush, fern, grown, leaf_stuff, mossy, sheets, smooth, tubes  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
EYE = .62
#: Where the moon stands (to the right, and how high it shines from), where one can see out of the forest (from, to), and what is there besides.
PAGES = {
    1: dict(moon=(26, 34), power=17.0, strength=1.5, gap=(-10, 34), seed=5, stump=(-.92, 2.62, .50, .21), log=((2.3, 4.5), (4.6, 5.9), .20)),
    2: dict(moon=(-46, 40), power=15.0, strength=1.5, gap=(20, 40), seed=8, home=(-.10, 4.05, .95), lamp=9),
    3: dict(moon=(48, 40), power=15.0, strength=1.5, gap=(-44, -24), seed=13, den=(-.42, 4.7), log=((.35, 3.15), (2.5, 3.75), .19)),
    4: dict(moon=(-16, 32), power=17.0, strength=1.5, gap=(-34, 12), seed=21, pond=(-.55, 4.6, 2.5, 1.75), stone=(-.72, 2.42, .30, .13), log=((-.35, 2.02), (.75, 1.72), .070)),
    5: dict(moon=(20, 34), power=17.0, strength=1.5, gap=(-14, 36), seed=34, stump=(-1.12, 3.0, .56, .21), log=((.9, 5.0), (3.2, 4.4), .22)),
}
N_ = int(ARG('page', '1')); PAGE = PAGES[N_]; R_ = np.random.default_rng(PAGE['seed'])


def open_(x, y):
    """1 where one looks out of the forest, over the valley."""
    a, b = PAGE['gap']; az = np.degrees(np.arctan2(x, np.maximum(y, .01))); return smooth(a - 3, a + 3, az) * smooth(b + 3, b - 3, az) * (np.asarray(y) > 0)


def wet(x, y):
    if 'pond' not in PAGE: return np.zeros(np.broadcast(x, y).shape)
    cx, cy, a, b = PAGE['pond']; x, y = np.asarray(x, float), np.asarray(y, float); return np.sqrt(((x - cx) / a) ** 2 + ((y - cy) / b) ** 2) + .10 * A.rough(x, y, .9, 5) + .06 * A.rough(x, y, .3, 6)


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.hypot(x, y); h = (.10 * A.rough(x, y, 4, 1) + .025 * A.rough(x, y, .8, 2)) * smooth(1.0, 6, d) + .012 * A.rough(x, y, .5, 3); out = open_(x, y); h = h + .55 * smooth(4.6, 16, d) * (1 - out) * (1 + .6 * A.rough(x, y, 9, 4)); h = h - out * (smooth(7.0, 40, d) * 7 + smooth(40, 400, d) * 26) + out * smooth(500, 2600, d) * (70 + 150 * A.rough(x, y, 900, 7) + 60 * A.rough(x, y, 300, 8))
    if 'pond' in PAGE: h = h - .34 * smooth(1.06, .70, wet(x, y)) - .05 * smooth(1.5, .9, wet(x, y))
    if 'den' in PAGE: cx, cy = PAGE['den']; h = h + 1.0 * np.exp(-(((x - cx) / 1.9) ** 2 + ((y - cy - 1.55) / 1.15) ** 2) ** 1.6)
    return h


J.height, J.bank, J.N_, J.R_ = height, lambda x, y: np.zeros(np.broadcast(x, y).shape), N_, R_
put = J.put


def bark(): return mossy('oldbark', .60, 2.0)


def oak(x, y, w, tall, seed, roots=6, lean=None, near=False):
    """A trunk that has stood here for three hundred years, and holds on with its toes."""
    r = np.random.default_rng(seed); z = float(height(x, y)); d = math.hypot(x, y); lean = r.normal(0, .30, 2) if lean is None else lean; fine = .006 if near else .010 + .0035 * d; around = 190 if near else int(np.clip(170 / d ** .5, 28, 110))
    S.limb('trunk', [(x, y, z - .3), (x + lean[0] * .04, y + lean[1] * .04, z + .25), (x + lean[0] * .15, y + lean[1] * .15, z + 1.0), (x + lean[0] * .5, y + lean[1] * .5, z + 2.8), (x + lean[0], y + lean[1], z + 6), (x + lean[0] * 1.6, y + lean[1] * 1.6, z + tall)], (w * 1.75, w * 1.30, w, w * .88, w * .72, w * .35), bark(), seed, around, fine, .20, 6)
    for i in range(roots if d < 9 else 0):
        a = i * 6.2832 / roots + r.normal(0, .25); far = w * r.uniform(2.2, 3.8); p = [(x + math.cos(a) * w * .55, y + math.sin(a) * w * .55, z + w * r.uniform(.9, 1.5))]
        for t in (.30, .55, .8, 1.0): b = a + r.normal(0, .16); q = (x + math.cos(b) * (w * .8 + far * t), y + math.sin(b) * (w * .8 + far * t)); p.append((*q, float(height(*q)) + w * (.40 * (1 - t) ** 1.6 - .10 * t)))
        S.limb('root', p, [w * k for k in (.42, .30, .20, .13, .05)], bark(), seed * 7 + i, 90 if d < 5 else 40, .008 if d < 5 else .02, .20, 6)
    for i in range(5 if d < 16 else 3):  # Boughs, that begin above the picture or just in it.
        h_ = r.uniform(2.4, 6.0); a = r.uniform(0, 6.283); long = r.uniform(1.6, 3.6); b = np.array((x + lean[0] * h_ / 6, y + lean[1] * h_ / 6, z + h_)); e = np.array((math.cos(a), math.sin(a), r.uniform(.15, .7))); s = np.cross(e, (0, 0, 1)); S.limb('boughs', [tuple(b), tuple(b + e * long * .35 + s * r.normal(0, .2)), tuple(b + e * long * .7 + s * r.normal(0, .3)), tuple(b + e * long + (0, 0, .3))], [w * k for k in (.42, .30, .20, .08)], bark(), seed * 11 + i, 40, .02, .2, 6)


def forest():
    r = R_; trees = []; tries = 0; a, b = PAGE['gap']; keep_out = [(PAGE[k][0], PAGE[k][1], s) for k, s in (('home', 1.7), ('den', 2.6), ('pond', 2.7), ('stump', .9)) if k in PAGE]
    while len(trees) < 74 and tries < 6000:
        tries += 1; az = r.uniform(-80, 80); d = 3.5 + 30 * r.uniform() ** 1.3
        if a - 2 < az < b + 2 or (abs(az) < 17 and d < 6.5): continue
        x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; w = min(r.uniform(.14, .42), d * .060)
        if any(math.hypot(x - p, y - q) < .9 + (w + s) * 1.8 for p, q, s in trees) or any(math.hypot(x - p, y - q) < s for p, q, s in keep_out): continue
        trees.append((x, y, w)); oak(x, y, w, max(15, d * .95), 200 + len(trees), near=d < 5.5)
    print('trees', len(trees)); crowns = [J.crown(300 + i, 2.6, 8000) for i in range(4)]; s_, h_ = PAGE['moon']
    for i in range(150):  # The roof, with a hole in it for the moon.
        az = r.uniform(-180, 180); d = 28 * r.uniform(.02, 1) ** .6; x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; z = r.uniform(4.6, 11); hx, hy = math.sin(math.radians(s_)) * z / math.tan(math.radians(h_)), math.cos(math.radians(s_)) * z / math.tan(math.radians(h_))
        if math.hypot(x - hx, y - 2.8 - hy) < 3.1 or (a - 6 < az < b + 6 and d > 4): continue
        put(crowns[i % 4], x, y, r.uniform(.8, 1.3), r.uniform(0, 6), z)
    for i in range(110):  # Where one cannot see any further, there is still more forest.
        az = r.uniform(-85, 85); d = r.uniform(24, 40)
        if a - 4 < az < b + 4: continue
        put(crowns[i % 4], math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d, r.uniform(.9, 1.6), r.uniform(0, 6), r.uniform(1.5, 14), r.uniform(-.6, .6))
    for i in range(420):  # Down in the valley the forest goes on, as far as the hills.
        az = r.uniform(a - 4, b + 4); d = 26 + 700 * r.uniform() ** 1.8; x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d
        if 80 < d < 210 and abs(az - (a + b) / 2) < 9: continue
        put(crowns[i % 4], x, y, r.uniform(.9, 1.7), r.uniform(0, 6), float(height(x, y)) + r.uniform(.4, 1.8))
    n = 26000; az = np.radians(r.uniform(a - 8, b + 8, n)); d = 420 + 3000 * r.uniform(0, 1, n) ** 1.3; x, y = np.sin(az) * d, np.cos(az) * d; z = height(x, y); q = r.uniform(5, 11, n) * (1 + d / 2600); t = np.array([(-.5, 0, 0), (.5, 0, 0), (.28, 0, .7), (0, 0, 1), (-.28, 0, .7)]); v = np.stack([x, y, z - 1], 1)[:, None] + t[None] * q[:, None, None] * (1, 1, 1.5); link(A.many('hills', v.reshape(-1, 3), np.arange(n * 5).reshape(-1, 5), painted('pines', (.030, .050, .030), .95)))


def mushrooms(spots, seed=3):
    """Small ones, that stand together and tell each other stories. Their caps hold a little light."""
    r = np.random.default_rng(seed); cap = Nodes('cap'); at = cap.place(); c = cap.mix(cap.noise(at, 90, 5, .6), (.46, .17, .06), (.66, .34, .13)); m = cap.set(colour=c, rough=.38, normal=cap.bump(cap.noise(at, 220, 5, .6), .2, .001), spec=.5); stem = painted('stem', (.70, .62, .48), .6)
    for x, y, k, many_ in spots:
        for _ in range(many_):
            X, Y = x + r.normal(0, .05 * k), y + r.normal(0, .04 * k); z = float(height(X, Y)); h, s = k * r.uniform(.05, .12), k * r.uniform(.022, .042); tilt = r.normal(0, .10, 2); a, t = np.meshgrid(np.linspace(0, 6.2832, 40), np.linspace(0, 1, 16)); i = np.arange(a.size).reshape(a.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
            u = t * 1.9; rr, zz = np.sin(np.minimum(u, 1.75)) * s * (1 - .25 * np.maximum(u - 1.6, 0)), np.cos(u) * s * .85 + h; link(A.many('cap', np.stack([X + tilt[0] * h + np.cos(a) * rr, Y + tilt[1] * h + np.sin(a) * rr, z + zz], -1).reshape(-1, 3), f[:, ::-1], m, smooth=True)); rr = s * .22 * (1.25 - .35 * t); link(A.many('stem', np.stack([X + tilt[0] * h * t + np.cos(a) * rr, Y + tilt[1] * h * t + np.sin(a) * rr, z - .01 + t * (h + s * .2)], -1).reshape(-1, 3), f, stem, smooth=True))


def wood():
    """What lies about: a fallen trunk, and the stump the owl likes best."""
    if 'log' in PAGE:
        (x0, y0), (x1, y1), w = PAGE['log']; n = 7; t = np.linspace(0, 1, n); p = [(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k + .04 * math.sin(k * 5), float(height(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k)) + w * .82) for k in t]; thick = w * (1.05 - .22 * t); _, f = S.limb('log', p, thick, mossy('logbark', .70, 1.0), 55 + N_, 170, .006, .14, 6); J.moss(f, thick, 'logmoss', 60000, low=.1, long=.016)
        for i in range(5): k = .12 + i * .19; at = f(k); put(fern(700 + i, .30), at[0], at[1] + w * .3, .9, i * 2.0, at[2] + w * .6) if N_ != 4 else None
        for k, e in ((0, -1), (1, 1)):  # Its ends, with all its years.
            d = np.array(f(1.0)) - np.array(f(.98)) if k else np.array(f(0.0)) - np.array(f(.02)); disc(np.array(f(float(k))), d / np.linalg.norm(d), float(thick[-1 if k else 0]) * .96)
    if 'stump' in PAGE:
        x, y, h, w = PAGE['stump']; z = float(height(x, y)); p = [(x, y, z - .2), (x + .01, y, z + .10), (x + .015, y, z + .28), (x + .01, y, z + h - .06), (x + .01, y, z + h)]; S.limb('stump', p, (w * 1.7, w * 1.25, w, w * .96, w * .97), bark(), 91, 230, .005, .15, 5); disc(np.array((x + .01, y, z + h - .004)), np.array((0, 0, 1.0)), w * .98)
        for i in range(6):
            a = i * 1.047 + .3; q = [(x + math.cos(a) * w * .6, y + math.sin(a) * w * .6, z + .20)] + [(x + math.cos(a + .1 * k) * (w + .12 * k), y + math.sin(a + .1 * k) * (w + .12 * k), z + (.10, .05, .01, -.05)[k - 1]) for k in (1, 2, 3, 4)]; S.limb('root', q, (.085, .062, .042, .026, .010), bark(), 95 + i, 80, .007, .2, 6)
        mushrooms(((x + .30, y - .22, 1.0, 6), (x - .26, y - .24, .8, 4)))


def disc(at, way, w):
    """Where a tree was cut or broke: rings, one for every year."""
    q = Nodes('rings'); a = q.new('Attribute'); a.attribute_name = 'where'; s = q.new('SeparateColor'); q.link(a.outputs[0], s.inputs[0]); g = q.place(); d = q.maths('ADD', s.outputs[0], q.maths('MULTIPLY', q.noise(g, 9, 5, .6), .10)); ring = q.maths('ADD', .5, q.maths('MULTIPLY', q.maths('SINE', q.maths('MULTIPLY', d, 90.0)), .5)); m = q.set(colour=q.mix(q.noise(g, 6, 7, .7, (.45, .65)), q.mix(ring, (.16, .095, .050), (.36, .24, .14)), (.060, .095, .022)), rough=.9, normal=q.bump(q.maths('ADD', ring, q.noise(g, 60, 7, .7)), .6, .004), spec=.2)
    e = np.cross(way, (0, 0, 1) if abs(way[2]) < .9 else (0, 1, 0)); e /= np.linalg.norm(e); k = np.cross(way, e); t, b = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 6.2832, 97)); rr = t * w * (1 + .03 * np.sin(b * 5)); v = at + e * (np.cos(b) * rr)[..., None] + k * (np.sin(b) * rr)[..., None] + way * (.004 * np.sin(t * 9 + b * 2) - .02 * t ** 6)[..., None]; i = np.arange(t.size).reshape(t.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); o = link(A.many('disc', v.reshape(-1, 3), f, m, smooth=True)); c = o.data.color_attributes.new('where', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.stack([t.ravel(), b.ravel() / 6.2832, 0 * t.ravel(), 1 + 0 * t.ravel()], 1).astype(np.float32).ravel())


def home():
    """The largest oak of all is hollow, and in the hollow it is warm: a bed of leaves, and a jar with glow-worms that hangs from the ceiling."""
    if 'home' not in PAGE: return
    x, y, w = PAGE['home']; z = float(height(x, y)); a, h = np.meshgrid(np.linspace(-math.pi, math.pi, 1100), np.linspace(0, 1, 620) ** 1.15); up = -.25 + h * 5.4; r = np.random.default_rng(3)
    wrap = lambda sx, sy, s, o=6: np.stack([A.rough(np.cos(a) * sx + s, np.sin(a) * sx + up * sy, 1.0, o + i) for i in range(1)])[0]
    ridge = 1 - np.abs(A.rough(np.cos(a) * 7, np.sin(a) * 7 + up * .55, 1.0, 11)) * 2.0; deep = 1 - np.abs(A.rough(np.cos(a) * 16, np.sin(a) * 16 + up * 1.3, 1.0, 12)) * 2.0; fine = A.rough(np.cos(a) * 60, np.sin(a) * 60 + up * 14, 1.0, 13); lumps = wrap(1.5, .6, 0); flare = .62 * np.exp(-np.maximum(up, 0) / .30) * (1 + .75 * np.sin(a * 7 + 1.0 + .5 * lumps)) + .10 * np.exp(-np.maximum(up, 0) / 1.2); R = w * (1 + flare * .75 + .10 * lumps) + .050 * ridge + .022 * deep + .006 * fine
    # The way in: an arch, with a thick lip where the bark has grown round it.
    front = a + math.pi / 2; front = np.arctan2(np.sin(front), np.cos(front)); u = front * w * 1.05; arch_ = np.sqrt((np.abs(u - .02) / (.46 + .03 * np.sin(up * 7))) ** 2.6 + (np.maximum(up - .28, 0) / .56) ** 2.2); lip = np.exp(-((arch_ - 1.10) / .10) ** 2); inside = smooth(1.02, .86, arch_); R = R * (1 + .085 * lip * (up < 1.4)); depth = .98 * inside ** .6 * (1 - .10 * np.clip(arch_, 0, 1) ** 2); R = R - depth * w
    X, Y = x + np.cos(a) * R, y + np.sin(a) * R; Z = z + up - .02 * inside; ground = height(X, Y); Z = np.where((inside > .5) & (up < .06), np.maximum(ground + .012, Z * 0 + z + .015), Z); i = np.arange(a.size).reshape(a.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); tone = np.clip(.5 + .38 * ridge + .18 * deep, 0, 1)[..., None]; c = np.array((.042, .032, .024)) * (1 - tone) + np.array((.23, .18, .13)) * tone; c = c * (1 - inside[..., None] * .7) + np.array((.30, .175, .085)) * (inside * (.6 + .4 * tone[..., 0]))[..., None] * .9; link(A.many('home', np.stack([X, Y, Z], -1).reshape(-1, 3), f, mossy('homebark', .56, 2.0), c.reshape(-1, 3), smooth=True))
    for k in range(7): b = -1.57 + (k - 3) * .72 + r.normal(0, .08); b += .25 * np.sign(k - 3 + .01) if abs(k - 3) < 1 else 0; far = w * 1.5; p = [(x + math.cos(b) * w * .9, y + math.sin(b) * w * .9, z + .42)] + [(x + math.cos(b + .1 * t) * (w + far * t), y + math.sin(b + .1 * t) * (w + far * t), z + (.26 * max(0, 1 - t) ** 1.4 - .05 * t)) for t in (.25, .5, .8, 1.1)]; S.limb('root', p, (.20, .16, .11, .07, .03), bark(), 60 + k, 120, .007, .2, 6) if k != 3 else None
    # Its bed: dry leaves and moss, as high as a pillow.
    n = 2600; t, b = r.uniform(0, 1, n) ** .5, r.uniform(0, 6.283, n); bx, by = x + np.cos(b) * t * .42, y - w * .62 + np.sin(b) * t * .36; bz = z + .02 + .10 * (1 - t ** 2) * r.uniform(.4, 1, n); q = r.uniform(0, 6.283, n); link(grown('bed', sheets(np.stack([bx, by, bz], 1), np.stack([np.cos(q), np.sin(q), r.normal(0, .3, n)], 1), np.stack([r.normal(0, .5, n), r.normal(0, .5, n), np.ones(n)], 1), r.uniform(.05, .11, n), .026, 'oval', 5, 2, r.uniform(-.4, .9, n), .25, 0, ((.36, .19, .050), (.26, .12, .036), (.42, .25, .075)), 19), leaf_stuff('bedleaf', 8, .22, .6, 1.6)))
    jar(x + .16, y - w * .80, z + .60)


def jar(x, y, z):
    """Glow-worms in a jar on a string. They like it there, and the lid is always open."""
    glass = Nodes('jar'); m = glass.set(colour=(.95, 1, .97), rough=.03, spec=.5); glass.p.inputs['Transmission Weight'].default_value = 1; a, t = np.meshgrid(np.linspace(0, 6.2832, 60), np.linspace(0, 1, 30)); rr = np.interp(t, (0, .04, .12, .75, .88, .94, 1), (.0, .030, .036, .036, .026, .026, .028)); zz = np.interp(t, (0, .04, .12, .75, .88, .94, 1), (0, 0, .008, .070, .080, .090, .092)); i = np.arange(a.size).reshape(a.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(A.many('jar', np.stack([x + np.cos(a) * rr, y + np.sin(a) * rr, z + zz], -1).reshape(-1, 3), f, m, smooth=True)); r = np.random.default_rng(6)
    for _ in range(9): p = r.normal(0, .012, 3); ball('worm', (x + p[0], y + p[1], z + .035 + p[2] * 1.3), .0042, glowing('worm', (1, .72, .22), 60))
    link(grown('string', [tubes([np.array([(x, y, z + .088), (x + .002, y, z + .16), (x, y + .01, z + .40)])], [.0016], (.35, .28, .18), 5)], leaf_stuff('twine', 3, .1, .9, 1)))
    d = bpy.data.lights.new('lamp', 'POINT'); d.energy, d.color, d.shadow_soft_size = PAGE.get('lamp', 8), (1, .62, .24), .03; o = link(bpy.data.objects.new('lamp', d)); o.location = (x, y - .05, z + .02)


def den():
    """Under the bank, between the roots of a tree that stands on top of it, there is a hole as large as a bear."""
    if 'den' not in PAGE: return
    x, y = PAGE['den']; q = Nodes('earthwall'); at = q.place(); q.set(colour=q.mix(q.noise(at, 5, 8, .7), (.045, .028, .018), (.135, .085, .050)), rough=.97, normal=q.bump(q.noise(at, 26, 9, .8), 1, .03), spec=.1); m = q.m if hasattr(q, 'm') else bpy.data.materials['earthwall']; u, v = np.meshgrid(np.linspace(-1.9, 1.9, 420), np.linspace(0, 1, 240)); top = height(x + u, np.full_like(u, y + .75)); hole = np.sqrt((np.abs(u - .05) / (.78 + .05 * np.sin(v * 9))) ** 2.4 + (np.maximum(v * 1.35 - .30, 0) / .62) ** 2.2); inside = smooth(1.04, .84, hole); Z = v * (top + .02) + (1 - v) * -.06; Y = y + .10 + .55 * v ** 1.5 + .28 * (u / 1.9) ** 2 + .10 * A.rough(u, v * 1.3, .5, 21) + .04 * A.rough(u, v * 1.3, .14, 22) - .10 * np.exp(-((hole - 1.14) / .10) ** 2) + 1.35 * inside ** .7; i = np.arange(u.size).reshape(u.shape); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(A.many('wall', np.stack([x + u, Y, Z], -1).reshape(-1, 3), f, m, smooth=True)); r = np.random.default_rng(41); oak(x + .9, y + 1.25, .40, 15, 77, 0, near=True)
    z = 1.05
    for k, (e, s) in enumerate(((-1.25, .14), (-.55, .10), (.35, .12), (1.15, .15), (1.7, .10))): p = [(x + .9 + (e - .9) * .25, y + 1.0, z + .35), (x + .9 + (e - .9) * .6, y + .55, z + .18), (x + e, y + .16, z - .10), (x + e * 1.12, y - .02, z * .45), (x + e * 1.2 + r.normal(0, .05), y - .10, -.05)]; S.limb('root', p, (s, s * .85, s * .62, s * .45, s * .2), bark(), 130 + k, 110, .008, .2, 6)
    for k in range(16): e = r.uniform(-.8, .9); a = (x + e, y + .15, z * .92 + r.normal(0, .04)); J.liana(a, (a[0] + r.normal(0, .08), a[1] - .03, a[2] - r.uniform(.10, .36)), -.02, r.uniform(.003, .008), 150 + k)


def pond():
    if 'pond' not in PAGE: return
    x, y, a, b = PAGE['pond']; q = Nodes('water'); at = q.place(); q.set(colour=(.010, .018, .016), rough=.02, normal=q.bump(q.noise(at, 5, 3, .5), .06, .01), spec=.5); m = bpy.data.materials['water']; o = box('water', (x, y, -.135), (a * 2.8, b * 2.8, .002), m); del o; r = np.random.default_rng(23); parts = []
    for _ in range(26):  # Lily pads.
        while True:
            u, v = x + r.uniform(-a, a), y + r.uniform(-b, b)
            if float(wet(u, v)) < .80: break
        s = r.uniform(.055, .13); t = r.uniform(0, 6.283); parts.append(sheets([(u - math.cos(t) * s, v - math.sin(t) * s, -.128)], [(math.cos(t), math.sin(t), 0)], [(0, 0, 1)], [s * 2], [s], 'heart', 20, 10, .04, -.05, 0, ((.040, .110, .022), (.055, .125, .025)), 40 + _, .02))
    link(grown('lilies', parts, leaf_stuff('lilyleaf', 9, .15, .22, 1.2))); parts = []
    for _ in range(420):  # Reeds and rushes, along its far bank most of all.
        t = r.uniform(-.35, math.pi + .35); k = r.uniform(.92, 1.12); u, v = x + math.cos(t) * a * k, y + math.sin(t) * b * k
        if v < y + .15 and abs(u - x) < a * .82: continue
        h = r.uniform(.35, .95); line = arch((u, v, float(height(u, v))), (r.normal(), r.normal(), 0), h * r.uniform(.08, .35), h, h * r.uniform(0, .2), 9); parts.append(sheets([line[0]], [line[4] - line[0]], [(r.normal(), r.normal(), .2)], [h * 1.05], [.011], 'needle', 12, 2, r.uniform(.1, .9), .2, 0, ((.050, .095, .022), (.085, .110, .030)), _, .0))
    link(grown('reeds', parts, leaf_stuff('reed', 3, .35, .5, .3)))


def stones():
    r = np.random.default_rng(71); q = Nodes('stone'); at = q.place(); g = q.new('NewGeometry'); s_ = q.new('SeparateXYZ'); q.link(g.outputs['Normal'], s_.inputs[0]); q.set(colour=q.mix(q.maths('MULTIPLY', q.noise(at, 6, 7, .7, (.42, .60)), q.ramp(s_.outputs[2], .1, .8)), q.mix(q.noise(at, 22, 9, .75), (.11, .105, .095), (.27, .255, .23)), (.055, .095, .018)), rough=.88, normal=q.bump(q.noise(at, 34, 11, .8), .8, .010), spec=.3); m = bpy.data.materials['stone']
    def rock(x, y, size, flat_=.6, up=None):
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=5 if size > .06 else 3, radius=1); v = np.array([p.co[:] for p in b.verts]); f = np.array([[p.index for p in t.verts] for t in b.faces]); b.free(); k = 1 + sum(.12 / (i + 1) * np.sin(v @ r.uniform(-2.2 * (i + 1), 2.2 * (i + 1), 3) + r.uniform(0, 6)) for i in range(5)); v = v * k[:, None] * (size, size * r.uniform(.75, 1.0), size * flat_)
        if up is not None: v[:, 2] = np.minimum(v[:, 2], size * flat_ * .55 + .006 * np.sin(v[:, 0] * 30)); v[:, 2] += up - v[:, 2].max()
        link(A.many('rock', v + (x, y, float(height(x, y)) + size * flat_ * .3 if up is None else 0), f, m, smooth=True))
    if 'stone' in PAGE: x, y, w, h = PAGE['stone']; rock(x, y, w, .7, h)
    for _ in range(60):
        a, d = r.uniform(-1.2, 1.2), r.uniform(1.6, 9)
        if abs(a) < .45 and 1.9 < d < 3.8: continue
        x, y = math.sin(a) * d, math.cos(a) * d
        if any(k in PAGE and math.hypot(x - PAGE[k][0], y - PAGE[k][1]) < s for k, s in (('stump', .5), ('home', 1.7), ('den', 1.7))): continue
        rock(x, y, r.uniform(.015, .07) * (1 + 2.2 * (r.random() > .9)))
    if 'pond' in PAGE:
        x, y, a, b = PAGE['pond']
        for _ in range(40): t = r.uniform(0, 6.283); k = r.uniform(.90, 1.06); rock(x + math.cos(t) * a * k, y + math.sin(t) * b * k, r.uniform(.03, .14))


def undergrowth():
    r = np.random.default_rng(PAGE['seed'] + 50); ferns, bushes = [fern(100 + i, .75) for i in range(5)], [bush(130 + i) for i in range(4)]; many_ = 0; a, b = PAGE['gap']
    for kinds, count, lo, hi, far, tall in ((ferns, 300, .55, 1.25, 20, .5), (bushes, 90, .5, 1.3, 26, 1.0)):
        n = tries = 0
        while n < count and tries < 9000:
            tries += 1; az = r.uniform(-75, 75); d = 1.7 + (far - 1.7) * r.uniform() ** 1.35; k = r.uniform(lo, hi); x, y = math.sin(math.radians(az)) * d, math.cos(math.radians(az)) * d; up = math.degrees(math.atan2(float(height(x, y)) + tall * k - EYE, d))
            # The clearing is where everybody sleeps, and in front of the way out nothing is taller than the grass.
            if (abs(az) < 27 and d < 5.0) or (abs(az) < 36 and d < 2.5) or (a - 3 < az < b + 3 and up > -1) or up > 16 or (kinds is bushes and d < 5) or float(wet(x, y)) < 1.05 and 'pond' in PAGE: continue
            if any(k_ in PAGE and math.hypot(x - PAGE[k_][0], y - PAGE[k_][1]) < s for k_, s in (('home', 1.5), ('den', 1.6))): continue
            put(kinds[r.integers(len(kinds))], x, y, k, r.uniform(0, 6.283)); n += 1
        many_ += n
    print('plants', many_); n = 9500; x, y = r.uniform(-8, 8, n), r.uniform(.5, 12, n); keep = (wet(x, y) > 1.0) if 'pond' in PAGE else np.ones(n, bool); x, y = x[keep], y[keep]; n = len(x); q = r.uniform(0, 6.283, n); link(grown('litter', sheets(np.stack([x, y, height(x, y) + .007], 1), np.stack([np.cos(q), np.sin(q), r.normal(.02, .14, n)], 1), np.stack([r.normal(0, .35, n), r.normal(0, .35, n), np.ones(n)], 1), r.uniform(.035, .10, n), .024, 'oval', 5, 2, r.uniform(-.6, .9, n), .25, 0, ((.22, .115, .034), (.14, .070, .026), (.30, .175, .050), (.10, .060, .028)), 9), leaf_stuff('deadleaf', 8, .14, .62, 1.6)))
    # Moss and small grass, in cushions.
    n = 130000; x, y = r.uniform(-6, 6, n), .7 + 8.5 * r.uniform(0, 1, n) ** 1.5; patch = A.rough(x, y, .8, 31) + .5 * A.rough(x, y, .25, 32); keep = (patch > .12) & ((wet(x, y) > 1.0) if 'pond' in PAGE else True); x, y = x[keep], y[keep]; n = len(x); w = np.stack([r.normal(0, .45, n), r.normal(0, .45, n), np.ones(n)], 1); link(grown('cushions', sheets(np.stack([x, y, height(x, y) - .002], 1), w, r.normal(size=(n, 3)), r.uniform(.012, .040, n) * (1 + .5 * (r.random(n) > .9)), .0024, 'needle', 2, 1, .4, .2, 0, ((.055, .105, .016), (.085, .135, .022), (.040, .080, .014)), 33), leaf_stuff('mossleaf', 2, .4, .7, 1)))
    mushrooms({1: ((1.25, 2.25, 1.0, 5),), 2: ((.95, 2.7, 1.1, 6), (-1.25, 2.6, 1.0, 5)), 3: ((1.35, 2.75, 1.1, 6), (-1.5, 2.7, 1.0, 5)), 4: ((1.05, 2.0, 1.2, 6), (-1.35, 2.2, 1.0, 4)), 5: ((1.35, 2.5, 1.1, 6),)}[N_], 5)


def ground():
    n = Nodes('floor'); at = n.place(); m = n.set(colour=n.mix(n.noise(at, 2.4, 8, .7, (.45, .66)), n.mix(n.noise(at, 28, 6, .7), (.034, .023, .014), (.105, .070, .040)), (.038, .058, .015)), rough=.95, normal=n.bump(n.noise(at, 24, 9, .75), .9, .024), spec=.15); r_ = np.concatenate([np.linspace(0, 14, 420), np.geomspace(14.1, 5200, 360)]); a = np.radians(np.linspace(-180, 180, 1081)); R, T = np.meshgrid(r_, a); X, Y = np.sin(T) * R, np.cos(T) * R; i = np.arange(R.size).reshape(R.shape); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); link(A.many('floor', np.stack([X.ravel(), Y.ravel(), height(X, Y).ravel()], 1), f, m, smooth=True))
    if 'pond' not in PAGE: a, b = np.radians(PAGE['gap'][0] + 4), np.radians(PAGE['gap'][1] - 4); c = math.sin((a + b) / 2) * 145, math.cos((a + b) / 2) * 145; q = Nodes('lake'); at = q.place(); q.set(colour=(.02, .03, .04), rough=.06, normal=q.bump(q.noise(at, .6, 4, .5), .15, .2), spec=.5); o = box('lake', (*c, float(height(*c)) + 1.8), (120, 120, .01), bpy.data.materials['lake']); del o


def stand_ins():
    who = {1: (('owl', -.92, 2.62, .50, .22, .58), ('fox', .62, 2.9, 0, .30, .62)), 2: (('rabbit', -.62, 2.75, 0, .2, .55), ('mouse', .05, 2.2, 0, .14, .32), ('hedgehog', .72, 2.6, 0, .24, .38)), 3: (('bear', -.42, 3.6, 0, .6, 1.25), ('raccoon', .72, 2.8, 0, .24, .5), ('squirrel', .22, 2.25, 0, .16, .34)), 4: (('frog', -.72, 2.42, .13, .16, .12), ('snail', .05, 1.92, .11, .08, .08), ('deer', .62, 3.1, 0, .3, .9)), 5: (('owl', -1.12, 3.0, .56, .22, .58), ('bear', -.2, 3.5, 0, .6, 1.1), ('rabbit', .42, 2.5, 0, .2, .5), ('fox', .95, 2.9, 0, .5, .3), ('mouse', -.52, 2.15, 0, .14, .3))}[N_]
    for i, (n, x, y, z, w, h) in enumerate(who): box(n, (x, y, z + h / 2), (w, w * .8, h), painted(f's-{n}', ((.4, .2, .08), (.35, .3, .25), (.25, .15, .1))[i % 3], .7))


def site():
    start(); c = bpy.context.scene.cycles; c.max_bounces = 7; c.transparent_max_bounces = 10; ground(); forest(); wood(); home(); den(); pond(); stones()
    if '--light' not in sys.argv: undergrowth()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around')): stand_ins()
    A.heaven(ARG('sky'), PAGE['strength']); s, h = PAGE['moon']; sunlight(math.radians(s), math.radians(h), PAGE['power'], (.56, .74, 1.0), wide=1.0); d = bpy.data.lights.new('sky-behind-us', 'AREA'); d.shape, d.size, d.size_y, d.energy, d.color = 'RECTANGLE', 5, 3, PAGE.get('fill', 95), (.60, .74, 1); o = link(bpy.data.objects.new('sky-behind-us', d)); o.location = (.4, -2.6, 3.6); o.rotation_euler = (math.radians(50), 0, math.radians(6))


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around')), 'look'); site(); at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=22, bottom=-22, width=width, height=high)
    if what == 'plate': L.all_round(at, width, high, **PLATE)
    if what == 'around': L.all_round((0, 2.6, .7), width, high)
    shoot(out, samples)
