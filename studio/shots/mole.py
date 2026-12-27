"""The mole that looks out of its hill: python3 studio/shots/mole.py <out.glb> [--step=.0013]
Black velvet, a pink nose that is never still, eyes like poppy seeds, and two hands like spades. Nobody has ever seen its feet: they are in the hill. Its nose points to -y."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'mole'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0013))
EYE, BALL = np.array([.0190, -.0640, .1590]), .0044
JOINTS = {'body': (0, .010, .060), 'chest': (0, .000, .105), 'head': (0, -.018, .138), 'jaw': (0, -.056, .1380), 'earL': (.0310, -.028, .1690), 'armL': (.040, -.022, .108), 'handL': (.056, -.052, .104), 'legL': (.026, -.004, .030)} | {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'chest': 'body', 'head': 'chest', 'jaw': 'head', 'earL': 'head', 'armL': 'chest', 'handL': 'armL', 'legL': 'body', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
WIDE, GAP = .0095, .0018
def line_of(ax, y): return .1365 + 7 * ax ** 2 - .10 * (y + .075)


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; parts = {}; parts['body'] = smin(s.ball((0, .010, .052), (.056, .054, .062)), s.ball((0, -.002, .040), (.050, .050, .040)), .02); parts['chest'] = s.ball((0, .004, .108), (.050, .047, .046)); head = smin(s.ball((0, -.016, .1500), (.0390, .0400, .0340)), s.bone((0, -.050, .1470), (0, -.0960, .1450), .0230, .0085), .022); head = smin(head, s.bone((0, -.050, .1300), (0, -.0820, .1350), .0110, .0056), .008); head = smin(head, s.ball((0, -.1015, .1470), (.0072, .0058, .0062)), .003); parts['head'] = head; parts['earL'] = s.ball((.0310, -.028, .1690), (.002, .002, .002)); J = {k: np.array(v) for k, v in JOINTS.items()}; parts['armL'] = s.bone(J['armL'], J['handL'], .0170, .0120)
    n_ = np.array((.30, -.88, .36)); n_ /= np.linalg.norm(n_); u_ = np.array((.55, -.10, .83)); u_ -= n_ * (u_ @ n_); u_ /= np.linalg.norm(u_); w_ = np.cross(u_, n_); c = np.array((.0640, -.0610, .1100)); q = [ax - c[0], y - c[1], z - c[2]]; f, u, w = (sum(a * b for a, b in zip(q, k)) for k in (n_, u_, w_)); palm = smax(np.sqrt((u / 1.0) ** 2 + (w / 1.12) ** 2) - .0155, np.abs(f + .20 * (u ** 2 + w ** 2) / .0155) - .0040, .004)
    for i in range(5): a = (i - 2) * .40; e0 = c + (u_ * math.cos(a) + w_ * math.sin(a)) * .0125; e1 = c + (u_ * math.cos(a) + w_ * math.sin(a)) * .0225 + n_ * .001; palm = smin(palm, s.bone(e0, e1, .0044, .0036), .0025)
    parts['handL'] = palm; parts['legL'] = s.ball((.026, -.004, .020), (.018, .024, .018)); d = smin(parts['body'], parts['chest'], .03); d = smin(d, head, .022); d = smin(d, smin(parts['armL'], palm, .005), .010); d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05), .0015); d = d + .0016 * np.exp(-(((ax - .0036) / .0012) ** 2 + ((z - .1478) / .0014) ** 2)) * (y < -.106)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.060, np.maximum(inside, -(d + .008)), .05), .0008); return d, parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); a, b = noise(v, .02, 1), noise(v, .006, 2); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); velvet, pink = np.array([.044, .038, .040]), np.array([.66, .30, .25]); c = velvet * (1 + .22 * a + .12 * b)[:, None]; body = np.min([parts[k] for k in ('chest', 'body', 'armL')], axis=0); hand = smooth(.004, -.001, parts['handL'] - body); nose = smooth(-.088, -.097, y + .004 * a) * (z > .134); bare = np.clip(hand + nose, 0, 1)[:, None]; c = c * (1 - bare) + pink * (1 + .10 * b)[:, None] * bare; lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = (smooth(.0004, -.0005, q) * (y < -.060))[:, None]; c = c * (1 - deep) + np.array([.30, .08, .08]) * deep; edge = np.exp(-((q - .0006) / .0012) ** 2)[:, None] * (y < -.062)[:, None]; c = c * (1 - edge * .7) + pink * .8 * edge * .7
    hair = .0058 * (1 - bare[:, 0]) * (1 - .55 * smooth(-.050, -.080, y)); hair = np.minimum(hair, .0006 + .40 * np.maximum(eye - BALL * 1.06, 0)) * (1 - deep[:, 0]) * (1 - edge[:, 0]); way = np.stack([x * 5, .3 + 0 * z, -.6 + 0 * z], 1); fore = (smooth(-.030, -.050, y) * (z > .12))[:, None]; way = way * (1 - fore) + np.stack([x * 20, 1.0 + 0 * z, (z - .145) * 16], 1) * fore; return np.clip(c, 0, 1), np.where(nose > .4, .32, .55), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def main():
    b = Body('mole', WORK, JOINTS, UP, shape, skin, (-.092, -.114, -.012), (.092, .068, .190), STEP, 9000, 1024, {'': .005, 'body': .018, 'chest': .014, 'head': .010, 'armL': .007, 'handL': .004, 'legL': .006, 'earL': .003}, (('handL', 'armL', .006),), cage=(.0012, .0032))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.056, -.064, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0008, -.0008, lip); b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .003) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .008) ** 2) * smooth(-.054, -.078, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .001, -fall * .0085], 1)); cheek = np.exp(-(((ax - .013) / .007) ** 2 + ((y + .062) / .010) ** 2 + ((z - .1400) / .006) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0018, cheek * .0012, cheek * .0030], 1)); puff = np.exp(-(((ax - .004) / .006) ** 2 + ((z - .1410) / .005) ** 2)) * smooth(-.084, -.094, y); b.key('sniff', np.stack([zero, zero, puff * .0022], 1))
    q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < .85)[..., None], .002, np.array([.020, .012, .010])); Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.040, .034, .036), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=40, upper=(54, 152), lower=(-56, -150)) for k in 'LR']
    claw = paint(WORK, 'claw', (.74, .62, .50), .35)
    for sx, k in ((1, 'L'), (-1, 'R')):
        m = bmesh.new(); n_ = Vector((.30, -.88, .36)).normalized(); u_ = Vector((.55, -.10, .83)); u_ = (u_ - n_ * u_.dot(n_)).normalized(); w_ = u_.cross(n_); c = Vector((.0640, -.0610, .1100))
        for i in range(5):
            a = (i - 2) * .40; way = u_ * math.cos(a) + w_ * math.sin(a); p = c + way * .0285 + n_ * .0018; way = (way + n_ * .22).normalized(); flip = lambda q: Vector((q.x * sx, q.y, q.z)); bmesh.ops.create_cone(m, cap_ends=True, segments=10, radius1=.0034, radius2=.0008, depth=.0150, matrix=Matrix.Translation(flip(p)) @ flip(way).to_track_quat('Z', 'Y').to_matrix().to_4x4())
        b.add(f'claws{k}', m, claw, f'hand{k}')
    b.save(OUT)


if __name__ == '__main__': main()
