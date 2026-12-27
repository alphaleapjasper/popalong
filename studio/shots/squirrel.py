"""The squirrel that helps: python3 studio/shots/squirrel.py <out.glb> [--step=.0013] [--look]
Red, with tufts on its ears, and a tail as long as itself. It is made as it sits, on its hind legs, with its hands before its chest."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'squirrel'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0013))
EYE, BALL = np.array([.0212, -.0570, .1925]), .0078
EAR = ((.0155, -.0290, .2070), (.0265, -.0235, .2340)); LOOK = (.45, -1, .15)
JOINTS = {
    'hips': (0, .030, .045), 'chest': (0, .004, .105), 'neck': (0, -.010, .146), 'head': (0, -.026, .170), 'jaw': (0, -.052, .1735), 'earL': EAR[0],
    'legL': (.030, .022, .045), 'footL': (.034, .006, .012), 'armL': (.026, -.010, .128), 'foreL': (.033, -.022, .098), 'handL': (.017, -.056, .108),
    'tail0': (0, .066, .024), 'tail1': (0, .102, .070), 'tail2': (0, .098, .135), 'tail3': (0, .080, .190),
}
UP = {'chest': 'hips', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL': 'head', 'legL': 'hips', 'footL': 'legL', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'tail3': 'tail2', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .106, .232)
WIDE, GAP = .0075, .0016
def line_of(ax, y): return .1690 + 6 * ax ** 2 - .06 * (y + .085)


def ear(s):
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0100 * np.clip(1 - t, 0, 1) ** .55 + .0010; hollow = .0036 * np.clip(1 - (u / np.maximum(wide, .002)) ** 2, 0, 1); mid = f + hollow - .0018; return smax(smax(np.abs(mid) - .0017, np.abs(u) - wide, .002), np.maximum(-t - .14, t - .985) * long, .0025), u, f, t, wide, mid


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .026, .044), (.041, .042, .040)), s.ball((0, .004, .066), (.036, .032, .042)), .025); parts['chest'] = smin(s.ball((0, .002, .104), (.031, .029, .038)), s.ball((0, -.002, .128), (.029, .026, .026)), .02); parts['neck'] = s.bone((0, -.004, .136), (0, -.022, .170), .0265, .0260)
    head = smin(s.ball((0, -.036, .1880), (.0290, .0325, .0270)), s.ball((.0145, -.055, .1760), (.0150, .0180, .0135)), .012); head = smin(head, s.bone((0, -.062, .1820), (0, -.0835, .1755), .0130, .0068), .010); head = smin(head, s.ball((0, -.0640, .1695), (.0085, .0150, .0060)), .006); head = smin(head, s.ball(E + (-.002, .004, 0), BALL * 1.25), .007); head = smin(head, s.ball((0, -.0880, .1778), (.0036, .0030, .0026)), .002); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL'] = e
    parts['legL'] = smin(s.ball((.031, .016, .040), (.019, .034, .034)), s.ball((.034, -.004, .034), (.014, .018, .020)), .012); foot = s.bone((.034, .020, .009), (.036, -.034, .0070), .0082, .0062)
    for i in (-1, 0, 1, 2): foot = smin(foot, s.bone((.0355 + i * .0036 - .0018, -.032, .0062), (.0360 + i * .0052 - .0026, -.048 + abs(i - .5) * .003, .0042), .0030, .0024), .002)
    parts['footL'] = foot; parts['armL'] = s.bone(J['armL'], J['foreL'], .0120, .0082); parts['foreL'] = s.bone(J['foreL'], J['handL'], .0080, .0050); hand = s.ball((.0160, -.0590, .1085), (.0055, .0058, .0042))
    for i in range(4): hand = smin(hand, s.bone((.0160 + (i - 1.5) * .0024, -.0620, .1085), (.0120 + (i - 1.5) * .0030, -.0730, .1050), .0018, .0013), .0014)
    parts['handL'] = hand; line = [J[f'tail{i}'] for i in range(4)] + [np.array(END)]; w = (.0120, .0180, .0210, .0180, .0060); [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], w[i], w[i + 1])) for i in range(4)]
    d = smin(parts['hips'], parts['chest'], .028); d = smin(d, parts['neck'], .018); d = smin(d, head, .012); d = smin(d, e, .004); tail = np.min([parts[f'tail{i}'] for i in range(4)], axis=0); d = smin(d, tail, .008); d = smin(d, smin(parts['legL'], foot, .006), .008); d = smin(d, smin(smin(parts['armL'], parts['foreL'], .004), hand, .004), .006); d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.05), .002)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.055, np.maximum(inside, -(d + .008)), .05), .0008); return d, parts


def skin(v, n, parts):
    """Red all over, and white below, with an edge as sharp as if somebody had drawn it. Darker along its back, and a ring of white round each eye."""
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); rest = np.min([parts[k] for k in ('head', 'neck')], axis=0); on = smooth(.002, .0, e - rest) * (z > .2045); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); tail = np.min([parts[f'tail{i}'] for i in range(4)], axis=0); body = np.min([parts[k] for k in ('hips', 'chest', 'legL')], axis=0); on_tail = smooth(.004, -.001, tail - body) * (y > .055); red, deep_, white, black = np.array([.52, .150, .034]), np.array([.30, .085, .026]), np.array([.80, .76, .70]), np.array([.020, .015, .012])
    warp = noise(v, .02, 31) * .7 + noise(v, .009, 32) * .4; c = red * (1 + .14 * noise(v, .008, 1) + .07 * noise(v, .003, 2))[:, None]; back = smooth(.2, .8, n[:, 1]) * (ax < .03) * (1 - on_tail); c = c * (1 - back[:, None] * .5) + deep_ * back[:, None] * .5; c = c * (1 - on_tail[:, None] * .25) + deep_ * on_tail[:, None] * .25
    front = smooth(.52, .66, -n[:, 1] + .10 * warp) * smooth(.026, .020, ax + .003 * warp) * (z > .020) * (z < .158) * (y < .01) * smooth(.0, .003, np.minimum(np.minimum(parts['armL'], parts['foreL']), parts['handL']) - body); chin = smooth(.0025, -.0025, z - .1715 - .25 * np.clip(ax - .006, 0, .02) + .0015 * warp) * (y < -.030) * (z > .150); ring = np.exp(-((eye - BALL * 1.45) / .0022) ** 2) * .55; pale = np.clip(np.maximum.reduce([front, chin, ring]), 0, 1) * (1 - on); hand_ = smooth(.002, -.001, np.minimum(parts['handL'], parts['footL']) - np.minimum(parts['legL'], parts['foreL'])); pale = pale * (1 - hand_); c = c * (1 - pale[:, None]) + white * pale[:, None]
    inner = on * smooth(.1, .7, -n[:, 1]) * smooth(1.0, .5, np.abs(u) / np.maximum(wide, .002)) * smooth(.95, .75, t); c = c * (1 - inner[:, None]) + np.array([.55, .36, .27]) * inner[:, None]; tips = on * smooth(.70, .95, t); c = c * (1 - tips[:, None] * .75) + deep_ * .5 * tips[:, None] * .75; nose = np.exp(-((ax / .0037) ** 4 + ((z - .1776) / .0028) ** 4)) * smooth(-.0855, -.0880, y); c = c * (1 - nose[:, None]) + np.array([.085, .030, .026]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0013) ** 2); c = c * (1 - lid[:, None] * .9) + black * lid[:, None] * .9
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0003, -.0005, q) * (y < -.055); c = c * (1 - deep[:, None]) + np.array([.22, .05, .05]) * deep[:, None]
    hair = .0062 + .0030 * front + .0230 * on_tail * smooth(.004, .03, np.linalg.norm(v - np.array(JOINTS['tail0']), axis=1)); head_ = smooth(-.012, -.026, y) * (z > .158); face = smooth(-.050, -.072, y) * head_; hair = hair * (1 - head_ * .35) * (1 - .62 * face); hair = np.minimum(hair, .0008 + .32 * np.maximum(eye - BALL * 1.08, 0)) * head_ + hair * (1 - head_); hair = hair * (1 - on) + (.0024 + .0200 * smooth(.62, .98, t)) * on; hair = hair * (1 - .72 * hand_); hair *= (1 - nose) * (1 - deep) * (1 - lid)
    way = np.stack([x * 6, .55 + 0 * z, -1.0 + 0 * z], 1); fore = head_[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 22, 1.0 + 0 * z, (z - .180) * 14], 1) * fore; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); way = way * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]
    line = np.array([JOINTS[f'tail{i}'] for i in range(4)] + [END]); dist = np.stack([parts[f'tail{i}'] for i in range(4)], 1); w = np.exp(-np.maximum(dist - dist.min(1, keepdims=True), 0) / .008); w /= w.sum(1, keepdims=True); seg = line[1:] - line[:-1]; seg /= np.linalg.norm(seg, axis=1)[:, None]; along = w @ seg; way = way * (1 - on_tail[:, None]) + (along * .55 + n * .75 * np.array([1.25, .55, .55])) * on_tail[:, None]; way = way + np.stack([noise(v, .02, 21), noise(v, .02, 22), noise(v, .02, 23)], 1) * .2; return np.clip(c, 0, 1), np.where(nose > .4, .35, .62), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); hole = np.clip((r - .74) / .10, 0, 1)[..., None]; c = np.array([.050, .022, .010]) * hole + .002 * (1 - hole); Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('squirrel', WORK, JOINTS, UP, shape, skin, (-.062, -.098, -.003), (.062, .138, .254), STEP, 11000, 1024, {'': .007, 'hips': .016, 'chest': .015, 'neck': .010, 'head': .008, 'armL': .006, 'legL': .010, 'foreL': .004, 'handL': .003, 'footL': .005, 'earL': .003, 'tail0': .008, 'tail1': .012, 'tail2': .012, 'tail3': .012}, (('foreL', 'armL', .006), ('handL', 'foreL', .004), ('tail1', 'tail0', .016), ('tail2', 'tail1', .020), ('tail3', 'tail2', .018)), cage=(.0012, .0035))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.054, -.062, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0008, -.0008, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .003) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .007) ** 2) * smooth(-.054, -.074, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .001, -fall * .0060], 1)); cheek = np.exp(-(((ax - .012) / .007) ** 2 + ((y + .060) / .010) ** 2 + ((z - .1730) / .006) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0020, cheek * .0010, cheek * .0024], 1)); puff = np.exp(-(((ax - .0045) / .005) ** 2 + ((z - .1740) / .004) ** 2)) * smooth(-.076, -.084, y); b.key('sniff', np.stack([np.sign(x) * puff * .0006, zero, puff * .0016], 1)); full = np.exp(-(((ax - .016) / .009) ** 2 + ((y + .050) / .013) ** 2 + ((z - .1740) / .010) ** 2)); b.key('full', np.stack([np.sign(x) * full * .0068, -full * .0010, -full * .0008], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.10, .042, .020), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=48, upper=(52, 152), lower=(-54, -150)) for k in 'LR']
    m = bmesh.new(); [bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((sx * .0014, -.0828, .1672)) @ Matrix.Diagonal((.0025, .0014, .0052, 1))) for sx in (-1, 1)]; b.add('teeth', m, paint(WORK, 'teeth', (.74, .58, .30), .25), 'head'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):
        for i in range(8):
            row, k = i % 3, i // 3; p = Vector((sx * (.0062 + .0010 * k), -.0800 + .003 * k, .1750 - .0016 * row)); d = Vector((sx, -.12 + .16 * k + r.normal() * .06, .08 - .22 * row + r.normal() * .06)).normalized(); long = r.uniform(.024, .036); prev = None
            for t in np.linspace(0, 1, 6): c = p + d * long * t + Vector((0, .008 * t * t, -.007 * t * t)); w = .00022 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.03, .028, .026), .4), 'head'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, .02, .125), .32)


if __name__ == '__main__': main()
