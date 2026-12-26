"""A young rabbit who travels: python3 studio/shots/bunny.py <out.glb> [--step=.0022]
It stands on its hind legs, and is as tall as a chair up to the tips of its ears. A knitted scarf, whiskers, and two front teeth."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'bunny'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0022))
EYE, BALL = np.array([.0478, -.0465, .4445]), .0172
EAR = ((.030, .020, .492), (.066, .052, .735)); LOOK = (.28, -1, .05)
JOINTS = {
    'hips': (0, .015, .120), 'chest': (0, .008, .245), 'neck': (0, .004, .345), 'head': (0, .004, .392), 'jaw': (0, -.030, .392), 'earL0': (.031, .021, .498), 'earL1': (.043, .032, .580), 'earL2': (.055, .043, .660), 'tail': (0, .100, .110),
    'legL': (.066, .020, .110), 'footL': (.074, .038, .030), 'toesL': (.080, -.055, .018), 'armL': (.056, -.004, .305), 'foreL': (.092, -.022, .238), 'handL': (.086, -.076, .222), 'scarfA0': (.030, -.072, .318), 'scarfA1': (.038, -.092, .262), 'scarfB0': (.012, -.076, .316), 'scarfB1': (.006, -.096, .250),
}
UP = {'chest': 'hips', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'earL2': 'earL1', 'tail': 'hips', 'legL': 'hips', 'footL': 'legL', 'toesL': 'footL', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'scarfA0': 'chest', 'scarfA1': 'scarfA0', 'scarfB0': 'chest', 'scarfB1': 'scarfB0', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
#: Its mouth, a little open: how wide, how high, and where it shuts.
WIDE, GAP = .0205, .0052
def line_of(ax): return .3885 + 9 * ax ** 2


def ear(s):
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0345 * np.clip(np.sin(math.pi * np.clip(t * .90 + .085, 0, 1)), 0, 1) ** .72; q = np.abs(u) / np.maximum(wide, 1e-3); bend = .017 * np.clip(q, 0, 1.3) ** 2 - .006; mid = f - bend * np.clip(1.15 - t, .15, 1); thick = .0052 * (1.25 - .7 * np.clip(t, 0, 1)) * np.clip(1.18 - .55 * q ** 2, .28, 1)
    side = (np.abs(u) - wide); over = np.maximum(-t, t - .985) * long; return smax(smax(np.abs(mid) - thick, side, .004), over, .004), u, f, t, wide, mid


def shape(P):
    s = Space(P); ax, y, z = s.ax, s.y, s.z; parts = {}; J = {k: np.array(v) for k, v in JOINTS.items()}
    parts['hips'] = smin(s.ball((0, .020, .128), (.096, .092, .104)), s.ball((0, -.018, .150), (.082, .078, .088)), .03); parts['chest'] = s.bone((0, .010, .215), (0, .004, .318), .080, .058); parts['neck'] = s.bone((0, .004, .325), (0, .002, .398), .054, .050)
    head = smin(s.ball((0, .006, .445), (.062, .074, .060)), s.ball((0, -.040, .428), (.049, .056, .046)), .03); head = smin(head, s.ball((0, -.074, .409), (.0315, .037, .029)), .026); head = smin(head, s.ball((.026, -.062, .400), (.026, .033, .024)), .018); head = smin(head, s.ball((0, -.066, .383), (.021, .032, .015)), .014); head = smin(head, s.ball(EYE + np.array([.000, .004, .001]), BALL * 1.20), .020)
    head = smin(head, s.ball((0, -.1085, .4185), (.0095, .0065, .0070)), .007); parts['head'] = head; e, u, f, t, wide, mid = ear(s)
    for k, (a, b) in enumerate(((-.2, .36), (.36, .68), (.68, 1.2))): parts[f'earL{k}'] = np.maximum(e, np.maximum(a - t, t - b) * .25)
    parts['tail'] = s.ball((0, .118, .112), (.034, .032, .034)); parts['legL'] = smin(s.ball((.062, .012, .102), (.050, .078, .074)), s.bone((.070, .046, .088), JOINTS['footL'], .034, .021), .02)
    parts['footL'] = s.ball((.076, .000, .0205), (.0255, .070, .0205)); parts['toesL'] = s.ball((.080, -.076, .0185), (.0275, .042, .0185))
    for k in (-1, 0, 1): parts['toesL'] = smin(parts['toesL'], s.ball((.080 + k * .0145, -.108 + abs(k) * .007, .0150), (.0092, .0165, .0125)), .005)
    parts['armL'] = s.bone(J['armL'], J['foreL'], .0265, .0185); parts['foreL'] = s.bone(J['foreL'], J['handL'], .0190, .0155); hand = s.ball(J['handL'] + (0, -.010, -.002), (.0170, .0195, .0150))
    for k in (-1, 0, 1): hand = smin(hand, s.ball(J['handL'] + (k * .0098, -.0245 + abs(k) * .003, -.005), (.0066, .0095, .0074)), .004)
    parts['handL'] = hand; d = smin(parts['hips'], parts['chest'], .05); d = smin(d, parts['neck'], .035); d = smin(d, parts['head'], .030); d = smin(d, e, .012); d = smin(d, parts['tail'], .010); leg = smin(smin(parts['legL'], parts['footL'], .020), parts['toesL'], .012); d = smin(d, leg, .022); d = smin(d, smin(smin(parts['armL'], parts['foreL'], .010), parts['handL'], .010), .020)
    d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.062), .004)
    # Nostrils like commas, the split below them, and a mouth that knows how to shut.
    d = d + .0030 * np.exp(-(((ax - .0062) / .0022) ** 2 + ((z - .4172 + (ax - .006) * .5) / .0017) ** 2)) * (y < -.095); d = d + .0036 * np.exp(-(ax / .0013) ** 2) * smooth(.386, .394, z) * smooth(.414, .409, z) * (y < -.08)
    lip = z - line_of(ax); inside = np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1; d = smax(d, -np.where(y < -.03, np.maximum(inside * GAP, -(d + .030)), .05), .0018); return d, parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); e, u, f, t, wide, mid = ear(s); hood = smooth(.004, .0, np.minimum.reduce([parts[f'earL{k}'] for k in range(3)]) - parts['head']) * (t > .02); front = -n[:, 1]
    belly = smooth(.05, .55, front - .4 * np.abs(n[:, 0])) * smooth(.085, .055, ax) * smooth(.375, .345, z) * smooth(.02, .07, z); bib = np.exp(-(((z - .352) / .040) ** 2 + (ax / .046) ** 2)) * (front > .1); muzzle = np.exp(-(((ax - .012) / .024) ** 2 + ((z - .393) / .019) ** 2)) * smooth(-.055, -.085, y); chin = smooth(.396, .380, z) * smooth(-.02, -.05, y) * (z > .33); pale = np.clip(np.maximum.reduce([belly, bib, muzzle * .95, chin, smooth(.02, -.004, parts['tail'] - parts['hips']) * (n[:, 1] > -.6)]), 0, 1); ring = np.exp(-((np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.30) / .0060) ** 2)
    brown, dark, cream = np.array([.300, .165, .078]), np.array([.075, .042, .024]), np.array([.66, .55, .42]); c = brown * (1 + .16 * noise(v, .030, 1) + .16 * noise(v, .008, 2))[:, None]; back = smooth(-.02, .06, y) * smooth(.08, .3, z) * (1 - hood) * .32 + smooth(.450, .500, z) * .22 * (1 - hood); c = c * (1 - back[:, None]) + dark * back[:, None]; warm = np.exp(-(((z - .372) / .03) ** 2)) * smooth(0, .05, y); c = c * (1 - warm[:, None] * .5) + np.array([.42, .20, .07]) * warm[:, None] * .5
    c = c * (1 - ring[:, None] * .65) + cream * ring[:, None] * .65; c = c * (1 - pale[:, None]) + cream * (1 + .06 * noise(v, .01, 3))[:, None] * pale[:, None]; paws = np.maximum(smooth(.006, .0, parts['handL']), smooth(.004, .0, parts['toesL'])); c = c * (1 - paws[:, None] * .55) + np.array([.50, .36, .22]) * paws[:, None] * .55
    # Inside its ears one sees the skin, with the sun behind it.
    inner = hood * smooth(.0006, .0030, mid) * smooth(1.0, .74, np.abs(u) / np.maximum(wide, 1e-3)); c = c * (1 - inner[:, None]) + np.array([.62, .30, .23]) * (1 + .10 * noise(v, .012, 7))[:, None] * inner[:, None]; rim = hood * smooth(.80, 1.0, np.abs(u) / np.maximum(wide, 1e-3)) * (1 - inner); c = c * (1 - rim[:, None] * .5) + dark * rim[:, None] * .5; tip = hood * smooth(.80, .98, t) * (1 - inner); c = c * (1 - tip[:, None] * .7) + dark * .8 * tip[:, None] * .7
    nose = np.exp(-(((ax) / .0098) ** 4 + ((z - .4185) / .0068) ** 4)) * (y < -.098); c = c * (1 - nose[:, None]) + np.array([.46, .17, .145]) * nose[:, None]; lip = z - line_of(ax); q = (np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1) * GAP; deep = smooth(.0004, -.0010, q) * (y < -.03); c = c * (1 - deep[:, None]) + np.array([.17, .030, .030]) * deep[:, None]; lid = np.exp(-((np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05) / .0022) ** 2); c = c * (1 - lid[:, None] * .85) + np.array([.030, .018, .014]) * lid[:, None] * .85
    # How long its hair is, and which way it lies: away from its nose, down its body, up its ears.
    hair = .0165 + .0055 * belly + .006 * np.exp(-((z - .335) / .03) ** 2) - .0065 * smooth(.40, .46, z) - .0085 * smooth(-.045, -.085, y) * smooth(.36, .39, z); hair = np.where(smooth(.02, -.004, parts['tail'] - parts['hips']) > .5, .026, hair); limb = np.maximum.reduce([smooth(.006, .0, parts['foreL']), smooth(.006, 0, parts['handL']), smooth(.006, 0, parts['toesL']), smooth(.004, 0, parts['footL'])]); hair = hair * (1 - .62 * limb); hair = hair * (1 - hood) + .0062 * hood; hair *= (1 - inner * .90) * (1 - nose) * (1 - deep) * (1 - np.clip(ring * 1.0 * (np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) < BALL * 1.32), 0, 1) * .75) * (1 - lid); hair *= 1 - .8 * smooth(.012, .0, z); hair *= 1 - .85 * np.exp(-(np.maximum(q, 0) / .0032) ** 2) * (y < -.05); hair *= 1 - .6 * np.exp(-((np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.1) / .006) ** 2)
    sx = np.sign(x); comb = np.stack([x * 1.5, .30 + 0 * z, -1.0 + 0 * z], 1); face = smooth(.375, .405, z)[:, None] * (1 - hood[:, None]); comb = comb * (1 - face) + np.stack([x * 6.0, .9 + 0 * z, (z - .425) * 7.0], 1) * 1.0 * face; a = np.array(EAR[1]) - np.array(EAR[0]); a /= np.linalg.norm(a); comb = comb * (1 - hood[:, None]) + np.stack([a[0] * sx, a[1] + 0 * z, a[2] + 0 * z], 1) * hood[:, None]; toe = smooth(.004, 0, np.minimum(parts['footL'], parts['toesL']))[:, None]; comb = comb * (1 - toe) + np.array([0, -1, -.15]) * toe
    fore = smooth(.004, 0, np.minimum(parts['foreL'], parts['handL']))[:, None]; comb = comb * (1 - fore) + np.array([0, -1, -.3]) * fore; bob = smooth(.02, -.004, parts['tail'] - parts['hips'])[:, None]; comb = comb * (1 - bob) + np.stack([x * 4, .6 + 0 * z, .7 + 0 * z], 1) * bob; swirl = np.stack([noise(v, .045, 21), noise(v, .045, 22), noise(v, .045, 23)], 1) * .16; rough = np.where(nose > .4, .28, np.where(deep > .4, .2, .75)); return np.clip(c, 0, 1), rough, np.concatenate([comb + swirl, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Nearly black, with a warm brown ring that one only sees in the light."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(3); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I, U = 1.02, .70; t = np.clip((r - U) / (I - U), 0, 1); fibre = ring(120, 1) * .5 + ring(300, 1) * .5
    c = (np.array([.085, .034, .012]) * (1 - t[..., None]) + np.array([.030, .012, .006]) * t[..., None]) * np.clip(1 + fibre * .35 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((r - U + .02) / .05, 0, 1)[..., None] + .0025; e = np.clip((r - I + .03) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.10, .07, .055]) * e * .6; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def scarf(b):
    """Knitted, twice round its neck, with two ends that hang down in front and swing."""
    src = FOUND / 'knitted_fleece'; pick = lambda k: next(iter(src.glob(f'{k}.*'))); im = np.asarray(Image.open(pick('Diffuse')).convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float) / 255; g = im.mean(2); g = g / g.mean(); stripes = (np.mod(np.arange(512) / 512 * 4, 1) < .5)[:, None]; dye = np.where(stripes[..., None], np.array([.80, .15, .10]), np.array([.93, .84, .66])); Image.fromarray((np.clip(dye * g[..., None], 0, 1) * 255).astype(np.uint8)).save(WORK / 'scarf.png'); Image.open(pick('nor_gl')).convert('RGB').resize((512, 512), Image.LANCZOS).save(WORK / 'scarf-normal.png'); mat = paint(WORK, 'scarf', rough=.92, colour='scarf.png', normal='scarf-normal.png')
    def band(m, uv, path, ups, wide, thick, rep, closed=False):
        n, k = len(path), 14; rows = []
        for i, p in enumerate(path):
            d = (path[(i + 1) % n if closed else min(i + 1, n - 1)] - path[(i - 1) % n if closed else max(i - 1, 0)]).normalized(); w = ups[i] if isinstance(ups, list) else ups; w = (w - d * w.dot(d)).normalized(); o = d.cross(w); sw = wide[i] if hasattr(wide, '__len__') else wide; rows.append([m.verts.new(p + w * (math.cos(a) * sw) + o * (math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) * thick)) for a in np.linspace(0, 2 * math.pi, k, endpoint=False)])
        for i in range(n if closed else n - 1):
            for j in range(k):
                f = m.faces.new((rows[i][j], rows[(i + 1) % n][j], rows[(i + 1) % n][(j + 1) % k], rows[i][(j + 1) % k])); [setattr(l[uv], 'uv', (q[1] / k * 1.0, q[0] / n * rep)) for l, q in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)))]
        if not closed: m.faces.new(rows[-1]); m.faces.new(rows[0][::-1])
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); at = lambda t, r, z, lean: Vector((math.sin(t) * r * 1.02, -math.cos(t) * r * 1.0 + .002, z - lean * math.cos(t)))
    band(m, uv, [at(t, .0735 + .002 * math.sin(3 * t), .336, .013) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], Vector((0, 0, 1)), .0170, .0105, 3, True); band(m, uv, [at(t, .0700 + .002 * math.sin(2 * t + 1), .3575, .010) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)], Vector((0, 0, 1)), .0150, .0100, 3, True); bmesh.ops.recalc_face_normals(m, faces=m.faces); b.add('scarf', m, mat, weights=None); q = b.skin.id_data; o = bpy.data.objects['scarf']; co = np.array([v.co[:] for v in o.data.vertices]); up_ = smooth(.330, .372, co[:, 2]); [o.vertex_groups.new(name=k).add([i], float(w), 'REPLACE') for k, ws in (('chest', 1 - up_), ('neck', up_)) for i, w in enumerate(ws) if False]; ga, gb = o.vertex_groups.new(name='chest'), o.vertex_groups.new(name='neck'); [(ga.add([i], float(1 - w), 'REPLACE'), gb.add([i], float(w), 'REPLACE')) for i, w in enumerate(up_)]
    for k, (x0, x1, y1, z1) in (('A', (.020, .043, -.108, .205)), ('B', (.008, -.012, -.110, .180))):
        m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); p = [Vector((x0 + (x1 - x0) * t, -.0790 + (y1 + .0790) * t ** .8 - .006 * math.sin(math.pi * t), .331 + (z1 - .331) * t)) for t in np.linspace(0, 1, 16)]; band(m, uv, p, Vector((1, .25, 0)), .0195, .0052, 1.6)
        r = np.random.default_rng(4)
        for i in range(9):  # A fringe.
            c = p[-1] + Vector(((i / 8 - .5) * .036, .001 * r.normal(), 0)); band(m, uv, [c, c + Vector((r.normal() * .0015, r.normal() * .0015, -.010)), c + Vector((r.normal() * .003, r.normal() * .002, -.021))], Vector((1, 0, 0)), .0017, .0017, .2)
        bmesh.ops.recalc_face_normals(m, faces=m.faces); co = None; o = b.add(f'end{k}', m, mat); z = np.array([v.co.z for v in o.data.vertices]); w = smooth(.292, .235, z); ga, gb = o.vertex_groups.new(name=f'scarf{k}0'), o.vertex_groups.new(name=f'scarf{k}1'); [(ga.add([i], float(1 - q), 'REPLACE'), gb.add([i], float(q), 'REPLACE')) for i, q in enumerate(w)]


def main():
    b = Body('bunny', WORK, JOINTS, UP, shape, skin, (-.150, -.140, -.004), (.150, .170, .765), STEP, 15000, 1024, {'': .010, 'hips': .030, 'chest': .026, 'neck': .020, 'head': .018, 'legL': .018}, (('foreL', 'armL', .012), ('handL', 'foreL', .010), ('footL', 'legL', .014), ('toesL', 'footL', .012), ('earL1', 'earL0', .020), ('earL2', 'earL1', .020)))
    x, y, z = b.w.T; ax = np.abs(x); lip = z - line_of(ax); front = smooth(-.035, -.065, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.002, -.002, lip); zero = x * 0
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .008) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .014) ** 2) * front * np.clip(1 - (ax / (WIDE * 1.4)) ** 2, 0, 1); b.key('open', np.stack([zero, fall * .002, -fall * .0085], 1)); cheek = np.exp(-(((ax - .024) / .013) ** 2 + ((z - .396) / .011) ** 2)) * front; b.key('smile', np.stack([np.sign(x) * cheek * .0035, cheek * .001, cheek * .0062], 1)); puff = np.exp(-(((ax - .012) / .012) ** 2 + ((z - .402) / .011) ** 2)) * smooth(-.075, -.100, y); b.key('sniff', np.stack([np.sign(x) * puff * .0016, -puff * .0014, puff * .0042], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.100, .056, .032), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=34, upper=(58, 158), lower=(-58, -158)) for k in 'LR']
    ivory = paint(WORK, 'teeth', (.78, .72, .58), .22); m = bmesh.new(); [bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((sx * .0031, -.0905, .3905)) @ Matrix.Rotation(math.radians(8), 4, 'X') @ Matrix.Diagonal((.0056, .0032, .0125, 1))) for sx in (1, -1)]; bmesh.ops.bevel(m, geom=list(m.edges), offset=.0011, segments=2, affect='EDGES'); b.add('teeth', m, ivory, 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation((0, -.070, .3832)) @ Matrix.Diagonal((.0125, .020, .0036, 1))); b.add('tongue', m, paint(WORK, 'tongue', (.50, .14, .13), .3), 'jaw')
    r = np.random.default_rng(9); m = bmesh.new()  # Whiskers.
    for sx in (1, -1):
        for i in range(13):
            row, k = i % 3, i // 3; p = Vector((sx * (.017 + .003 * k), -.094 + .006 * k, .4035 - .0052 * row)); d = Vector((sx * 1.0, -.30 + .16 * k + r.normal() * .06, .16 - .20 * row + r.normal() * .06)).normalized(); long = r.uniform(.052, .078); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .010 * t * t, -.014 * t * t)); w = .00042 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.55, .50, .44), .35), 'head'); scarf(b); b.save(OUT)


main()
