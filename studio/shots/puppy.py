"""The puppy of the fire station, a young Dalmatian: python3 studio/shots/puppy.py <out.glb> [--step=.0021] [--look]
It is grown standing on four legs, with a round belly, ears that are too large for it, and a red collar with a brass tag."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'puppy'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0021))
EYE, BALL = np.array([.0322, -.2868, .4712]), .0121
EAR = ((.043, -.212, .506), (.0840, -.226, .378)); LOOK = (1, -.45, .30)
JOINTS = {
    'hips': (0, .150, .285), 'spine': (0, .040, .290), 'chest': (0, -.085, .290), 'neck': (0, -.150, .325), 'head': (0, -.222, .432), 'jaw': (0, -.262, .424), 'earL0': EAR[0], 'earL1': (.066, -.228, .448),
    'tail0': (0, .208, .312), 'tail1': (0, .268, .342), 'tail2': (0, .318, .392),
    'armL': (.046, -.118, .250), 'foreL': (.054, -.092, .168), 'wristL': (.053, -.112, .062), 'legL': (.046, .150, .262), 'shinL': (.062, .104, .166), 'hockL': (.057, .188, .086), 'pawL': (.056, .172, .030),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
#: Its mouth, a little open: how wide, how high, and where it shuts. It runs back along both sides of the muzzle.
WIDE, GAP = .0275, .0042
def line_of(ax, y): return .4175 + 6.0 * ax ** 2 - .10 * (y + .345) + .012 * smooth(-.315, -.285, y)


def puppyish(v):
    """A grown dog, made young: shorter legs, hardly any neck, and a shorter nose. Everything below is written down as if it were grown."""
    v = np.array(v, float); x, y, z = v[..., 0], v[..., 1], v[..., 2]; nose = np.where((y < -.298) & (z > .37), -.298 + (y + .298) * 1.02, y); low = np.where(z < .20, z * .96, z - .008); neck = np.clip(z - .335, 0, .080) * .30; return np.stack([x, nose - .000 * neck, low - neck], -1)


def grown(v):
    v = np.array(v, float); x, y, z = v[..., 0], v[..., 1], v[..., 2]; z = np.where(z < .192, z / .96, z + .008); up = np.clip(z - .335, 0, None); z = np.where(z > .335, .335 + np.where(up < .080 * .70, up / .70, up + .080 * .30), z); y = np.where((y < -.298) & (z > .37), -.298 + (y + .298) / 1.02, y); return np.stack([x, y, z], -1)


def ear(s):
    """Thin, soft, and hanging: broad in the middle and round at its end, folded over where it begins."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0385 * np.clip(np.sin(math.pi * np.clip(t * .74 + .22, 0, 1)), 0, 1) ** .55; mid = f + .010 * np.sin(math.pi * np.clip(t, 0, 1)) - .006 * (u / .03) ** 2; thick = .0040 * (1.35 - .6 * np.clip(t, 0, 1)); return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .005), np.maximum(-t - .02, t - .985) * long, .006), u, f, t, wide, mid


def paw(s, x, y, k):
    d = smin(s.ball((x, y, .0185), (.0225 * k, .0280 * k, .0190)), s.ball((x, y - .014, .0170), (.0215 * k, .0200 * k, .0170)), .008)
    for i in (-1.5, -.5, .5, 1.5): d = smin(d, s.ball((x + i * .0112 * k, y - .0315 * k + abs(i) * .0042, .0125), (.0072 * k, .0120 * k, .0118)), .0045)
    return d


def shape(P):
    P = np.moveaxis(grown(np.moveaxis(np.stack(P), 0, -1)), -1, 0); s = Space(P); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .158, .280), (.058, .066, .066)), s.ball((.030, .165, .250), (.042, .056, .062)), .03); parts['spine'] = s.ball((0, .045, .276), (.0620, .112, .0680)); parts['chest'] = smin(s.ball((0, -.078, .264), (.0660, .084, .0900)), s.ball((0, -.128, .262), (.050, .045, .062)), .03); parts['neck'] = s.bone((0, -.135, .325), (0, -.205, .425), .0560, .0455)
    head = smin(s.ball((0, -.226, .464), (.0545, .066, .0520)), s.ball((.024, -.262, .447), (.034, .036, .032)), .025); head = smin(head, s.bone((0, -.280, .4395), (0, -.340, .4335), .0285, .0240), .022); head = smin(head, s.ball((.0135, -.334, .4235), (.0150, .0245, .0140)), .010); head = smin(head, s.ball(E + (-.001, .005, .001), BALL * 1.42), .016); head = smin(head, s.ball((.022, -.272, .492), (.022, .018, .010)), .014)
    head = smin(head, s.bone((0, -.270, .4075), (0, -.332, .4075), .0155, .0125), .010); head = smin(head, s.ball((0, -.3605, .4435), (.0125, .0085, .0098)), .005); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .52) * .06); parts['earL1'] = np.maximum(e, (.52 - t) * .06)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array((0, .340, .452))]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0165, .0120, .0088)[i], (.0120, .0088, .0045)[i])) for i in range(3)]
    parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0370, .0245), s.ball((.040, -.110, .235), (.032, .044, .050)), .015); parts['foreL'] = s.bone(J['foreL'], J['wristL'], .0235, .0178); parts['wristL'] = smin(s.bone(J['wristL'], (.053, -.116, .028), .0182, .0165), paw(s, .0535, -.122, 1.08), .008)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0500, .0300), s.ball((.050, .140, .222), (.034, .052, .058)), .02); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0280, .0158); parts['hockL'] = s.bone(J['hockL'], J['pawL'], .0155, .0150); parts['pawL'] = paw(s, .0565, .160, 1.0)
    d = smin(smin(parts['hips'], parts['spine'], .05), parts['chest'], .045); d = smin(d, parts['neck'], .040); d = smin(d, head, .026); d = smin(d, e, .009); tail = np.minimum.reduce([parts[f'tail{i}'] for i in range(3)]); d = smin(d, tail, .014); front = smin(smin(parts['armL'], parts['foreL'], .012), parts['wristL'], .010); hind = smin(smin(smin(parts['legL'], parts['shinL'], .016), parts['hockL'], .010), parts['pawL'], .010); d = smin(d, front, .020); d = smin(d, hind, .022)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .004)
    # Nostrils, the line below them, and a mouth that knows how to shut.
    d = d + .0032 * np.exp(-(((ax - .0066) / .0024) ** 2 + ((z - .4430) / .0021) ** 2)) * (y < -.352); d = d + .0030 * np.exp(-(ax / .0012) ** 2) * smooth(.418, .424, z) * smooth(.440, .436, z) * (y < -.345)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.268, np.maximum(inside, -(d + .034)), .05), .0018); return d, parts


#: Its spots: where they are, and how large. They are never the same on both sides.
R = np.random.default_rng(21)
SPREAD = []


def spots_on(v):
    """Round spots all over it, smaller on its face and its legs, and none of them quite touching the next."""
    if not SPREAD:
        few = v[R.choice(len(v), min(len(v), 26000), replace=False)]; p, q = np.empty((0, 3)), np.empty(0)
        for c in few:
            x, y, z = c; rad = R.uniform(.0030, .0066) if z > .40 and y < -.15 else R.uniform(.0038, .0078) if z < .17 or y > .21 else R.uniform(.0072, .0138)
            if len(p) == 0 or (np.linalg.norm(p - c, axis=1) > q + rad + R.uniform(.0045, .0110)).all(): p = np.vstack([p, c]); q = np.append(q, rad)
        SPREAD.append((p, q)); print('spots', len(p))
    return SPREAD[0]


def skin(v, n, parts):
    v = grown(v)
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); on = smooth(.004, .0, np.minimum(parts['earL0'], parts['earL1']) - parts['head']) * smooth(.010, .003, np.minimum(parts['earL0'], parts['earL1'])) * (t > .0); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); white, black, pink = np.array([.74, .70, .63]), np.array([.022, .019, .018]), np.array([.62, .36, .31])
    c = white * (1 + .05 * noise(v, .03, 1) + .05 * noise(v, .008, 2))[:, None]; under = smooth(.35, .8, -n[:, 2]) * smooth(-.06, 0, y) * smooth(.20, .12, y) * (z > .16) * (z < .26); c = c * (1 - under[:, None] * .55) + pink * under[:, None] * .55; warp = v + .004 * np.stack([noise(v, .02, 31), noise(v, .02, 32), noise(v, .02, 33)], 1); spot = np.zeros(len(v))
    for p, r in zip(*spots_on(v)): q = np.linalg.norm(warp - p, axis=1); spot = np.maximum(spot, smooth(r * .22 + .0010, -.0012, q - r))
    spot *= smooth(BALL * 1.35, BALL * 1.75, eye) * (y > -.335); dark = np.maximum(spot, on * smooth(-.9, .1, noise(v, .035, 9) + 1.1 - 1.2 * (np.abs(u) < .012) * (t < .25))); c = c * (1 - dark[:, None]) + black * (1 + .15 * noise(v, .01, 3))[:, None] * dark[:, None]
    nose = np.exp(-((ax / .0138) ** 4 + ((z - .4435) / .0106) ** 4)) * smooth(-.3485, -.3530, y); c = c * (1 - nose[:, None]) + np.array([.012, .011, .011]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0034) ** 2); c = c * (1 - lid[:, None] * .93) + black * .7 * lid[:, None] * .93; split = np.exp(-(ax / .0015) ** 2) * smooth(.418, .424, z) * smooth(.440, .436, z) * (y < -.34); c = c * (1 - split[:, None] * .8) + black * split[:, None] * .8
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0006, -.0010, q) * (y < -.268); c = c * (1 - deep[:, None]) + np.array([.20, .045, .045]) * deep[:, None]; edge = np.exp(-((q - .0010) / .0019) ** 2) * (y < -.272); c = c * (1 - edge[:, None] * .85) + black * edge[:, None] * .85; pads = smooth(-.55, -.85, n[:, 2]) * smooth(.012, .006, z); c = c * (1 - pads[:, None]) + np.array([.030, .024, .023]) * pads[:, None]
    foot = smooth(.034, .020, z); dusty = foot * .22; c = c * (1 - dusty[:, None]) + np.array([.42, .36, .29]) * dusty[:, None]
    # Its coat is short and smooth, and a little fluffier on its cheeks and its chest, because it is young.
    hair = .0070 + .0030 * np.exp(-(((y + .13) / .05) ** 2 + ((z - .29) / .06) ** 2)) + .0012 * smooth(-.25, -.23, y) * (z > .4); hair *= 1 - .45 * smooth(-.27, -.33, y) * (z > .38); hair *= 1 - .35 * smooth(.16, .08, z); hair = hair * (1 - on) + .0036 * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid) * (1 - pads) * (1 - under * .6)
    back = np.stack([x * 2.2, 1.0 + 0 * z, -.55 + 0 * z], 1); face = smooth(-.20, -.24, y)[:, None] * (z > .40)[:, None] * (1 - on[:, None]); back = back * (1 - face) + np.stack([x * 5, 1.0 + 0 * z, (z - .45) * 8], 1) * face; leg = smooth(.21, .16, z)[:, None]; back = back * (1 - leg) + np.array([0, .25, -1]) * leg; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); back = back * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]; back = back + np.stack([noise(v, .06, 21), noise(v, .06, 22), noise(v, .06, 23)], 1) * .14
    return np.clip(c, 0, 1), np.where(nose > .4, .30, np.where(deep > .4, .22, .62)), np.concatenate([back, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Warm brown, with a large pupil."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(3); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I, U = .92, .46; t = np.clip((r - U) / (I - U), 0, 1); fibre = ring(120, 1) * .5 + ring(300, 1) * .5
    c = (np.array([.105, .042, .013]) * (1 - t[..., None]) + np.array([.040, .016, .007]) * t[..., None]) * np.clip(1 + fibre * .4 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((r - U + .02) / .05, 0, 1)[..., None] + .0025; e = np.clip((r - I + .03) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.34, .27, .23]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def collar(b):
    """Red leather with stitches, a buckle, and a tag."""
    red, brass = paint(WORK, 'collar', (.46, .018, .014), .42), paint(WORK, 'brass', (.80, .56, .22), .20, 1.0); a, c = np.array((0, -.135, .325)), np.array((0, -.205, .425)); way = (c - a) / np.linalg.norm(c - a); mid = a + way * .046; side = np.array((1., 0, 0)); up = np.cross(side, way); m = bmesh.new(); rows = []; n = 60
    for i in range(n): q = 2 * math.pi * i / n; o = side * math.cos(q) + up * math.sin(q); r = .0535; rows.append([m.verts.new(mid + o * (r + d) + way * w) for d, w in ((0, -.0085), (.0030, -.0085), (.0040, -.0065), (.0040, .0065), (.0030, .0085), (0, .0085))])
    [m.faces.new((rows[i][j], rows[(i + 1) % n][j], rows[(i + 1) % n][(j + 1) % 6], rows[i][(j + 1) % 6])) for i in range(n) for j in range(6)]; bmesh.ops.recalc_face_normals(m, faces=m.faces); b.add('collar', m, red, 'neck'); front = mid - up * .0585 * np.sign(up[1] * -1 or 1) if False else mid + np.array((0, -1, 0)) * .0 + (up if up[1] < 0 else -up) * .0590
    m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=40, radius1=.0135, radius2=.0135, depth=.0022, matrix=Matrix.Translation(Vector(front) + Vector((0, -.004, -.0205))) @ Matrix.Rotation(math.radians(84), 4, 'X')); bmesh.ops.bevel(m, geom=[e for e in m.edges if len(e.link_faces) == 2 and e.calc_face_angle() > 1], offset=.0006, segments=2, affect='EDGES'); t = [(.0050 * math.cos(q), .0050 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 20, endpoint=False)]; ring = [[m.verts.new(Vector(front) + Vector((x + .0009 * math.cos(p) * x / .005, -.002 + .0009 * math.sin(p), z - .0045 + .0009 * math.cos(p) * z / .005))) for p in np.linspace(0, 2 * math.pi, 6, endpoint=False)] for x, z in t]; [m.faces.new((ring[i][j], ring[(i + 1) % 20][j], ring[(i + 1) % 20][(j + 1) % 6], ring[i][(j + 1) % 6])) for i in range(20) for j in range(6)]; bmesh.ops.recalc_face_normals(m, faces=m.faces); b.add('tag', m, brass, 'neck')


def main():
    young = {k: tuple(puppyish(p)) for k, p in JOINTS.items()}; b = Body('puppy', WORK, young, UP, shape, skin, (-.130, -.385, -.004), (.130, .360, .545), STEP, 12000, 1536, {'': .012, 'hips': .030, 'spine': .032, 'chest': .028, 'neck': .024, 'head': .018, 'armL': .016, 'legL': .018, 'foreL': .008, 'wristL': .006, 'shinL': .008, 'hockL': .006, 'pawL': .005, 'earL0': .008, 'earL1': .008, 'tail0': .008, 'tail1': .006, 'tail2': .006}, (('foreL', 'armL', .012), ('wristL', 'foreL', .010), ('shinL', 'legL', .014), ('hockL', 'shinL', .010), ('pawL', 'hockL', .008), ('earL1', 'earL0', .018)))
    x, y, z = grown(b.w).T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.262, -.285, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.002, -.002, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .008) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .020) ** 2) * smooth(-.262, -.330, y) * (ax < WIDE * 1.25); b.key('open', np.stack([zero, fall * .003, -fall * .0170], 1)); cheek = np.exp(-(((ax - .026) / .013) ** 2 + ((y + .292) / .022) ** 2 + ((z - .424) / .014) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0040, cheek * .0060, cheek * .0065], 1)); puff = np.exp(-(((ax - .012) / .012) ** 2 + ((z - .428) / .010) ** 2)) * smooth(-.320, -.345, y); b.key('sniff', np.stack([np.sign(x) * puff * .0014, -puff * .0012, puff * .0032], 1)); brow = np.exp(-(((ax - .024) / .016) ** 2 + ((z - .492) / .010) ** 2 + ((y + .278) / .025) ** 2)); b.key('brows', np.stack([-np.sign(x) * brow * .002, zero, brow * .0055], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.030, .026, .025), .55); [b.eye(k, puppyish(EYE), BALL, ball, wet, lid, turn=24, upper=(44, 152), lower=(-46, -150)) for k in 'LR']
    ivory = paint(WORK, 'teeth', (.80, .76, .66), .22); m = bmesh.new()
    for sx in (1, -1):
        for yy, zz, big in ((-.338, .4225, 1.0), (-.330, .4215, .7), (-.320, .4205, .6)): bmesh.ops.create_cone(m, cap_ends=True, segments=10, radius1=.0004, radius2=.0022 * big, depth=.0070 * big, matrix=Matrix.Translation((sx * (.0110 + (yy + .338) * .35), yy, zz - .001)))
    b.add('teeth', m, ivory, 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=20, v_segments=12, radius=1); m.transform(Matrix.Translation((0, -.306, .4110)) @ Matrix.Rotation(math.radians(6), 4, 'X') @ Matrix.Diagonal((.0135, .0370, .0036, 1)))
    for v in m.verts: v.co.z -= .0022 * math.exp(-(v.co.x / .003) ** 2)
    b.add('tongue', m, paint(WORK, 'tongue', (.60, .17, .17), .28), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # A few short whiskers.
        for i in range(9):
            row, k = i % 3, i // 3; p = Vector((sx * (.0195 + .002 * k), -.342 + .009 * k, .4320 - .0048 * row)); d = Vector((sx * 1.0, -.25 + .25 * k + r.normal() * .08, .05 - .22 * row + r.normal() * .08)).normalized(); long = r.uniform(.022, .038); prev = None
            for t in np.linspace(0, 1, 5): c = p + d * long * t + Vector((0, .006 * t * t, -.008 * t * t)); w = .00036 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.20, .18, .17), .4), 'head'); collar(b)
    for q in [q for q in b.bones.children if q.name in ('teeth', 'tongue', 'whiskers', 'collar', 'tag')]: q.data.vertices.foreach_set('co', puppyish(np.array([k.co[:] for k in q.data.vertices])).astype(np.float32).ravel())
    b.save(OUT)
    if '--look' in sys.argv: look((0, -.05, .23))


def look(at=(0, -.05, .27), wide=.80):
    s = bpy.context.scene; w = s.world = s.world or bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .92, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6; l = bpy.data.lights.new('s', 'SUN'); l.energy, l.angle = 4, .05; o = bpy.data.objects.new('s', l); o.rotation_euler = (.9, 0, -.7); s.collection.objects.link(o); c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); c.type = 'ORTHO'; s.collection.objects.link(o); s.camera = o; s.render.engine = 'CYCLES'; s.cycles.samples = 20; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 640, 560; tiles = []
    for a, k, z in ((0, .8, .02), (-35, 1, 0), (-90, 1, 0), (-25, .36, .14)): a = math.radians(a); c.ortho_scale = wide * k; o.location = (at[0] + 3 * math.sin(a), at[1] + (-.2 if k < .5 else 0) - 3 * math.cos(a), at[2] + z); o.rotation_euler = (math.pi / 2, 0, a); s.render.filepath = str(WORK / 'look.png'); bpy.ops.render.render(write_still=True); tiles.append(Image.open(s.render.filepath).convert('RGB'))
    i = Image.new('RGB', (2560, 560)); [i.paste(q, (640 * k, 0)) for k, q in enumerate(tiles)]; i.save(OUT.with_suffix('.png'))


if __name__ == '__main__': main()
