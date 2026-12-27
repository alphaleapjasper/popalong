"""The hedgehog that cheers: python3 studio/shots/hedgehog.py <out.glb> [--step=.0012]
It stands on its hind legs, with its hands up. Four thousand spines, each brown, cream and brown again. Its nose points to -y."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth, srgb  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'hedgehog'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0013))
EYE, BALL = np.array([.0215, -.0640, .1560]), .0072
JOINTS = {'body': (0, .010, .060), 'chest': (0, .000, .105), 'head': (0, -.018, .138), 'jaw': (0, -.056, .1380), 'earL': (.0310, -.028, .1690), 'armL': (.036, -.030, .112), 'handL': (.052, -.052, .100), 'legL': (.026, -.004, .030)} | {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'chest': 'body', 'head': 'chest', 'jaw': 'head', 'earL': 'head', 'armL': 'chest', 'handL': 'armL', 'legL': 'body', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
WIDE, GAP = .0095, .0018
def line_of(ax, y): return .1365 + 7 * ax ** 2 - .10 * (y + .075)


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; parts = {}; parts['body'] = smin(s.ball((0, .010, .062), (.052, .050, .052)), s.ball((0, -.010, .040), (.040, .040, .034)), .02); parts['chest'] = s.ball((0, .006, .110), (.045, .044, .046)); head = smin(s.ball((0, -.018, .1530), (.0370, .0390, .0330)), s.bone((0, -.050, .1460), (0, -.0900, .1420), .0205, .0075), .018); head = smin(head, s.ball((.017, -.050, .1400), (.0130, .0170, .0110)), .010); head = smin(head, s.bone((0, -.050, .1300), (0, -.0790, .1335), .0095, .0050), .007); head = smin(head, s.ball((0, -.0985, .1445), (.0066, .0060, .0058)), .003); head = smin(head, s.ball(EYE + (-.002, .003, 0), BALL * 1.24), .006); parts['head'] = head
    u, f, t, long = s.frame((.0290, -.026, .1640), (.0400, -.026, .1830), (.5, -1, .1)); ear = smax(smax(np.abs(f + .004 * np.clip(1 - (u / .012) ** 2, 0, 1) - .002) - .0017, np.sqrt(u ** 2 + ((t - .45) * long) ** 2) - .0118, .002), -(t + .1) * long, .002); parts['earL'] = ear
    J = {k: np.array(v) for k, v in JOINTS.items()}; parts['armL'] = s.bone(J['armL'], J['handL'], .0125, .0082); hand = s.ball((.0545, -.0560, .0975), (.0080, .0085, .0060))
    for i in range(4): hand = smin(hand, s.bone((.0545 + (i - 1.5) * .0035, -.0610, .0970), (.0550 + (i - 1.5) * .0056, -.0720, .0935), .0025, .0018), .002)
    parts['handL'] = hand; foot = s.bone((.026, .004, .0085), (.030, -.036, .0065), .0100, .0078)
    for i in (-1.5, -.5, .5, 1.5): foot = smin(foot, s.bone((.0300 + i * .0042, -.036, .0058), (.0308 + i * .0062, -.052 + abs(i) * .0022, .0040), .0032, .0024), .002)
    parts['legL'] = smin(s.ball((.024, .000, .028), (.020, .026, .024)), foot, .010)
    d = smin(parts['body'], parts['chest'], .03); d = smin(d, head, .018); d = smin(d, ear, .003); d = smin(d, smin(parts['armL'], hand, .004), .008); d = smin(d, parts['legL'], .010); d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05), .0015); d = d + .0012 * np.exp(-(((ax - .0030) / .0010) ** 2 + ((z - .1440) / .0010) ** 2)) * (y < -.100)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.058, np.maximum(inside, -(d + .008)), .05), .0008); return d, parts


def cloak(x, y, z):
    """1 where spines grow: its back, its sides, and the top of its head down to its brow."""
    ax = np.abs(x); line = np.where(z > .125, -.030 + .55 * (z - .160) * -1 + .55 * np.clip(ax - .012, 0, 1), -.020 + .5 * np.clip(.045 - ax, -.02, .05)); return smooth(-.004, .004, y - line) * smooth(.020, .030, z)


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); a, b = noise(v, .02, 1), noise(v, .006, 2); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); fur, pale, dark = np.array([.34, .215, .115]), np.array([.66, .52, .36]), np.array([.085, .052, .034]); c = pale * (1 + .10 * a + .08 * b)[:, None]; mask = np.clip(np.exp(-((eye - BALL) / .010) ** 2) * .8 + smooth(-.070, -.092, y) * .7, 0, 1)[:, None]; c = c * (1 - mask) + fur * .6 * mask; under = cloak(x, y, z)[:, None]; c = c * (1 - under) + dark * under; bare = np.clip(smooth(.003, -.001, np.minimum(parts['handL'], parts['legL'] + .012 * smooth(.012, .022, z)) - np.minimum(parts['chest'], parts['body'])) + smooth(.002, 0, parts['earL'] - parts['head']) * (z > .165), 0, 1)[:, None]; c = c * (1 - bare) + np.array([.42, .245, .170]) * bare; nose = (np.exp(-((ax / .0070) ** 4 + ((z - .1450) / .0062) ** 4)) * smooth(-.0920, -.0955, y))[:, None]; c = c * (1 - nose) + .012 * nose; lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0012) ** 2)[:, None]; c = c * (1 - lid * .9) + .015 * lid * .9; lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = (smooth(.0004, -.0005, q) * (y < -.058))[:, None]; c = c * (1 - deep) + np.array([.24, .06, .06]) * deep
    hair = .0075 * (1 - under[:, 0]) * (1 - bare[:, 0] * .92) * (1 - .72 * smooth(-.050, -.078, y)); hair = np.minimum(hair, .0008 + .32 * np.maximum(eye - BALL * 1.06, 0)) * (1 - nose[:, 0]) * (1 - deep[:, 0]) * (1 - lid[:, 0]); way = np.stack([x * 7, .3 + 0 * z, -1.0 + 0 * z], 1); fore = (smooth(-.030, -.050, y) * (z > .12))[:, None]; way = way * (1 - fore) + np.stack([x * 20, 1.0 + 0 * z, (z - .145) * 16], 1) * fore; return np.clip(c, 0, 1), np.where(nose[:, 0] > .4, .25, .62), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def main():
    b = Body('hedgehog', WORK, JOINTS, UP, shape, skin, (-.078, -.108, -.003), (.078, .072, .205), STEP, 9000, 1024, {'': .005, 'body': .018, 'chest': .014, 'head': .010, 'armL': .007, 'handL': .004, 'legL': .006, 'earL': .003}, (('handL', 'armL', .006),), cage=(.0012, .0032))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.056, -.064, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0008, -.0008, lip); b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .003) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .008) ** 2) * smooth(-.054, -.078, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .001, -fall * .0085], 1)); cheek = np.exp(-(((ax - .013) / .007) ** 2 + ((y + .062) / .010) ** 2 + ((z - .1400) / .006) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0018, cheek * .0012, cheek * .0030], 1)); puff = np.exp(-(((ax - .004) / .006) ** 2 + ((z - .1410) / .005) ** 2)) * smooth(-.084, -.094, y); b.key('sniff', np.stack([zero, zero, puff * .0022], 1))
    q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < .72)[..., None], .002, np.array([.045, .022, .010])); Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.10, .06, .035), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=40, upper=(54, 152), lower=(-56, -150)) for k in 'LR']
    # The spines. A picture of one: brown at its root, cream, brown, and cream at its very end.
    h = 64; t = np.arange(h) / (h - 1); c = np.interp(t, (0, .25, .40, .62, .74, .92, 1), (0, 0, 1, 1, .05, .05, .8)); c = np.array([.075, .045, .028]) * (1 - c[:, None]) + np.array([.62, .47, .29]) * c[:, None]; Image.fromarray(np.repeat((srgb(c[::-1]) * 255 + .5).astype(np.uint8)[:, None], 4, 1)).save(WORK / 'spine.png'); spine = paint(WORK, 'spine', rough=.45, colour='spine.png'); r = np.random.default_rng(12); from scipy.spatial import cKDTree
    v = b.w; m0 = b.high if hasattr(b, 'high') else None; tri = r.integers(0, len(v), 60000); at = v[tri] + r.normal(0, .0012, (60000, 3)); e = .0015; g = np.stack([(shape((at + np.eye(3)[k] * e).T)[0] - shape((at - np.eye(3)[k] * e).T)[0]) for k in range(3)], 1); g /= np.linalg.norm(g, axis=1)[:, None]; at = at - g * shape(at.T)[0][:, None]; keep = (cloak(*at.T) > r.uniform(.35, .75, len(at))) & (shape(at.T)[1]['earL'] > .003) & (shape(at.T)[1]['legL'] > .001); at, g = at[keep], g[keep]; order = r.permutation(len(at)); tree = cKDTree(at); used = np.zeros(len(at), bool); chosen = []
    for i in order:
        if used[i]: continue
        chosen.append(i); used[tree.query_ball_point(at[i], .00255)] = True
    at, g = at[chosen], g[chosen]; print('spines', len(at)); meshes = {'head': bmesh.new(), 'chest': bmesh.new(), 'body': bmesh.new()}; layers = {k: m.loops.layers.uv.new('UVMap') for k, m in meshes.items()}
    for p, d in zip(at, g):
        where = 'head' if p[2] > .132 else 'chest' if p[2] > .088 else 'body'; m, uv = meshes[where], layers[where]; way = Vector(d) * .80 + Vector((0, .62, .10 if p[2] > .12 else -.45)) + Vector(r.normal(0, .20, 3)); way.normalize(); long = r.uniform(.0195, .0270) * (.55 + .45 * min(1, (p[1] + .045) / .035)); side = way.orthogonal().normalized(); other = way.cross(side); base = Vector(p) - way * .001; rings = []
        for t, w in ((0, .00052), (.55, .00066), (1.0, .00008)): c_ = base + way * long * t + Vector((0, 0, -.0022 * t * t)); rings.append([m.verts.new(c_ + side * math.cos(a) * w + other * math.sin(a) * w) for a in (0, 2.09, 4.19)])
        for k, (a, q_) in enumerate(zip(rings, rings[1:])):
            for j in range(3):
                f = m.faces.new((a[j], a[(j + 1) % 3], q_[(j + 1) % 3], q_[j]))
                for l, tt in zip(f.loops, ((0, .55, 1)[k],) * 2 + ((0, .55, 1)[k + 1],) * 2): l[uv].uv = (.5, tt * .98 + .01)
    [b.add(f'spines-{k}', m, spine, k) for k, m in meshes.items()]; b.save(OUT)


if __name__ == '__main__': main()
