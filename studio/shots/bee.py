"""A bumblebee: python3 studio/shots/bee.py <out.glb> [--step=.0024] [--look]
It is made ten times as large as it is, because fur is made for larger animals, and src/film/Bee.ts makes it small again. Its wings are only glass."""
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

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'bee'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0024))
EYE, BALL = np.array([.0400, -.1500, .0060]), .0210
JOINTS = {'body': (0, 0, 0), 'back': (0, .050, .000), 'head': (0, -.105, -.006), 'wingL': (.040, -.030, .062), 'hindL': (.034, -.020, .056)}
UP = {'back': 'body', 'head': 'body', 'wingL': 'body', 'hindL': 'body', 'eyeL': 'head', 'upperL': 'head', 'lowerL': 'head'}
JOINTS |= {k: tuple(EYE) for k in ('eyeL', 'upperL', 'lowerL')}


def shape(P):
    s = Space(np.stack(P)); parts = {}
    parts['body'] = s.ball((0, -.035, .004), (.076, .072, .072)); parts['back'] = smin(s.ball((0, .090, -.010), (.082, .094, .074)), s.ball((0, .160, -.026), (.040, .050, .036)), .03)
    head = smin(s.ball((0, -.134, -.010), (.052, .040, .046)), s.ball((0, -.156, -.032), (.026, .024, .024)), .02); head = smin(head, s.ball(EYE + (-.005, .006, 0), BALL * 1.2), .012); parts['head'] = head
    d = smin(smin(parts['body'], parts['back'], .020), head, .016); d = smax(d, -(np.sqrt((s.ax - EYE[0]) ** 2 + (s.y - EYE[1]) ** 2 + (s.z - EYE[2]) ** 2) - BALL * 1.04), .004); return d, parts


def skin(v, n, parts):
    """Black, with two bands of yellow, and an end that is white."""
    x, y, z = v.T; w = .006 * noise(v, .04, 3); yy = y + w + .10 * z; black, yellow, white = np.array([.022, .017, .014]), np.array([.82, .47, .035]), np.array([.80, .77, .70]); band = lambda a, b: smooth(a - .008, a + .008, yy) * smooth(b + .008, b - .008, yy); c = np.tile(black, (len(v), 1))
    for a, b, q in ((-.092, -.052, yellow), (.052, .092, yellow), (.140, .300, white)): k = band(a, b)[:, None]; c = c * (1 - k) + q * k
    face = np.exp(-((x / .028) ** 2 + ((z + .006) / .030) ** 2)) * smooth(-.150, -.166, y); c = c * (1 - face[:, None] * .7) + yellow * .8 * face[:, None] * .7; c = c * (1 + .14 * noise(v, .010, 1))[:, None]; eye = np.sqrt((np.abs(x) - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2)
    hair = .030 - .014 * smooth(.09, .17, y) - .012 * smooth(-.10, -.13, y); hair = np.minimum(hair, .001 + .5 * np.maximum(eye - BALL * 1.06, 0)); hair *= 1 - .8 * smooth(-.166, -.176, y); return np.clip(c, 0, 1), np.full(len(v), .6), np.concatenate([n * .7 + np.array([0, .75, 0]) + np.stack([noise(v, .04, 21), noise(v, .04, 22), noise(v, .04, 23)], 1) * .25, hair[:, None]], 1)


def eyes():
    n = 256; g = np.random.default_rng(2); y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); hole = np.clip((r - .52) / .06, 0, 1)[..., None]; c = np.array([.15, .070, .022]) * hole + .003 * (1 - hole); e = np.clip((r - .86) / .1, 0, 1)[..., None]; c = c * (1 - e) + .012 * e; Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(WORK / 'eye.png')


def wing(long, wide, sx, sweep):
    """One wing as it lies on the air, with veins that stand out."""
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); rows, cols = 14, 8; g = []
    for i in range(rows + 1):
        t = i / rows; w = wide * (.16 + 1.0 * math.sin(math.pi * min(1, .08 + .86 * t)) ** .8) * (1 - .10 * t); row = []
        for j in range(cols + 1): u = j / cols; x = long * t; y = -w * .30 + w * u + sweep * t; row.append(m.verts.new((x * sx, y, .010 * math.sin(t * 2.6) + .004 * math.sin(u * 9 + t * 5))))
        g.append(row)
    for i in range(rows):
        for j in range(cols):
            f = m.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])[::sx])
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))[::sx]): l[uv].uv = (a / rows, b / cols)
    return m


def veins():
    """Where the wing is thick, and where one sees through it."""
    w, h = 512, 256; y, x = np.mgrid[0:h, 0:w]; x, y = x / w, y / h; a = np.full((h, w), .16); c = np.ones((h, w, 3)) * np.array([.55, .46, .34]); edge = np.exp(-(y / .035) ** 2)
    for p, q, r_ in (((0, .3), (1, .42), .010), ((0, .34), (.85, .75), .010), ((0, .40), (.5, .95), .009), ((.35, .33), (.45, .56), .007), ((.55, .37), (.66, .66), .007), ((.72, .39), (.80, .73), .006), ((.22, .42), (.30, .72), .006), ((.45, .56), (.95, .62), .006)): d = np.array(q) - np.array(p); t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / (d @ d), 0, 1); e = np.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1] + .03 * np.sin(t * 5)); edge = np.maximum(edge, np.exp(-(e / r_) ** 2))
    a = a + edge * .75; c = c * (1 - edge[..., None]) + np.array([.09, .045, .02]) * edge[..., None]; Image.fromarray((np.concatenate([srgb(c), np.clip(a, 0, 1)[..., None]], -1) * 255).astype(np.uint8)[::-1], 'RGBA').save(WORK / 'wing.png')


def main():
    b = Body('bee', WORK, JOINTS, UP, shape, skin, (-.10, -.19, -.10), (.10, .22, .09), STEP, 5000, 512, {'': .02, 'back': .03, 'head': .012}, ()); eyes(); veins()
    ball, wet, lid = paint(WORK, 'eye', rough=.3, colour='eye.png'), paint(WORK, 'wet', (0, 0, 0), .03), paint(WORK, 'lid', (.10, .06, .02), .6); [b.eye(k, EYE, BALL, ball, wet, lid, turn=34, upper=(52, 152), lower=(-54, -150)) for k in 'LR']
    glass = bpy.data.materials.new('wing'); glass.use_nodes = True; t = glass.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / 'wing.png')); p = t.nodes['Principled BSDF']; t.links.new(i.outputs[0], p.inputs['Base Color']); t.links.new(i.outputs[1], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .15; glass.surface_render_method = 'BLENDED'; glass.use_backface_culling = False
    dark = paint(WORK, 'leg', (.025, .018, .014), .45); horn = bmesh.new(); legs = bmesh.new()
    def tube(m, line, r, seg=8):
        prev = None
        for k, (q, w) in enumerate(zip(line, r)):
            q = Vector(q); d = (Vector(line[min(k + 1, len(line) - 1)]) - Vector(line[max(k - 1, 0)])).normalized(); e = d.cross(Vector((.3, .1, 1))).normalized(); g = d.cross(e); ring = [m.verts.new(q + (e * math.cos(a) + g * math.sin(a)) * w) for a in np.arange(seg) * 2 * math.pi / seg]; [m.faces.new((prev[j], prev[(j + 1) % seg], ring[(j + 1) % seg], ring[j])) for j in range(seg)] if prev else m.faces.new(ring[::-1]); prev = ring
        m.faces.new(prev)
    for sx, k in ((1, 'L'), (-1, 'R')):
        for name, long, wide, sweep in (('wing', .235, .078, .030), ('hind', .150, .056, .050)): m = wing(long, wide, sx, sweep); at = JOINTS[f'{name}L']; m.transform(Matrix.Translation((at[0] * sx, at[1], at[2]))); b.add(f'{name}{k}-shape', m, glass, f'{name}{k}')
        tube(horn, [(sx * .014, -.168, .012), (sx * .022, -.190, .030), (sx * .034, -.214, .030), (sx * .046, -.232, .016)], (.0050, .0042, .0044, .0036))
        for y, fold in ((-.070, -.03), (-.030, .01), (.015, .05)): tube(legs, [(sx * .040, y, -.052), (sx * .072, y + fold, -.082), (sx * .064, y + fold * 2.2, -.118), (sx * .054, y + fold * 2.8 + .008, -.142)], (.0085, .0075, .0055, .0030))
    bmesh.ops.recalc_face_normals(horn, faces=horn.faces); bmesh.ops.recalc_face_normals(legs, faces=legs.faces); b.add('horns', horn, dark, 'head'); b.add('legs', legs, dark, 'body'); b.save(OUT)
    if '--look' in sys.argv:
        import puppy
        puppy.OUT, puppy.WORK = OUT, WORK; puppy.look((0, 0, 0), .62)


if __name__ == '__main__': main()
