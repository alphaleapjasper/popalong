"""The fox that wants the grapes: python3 studio/shots/fox.py <out.glb> [--step=.0024] [--look]
Red, slim and long in the leg, with a white bib, black stockings, and a tail as large as the rest of it. It has the same bones as the puppy (puppy.py), so it moves by the same rules."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'fox'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0024))
EYE, BALL = np.array([.0288, -.2775, .4755]), .0140
EAR = ((.0350, -.2240, .4960), (.0610, -.2150, .5720)); LOOK = (.42, -1, .12)
JOINTS = {
    'hips': (0, .185, .330), 'spine': (0, .050, .335), 'chest': (0, -.110, .330), 'neck': (0, -.170, .365), 'head': (0, -.232, .448), 'jaw': (0, -.284, .4330), 'earL0': EAR[0], 'earL1': (.0475, -.220, .5330),
    'tail0': (0, .245, .338), 'tail1': (0, .345, .305), 'tail2': (0, .455, .268),
    'armL': (.042, -.135, .285), 'foreL': (.048, -.110, .195), 'wristL': (.046, -.128, .072), 'legL': (.046, .180, .290), 'shinL': (.060, .125, .190), 'hockL': (.054, .222, .105), 'pawL': (.052, .204, .030),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .575, .246)
#: Its mouth: how wide, how high while it is open a little, and where it shuts. It runs back along both sides of the muzzle.
WIDE, GAP = .0165, .0030
def line_of(ax, y): return .4255 + 5.0 * ax ** 2 - .05 * (y + .360) + .010 * smooth(-.305, -.275, y)


def ear(s):
    """Tall and pointed, hollow at its front."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0290 * np.clip(1 - t, 0, 1) ** .66 + .0018; hollow = .0100 * np.clip(1 - (u / np.maximum(wide, .004)) ** 2, 0, 1) * np.sin(math.pi * np.clip(t * .85 + .15, 0, 1)); mid = f + hollow - .005; thick = .0034 * (1.3 - .7 * np.clip(t, 0, 1)); return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .004), np.maximum(-t - .14, t - .985) * long, .005), u, f, t, wide, mid


def paw(s, x, y, k):
    d = smin(s.ball((x, y, .0175), (.0195 * k, .0255 * k, .0180)), s.ball((x, y - .013, .0160), (.0188 * k, .0190 * k, .0160)), .007)
    for i in (-1.5, -.5, .5, 1.5): d = smin(d, s.ball((x + i * .0098 * k, y - .0290 * k + abs(i) * .0040, .0118), (.0062 * k, .0110 * k, .0110)), .004)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .182, .314), (.0570, .0680, .0640)), s.ball((.028, .188, .288), (.036, .054, .058)), .028); parts['spine'] = s.ball((0, .046, .298), (.0610, .1180, .0640)); parts['chest'] = smin(s.ball((0, -.098, .300), (.0610, .0850, .0800)), s.ball((0, -.150, .300), (.0450, .0420, .0580)), .028); parts['neck'] = s.bone((0, -.145, .345), (0, -.222, .440), .0500, .0430)
    head = smin(s.ball((0, -.238, .4680), (.0520, .0580, .0480)), s.ball((.0310, -.254, .4500), (.0260, .0340, .0260)), .022); head = smin(head, s.bone((0, -.282, .4480), (0, -.368, .4365), .0250, .0138), .020); head = smin(head, s.ball((.0092, -.360, .4300), (.0098, .0210, .0088)), .007); head = smin(head, s.ball((0, -.300, .4590), (.0130, .0340, .0110)), .014)
    head = smin(head, s.bone((0, -.280, .4215), (0, -.352, .4195), .0135, .0082), .008); head = smin(head, s.ball(E + (-.002, .005, .001), BALL * 1.26), .013); head = smin(head, s.ball((0, -.3800, .4395), (.0088, .0075, .0070)), .003); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .50) * .08); parts['earL1'] = np.maximum(e, (.50 - t) * .08)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array(END)]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0180, .0360, .0430)[i], (.0360, .0430, .0100)[i])) for i in range(3)]
    parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0320, .0205), s.ball((.037, -.126, .268), (.028, .042, .050)), .013); parts['foreL'] = s.bone(J['foreL'], J['wristL'], .0195, .0140); parts['wristL'] = smin(s.bone(J['wristL'], (.046, -.131, .030), .0142, .0135), paw(s, .0465, -.136, 1.04), .007)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0440, .0250), s.ball((.046, .168, .245), (.030, .050, .056)), .018); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0230, .0132); parts['hockL'] = s.bone(J['hockL'], J['pawL'], .0130, .0122); parts['pawL'] = paw(s, .0520, .194, .98)
    d = smin(smin(parts['hips'], parts['spine'], .045), parts['chest'], .040); d = smin(d, parts['neck'], .036); d = smin(d, head, .022); d = smin(d, e, .008); tail = np.minimum(smin(parts['tail0'], parts['tail1'], .02), smin(parts['tail1'], parts['tail2'], .02)); d = smin(d, tail, .014); front = smin(smin(parts['armL'], parts['foreL'], .010), parts['wristL'], .008); hind = smin(smin(smin(parts['legL'], parts['shinL'], .014), parts['hockL'], .008), parts['pawL'], .008); d = smin(d, front, .017); d = smin(d, hind, .019)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .003)
    # Nostrils, the line below the nose, and a mouth that knows how to shut.
    d = d + .0022 * np.exp(-(((ax - .0046) / .0017) ** 2 + ((z - .4385) / .0015) ** 2)) * (y < -.376); d = d + .0022 * np.exp(-(ax / .0010) ** 2) * smooth(.4245, .4285, z) * smooth(.4375, .4345, z) * (y < -.366)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.278, np.maximum(inside, -(d + .022)), .05), .0014); return d, parts


def skin(v, n, parts):
    """Red, darker along its back. White below, from its lips to its belly, and at the very end of its tail. Black stockings, and black behind its ears."""
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); least = np.minimum(parts['earL0'], parts['earL1']); on = smooth(.004, .0, least - parts['head']) * smooth(.010, .002, least) * (z > .485); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); red, deep_, white, black = np.array([.58, .165, .030]), np.array([.36, .100, .022]), np.array([.80, .76, .69]), np.array([.020, .016, .014])
    warp = noise(v, .05, 31) * .7 + noise(v, .02, 32) * .4; tail = smooth(.250, .285, y) * (z > .19); back = np.exp(-(ax / .030) ** 2) * smooth(.330, .365, z) * (1 - tail) * smooth(-.20, -.15, y); grey = np.clip(.5 + .5 * noise(v, .010, 7), 0, 1); c = (red * (1 - back[:, None] * .7) + deep_ * back[:, None] * .7) * (1 + .12 * noise(v, .014, 1) + .06 * noise(v, .005, 2))[:, None]; c = c * (1 - (tail * grey * .35)[:, None]) + deep_ * (tail * grey * .35)[:, None]
    side = z - .4400 + .30 * np.clip(ax - .012, 0, .05); snout = smooth(.0045, -.0045, side + .002 * warp) * smooth(-.225, -.250, y) * (z > .37); cheek = smooth(1.12, .85, np.sqrt(((ax - .040) / .022) ** 2 + ((z - .447) / .017) ** 2)) * smooth(-.215, -.240, y); throat = smooth(.45, .85, -n[:, 1] * .8 - n[:, 2] * .7 + .1 * warp) * smooth(-.105, -.140, y) * (z > .235) * (z < .445); belly = smooth(.40, .80, -n[:, 2] + .08 * warp) * (z > .20) * (z < .33) * (np.abs(y - .04) < .19); tip = smooth(.488, .512, y + .010 * warp) * tail; all_ = np.clip(np.maximum.reduce([snout, cheek, throat, belly, tip]), 0, 1) * (1 - on); c = c * (1 - all_[:, None]) + white * (1 + .05 * noise(v, .012, 5))[:, None] * all_[:, None]
    sock = smooth(.180, .120, z + .012 * warp) * (ax > .02) * (1 - tail); back_ear = on * smooth(-.2, .5, n[:, 1]) * smooth(.08, .30, t); inner = on * smooth(.1, .7, -n[:, 1]) * smooth(1.0, .55, np.abs(u) / np.maximum(wide, .003)) * smooth(.98, .8, t); tear = np.exp(-(((ax - .021 + (y + .30) * -.10) / .0042) ** 2)) * smooth(-.283, -.292, y) * smooth(-.345, -.318, y) * smooth(.448, .455, z); dark = np.clip(np.maximum.reduce([sock, back_ear, tear * .75]), 0, 1); c = c * (1 - inner[:, None]) + np.array([.62, .52, .43]) * inner[:, None]; c = c * (1 - dark[:, None]) + black * (1 + .2 * noise(v, .01, 3))[:, None] * dark[:, None]
    nose = np.exp(-((ax / .0098) ** 4 + ((z - .4400) / .0076) ** 4)) * smooth(-.3725, -.3765, y); c = c * (1 - nose[:, None]) + np.array([.012, .011, .011]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0022) ** 2); c = c * (1 - lid[:, None] * .93) + black * .8 * lid[:, None] * .93
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0005, -.0009, q) * (y < -.278); c = c * (1 - deep[:, None]) + np.array([.22, .05, .05]) * deep[:, None]; edge = np.exp(-((q - .0007) / .0013) ** 2) * (y < -.282); c = c * (1 - edge[:, None] * .75) + black * edge[:, None] * .75; pads = smooth(-.55, -.85, n[:, 2]) * smooth(.011, .005, z); c = c * (1 - pads[:, None]) + black * 1.5 * pads[:, None]
    # Its coat is long, most of all on its chest, its cheeks and its tail.
    hair = .0120 + .0110 * np.exp(-(((y + .165) / .055) ** 2 + ((z - .320) / .060) ** 2)) + .0085 * np.exp(-(((ax - .050) / .017) ** 2 + ((z - .448) / .024) ** 2)) * smooth(-.19, -.22, y) + .0280 * tail * smooth(.600, .520, y); head_ = smooth(-.20, -.23, y) * (z > .39); face = smooth(-.265, -.310, y) * head_; hair = hair * (1 - .80 * face); hair = np.minimum(hair, .0016 + .30 * np.maximum(eye - BALL * 1.08, 0)) * head_ + hair * (1 - head_); hair = hair * (1 - .55 * smooth(.200, .140, z) * (1 - tail)); hair = hair * (1 - on) + (.0028 + .0070 * inner * smooth(.75, .2, t)) * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid) * (1 - pads)
    way = np.stack([x * 2.4, 1.0 + 0 * z, -.55 + 0 * z], 1); fore = smooth(-.215, -.250, y)[:, None] * head_[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 14, .9 + 0 * z, (z - .455) * 9], 1) * fore; leg = (smooth(.215, .165, z) * (1 - tail))[:, None]; way = way * (1 - leg) + np.array([0, .3, -1]) * leg; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); way = way * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]; along = np.array(END) - np.array(JOINTS['tail0']); along /= np.linalg.norm(along); out = v - (np.array(JOINTS['tail0']) + along * ((v - np.array(JOINTS['tail0'])) @ along)[:, None]); way = way * (1 - tail[:, None]) + (along + out * 14) * tail[:, None]; way = way + np.stack([noise(v, .05, 21), noise(v, .05, 22), noise(v, .05, 23)], 1) * .20
    return np.clip(c, 0, 1), np.where(nose > .4, .28, np.where(deep > .4, .22, .66)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Amber, with a narrow pupil."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(5); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I = .93; hole = np.hypot(x / .36, y / .52); t = np.clip((r - .40) / (I - .40), 0, 1); fibre = ring(110, 1) * .5 + ring(280, 1) * .5
    c = (np.array([.62, .33, .045]) * (1 - t[..., None]) + np.array([.36, .125, .018]) * t[..., None]) * np.clip(1 + fibre * .32 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((hole - 1) / .10, 0, 1)[..., None] + .0025; e = np.clip((r - I + .06) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.030, .024, .018]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('fox', WORK, JOINTS, UP, shape, skin, (-.115, -.400, -.004), (.115, .600, .605), STEP, 14000, 1536, {'': .012, 'hips': .028, 'spine': .032, 'chest': .028, 'neck': .024, 'head': .018, 'armL': .015, 'legL': .017, 'foreL': .008, 'wristL': .006, 'shinL': .008, 'hockL': .006, 'pawL': .005, 'earL0': .008, 'earL1': .008, 'tail0': .016, 'tail1': .018, 'tail2': .018}, (('foreL', 'armL', .012), ('wristL', 'foreL', .009), ('shinL', 'legL', .014), ('hockL', 'shinL', .009), ('pawL', 'hockL', .008), ('earL1', 'earL0', .018), ('tail1', 'tail0', .030), ('tail2', 'tail1', .032)))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.272, -.292, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0016, -.0016, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .006) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .016) ** 2) * smooth(-.272, -.345, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .0030, -fall * .0165], 1)); cheek = np.exp(-(((ax - .020) / .010) ** 2 + ((y + .296) / .020) ** 2 + ((z - .431) / .010) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0030, cheek * .0055, cheek * .0052], 1)); puff = np.exp(-(((ax - .009) / .009) ** 2 + ((z - .433) / .008) ** 2)) * smooth(-.340, -.362, y); b.key('sniff', np.stack([np.sign(x) * puff * .0011, -puff * .0010, puff * .0026], 1)); brow = np.exp(-(((ax - .024) / .015) ** 2 + ((z - .494) / .009) ** 2 + ((y + .270) / .022) ** 2)); b.key('brows', np.stack([zero, zero, brow * .0050], 1)); b.key('cross', np.stack([-np.sign(x) * brow * .0030, zero, -brow * .0060 * smooth(.040, .012, ax)], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.10, .045, .022), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=26, upper=(44, 152), lower=(-42, -150), tip=0) for k in 'LR']
    m = bmesh.new()
    for sx in (1, -1):
        for yy, big in ((-.352, 1.0), (-.342, .6), (-.330, .5), (-.318, .5)): bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=.0002, radius2=.0014 * big + .0004, depth=.0066 * big, matrix=Matrix.Translation((sx * (.0072 + (yy + .352) * .20), yy, .4262 + (yy + .352) * -.05)))
    b.add('teeth', m, paint(WORK, 'teeth', (.82, .79, .72), .22), 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation((0, -.315, .4208)) @ Matrix.Rotation(math.radians(3), 4, 'X') @ Matrix.Diagonal((.0078, .0330, .0022, 1)))
    b.add('tongue', m, paint(WORK, 'tongue', (.62, .20, .19), .30), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # Black whiskers.
        for i in range(9):
            row, k = i % 3, i // 3; p = Vector((sx * (.0130 + .0022 * k), -.360 + .008 * k, .4345 - .0036 * row)); d = Vector((sx * 1.0, -.12 + .12 * k + r.normal() * .06, .06 - .20 * row + r.normal() * .06)).normalized(); long = r.uniform(.045, .065); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .014 * t * t, -.014 * t * t)); w = .00034 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.03, .028, .026), .4), 'head'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, .08, .29), 1.05)


if __name__ == '__main__': main()
