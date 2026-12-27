"""The big lion: python3 studio/shots/lion.py <out.glb> [--step=.0028] [--look]
Heavy, tawny, with a broad face in a mane of fifteen hundred locks, and a tuft at the end of its tail. It has the same bones as the puppy (puppy.py), so it moves by the same rules."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'lion'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0027))
EYE, BALL = np.array([.0355, -.3240, .5570]), .0148
EAR = ((.0560, -.2300, .5800), (.0800, -.2240, .6300)); LOOK = (.45, -1, .05)
JOINTS = {
    'hips': (0, .225, .385), 'spine': (0, .060, .388), 'chest': (0, -.130, .378), 'neck': (0, -.195, .430), 'head': (0, -.255, .520), 'jaw': (0, -.318, .4990), 'earL0': EAR[0], 'earL1': (.0680, -.2270, .6050),
    'tail0': (0, .300, .398), 'tail1': (0, .372, .305), 'tail2': (0, .402, .195),
    'armL': (.064, -.150, .325), 'foreL': (.072, -.122, .220), 'wristL': (.070, -.142, .085), 'legL': (.060, .215, .330), 'shinL': (.080, .145, .215), 'hockL': (.072, .258, .125), 'pawL': (.070, .234, .034),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .446, .098)
#: Its mouth: how wide, how high while it is open a little, and where it shuts.
WIDE, GAP = .0340, .0070
def line_of(ax, y): return .4960 + 2.6 * ax ** 2 - .05 * (y + .400) + .008 * smooth(-.345, -.312, y)


def ear(s):
    """Small and round, hollow at its front."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0290 * np.sqrt(np.clip(1 - (np.clip(t, .30, 1.1) - .30) ** 2 / .50, 0, 1)); hollow = .0100 * np.clip(1 - (u / .026) ** 2, 0, 1) * np.sin(math.pi * np.clip(t * .85 + .15, 0, 1)); mid = f + hollow - .005; thick = .0042; return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .004), np.maximum(-t - .14, t - .985) * long, .005), u, f, t, wide + .001, mid


def paw(s, x, y, k):
    d = smin(s.ball((x, y, .0240), (.0310 * k, .0370 * k, .0250)), s.ball((x, y - .020, .0220), (.0320 * k, .0280 * k, .0220)), .007)
    for i in (-1.5, -.5, .5, 1.5): d = smin(d, s.ball((x + i * .0165 * k, y - .0420 * k + abs(i) * .0060, .0168), (.0104 * k, .0165 * k, .0160)), .006)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .222, .362), (.0800, .0880, .0880)), s.ball((.036, .226, .330), (.050, .074, .080)), .036); parts['spine'] = s.ball((0, .050, .340), (.0860, .1600, .0870)); parts['chest'] = smin(s.ball((0, -.115, .340), (.0900, .1080, .1060)), s.ball((0, -.185, .340), (.0660, .0560, .0780)), .036); parts['neck'] = s.bone((0, -.160, .395), (0, -.245, .505), .0800, .0680)
    head = smin(s.ball((0, -.262, .5470), (.0700, .0720, .0610)), s.ball((.0440, -.290, .5230), (.0310, .0420, .0340)), .028); head = smin(head, s.bone((0, -.318, .5240), (0, -.378, .5180), .0400, .0310), .026); head = smin(head, s.ball((.0175, -.3860, .5080), (.0215, .0260, .0185)), .010); head = smin(head, s.ball((0, -.3440, .5420), (.0220, .0520, .0170)), .018)
    head = smin(head, s.bone((0, -.318, .4840), (0, -.3820, .4800), .0290, .0190), .014); head = smin(head, s.ball((0, -.3920, .4790), (.0190, .0150, .0150)), .010); head = smin(head, s.ball((.0300, -.306, .5700), (.0200, .0240, .0150)), .016); head = smin(head, s.ball(E + (-.002, .005, .001), BALL * 1.26), .013); head = smin(head, s.ball((0, -.4090, .5260), (.0165, .0100, .0110)), .005); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .50) * .05); parts['earL1'] = np.maximum(e, (.50 - t) * .05)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array(END)]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0200, .0135, .0125)[i], (.0135, .0125, .0140)[i])) for i in range(3)]
    parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0500, .0360), s.ball((.056, -.140, .310), (.042, .060, .070)), .02); parts['foreL'] = s.bone(J['foreL'], J['wristL'], .0340, .0240); parts['wristL'] = smin(s.bone(J['wristL'], (.070, -.146, .036), .0245, .0240), paw(s, .0705, -.152, 1.04), .010)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0640, .0380), s.ball((.060, .200, .280), (.042, .070, .074)), .026); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0350, .0210); parts['hockL'] = s.bone(J['hockL'], J['pawL'], .0205, .0200); parts['pawL'] = paw(s, .0700, .218, .98)
    d = smin(smin(parts['hips'], parts['spine'], .045), parts['chest'], .040); d = smin(d, parts['neck'], .036); d = smin(d, head, .022); d = smin(d, e, .008); tail = np.minimum(smin(parts['tail0'], parts['tail1'], .02), smin(parts['tail1'], parts['tail2'], .02)); d = smin(d, tail, .014); front = smin(smin(parts['armL'], parts['foreL'], .010), parts['wristL'], .008); hind = smin(smin(smin(parts['legL'], parts['shinL'], .014), parts['hockL'], .008), parts['pawL'], .008); d = smin(d, front, .017); d = smin(d, hind, .019)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .003)
    # Nostrils, the line below the nose, and a mouth that knows how to shut.
    d = d + .0036 * np.exp(-(((ax - .0082 - .5 * (z - .5250)) / .0030) ** 2 + ((z - .5235) / .0026) ** 2)) * (y < -.406); d = d + .0030 * np.exp(-(ax / .0014) ** 2) * smooth(.4960, .5000, z) * smooth(.5180, .5140, z) * (y < -.390)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.318, np.maximum(inside, -(d + .034)), .05), .0018); return d, parts


def mane(x, y, z):
    """1 where the mane grows: all round its face, down its neck, over its shoulders and its chest."""
    ax = np.abs(x); up = smooth(.44, .50, z); face = -.283 - .10 * np.clip(.62 - z, 0, .10) * (ax < .07) + .22 * np.clip(ax - .070, 0, .05); front = np.where(z > .468, smooth(face - .006, face + .010, y), smooth(-.330, -.300, y)); back = smooth(-.055 - .30 * np.clip(z - .43, 0, .2), -.095 - .30 * np.clip(z - .43, 0, .2), y); return front * back * smooth(.275, .325, z + .35 * np.clip(-.10 - y, 0, .1) * (ax < .05)) * (1 - .0 * up)


def skin(v, n, parts):
    """Tawny, paler below, white round its mouth. Black lips and rims, a broad pink and brown nose, and a dark tuft at the end of its tail."""
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); least = np.minimum(parts['earL0'], parts['earL1']); on = smooth(.004, .0, least - parts['head']) * smooth(.010, .002, least) * (z > .565); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); tawny, deep_, pale, black = np.array([.43, .235, .086]), np.array([.29, .140, .048]), np.array([.66, .53, .37]), np.array([.020, .016, .014])
    warp = noise(v, .06, 31) * .7 + noise(v, .02, 32) * .4; tail = smooth(.285, .315, y) * smooth(.034, .024, ax); back = np.exp(-(ax / .045) ** 2) * smooth(.400, .445, z) * (1 - tail) * smooth(-.24, -.16, y); c = tawny * (1 + .10 * noise(v, .016, 1) + .06 * noise(v, .005, 2))[:, None]; c = c * (1 - back[:, None] * .5) + deep_ * back[:, None] * .5; low = np.clip(smooth(.30, .85, -n[:, 2] + .1 * warp) * (z > .20) + .5 * smooth(.20, .05, z) * (ax > .02) * (1 - tail), 0, 1)[:, None] * .75; c = c * (1 - low) + pale * low
    snout = smooth(.0100, -.0060, z - .5190 + .25 * np.clip(ax - .02, 0, .05) + .003 * warp) * smooth(-.335, -.365, y); chin = smooth(.505, .490, z) * smooth(-.300, -.330, y); brow = np.exp(-(((ax - .036) / .014) ** 2 + ((z - .5800) / .0065) ** 2)) * smooth(-.29, -.31, y); under = np.exp(-(((ax - .034) / .018) ** 2 + ((z - .5360) / .0060) ** 2)) * smooth(-.30, -.32, y) * .8; white = np.clip(np.maximum.reduce([snout, chin, brow * .8, under]), 0, 1)[:, None]; c = c * (1 - white) + np.array([.80, .74, .63]) * white
    inner = on * smooth(.1, .7, -n[:, 1]); behind = on * smooth(-.1, .5, n[:, 1]); c = c * (1 - inner[:, None]) + np.array([.62, .48, .33]) * inner[:, None]; c = c * (1 - behind[:, None] * .8) + black * 2 * behind[:, None] * .8; m = mane(x, y, z); c = c * (1 - m[:, None] * .75) + np.array([.235, .105, .036]) * m[:, None] * .75; tuft = smooth(.165, .130, z) * tail; c = c * (1 - tuft[:, None]) + np.array([.060, .030, .015]) * tuft[:, None]
    dots = np.zeros(len(v))
    for i, row in enumerate((.5145, .5085, .5025)):
        for k in range(4): dots = np.maximum(dots, np.exp(-(((y + .398 - .0085 * k) / .0016) ** 2 + ((z - row - .0006 * k) / .0014) ** 2)) * (ax > .012))
    c = c * (1 - dots[:, None] * .8) + black * dots[:, None] * .8; nose = np.exp(-((ax / (.0165 + .35 * np.clip(z - .526, -.012, .006))) ** 6 + ((z - .5265) / .0098) ** 6)) * smooth(-.4000, -.4045, y); c = c * (1 - nose[:, None]) + (np.array([.33, .135, .105]) * (1 + .15 * noise(v, .004, 9))[:, None]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0030) ** 2); c = c * (1 - lid[:, None] * .95) + black * .8 * lid[:, None] * .95; tear = np.exp(-(((ax - .0255 + (y + .340) * -.12) / .0030) ** 2)) * smooth(-.332, -.342, y) * smooth(-.374, -.356, y) * smooth(.535, .545, z); c = c * (1 - tear[:, None] * .7) + black * tear[:, None] * .7
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0005, -.0009, q) * (y < -.318); c = c * (1 - deep[:, None]) + np.array([.24, .055, .055]) * deep[:, None]; edge = np.exp(-((q - .0010) / .0020) ** 2) * (y < -.324); c = c * (1 - edge[:, None] * .85) + black * edge[:, None] * .85; pads = smooth(-.55, -.85, n[:, 2]) * smooth(.014, .006, z); c = c * (1 - pads[:, None]) + black * 1.5 * pads[:, None]
    head_ = smooth(-.25, -.285, y) * (z > .44) * (1 - m); hair = .0085 + .0260 * m + .0240 * tuft + .0060 * smooth(.6, .9, -n[:, 2]) * (z > .22) * (np.abs(y - .05) < .2); hair = hair * (1 - .62 * head_); hair = hair + .0090 * chin * smooth(.482, .470, z); hair = np.minimum(hair, .0016 + .30 * np.maximum(eye - BALL * 1.08, 0)) * head_ + hair * (1 - head_); hair = hair * (1 - on) + (.0050 + .0070 * inner) * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid) * (1 - pads)
    way = np.stack([x * 1.6, 1.0 + 0 * z, -.45 + 0 * z], 1); fore = head_[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 11, .9 + 0 * z, (z - .530) * 9], 1) * fore; leg = (smooth(.260, .200, z) * (1 - tail))[:, None]; way = way * (1 - leg) + np.array([0, .3, -1]) * leg; along = np.array(END) - np.array(JOINTS['tail1']); along /= np.linalg.norm(along); way = way * (1 - tail[:, None]) + along * tail[:, None]; hang = m[:, None]; way = way * (1 - hang) + np.stack([x * 5, .5 + 0 * z, -.8 + 0 * z], 1) * hang; way = way + np.stack([noise(v, .05, 21), noise(v, .05, 22), noise(v, .05, 23)], 1) * .20
    return np.clip(c, 0, 1), np.where(nose > .4, .34, np.where(deep > .4, .22, .66)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def locks(b):
    """The mane: locks of hair, thick at their root and thin at their end, which hang the way their weight wants. Gold round its face, brown further back."""
    from scipy.spatial import cKDTree
    w, h = 256, 128; r = np.random.default_rng(3); t = np.arange(h)[::-1] / (h - 1); tone = np.stack([np.interp(np.arange(8) / 7, (0, .45, 1), k) for k in ((.66, .42, .11), (.36, .185, .043), (.105, .070, .016))], 1); streak = nd.gaussian_filter1d(r.standard_normal((h, w)), 12, axis=0); streak = nd.gaussian_filter1d(streak, .7, axis=1); streak /= streak.std(); c = np.repeat(tone, w // 8, 0)[None] * (.45 + .75 * t[:, None, None] ** .7) * np.clip(1 + .33 * streak, .35, 2)[..., None]; Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'mane.png'); look = paint(WORK, 'mane', rough=.52, colour='mane.png')
    v = b.w; tri = r.integers(0, len(v), 90000); at = v[tri] + r.normal(0, .002, (90000, 3)); at = at[mane(*at.T) > r.uniform(.35, .8, len(at))]; e = .002; g = np.stack([(shape((at + np.eye(3)[k] * e).T)[0] - shape((at - np.eye(3)[k] * e).T)[0]) for k in range(3)], 1); g /= np.linalg.norm(g, axis=1)[:, None]; at = at - g * shape(at.T)[0][:, None]; p = shape(at.T)[1]; keep = (np.minimum(p['earL0'], p['earL1']) > .007) & (np.minimum(p['foreL'], p['wristL']) > .004); at, g = at[keep], g[keep]; order = r.permutation(len(at)); tree = cKDTree(at); used = np.zeros(len(at), bool); chosen = []
    for i in order:
        if used[i]: continue
        chosen.append(i); used[tree.query_ball_point(at[i], .0068)] = True
    at, g = at[chosen], g[chosen]; print('locks', len(at)); meshes = {k: bmesh.new() for k in ('head', 'neck', 'chest')}; uvs = {k: m.loops.layers.uv.new('UVMap') for k, m in meshes.items()}
    for p, d in zip(at, g):
        where = 'head' if p[2] > .470 + .25 * (p[1] + .26) else 'neck' if p[2] > .375 else 'chest'; m, uv = meshes[where], uvs[where]; frame = math.exp(-((p[1] + .285) / .035) ** 2) * (p[2] > .46); crown = p[2] > .585; long = r.uniform(.8, 1.15) * (.066 if crown else .074 if p[2] > .47 else .068 + .016 * min(1, max(0, .50 - p[2]) / .12)); way = Vector(d) * (.95 if frame > .3 else .70) + Vector((0, .42 + .2 * crown, -.10 if crown else -.42)) + Vector(r.normal(0, .15, 3)); way.normalize(); fall = Vector((0, .10, -1)) * (.55 if not crown else .30); side = way.cross(Vector((0, 0, 1)) if abs(way.z) < .9 else Vector((0, 1, 0))).normalized(); other = way.cross(side); fat = r.uniform(.0044, .0070); base = Vector(p) - way * .004; rings = []
        dark = np.clip((p[1] + .285) / .13 + .9 * max(0, .44 - p[2]) + r.normal(0, .13), 0, .999); col = int(dark * 8); u0 = (col + .06) / 8; u1 = (col + .94) / 8; ts = (0, .22, .5, .78, 1); wave, turn = r.uniform(.002, .006), r.uniform(0, 6.28)
        for t, q in zip(ts, (.55, 1.0, .85, .48, .03)): c_ = base + way * long * t + fall * long * t * t * .8 + side * wave * t * math.sin(turn + 5 * t); rings.append([m.verts.new(c_ + side * math.cos(a) * fat * q + other * math.sin(a) * fat * q * .55) for a in (0, 1.571, 3.142, 4.712)])
        for k, (a, q_) in enumerate(zip(rings, rings[1:])):
            for j in range(4):
                f = m.faces.new((a[j], a[(j + 1) % 4], q_[(j + 1) % 4], q_[j])); f.smooth = True
                for l, (tt, jj) in zip(f.loops, ((ts[k], j), (ts[k], j + 1), (ts[k + 1], j + 1), (ts[k + 1], j))): l[uv].uv = (u0 + (u1 - u0) * jj / 4, tt * .98 + .01)
    [b.add(f'mane-{k}', m, look, k) for k, m in meshes.items()]


def eyes():
    """Gold, with a round pupil."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(5); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I = .93; hole = np.hypot(x / .40, y / .40); t = np.clip((r - .40) / (I - .40), 0, 1); fibre = ring(110, 1) * .5 + ring(280, 1) * .5
    c = (np.array([.66, .40, .060]) * (1 - t[..., None]) + np.array([.36, .125, .018]) * t[..., None]) * np.clip(1 + fibre * .32 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((hole - 1) / .10, 0, 1)[..., None] + .0025; e = np.clip((r - I + .06) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.030, .024, .018]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('lion', WORK, JOINTS, UP, shape, skin, (-.150, -.440, -.004), (.150, .480, .670), STEP, 15000, 1536, {'': .016, 'hips': .038, 'spine': .044, 'chest': .040, 'neck': .034, 'head': .026, 'armL': .021, 'legL': .024, 'foreL': .013, 'wristL': .010, 'shinL': .013, 'hockL': .009, 'pawL': .008, 'earL0': .008, 'earL1': .008, 'tail0': .010, 'tail1': .009, 'tail2': .009}, (('foreL', 'armL', .020), ('wristL', 'foreL', .015), ('shinL', 'legL', .022), ('hockL', 'shinL', .014), ('pawL', 'hockL', .013), ('earL1', 'earL0', .014), ('tail1', 'tail0', .024), ('tail2', 'tail1', .024)))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.312, -.334, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0020, -.0020, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .009) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .034) ** 2) * smooth(-.300, -.375, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .0100, -fall * .0480], 1)); cheek = np.exp(-(((ax - .036) / .015) ** 2 + ((y + .345) / .026) ** 2 + ((z - .502) / .014) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0050, cheek * .0070, cheek * .0085], 1)); puff = np.exp(-(((ax - .016) / .014) ** 2 + ((z - .512) / .012) ** 2)) * smooth(-.375, -.395, y); b.key('sniff', np.stack([np.sign(x) * puff * .0016, -puff * .0014, puff * .0034], 1)); brow = np.exp(-(((ax - .030) / .019) ** 2 + ((z - .5790) / .011) ** 2 + ((y + .315) / .026) ** 2)); b.key('brows', np.stack([zero, zero, brow * .0070], 1)); b.key('cross', np.stack([-np.sign(x) * brow * .0045, zero, -brow * .0060 * smooth(.050, .015, ax)], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.17, .085, .034), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=16, upper=(44, 152), lower=(-42, -150), tip=0) for k in 'LR']; locks(b)
    m = bmesh.new()
    for sx in (1, -1):
        for xx, yy, big in ((.0145, -.3860, 2.3), (.0045, -.3930, .7), (.0215, -.3700, 1.0), (.0240, -.3560, 1.0)): bmesh.ops.create_cone(m, cap_ends=True, segments=10, radius1=.0003, radius2=.0022 * big ** .6 + .0004, depth=.0082 * big, matrix=Matrix.Translation((sx * xx, yy, .4985 - .0030 * big + 2.0 * xx * xx)))
    b.add('teeth', m, paint(WORK, 'teeth', (.82, .77, .66), .22), 'head'); m = bmesh.new()
    for sx in (1, -1):
        for xx, yy, big in ((.0125, -.3880, 1.9), (.0040, -.3910, .6)): bmesh.ops.create_cone(m, cap_ends=True, segments=10, radius1=.0020 * big ** .6 + .0004, radius2=.0003, depth=.0075 * big, matrix=Matrix.Translation((sx * xx, yy + .004, .4880 + .0020 * big)))
    b.add('teeth-low', m, paint(WORK, 'teeth-low', (.82, .77, .66), .22), 'jaw'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=20, v_segments=12, radius=1); m.transform(Matrix.Translation((0, -.352, .4895)) @ Matrix.Rotation(math.radians(3), 4, 'X') @ Matrix.Diagonal((.0165, .0420, .0040, 1)))
    b.add('tongue', m, paint(WORK, 'tongue', (.62, .20, .19), .30), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # White whiskers.
        for i in range(12):
            row, k = i % 3, i // 3; p = Vector((sx * (.0300 + .0012 * k), -.396 + .0085 * k, .5145 - .0060 * row)); d = Vector((sx * 1.0, -.10 + .14 * k + r.normal() * .06, .02 - .20 * row + r.normal() * .06)).normalized(); long = r.uniform(.060, .085); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .018 * t * t, -.020 * t * t)); w = .00052 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.80, .77, .70), .4), 'head'); b.save(OUT)


if __name__ == '__main__': main()
