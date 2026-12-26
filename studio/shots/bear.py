"""A young brown bear who rides a scooter: python3 studio/shots/bear.py <out.glb> [--step=.0042]
It is grown the way it sits: on the saddle, its feet on the floor of the scooter and its paws round the grips, in the scooter's own coordinates (see
scooter.py). Thick fur, a cream helmet with its ears sticking out of it, goggles, and a scarf that flies behind it."""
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
from kit import FOUND  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'bear'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0042))
EYE, BALL = np.array([.0640, -.0075, 1.4730]), .0222
JOINTS = {
    'hips': (0, .285, .905), 'chest': (0, .245, 1.075), 'neck': (0, .190, 1.275), 'head': (0, .150, 1.340), 'jaw': (0, .040, 1.392), 'earL': (.112, .150, 1.560), 'legL': (.090, .250, .895), 'shinL': (.152, -.040, .742), 'footL': (.135, .050, .392),
    'armL': (.140, .210, 1.205), 'foreL': (.262, -.004, 1.032), 'handL': (.285, -.236, .945), 'scarfA0': (.040, .295, 1.262), 'scarfA1': (.052, .368, 1.175), 'scarfB0': (-.020, .295, 1.262), 'scarfB1': (-.034, .374, 1.160),
}
UP = {'chest': 'hips', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL': 'head', 'legL': 'hips', 'shinL': 'legL', 'footL': 'shinL', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'scarfA0': 'chest', 'scarfA1': 'scarfA0', 'scarfB0': 'chest', 'scarfB1': 'scarfB0', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
#: Its mouth, a little open, and its helmet: the middle of it, how large it is, and its rim, which is higher in front than behind.
WIDE, GAP = .046, .0100
HAT, SIZE = np.array([0, .148, 1.482]), np.array([.172, .178, .160])
def line_of(ax): return 1.3690 + 4.2 * ax ** 2
def rim_of(y): return 1.538 - .33 * np.clip(y + .02, 0, .4)
def hat(x, y, z): return np.sqrt(((x - HAT[0]) / SIZE[0]) ** 2 + ((y - HAT[1]) / SIZE[1]) ** 2 + ((z - HAT[2]) / SIZE[2]) ** 2)


def ear(s):
    """Round, thick, and hollow in front."""
    c = np.array([.140, .150, 1.600]); ball = s.ball(c, (.052, .030, .050)); cup = s.ball(c + (.004, -.034, .004), (.036, .026, .035)); return smax(ball, -cup, .010), cup


def shape(P):
    s = Space(P); ax, y, z = s.ax, s.y, s.z; parts = {}; J = {k: np.array(v) for k, v in JOINTS.items()}
    parts['hips'] = smin(s.ball((0, .285, .938), (.160, .150, .128)), s.ball((0, .200, 1.000), (.148, .140, .130)), .05); parts['chest'] = smin(s.ball((0, .228, 1.150), (.146, .130, .130)), s.ball((.080, .218, 1.205), (.085, .082, .072)), .05); parts['neck'] = s.bone((0, .210, 1.235), (0, .160, 1.360), .098, .090)
    head = smin(s.ball((0, .135, 1.455), (.150, .146, .136)), s.ball((.072, .065, 1.405), (.066, .072, .062)), .045); head = smin(head, s.ball((0, .010, 1.402), (.060, .098, .050)), .036); head = smin(head, s.ball((0, -.052, 1.412), (.046, .040, .034)), .020); head = smin(head, s.ball((0, .006, 1.366), (.044, .074, .027)), .016); head = smin(head, s.ball((.058, .018, 1.497), (.034, .024, .017)), .022); head = smin(head, s.ball(E := EYE + np.array([.000, .006, .000]), BALL * 1.22), .018)
    head = smin(head, s.ball((0, -.0935, 1.4240), (.0270, .0170, .0190)), .010); parts['head'] = head; e, _ = ear(s); parts['earL'] = e
    parts['legL'] = smin(s.bone(J['legL'] + (.012, 0, .010), J['shinL'] + (-.006, .008, .006), .112, .086), s.ball((.097, .200, .895), (.086, .105, .085)), .03); parts['shinL'] = s.bone(J['shinL'], J['footL'] + (0, 0, -.010), .080, .060); foot = smin(s.bone((.133, .052, .345), (.139, -.080, .336), .049, .050), s.ball((.139, -.085, .334), (.057, .040, .038)), .02)
    for k in range(4): foot = smin(foot, s.ball((.139 + (k - 1.5) * .0265, -.120 + abs(k - 1.5) * .008, .328), (.0165, .0200, .0205)), .008)
    parts['footL'] = foot; parts['armL'] = s.bone(J['armL'], J['foreL'], .084, .065); parts['foreL'] = s.bone(J['foreL'], J['handL'], .064, .048); hand = s.ball((.286, -.276, .934), (.050, .046, .037))
    for k in range(4): hand = smin(hand, s.ball((.286 + (k - 1.5) * .0235, -.315 + abs(k - 1.5) * .003, .915), (.0142, .0180, .0230)), .008)
    parts['handL'] = hand; d = smin(parts['hips'], parts['chest'], .07); d = smin(d, parts['neck'], .05); d = smin(d, parts['head'], .040); d = smin(d, e, .014); d = smin(d, parts['legL'], .035); d = smin(d, smin(parts['shinL'], parts['footL'], .020), .022); arm = smin(smin(parts['armL'], parts['foreL'], .018), parts['handL'], .014); d = smin(d, arm, .030)
    E = EYE; d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .005)
    # Nostrils like commas, the line below them, and a mouth that knows how to shut.
    d = d + .0085 * np.exp(-(((ax - .0125) / .0052) ** 2 + ((z - 1.4215 + (ax - .012) * .5) / .0042) ** 2)) * (y < -.082); d = d + .0060 * np.exp(-(ax / .0026) ** 2) * smooth(1.374, 1.384, z) * smooth(1.416, 1.406, z) * (y < -.04)
    lip = z - line_of(ax); inside = np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1; d = smax(d, -np.where(y < .04, np.maximum(inside * GAP, -(d + .055)), .05), .003)
    # Whatever is under the helmet is pressed flat.
    under = (hat(ax, y, z) - .955) * .165; cap = np.where(z > rim_of(y) - .004, 1.0, 0.0) * (parts['earL'] > .006); return np.where(cap > 0, np.maximum(d, under), d), parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; front = -n[:, 1]; _, cup = ear(s); on = smooth(.006, .0, parts['earL'] - parts['head']); near = lambda k, w=.008: smooth(w, 0, parts[k]); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2)
    muzzle = np.exp(-(((ax) / .050) ** 4 + ((z - 1.396) / .042) ** 4)) * smooth(.030, -.020, y); chin = smooth(1.385, 1.362, z) * smooth(.05, .01, y) * (z > 1.32) * smooth(.075, .05, ax); bib = np.exp(-(((z - 1.215 - .9 * ax) / .030) ** 2)) * smooth(.115, .085, ax) * (front > .2) * (z > 1.1); pale = np.clip(np.maximum.reduce([muzzle, chin, bib * .9]), 0, 1); brow = np.exp(-(((ax - .058) / .022) ** 2 + ((z - 1.512) / .011) ** 2)) * (y < .06)
    brown, dark, gold, cream = np.array([.185, .088, .036]), np.array([.060, .028, .013]), np.array([.34, .175, .070]), np.array([.50, .345, .195]); c = brown * (1 + .20 * noise(v, .060, 1) + .14 * noise(v, .016, 2))[:, None]; tips = np.clip(smooth(1.0, 1.35, z) * .45 + .30 * noise(v, .05, 5), 0, 1) * .6; c = c * (1 - tips[:, None]) + gold * tips[:, None]; c = c * (1 - brow[:, None] * .5) + gold * brow[:, None] * .5; c = c * (1 - pale[:, None]) + cream * (1 + .08 * noise(v, .02, 3))[:, None] * pale[:, None]
    paws = np.clip(np.maximum(near('handL', .012), near('footL', .012)), 0, 1); c = c * (1 - paws[:, None] * .62) + dark * paws[:, None] * .62; inner = on * smooth(.010, .002, cup) * (front > 0); c = c * (1 - inner[:, None] * .7) + np.array([.36, .22, .13]) * inner[:, None] * .7; round_ = np.exp(-((eye - BALL * 1.35) / .010) ** 2) * (1 - pale); c = c * (1 - round_[:, None] * .5) + dark * round_[:, None] * .5
    nose = np.exp(-((ax / .0265) ** 6 + ((z - 1.4245) / .0175) ** 6)) * smooth(-.070, -.078, y); c = c * (1 - nose[:, None]) + np.array([.016, .012, .011]) * nose[:, None]; split = np.exp(-(ax / .0032) ** 2) * smooth(1.372, 1.380, z) * smooth(1.412, 1.404, z) * (y < -.05); c = c * (1 - split[:, None] * .8) + dark * .5 * split[:, None] * .8; lip = z - line_of(ax); q = (np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1) * GAP; deep = smooth(.0010, -.0020, q) * (y < .04); c = c * (1 - deep[:, None]) + np.array([.19, .035, .034]) * deep[:, None]; edge = np.exp(-((q - .0012) / .0022) ** 2) * (y < .03); c = c * (1 - edge[:, None] * .75) + np.array([.030, .017, .013]) * edge[:, None] * .75; lid = np.exp(-((eye - BALL * 1.06) / .0040) ** 2); c = c * (1 - lid[:, None] * .9) + np.array([.018, .012, .010]) * lid[:, None] * .9
    # How long its hair is, and which way it lies.
    under = smooth(.020, .004, np.abs(hat(ax, y, z) - .955) * .165) * smooth(-.006, .004, z - rim_of(y)) * (1 - on); hair = np.full(len(v), .030); hair = hair + .008 * np.exp(-(((z - 1.40) / .05) ** 2 + ((ax - .11) / .04) ** 2)) + .005 * (front > .3) * (z < 1.1) * (z > .85); limb = np.clip(np.maximum.reduce([near('foreL') * .32, near('shinL') * .30, near('handL', .012) * .72, near('footL', .012) * .62]), 0, 1); hair *= 1 - limb; face = smooth(.075, .0, y) * (z > 1.32) * smooth(.13, .10, ax); hair *= 1 - .60 * face; hair *= 1 - .52 * muzzle; hair = hair * (1 - on) + .0135 * on; hair *= 1 - .35 * inner; hair *= (1 - nose) * (1 - deep) * (1 - .85 * split) * (1 - under); hair *= 1 - .88 * np.exp(-(np.maximum(q, 0) / .0060) ** 2) * (y < .02); hair *= smooth(BALL * 1.08, BALL * 1.75, eye) * .85 + .15 * (eye > BALL * 1.12); hair *= 1 - .75 * np.exp(-(np.maximum(np.sqrt(ax ** 2 + (y + .0935) ** 2 + (z - 1.424) ** 2) - .026, 0) / .008) ** 2)
    comb = np.stack([x * .9, .35 + 0 * z, -1.0 + 0 * z], 1); on_face = smooth(1.33, 1.37, z)[:, None] * (1 - on[:, None]); comb = comb * (1 - on_face) + np.stack([x * 7.0, .85 + 0 * z, (z - 1.415) * 6.5], 1) * on_face; comb = comb * (1 - on[:, None]) + np.stack([np.sign(x) * .35, .1 + 0 * z, 1.0 + 0 * z], 1) * on[:, None]
    J = {k: np.array(p) for k, p in JOINTS.items()}
    for a, b, k in (('armL', 'foreL', 'armL'), ('foreL', 'handL', 'foreL'), ('foreL', 'handL', 'handL'), ('legL', 'shinL', 'legL'), ('shinL', 'footL', 'shinL')): w = J[b] - J[a]; w = w / np.linalg.norm(w); m = near(k, .010)[:, None]; comb = comb * (1 - m) + (np.stack([np.sign(x) * w[0], w[1] + 0 * z, w[2] + 0 * z], 1) + np.array([0, 0, -.35])) * m
    toe = near('footL', .010)[:, None]; comb = comb * (1 - toe) + np.array([0, -1, -.25]) * toe; swirl = np.stack([noise(v, .085, 21), noise(v, .085, 22), noise(v, .085, 23)], 1) * .22; rough = np.where(nose > .4, .26, np.where(deep > .4, .22, .78)); return np.clip(c, 0, 1), rough, np.concatenate([comb + swirl, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Dark brown, and lively."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(3); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I, U = 1.02, .68; t = np.clip((r - U) / (I - U), 0, 1); fibre = ring(120, 1) * .5 + ring(300, 1) * .5
    c = (np.array([.115, .046, .016]) * (1 - t[..., None]) + np.array([.035, .014, .007]) * t[..., None]) * np.clip(1 + fibre * .35 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((r - U + .02) / .05, 0, 1)[..., None] + .0025; e = np.clip((r - I + .03) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.10, .07, .055]) * e * .6; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def helmet(b):
    """A cream one with a red stripe, a leather edge, and rings where its ears come through. Goggles are pushed up on it."""
    shell, stripe, leather, steel, glass = paint(WORK, 'helmet', (.74, .64, .46), .16), paint(WORK, 'stripe', (.50, .030, .022), .16), paint(WORK, 'leather', (.115, .048, .020), .55), paint(WORK, 'steel', (.72, .70, .66), .22, 1.0), paint(WORK, 'goggle', (.42, .30, .14), .04, 0, .42); m = bmesh.new(); cols, rows, out = 72, 22, []
    def at(a, t, k=1.0): d = Vector((math.sin(a) * math.sin(t), -math.cos(a) * math.sin(t), math.cos(t))); return Vector((HAT[i] + d[i] * SIZE[i] * k for i in range(3)))
    def low(a):
        lo, hi = .3, 2.6
        for _ in range(26):
            t = (lo + hi) / 2; p = at(a, t); lo, hi = (t, hi) if p.z > rim_of(p.y) else (lo, t)
        return lo
    angles = [2 * math.pi * i / cols for i in range(cols)]; ends = [low(a) for a in angles]; top = m.verts.new(at(0, 0)); g = [[m.verts.new(at(a, e * j / rows, 1 + .012 * math.exp(-((rows - j) / 1.2) ** 2))) for a, e in zip(angles, ends)] for j in range(1, rows + 1)]; g += [[m.verts.new(at(a, e, .945)) for a, e in zip(angles, ends)]]
    for i in range(cols):
        q = (i + 1) % cols; fs = [m.faces.new((top, g[0][i], g[0][q]))] + [m.faces.new((g[j][i], g[j + 1][i], g[j + 1][q], g[j][q])) for j in range(rows)]
    me = b.add('helmet', m, shell, 'head'); mod = me.modifiers.new('n', 'WEIGHTED_NORMAL'); mod.keep_sharp = True
    def tube(name, path, r, mat, flat=1.0, closed=True, up=Vector((0, 0, 1))):
        m = bmesh.new(); n, k = len(path), 10; rows_ = []
        for i, p in enumerate(path): d = (path[(i + 1) % n if closed else min(i + 1, n - 1)] - path[(i - 1) % n if closed else max(i - 1, 0)]).normalized(); w = (up - d * up.dot(d)).normalized(); o = d.cross(w); rows_.append([m.verts.new(p + w * math.cos(q) * r + o * math.sin(q) * r * flat) for q in np.linspace(0, 2 * math.pi, k, endpoint=False)])
        for i in range(n if closed else n - 1): [m.faces.new((rows_[i][j], rows_[(i + 1) % n][j], rows_[(i + 1) % n][(j + 1) % k], rows_[i][(j + 1) % k])) for j in range(k)]
        if not closed: m.faces.new(rows_[0][::-1]); m.faces.new(rows_[-1])
        bmesh.ops.recalc_face_normals(m, faces=m.faces)
        if m.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
        return b.add(name, m, mat, 'head')
    m = bmesh.new()  # A stripe from its forehead to its neck, with a thin line on both sides.
    for x0, x1 in ((-.021, .021), (-.033, -.027), (.027, .033)):
        rows_ = []
        for f in np.linspace(-2.1, 2.1, 90):
            row = [Vector((x, HAT[1] - math.sin(f) * SIZE[1] * 1.006 * (c := math.sqrt(1 - (x / SIZE[0]) ** 2)), HAT[2] + math.cos(f) * SIZE[2] * 1.006 * c)) for x in np.linspace(x0, x1, 5)]
            if row[2].z > rim_of(row[2].y): rows_.append([m.verts.new(p) for p in row])
        [m.faces.new((a[k], a[k + 1], c_[k + 1], c_[k])) for a, c_ in zip(rows_, rows_[1:]) for k in range(4)]
    q = b.add('stripes', m, stripe, 'head')
    if sum(p.normal.dot(p.center - Vector(HAT)) for p in q.data.polygons) < 0: q.data.flip_normals()
    tube('edge', [at(a, e, 1.006) for a, e in zip(angles, ends)], .0085, leather, .75)
    for sx in (1, -1):
        ring = [Vector((sx * .137, .150, 1.590)) + Vector((sx * .72, 0, .69)) * -.016 + (Vector((sx * -.69, 0, .72)) * math.cos(a) * .054 + Vector((0, 1, 0)) * math.sin(a) * .034) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]; tube('ring', ring, .0065, leather)
        side = [Vector((sx * x_, y_, z_)) for x_, y_, z_ in ((.168, .125, 1.470), (.163, .108, 1.430), (.140, .085, 1.385), (.100, .066, 1.352), (.050, .054, 1.334), (.0, .052, 1.329))]; tube('strap', [Vector(q) for q in np.array([[np.interp(t, np.linspace(0, 1, 6), [p[i] for p in side]) for i in range(3)] for t in np.linspace(0, 1, 18)])], .0085, leather, .30, False, Vector((0, 1, .2)))
        # Goggles: a rim of steel, a leather cup and yellow glass.
        c = at(sx * .27, .80, 1.09); look = (c - Vector(HAT)).normalized(); look.z *= .55; look.normalize(); u = look.cross(Vector((0, 0, 1))).normalized(); w = u.cross(look); circle = lambda r, f: [c + u * math.cos(a) * r * 1.12 + w * math.sin(a) * r + look * f for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]; tube('rim', circle(.032, .010), .0052, steel); tube('cup', circle(.033, -.003), .0098, leather, 1.2); m = bmesh.new(); vs = [m.verts.new(p) for p in circle(.031, .011)]; mid = m.verts.new(c + look * .017); [m.faces.new((vs[i], vs[(i + 1) % 32], mid)) for i in range(32)]; q = b.add('glass', m, glass, 'head')
        if sum(p.normal.dot(look) for p in q.data.polygons) < 0: q.data.flip_normals()
    band = [at(a, .80 + .36 * abs(math.sin(a / 2)) ** 1.5, 1.022) for a in np.linspace(.47, 2 * math.pi - .47, 46)]; tube('band', band, .0125, leather, .22, False); tube('bridge', [at(a, .80, 1.09) for a in np.linspace(-.10, .10, 5)], .0055, leather, 1, False)


def scarf(b):
    """Knitted, twice round its neck, with two long ends behind it."""
    src = FOUND / 'knitted_fleece'; pick = lambda k: next(iter(src.glob(f'{k}.*'))); im = np.asarray(Image.open(pick('Diffuse')).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float) / 255; g = im.mean(2); g = g / g.mean(); stripes = (np.mod(np.arange(512) / 512 * 4, 1) < .62)[:, None]; dye = np.where(stripes[..., None], np.array([.10, .30, .46]), np.array([.93, .88, .74])); Image.fromarray((np.clip(dye * g[..., None], 0, 1) * 255).astype(np.uint8)).save(WORK / 'scarf.png'); Image.open(pick('nor_gl')).convert('RGB').resize((512, 512), Image.LANCZOS).save(WORK / 'scarf-normal.png'); mat = paint(WORK, 'scarf', rough=.92, colour='scarf.png', normal='scarf-normal.png')
    def band(m, uv, path, up, wide, thick, rep, closed=False):
        n, k = len(path), 14; rows = []
        for i, p in enumerate(path): d = (path[(i + 1) % n if closed else min(i + 1, n - 1)] - path[(i - 1) % n if closed else max(i - 1, 0)]).normalized(); w = (up - d * up.dot(d)).normalized(); o = d.cross(w); rows.append([m.verts.new(p + w * (math.cos(a) * wide) + o * (math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) * thick)) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)])
        for i in range(n if closed else n - 1):
            for j in range(k): f = m.faces.new((rows[i][j], rows[(i + 1) % n][j], rows[(i + 1) % n][(j + 1) % k], rows[i][(j + 1) % k])); [setattr(l[uv], 'uv', (q[1] / k * 1.3, q[0] / n * rep)) for l, q in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))]
        if not closed: m.faces.new(rows[-1]); m.faces.new(rows[0][::-1])
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); at = lambda t, r, z, lean: Vector((math.sin(t) * r, .192 - math.cos(t) * r * .98, z - lean * math.cos(t))); turns = np.linspace(0, 2 * math.pi, 44, endpoint=False)
    band(m, uv, [at(t, .152 + .004 * math.sin(3 * t), 1.262, .026) for t in turns], Vector((0, 0, 1)), .034, .022, 5, True); band(m, uv, [at(t, .143 + .004 * math.sin(2 * t + 1), 1.304, .020) for t in turns], Vector((0, 0, 1)), .030, .021, 5, True); bmesh.ops.recalc_face_normals(m, faces=m.faces); o = b.add('scarf', m, mat); up_ = smooth(1.25, 1.33, np.array([v.co.z for v in o.data.vertices])); ga, gb = o.vertex_groups.new(name='chest'), o.vertex_groups.new(name='neck'); [(ga.add([i], float(1 - w), 'REPLACE'), gb.add([i], float(w), 'REPLACE')) for i, w in enumerate(up_)]
    for k, sx, tip in (('A', 1, (.060, .455, 1.010)), ('B', -1, (.055, .465, .960))):
        a0, a1 = Vector(JOINTS[f'scarf{k}0']), Vector(JOINTS[f'scarf{k}1']); end = Vector((sx * tip[0], tip[1], tip[2])); path = [a0.lerp(a1, t) if t < 1 else a1.lerp(end, t - 1) for t in np.linspace(-.25, 2, 24)]; path = [Vector(np.mean([path[max(0, min(23, i + q))][:] for q in (-2, -1, 0, 1, 2)], 0)) for i in range(24)]; m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); band(m, uv, path, Vector((1, 0, 0)), .038, .0085, 4); r = np.random.default_rng(4)
        for i in range(11): c = path[-1] + Vector(((i / 10 - .5) * .070, .002 * r.normal(), 0)); band(m, uv, [c, c + Vector((r.normal() * .003, .004, -.020)), c + Vector((r.normal() * .006, .010, -.042))], Vector((1, 0, 0)), .0032, .0032, .3)
        bmesh.ops.recalc_face_normals(m, faces=m.faces); o = b.add(f'end{k}', m, mat); d = (a1 - a0).normalized(); w = smooth(-.03, .03, np.array([(v.co - a1).dot(d) for v in o.data.vertices])); ga, gb = o.vertex_groups.new(name=f'scarf{k}0'), o.vertex_groups.new(name=f'scarf{k}1'); [(ga.add([i], float(1 - q), 'REPLACE'), gb.add([i], float(q), 'REPLACE')) for i, q in enumerate(w)]


def main():
    b = Body('bear', WORK, JOINTS, UP, shape, skin, (-.395, -.365, .270), (.395, .460, 1.680), STEP, 11000, 1024, {'': .020, 'hips': .055, 'chest': .050, 'neck': .040, 'head': .030, 'legL': .034, 'shinL': .016, 'footL': .014}, (('foreL', 'armL', .030), ('handL', 'foreL', .022), ('shinL', 'legL', .034), ('footL', 'shinL', .022)))
    x, y, z = b.w.T; ax = np.abs(x); lip = z - line_of(ax); front = smooth(.035, -.010, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.004, -.004, lip); zero = x * 0
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .016) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .034) ** 2) * front * np.clip(1 - (ax / (WIDE * 1.4)) ** 2, 0, 1); b.key('open', np.stack([zero, fall * .005, -fall * .020], 1)); cheek = np.exp(-(((ax - .054) / .026) ** 2 + ((z - 1.386) / .024) ** 2)) * front; b.key('smile', np.stack([np.sign(x) * cheek * .007, cheek * .003, cheek * .0135], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.060, .030, .016), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=16, upper=(57, 158), lower=(-54, -158)) for k in 'LR']
    ivory = paint(WORK, 'teeth', (.78, .72, .58), .24); m = bmesh.new()  # A few small teeth at the top, and a tongue.
    for i in range(6): sx = i - 2.5; bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=.0034, radius2=.0020, depth=.0085, matrix=Matrix.Translation((sx * .0088, -.054 + abs(sx) * .0045, 1.3775 + .0006 * sx * sx)) @ Matrix.Rotation(math.pi, 4, 'X'))
    b.add('teeth', m, ivory, 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation((0, -.012, 1.3590)) @ Matrix.Diagonal((.026, .046, .0075, 1))); b.add('tongue', m, paint(WORK, 'tongue', (.50, .13, .13), .3), 'jaw')
    claw = paint(WORK, 'claw', (.035, .026, .020), .32); m, m2 = bmesh.new(), {k: bmesh.new() for k in ('footL', 'footR', 'handL', 'handR')}; m.free()
    for sx, s_ in ((1, 'L'), (-1, 'R')):
        for k in range(4):
            p = Matrix.Translation((sx * (.139 + (k - 1.5) * .0265), -.140 + abs(k - 1.5) * .008, .324)) @ Matrix.Rotation(math.radians(108), 4, 'X'); bmesh.ops.create_cone(m2[f'foot{s_}'], cap_ends=True, segments=8, radius1=.0056, radius2=.0012, depth=.024, matrix=p); p = Matrix.Translation((sx * (.286 + (k - 1.5) * .0235), -.327 + abs(k - 1.5) * .003, .895)) @ Matrix.Rotation(math.radians(160), 4, 'X'); bmesh.ops.create_cone(m2[f'hand{s_}'], cap_ends=True, segments=8, radius1=.0046, radius2=.0012, depth=.018, matrix=p)
    for k, q in m2.items(): b.add(f'claws-{k}', q, claw, k)
    helmet(b); scarf(b); b.save(OUT)


main()
