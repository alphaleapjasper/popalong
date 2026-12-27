"""Somebody small who stands on two feet: python3 studio/shots/little.py <out.glb> --who=mouse|meerkat [--step=.0012]
The mouse has large round ears and a long tail. The meerkat is tall and slim, and wears dark rings round its eyes. Both have the bones of the hedgehog (hedgehog.py). Noses point to -y."""
import math
import sys
from pathlib import Path

import bpy  # noqa: F401
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth, srgb  # noqa: E402

ARG = dict(a[2:].split('=') for a in sys.argv[2:] if '=' in a); WHO = ARG['who']; MOUSE = WHO == 'mouse'
OUT = Path(sys.argv[1]); WORK = OUT.parent / WHO; STEP = float(ARG.get('step', .0013))
#: Where its head is, how far its eyes stand out, where its mouth shuts, and its tail.
H = np.array([0, -.018, .1500]) if MOUSE else np.array([0, -.014, .2480])
EYE, BALL = (H + (.0200, -.0290, .0070), .0088) if MOUSE else (H + (.0165, -.0270, .0040), .0066)
if MOUSE:
    JOINTS = {'body': (0, .010, .055), 'chest': (0, .000, .100), 'head': (0, -.012, .130), 'jaw': (0, -.050, .1345), 'earL': (.0250, -.010, .1700), 'armL': (.028, -.026, .106), 'handL': (.040, -.050, .094), 'legL': (.022, -.002, .028), 'tail': (0, .046, .020)}
    TAIL = ((0, .040, .022, .0075), (.012, .078, .0075, .0048), (.040, .112, .0050, .0040), (.076, .124, .010, .0032), (.104, .112, .032, .0025), (.112, .096, .056, .0015)); NOSE = (0, -.0915, .1445); LINE = .1362
else:
    JOINTS = {'body': (0, .012, .070), 'chest': (0, .006, .165), 'head': (0, -.008, .2300), 'jaw': (0, -.044, .2350), 'earL': (.0265, -.008, .2500), 'armL': (.028, -.016, .186), 'handL': (.036, -.044, .140), 'legL': (.022, .000, .036), 'tail': (0, .046, .026)}
    TAIL = ((0, .038, .032, .0110), (.004, .074, .0095, .0080), (.012, .120, .0065, .0062), (.022, .168, .0060, .0048), (.030, .205, .0060, .0030)); NOSE = (0, -.0830, .2410); LINE = .2325
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'chest': 'body', 'head': 'chest', 'jaw': 'head', 'earL': 'head', 'armL': 'chest', 'handL': 'armL', 'legL': 'body', 'tail': 'body', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
WIDE, GAP = (.0092, .0018) if MOUSE else (.0088, .0017)
TIP = NOSE[1]; BACK = TIP + .036
def line_of(ax, y): return LINE + 7 * ax ** 2 - .10 * (y - TIP - .018)


def ear(s):
    if MOUSE: u, f, t, long = s.frame((.0250, -.010, .1700), (.0470, -.006, .2080), (.45, -1, .1)); r = np.sqrt(u ** 2 + ((t - .55) * long) ** 2); return smax(smax(np.abs(f + .008 * np.clip(1 - (r / .023) ** 2, 0, 1) - .004) - .0017, r - .0232, .002), -(t + .06) * long, .002), r / .0232, f
    u, f, t, long = s.frame((.0262, -.006, .2450), (.0320, -.004, .2600), (1, -.35, 0)); r = np.sqrt((u / 1.15) ** 2 + ((t - .4) * long) ** 2); return smax(np.abs(f) - .0022, r - .0088, .002), r / .0088, f


def tail_of(s, x):
    d = 1e9
    for a, b in zip(TAIL, TAIL[1:]):
        a, b = np.array(a), np.array(b); w = b[:3] - a[:3]; t = np.clip(((x - a[0]) * w[0] + (s.y - a[1]) * w[1] + (s.z - a[2]) * w[2]) / (w @ w), 0, 1); d = np.minimum(d, np.sqrt((x - a[0] - t * w[0]) ** 2 + (s.y - a[1] - t * w[1]) ** 2 + (s.z - a[2] - t * w[2]) ** 2) - (a[3] + (b[3] - a[3]) * t))
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; parts = {}; J = {k: np.array(v) for k, v in JOINTS.items()}
    if MOUSE:
        parts['body'] = smin(s.ball((0, .010, .055), (.0430, .0430, .0480)), s.ball((0, -.006, .036), (.0350, .0350, .0300)), .02); parts['chest'] = s.ball((0, .002, .100), (.0350, .0340, .0400)); head = smin(s.ball(H, (.0350, .0370, .0315)), s.bone(H + (0, -.030, -.006), (0, TIP + .009, .1420), .0195, .0072), .018); head = smin(head, s.ball((.0145, H[1] - .032, .1390), (.0120, .0150, .0105)), .010); head = smin(head, s.bone((0, H[1] - .030, .1270), (0, TIP + .017, .1325), .0085, .0044), .007); head = smin(head, s.ball(NOSE, (.0054, .0046, .0046)), .003)
    else:
        parts['body'] = smin(s.ball((0, .014, .070), (.0390, .0400, .0560)), s.bone((0, .012, .100), (0, .008, .150), .0350, .0300), .03); parts['chest'] = smin(s.ball((0, .004, .170), (.0320, .0290, .0380)), s.bone((0, .002, .190), (0, -.006, .228), .0230, .0200), .02); head = smin(s.ball(H, (.0280, .0310, .0255)), s.bone(H + (0, -.026, -.006), (0, TIP + .007, .2385), .0155, .0060), .016); head = smin(head, s.bone((0, H[1] - .026, .2290), (0, TIP + .016, .2300), .0080, .0042), .006); head = smin(head, s.ball(NOSE, (.0050, .0042, .0042)), .003)
    head = smin(head, s.ball(EYE + (-.002, .003, 0), BALL * 1.22), .006); parts['head'] = head; e, _, _ = ear(s); parts['earL'] = e; arm, hand_ = J['armL'], J['handL']; thick = (.0098, .0062) if MOUSE else (.0100, .0062); parts['armL'] = s.bone(arm, hand_, *thick); d_ = (hand_ - arm) / np.linalg.norm(hand_ - arm); c = hand_ + d_ * .006; hand = s.ball(c, (.0064, .0068, .0056)); across = np.cross(d_, (0, 0, 1)); across /= np.linalg.norm(across)
    for i in range(4): a = c + across * (i - 1.5) * .0030 + d_ * .003; hand = smin(hand, s.bone(a, a + d_ * .0095 + across * (i - 1.5) * .0014 + (0, 0, -.0025), .0020, .0014), .0016)
    parts['handL'] = hand; w = 1.0 if MOUSE else .92; foot = s.bone((.022 * w, .006, .0072), (.026 * w, -.034, .0056), .0086, .0066)
    for i in (-1.5, -.5, .5, 1.5): foot = smin(foot, s.bone((.0260 * w + i * .0036, -.034, .0050), (.0266 * w + i * .0052, -.048 + abs(i) * .0020, .0034), .0028, .0021), .002)
    parts['legL'] = smin(s.ball((.021, .002, .028) if MOUSE else (.021, .004, .038), (.018, .024, .024) if MOUSE else (.0185, .0250, .0320)), foot, .010); parts['tail'] = tail_of(s, s.x)
    d = smin(parts['body'], parts['chest'], .03); d = smin(d, head, .016 if MOUSE else .012); d = smin(d, e, .003); d = smin(d, smin(parts['armL'], hand, .004), .007); d = smin(d, parts['legL'], .010); d = smin(d, parts['tail'], .010); d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05), .0015); d = d + .0010 * np.exp(-(((ax - .0024) / .0009) ** 2 + ((z - NOSE[2] + .0004) / .0009) ** 2)) * (y < TIP + .001)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); return smax(d, -np.where(y < BACK, np.maximum(inside, -(d + .008)), .05), .0008), parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); a, b = noise(v, .02, 1), noise(v, .006, 2); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); e, r_, f = ear(s); on = smooth(.0016, 0, e - parts['head']) * smooth(.004, .001, e); tail = smooth(.003, 0, parts['tail'] - parts['body']) * smooth(.052, .062, y)
    fur, pale = (np.array([.245, .155, .092]), np.array([.68, .58, .46])) if MOUSE else (np.array([.330, .215, .125]), np.array([.62, .50, .37])); pink = np.array([.62, .31, .24]) if MOUSE else np.array([.16, .10, .07]); c = fur * (1 + .16 * a + .14 * b)[:, None]; low = smooth(.25, .75, -n[:, 1] + .12 * a) * (z < H[2] - .018) * (z > .012) * (ax < .034) * smooth(-.0005, .003, np.minimum(parts['armL'], parts['handL']) - np.minimum(parts['chest'], parts['body']) + .004); chin = smooth(LINE + .006, LINE - .002, z + .002 * a) * smooth(H[1] - .012, H[1] - .026, y) * (z > H[2] - .035); white = np.clip(np.maximum(low, chin), 0, 1)[:, None]; c = c * (1 - white) + pale * (1 + .08 * a)[:, None] * white
    if not MOUSE:  # Bands on its back, and what looks like a pair of glasses.
        bands = (.5 + .5 * np.sin(z * 480 + 1.2 * a)) * smooth(.2, .7, n[:, 1]) * (z > .05) * (z < .19) * .45; c = c * (1 - bands[:, None]) + np.array([.095, .052, .030]) * bands[:, None]; face = smooth(-.024, -.036, y) * (z > .22); c = c * (1 - face[:, None] * .5) + pale * face[:, None] * .5; dark = np.exp(-(np.maximum(np.sqrt(((ax - EYE[0]) / 1.05) ** 2 + ((y - EYE[1]) / 1.2) ** 2 + ((z - EYE[2] + .0010) / .95) ** 2) - BALL * 1.30, 0) / .0042) ** 2); c = c * (1 - dark[:, None] * .95) + np.array([.040, .024, .016]) * dark[:, None] * .95; snout = smooth(TIP + .020, TIP + .004, y) * (z > LINE); c = c * (1 - snout[:, None] * .75) + np.array([.11, .062, .040]) * snout[:, None] * .75; end = smooth(.160, .185, y); c = c * (1 - end[:, None]) + np.array([.040, .024, .016]) * end[:, None]
    bare = np.clip(np.maximum.reduce([smooth(.003, -.001, np.minimum(parts['handL'], parts['legL'] + .012 * smooth(.010, .018, z)) - np.minimum(parts['chest'], parts['body'])), tail * MOUSE, on * (smooth(.15, .6, -n[:, 1]) * smooth(1.0, .82, r_) if MOUSE else 0)]), 0, 1); tint = np.where((bare * (1 - on) > .4)[:, None] & (not MOUSE), np.array([.27, .165, .100]), np.array([.62, .31, .24])); c = c * (1 - bare[:, None]) + tint * (1 + .08 * b)[:, None] * bare[:, None]
    if not MOUSE: c = c * (1 - on[:, None] * .9) + np.array([.035, .022, .016]) * on[:, None] * .9
    nose = np.exp(-((ax / .0056) ** 4 + ((z - NOSE[2]) / .0050) ** 4)) * smooth(TIP + .0022, TIP - .0010, y); c = c * (1 - nose[:, None]) + (np.array([.60, .22, .19]) if MOUSE else np.array([.022, .017, .015])) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0011) ** 2); c = c * (1 - lid[:, None] * .9) + np.array([.022, .015, .012]) * lid[:, None] * .9; lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0004, -.0005, q) * (y < BACK); c = c * (1 - deep[:, None]) + np.array([.24, .055, .055]) * deep[:, None]; edge = np.exp(-((q - .0004) / .0008) ** 2) * (y < BACK - .004); c = c * (1 - edge[:, None] * .7) + np.array([.12, .055, .045]) * edge[:, None] * .7
    hair = (.0062 if MOUSE else .0068) * (1 - bare * .93) * (1 - .66 * smooth(H[1] - .026, TIP + .012, y) * (z > H[2] - .03)); hair = hair * (1 - on) + .0012 * on; hair = np.minimum(hair, .0007 + .32 * np.maximum(eye - BALL * 1.06, 0)) * (1 - nose) * (1 - deep) * (1 - lid); way = np.stack([x * 7, .3 + 0 * z, -1.0 + 0 * z], 1); fore = (smooth(H[1] - .012, H[1] - .030, y) * (z > H[2] - .03))[:, None]; way = way * (1 - fore) + np.stack([x * 20, 1.0 + 0 * z, (z - H[2]) * 16], 1) * fore; way = way * (1 - tail[:, None]) + np.array([.2, 1, 0]) * tail[:, None]
    return np.clip(c, 0, 1), np.where(nose > .4, .25, np.where(bare > .5, .48, .62)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def main():
    low, high = ((-.075, -.100, -.003), (.120, .134, .240)) if MOUSE else ((-.062, -.092, -.003), (.062, .214, .285)); b = Body(WHO, WORK, JOINTS, UP, shape, skin, low, high, STEP, 9500, 1024, {'': .005, 'body': .016, 'chest': .013, 'head': .008, 'armL': .006, 'handL': .004, 'legL': .006, 'earL': .003, 'tail': .008}, (('handL', 'armL', .006),), cage=(.0012, .0032))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(BACK + .002, BACK - .006, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0008, -.0008, lip); mouth = (y < BACK + .02) & (z > H[2] - .035)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .003) ** 2)) * front * mouth], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .008) ** 2) * smooth(BACK + .004, BACK - .018, y) * (ax < WIDE * 1.3) * mouth; b.key('open', np.stack([zero, fall * .001, -fall * .0080], 1)); cheek = np.exp(-(((ax - .012) / .006) ** 2 + ((y - BACK) / .009) ** 2 + ((z - LINE - .003) / .0055) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0018, cheek * .0012, cheek * .0030], 1)); puff = np.exp(-(((ax - .004) / .006) ** 2 + ((z - NOSE[2] + .003) / .005) ** 2)) * smooth(TIP + .014, TIP + .005, y); b.key('sniff', np.stack([zero, zero - puff * .0004, puff * .0013], 1))
    q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < (.80 if MOUSE else .62))[..., None], .002, np.array([.035, .017, .009]) if MOUSE else np.array([.100, .046, .014])); Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.10, .062, .038) if MOUSE else (.035, .022, .015), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=42 if MOUSE else 32, upper=(54, 152), lower=(-56, -150)) for k in 'LR']
    m = bmesh.new()
    for sx in (1, -1): bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((sx * .00125, TIP + .0085, LINE + .0014)) @ Matrix.Diagonal((.0022, .0010, .0040, 1)))
    b.add('teeth', m, paint(WORK, 'teeth', (.86, .80, .68), .25), 'head'); g = np.random.default_rng(4); m = bmesh.new()
    for sx in (1, -1):
        for i in range(10):
            row, k = i % 3, i // 3; p = Vector((sx * (.0062 + .0010 * k), TIP + .0095 + .0030 * k, NOSE[2] - .0010 - .0022 * row)); d = Vector((sx, -.10 + .16 * k + g.normal() * .08, .16 - .22 * row + g.normal() * .08)).normalized(); long = g.uniform(.028, .042) * (1 if MOUSE else .7); prev = None
            for t in np.linspace(0, 1, 6): c = p + d * long * t + Vector((0, .008 * t * t, -.008 * t * t)); w = .00022 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.06, .05, .045), .4), 'head'); b.save(OUT)


if __name__ == '__main__': main()
