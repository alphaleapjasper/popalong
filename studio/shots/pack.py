"""What an astronaut carries on the back: air, water and a radio in a quilted bag, with hoses that go round to the front of the suit.
python3 studio/shots/pack.py <out.glb>   In metres, as the suit was modelled: its origin is where the suit has its own, and it faces -y."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy import ndimage as nd
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, mesh_of  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'pack'; WORK.mkdir(parents=True, exist_ok=True); STEP = .0026
#: The middle of the bag, and half of how large it is.
MID, HALF = np.array([0, .262, .285]), np.array([.225, .098, .290])
rng = np.random.default_rng(3)


def smax(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)
def smin(a, b, k): return -smax(-a, -b, k)


def grown():
    low = MID - HALF - .03; n = np.ceil((HALF * 2 + .06 + (0, 0, .09)) / STEP).astype(int); x, y, z = np.meshgrid(*((low[i] + np.arange(n[i]) * STEP - MID[i]).astype(np.float32) for i in range(3)), indexing='ij'); noise = lambda *w: (lambda q: q / q.std())(nd.gaussian_filter(rng.standard_normal(n).astype(np.float32), w))
    def box(cx, cy, cz, a, b, c, r): q = [np.abs(x - cx) - a + r, np.abs(y - cy) - b + r, np.abs(z - cz) - c + r]; return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
    bag = box(0, 0, -.02, HALF[0], HALF[1], HALF[2] - .02, .040); top = box(0, -.006, HALF[2] - .010, HALF[0] * .94, HALF[1] * .90, .062, .030); d = smin(bag, top, .010); line = lambda a, w: np.exp(-(a / w) ** 2); back = np.clip((y + .02) / .03, 0, 1)
    # Seams, a flap with a hem, and quilting that is softer between its lines.
    seam = line(np.abs(np.abs(x) - .150), .0030) * back + line(z - .196, .0032) + line(z + .150, .0030) * back; flap = (np.maximum(np.abs(x) - .118, np.abs(z + .02) - .125) < 0) * (y > 0); hem = line(np.maximum(np.abs(x) - .118, np.abs(z + .02) - .125), .0030) * (y > 0)
    puff = .0030 * (np.sin(x * 2 * math.pi / .075) * np.sin(z * 2 * math.pi / .097)) + noise(7, 7, 9) * .0011 + noise(3, 3, 3) * .00045; d = d - puff - .0026 * flap + seam * .0042 + hem * .0030; d = np.minimum(d, box(0, HALF[1] + .004, .145, .070, .006, .026, .004))
    v, f, _, _ = marching_cubes(nd.gaussian_filter(d, .6), 0, spacing=(STEP,) * 3); return v + low, f


def tube(m, path, r, sides=12, rings_=False):
    p = [Vector(q) for q in path]; rings = []; side = None
    for i, q in enumerate(p):
        way = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized(); up = way.cross(side); k = r * (1 + (.09 * (i % 2) if rings_ else 0)); rings.append([m.verts.new(q + (side * math.cos(a) + up * math.sin(a)) * k) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): m.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    m.faces.new(rings[0][::-1]); m.faces.new(rings[-1])


def curve(points, n):
    p = [Vector(q) for q in points]; p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2): out += [.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3) for t in map(float, np.linspace(0, 1, n, endpoint=False))]
    return [*out, p[-2]]


def paint(name, colour, rough, metal=0.0): m = bpy.data.materials.new(name); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (*colour, 1); k['Roughness'].default_value = rough; k['Metallic'].default_value = metal; return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; v, f = grown(); me = bpy.data.meshes.new('fine'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); fine = link(bpy.data.objects.new('fine', me)); me.shade_smooth()
    if sum(p.normal.z for p in me.polygons if p.center.z > MID[2] + HALF[2] * .9) < 0: me.flip_normals()
    m = paint('fine', (.6, .575, .52), .86); t = m.node_tree; q, n, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeBump'); n.inputs['Scale'].default_value = 700; b.inputs['Distance'].default_value = .0003; t.links.new(q.outputs['Position'], n.inputs['Vector']); t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], t.nodes['Principled BSDF'].inputs['Normal']); me.materials.append(m)
    o = link(fine.copy()); o.data = me.copy(); o.name = 'bag'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; z = o.modifiers.new('d', 'DECIMATE'); z.ratio = 6500 / len(f); bpy.ops.object.modifier_apply(modifier=z.name); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); o.data.uv_layers[0].name = 'UVMap'
    size = 1024; k = bpy.data.materials.new('pack'); k.use_nodes = True; t = k.node_tree; o.data.materials.clear(); o.data.materials.append(k); s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; e = s.render.bake; e.use_selected_to_active = True; e.cage_extrusion, e.max_ray_distance, e.margin = .005, .013, 10; got = {}
    for name, what, samples in (('normal', 'NORMAL', 10), ('ao', 'AO', 32)):
        i = bpy.data.images.new(name, size, size, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; w = t.nodes.new('ShaderNodeTexImage'); w.image = i; t.nodes.active = w; s.cycles.samples = samples; bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=what); a = np.empty(size * size * 4, np.float32); i.pixels.foreach_get(a); got[name] = a.reshape(size, size, 4)[::-1, :, :3].copy()
    ao = nd.gaussian_filter(got['ao'][:, :, 0], .8); r = np.random.default_rng(5); dirt = np.clip(.5 + sum(nd.zoom(r.standard_normal((a, a)), size / a, order=3)[:size, :size] * w for a, w in ((7, .20), (30, .16), (120, .10))), 0, 1)[..., None] * .30; c = np.array([.60, .575, .52]) * (1 - dirt) + np.array([.26, .25, .235]) * dirt; c = c * (.55 + .45 * ao[..., None]); c = 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055; save = lambda n_, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / n_); save('pack-colour.png', c); save('pack-normal.png', got['normal']); save('pack-orm.png', np.stack([ao, np.full_like(ao, .86), ao * 0], -1)); bpy.data.objects.remove(fine); t.nodes.clear(); out, p = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeBsdfPrincipled'); t.links.new(p.outputs[0], out.inputs[0])
    def tex(n_, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / n_)); i.image.colorspace_settings.name = space; return i.outputs[0]
    t.links.new(tex('pack-colour.png', 'sRGB'), p.inputs['Base Color']); q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('pack-orm.png', 'Non-Color'), q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic']); q = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('pack-normal.png', 'Non-Color'), q.inputs[1]); t.links.new(q.outputs[0], p.inputs['Normal'])
    # Hoses: blue for what goes in, red for what comes out. They end at the connectors on the chest.
    blue, red, black, strap = paint('hose-blue', (.045, .085, .20), .55), paint('hose-red', (.24, .035, .030), .55), paint('fitting', (.03, .03, .032), .4, .6), paint('strap', (.42, .40, .36), .85); all_ = [o]
    for sx, x, z, mat, low in ((1, .0765, .351, blue, .02), (-1, .0765, .351, blue, .0), (1, .0765, .272, red, -.05), (-1, .0765, .272, red, -.07)):
        path = curve([(sx * .200, .215, z - .02 + low), (sx * .262, .120, z - .055 + low), (sx * .262, .000, z - .075 + low), (sx * .205, -.112, z - .060 + low * .6), (sx * .130, -.172, z - .025), (sx * x, -.150, z)], 13); m = bmesh.new(); tube(m, path, .0128, 10, True); q = mesh_of('hose', m, mat); q.data.shade_smooth(); all_.append(q); m = bmesh.new(); tube(m, [(sx * x, -.158, z), (sx * x, -.112, z)], .0215, 18); tube(m, [(sx * .188, .222, z - .02 + low), (sx * .214, .200, z - .025 + low)], .019, 14); q = mesh_of('fit', m, black); q.modifiers.new('e', 'EDGE_SPLIT'); q.data.shade_smooth(); all_.append(q)
    for sx in (1, -1):  # And the straps over her shoulders.
        m = bmesh.new(); w = .019; path = curve([(sx * .120, .175, .545), (sx * .124, .080, .5985), (sx * .122, -.010, .588), (sx * .118, -.075, .530), (sx * .112, -.108, .455)], 9); rows = [[m.verts.new(p_ + Vector((k_ * w, 0, 0)) + n_) for k_ in (-1, 1)] for p_, n_ in ((p_, Vector((0, 0, .004))) for p_ in path)]; [m.faces.new((a[0], a[1], b[1], b[0])) for a, b in zip(rows, rows[1:])]; q = mesh_of('strap', m, strap); z = q.modifiers.new('s', 'SOLIDIFY'); z.thickness = .004; q.data.shade_smooth(); all_.append(q)
    for q in all_:
        q.data.uv_layers or q.data.uv_layers.new(name='UVMap'); bpy.context.view_layer.objects.active = q; bpy.ops.object.select_all(action='DESELECT'); q.select_set(True); [bpy.ops.object.modifier_apply(modifier=k_.name) for k_ in list(q.modifiers)]
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in all_]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); o.name = 'pack'; bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_yup=True, export_tangents=True); print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons))


main()
