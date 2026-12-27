"""The fawn that sleeps standing up, nearly: python3 studio/shots/deer.py <out.glb> [--step=.0024] [--look]
Legs like stilts, a long neck, ears like leaves, white spots on its back, and a short fluffy tail. It has the same bones as the puppy (puppy.py), so it moves by the same rules.
Its head was measured where the fox has its head, so everything about the head is counted from HEAD, and everything about its body from LIFT."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'deer'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0022))
HEAD, LIFT = np.array([0, .040, .345]), .215
EYE, BALL = np.array([.0345, -.2690, .4760]) + HEAD, .0165
EAR = ((.0370, -.2130, .4900), (.1080, -.1900, .5660)); EAR = tuple(tuple(np.array(e) + HEAD) for e in EAR); LOOK = (.10, -1, .05)
JOINTS = {
    'hips': (0, .185, .545), 'spine': (0, .050, .550), 'chest': (0, -.110, .545), 'neck': (0, -.150, .600), 'head': (0, -.192, .793), 'jaw': (0, -.244, .7780), 'earL0': EAR[0], 'earL1': (.0725, -.1615, .8730),
    'tail0': (0, .238, .575), 'tail1': (0, .268, .562), 'tail2': (0, .294, .540),
    'armL': (.040, -.135, .500), 'foreL': (.045, -.108, .372), 'wristL': (.043, -.122, .090), 'legL': (.044, .180, .500), 'shinL': (.058, .125, .385), 'hockL': (.050, .228, .250), 'pawL': (.047, .206, .080),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .318, .505)
#: Its mouth: how wide, how high while it is open a little, and where it shuts. It runs back along both sides of the muzzle.
WIDE, GAP = .0180, .0052
def line_of(ax, y): y = y - HEAD[1]; return HEAD[2] + .4240 + 5.0 * ax ** 2 - .05 * (y + .360) + .010 * smooth(-.305, -.275, y)


def ear(s):
    """A leaf, hollow at its front."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0245 * np.sqrt(np.clip(1 - ((np.clip(t, -.3, 1.0) - .50) / .56) ** 2, .02, 1)); hollow = .0100 * np.clip(1 - (u / np.maximum(wide, .004)) ** 2, 0, 1) * np.sin(math.pi * np.clip(t * .85 + .15, 0, 1)); mid = f + hollow - .005; thick = .0034 * (1.3 - .7 * np.clip(t, 0, 1)); return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .004), np.maximum(-t - .14, t - .985) * long, .005), u, f, t, wide, mid


def paw(s, x, y, k):
    """Two toes, and each of them stands on a hoof."""
    return smin(s.ball((x - .0062 * k, y - .006, .0165), (.0078 * k, .0190 * k, .0185)), s.ball((x + .0062 * k, y - .006, .0165), (.0078 * k, .0190 * k, .0185)), .0022)


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE; o = np.array([0, 0, LIFT]); h = HEAD
    parts['hips'] = smin(s.ball(o + (0, .175, .318), (.0600, .0760, .0680)), s.ball(o + (.026, .182, .286), (.038, .058, .062)), .028); parts['spine'] = s.ball(o + (0, .046, .304), (.0620, .1220, .0650)); parts['chest'] = smin(s.ball(o + (0, -.094, .304), (.0580, .0860, .0790)), s.ball(o + (0, -.140, .318), (.0430, .0440, .0600)), .028); parts['neck'] = s.bone((0, -.138, .565), (0, -.186, .775), .0480, .0315)
    head = smin(s.ball(h + (0, -.236, .4660), (.0480, .0590, .0470)), s.ball(h + (.0270, -.252, .4480), (.0240, .0340, .0260)), .022); head = smin(head, s.bone(h + (0, -.282, .4490), h + (0, -.366, .4350), .0280, .0185), .022); head = smin(head, s.ball(h + (.0105, -.362, .4300), (.0120, .0220, .0115)), .009); head = smin(head, s.ball(h + (0, -.300, .4600), (.0150, .0400, .0130)), .016)
    head = smin(head, s.bone(h + (0, -.280, .4200), h + (0, -.354, .4185), .0155, .0112), .009); head = smin(head, s.ball(E + (-.002, .005, .001), BALL * 1.26), .013); head = smin(head, s.ball(h + (0, -.3790, .4400), (.0135, .0090, .0100)), .005); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .50) * .08); parts['earL1'] = np.maximum(e, (.50 - t) * .08)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array(END)]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0200, .0215, .0190)[i], (.0215, .0190, .0090)[i])) for i in range(3)]
    knee = s.ball((.044, -.116, .226), (.0142, .0150, .0230)); parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0340, .0205), s.ball((.036, -.124, .480), (.028, .044, .058)), .013); parts['foreL'] = smin(smin(s.bone(J['foreL'], (.044, -.113, .226), .0190, .0112), s.bone((.044, -.115, .226), J['wristL'], .0112, .0092), .006), knee, .008); parts['wristL'] = smin(smin(s.ball(J['wristL'], (.0118, .0130, .0150)), s.bone(J['wristL'], (.0435, -.136, .034), .0095, .0100), .006), paw(s, .0435, -.140, 1.0), .006)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0480, .0260), s.ball((.043, .168, .458), (.031, .056, .070)), .018); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0235, .0128); parts['hockL'] = smin(smin(s.ball(J['hockL'], (.0130, .0170, .0200)), s.bone(J['hockL'], J['pawL'], .0118, .0098), .008), s.ball(J['pawL'], (.0118, .0130, .0150)), .006); parts['pawL'] = smin(s.bone(J['pawL'], (.0475, .190, .034), .0098, .0102), paw(s, .0475, .186, 1.0), .006)
    d = smin(smin(parts['hips'], parts['spine'], .045), parts['chest'], .040); d = smin(d, parts['neck'], .036); d = smin(d, head, .022); d = smin(d, e, .008); hy, hz = y - h[1], z - h[2]; tail = np.minimum(smin(parts['tail0'], parts['tail1'], .02), smin(parts['tail1'], parts['tail2'], .02)); d = smin(d, tail, .014); front = smin(smin(parts['armL'], parts['foreL'], .010), parts['wristL'], .008); hind = smin(smin(smin(parts['legL'], parts['shinL'], .014), parts['hockL'], .008), parts['pawL'], .008); d = smin(d, front, .017); d = smin(d, hind, .019)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.06), .003)
    # Nostrils, the line below the nose, and a mouth that knows how to shut.
    d = d + .0022 * np.exp(-(((ax - .0078) / .0026) ** 2 + ((hz - .4410) / .0019) ** 2)) * (hy < -.376); d = d + .0022 * np.exp(-(ax / .0010) ** 2) * smooth(.4235, .4275, hz) * smooth(.4365, .4335, hz) * (hy < -.366)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(hy < -.278, np.maximum(inside, -(d + .022)), .05), .0014); return d, parts


def skin(v, n, parts):
    """Chestnut, darker along its back, with two rows of spots and many more in between. White below, in its ears, round its nose and under its tail. Its hooves are black."""
    x, y, z = v.T; ax = np.abs(x); hy, hz = y - HEAD[1], z - HEAD[2]; s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); least = np.minimum(parts['earL0'], parts['earL1']); on = smooth(.004, .0, least - parts['head']) * smooth(.010, .002, least) * (hz > .478); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); red, deep_, white, black = np.array([.300, .138, .052]), np.array([.150, .066, .026]), np.array([.78, .72, .62]), np.array([.020, .016, .014])
    warp = noise(v, .05, 31) * .7 + noise(v, .02, 32) * .4; tail = smooth(.246, .262, y) * (z > .47) * smooth(.030, .024, ax); back = np.exp(-(ax / .026) ** 2) * smooth(.560, .600, z) * (1 - tail) * smooth(-.24, -.18, y); c = (red * (1 - back[:, None] * .75) + deep_ * back[:, None] * .75) * (1 + .12 * noise(v, .014, 1) + .06 * noise(v, .005, 2))[:, None]
    g = np.random.default_rng(12); dots = np.zeros(len(v))
    for i in range(150):
        yy, up = g.uniform(-.16, .235), g.uniform(-.15, 1.15)
        if i < 28: yy, up = -.17 + (i % 14) * .031 + g.normal() * .003, 1.32 if i < 14 else 1.05
        p = np.array([.066 * math.cos(up), yy, .550 + .072 * math.sin(up)]); q = v[:, :] * (1, 1, 1); q = np.stack([ax, y, z], 1); d2 = ((q - p) ** 2 * (.10, 1, 1)).sum(1); dots = np.maximum(dots, smooth(1.25, .75, np.sqrt(d2) / g.uniform(.0052, .0085)))
    dots = dots * (y > -.19) * (z > .515) * (1 - tail) * (1 - back * .8); c = c * (1 - dots[:, None] * .92) + white * dots[:, None] * .92
    muzzle = np.exp(-((hy + .352) / .014) ** 2) * (hz > .40) * .85; chin = smooth(.4260, .4180, hz) * smooth(-.265, -.290, hy); ring = np.exp(-(np.maximum(eye - BALL * 1.35, 0) / .0035) ** 2) * .55; throat = smooth(.35, .80, -n[:, 1] * .6 - n[:, 2] * .8 + .1 * warp) * smooth(.60, .68, z) * (hz < .43) * smooth(-.09, -.13, y); belly = smooth(.35, .80, -n[:, 2] + .08 * warp) * (z > .40) * (z < .55) * (np.abs(y - .04) < .21); within = smooth(.6, .95, -np.sign(x) * n[:, 0]) * (ax > .015) * (z > .24) * (z < .50) * .6; below = tail * smooth(.1, .6, n[:, 1]) + tail * smooth(.014, .020, ax); all_ = np.clip(np.maximum.reduce([muzzle, chin, ring, throat, belly, within, np.clip(below, 0, 1)]), 0, 1) * (1 - on); c = c * (1 - all_[:, None]) + white * (1 + .05 * noise(v, .012, 5))[:, None] * all_[:, None]
    bridge = np.exp(-(ax / .012) ** 2) * smooth(-.270, -.300, hy) * smooth(.445, .455, hz) * (1 - muzzle) * .6; c = c * (1 - bridge[:, None]) + deep_ * .8 * bridge[:, None]
    hoof = smooth(.0270, .0235, z + .15 * (y - np.where(y > 0, .186, -.140))) * (1 - tail); rim = on * smooth(.75, .98, np.abs(u) / np.maximum(wide, .003)) * .7 + on * smooth(.85, 1.0, t) * .8; inner = on * smooth(.1, .7, -n[:, 1]) * smooth(1.0, .60, np.abs(u) / np.maximum(wide, .003)) * smooth(.98, .8, t); dark = np.clip(np.maximum(hoof, rim), 0, 1); c = c * (1 - inner[:, None]) + np.array([.66, .50, .40]) * inner[:, None]; c = c * (1 - dark[:, None]) + black * (1 + .2 * noise(v, .01, 3))[:, None] * dark[:, None]
    nose = np.exp(-((ax / .0150) ** 4 + ((hz - .4400) / .0100) ** 4)) * smooth(-.3700, -.3755, hy); c = c * (1 - nose[:, None]) + np.array([.014, .012, .012]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0024) ** 2); c = c * (1 - lid[:, None] * .93) + black * .8 * lid[:, None] * .93
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0005, -.0009, q) * (hy < -.278); c = c * (1 - deep[:, None]) + np.array([.22, .05, .05]) * deep[:, None]; edge = np.exp(-((q - .0007) / .0013) ** 2) * (hy < -.282); c = c * (1 - edge[:, None] * .75) + black * edge[:, None] * .75
    # Short all over, and only the tail is a brush.
    hair = .0095 + .0060 * np.exp(-(((y + .150) / .050) ** 2 + ((z - .560) / .070) ** 2)) + .0200 * tail; head_ = smooth(-.165, -.190, y) * (hz > .39); face = smooth(-.255, -.300, hy) * head_; hair = hair * (1 - .35 * head_ - .40 * face); hair = np.minimum(hair, .0014 + .30 * np.maximum(eye - BALL * 1.08, 0)) * head_ + hair * (1 - head_); hair = hair * (1 - .62 * smooth(.40, .28, z) * (1 - tail)); hair = hair * (1 - on) + (.0024 + .0060 * inner * smooth(.8, .3, t)) * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid) * (1 - hoof)
    way = np.stack([x * 2.4, 1.0 + 0 * z, -.55 + 0 * z], 1); up = (smooth(.60, .66, z) * (1 - head_))[:, None]; way = way * (1 - up) + np.array([0, .30, -1]) * up; fore = smooth(-.205, -.240, hy)[:, None] * head_[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 14, .9 + 0 * z, (hz - .455) * 9], 1) * fore; leg = (smooth(.44, .36, z) * (1 - tail))[:, None]; way = way * (1 - leg) + np.array([0, .2, -1]) * leg; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); way = way * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]; along = np.array(END) - np.array(JOINTS['tail0']); along /= np.linalg.norm(along); out = v - (np.array(JOINTS['tail0']) + along * ((v - np.array(JOINTS['tail0'])) @ along)[:, None]); way = way * (1 - tail[:, None]) + (along + out * 20) * tail[:, None]; way = way + np.stack([noise(v, .05, 21), noise(v, .05, 22), noise(v, .05, 23)], 1) * .16
    return np.clip(c, 0, 1), np.where(nose > .4, .26, np.where(deep > .4, .22, np.where(hoof > .5, .38, .66))), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Dark brown and very large."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(5); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I = .93; hole = np.hypot(x / .62, y / .52); t = np.clip((r - .40) / (I - .40), 0, 1); fibre = ring(110, 1) * .5 + ring(280, 1) * .5
    c = (np.array([.090, .042, .018]) * (1 - t[..., None]) + np.array([.040, .018, .009]) * t[..., None]) * np.clip(1 + fibre * .32 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((hole - 1) / .10, 0, 1)[..., None] + .0025; e = np.clip((r - I + .06) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.030, .024, .018]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('deer', WORK, JOINTS, UP, shape, skin, (-.130, -.362, -.004), (.130, .350, .930), STEP, 14000, 1536, {'': .012, 'hips': .028, 'spine': .032, 'chest': .028, 'neck': .024, 'head': .018, 'armL': .015, 'legL': .017, 'foreL': .008, 'wristL': .006, 'shinL': .008, 'hockL': .006, 'pawL': .005, 'earL0': .008, 'earL1': .008, 'tail0': .010, 'tail1': .010, 'tail2': .010}, (('foreL', 'armL', .012), ('wristL', 'foreL', .009), ('shinL', 'legL', .014), ('hockL', 'shinL', .009), ('pawL', 'hockL', .008), ('earL1', 'earL0', .018), ('tail1', 'tail0', .014), ('tail2', 'tail1', .014)))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); y, z = y - HEAD[1], z - HEAD[2]; front = smooth(-.272, -.292, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0016, -.0016, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .006) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .016) ** 2) * smooth(-.272, -.345, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .0030, -fall * .0165], 1)); cheek = np.exp(-(((ax - .020) / .010) ** 2 + ((y + .296) / .020) ** 2 + ((z - .431) / .010) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0030, cheek * .0055, cheek * .0052], 1)); puff = np.exp(-(((ax - .009) / .009) ** 2 + ((z - .433) / .008) ** 2)) * smooth(-.340, -.362, y); b.key('sniff', np.stack([np.sign(x) * puff * .0011, -puff * .0010, puff * .0026], 1)); brow = np.exp(-(((ax - .024) / .015) ** 2 + ((z - .494) / .009) ** 2 + ((y + .270) / .022) ** 2)); b.key('brows', np.stack([zero, zero, brow * .0050], 1)); b.key('cross', np.stack([-np.sign(x) * brow * .0030, zero, -brow * .0060 * smooth(.040, .012, ax)], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.13, .060, .026), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=44, upper=(44, 152), lower=(-42, -150), tip=0) for k in 'LR']
    m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation(Vector((0, -.312, .4190)) + Vector(HEAD)) @ Matrix.Diagonal((.0090, .0330, .0024, 1)))
    b.add('tongue', m, paint(WORK, 'tongue', (.62, .20, .19), .30), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # Black whiskers.
        for i in range(6):
            row, k = i % 3, i // 3; p = Vector((sx * (.0170 + .0022 * k), -.360 + .008 * k, .4325 - .0036 * row)) + Vector(HEAD); d = Vector((sx * 1.0, -.12 + .12 * k + r.normal() * .06, .06 - .20 * row + r.normal() * .06)).normalized(); long = r.uniform(.022, .034); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .014 * t * t, -.014 * t * t)); w = .00034 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.03, .028, .026), .4), 'head'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, -.02, .48), 1.25)


if __name__ == '__main__': main()
