"""Somebody small who stands on two feet: python3 studio/shots/little.py <out.glb> --who=mouse|meerkat|rabbit|raccoon|bear|owl [--step=.0012]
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
#: Those who are made of numbers: head (where, how large), its muzzle (tip, thick at both ends), body, chest, arms, ears (two places, how wide, how long, how they lie), eyes, tail, colours.
PEOPLE = {
    'rabbit': dict(H=(0, -.016, .1580), head=(.0325, .0375, .0325), nose=(0, -.0850, .1500), muzzle=(.0205, .0112), line=.1428, body=(.0440, .0440, .0500), chest=(.0350, .0340, .0400), high=.100, arm=(.0100, .0070), ear=((.0130, -.002, .1840), (.0240, .010, .2820), .0135, 'long'), eye=(.0245, -.0200, .0085), ball=.0088, turn=52, tail=((0, .054, .036, .0150), (0, .060, .040, .0165)), foot=1.35, fur=(.285, .200, .132), pale=(.64, .56, .47), hair=.0072, size=1),
    'raccoon': dict(H=(0, -.016, .1740), head=(.0395, .0370, .0320), nose=(0, -.0920, .1640), muzzle=(.0195, .0092), line=.1555, body=(.0500, .0500, .0580), chest=(.0400, .0380, .0460), high=.120, arm=(.0108, .0068), ear=((.0265, -.006, .1950), (.0370, -.004, .2280), .0135, 'long'), eye=(.0190, -.0290, .0050), ball=.0072, turn=36, tail=((0, .046, .030, .0130), (.020, .092, .0180, .0165), (.052, .136, .0190, .0170), (.088, .160, .032, .0140), (.104, .164, .046, .0060)), foot=1, fur=(.205, .165, .130), pale=(.52, .45, .36), hair=.0092, size=1),
    'bear': dict(H=(0, -.012, .1720), head=(.0405, .0395, .0370), nose=(0, -.0860, .1625), muzzle=(.0215, .0128), line=.1552, body=(.0560, .0540, .0620), chest=(.0465, .0430, .0500), high=.118, arm=(.0165, .0125), ear=((.0285, -.004, .1960), (.0350, -.002, .2180), .0130, 'round'), eye=(.0195, -.0360, .0115), ball=.0056, turn=30, tail=((0, .056, .036, .0100), (0, .064, .038, .0100)), foot=1.05, fur=(.098, .048, .022), pale=(.215, .122, .062), hair=.0105, size=1),
    # Its nose is the tip of its beak, which is made of horn and put on afterwards, and its arms are wings.
    'owl': dict(H=(0, -.010, .1780), head=(.0480, .0405, .0390), nose=(0, -.0600, .1660), muzzle=(.0200, .0090), line=.1560, body=(.0480, .0450, .0600), chest=(.0450, .0410, .0520), high=.118, arm=(.0100, .0070), ear=((.0270, -.010, .2020), (.0440, -.004, .2400), .0085, 'long'), eye=(.0195, -.0310, .0030), ball=.0128, turn=16, tail=((0, .040, .030, .0130), (0, .058, .010, .0105)), foot=.8, fur=(.185, .108, .056), pale=(.60, .47, .32), hair=.0065, size=1),
}
D, OWL = PEOPLE.get(WHO), WHO == 'owl'
OUT = Path(sys.argv[1]); WORK = OUT.parent / WHO; STEP = float(ARG.get('step', .0013))
#: Where its head is, how far its eyes stand out, where its mouth shuts, and its tail.
H = np.array(D['H']) if D else np.array([0, -.018, .1500]) if MOUSE else np.array([0, -.014, .2480])
EYE, BALL = (H + D['eye'], D['ball']) if D else (H + (.0200, -.0290, .0070), .0088) if MOUSE else (H + (.0165, -.0270, .0040), .0066)
if D:
    a_ = D['high']; JOINTS = {'body': (0, .010, .058), 'chest': (0, .002, a_), 'head': (0, -.010, H[2] - .021), 'jaw': (0, H[1] - .032, D['line'] - .001), 'earL': D['ear'][0], 'armL': (D['chest'][0] - .006, -.024, a_ + .008), 'handL': (D['chest'][0] + .012, -.058, a_ - .006), 'legL': (.024, -.002, .030), 'tail': D['tail'][0][:3]}; TAIL, NOSE, LINE = D['tail'], D['nose'], D['line']
elif MOUSE:
    JOINTS = {'body': (0, .010, .055), 'chest': (0, .000, .100), 'head': (0, -.012, .130), 'jaw': (0, -.050, .1345), 'earL': (.0250, -.010, .1700), 'armL': (.028, -.026, .106), 'handL': (.040, -.050, .094), 'legL': (.022, -.002, .028), 'tail': (0, .046, .020)}
    TAIL = ((0, .040, .022, .0075), (.012, .078, .0075, .0048), (.040, .112, .0050, .0040), (.076, .124, .010, .0032), (.104, .112, .032, .0025), (.112, .096, .056, .0015)); NOSE = (0, -.0915, .1445); LINE = .1362
else:
    JOINTS = {'body': (0, .012, .070), 'chest': (0, .006, .165), 'head': (0, -.008, .2300), 'jaw': (0, -.044, .2350), 'earL': (.0265, -.008, .2500), 'armL': (.028, -.016, .186), 'handL': (.036, -.044, .140), 'legL': (.022, .000, .036), 'tail': (0, .046, .026)}
    TAIL = ((0, .038, .032, .0110), (.004, .074, .0095, .0080), (.012, .120, .0065, .0062), (.022, .168, .0060, .0048), (.030, .205, .0060, .0030)); NOSE = (0, -.0830, .2410); LINE = .2325
if OWL: JOINTS |= {'armL': (.040, .000, .142), 'handL': (.054, .010, .098)}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'chest': 'body', 'head': 'chest', 'jaw': 'head', 'earL': 'head', 'armL': 'chest', 'handL': 'armL', 'legL': 'body', 'tail': 'body', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
WIDE, GAP = (.0092, .0018) if MOUSE else (.0088, .0017)
TIP = NOSE[1]; BACK = TIP + .036
def line_of(ax, y): return LINE + 7 * ax ** 2 - .10 * (y - TIP - .018)


def ear(s):
    if D:
        a, b, wide, kind = D['ear']; u, f, t, long = s.frame(a, b, (.55, -1, .1))
        if kind == 'round': r = np.sqrt(u ** 2 + ((t - .42) * long) ** 2); return smax(smax(np.abs(f + .006 * np.clip(1 - (r / wide) ** 2, 0, 1) - .003) - .0030, r - wide, .002), -(t + .10) * long, .002), r / wide, f
        w = wide * np.sqrt(np.clip(1 - ((np.clip(t, -.2, 1.05) - .48) / .57) ** 2, .02, 1)); return smax(smax(np.abs(f + .007 * np.clip(1 - (u / wide) ** 2, 0, 1) - .0035) - .0022, np.abs(u) - w, .002), np.maximum(-(t + .10), t - 1.03) * long, .002), np.maximum(np.abs(u) / np.maximum(w, 1e-4), np.clip((t - .82) / .2, 0, 1)), f
    if MOUSE: u, f, t, long = s.frame((.0250, -.010, .1700), (.0470, -.006, .2080), (.45, -1, .1)); r = np.sqrt(u ** 2 + ((t - .55) * long) ** 2); return smax(smax(np.abs(f + .008 * np.clip(1 - (r / .023) ** 2, 0, 1) - .004) - .0017, r - .0232, .002), -(t + .06) * long, .002), r / .0232, f
    u, f, t, long = s.frame((.0262, -.006, .2450), (.0320, -.004, .2600), (1, -.35, 0)); r = np.sqrt((u / 1.15) ** 2 + ((t - .4) * long) ** 2); return smax(np.abs(f) - .0022, r - .0088, .002), r / .0088, f


def tail_of(s, x):
    d = 1e9
    for a, b in zip(TAIL, TAIL[1:]):
        a, b = np.array(a), np.array(b); w = b[:3] - a[:3]; t = np.clip(((x - a[0]) * w[0] + (s.y - a[1]) * w[1] + (s.z - a[2]) * w[2]) / (w @ w), 0, 1); d = np.minimum(d, np.sqrt((x - a[0] - t * w[0]) ** 2 + (s.y - a[1] - t * w[1]) ** 2 + (s.z - a[2] - t * w[2]) ** 2) - (a[3] + (b[3] - a[3]) * t))
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; parts = {}; J = {k: np.array(v) for k, v in JOINTS.items()}
    if D:
        b, c, k, m_ = D['body'], D['chest'], D['head'], D['muzzle']; parts['body'] = smin(s.ball((0, .010, .010 + b[2]), b), s.ball((0, -.004, .038), (b[0] * .82, b[1] * .82, .034)), .02); parts['chest'] = s.ball((0, .003, D['high']), c); tip = np.array(NOSE); head = smin(s.ball(H, k), s.bone(H + (0, -k[1] * .75, -.006), tip + (0, m_[1] + .002, -.0025), *m_), .018); head = smin(head, s.ball((k[0] * .45, H[1] - k[1] * .72, H[2] - .012), (.0135, .0165, .0120)), .012); head = smin(head, s.bone((0, H[1] - k[1] * .75, LINE - .0085), (0, tip[1] + m_[1] + .008, LINE - .0062), .0112, .0078), .008); head = smin(head, s.ball(NOSE, (.0062, .0050, .0052) if WHO != 'bear' else (.0085, .0058, .0062)), .003)
    elif MOUSE:
        parts['body'] = smin(s.ball((0, .010, .055), (.0430, .0430, .0480)), s.ball((0, -.006, .036), (.0350, .0350, .0300)), .02); parts['chest'] = s.ball((0, .002, .100), (.0350, .0340, .0400)); head = smin(s.ball(H, (.0350, .0370, .0315)), s.bone(H + (0, -.030, -.006), (0, TIP + .009, .1420), .0195, .0072), .018); head = smin(head, s.ball((.0145, H[1] - .032, .1390), (.0120, .0150, .0105)), .010); head = smin(head, s.bone((0, H[1] - .030, .1270), (0, TIP + .017, .1325), .0085, .0044), .007); head = smin(head, s.ball(NOSE, (.0054, .0046, .0046)), .003)
    else:
        parts['body'] = smin(s.ball((0, .014, .070), (.0390, .0400, .0560)), s.bone((0, .012, .100), (0, .008, .150), .0350, .0300), .03); parts['chest'] = smin(s.ball((0, .004, .170), (.0320, .0290, .0380)), s.bone((0, .002, .190), (0, -.006, .228), .0230, .0200), .02); head = smin(s.ball(H, (.0280, .0310, .0255)), s.bone(H + (0, -.026, -.006), (0, TIP + .007, .2385), .0155, .0060), .016); head = smin(head, s.bone((0, H[1] - .026, .2290), (0, TIP + .016, .2300), .0080, .0042), .006); head = smin(head, s.ball(NOSE, (.0050, .0042, .0042)), .003)
    head = smin(head, s.ball(EYE + (-.002, .003, 0), BALL * 1.22), .006); parts['head'] = head; e, _, _ = ear(s); parts['earL'] = e; arm, hand_ = J['armL'], J['handL']; thick = D['arm'] if D else (.0098, .0062) if MOUSE else (.0100, .0062); big = thick[1] / .0062; parts['armL'] = s.bone(arm, hand_, *thick); d_ = (hand_ - arm) / np.linalg.norm(hand_ - arm); c = hand_ + d_ * .006; hand = s.ball(c, (.0064 * big, .0068 * big, .0056 * big)); across = np.cross(d_, (0, 0, 1)); across /= np.linalg.norm(across)
    for i in range(4): a = c + across * (i - 1.5) * .0030 * big + d_ * .003 * big; hand = smin(hand, s.bone(a, a + d_ * (.0095 if big < 1.5 else .0085 * big * .7) + across * (i - 1.5) * .0014 * big + (0, 0, -.0025), .0020 * big, .0014 * big), .0016 * big)
    if OWL:
        root, tip_ = np.array((.036, -.002, .152)), np.array((.050, .024, .046)); u, f, t, long = s.frame(root, tip_, (1, -.12, .3)); q_ = np.clip(t, 0, 1); wide = .0290 * np.sqrt(np.clip(1 - ((q_ - .34) / .70) ** 2, .01, 1)); w_ = smax(smax(np.abs(f + .010 * (u / .03) ** 2 - .006) - .0062 * (1 - .45 * q_), np.abs(u) - wide, .005), np.maximum(-t - .10, t - 1.0) * long, .006); parts['armL'] = np.maximum(w_, (t - .48) * .1); hand = np.maximum(w_, (.48 - t) * .1)
    parts['handL'] = hand; w = 1.0 if MOUSE or D else .92; far = D['foot'] if D else 1; k_ = max(1, big * .8); foot = s.bone((.022 * w, .006, .0072 * k_), (.026 * w, -.034 * far, .0056 * k_), .0086 * k_, .0066 * k_)
    for i in (-1.5, -.5, .5, 1.5): foot = smin(foot, s.bone((.0260 * w + i * .0036 * k_, -.034 * far, .0050 * k_), (.0266 * w + i * .0052 * k_, -.034 * far - .014 * k_ + abs(i) * .0020, .0034 * k_), .0028 * k_, .0021 * k_), .002)
    parts['legL'] = smin(s.ball((.021, .002, .028) if MOUSE or D else (.021, .004, .038), (.018 * k_, .024 * k_, .024 * k_) if MOUSE or D else (.0185, .0250, .0320)), foot, .010); parts['tail'] = tail_of(s, s.x)
    d = smin(parts['body'], parts['chest'], .03); d = smin(d, head, .016 if MOUSE or D else .012); d = smin(d, e, .003); d = smin(d, smin(parts['armL'], hand, .004), .007); d = smin(d, parts['legL'], .010); d = smin(d, parts['tail'], .010); d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05), .0015); d = d + .0010 * np.exp(-(((ax - .0024) / .0009) ** 2 + ((z - NOSE[2] + .0004) / .0009) ** 2)) * (y < TIP + .001)
    if OWL:  # Two dishes round its eyes, that catch every sound.
        dish = np.sqrt((ax - EYE[0]) ** 2 + (z - EYE[2] + .002) ** 2); return d + .0045 * np.exp(-((dish - .0165) / .0055) ** 2) * (y < H[1]) - .0030 * np.exp(-((dish - .0262) / .0036) ** 2) * (y < H[1] - .008), parts
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); return smax(d, -np.where(y < BACK, np.maximum(inside, -(d + .008)), .05), .0008), parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); a, b = noise(v, .02, 1), noise(v, .006, 2); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); e, r_, f = ear(s); on = smooth(.0016, 0, e - parts['head']) * smooth(.004, .001, e); tail = smooth(.003, 0, parts['tail'] - parts['body']) * smooth(.052, .062, y)
    fur, pale = (np.array(D['fur']), np.array(D['pale'])) if D else (np.array([.245, .155, .092]), np.array([.68, .58, .46])) if MOUSE else (np.array([.330, .215, .125]), np.array([.62, .50, .37])); pink = np.array([.62, .31, .24]) if MOUSE else np.array([.16, .10, .07]); c = fur * (1 + .16 * a + .14 * b)[:, None]; low = smooth(.25, .75, -n[:, 1] + .12 * a) if not D else smooth(.30, .92, -n[:, 1] + .22 * a + .14 * b) * .88 * (z < H[2] - .018) * (z > .012) * (ax < .034 if not D else smooth(.90, .62, ax / D['body'][0] + .06 * a + .05 * b)) * smooth(-.0005, .003, np.minimum(parts['armL'], parts['handL']) - np.minimum(parts['chest'], parts['body']) + .004); chin = smooth(LINE + .006, LINE - .002, z + .002 * a) * smooth(H[1] - .012, H[1] - .026, y) * (z > H[2] - .035); white = np.clip(np.maximum(low, chin), 0, 1)[:, None]; c = c * (1 - white) + pale * (1 + .08 * a)[:, None] * white
    if OWL: return plumes(v, n, parts, eye, on, tail, a, b)
    if WHO == 'raccoon':  # A mask, a white brow, and rings round its tail.
        face = smooth(H[1] - .010, H[1] - .024, y) * (z > H[2] - .034); c = c * (1 - face[:, None] * .75) + pale * face[:, None] * .75; mask = np.exp(-((np.maximum(np.sqrt(((ax - EYE[0] - .004) / 1.9) ** 2 + ((z - EYE[2] + .004 + .25 * (ax - EYE[0])) / 1.0) ** 2) - BALL * .95, 0)) / .0030) ** 2) * face; stripe = np.exp(-(ax / .0032) ** 2) * smooth(H[2] - .002, H[2] + .006, z) * face; dark = np.clip(mask + stripe * .8, 0, 1)[:, None]; c = c * (1 - dark) + np.array([.030, .024, .020]) * dark; long = np.hypot(x, y - .046); ring = smooth(.3, -.1, np.sin(long * 230)) * tail; c = c * (1 - ring[:, None] * .9) + np.array([.032, .025, .021]) * ring[:, None] * .9; light = tail * (1 - ring); c = c * (1 - light[:, None] * .5) + pale * light[:, None] * .5
    if WHO == 'bear': snout = smooth(H[1] - .034, H[1] - .046, y) * (z > H[2] - .034); c = c * (1 - snout[:, None] * .8) + pale * 1.15 * snout[:, None] * .8; bib = np.exp(-(((ax - .0) / .024) ** 2 + ((z - .128 - .30 * ax) / .0065) ** 2)) * smooth(-.1, -.4, n[:, 1]); c = c * (1 - bib[:, None] * .8) + np.array([.50, .34, .19]) * bib[:, None] * .8
    if WHO == 'rabbit': c = c * (1 - tail[:, None]) + np.array([.80, .76, .70]) * tail[:, None]; ring = np.exp(-(np.maximum(eye - BALL * 1.2, 0) / .0030) ** 2)[:, None] * .8; c = c * (1 - ring) + pale * ring
    if WHO == 'meerkat':  # Bands on its back, and what looks like a pair of glasses.
        bands = (.5 + .5 * np.sin(z * 480 + 1.2 * a)) * smooth(.2, .7, n[:, 1]) * (z > .05) * (z < .19) * .45; c = c * (1 - bands[:, None]) + np.array([.095, .052, .030]) * bands[:, None]; face = smooth(-.024, -.036, y) * (z > .22); c = c * (1 - face[:, None] * .5) + pale * face[:, None] * .5; dark = np.exp(-(np.maximum(np.sqrt(((ax - EYE[0]) / 1.05) ** 2 + ((y - EYE[1]) / 1.2) ** 2 + ((z - EYE[2] + .0010) / .95) ** 2) - BALL * 1.30, 0) / .0042) ** 2); c = c * (1 - dark[:, None] * .95) + np.array([.040, .024, .016]) * dark[:, None] * .95; snout = smooth(TIP + .020, TIP + .004, y) * (z > LINE); c = c * (1 - snout[:, None] * .75) + np.array([.11, .062, .040]) * snout[:, None] * .75; end = smooth(.160, .185, y); c = c * (1 - end[:, None]) + np.array([.040, .024, .016]) * end[:, None]
    bare = np.clip(np.maximum.reduce([smooth(.003, -.001, np.minimum(parts['handL'], parts['legL'] + .012 * smooth(.010, .018, z)) - np.minimum(parts['chest'], parts['body'])), tail * MOUSE, on * (smooth(.15, .6, -n[:, 1]) * smooth(1.0, .82, r_) if MOUSE or WHO == 'rabbit' else 0)]), 0, 1); bare = np.where((on > .3) | (tail > .3) | MOUSE, bare, bare * (.92 if WHO == 'raccoon' else .0 if D else 1)); tint = np.where((bare * (1 - on) > .4)[:, None] & (not MOUSE), np.array([.055, .042, .036]) if D else np.array([.27, .165, .100]), np.array([.62, .31, .24])); c = c * (1 - bare[:, None]) + tint * (1 + .08 * b)[:, None] * bare[:, None]
    if WHO == 'meerkat': c = c * (1 - on[:, None] * .9) + np.array([.035, .022, .016]) * on[:, None] * .9
    nose = np.exp(-((ax / (.0085 if WHO == 'bear' else .0056)) ** 4 + ((z - NOSE[2]) / (.0064 if WHO == 'bear' else .0050)) ** 4)) * smooth(TIP + .0022, TIP - .0010, y); c = c * (1 - nose[:, None]) + (np.array([.60, .22, .19]) if MOUSE else np.array([.44, .20, .17]) if WHO == 'rabbit' else np.array([.022, .017, .015])) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0011) ** 2); c = c * (1 - lid[:, None] * .9) + np.array([.022, .015, .012]) * lid[:, None] * .9; lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0004, -.0005, q) * (y < BACK); c = c * (1 - deep[:, None]) + np.array([.24, .055, .055]) * deep[:, None]; edge = np.exp(-((q - .0004) / .0008) ** 2) * (y < BACK - .004); c = c * (1 - edge[:, None] * .7) + np.array([.12, .055, .045]) * edge[:, None] * .7
    hair = (D['hair'] * (1 + .9 * tail) if D else .0062 if MOUSE else .0068) * (1 - bare * .93) * (1 - .66 * smooth(H[1] - .026, TIP + .012, y) * (z > H[2] - .03)); hair = hair * (1 - on) + .0012 * on; hair = np.minimum(hair, .0007 + .32 * np.maximum(eye - BALL * 1.06, 0)) * (1 - nose) * (1 - deep) * (1 - lid); way = np.stack([x * 7, .3 + 0 * z, -1.0 + 0 * z], 1); fore = (smooth(H[1] - .012, H[1] - .030, y) * (z > H[2] - .03))[:, None]; way = way * (1 - fore) + np.stack([x * 20, 1.0 + 0 * z, (z - H[2]) * 16], 1) * fore; way = way * (1 - tail[:, None]) + np.array([.2, 1, 0]) * tail[:, None]
    return np.clip(c, 0, 1), np.where(nose > .4, .25, np.where(bare > .5, .48, .62)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def plumes(v, n, parts, eye, on, tail, a, b):
    """Bark, more or less: brown with darker streaks, bars on its wings, a pale front, and a face like a heart cut in half."""
    x, y, z = v.T; ax = np.abs(x); fur, pale, dark = np.array(D['fur']), np.array(D['pale']), np.array([.050, .030, .018]); wing = smooth(.0015, -.0005, np.minimum(parts['armL'], parts['handL']) - np.minimum(parts['body'], parts['chest'])); c = fur * (1 + .26 * a + .20 * b)[:, None]; rows = np.arctan2(x, -y) * 11; streak = np.clip(np.sin(rows + 1.4 * a) * .6 + .4 * np.sin(z * 420 + 2 * b + 3 * np.floor(rows / 3.1416)), 0, 1)
    front = smooth(-.10, -.75, n[:, 1] + .14 * a) * (z < H[2] - .024) * (z > .018) * (1 - wing); c = c * (1 - front[:, None] * .9) + pale * (1 + .10 * a)[:, None] * front[:, None] * .9; k = (streak * (.35 + .45 * front) * (1 - wing) * smooth(.012, .03, z))[:, None]; c = c * (1 - k) + dark * k
    bars = smooth(.15, .6, np.sin(z * 330 + 5 * y / .02 * .3 + 1.2 * a)) * wing * .55; c = c * (1 - bars[:, None]) + dark * bars[:, None]; fleck = wing * smooth(.72, .92, np.sin(z * 330 + 1.6 + 1.2 * a) * .5 + .5 * np.sin(y * 420 + 2 * b)) * .8; c = c * (1 - fleck[:, None]) + pale * 1.15 * fleck[:, None]
    dish = np.sqrt((ax - EYE[0]) ** 2 + (z - EYE[2] + .002) ** 2); face = smooth(H[1] - .004, H[1] - .018, y) * (z > H[2] - .040); in_ = smooth(.0275, .0240, dish) * face; spoke = .5 + .5 * np.sin(np.arctan2(z - EYE[2] + .002, ax - EYE[0]) * 30 + 2 * b); c = c * (1 - in_[:, None]) + (np.array([.56, .37, .20]) * (1 - .30 * spoke * smooth(.013, .026, dish))[:, None]) * in_[:, None]; rim = np.exp(-((dish - .0278) / .0022) ** 2) * face * .85; c = c * (1 - rim[:, None]) + dark * rim[:, None]; brow = np.exp(-(((ax * .45 + (EYE[2] + .012) - z + .006) / .0040) ** 2)) * smooth(.036, .026, ax) * face * (z > EYE[2] - .012); brow = np.maximum(brow, np.exp(-(ax / .0046) ** 2) * face * smooth(H[2] - .030, H[2] - .012, z) * smooth(H[2] + .026, H[2] + .010, z)); c = c * (1 - brow[:, None] * .85) + np.array([.74, .64, .50]) * brow[:, None] * .85
    lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0014) ** 2); c = c * (1 - lid[:, None] * .9) + np.array([.022, .015, .012]) * lid[:, None] * .9; ear_ = on * smooth(.5, .9, np.abs(noise(v, .004, 4))) * .4; c = c * (1 - on[:, None] * .4) + dark * on[:, None] * .4; toes = smooth(.0135, .0095, z) * (y < .012); c = c * (1 - toes[:, None]) + np.array([.50, .34, .15]) * toes[:, None]
    hair = D['hair'] * (1 - .45 * face - .35 * wing) * (1 - on) + .0055 * on; hair = np.minimum(hair, .0006 + .30 * np.maximum(eye - BALL * 1.06, 0)) * (1 - toes) * (1 - lid); way = np.stack([x * 4, .35 + 0 * z, -1.0 + 0 * z], 1); out = np.stack([np.sign(x) * (ax - EYE[0]) * 60, .25 + 0 * z, (z - EYE[2] + .002) * 60], 1); f_ = (face * smooth(.036, .026, dish))[:, None]; way = way * (1 - f_) + out * f_; way = way * (1 - on[:, None]) + np.stack([np.sign(x) * .4, .1 + 0 * z, 1 + 0 * z], 1) * on[:, None]
    return np.clip(c, 0, 1), np.where(toes > .5, .5, .66), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def feathers(t, p):
    """Small feathers, like tiles on a roof."""
    g, m, v, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeBump'); m.inputs['Scale'].default_value = (120, 120, 80); t.links.new(g.outputs['Position'], m.inputs[0]); t.links.new(m.outputs[0], v.inputs['Vector']); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .30, .0018; b.invert = True; t.links.new(v.outputs['Distance'], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def main():
    low, high = ((-.080, -.104, -.004), (.122, .186, .240)) if WHO == 'raccoon' else ((-.080, -.104, -.004), (.080, .086, .300 if WHO == 'rabbit' else .240)) if D else ((-.075, -.100, -.003), (.120, .134, .240)) if MOUSE else ((-.062, -.092, -.003), (.062, .214, .285)); b = Body(WHO, WORK, JOINTS, UP, shape, skin, low, high, STEP, 9500, 1024, {'': .005, 'body': .016, 'chest': .013, 'head': .008, 'armL': .006, 'handL': .004, 'legL': .006, 'earL': .003, 'tail': .008}, (('handL', 'armL', .016 if OWL else .006),), *((feathers,) if OWL else ()), cage=(.0012, .0032))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(BACK + .002, BACK - .006, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0008, -.0008, lip); mouth = (y < BACK + .02) & (z > H[2] - .035)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .003) ** 2)) * front * mouth], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .008) ** 2) * smooth(BACK + .004, BACK - .018, y) * (ax < WIDE * 1.3) * mouth; b.key('open', np.stack([zero, fall * .001, -fall * .0080], 1)); cheek = np.exp(-(((ax - .012) / .006) ** 2 + ((y - BACK) / .009) ** 2 + ((z - LINE - .003) / .0055) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0018, cheek * .0012, cheek * .0030], 1)); puff = np.exp(-(((ax - .004) / .006) ** 2 + ((z - NOSE[2] + .003) / .005) ** 2)) * smooth(TIP + .014, TIP + .005, y); b.key('sniff', np.stack([zero, zero - puff * .0004, puff * .0013], 1))
    q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < .52)[..., None], .002, np.where((r < .93)[..., None], np.array([.80, .40, .030]) * (1 - .45 * np.clip((r - .5) / .45, 0, 1))[..., None], .012)) if OWL else np.where((r < (.80 if MOUSE else .74 if D else .62))[..., None], .002, np.array([.035, .017, .009]) if MOUSE else np.array([.100, .046, .014])); Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', tuple(q * (.35 if WHO == 'raccoon' else 1) for q in D['fur']) if D else (.10, .062, .038) if MOUSE else (.035, .022, .015), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=D['turn'] if D else 42 if MOUSE else 32, upper=(54, 152), lower=(-56, -150)) for k in 'LR']
    if OWL:  # Its beak: bent down, and sharp at its end.
        m = bmesh.new(); prev = None
        for i in range(15):
            t = i / 14; at = Vector((0, H[1] - .0330 - .0190 * math.sin(t * 1.75), H[2] - .0010 - .0205 * t ** 1.25)); w, h_ = .0062 * (1 - t) ** .62 + .0002, .0062 * (1 - t) ** .75 + .0002; ring = [m.verts.new(at + Vector((math.cos(q_) * w, -math.sin(q_) * h_, 0))) for q_ in np.arange(16) * math.pi / 8]; [m.faces.new((prev[j], prev[(j + 1) % 16], ring[(j + 1) % 16], ring[j])) for j in range(16)] if prev else None; prev = ring
        m.faces.new(prev); bmesh.ops.recalc_face_normals(m, faces=m.faces); b.add('beak', m, paint(WORK, 'horn', (.115, .085, .055), .32), 'head'); b.save(OUT); return
    m = bmesh.new()
    for sx in (1, -1): bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((sx * .00125, TIP + .0085, LINE + .0014)) @ Matrix.Diagonal((.0022, .0010, .0040, 1)))
    b.add('teeth', m, paint(WORK, 'teeth', (.86, .80, .68), .25), 'head'); g = np.random.default_rng(4); m = bmesh.new()
    for sx in (1, -1):
        for i in range(10):
            row, k = i % 3, i // 3; p = Vector((sx * (.0062 + .0010 * k), TIP + .0095 + .0030 * k, NOSE[2] - .0010 - .0022 * row)); d = Vector((sx, -.10 + .16 * k + g.normal() * .08, .16 - .22 * row + g.normal() * .08)).normalized(); long = g.uniform(.028, .042) * (1 if MOUSE else .7); prev = None
            for t in np.linspace(0, 1, 6): c = p + d * long * t + Vector((0, .008 * t * t, -.008 * t * t)); w = .00022 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.06, .05, .045), .4), 'head'); b.save(OUT)


if __name__ == '__main__': main()
