"""The kitten that has climbed too high: python3 studio/shots/kitten.py <out.glb> [--step=.0018] [--look]
A fluffy tabby, orange with a white bib and white socks. It has the same bones as the puppy (puppy.py), so it moves by the same rules."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'kitten'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0018))
EYE, BALL = np.array([.0230, -.1940, .2845]), .0138
EAR = ((.0315, -.1500, .3110), (.0510, -.1430, .3630)); LOOK = (.45, -1, .10)
JOINTS = {
    'hips': (0, .115, .178), 'spine': (0, .030, .182), 'chest': (0, -.065, .180), 'neck': (0, -.108, .205), 'head': (0, -.148, .262), 'jaw': (0, -.182, .2555), 'earL0': EAR[0], 'earL1': (.0405, -.147, .3360),
    'tail0': (0, .156, .184), 'tail1': (0, .215, .204), 'tail2': (0, .266, .246),
    'armL': (.030, -.082, .152), 'foreL': (.036, -.062, .102), 'wristL': (.035, -.076, .038), 'legL': (.032, .112, .152), 'shinL': (.043, .076, .098), 'hockL': (.039, .136, .053), 'pawL': (.038, .124, .018),
}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'earL0': 'head', 'earL1': 'earL0', 'tail0': 'hips', 'tail1': 'tail0', 'tail2': 'tail1', 'armL': 'chest', 'foreL': 'armL', 'wristL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'hockL': 'shinL', 'pawL': 'hockL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
END = (0, .292, .322)
#: Its mouth: how wide, how high while it is open a little, and where it shuts. It curls up at both ends.
WIDE, GAP = .0118, .0024
def line_of(ax, y): return .2520 + .0022 * np.sin(np.clip(ax / .0075, 0, 1.6) * math.pi) * -1 + 9.0 * np.clip(ax - .004, 0, None) ** 2


def ear(s):
    """A triangle with round edges, hollow at its front."""
    u, f, t, long = s.frame(*EAR, LOOK); wide = .0270 * np.clip(1 - t, 0, 1) ** .72 + .0015; hollow = .0085 * np.clip(1 - (u / np.maximum(wide, .004)) ** 2, 0, 1) * np.sin(math.pi * np.clip(t * .85 + .15, 0, 1)); mid = f + hollow - .004; thick = .0030 * (1.3 - .7 * np.clip(t, 0, 1)); return smax(smax(np.abs(mid) - thick, np.abs(u) - wide, .004), np.maximum(-t - .16, t - .985) * long, .005), u, f, t, wide, mid


def paw(s, x, y, k):
    d = smin(s.ball((x, y, .0135), (.0162 * k, .0200 * k, .0140)), s.ball((x, y - .009, .0125), (.0158 * k, .0150 * k, .0125)), .006)
    for i in (-1.5, -.5, .5, 1.5): d = smin(d, s.ball((x + i * .0078 * k, y - .0215 * k + abs(i) * .0030, .0088), (.0052 * k, .0078 * k, .0084)), .0035)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['hips'] = smin(s.ball((0, .116, .166), (.0470, .0500, .0490)), s.ball((.022, .118, .148), (.030, .042, .044)), .022); parts['spine'] = s.ball((0, .034, .157), (.0530, .0820, .0520)); parts['chest'] = smin(s.ball((0, -.056, .162), (.0480, .0580, .0560)), s.ball((0, -.096, .165), (.0340, .0290, .0420)), .022); parts['neck'] = s.bone((0, -.095, .195), (0, -.142, .262), .0380, .0370)
    head = smin(s.ball((0, -.158, .2860), (.0530, .0500, .0455)), s.ball((.0290, -.166, .2660), (.0250, .0290, .0240)), .018); head = smin(head, s.ball((0, -.2010, .2625), (.0205, .0200, .0165)), .014); head = smin(head, s.ball((.0088, -.2115, .2595), (.0108, .0108, .0092)), .006); head = smin(head, s.ball((0, -.2010, .2700), (.0095, .0200, .0100)), .010)
    head = smin(head, s.ball((0, -.2030, .2470), (.0115, .0140, .0072)), .006); head = smin(head, s.ball(E + (-.001, .004, 0), BALL * 1.20), .011); head = smin(head, s.ball((0, -.2205, .2672), (.0058, .0042, .0040)), .0022); parts['head'] = head; e, u, f, t, wide, mid = ear(s); parts['earL0'] = np.maximum(e, (t - .52) * .06); parts['earL1'] = np.maximum(e, (.52 - t) * .06)
    line = [np.array(JOINTS[k]) for k in ('tail0', 'tail1', 'tail2')] + [np.array(END)]; [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1], (.0120, .0112, .0108)[i], (.0112, .0108, .0072)[i])) for i in range(3)]
    parts['armL'] = smin(s.bone(J['armL'], J['foreL'], .0250, .0175), s.ball((.028, -.078, .148), (.022, .032, .036)), .010); parts['foreL'] = s.bone(J['foreL'], J['wristL'], .0165, .0132); parts['wristL'] = smin(s.bone(J['wristL'], (.035, -.079, .018), .0132, .0125), paw(s, .0352, -.083, 1.06), .006)
    parts['legL'] = smin(s.bone(J['legL'], J['shinL'], .0350, .0210), s.ball((.034, .104, .128), (.024, .038, .040)), .014); parts['shinL'] = s.bone(J['shinL'], J['hockL'], .0195, .0118); parts['hockL'] = s.bone(J['hockL'], J['pawL'], .0115, .0112); parts['pawL'] = paw(s, .0380, .114, 1.0)
    d = smin(smin(parts['hips'], parts['spine'], .035), parts['chest'], .032); d = smin(d, parts['neck'], .028); d = smin(d, head, .018); d = smin(d, e, .007); tail = np.minimum.reduce([parts[f'tail{i}'] for i in range(3)]); d = smin(d, tail, .012); front = smin(smin(parts['armL'], parts['foreL'], .009), parts['wristL'], .007); hind = smin(smin(smin(parts['legL'], parts['shinL'], .012), parts['hockL'], .007), parts['pawL'], .007); d = smin(d, front, .014); d = smin(d, hind, .016)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.05), .003)
    # Nostrils, the line below the nose, and a mouth that knows how to shut.
    d = d + .0016 * np.exp(-(((ax - .0030) / .0011) ** 2 + ((z - .2662) / .0010) ** 2)) * (y < -.216); d = d + .0020 * np.exp(-(ax / .0009) ** 2) * smooth(.2525, .2550, z) * smooth(.2660, .2635, z) * (y < -.205)
    lip = z - line_of(ax, y); inside = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); d = smax(d, -np.where(y < -.192, np.maximum(inside, -(d + .015)), .05), .0012); return d, parts


def skin(v, n, parts):
    """A mackerel tabby: a line along its back, bands down its sides, rings on its legs and its tail, and an M on its brow."""
    x, y, z = v.T; ax = np.abs(x); s = Space(v.T); E = EYE; e, u, f, t, wide, mid = ear(s); least = np.minimum(parts['earL0'], parts['earL1']); on = smooth(.004, .0, least - parts['head']) * smooth(.008, .002, least) * (z > .300); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); light, dark, white, pink = np.array([.70, .345, .115]), np.array([.40, .118, .022]), np.array([.80, .755, .68]), np.array([.66, .32, .27])
    warp = noise(v, .045, 31) * .9 + noise(v, .018, 32) * .35; body = smooth(-.120, -.095, y) * smooth(.175, .155, y) * (z > .09); head = smooth(-.115, -.135, y) * (z > .225); tail = smooth(.160, .176, y) * (z > .165); legs = smooth(.115, .095, z)
    bands = smooth(.10, .62, np.sin(y * 205 + warp * .9 + 3.5 * np.abs(z - .20) * 8) * .5 + .5 * np.sin(y * 205 + 1.1 + warp)); back = np.exp(-(ax / .0085) ** 2) * (z > .17); q = np.clip(((y - .156) * .8 + (z - .184) * .75) / .19, 0, 1); rings = smooth(-.1, .55, np.sin(q * 34 + warp * .5)); hoops = smooth(.10, .7, np.sin(z * 270 + y * 60 + warp * .8))
    brow = smooth(.35, .8, np.sin(ax * 520 + .9 + warp * .3)) * smooth(.297, .305, z) * smooth(-.100, -.140, y) * (ax < .034); cheek = smooth(.45, .85, np.sin((z - .262) * 430 + ax * 160 + warp * .4)) * smooth(.026, .034, ax) * smooth(.300, .285, z); line = np.exp(-((z - E[2] + .006 - (ax - E[0] - BALL) * .55) / .0028) ** 2) * smooth(E[0] + BALL * .9, E[0] + BALL * 1.3, ax)
    marks = np.clip(np.maximum(bands * .92, back) * body + np.maximum.reduce([brow, cheek * .8, line]) * head + rings * tail * .95 + hoops * legs * .75, 0, 1) * (1 - on); c = (light * (1 - marks[:, None]) + dark * marks[:, None]) * (1 + .10 * noise(v, .012, 1) + .05 * noise(v, .004, 2))[:, None]
    # White: its muzzle, a flame up between its eyes, its bib, its belly and its socks.
    snout = smooth(1.12, .88, np.sqrt((ax / .0235) ** 2 + ((z - .2560) / .0190) ** 2)) * (y < -.180); flame = np.exp(-(ax / (.0040 + .0060 * smooth(.300, .272, z))) ** 4) * smooth(.312, .296, z) * (y < -.185) * (z > .262); chin = smooth(.248, .240, z - .10 * ax) * smooth(-.135, -.155, y) * (y < -.13); bib = smooth(1.15, .85, np.sqrt((ax / .034) ** 2 + ((z - .180) / .062) ** 2)) * smooth(-.082, -.100, y) * (z < .245); belly = smooth(.45, .85, -n[:, 2]) * (z > .085) * (z < .165) * (np.abs(y - .02) < .11); sock = smooth(.050, .040, z + .004 * warp); all_ = np.clip(np.maximum.reduce([snout, flame, chin, bib, belly, sock]), 0, 1) * (1 - on); c = c * (1 - all_[:, None]) + white * (1 + .04 * noise(v, .01, 5))[:, None] * all_[:, None]
    hollow = on * smooth(.1, .7, n @ (np.array([.35, -1, .1]) / np.linalg.norm([.35, -1, .1])) if False else -n[:, 1]) * smooth(1.0, .55, np.abs(u) / np.maximum(wide, .003)) * smooth(.95, .75, t); c = c * (1 - on[:, None]) + (light * .92 * (1 - hollow[:, None]) + np.array([.62, .30, .25]) * hollow[:, None]) * on[:, None]
    nose = np.exp(-((ax / .0062) ** 4 + ((z - .2676) / .0036) ** 4)) * smooth(-.2165, -.2195, y); c = c * (1 - nose[:, None]) + np.array([.60, .235, .20]) * nose[:, None]; lid = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0019) ** 2); c = c * (1 - lid[:, None] * .92) + np.array([.055, .028, .020]) * lid[:, None] * .92; pale = np.exp(-((eye - BALL * 1.32) / .0022) ** 2) * (1 - lid) * .5; c = c * (1 - pale[:, None]) + white * pale[:, None]; split = np.exp(-(ax / .0010) ** 2) * smooth(.2525, .2550, z) * smooth(.2660, .2640, z) * (y < -.205); c = c * (1 - split[:, None] * .7) + pink * .35 * split[:, None] * .7
    lip = z - line_of(ax, y); q = np.maximum(np.abs(lip) - GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)), ax - WIDE); deep = smooth(.0004, -.0008, q) * (y < -.192); c = c * (1 - deep[:, None]) + np.array([.28, .06, .055]) * deep[:, None]; edge = np.exp(-((q - .0006) / .0010) ** 2) * (y < -.195); c = c * (1 - edge[:, None] * .45) + pink * .55 * edge[:, None] * .45; pads = smooth(-.55, -.85, n[:, 2]) * smooth(.008, .004, z); c = c * (1 - pads[:, None]) + np.array([.52, .22, .19]) * pads[:, None]
    # Its coat is soft and long, most of all on its chest, its cheeks and its tail.
    hair = .0090 + .0085 * np.exp(-(((y + .105) / .035) ** 2 + ((z - .185) / .045) ** 2)) + .0075 * np.exp(-(((ax - .046) / .016) ** 2 + ((z - .258) / .022) ** 2)) * head + .0050 * tail + .003 * belly; face = np.exp(-(((y + .222) / .030) ** 2)) * head; hair = hair * (1 - .78 * face); hair = np.minimum(hair, .0014 + .30 * np.maximum(eye - BALL * 1.08, 0)) * head + hair * (1 - head); hair *= 1 - .50 * smooth(.085, .045, z); hair = hair * (1 - on) + (.0022 + .0050 * hollow * smooth(.7, .2, t)) * on; hair *= (1 - nose) * (1 - deep) * (1 - edge) * (1 - lid) * (1 - pads)
    way = np.stack([x * 3, 1.0 + 0 * z, -.60 + 0 * z], 1); fore = smooth(-.150, -.185, y)[:, None] * head[:, None] * (1 - on[:, None]); way = way * (1 - fore) + np.stack([x * 22, .7 + 0 * z, (z - .268) * 18], 1) * fore; leg = smooth(.125, .095, z)[:, None]; way = way * (1 - leg) + np.array([0, .3, -1]) * leg; down = np.array(EAR[1]) - np.array(EAR[0]); down /= np.linalg.norm(down); way = way * (1 - on[:, None]) + np.stack([np.sign(x) * down[0], down[1] + 0 * z, down[2] + 0 * z], 1) * on[:, None]; along = np.array(END) - np.array(JOINTS['tail0']); along /= np.linalg.norm(along); way = way * (1 - tail[:, None]) + along * tail[:, None]; way = way + np.stack([noise(v, .04, 21), noise(v, .04, 22), noise(v, .04, 23)], 1) * .22
    return np.clip(c, 0, 1), np.where(nose > .4, .38, np.where(deep > .4, .22, .68)), np.concatenate([way, np.maximum(hair, 0)[:, None]], 1)


def eyes():
    """Green, with gold round the pupil, which is wide and a little higher than it is broad."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(4); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); I = .95; hole = np.hypot(x / .40, y / .56); t = np.clip((r - .42) / (I - .42), 0, 1); fibre = ring(110, 1) * .5 + ring(280, 1) * .5
    c = (np.array([.46, .33, .045]) * (1 - t[..., None]) + np.array([.17, .30, .070]) * t[..., None]) * np.clip(1 + fibre * .30 * np.sin(math.pi * t), .3, 2)[..., None]; c = c * np.clip((hole - 1) / .10, 0, 1)[..., None] + .0025; e = np.clip((r - I + .06) / .07, 0, 1)[..., None]; c = c * (1 - e) + np.array([.030, .024, .018]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('kitten', WORK, JOINTS, UP, shape, skin, (-.100, -.245, -.004), (.100, .315, .395), STEP, 12000, 1536, {'': .009, 'hips': .022, 'spine': .024, 'chest': .021, 'neck': .018, 'head': .014, 'armL': .012, 'legL': .013, 'foreL': .006, 'wristL': .0045, 'shinL': .006, 'hockL': .0045, 'pawL': .004, 'earL0': .006, 'earL1': .006, 'tail0': .007, 'tail1': .006, 'tail2': .006}, (('foreL', 'armL', .009), ('wristL', 'foreL', .007), ('shinL', 'legL', .010), ('hockL', 'shinL', .007), ('pawL', 'hockL', .006), ('earL1', 'earL0', .014), ('tail1', 'tail0', .014), ('tail2', 'tail1', .014)))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); front = smooth(-.188, -.200, y); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); below = smooth(.0014, -.0014, lip)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .005) ** 2)) * front], 1)); fall = below * np.exp(-(np.minimum(lip + high, 0) / .013) ** 2) * smooth(-.186, -.206, y) * (ax < WIDE * 1.3); b.key('open', np.stack([zero, fall * .0025, -fall * .0120], 1)); cheek = np.exp(-(((ax - .015) / .008) ** 2 + ((y + .203) / .012) ** 2 + ((z - .256) / .008) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0024, cheek * .0030, cheek * .0038], 1)); puff = np.exp(-(((ax - .009) / .008) ** 2 + ((z - .261) / .007) ** 2)) * smooth(-.200, -.212, y); b.key('sniff', np.stack([np.sign(x) * puff * .0010, -puff * .0008, puff * .0022], 1)); brow = np.exp(-(((ax - .022) / .013) ** 2 + ((z - .305) / .008) ** 2 + ((y + .185) / .020) ** 2)); b.key('brows', np.stack([zero, zero, brow * .0040], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.36, .15, .055), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=17, upper=(50, 152), lower=(-50, -150), tip=0) for k in 'LR']
    m = bmesh.new(); [bmesh.ops.create_cone(m, cap_ends=True, segments=8, radius1=.0002, radius2=.0011, depth=.0044, matrix=Matrix.Translation((sx * .0062, -.2085, .2530))) for sx in (1, -1)]; b.add('teeth', m, paint(WORK, 'teeth', (.82, .79, .72), .22), 'head'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=18, v_segments=10, radius=1); m.transform(Matrix.Translation((0, -.1950, .2492)) @ Matrix.Rotation(math.radians(8), 4, 'X') @ Matrix.Diagonal((.0072, .0165, .0020, 1)))
    b.add('tongue', m, paint(WORK, 'tongue', (.62, .20, .19), .30), 'jaw'); r = np.random.default_rng(9); m = bmesh.new()
    for sx in (1, -1):  # Long white whiskers, and a few over its eyes.
        for i in range(12):
            row, k = i % 3, i // 3; brow_ = k == 3; p = Vector((sx * (.0185 + .002 * k), -.2140 + .004 * k, .2625 - .0036 * row)) if not brow_ else Vector((sx * (.018 + .004 * row), -.196, .3050)); d = (Vector((sx * 1.0, -.10 + .10 * k + r.normal() * .06, .10 - .20 * row + r.normal() * .06)) if not brow_ else Vector((sx * .5, -.45, 1 + r.normal() * .1))).normalized(); long = r.uniform(.050, .072) if not brow_ else r.uniform(.022, .032); prev = None
            for t in np.linspace(0, 1, 7): c = p + d * long * t + Vector((0, .014 * t * t, -.016 * t * t if not brow_ else 0)); w = .00034 * (1 - t * .85); ring = [m.verts.new(c + Vector((0, math.cos(a) * w, math.sin(a) * w))) for a in (0, 2.09, 4.19)]; [m.faces.new((prev[j], prev[(j + 1) % 3], ring[(j + 1) % 3], ring[j])) for j in range(3)] if prev else None; prev = ring
    b.add('whiskers', m, paint(WORK, 'whisker', (.82, .80, .76), .4), 'head'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, .02, .18), .62)


if __name__ == '__main__': main()
