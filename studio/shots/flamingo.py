"""The pink flamingo: python3 studio/shots/flamingo.py <out.glb> [--step=.0032]
As tall as a child, on legs like reeds. Its neck has nine joints, because it has to reach the water. Its beak points to -y."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth  # noqa: E402
from fruit import blade, stalk, two_sided  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'flamingo'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0032))
NECK = [(0, -.090, .665), (0, -.150, .690), (0, -.196, .740), (0, -.212, .805), (0, -.196, .872), (0, -.164, .932), (0, -.136, .992), (0, -.128, 1.052), (0, -.146, 1.104)]
THICK = [.050, .040, .033, .029, .0265, .025, .0245, .024, .025]
from scipy.interpolate import CubicSpline  # noqa: E402
LINE, WIDE = CubicSpline(np.linspace(0, 1, 9), np.array(NECK))(np.linspace(0, 1, 49)), CubicSpline(np.linspace(0, 1, 9), THICK)(np.linspace(0, 1, 49))
EYE, BALL = np.array([.0225, -.1830, 1.1330]), .0070
JOINTS = {'body': (0, .050, .625), 'head': (0, -.158, 1.120), 'jaw': (0, -.196, 1.112), 'tail': (0, .190, .640), 'legL': (.036, .055, .560), 'shinL': (.038, .092, .300), 'footL': (.038, .062, .012)} | {f'neck{i}': p for i, p in enumerate(NECK[:-1])} | {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}
UP = {'neck0': 'body', 'head': 'neck7', 'jaw': 'head', 'tail': 'body', 'legL': 'body', 'shinL': 'legL', 'footL': 'shinL', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'} | {f'neck{i}': f'neck{i - 1}' for i in range(1, 8)}


def shape(P):
    s = Space(np.stack(P)); parts = {}; parts['body'] = smin(smin(s.ball((0, .040, .630), (.084, .150, .088)), s.ball((0, -.045, .640), (.066, .075, .070)), .04), s.ball((0, .150, .640), (.045, .090, .044)), .05); parts['tail'] = s.ball((0, .225, .645), (.026, .055, .020))
    for i in range(8): parts[f'neck{i}'] = s.bone(NECK[i], NECK[i + 1], THICK[i], THICK[i + 1])
    head = smin(s.ball((0, -.178, 1.1260), (.0285, .0420, .0310)), s.bone((0, -.190, 1.118), (0, -.222, 1.104), .0235, .0165), .012); head = smin(head, s.ball(EYE + (-.002, .003, 0), BALL * 1.3), .006); parts['head'] = head
    parts['legL'] = smin(s.ball((.034, .050, .565), (.040, .058, .062)), s.bone((.036, .060, .530), (.038, .080, .400), .026, .0095), .03)
    neck = None
    for i in range(len(LINE) - 1): one = s.bone(tuple(LINE[i]), tuple(LINE[i + 1]), WIDE[i], WIDE[i + 1]); neck = one if neck is None else np.minimum(neck, one)
    d = smin(parts['body'], parts['tail'], .03); d = smin(d, parts['legL'], .025); d = smin(d, neck, .035); d = smin(d, head, .010); d = smax(d, -(np.sqrt((s.ax - EYE[0]) ** 2 + (s.y - EYE[1]) ** 2 + (s.z - EYE[2]) ** 2) - BALL * 1.05), .002); return d, parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); a, b = noise(v, .05, 1), noise(v, .018, 2); eye = np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2); pink, deep, pale = np.array([.86, .255, .290]), np.array([.80, .085, .125]), np.array([.95, .58, .56]); c = pink * (1 + .07 * a + .05 * b)[:, None]; k = np.clip(smooth(.80, 1.05, z) * .75 + smooth(.60, .52, z) * .5, 0, 1)[:, None]; c = c * (1 - k) + deep * k; low = (smooth(.2, -.8, n[:, 2]) * smooth(.70, .62, z) * smooth(.52, .56, z) * .5)[:, None]; c = c * (1 - low) + pale * low; face = (smooth(-.188, -.200, y) * (z > 1.05))[:, None]; c = c * (1 - face) + np.array([.92, .66, .58]) * face; ring = np.exp(-(np.maximum(eye - BALL * 1.05, 0) / .0022) ** 2)[:, None]; c = c * (1 - ring * .7) + np.array([.75, .30, .28]) * ring * .7; bare = smooth(.44, .41, z)[:, None]; c = c * (1 - bare) + np.array([.80, .24, .26]) * bare
    return np.clip(c, 0, 1), .62 + .05 * a, np.concatenate([np.stack([x * 0, y * 0 + 1, z * 0], 1), 0 * z[:, None]], 1)


def feathers(t, p):
    g, m, v, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeBump'); m.inputs['Scale'].default_value = (105, 80, 66); t.links.new(g.outputs['Position'], m.inputs[0]); t.links.new(m.outputs[0], v.inputs['Vector']); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .32, .003; b.invert = True; t.links.new(v.outputs['Distance'], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def beak(upper):
    """It is bent in the middle, as if somebody had shut it in a door, and black where it ends."""
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); line = [Vector(q) for q in ((0, -.206, 1.1100), (0, -.226, 1.1040), (0, -.243, 1.0930), (0, -.254, 1.0770), (0, -.258, 1.0590), (0, -.2565, 1.0430), (0, -.2520, 1.0310))]; n, k = 36, 18; f = CubicSpline(np.linspace(0, 1, 7), np.array(line)); rows = []
    for i in range(n + 1):
        t = i / n; p = Vector(f(t)); d = Vector(f(t, 1)).normalized(); up = Vector((0, d.z, -d.y)); up = up if up.z > 0 or up.y < 0 else -up; end = max(0, 1 - max(0, (t - .82) / .18) ** 2) ** .5; wide = (.0165 * (1 - t) ** .5 + .0042) * end + .0002; high = (.0150 * (1 - t * .72) if upper else .0135 * (.75 + .5 * math.sin(t * math.pi)) * (1 - .55 * t)) * end + .0002; row = []
        for j in range(k + 1): a = math.pi * j / k; o = math.sin(a) ** .85 * high; row.append(m.verts.new(p + Vector((math.cos(a) * wide, 0, 0)) + up * (o + .0004 if upper else -o - .0004)))
        rows.append(row)
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        faces = [m.faces.new((a[j], a[j + 1], b[j + 1], b[j]) if upper else (a[j + 1], a[j], b[j], b[j + 1])) for j in range(k)] + [m.faces.new((a[0], b[0], b[-1], a[-1]) if upper else (a[-1], b[-1], b[0], a[0]))]
        for q in faces:
            for l in q.loops: l[uv].uv = (.5, (i + .5) / n)
    q = m.faces.new(rows[-1]); [setattr(l[uv], 'uv', (.5, .99)) for l in q.loops]; bmesh.ops.recalc_face_normals(m, faces=m.faces); return m


def main():
    soft = {'': .014, 'body': .035, 'neck0': .026, 'head': .012, 'legL': .020, 'tail': .02} | {f'neck{i}': .013 for i in range(1, 8)}
    b = Body('flamingo', WORK, JOINTS, UP, shape, skin, (-.110, -.262, .385), (.110, .300, 1.185), STEP, 14000, 1024, soft, [(f'neck{i}', f'neck{i - 1}', .020) for i in range(1, 8)], feathers, cage=(.003, .009)); import crow; crow.WORK = WORK
    from PIL import Image; q = 256; yy, xx = np.mgrid[0:q, 0:q] / (q - 1) * 2 - 1; r = np.hypot(xx, yy); c = np.where((r < .46)[..., None], .002, np.array([.80, .52, .06])); Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(WORK / 'eye.png'); ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.78, .34, .32), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=70, upper=(54, 152), lower=(-54, -150)) for k in 'LR']
    h = 128; t = 1 - np.arange(h) / (h - 1); k = np.clip((t - .50) / .06, 0, 1)[:, None]; c = np.array([.90, .62, .52]) * (1 - k) + np.array([.012, .011, .012]) * k; Image.fromarray(np.repeat((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, None], 8, 1)).save(WORK / 'horn.png'); horn = paint(WORK, 'horn', rough=.34, colour='horn.png'); b.add('beak', beak(True), horn, 'head'); b.add('beak-low', beak(False), horn, 'jaw')
    # Its folded wings: row over row, the longest at the back, and black ones that hardly show.
    g = 96; y, x = np.mgrid[0:g, 0:g] / (g - 1); line = .5 + .5 * np.sin((np.abs(x - .5) * 40 + (1 - y) * 60)); c = np.array([.90, .235, .270]) * (.86 + .10 * line + .22 * np.exp(-((x - .5) / .035) ** 2) - .12 * np.abs(x - .5) * 2)[..., None]; c = c * (.72 + .36 * (1 - y))[..., None]; Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(WORK / 'plume.png'); pink, black = two_sided(paint(WORK, 'plume', rough=.55, colour='plume.png')), two_sided(paint(WORK, 'plume-black', (.014, .012, .014), .5)); r_ = np.random.default_rng(4); round_ = lambda t: min(1, .25 + 2.4 * t) * max(0, 1 - max(0, (t - .72) / .28) ** 2.2) ** .5
    for sx in (1, -1):
        m, m2 = bmesh.new(), bmesh.new()
        for i in range(9): u = i / 8; blade(m2, (sx * (.066 - .02 * u), .110 + .030 * u, .640 - .020 * u), (-sx * .10, 1, -.26), (sx, 0, .35), .150 + .02 * u, .0125, .12, .15, 10, 4, round_)
        for row, (n, long, wide, yy0, yy1, zz) in enumerate(((13, .175, .0165, .000, .125, .648), (13, .125, .0165, -.030, .100, .664), (13, .092, .0155, -.055, .075, .680), (12, .066, .0145, -.072, .050, .693), (10, .050, .0135, -.080, .020, .704))):
            for i in range(n):
                u = i / (n - 1); py = yy0 + (yy1 - yy0) * u; pz = zz - .052 * (1 - u) * (1 if row < 3 else .6) + r_.normal(0, .002); q_ = max(0, 1 - ((py - .040) / .152) ** 2 - ((pz - .630) / .090) ** 2) ** .5; px = .0855 * q_ + .004 + .0022 * row; blade(m, (sx * px, py, pz), (-sx * .16, 1, -.34 + .22 * u + r_.normal(0, .03)), (sx, 0, .30), long * r_.uniform(.92, 1.08), wide, .22, .18, 9, 4, round_)
        b.add(f'wing{sx}', m, pink, 'body'); b.add(f'quills{sx}', m2, black, 'body')
    m = bmesh.new()
    for i in range(11): u = i / 10 * 2 - 1; blade(m, (u * .022, .205, .652 - .006 * abs(u)), (u * .30, 1, -.18), (0, 0, 1), .105 - .02 * u * u, .0145, .25, .15, 9, 4, round_)
    b.add('tail-plumes', m, pink, 'tail'); rosy, knob = paint(WORK, 'reed', (.80, .22, .25), .5), paint(WORK, 'foot', (.70, .16, .20), .55)
    for sx, k in ((1, 'L'), (-1, 'R')):
        hip, heel, foot = Vector((.038, .080, .400)), Vector(JOINTS['shinL']), Vector(JOINTS['footL']); side = lambda p: Vector((p[0] * sx, p[1], p[2])); m = bmesh.new(); t = np.linspace(0, 1, 26); stalk(m, [side(hip.lerp(heel, float(q))) for q in t], [float(.0088 - .0012 * q + .0050 * math.exp(-((q - 1) / .07) ** 2)) for q in t]); b.add(f'thigh{k}', m, rosy, f'leg{k}'); m = bmesh.new(); stalk(m, [side(heel.lerp(foot, float(q))) for q in np.linspace(-.02, 1, 34)], [float(.0072 + .0052 * math.exp(-(q / .05) ** 2) + .0026 * math.exp(-((q - 1) / .05) ** 2)) for q in np.linspace(0, 1, 34)]); b.add(f'shank{k}', m, rosy, f'shin{k}'); m = bmesh.new()
        tips = [foot + Vector((.045 * q, -.075 + .012 * abs(q), -.009)) for q in (-1, 0, 1)]; [stalk(m, [side(foot), side(foot.lerp(e, .5) + Vector((0, 0, .002))), side(e)], [.0062, .0045, .0024]) for e in tips]
        for a_, b_ in zip(tips, tips[1:]): f = m.faces.new([m.verts.new(side(q)) for q in (foot + Vector((0, 0, -.004)), a_ + Vector((0, .006, 0)), (a_ + b_) / 2 + Vector((0, .016, 0)), b_ + Vector((0, .006, 0)))]); f.smooth = True
        b.add(f'web{k}', m, two_sided(knob), f'foot{k}')
    b.save(OUT)


if __name__ == '__main__': main()
