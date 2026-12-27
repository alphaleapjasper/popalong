"""The tortoise that does not stop: python3 studio/shots/tortoise.py <out.glb> [--step=.0024]
As large as a giant tortoise is when it is still young, and as old as it looks. Its shell is made of plates that grew ring by ring, one ring every year. Its nose points to -y."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'tortoise'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0024))
EYE, BALL = np.array([.0245, -.2900, .2605]), .0084
JOINTS = {'body': (0, .020, .150), 'neck0': (0, -.140, .150), 'neck1': (0, -.185, .175), 'neck2': (0, -.225, .210), 'head': (0, -.250, .238), 'jaw': (0, -.268, .2355), 'tail': (0, .185, .105),
          'armL': (.095, -.115, .125), 'foreL': (.128, -.150, .080), 'handL': (.122, -.160, .028), 'legL': (.090, .125, .115), 'shinL': (.115, .130, .070), 'footL': (.112, .140, .026)} | {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'neck0': 'body', 'neck1': 'neck0', 'neck2': 'neck1', 'head': 'neck2', 'jaw': 'head', 'tail': 'body', 'armL': 'body', 'foreL': 'armL', 'handL': 'foreL', 'legL': 'body', 'shinL': 'legL', 'footL': 'shinL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
WIDE, GAP = .0230, .0022
def line_of(ax, y): return .2370 + 9.0 * ax ** 2 - .10 * (y + .300)


#: The plates of its shell, seen from above on a flat sheet: five along its back, four on each side of them, and a rim of small ones.
CORE = [(0, -.140), (0, -.070), (0, .010), (0, .090), (0, .158)]; RIBS = [(.098, -.108), (.108, -.030), (.108, .050), (.092, .124)]


def plates(x, y, z):
    """For places on the shell: which plate it is, how far its edge is, and how far its middle is."""
    ax = np.abs(x); u, w = ax * (1 + .55 * smooth(.20, .10, z)), y * 1.0; P_ = np.stack([u, w], -1); C = np.array([(0, b) for a, b in CORE] + RIBS); d = np.sqrt(((P_[..., None, :] - C) ** 2).sum(-1)); weight = np.array([.0] * 5 + [.012] * 4); d = d - weight; i = d.argsort(-1); a, b = np.take_along_axis(d, i[..., :1], -1)[..., 0], np.take_along_axis(d, i[..., 1:2], -1)[..., 0]; near = C[i[..., 0]]; sel = i[..., 0]
    edge = (b - a) * .5; rim = z - (.128 + .012 * np.cos(y * 9)); angle = np.arctan2(y - .02, ax * 1.18); k = angle / (math.pi / 11); cell = np.abs(k - np.round(k - .5) - .5); low = rim < 0; edge = np.where(low, np.minimum((.5 - cell) * .040, -rim * .8), np.minimum(edge, rim * .8)); middle = np.where(low, np.abs(cell - .0) * .05 + np.abs(rim + .012), np.sqrt((u - near[..., 0]) ** 2 + (w - near[..., 1]) ** 2)); number = np.where(low, 20 + np.round(k), sel + 10 * (x < 0) * (sel > 4)); return number, np.maximum(edge, 0), middle


def shell(s):
    x, y, z = s.x, s.y, s.z; dome = s.ball((0, .020, .112), (.152, .205, .158)); under = -(z - (.098 + .020 * np.exp(-(((y - .02) / .215) ** 8)) * 0)); bulge = .010 * np.cos(np.clip((y + .02) / .078, -4, 4) * math.pi) * np.exp(-(x / .06) ** 2) * smooth(.18, .24, z)
    d = smax(dome - np.maximum(bulge, 0), under, .012); rim = smax(s.ball((0, .020, .104), (.166, .220, .040)), -(z - .078), .006); d = smin(d, rim, .014); return d


def shape(P):
    s = Space(np.stack(P)); ax, x, y, z = s.ax, s.x, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; top = shell(s); close = np.abs(top) < .02; groove = np.zeros_like(top)
    if close.any(): n_, e_, m_ = plates(x[close], y[close], z[close]); groove[close] = .0042 * np.exp(-(e_ / .0032) ** 2) - .0038 * smooth(.034, .0, m_) * (z[close] > .13) - .0010 * np.sin(m_ * 720) * smooth(.004, .010, e_) * smooth(.004, .012, m_)
    top = top + groove; parts['body'] = np.minimum(top, s.ball((0, .02, .110), (.140, .195, .045))); hole = smin(s.ball((0, -.205, .128), (.072, .070, .044)), s.ball((.105, -.165, .092), (.055, .075, .040)), .02); hole = np.minimum(hole, s.ball((.100, .175, .088), (.055, .070, .036))); carved = smax(top, -hole, .010); belly = s.ball((0, .020, .100), (.118, .172, .046)); plate = smax(belly, -(z - .062), .006)
    neck = np.minimum(np.minimum(s.bone(J['neck0'] + (0, .03, -.01), J['neck1'], .040, .0330), s.bone(J['neck1'], J['neck2'], .0330, .0275)), s.bone(J['neck2'], J['head'] + (0, .004, 0), .0275, .0265)); [parts.__setitem__(k, s.bone(np.array(a), np.array(b), r0, r1)) for k, a, b, r0, r1 in (('neck0', J['neck0'], J['neck1'], .040, .033), ('neck1', J['neck1'], J['neck2'], .033, .0275), ('neck2', J['neck2'], J['head'], .0275, .0265))]
    fold = .0016 * np.sin((y * .75 - z * .65) * 520 + 1.5 * np.sin(x * 60)) * smooth(-.265, -.240, y) * smooth(-.12, -.16, y); neck = neck + fold; head = smin(s.ball((0, -.266, .2530), (.0315, .0370, .0265)), s.ball((0, -.300, .2450), (.0225, .0250, .0185)), .016); head = smin(head, s.bone((0, -.262, .2320), (0, -.303, .2300), .0185, .0125), .008); head = smin(head, s.ball(EYE + (-.002, .002, .001), BALL * 1.30), .006); head = smin(head, s.ball((.018, -.262, .2400), (.0150, .0200, .0140)), .010); parts['head'] = head
    lump = .0030 * noise(np.stack([x, y, z], -1).reshape(-1, 3), .012, 77).reshape(x.shape) if x.size < 4e6 else 0
    parts['armL'] = s.bone(J['armL'], J['foreL'], .0400, .0310); parts['foreL'] = s.bone(J['foreL'], J['handL'], .0300, .0270); hand = smin(s.bone(J['handL'], (.120, -.166, .012), .0275, .0290), s.ball((.119, -.176, .012), (.0300, .0260, .0120)), .008); parts['handL'] = smax(hand, -(z - .0005), .003)
    parts['legL'] = s.bone(J['legL'], J['shinL'], .0420, .0310); parts['shinL'] = s.bone(J['shinL'], J['footL'], .0300, .0290); foot = smin(s.bone(J['footL'], (.112, .138, .012), .0290, .0305), s.ball((.112, .126, .012), (.0300, .0260, .0120)), .008); parts['footL'] = smax(foot, -(z - .0005), .003); parts['tail'] = s.bone((0, .170, .108), (0, .245, .062), .0180, .0060)
    front = smin(smin(parts['armL'], parts['foreL'], .014), parts['handL'], .010); hind = smin(smin(parts['legL'], parts['shinL'], .014), parts['footL'], .010); d = smin(np.minimum(carved, plate), neck, .003); d = smin(d, head, .012) if True else d; d = smin(d, front, .003); d = smin(d, hind, .003); d = smin(d, parts['tail'], .003); d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.05), .002)
    d = d + .0020 * np.exp(-(((ax - .0055) / .0016) ** 2 + ((z - .2530) / .0014) ** 2)) * (y < -.312); lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.272, np.maximum(inside, -(d + .012)), .05), .0010); return d, parts


def scales(v, size, seed):
    """Scales: cells as they come, each with its own shade and a dark line round it."""
    from scipy.spatial import cKDTree; r = np.random.default_rng(seed); lo, hi = v.min(0) - size, v.max(0) + size; n = int(np.prod((hi - lo) / size) * 1.6); p = r.uniform(lo, hi, (min(n, 900000), 3)); q, i = cKDTree(p).query(v, k=2); return (q[:, 1] - q[:, 0]) / size, r.uniform(0, 1, len(p))[i[:, 0]]


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); on = smooth(.0035, .0015, np.abs(shell(s))) * smooth(.004, .0, shell(s) - np.min([parts[k] for k in ('neck0', 'head', 'armL', 'legL', 'foreL', 'shinL', 'tail')], axis=0) - .003); on = np.maximum(on, ((z > .20) * (y > -.12) + (z > .125) * (y > -.150) * (shell(s) < .005) * (ax > .05)) > 0); number, edge, middle = plates(x, y, z); shade = np.modf(np.abs(np.sin(number * 12.9898) * 43758.5))[0]; a, b, d_ = noise(v, .05, 1), noise(v, .012, 2), noise(v, .004, 3)
    horn, deep, light = np.array([.105, .078, .044]), np.array([.030, .024, .018]), np.array([.36, .265, .125]); rings = .5 + .5 * np.sin(middle * 720 + a); c = horn * (.75 + .5 * shade)[:, None]; k = np.clip(.75 * rings * smooth(.0, .012, middle) * .5 + .35 * b, 0, 1)[:, None]; c = c * (1 - k) + horn * 1.75 * k; core = (smooth(.032, .010, middle + .004 * b) * (z > .125))[:, None]; c = c * (1 - core * .75) + light * core * .75; ray = (np.clip(np.sin(np.arctan2(y - .02, x) * 26 + 3 * a) * 1.2 - .5, 0, 1) * smooth(.010, .040, middle) * .35)[:, None]; c = c * (1 - ray) + light * .7 * ray; g = np.exp(-(edge / .0026) ** 2)[:, None]; c = c * (1 - g * .92) + deep * .7 * g * .92; dirt = np.clip(smooth(.4, .9, noise(v, .03, 9) * .5 + .5) * smooth(.16, .09, z), 0, 1)[:, None] * .5; c = c * (1 - dirt) + np.array([.16, .115, .070]) * dirt
    big, tone = scales(v, .0125, 5); small, tone2 = scales(v, .0058, 6); fore = np.clip(smooth(.12, .06, z) * (ax > .06) + smooth(-.250, -.270, y) * .0, 0, 1); gap = big * fore + small * (1 - fore); t = tone * fore + tone2 * (1 - fore); hide = np.array([.165, .135, .098]) * (.62 + .75 * t)[:, None] * (1 + .15 * b)[:, None]; hide = hide * (1 - np.exp(-(gap / .16) ** 2) * .72)[:, None]; yellow = (smooth(.72, .80, t) * .55 * (z < .13) + smooth(-.265, -.285, y) * .30 + smooth(-.235, -.275, y) * smooth(.236, .226, z) * .35)[:, None]; hide = hide * (1 - yellow) + np.array([.42, .32, .16]) * yellow; beak_ = (smooth(-.300, -.308, y) * smooth(.252, .246, z))[:, None]; hide = hide * (1 - beak_ * .7) + np.array([.10, .075, .045]) * beak_ * .7
    eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0018) ** 2)[:, None]; hide = hide * (1 - lid * .8) + .018 * lid * .8; lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); mouth = (smooth(.0006, -.0006, q) * (y < -.272))[:, None]; hide = hide * (1 - mouth) + np.array([.20, .055, .050]) * mouth
    o = on[:, None]; c = c * o + hide * (1 - o); rough = (.36 + .22 * (1 - rings) + .10 * b) * on + (.74 + .06 * d_) * (1 - on); return np.clip(c, 0, 1), np.clip(rough, .2, .95), np.concatenate([np.stack([x * 0, y * 0 + 1, z * 0], 1), 0 * z[:, None]], 1)


def scaly(t, p):
    g, v, w, m, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeMath'), t.nodes.new('ShaderNodeBump'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 150; w.inputs['Scale'].default_value, w.inputs['Detail'].default_value = 420, 5; t.links.new(g.outputs['Position'], v.inputs['Vector']); t.links.new(g.outputs['Position'], w.inputs['Vector']); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = .4; t.links.new(w.outputs[0], m.inputs[0]); t.links.new(v.outputs['Distance'], m.inputs[2]); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .55, .003; t.links.new(m.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def main():
    b = Body('tortoise', WORK, JOINTS, UP, shape, skin, (-.185, -.345, -.004), (.185, .262, .292), STEP, 17000, 1536, {'': .010, 'body': .004, 'neck0': .016, 'neck1': .016, 'neck2': .014, 'head': .010, 'armL': .012, 'foreL': .012, 'handL': .010, 'legL': .012, 'shinL': .012, 'footL': .010, 'tail': .01}, (('neck1', 'neck0', .024), ('neck2', 'neck1', .024), ('head', 'neck2', .018), ('foreL', 'armL', .016), ('handL', 'foreL', .012), ('shinL', 'legL', .016), ('footL', 'shinL', .012)), scaly, cage=(.002, .006))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.268, -.280, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0010, -.0010, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .004) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .014) ** 2) * smooth(-.262, -.310, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .001, -fall * .0110], 1)); cheek = np.exp(-(((ax - .020) / .008) ** 2 + ((y + .284) / .012) ** 2 + ((z - .2400) / .007) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0016, cheek * .0024, cheek * .0046], 1))
    q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < .52)[..., None], .002, np.array([.13, .075, .030])); Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.120, .092, .060), .7); [b.eye(k, EYE, BALL, ball, wet, lid, turn=48, upper=(44, 152), lower=(-52, -150)) for k in 'LR']
    claw = paint(WORK, 'claw', (.055, .045, .034), .4); r = np.random.default_rng(3)
    for sx, k in ((1, 'L'), (-1, 'R')):
        for name, cx, cy, many in (('hand', .119, -.176, 5), ('foot', .112, .126, 4)):
            m = bmesh.new()
            for i in range(many): a = (i - (many - 1) / 2) * .42; p = Vector((sx * (cx + math.sin(a) * .0265), cy - math.cos(a) * .0215, .0085)); d = Vector((sx * math.sin(a), -math.cos(a), -.32)).normalized(); bmesh.ops.create_cone(m, cap_ends=True, segments=10, radius1=.0062, radius2=.0016, depth=.0200, matrix=Matrix.Translation(p + d * .006) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, .72, 1, 1)))
            b.add(f'claws-{name}{k}', m, claw, f'{name}{k}')
    b.save(OUT)


if __name__ == '__main__': main()
