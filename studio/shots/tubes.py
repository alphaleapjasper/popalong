"""A lamp that counts, for the second page of the space book: a glass tube as tall as a toddler, with a number made of glowing wire inside, as
they were used in control rooms sixty years ago. python3 studio/shots/tubes.py <out.glb>"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, mesh_of  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'tubes'; WORK.mkdir(parents=True, exist_ok=True)
#: The glass: how wide it is at every height above the base, in metres. The base below it.
R, LOW, HIGH = .118, .175, .700
#: The numbers, drawn with a pen that never leaves the paper, in a box one wide and one and a half high.
ARC = lambda x, y, rx, ry, a, b, n=26: [(x + rx * math.cos(math.radians(t)), y + ry * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]
PENS = {
    1: [[(.22, 1.18), (.34, 1.27), (.46, 1.38), (.54, 1.5), (.54, 0)]],
    2: [[*ARC(.5, 1.06, .44, .44, 168, -28), (.80, .72), (.48, .36), (.06, 0), (.96, 0)]],
    3: [[*ARC(.48, 1.12, .40, .38, 150, -80), (.42, .74)], [(.42, .74), *ARC(.48, .38, .46, .38, 88, -150)]],
    4: [[(.70, 0), (.70, 1.5), (.03, .46), (.98, .46)]],
    5: [[(.88, 1.5), (.18, 1.5), (.10, .80), *ARC(.48, .46, .47, .47, 128, -146)]],
}


def wire(m, points, r, sides=8, close=True):
    """A thin round wire along a line."""
    p = [Vector(q) for q in points]; rings = []; side = None
    for i, q in enumerate(p):
        way = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized(); up = way.cross(side)
        rings.append([m.verts.new(q + (side * math.cos(a) + up * math.sin(a)) * r) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): m.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    if close: m.faces.new(rings[0][::-1]); m.faces.new(rings[-1])


def turned(m, line, sides=64, close=False):
    """Something turned on a lathe."""
    rings = [[m.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)] for r, z in line]; faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): faces.append(m.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i])))
    if close: faces += [m.faces.new(rings[0][::-1]), m.faces.new(rings[-1])]
    return faces


def smooth(line, n=5):
    """Rounds the corners of a line."""
    p = [Vector((*q, 0)) for q in line]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        k = min((a - b).length, (c - b).length) * .45; k = min(k, .07); s, e = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        out += [s * float((1 - t) ** 2) + b * float(2 * t * (1 - t)) + e * float(t * t) for t in np.linspace(0, 1, n)]
    return [(q.x, q.y) for q in [*out, p[-1]]]


def paint(name, colour, rough, metal, extra=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (*colour, 1); k['Roughness'].default_value = rough; k['Metallic'].default_value = metal; return m


def plate_picture():
    """The scale round the base: engraved lines and letters, as on an instrument."""
    big = 4; w, h = 1024, 96; i = Image.new('L', (w * big, h * big), 0); d = ImageDraw.Draw(i); f = ImageFont.truetype(str(next(Path('/usr/share/fonts').rglob('DejaVuSans-Bold.ttf'))), 27 * big)
    for k in range(4): d.text(((k + .5) * w * big / 4, h * big * .52), ('LAUNCH CONTROL', 'V 170  mA 2.5', 'T-MINUS', 'V 170  mA 2.5')[(k + 2) % 4], 255, f, anchor='mm')
    for k in range(96): x = (k + .5) * w * big / 96; d.line([x, 0, x, (15 if k % 4 else 22) * big], 255, 2 * big); d.line([x, h * big, x, h * big - (15 if k % 4 else 22) * big], 255, 2 * big)
    ink = np.asarray(i.resize((w, h), Image.LANCZOS), np.float32) / 255; rng = np.random.default_rng(2); brush = np.repeat(rng.normal(0, 1, (h, 1)), w, 1) * .5 + rng.normal(0, 1, (h, w)) * .2
    steel = np.array([.70, .56, .33]) * (1 + brush * .05)[..., None]; c = steel * (1 - ink[..., None]) + np.array([.05, .04, .035]) * ink[..., None]; orm = np.stack([np.ones_like(ink), .30 + ink * .4 + brush * .03, 1 - ink], -1)
    save = lambda n, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / n); save('scale-colour.png', c); save('scale-orm.png', orm)


def grid_picture():
    """The fine mesh round the numbers: hexagons of thin wire, and nothing in between."""
    n = 512; cells = 16; y, x = np.mgrid[0:n, 0:n] / n; s = np.array([1, 3 ** .5]); p = np.stack([x * cells, y * cells * (3 ** .5) / 2 * (14 / (cells * 3 ** .5 / 2) if False else 1)], -1)
    a, b = np.mod(p, s) - s / 2, np.mod(p - s / 2, s) - s / 2; q = np.where(((a ** 2).sum(-1) < (b ** 2).sum(-1))[..., None], a, b); q = np.abs(q); d = .5 - np.maximum(q[..., 0], q[..., 0] * .5 + q[..., 1] * 3 ** .5 / 2); w = np.clip((.075 - d) / .035, 0, 1)
    Image.fromarray((np.stack([np.full_like(w, .44), np.full_like(w, .42), np.full_like(w, .40), w], -1) * 255).astype(np.uint8)).save(WORK / 'grid.png')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); plate_picture(); grid_picture()
    black, brass, steel, glass, digit, silver = paint('bakelite', (.012, .011, .012), .28, 0), paint('brass', (.70, .50, .24), .28, 1), paint('steel', (.55, .54, .52), .32, 1), paint('glass', (1, 1, 1), .03, 0), paint('wire', (.33, .31, .30), .42, 1), paint('getter', (.72, .73, .76), .12, 1)
    things = []
    def add(name, m, mat, sharp=35): bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of(name, m, mat); o.data.shade_smooth(); q = o.modifiers.new('e', 'EDGE_SPLIT'); q.split_angle = math.radians(sharp); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier=q.name); o.data.uv_layers or o.data.uv_layers.new(name='UVMap'); things.append(o); return o
    # The base: a heavy foot, a body of black resin, a brass ring with a scale, and a collar that holds the glass.
    m = bmesh.new(); turned(m, [(0, .012), (.150, .012), (.166, .016), (.172, .026), (.170, .040), (.158, .050), (.150, .054), (.150, .060)]); turned(m, [(.146, .104), (.150, .108), (.150, .122), (.146, .130), (.136, .138), (.129, .142), (.129, .150), (.0, .150)]); add('base', m, black)
    m = bmesh.new(); turned(m, [(.128, .146), (.1335, .148), (.1345, .152), (.1345, .170), (.1330, .174), (.1262, .1765), (.1225, .1765), (.1215, .160)])
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False) + .39:
        c = Vector((math.cos(a) * .1585, math.sin(a) * .1585, .046)); out = Vector((math.cos(a) * .55, math.sin(a) * .55, .83)).normalized(); s = out.orthogonal().normalized(); u = out.cross(s); rows = [[m.verts.new(c + out * h + (s * math.cos(q) + u * math.sin(q)) * r) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)] for h, r in ((-.002, .0085), (.005, .0085), (.0068, .0065))]
        for i, j in zip(rows, rows[1:]):
            for k in range(12): m.faces.new((i[k], i[(k + 1) % 12], j[(k + 1) % 12], j[k]))
        m.faces.new(rows[-1])
    add('collar', m, brass)
    m = bmesh.new(); f = turned(m, [(.150, .060), (.1495, .0605), (.1495, .1035), (.150, .104)], 96); uv = m.loops.layers.uv.new('UVMap')
    for q in m.faces:
        a = [math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi) % 1 for l in q.loops]; a = [b + 1 if max(a) - b > .5 else b for b in a]
        for l, b in zip(q.loops, a): l[uv].uv = (b + .25, np.clip((l.vert.co.z - .0605) / .043, 0, 1))
    scale = bpy.data.materials.new('scale'); scale.use_nodes = True; t = scale.node_tree; p = t.nodes['Principled BSDF']
    def tex(n, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / n)); i.image.colorspace_settings.name = space; return i
    t.links.new(tex('scale-colour.png', 'sRGB').outputs[0], p.inputs['Base Color']); q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('scale-orm.png', 'Non-Color').outputs[0], q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic']); add('scale', m, scale)
    # Rubber feet, and the cable that comes out at the back.
    m = bmesh.new()
    for a in (.6, 2.54, 3.74, 5.68): c = (math.cos(a) * .125, math.sin(a) * .125); fs = turned(m, [(.020, 0), (.023, .003), (.022, .014)], 16, True); [v.co.__setitem__(slice(0, 2), (v.co.x + c[0], v.co.y + c[1])) for v in {v for f_ in fs for v in f_.verts}]
    path = [(0, .140, .032), (0, .185, .031), (.004, .225, .024), (.008, .262, .017), (.004, .300, .017)]
    pts = []; q = [Vector(p) for p in path]; q = [2 * q[0] - q[1], *q, 2 * q[-1] - q[-2]]
    for i in range(1, len(q) - 2): pts += [.5 * ((2 * q[i]) + (-q[i - 1] + q[i + 1]) * t_ + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t_ ** 2 + (-q[i - 1] + 3 * q[i] - 3 * q[i + 1] + q[i + 2]) * t_ ** 3) for t_ in map(float, np.linspace(0, 1, 6, endpoint=False))]
    wire(m, pts, .0095, 10); add('cable', m, paint('rubber', (.02, .02, .021), .62, 0)); m = bmesh.new(); wire(m, [(0, .130, .032), (0, .168, .0315)], .017, 14); add('gland', m, brass)
    # At its other end it is plugged into the cable that runs along behind all of them.
    m = bmesh.new(); wire(m, [(-.052, .318, .019), (-.046, .318, .019), (.046, .318, .019), (.052, .318, .019)], .0215, 16); wire(m, [(.004, .278, .017), (.002, .306, .018)], .0145, 12); add('plug', m, black)
    # What is in the glass: a foot with wires, two discs of mica, three rods, a cup at the back and a mesh in front.
    m = bmesh.new(); turned(m, [(.030, .150), (.034, .165), (.040, .185), (.036, .205), (.018, .216), (0, .218)], 28)
    for z in (.236, .580): turned(m, [(0, z), (.084, z), (.084, z + .0022), (0, z + .0022)], 40)
    add('mica', m, paint('mica', (.62, .60, .55), .35, 0)); m = bmesh.new()
    for x, y in ((-.076, .0), (.076, .0), (0, .062)): wire(m, [(x, y, .214), (x, y, .606)], .0022, 8)
    for a in np.linspace(0, 2 * math.pi, 9, endpoint=False): wire(m, [(math.cos(a) * .024, math.sin(a) * .024, .214), (math.cos(a) * .040, math.sin(a) * .040, .236)], .0011, 5)
    wire(m, [(-.076, 0, .606), (-.03, .02, .632), (.03, .02, .632), (.076, 0, .606)], .0018, 6); add('rods', m, steel)
    m = bmesh.new(); s = [(.074 * math.cos(a), .050 * math.sin(a) + .004) for a in np.linspace(0, math.pi, 22)]; rows = [[m.verts.new((x, y, z)) for x, y in s] for z in (.240, .578)]; [m.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])) for i in range(21)]; add('cup', m, paint('cup', (.05, .05, .052), .45, .8))
    m = bmesh.new(); s = [(.0765 * math.cos(a), -.052 * math.sin(a) + .002) for a in np.linspace(0, math.pi, 30)]; rows = [[m.verts.new((x, y, z)) for x, y in s] for z in (.240, .578)]; uv = m.loops.layers.uv.new('UVMap'); long = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(s, s[1:])])])
    for i in range(29):
        for l, (u, v) in zip(m.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i])).loops, ((long[i], .0), (long[i + 1], .0), (long[i + 1], .338), (long[i], .338))): l[uv].uv = (u / .062, v / .062 / (3 ** .5) * 1.0)
    g = bpy.data.materials.new('mesh'); g.use_nodes = True; t = g.node_tree; p = t.nodes['Principled BSDF']; i = tex('grid.png', 'sRGB'); t.links.new(i.outputs[0], p.inputs['Base Color']); t.links.new(i.outputs[1], p.inputs['Alpha']); p.inputs['Metallic'].default_value = .9; p.inputs['Roughness'].default_value = .4; add('mesh', m, g)
    # The numbers, one behind the other. Whichever is needed glows.
    high = .272 / 1.5
    for n, pens in PENS.items():
        m = bmesh.new(); y = -.026 + (n - 1) * .0105; mid = {1: .46, 4: .50}.get(n, .5)
        for pen in pens:
            line = smooth(pen, 5) if n in (1, 2, 4, 5) else pen; wire(m, [((x - mid) * high * .80, y, .274 + z * high) for x, z in line], .0030, 8)
        add(f'digit{n}', m, digit)
    # The glass itself, with the nipple where the air was drawn out, and the silver mirror that catches what is left of it.
    dome = [(R * math.cos(a), HIGH - .118 * .86 + .118 * .86 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 16)][:-2]; tip = [(.018, HIGH - .0010), (.011, HIGH + .004), (.0085, HIGH + .014), (.0070, HIGH + .024), (.0035, HIGH + .031), (0, HIGH + .033)]
    m = bmesh.new(); turned(m, [(R - .003, LOW - .016), (R, LOW), *dome, *tip], 56); add('glass', m, glass, 180); m = bmesh.new(); turned(m, [((r - .0012), z - .0008) for r, z in dome if z > HIGH - .052] + [(.018, HIGH - .0025), (0, HIGH - .002)], 48); add('getter', m, silver, 180)
    for o in things:
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_yup=True); print('written', OUT.stat().st_size // 1024, 'KB', {o.name: len(o.data.polygons) for o in things})


main()
