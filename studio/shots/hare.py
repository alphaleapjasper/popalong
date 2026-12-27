"""The hare that is sure to win: python3 studio/shots/hare.py <out.glb> [--step=.0022] [--look]
Brown, with ears as long as its head is twice over, black at their ends, and hind legs like springs. It has the same bones as the puppy (puppy.py) and the fox (fox.py), so it moves by the same rules."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'hare'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0022))
EYE, BALL = np.array([.0335, -.2360, .4270]), .0140
EAR = ((.0170, -.1930, .4560), (.0450, -.1500, .6560)); LOOK = (.55, -1, -.10)
JOINTS = {
    'hips': (0, .170, .285), 'spine': (0, .050, .290), 'chest': (0, -.095, .275), 'neck': (0, -.140, .315), 'head': (0, -.196, .405), 'jaw': (0, -.246, .3915), 'earL0': EAR[0], 'earL1': (.0290, -.1746, .5420),
    'tail0': (0, .240, .300), 'tail1': (0, .262, .318), 'tail2': (0, .280, .338),
    'armL': (.036, -.118, .240), 'foreL': (.041, -.092, .160), 'wristL': (.040, -.112, .058), 'legL': (.048, .160, .250), 'shinL': (.068, .082, .172), 'hockL': (.060, .232, .088), 'pawL': (.056, .176, .022),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .294, .362)
#: Its mouth: how wide, how high while it is open a little, and where it shuts. It runs back along both sides of the muzzle.
WIDE, GAP = .0112, .0036
def line_of(ax, y): return .3830 + 7.0 * ax ** 2 - .05 * (y + .290)


def ear(s):
    """As long as a spoon, and hollow like one."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0310 * np.clip(1 - t, 0, 1) ** .50 * (.62 + .55 * np.clip(t * 2.2, 0, 1)) + .0014; hollow = .0125 * np.clip(1 - (u / np.maximum(wide, .004)) ** 2, 0, 1) * np.sin(math.pi * np.clip(t * .85 + .15, 0, 1)); mid = f + hollow - .005; thick = .0034 * (1.3 - .7 * np.clip(t, 0, 1)); return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .004), np.maximum(-t - .14, t - .985) * long, .005), u, f, t, wide, mid


def paw(s, x, y, k):
    d = smin(s.ball((x, y, .0175), (.0195 * k, .0255 * k, .0180)), s.ball((x, y - .013, .0160), (.0188 * k, .0190 * k, .0160)), .007)
    for i in (-1.5, -.5, .5, 1.5): d = smin(d, s.ball((x + i * .0098 * k, y - .0290 * k + abs(i) * .0040, .0118), (.0062 * k, .0110 * k, .0110)), .004)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .165, .272), (.0680, .0860, .0780)), s.ball((.030, .172, .246), (.040, .070, .064)), .03); parts['spine'] = s.ball((0, .036, .266), (.0640, .1200, .0700)); parts['chest'] = smin(s.ball((0, -.088, .256), (.0560, .0780, .0740)), s.ball((0, -.130, .262), (.0400, .0380, .0520)), .028); parts['neck'] = s.bone((0, -.118, .295), (0, -.192, .400), .0440, .0360)
    head = smin(s.ball((0, -.204, .4230), (.0400, .0520, .0410)), s.ball((.0230, -.226, .4060), (.0230, .0330, .0250)), .022); head = smin(head, s.bone((0, -.240, .4110), (0, -.2830, .4000), .0300, .0205), .022); head = smin(head, s.ball((.0092, -.2880, .3945), (.0118, .0165, .0112)), .007); head = smin(head, s.ball((0, -.2560, .4230), (.0140, .0340, .0110)), .014)
    head = smin(head, s.bone((0, -.232, .3805), (0, -.2700, .3765), .0170, .0098), .010); head = smin(head, s.ball(E + (-.003, .003, .001), BALL * 1.24), .012); head = smin(head, s.ball((0, -.3005, .4075), (.0080, .0062, .0055)), .004); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .45) * .16); parts['earL1'] = np.maximum(e, (.45 - t) * .16)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array(END)]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0170, .0220, .0220)[i], (.0220, .0220, .0120)[i])) for i in range(3)]
    parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0270, .0175), s.ball((.032, -.108, .228), (.024, .036, .042)), .013); parts['foreL'] = s.bone(J['foreL'], J['wristL'], .0165, .0118); parts['wristL'] = smin(s.bone(J['wristL'], (.040, -.117, .026), .0122, .0118), paw(s, .0400, -.121, .84), .007)
    long = s.bone((.0600, .226, .066), (.0560, .110, .0165), .0160, .0135); toes = s.ball((.0555, .098, .0150), (.0175, .0230, .0148))
    for i in (-1.5, -.5, .5, 1.5): toes = smin(toes, s.ball((.0555 + i * .0088, .076 + abs(i) * .0040, .0110), (.0056, .0125, .0100)), .004)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0480, .0270), s.ball((.050, .140, .218), (.032, .070, .056)), .020); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0250, .0135); parts['hockL'] = s.bone(J['hockL'], (.0600, .222, .062), .0135, .0145); parts['pawL'] = smin(long, toes, .008)
    d = smin(smin(parts['hips'], parts['spine'], .045), parts['chest'], .040); d = smin(d, parts['neck'], .036); d = smin(d, head, .022); d = smin(d, e, .008); tail = np.minimum(smin(parts['tail0'], parts['tail1'], .02), smin(parts['tail1'], parts['tail2'], .02)); d = smin(d, tail, .014); front = smin(smin(parts['armL'], parts['foreL'], .010), parts['wristL'], .008); hind = smin(smin(smin(parts['legL'], parts['shinL'], .014), parts['hockL'], .008), parts['pawL'], .008); d = smin(d, front, .016); d = smin(d, hind, .024)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .003)
    # Nostrils, the line below the nose, and a mouth that knows how to shut.
    d = d + .0022 * np.exp(-(((ax - .0052) / .0017) ** 2 + ((z - .4060) / .0015) ** 2)) * (y < -.294); d = d + .0030 * np.exp(-(ax / .0011) ** 2) * smooth(.3835, .3860, z) * smooth(.4060, .4035, z) * (y < -.284)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.262, np.maximum(inside, -(d + .016)), .05), .0012); return d, parts


def skin(v, n, parts):
    """The colour of a ploughed field in autumn: every hair is dark at its root, gold, and black at its end. White below. Black ears' ends, and black on top of its tail."""
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); least = np.minimum(parts['earL0'], parts['earL1']); on = smooth(.004, .0, least - parts['head']) * smooth(.010, .002, least) * (z > .448); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); gold, deep_, white, black, rust = np.array([.335, .178, .072]), np.array([.125, .070, .035]), np.array([.78, .72, .62]), np.array([.018, .015, .013]), np.array([.47, .205, .070])
    warp = noise(v, .05, 31) * .7 + noise(v, .02, 32) * .4; tail = smooth(.246, .256, y) * (z > .285); grizzle = np.clip(.5 + .50 * noise(v, .0040, 7) + .16 * noise(v, .016, 8), 0, 1); back = smooth(.215, .330, z + .012 * warp) * (z < .39) * (1 - tail); much = np.clip(grizzle * (.35 + .55 * back), 0, 1); base = gold * (1 - back[:, None] * .25) + deep_ * back[:, None] * .25; warm = np.clip(smooth(.18, .12, z) + np.exp(-(((y + .150) / .05) ** 2 + ((z - .330) / .05) ** 2)), 0, 1) * (1 - on); base = base * (1 - warm[:, None] * .75) + rust * warm[:, None] * .75; c = base * (1 - much[:, None] * .72) + deep_ * much[:, None] * .72; c = c * (1 + .10 * noise(v, .014, 1))[:, None]
    chin = smooth(.004, -.004, z - .3870 - .35 * np.clip(ax - .010, 0, .05) + .002 * warp) * smooth(-.200, -.225, y) * (z > .34); belly = smooth(.35, .75, -n[:, 2] + .08 * warp) * (z > .16) * (z < .30) * (np.abs(y - .04) < .20); ring = np.exp(-((eye - BALL * 1.40) / .0036) ** 2) * .50; under = tail * smooth(-.2, .5, -n[:, 1] * .3 - n[:, 2] + 1.6 * (ax / .022 - .4)); inside_ = smooth(.40, .75, -np.sign(x) * n[:, 0]) * (z < .22) * (ax > .02) * .30; pale = np.clip(np.maximum.reduce([chin, belly, ring, under, inside_]), 0, 1) * (1 - on); c = c * (1 - pale[:, None]) + white * (1 + .05 * noise(v, .012, 5))[:, None] * pale[:, None]
    inner = on * smooth(.1, .7, -n[:, 1]) * smooth(1.0, .55, np.abs(u) / np.maximum(wide, .003)) * smooth(.92, .74, t); c = c * (1 - inner[:, None]) + np.array([.50, .30, .22]) * inner[:, None]; ends = on * smooth(.74, .84, t + .03 * warp); top = tail * smooth(.0, .6, n[:, 1] * .7 + n[:, 2] * .3) * (ax < .016); dark = np.clip(np.maximum(ends, top), 0, 1); c = c * (1 - dark[:, None]) + black * dark[:, None]
    nose = np.exp(-((ax / .0088) ** 4 + ((z - .4070) / .0052) ** 4)) * smooth(-.2935, -.2965, y); c = c * (1 - nose[:, None]) + np.array([.30, .125, .105]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0020) ** 2); c = c * (1 - lid[:, None] * .93) + black * .8 * lid[:, None] * .93
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0005, -.0009, q) * (y < -.262); c = c * (1 - deep[:, None]) + np.array([.24, .06, .06]) * deep[:, None]; edge = np.exp(-((q - .0006) / .0010) ** 2) * (y < -.265); c = c * (1 - edge[:, None] * .5) + np.array([.20, .09, .07]) * edge[:, None] * .5; split = np.exp(-(ax / .0016) ** 2) * smooth(.3835, .3860, z) * smooth(.4050, .4030, z) * (y < -.286); c = c * (1 - split[:, None] * .6) + np.array([.16, .07, .06]) * split[:, None] * .6
    hair = .0105 + .0070 * np.exp(-(((y + .140) / .055) ** 2 + ((z - .285) / .060) ** 2)) + .0050 * smooth(.05, .16, y) * (z > .2) * (1 - tail) + .0090 * tail; head_ = smooth(-.165, -.195, y) * (z > .345); face = smooth(-.225, -.270, y) * head_; hair = hair * (1 - .72 * face); hair = np.minimum(hair, .0014 + .30 * np.maximum(eye - BALL * 1.08, 0)) * head_ + hair * (1 - head_); hair = hair * (1 - .48 * smooth(.170, .110, z) * (1 - tail)); hair = hair * (1 - on) + (.0022 + .0030 * inner * smooth(.6, .1, t)) * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid)
    way = np.stack([x * 2.4, 1.0 + 0 * z, -.50 + 0 * z], 1); fore = smooth(-.180, -.215, y)[:, None] * head_[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 14, .9 + 0 * z, (z - .410) * 9], 1) * fore; leg = (smooth(.185, .140, z) * (1 - tail))[:, None]; way = way * (1 - leg) + np.array([0, .3, -1]) * leg; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); way = way * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]; along = np.array(END) - np.array(JOINTS['tail0']); along /= np.linalg.norm(along); out = v - (np.array(JOINTS['tail0']) + along * ((v - np.array(JOINTS['tail0'])) @ along)[:, None]); way = way * (1 - tail[:, None]) + (along + out * 24) * tail[:, None]; way = way + np.stack([noise(v, .05, 21), noise(v, .05, 22), noise(v, .05, 23)], 1) * .22
    return np.clip(c, 0, 1), np.where(nose > .4, .38, np.where(deep > .4, .22, .66)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Amber, with a large round pupil."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(5); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I = .93; hole = np.hypot(x / .50, y / .50); t = np.clip((r - .40) / (I - .40), 0, 1); fibre = ring(110, 1) * .5 + ring(280, 1) * .5
    c = (np.array([.50, .24, .040]) * (1 - t[..., None]) + np.array([.26, .095, .018]) * t[..., None]) * np.clip(1 + fibre * .32 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((hole - 1) / .10, 0, 1)[..., None] + .0025; e = np.clip((r - I + .06) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.030, .024, .018]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('hare', WORK, JOINTS, UP, shape, skin, (-.115, -.325, -.004), (.115, .330, .685), STEP, 14000, 1536, {'': .012, 'hips': .028, 'spine': .032, 'chest': .028, 'neck': .024, 'head': .018, 'armL': .015, 'legL': .017, 'foreL': .008, 'wristL': .006, 'shinL': .008, 'hockL': .006, 'pawL': .005, 'earL0': .008, 'earL1': .008, 'tail0': .010, 'tail1': .010, 'tail2': .010}, (('foreL', 'armL', .012), ('wristL', 'foreL', .009), ('shinL', 'legL', .014), ('hockL', 'shinL', .009), ('pawL', 'hockL', .008), ('earL1', 'earL0', .034), ('tail1', 'tail0', .012), ('tail2', 'tail1', .012)))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.258, -.272, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0016, -.0016, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .006) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .012) ** 2) * smooth(-.248, -.285, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .0025, -fall * .0120], 1)); cheek = np.exp(-(((ax - .016) / .009) ** 2 + ((y + .270) / .018) ** 2 + ((z - .388) / .009) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0030, cheek * .0040, cheek * .0052], 1)); puff = np.exp(-(((ax - .009) / .009) ** 2 + ((z - .400) / .009) ** 2)) * smooth(-.268, -.290, y); b.key('sniff', np.stack([np.sign(x) * puff * .0011, -puff * .0010, puff * .0026], 1)); brow = np.exp(-(((ax - .028) / .015) ** 2 + ((z - .4455) / .009) ** 2 + ((y + .232) / .022) ** 2)); b.key('brows', np.stack([zero, zero, brow * .0050], 1)); b.key('cross', np.stack([-np.sign(x) * brow * .0030, zero, -brow * .0060 * smooth(.040, .012, ax)], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.085, .046, .024), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=52, upper=(50, 152), lower=(-50, -150), tip=0) for k in 'LR']
    m = bmesh.new(); [bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation((sx * .0026, -.2850, .3860)) @ Matrix.Rotation(math.radians(-6), 4, 'X') @ Matrix.Diagonal((.0048, .0024, .0086, 1))) for sx in (-1, 1)]; bmesh.ops.bevel(m, geom=list(m.edges), offset=.0008, segments=2, affect='EDGES')
    b.add('teeth', m, paint(WORK, 'teeth', (.82, .79, .72), .22), 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation((0, -.262, .3790)) @ Matrix.Rotation(math.radians(3), 4, 'X') @ Matrix.Diagonal((.0062, .0200, .0020, 1)))
    b.add('tongue', m, paint(WORK, 'tongue', (.62, .20, .19), .30), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # White whiskers, as long as its face.
        for i in range(9):
            row, k = i % 3, i // 3; p = Vector((sx * (.0165 + .0016 * k), -.291 + .007 * k, .3990 - .0036 * row)); d = Vector((sx * 1.0, -.12 + .12 * k + r.normal() * .06, .06 - .20 * row + r.normal() * .06)).normalized(); long = r.uniform(.050, .075); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .014 * t * t, -.014 * t * t)); w = .00034 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.72, .68, .60), .4), 'head'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, .0, .33), .95)


if __name__ == '__main__': main()
