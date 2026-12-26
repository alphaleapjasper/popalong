"""Somebody who lives on the Moon: as tall as a toddler, soft and a little damp, with large eyes and two lights on its head. It is grown as one
body, like something that is alive, and not put together from parts. python3 studio/shots/alien.py <out.glb>
It stands on the ground and looks towards -y in Blender, which is towards the reader in the app."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import cv2
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy import ndimage as nd
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, mesh_of  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'alien'; WORK.mkdir(parents=True, exist_ok=True)
STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0024)); LOW, HIGH = np.array([-.305, -.235, -.006]), np.array([.305, .195, .80])
EYE, BALL = np.array([.0855, -.1020, .5380]), .0640
rng = np.random.default_rng(12)
JOINTS = {
    'hips': (0, .0, .150), 'chest': (0, .006, .300), 'head': (0, .010, .410), 'footL': (.072, .004, .070),
    'armL': (.098, .004, .350), 'foreL': (.170, -.012, .278), 'handL': (.214, -.052, .212), 'fingerL0': (.232, -.074, .187), 'fingerL1': (.216, -.090, .182), 'fingerL2': (.196, -.080, .190),
    'antL0': (.052, -.004, .655), 'antL1': (.074, -.012, .712),
}
UP = {'chest': 'hips', 'head': 'chest', 'footL': 'hips', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'fingerL0': 'handL', 'fingerL1': 'handL', 'fingerL2': 'handL', 'antL0': 'head', 'antL1': 'antL0'}


#: Its mouth: how wide and how high it is when it is open, and the line along which it shuts.
WIDE, GAP = .080, .0115
def line_of(ax): return .4475 + 2.0 * ax ** 2 + 60 * ax ** 4


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)


def shape(P):
    """How far every place is from its skin. Also from each part of it, for the bones."""
    x, y, z = P; ax = np.abs(x)
    def ball(c, r): r = np.broadcast_to(np.asarray(r, float), 3); q = np.sqrt(((ax - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2); return (q - 1) * r.min() if r.min() == r.max() else (q - 1) * q / np.maximum(np.sqrt(((ax - c[0]) / r[0] ** 2) ** 2 + ((y - c[1]) / r[1] ** 2) ** 2 + ((z - c[2]) / r[2] ** 2) ** 2), 1e-6)
    def bone(a, b, ra, rb): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((ax - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / (d @ d), 0, 1); return np.sqrt((ax - a[0] - t * d[0]) ** 2 + (y - a[1] - t * d[1]) ** 2 + (z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)
    J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}
    parts['hips'] = smin(ball((0, .004, .165), (.128, .112, .125)), ball((0, -.018, .150), (.112, .108, .100)), .03); parts['chest'] = bone((0, .004, .20), (0, .006, .372), .104, .066)
    head = smin(ball((0, .012, .545), (.182, .150, .142)), ball((0, .034, .590), (.150, .135, .115)), .05); head = smin(head, ball((.074, -.070, .470), (.078, .062, .056)), .045); head = smin(head, ball((0, -.082, .462), (.085, .055, .048)), .04); head = smin(head, bone((0, .012, .47), (0, .008, .395), .085, .060), .04)
    # The rims of its eyes, a small bump of a nose, and ears like the fins of a fish.
    rim = np.abs(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.02) - .010; front = (y - EYE[1]) * .93 - (ax - EYE[0]) * .30 + .0; head = smin(head, smax(rim, front - .012 - .030, .010) if False else ball(EYE + np.array([.004, .006, 0]), BALL * 1.16), .030)
    head = smin(head, ball((0, -.142, .4985), (.022, .016, .012)), .022); fin = bone((.170, .020, .530), (.236, .050, .560), .020, .006); parts['head'] = smin(head, fin, .026)
    parts['footL'] = smin(bone((.070, .004, .120), (.074, .002, .050), .052, .036), ball((.078, -.034, .026), (.046, .070, .027)), .022)
    for tx, ty in ((.050, -.094), (.080, -.106), (.108, -.092)): parts['footL'] = smin(parts['footL'], ball((tx, ty, .021), (.019, .023, .0195)), .012)
    parts['armL'] = bone(J['armL'], J['foreL'], .034, .025); parts['foreL'] = bone(J['foreL'], J['handL'], .025, .0205); parts['handL'] = ball(J['handL'] + (.002, -.012, -.010), (.025, .026, .022))
    for i, tip in enumerate(((.244, -.098, .160), (.217, -.121, .154), (.187, -.103, .168))): parts[f'fingerL{i}'] = smin(bone(J[f'fingerL{i}'], tip, .0105, .0085), ball(tip, .0145), .010)
    parts['antL0'] = bone((.048, -.002, .640), J['antL1'], .0100, .0058); parts['antL1'] = smin(bone(J['antL1'], (.092, -.022, .752), .0058, .0052), ball((.095, -.0235, .760), .0135), .006)
    d = smin(parts['hips'], parts['chest'], .06); d = smin(d, parts['head'], .050); d = smin(d, parts['footL'], .030); arm = smin(smin(parts['armL'], parts['foreL'], .012), parts['handL'], .014)
    for i in range(3): arm = smin(arm, parts[f'fingerL{i}'], .008)
    d = smin(d, arm, .026); d = smin(d, smin(parts['antL0'], parts['antL1'], .003), .016)
    # Where its eyes are there is room for them. Its mouth is a long line that turns up at both ends.
    d = smax(d, -(np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.060), .010)
    # It is grown with its mouth open, so that there is an inside. The skin knows how to shut it.
    lip = z - line_of(ax); inside = np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1; edge = np.sqrt(np.minimum(np.abs(inside) * GAP, .05) ** 2 + (d - .0005) ** 2) - .0058; d = smin(d, np.where(y < -.03, edge, .05), .006); d = smax(d, -np.where(y < -.03, np.maximum(inside * GAP, -(d + .046)), .05), .003)
    for n_ in (1,): d = d + .0045 * np.exp(-(((ax - .012) / .0042) ** 2 + ((z - .5005) / .0036) ** 2)) * (y < -.12)
    # A soft fold under its eyes, one over its belly, and a dent where its chest begins.
    d = d + .0022 * np.exp(-((np.sqrt((ax - EYE[0]) ** 2 + (z - EYE[2] + .004) ** 2) - BALL * 1.42) / .0050) ** 2) * (z < EYE[2] - .02) * (y < -.05); d = d + .003 * np.exp(-((z - .262 + .9 * ax ** 2) / .008) ** 2) * (y < .02) * (ax < .10)
    return d, parts


def noise(v, size, seed): g = nd.gaussian_filter(np.random.default_rng(seed).standard_normal((40, 40, 40)), .8, mode='wrap'); g /= g.std(); return nd.map_coordinates(g, (v / size % 40).T, order=1, mode='grid-wrap')


def dots(v, cell, seed, keep=1.0):
    """How near every place is to the middle of a freckle, in cells."""
    c = np.floor(v / cell).astype(int); best = np.full(len(v), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                k = c + (dx, dy, dz); h = np.sin(k @ np.array([127.1, 311.7, 74.7]) + seed) * 43758.5453; a = h % 1; b = (h * 1.7) % 1; e = (h * 2.3) % 1; w = (h * 3.1) % 1; p = (k + np.stack([a, b, e], 1)) * cell; best = np.minimum(best, np.where(w < keep, np.linalg.norm(v - p, axis=1) / cell / (.55 + .75 * w / keep), 9))
    return best


def skin_of(v, n, parts):
    """What colour it is: like shallow water on its back, like sand on its belly, with freckles, and blushing cheeks."""
    x, y, z = v.T; ax = np.abs(x); belly = np.clip((-n[:, 1] * .85 - .10 + .25 * (z < .30)) * 1.5, 0, 1) * np.clip((.150 - ax) / .05, 0, 1) * np.where(z < .36, 1, 0) * np.clip((.36 - z) / .05, 0, 1); throat = np.exp(-(((z - .415) / .038) ** 2 + (ax / .085) ** 2)) * (n[:, 1] < 0); belly = np.maximum(belly, throat * .9); muzzle = np.exp(-(((z - .452) / .034) ** 2 + (ax / .085) ** 2)) * (y < -.08)
    back, sand = np.array([.070, .270, .255]), np.array([.62, .55, .40]); violet = np.array([.185, .130, .330]); up = np.clip((z - .50) / .16, 0, 1) * np.clip((y + .06) / .10, 0, 1); c = back * (1 + .20 * noise(v, .045, 1) + .10 * noise(v, .013, 2))[:, None]; c = c * (1 - up[:, None] * .75) + violet * up[:, None] * .75; c = c * (1 - belly[:, None]) + sand * (1 + .06 * noise(v, .02, 3))[:, None] * belly[:, None]; c = c * (1 - muzzle[:, None] * .42) + sand * muzzle[:, None] * .42
    f = np.clip((.40 - dots(v, .026, 1, .55)) / .12, 0, 1) * (1 - belly) * (.4 + .6 * (n[:, 2] > -.2)); c = c * (1 - f[:, None] * .62) + np.array([.018, .070, .085]) * f[:, None] * .62; s = np.clip((.36 - dots(v, .012, 5, .5)) / .12, 0, 1) * (1 - belly * .7); c = c * (1 + s[:, None] * .45)
    blush = np.exp(-(((ax - .108) / .030) ** 2 + ((z - .468) / .022) ** 2)) * (y < -.03); c = c * (1 - blush[:, None] * .55) + np.array([.66, .19, .17]) * blush[:, None] * .55; tips = np.zeros(len(v))
    for i in range(3): tips = np.maximum(tips, np.clip((.004 - parts[f'fingerL{i}']) / .004, 0, 1) * (z < .172))
    c = c * (1 - tips[:, None] * .6) + np.array([.70, .33, .25]) * tips[:, None] * .6; edge = np.exp(-((np.sqrt((ax - EYE[0]) ** 2 + (y - EYE[1]) ** 2 + (z - EYE[2]) ** 2) - BALL * 1.02) / .010) ** 2); c = c * (1 - edge[:, None] * .5) + np.array([.030, .060, .075]) * edge[:, None] * .5
    fin = np.clip((ax - .185) / .03, 0, 1) * (z > .45); c = c * (1 - fin[:, None] * .7) + np.array([.52, .20, .24]) * fin[:, None] * .7; bulb = np.clip((.0195 - np.sqrt((ax - .095) ** 2 + (y + .0235) ** 2 + (z - .760) ** 2)) / .004, 0, 1); glow = np.maximum(bulb, .55 * np.clip((.30 - dots(v, .021, 9, .42)) / .08, 0, 1) * np.clip((ax - .125) / .03, 0, 1) * (z > .50) * (y > -.08)); c = c * (1 - glow[:, None]) + np.array([.30, .85, .78]) * glow[:, None]
    lip = z - line_of(ax); u = (np.sqrt((ax / WIDE) ** 2 + (lip / GAP) ** 2) - 1) * GAP; lips = np.exp(-(u / .0050) ** 2) * (y < -.05); c = c * (1 - lips[:, None] * .5) + np.array([.34, .110, .115]) * lips[:, None] * .5; deep = np.clip(-n[:, 1] * -1 + .2, 0, 1) * 0 + np.clip(-(u + .0005) / .0012, 0, 1) * (ax < WIDE) * (y < -.02) * (np.abs(lip) < GAP * 1.4); c = c * (1 - deep[:, None]) + np.array([.115, .018, .024]) * deep[:, None]
    rough = np.clip(.40 + .10 * noise(v, .01, 6) + .16 * belly - .12 * s, .2, .8); return np.clip(c, 0, 1), rough, glow


def eyes():
    """An eye like a pool: gold round a wide pupil, then green, then a dark edge."""
    n = 1024; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); g = np.random.default_rng(3); I, U = .800, .400; t = np.clip((r - U) / (I - U), 0, 1)
    ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(g.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6); fibre = ring(70, 1) * .5 + ring(170, 1) * .6 + ring(420, 1) * .5; wave = np.sin(a * 34 + 4 * np.sin(a * 5) + t * 9)
    gold, green, deep = np.array([.62, .36, .065]), np.array([.055, .30, .22]), np.array([.010, .045, .065]); k = np.clip(t * 1.9 - .15 + ring(40, 1) * .10, 0, 1)[..., None]; c = gold * (1 - k) + green * k; k = np.clip((t - .62) / .34, 0, 1)[..., None] ** 1.4; c = c * (1 - k) + deep * k; c = c * np.clip(1 + (fibre * .30 + wave * .10) * (.3 + np.sin(math.pi * t)), .25, 2.2)[..., None]; c = c * np.clip((r - U + .012) / .024, 0, 1)[..., None] + .003
    white = np.array([.30, .30, .27]) * (1 - .6 * np.clip((r - I) / .20, 0, 1))[..., None]; e = np.clip((r - I + .02) / .045, 0, 1)[..., None]; c = c * (1 - e) + white * e; c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / 'alien-eye-colour.png')


def paint(name, dye=(1, 1, 1), rough=.5, **pictures):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*dye, 1); p.inputs['Roughness'].default_value = rough
    def tex(f, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f)); i.image.colorspace_settings.name = space; return i.outputs[0]
    if 'colour' in pictures: t.links.new(tex(pictures['colour'], 'sRGB'), p.inputs['Base Color'])
    if 'orm' in pictures: q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex(pictures['orm'], 'Non-Color'), q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic'])
    if 'normal' in pictures: q = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex(pictures['normal'], 'Non-Color'), q.inputs[1]); t.links.new(q.outputs[0], p.inputs['Normal'])
    return m


def shell(name, side, r, top, mat, keep):
    """One lid: a piece of a ball round the eye. It turns about the eye when it shuts."""
    m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); rows, cols = 12, 28; g = []
    for i in range(rows + 1):
        e = math.radians(keep[0] + (keep[1] - keep[0]) * i / rows); row = []
        for j in range(cols + 1): a = math.radians(-98 + 196 * j / cols); k = r * (1 + (.035 * math.exp(-((i) / 1.1) ** 2))); d = Vector((math.sin(a) * math.cos(e * 0) , -math.cos(a) * math.cos(e), math.cos(a) * math.sin(e))) ; row.append(m.verts.new(Vector(EYE * (side, 1, 1)) + d.normalized() * k))
        g.append(row)
    for i in range(rows):
        for j in range(cols):
            for l, (u, v) in zip(m.faces.new((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])).loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uv].uv = (u / cols, v / rows)
    bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of(name, m, mat); o.data.shade_smooth()
    if sum(p.normal.dot(p.center - Vector(EYE * (side, 1, 1))) for p in o.data.polygons) < 0: o.data.flip_normals()
    return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; n = np.ceil((HIGH - LOW) / STEP).astype(int); G = np.meshgrid(*((LOW[i] + np.arange(n[i]) * STEP).astype(np.float32) for i in range(3)), indexing='ij'); d, _ = shape(G); print('grown', n, d.min().round(3)); v, f, _, _ = marching_cubes(nd.gaussian_filter(d, .6), 0, spacing=(STEP,) * 3); v += LOW; print('fine', len(v))
    me = bpy.data.meshes.new('fine'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); fine = link(bpy.data.objects.new('fine', me)); me.shade_smooth()
    if sum(p.normal.z for p in me.polygons if p.center.z > .70) < 0: me.flip_normals()
    normal = np.empty(len(v) * 3); me.vertices.foreach_get('normal', normal); normal = normal.reshape(-1, 3); _, parts = shape(v.T); c, rough, glow = skin_of(v, normal, parts); put = lambda name, q: me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([q, np.ones((len(q), 1))], 1).astype(np.float32).ravel()); put('dye', c); put('shine', np.stack([glow, rough, glow * 0], 1))
    m = bpy.data.materials.new('fine'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; a, b = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeVertexColor'); a.layer_name, b.layer_name = 'dye', 'shine'; t.links.new(a.outputs[0], p.inputs['Base Color']); t.links.new(b.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1; me.materials.append(m)
    # Skin like that of a frog: small round bumps, and finer ones between them.
    at, q1, q2, add, bump = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeTexVoronoi'), t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeMath'), t.nodes.new('ShaderNodeBump'); q1.feature = 'SMOOTH_F1'; q1.inputs['Scale'].default_value = 210; q2.inputs['Scale'].default_value = 420; q2.inputs['Detail'].default_value = 3; t.links.new(at.outputs['Position'], q1.inputs['Vector']); t.links.new(at.outputs['Position'], q2.inputs['Vector']); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = -1.1; t.links.new(q1.outputs['Distance'], add.inputs[0]); t.links.new(q2.outputs[0], add.inputs[2]); bump.inputs['Distance'].default_value = .0011; bump.inputs['Strength'].default_value = .75; t.links.new(add.outputs[0], bump.inputs['Height']); t.links.new(bump.outputs[0], p.inputs['Normal'])
    o = link(fine.copy()); o.data = me.copy(); o.name = 'skin'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; z = o.modifiers.new('fewer', 'DECIMATE'); z.ratio = 22000 / len(f); bpy.ops.object.modifier_apply(modifier=z.name); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.005); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); o.data.uv_layers[0].name = 'UVMap'
    size = 1024; k = bpy.data.materials.new('b'); k.use_nodes = True; t = k.node_tree; o.data.materials.clear(); o.data.materials.append(k); s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; e = s.render.bake; e.use_selected_to_active = True; e.cage_extrusion, e.max_ray_distance, e.margin = .004, .011, 10; got = {}
    for name, what, samples in (('colour', 'DIFFUSE', 4), ('shine', 'EMIT', 4), ('normal', 'NORMAL', 10), ('ao', 'AO', 24)):
        img = bpy.data.images.new(name, size, size, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples
        if name == 'ao': [m.node_tree.links.remove(k_) for k_ in list(p.inputs['Normal'].links)]; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .12  # Bumps that small throw no shadow.
        bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=what, **({'pass_filter': {'COLOR'}} if what == 'DIFFUSE' else {})); q = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(q); got[name] = q.reshape(size, size, 4)[::-1, :, :3].copy()
    ao = nd.gaussian_filter(got['ao'][:, :, 0], 1); c = np.clip(got['colour'], 0, 1); c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); save = lambda n_, q: Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f'alien-{n_}.png'); save('colour', c); save('normal', got['normal']); save('orm', np.stack([np.maximum(ao, .12), got['shine'][:, :, 1], got['shine'][:, :, 0] * 0], -1)); save('glow', np.repeat(got['shine'][:, :, :1], 3, 2)); bpy.data.objects.remove(fine); eyes()
    o.data.materials.clear(); hide = paint('alien', colour='alien-colour.png', orm='alien-orm.png', normal='alien-normal.png'); t = hide.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / 'alien-glow.png')); t.links.new(i.outputs[0], t.nodes['Principled BSDF'].inputs['Emission Color']); t.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1; o.data.materials.append(hide)
    # The bones, and how much of its skin goes with each.
    names = {}
    for name, p in JOINTS.items():
        names[name] = (Vector(p), UP.get(name))
        if 'L' in name: names[name.replace('L', 'R', 1)] = (Vector((-p[0], p[1], p[2])), (UP.get(name) or '').replace('L', 'R', 1) or None)
    for side, sx in (('L', 1), ('R', -1)):
        for part in ('eye', 'upper', 'lower'): names[f'{part}{side}'] = (Vector(EYE * (sx, 1, 1)), 'head')
    data = bpy.data.armatures.new('Alien'); rig = link(bpy.data.objects.new('Alien', data)); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for name, (at_, _) in names.items(): b = data.edit_bones.new(name); b.head = at_; b.tail = at_ + Vector((0, 0, .03)); b.roll = 0
    for name, (_, up) in names.items():
        if up: data.edit_bones[name].parent = data.edit_bones[up]
    bpy.ops.object.mode_set(mode='OBJECT'); w = np.array([q.co[:] for q in o.data.vertices]); _, parts = shape(w.T); order = [k_ for k_ in JOINTS]; near = np.stack([parts[k_] for k_ in order], 1); spread = np.array([.030 if k_ in ('hips', 'chest', 'head') else .013 if k_ == 'footL' or k_.startswith('arm') else .008 for k_ in order]); g = np.exp(-np.maximum(near - near.min(1, keepdims=True), 0) / spread)
    # A joint bends over a little length, not in one line.
    for a_, b_ in (('foreL', 'armL'), ('handL', 'foreL'), ('antL1', 'antL0')):
        i, j = order.index(a_), order.index(b_); axis = np.array(JOINTS[a_]) - np.array(JOINTS[b_]); axis /= np.linalg.norm(axis); q = (np.abs(w) * (1, 0, 0) + w * (0, 1, 1) - JOINTS[a_]) @ axis; both = g[:, i] + g[:, j]; k_ = np.clip(q / .022 + .5, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); inside = np.maximum(g[:, i], g[:, j]) > .35; g[:, i] = np.where(inside, both * k_, g[:, i]); g[:, j] = np.where(inside, both * (1 - k_), g[:, j])
    g /= g.sum(1, keepdims=True); groups = {k_: o.vertex_groups.new(name=k_) for k_ in names}
    for i, row in enumerate(g):
        for j in np.argsort(row)[-4:]:
            if row[j] > .01: k_ = order[j]; k_ = k_.replace('L', 'R', 1) if 'L' in k_ and w[i, 0] < 0 else k_; groups[k_].add([i], float(row[j]), 'REPLACE')
    # Ways for its mouth to move, which are written down as other shapes of the same skin.
    x, y, z = w.T; ax = np.abs(x); lip = z - line_of(ax); front = np.clip((-y - .03) / .05, 0, 1); high = GAP * np.sqrt(np.clip(1 - (ax / WIDE) ** 2, 0, 1)); side = np.sign(lip); over = np.maximum(np.abs(lip) - high, 0); near_ = np.exp(-(lip / .032) ** 2) * front * np.clip((.135 - ax) / .04, 0, 1); below = np.clip(-lip / .006 + .5, 0, 1); o.shape_key_add(name='Basis')
    def key(name, move): o.shape_key_add(name=name).data.foreach_set('co', (w + move).astype(np.float32).ravel()); o.data.shape_keys.key_blocks[name].value = 0
    shut = np.where(np.abs(lip) < high, -lip * .96, -side * high * np.exp(-(over / .024) ** 2)) * front; open_ = below * np.exp(-(np.minimum(lip + high, 0) / .034) ** 2) * front * np.clip(1 - (ax / (WIDE * 1.15)) ** 2, 0, 1)
    key('shut', np.stack([x * 0, x * 0, shut], 1)); key('open', np.stack([x * 0, open_ * .003, -open_ * .017 + (1 - below) * near_ * .003], 1)); key('smile', np.stack([np.sign(x) * near_ * np.clip(ax / .07, 0, 1) ** 2 * .009, near_ * np.clip(ax / .08, 0, 1) * .004, near_ * np.clip((ax - .030) / .05, 0, 1) * .012], 1)); key('oh', np.stack([-x * near_ * .42, -near_ * .006, -open_ * .006 + (1 - below) * near_ * .004], 1))
    def bind(q, bone=None):
        q.parent = rig; r = q.modifiers.new('rig', 'ARMATURE'); r.object = rig
        if bone: q.vertex_groups.new(name=bone).add(list(range(len(q.data.vertices))), 1.0, 'REPLACE')
    bind(o); ball, wet = paint('eye', rough=.35, colour='alien-eye-colour.png'), paint('wet', (0, 0, 0), .03); lid = paint('lid', (.062, .185, .175), .40)
    m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=28, v_segments=16, radius=1); m.transform(Matrix.Translation((0, -.082, .4385)) @ Matrix.Diagonal((.044, .038, .0085, 1))); q = mesh_of('tongue', m, paint('tongue', (.42, .10, .11), .30)); q.data.shade_smooth(); q.data.uv_layers.new(name='UVMap'); bind(q, 'head')
    for side, sx in (('L', 1), ('R', -1)):
        m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=40, v_segments=28, radius=BALL * .965); uv = m.loops.layers.uv.new('UVMap'); turn = Matrix.Rotation(math.radians(-2 * sx), 4, 'Z'); inv = turn.inverted()
        for fc in m.faces:
            for l in fc.loops: q = inv @ l.vert.co; l[uv].uv = (.5 + q.x / BALL / .965 * .5, .5 + q.z / BALL / .965 * .5)
        m.transform(Matrix.Translation(EYE * (sx, 1, 1))); q = mesh_of(f'eye{side}', m, ball); q.data.shade_smooth(); bind(q, f'eye{side}')
        m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=40, v_segments=28, radius=BALL); m.transform(Matrix.Translation(EYE * (sx, 1, 1))); q = mesh_of(f'wet{side}', m, wet); q.data.shade_smooth(); q.data.uv_layers.new(name='UVMap'); q.data.uv_layers[0].data.foreach_set('uv', np.tile(np.float32((1, 0)), len(q.data.loops))); bind(q, f'eye{side}')
        bind(shell(f'upper{side}', sx, BALL * 1.042, True, lid, (40, 150)), f'upper{side}'); bind(shell(f'lower{side}', sx, BALL * 1.034, False, lid, (-44, -140)), f'lower{side}')
    for q in bpy.data.objects:  # Nothing may have the same name as a bone.
        if q.type == 'MESH' and q.name in names: q.name = f'{q.name}-shape'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_yup=True, export_morph_normal=False, export_tangents=True); print('written', OUT.stat().st_size // 1024, 'KB', {q.name: len(q.data.polygons) for q in bpy.data.objects if q.type == 'MESH'})


main()
