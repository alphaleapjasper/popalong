"""The crow that has seen it all: python3 studio/shots/crow.py <out.glb> [--step=.0016] [--look]
Its body, its head, its beak and its feet. The feathers of its wings and its tail are put on in the app (src/film/Crow.ts), one by one, because they have to fold.
--blue is a small blue bird instead, with a rounder head, a short beak and a pale belly. --robin is a round robin."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth, srgb  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / OUT.stem; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0016))
ROBIN = '--robin' in sys.argv; BLUE = ROBIN or '--blue' in sys.argv
EYE, BALL = np.array([.0250 if BLUE else .0235, -.1245, .3110]), .0088 if BLUE else .0072
#: Where the beak opens, and where it ends.
GAPE, TIP = (-.1300, .3005), (-.1760, .2945) if BLUE else (-.2080, .2900)
JOINTS = {
    'body': (0, .010, .180), 'neck': (0, -.060, .232), 'head': (0, -.098, .292), 'jaw': (0, GAPE[0], GAPE[1]), 'tail': (0, .098, .152),
    'legL': (.028, .008, .130), 'shinL': (.033, .036, .080), 'footL': (.033, -.004, .012),
}
UP = {'neck': 'body', 'head': 'neck', 'jaw': 'head', 'tail': 'body', 'legL': 'body', 'shinL': 'legL', 'footL': 'shinL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}


def shape(P):
    s = Space(np.stack(P)); parts = {}
    parts['body'] = smin(smin(s.ball((0, -.040, .198), (.052, .064, .060)), s.ball((0, .022, .172), (.050, .074, .051)), .03), s.ball((0, .088, .154), (.029, .050, .025)), .03)
    if ROBIN: parts['body'] = smin(parts['body'], s.ball((0, -.030, .195), (.066, .074, .070)), .02)
    parts['neck'] = s.bone((0, -.052, .222), (0, -.092, .282), .050 if ROBIN else .043, .040 if ROBIN else .034)
    head = smin(s.ball((0, -.110, .3055), (.0345, .0400, .0350)) if BLUE else s.ball((0, -.112, .3040), (.0300, .0370, .0300)), s.ball((0, -.128, .2990), (.0205, .0230, .0190)), .012); head = smin(head, s.ball(EYE + (-.002, .004, .001), BALL * 1.35), .008); parts['head'] = head
    parts['legL'] = smin(s.ball((.029, .012, .128), (.021, .030, .036)), s.bone((.031, .022, .104), (.033, .034, .086), .012, .0062), .012); parts['tail'] = s.ball((0, .118, .146), (.022, .030, .012))
    d = smin(parts['body'], parts['neck'], .030); d = smin(d, head, .022); d = smin(d, parts['tail'], .018); d = smin(d, parts['legL'], .014); d = smax(d, -(np.sqrt((s.ax - EYE[0]) ** 2 + (s.y - EYE[1]) ** 2 + (s.z - EYE[2]) ** 2) - BALL * 1.05), .002); return d, parts


def skin(v, n, parts):
    """Black, but every feather has an edge that is a little blue or violet."""
    x, y, z = v.T; ax = np.abs(x); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); a, b = noise(v, .012, 1), noise(v, .030, 2); c = np.array([.0115, .0120, .0155]) * (1 + .35 * a + .20 * b)[:, None]; sheen = np.clip(.5 + .5 * b, 0, 1)[:, None]; c = c + (np.array([.004, .006, .018]) * sheen + np.array([.010, .004, .016]) * (1 - sheen)) * .8; 
    if ROBIN: bib = (np.maximum(smooth(-.045, -.075, y) * smooth(.165, .185, z), smooth(-.105, -.120, y) * (z > .28)) * smooth(.030, .010, (z - .325) + .25 * np.clip(-.13 - y, -1, 0)))[:, None]; pale = (smooth(.0, -.7, n[:, 2]) * smooth(.21, .17, z))[:, None]; c = np.array([.135, .088, .046]) * (1 + .16 * a + .10 * b)[:, None]; bib = bib * (1 - np.clip(smooth(.306, .320, z) * smooth(-.146, -.132, y) + smooth(-.104, -.090, y) * (z > .275), 0, 1))[:, None]; grey = np.clip(np.exp(-((y + .050) / .016) ** 2) * (z > .17), 0, 1)[:, None] * .6; c = c * (1 - grey) + np.array([.26, .27, .28]) * grey; c = c * (1 - pale) + np.array([.72, .66, .56]) * pale; c = c * (1 - bib) + np.array([.72, .150, .020]) * (1 + .12 * a)[:, None] * bib
    elif BLUE: pale = np.clip(smooth(.05, -.75, n[:, 2]) * smooth(.235, .175, z) + smooth(-.2, -.8, n[:, 1]) * smooth(.275, .240, z) * smooth(.04, -.02, y), 0, 1)[:, None]; top = np.array([.016, .125, .56]) * (1 + .16 * a + .10 * b)[:, None]; crown_ = (smooth(.285, .315, z) * smooth(-.05, -.08, y))[:, None]; top = top * (1 - crown_) + np.array([.030, .235, .78]) * crown_; c = top * (1 - pale) + np.array([.80, .72, .60]) * pale; mask = (np.exp(-((z - .3045 - .1 * (y + .12)) / .0050) ** 2) * smooth(-.105, -.118, y) * (z > .295))[:, None]; c = c * (1 - mask * .85) + .012 * mask * .85
    ring = np.exp(-(np.maximum(eye - BALL * 1.06, 0) / .0018) ** 2); c = c * (1 - ring[:, None] * .5) + np.array([.030, .030, .034]) * ring[:, None] * .5; rough = np.full(len(v), .46) + .05 * a
    front = smooth(-.136, -.150, y); hair = .0046 + .0070 * np.exp(-(((y + .118) / .035) ** 2 + ((z - .262) / .026) ** 2)) + .0050 * smooth(.140, .105, z) * (ax > .012); hair *= 1 - .65 * smooth(-.085, -.110, y) * (z > .285); hair = np.minimum(hair, .0008 + .30 * np.maximum(eye - BALL * 1.1, 0)); hair = hair * (1 - front) + .0030 * front; way = np.stack([x * 5, .9 + 0 * z, -.55 + 0 * z], 1); on = smooth(-.120, -.140, y)[:, None]; way = way * (1 - on) + np.array([0, -1, -.1]) * on; way = way + np.stack([noise(v, .03, 21), noise(v, .03, 22), noise(v, .03, 23)], 1) * .15; return np.clip(c, 0, 1), np.clip(rough, .1, 1), np.concatenate([way, hair[:, None]], 1)


def feathers(t, p):
    """The small feathers of its body, like tiles on a roof."""
    g, m, v, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeBump'); m.inputs['Scale'].default_value = (95, 60, 72); t.links.new(g.outputs['Position'], m.inputs[0]); t.links.new(m.outputs[0], v.inputs['Vector']); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .22, .0016; b.invert = True; t.links.new(v.outputs['Distance'], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def beak(upper):
    """One half of it: hollow where the other one meets it, and thinner towards its tip."""
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); n, k = 26, 22; rows = []
    for i in range(n + 1):
        t = i / n; y = GAPE[0] + .012 + (TIP[0] - GAPE[0] - .012) * t; line = GAPE[1] - .0030 * math.sin(t * 2.6) + (TIP[1] - GAPE[1]) * t * .55; end = max(0, 1 - ((t - .80) / .20) ** 2) ** .5 if t > .80 else 1; wide = (.0125 * (1 - t) ** .75 + .0020) * end + .0002; high = ((.0150 if upper else .0092) * (1 - t ** 1.5 * .80)) * end + .0002; drop = (.0044 if upper else 0) * max(0, (t - .72) / .28) ** 2; row = []
        for j in range(k + 1): a = math.pi * j / k; row.append(m.verts.new((math.cos(a) * wide, y - (.0025 if upper else -.0040) * t, line - drop + (math.sin(a) ** .85 * high if upper else -math.sin(a) ** .85 * high) + (.0006 if upper else -.0006))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(k): m.faces.new((a[j], a[j + 1], b[j + 1], b[j]) if upper else (a[j + 1], a[j], b[j], b[j + 1]))
        m.faces.new((a[0], b[0], b[-1], a[-1]) if upper else (a[-1], b[-1], b[0], a[0]))
    m.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(m, faces=m.faces); return m


def leg(sx, part):
    """The part that has scales, and its toes: three in front, one at the back, and a claw on each."""
    m = bmesh.new()
    def tube(line, r, seg=12):
        prev = None
        for i, (p, w) in enumerate(zip(line, r)):
            p = Vector(p); d = (Vector(line[min(i + 1, len(line) - 1)]) - Vector(line[max(i - 1, 0)])).normalized(); e = d.cross(Vector((1, 0, .01))).normalized(); g = d.cross(e); ring = [m.verts.new(p + (e * math.cos(a) + g * math.sin(a)) * w) for a in np.arange(seg) * 2 * math.pi / seg]
            [m.faces.new((prev[j], prev[(j + 1) % seg], ring[(j + 1) % seg], ring[j])) for j in range(seg)] if prev else m.faces.new(ring[::-1]); prev = ring
        m.faces.new(prev)
    heel, foot = Vector(JOINTS['shinL']), Vector(JOINTS['footL'])
    if part == 'shin': t = np.linspace(-.06, 1.0, 40); tube([heel.lerp(foot, k) for k in t], [.0040 + .0014 * math.exp(-((k - 0) / .10) ** 2) + .0012 * math.exp(-((k - 1) / .10) ** 2) + .00028 * math.sin(k * 95) for k in t])
    else:
        for a, long in ((0, .036), (28, .029), (-30, .028), (180, .025)):
            a = math.radians(a); d = Vector((math.sin(a), -math.cos(a), 0)); t = np.linspace(0, 1, 26); tube([foot + d * (long * k) + Vector((0, 0, -.0075 * k ** .5 + .0022 * abs(math.sin(k * 9.4)) * (1 - k))) for k in t], [.0040 * (1 - .42 * k) + .0004 * math.sin(k * 40) for k in t]); end = foot + d * long + Vector((0, 0, -.0070)); tube([end + d * (.010 * k) + Vector((0, 0, .0030 * math.sin(k * 2.6) - .0040 * k * k)) for k in np.linspace(0, 1, 9)], [.0023 * (1 - k * .93) for k in np.linspace(0, 1, 9)], 8)
    if sx < 0: m.transform(Matrix.Diagonal((-1, 1, 1, 1)))
    bmesh.ops.recalc_face_normals(m, faces=m.faces); return m


def eyes():
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); t = np.clip((r - .50) / .42, 0, 1)[..., None]; c = np.array([.060, .030, .014]) * (1 - t) + np.array([.022, .012, .008]) * t; hole = np.clip((r - .50) / .05, 0, 1)[..., None]; c = c * hole + .0015 * (1 - hole); e = np.clip((r - .92) / .06, 0, 1)[..., None]; c = c * (1 - e) + np.array([.05, .05, .055]) * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def main():
    b = Body('crow', WORK, JOINTS, UP, shape, skin, (-.075, -.175, .070), (.075, .165, .350), STEP, 9000, 1024, {'': .012, 'body': .022, 'neck': .022, 'head': .014, 'legL': .008, 'tail': .010}, (), feathers)
    eyes(); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.035, .035, .040), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=62, upper=(48, 152), lower=(-48, -150)) for k in 'LR']
    horn = paint(WORK, 'horn', (.018, .018, .021), .30); b.add('beak', beak(True), horn, 'head'); b.add('beak-low', beak(False), horn, 'jaw'); scale = paint(WORK, 'scale', (.020, .019, .020), .42); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=14, v_segments=8, radius=1); m.transform(Matrix.Translation((0, -.146 if BLUE else -.160, .2965)) @ Matrix.Diagonal((.0040, .0160 if BLUE else .0260, .0014, 1))); b.add('tongue', m, paint(WORK, 'tongue', (.30, .06, .06), .35), 'jaw')
    for sx, k in ((1, 'L'), (-1, 'R')): b.add(f'shin{k}-shape', leg(sx, 'shin'), scale, f'shin{k}'); b.add(f'foot{k}-shape', leg(sx, 'foot'), scale, f'foot{k}')
    b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, -.02, .18), .46)


if __name__ == '__main__': main()
