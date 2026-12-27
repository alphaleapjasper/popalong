"""The green frog of Coco's jungle: python3 studio/shots/frog.py <out.glb> [--step=.00085]
A tree frog, made as it sits: its knees beside its elbows, round pads on its toes, and golden eyes that are too large for it. Its nose is towards -y."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'frog'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .00085))
EYE, BALL = np.array([.0215, -.0400, .0590]), .0112
JOINTS = {
    'body': (0, .030, .030), 'chest': (0, .000, .036), 'head': (0, -.018, .043), 'jaw': (0, -.012, .0405),
    'armL': (.026, -.012, .030), 'foreL': (.0400, -.004, .018), 'handL': (.0345, -.026, .005),
    'legL': (.018, .046, .024), 'shinL': (.0500, .006, .026), 'footL': (.0310, .050, .008), 'toesL': (.0420, .018, .004),
}
UP = {'chest': 'body', 'head': 'chest', 'jaw': 'head', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'legL': 'body', 'shinL': 'legL', 'footL': 'shinL', 'toesL': 'footL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
#: Its mouth goes all the way round its head.
CORNER, GAP = -.0170, .0011
def line_of(ax, y): return .0400 - .0014 * np.cos(np.clip((y + .070) / .050, 0, 1) * math.pi * 1.3) + .0028 * smooth(-.030, -.016, y)


def toes(s, at, tips, r, pad):
    d = 1e9 * np.ones_like(s.x)
    for q in tips: d = smin(d, smin(s.bone(at, q, r, r * .62), s.ball((q[0], q[1], q[2] + .0002), (pad, pad * 1.1, pad * .55)), .0012), .0016)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}; E = EYE
    parts['body'] = smin(s.ball((0, .034, .029), (.0285, .031, .0235)), s.ball((0, .055, .024), (.016, .015, .013)), .012); parts['chest'] = smin(s.ball((0, .002, .034), (.0320, .034, .0260)), s.ball((0, -.004, .024), (.0290, .030, .0185)), .014)
    head = smin(s.ball((0, -.030, .0440), (.0320, .0330, .0190)), s.ball((0, -.034, .0350), (.0305, .0310, .0130)), .008); head = smin(head, s.ball((0, -.056, .0450), (.0160, .0125, .0105)), .010); head = smin(head, s.ball(E + (-.0020, .0015, -.0010), BALL * 1.16), .0055); parts['head'] = head
    parts['armL'] = s.bone(J['armL'], J['foreL'], .0075, .0062); parts['foreL'] = s.bone(J['foreL'], J['handL'] + (0, .003, .002), .0064, .0044); h = J['handL']; parts['handL'] = smin(s.ball(h + (0, .001, -.0006), (.0058, .0060, .0040)), toes(s, h, ((.0245, -.0355, .0028), (.0320, -.0450, .0028), (.0405, -.0435, .0028), (.0470, -.0335, .0028)), .0030, .0044), .002)
    parts['legL'] = s.bone(J['legL'], J['shinL'], .0135, .0092); parts['shinL'] = s.bone(J['shinL'] + (0, .001, -.0015), J['footL'], .0092, .0052); parts['footL'] = s.bone(J['footL'], J['toesL'], .0050, .0040); parts['toesL'] = toes(s, J['toesL'], ((.0270, .0000, .0028), (.0400, -.0105, .0028), (.0530, -.0090, .0028), (.0630, .0020, .0028), (.0610, .0170, .0028)), .0032, .0046)
    d = smin(parts['body'], parts['chest'], .016); d = smin(d, head, .008); d = smin(d, smin(smin(parts['armL'], parts['foreL'], .003), parts['handL'], .003), .0035); d = smin(d, parts['legL'], .005); d = smin(d, parts['shinL'], .0022); d = smin(d, smin(parts['footL'], parts['toesL'], .003), .0012)
    d = smax(d, -(np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2) - BALL * 1.04), .0012); d = d + .0009 * np.exp(-(((ax - .0055) / .0011) ** 2 + ((y + .0665) / .003) ** 2 + ((z - .0490) / .0011) ** 2))
    lip = z - line_of(ax, y); high = GAP * smooth(CORNER, CORNER - .010, y); inside = np.maximum(np.abs(lip) - high, y - CORNER); d = smax(d, -np.where(y < -.010, np.maximum(inside, -(d + .008)), .05), .0006); return d, parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); E = EYE; a, b = noise(v, .010, 1), noise(v, .003, 2); eye = np.sqrt((ax - E[0]) ** 2 + (y - E[1]) ** 2 + (z - E[2]) ** 2); green, deep_, cream, lime = np.array([.105, .360, .022]), np.array([.022, .155, .014]), np.array([.78, .74, .46]), np.array([.36, .56, .05])
    c = green * (1 + .10 * a + .06 * b)[:, None]; back = smooth(.045, .066, z + .003 * a); c = c * (1 - back[:, None] * .22) + lime * back[:, None] * .22; body = np.minimum(np.minimum(parts['body'], parts['chest']), parts['head']); limbs = np.minimum.reduce([parts[k] for k in ('armL', 'foreL', 'handL', 'legL', 'shinL', 'footL', 'toesL')]); on = smooth(.001, -.0005, limbs - body)
    under = smooth(.10, -.35, n[:, 2]) * smooth(.036, .030, z) * (1 - on) + on * smooth(-.1, -.6, n[:, 2]) * .7; under = np.maximum(under, smooth(.0010, -.0010, z - line_of(ax, y) + .0035) * (y < -.012) * (1 - on) * .95); edge = np.exp(-((under - .45) / .22) ** 2) * .45; c = c * (1 - edge[:, None]) + deep_ * edge[:, None]; c = c * (1 - under[:, None]) + cream * under[:, None]
    lipline = np.exp(-((z - line_of(ax, y) - .0021) / .0011) ** 2) * (y < CORNER + .003) * (1 - on); c = c * (1 - lipline[:, None] * .7) + np.array([.62, .70, .26]) * lipline[:, None] * .7; pads = np.zeros(len(v))
    for q in ((.0245, -.0355), (.0320, -.0450), (.0405, -.0435), (.0470, -.0335), (.0270, .0), (.0400, -.0105), (.0530, -.0090), (.0630, .0020), (.0610, .0170)): pads = np.maximum(pads, smooth(.0085, .0045, np.hypot(ax - q[0], y - q[1])) * (z < .012) * on)
    c = c * (1 - pads[:, None] * .85) + np.array([.80, .30, .05]) * pads[:, None] * .85; spots = smooth(1.35, 1.65, noise(v, .0065, 9)) * back * (1 - on); c = c * (1 - spots[:, None] * .55) + np.array([.75, .78, .25]) * spots[:, None] * .55; rim = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0011) ** 2); c = c * (1 - rim[:, None] * .75) + np.array([.03, .05, .008]) * rim[:, None] * .75
    lip = z - line_of(ax, y); deep = smooth(.0003, -.0005, np.abs(lip) - GAP * smooth(CORNER, CORNER - .010, y)) * (y < CORNER); c = c * (1 - deep[:, None]) + np.array([.30, .07, .07]) * deep[:, None]; return np.clip(c, 0, 1), .30 + .05 * a + .10 * under, np.concatenate([np.stack([x * 0, y * 0 + 1, z * 0], 1), 0 * z[:, None]], 1)


def warts(t, p):
    g, v, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeBump'); v.inputs['Scale'].default_value = 620; t.links.new(g.outputs['Position'], v.inputs['Vector']); b.invert = True; b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .35, .0004; t.links.new(v.outputs['Distance'], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def eyes():
    """Gold with fine black veins, and a pupil that lies on its side."""
    n = 512; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(4); veins = nd.gaussian_filter(g.standard_normal((n, n)), 3); veins /= veins.std(); pupil = np.hypot(x / .62, y / .40); c = np.array([.86, .52, .06]) * (1 + .22 * np.sin(a * 40 + veins * 2) * r)[..., None]; c = c * (1 - np.clip(veins - .9, 0, .8)[..., None]); c = c * np.clip((.98 - r) / .12, .05, 1)[..., None]; k = np.clip((pupil - 1) / .10, 0, 1)[..., None]; c = c * k + .002; ring = np.exp(-((pupil - 1.14) / .07) ** 2)[..., None]; c = c * (1 - ring) + np.array([.95, .75, .25]) * ring; Image.fromarray((srgb(np.clip(c, 0, 1)) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('frog', WORK, JOINTS, UP, shape, skin, (-.074, -.078, -.003), (.074, .076, .078), STEP, 13000, 1024, {'': .004, 'body': .010, 'chest': .010, 'head': .007, 'armL': .004, 'foreL': .003, 'handL': .003, 'legL': .005, 'shinL': .003, 'footL': .002, 'toesL': .002}, (('foreL', 'armL', .004), ('handL', 'foreL', .003), ('shinL', 'legL', .006), ('footL', 'shinL', .003), ('toesL', 'footL', .003)), bumps=warts, cage=(.0008, .0024))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(ax, y); high = GAP * smooth(CORNER, CORNER - .010, y); front = smooth(CORNER + .002, CORNER - .006, y); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < high, -lip * .97, -side * high * np.exp(-(over / .002) ** 2)) * front], 1)); below = smooth(.0003, -.0003, lip) * smooth(-.016, -.007, lip) * smooth(CORNER + .006, CORNER - .010, y) * (z > .017); a = math.radians(26); dy, dz = y - CORNER, z - .041; b.key('open', np.stack([zero, below * (dy * math.cos(a) - dz * math.sin(a) - dy), below * (dy * math.sin(a) + dz * math.cos(a) - dz)], 1))
    sac = np.exp(-((ax / .024) ** 2 + ((y + .040) / .022) ** 2 + ((z - .024) / .012) ** 2)) * (z < .040); b.key('croak', np.stack([x * sac * .55, -sac * .011, -sac * .010], 1)); cheek = np.exp(-(((ax - .026) / .007) ** 2 + ((y + .019) / .007) ** 2 + ((z - .043) / .005) ** 2)); b.key('smile', np.stack([np.sign(x) * cheek * .0012, cheek * .0012, cheek * .0026], 1))
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.085, .29, .020), .4); [b.eye(k, EYE, BALL, ball, wet, lid, turn=52, upper=(62, 152), lower=(-58, -150)) for k in 'LR']; b.save(OUT)


if __name__ == '__main__': main()
