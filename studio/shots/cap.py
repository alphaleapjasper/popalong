"""The cap that astronauts wear under the helmet: soft cloth, with padded ears and two microphones. It is grown round Pip's own head.
python3 studio/shots/cap.py <head.blend> <out.blend>"""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Vector
from PIL import Image
from scipy import ndimage as nd
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, mesh_of  # noqa: E402

IN, OUT = Path(sys.argv[1]), Path(sys.argv[2])
STEP = .0013; LOW, HIGH = np.array([-.118, -.105, 1.462]), np.array([.118, .158, 1.752])
MID = np.array([0, .035, 1.59])
#: How far round her face the opening goes: the roll about the way she looks, in degrees, and the angle away from it.
OPEN = [(-90, 54), (-63, 60), (-31, 70), (-5, 76), (16, 76), (45, 62), (68, 50), (90, 45.5)]


def soft_max(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)
def soft_min(a, b, k): return -soft_max(-a, -b, k)


def solid(points, shape):
    """How far every place is from the skin: below 0 inside her head."""
    i = np.round((points - LOW) / STEP).astype(int); ok = ((i >= 0) & (i < shape)).all(1); g = np.zeros(shape, bool); g[tuple(i[ok].T)] = True
    g = nd.binary_dilation(g, iterations=1); g[:, :, 0] = nd.binary_fill_holes(nd.binary_closing(g[:, :, 0], iterations=8)); inside = nd.binary_fill_holes(g); inside = nd.binary_erosion(inside, iterations=1)
    return (nd.distance_transform_edt(~inside) - nd.distance_transform_edt(inside)) * STEP


def scattered(v, f, n, rng):
    a, b, c = (v[f[:, i]] for i in range(3)); s = np.linalg.norm(np.cross(b - a, c - a), axis=1); t = rng.choice(len(f), n, p=s / s.sum()); r = rng.random((n, 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]
    return a[t] + (b - a)[t] * r[:, :1] + (c - a)[t] * r[:, 1:]


def main():
    bpy.ops.wm.open_mainfile(filepath=str(IN)); rng = np.random.default_rng(2); pts = []
    for name, n in (('head', 1500000), ('ScleraL', 60000), ('ScleraR', 60000)):
        o = bpy.data.objects[name]; o.data.calc_loop_triangles(); v = np.array([q.co[:] for q in o.data.vertices]); f = np.array([t.vertices[:] for t in o.data.loop_triangles]); pts.append(scattered(v, f, n, rng))
    shape = np.ceil((HIGH - LOW) / STEP).astype(int); X, Y, Z = np.meshgrid(*(LOW[i] + np.arange(shape[i]) * STEP for i in range(3)), indexing='ij')
    skin = solid(np.concatenate(pts), shape); print('skin', skin.min().round(3), shape)
    # Cloth does not follow an ear. It spans every hollow.
    r = .020; full = nd.distance_transform_edt(skin <= r) * STEP; over = r - full; over = np.where(skin > r, skin, over); over = nd.gaussian_filter(over, 3.2)
    for s in (1, -1): ear = (np.sqrt(((X - s * .070) / .024) ** 2 + ((Y - .050) / .043) ** 2 + ((Z - 1.603) / .049) ** 2) - 1) * .026; over = soft_min(over, ear, .012)
    dx, dy, dz = X - MID[0], Y - MID[1], Z - MID[2]; far = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2) + 1e-9; psi = np.degrees(np.arccos(np.clip(-dy / far, -1, 1))); roll = np.degrees(np.arctan2(dz, np.abs(dx)))
    a, b = np.array(OPEN, float).T; edge = np.interp(roll, a, b); edge = nd.gaussian_filter(edge, 4); face = np.radians(edge - psi) * far  # Above 0 in the opening.
    strap = np.radians(psi - edge - np.interp(roll, [-90, -60, -35, -20], [15, 17, 24, 40])) * far; nape = np.interp(Y, [-.02, .02, .05, .10], [1.560, 1.540, 1.528, 1.520]) - Z
    under = soft_min(strap, nape, .012)  # Below 0 where there is cloth.
    # It wrinkles a little where it is pulled.
    wave = nd.gaussian_filter(rng.standard_normal(shape), (7, 9, 5)); wave /= wave.std(); fine = nd.gaussian_filter(rng.standard_normal(shape), (3, 3, 6)); fine /= fine.std(); out = over - .0052 - wave * .00045 - fine * .00018
    hem = lambda d: np.sqrt((d + .0028) ** 2 + (out + .0014) ** 2) - .0030
    cloth = soft_max(np.maximum(out, -(skin - .0006)), soft_max(face, under, .003), .0022); cloth = soft_min(cloth, hem(face), .0016); cloth = soft_min(cloth, np.maximum(hem(under), face + .004), .0016)
    lies = np.maximum(face, under) + .006
    # Where the pieces are sewn together there is piping: beside the light strip over the top, and round the pads on her ears.
    strip = np.interp(Y, [-.05, .03, .11], [.034, .040, .030]); pipe = np.sqrt((np.abs(X) - strip) ** 2 + (out + .0002) ** 2) - .0014; cloth = soft_min(cloth, np.maximum(pipe, lies), .0009)
    pad = np.sqrt(((Y - .050) / .036) ** 2 + ((Z - 1.603) / .041) ** 2); ring = np.sqrt(((pad - 1) * .038) ** 2 + (out + .0002) ** 2) - .0013; ring = np.where(np.abs(X) > .045, ring, 1); cloth = soft_min(cloth, np.maximum(ring, lies), .0009)
    dip = lambda d, w, deep: deep * np.exp(-(d / w) ** 2); stitch = lambda along: .55 + .45 * np.sign(np.sin(along * 2 * math.pi / .0042)); cloth = cloth + dip(np.abs(np.abs(X) - strip) - .0034, .0009, .0007) * (out < .002) * stitch(Y * .8 + Z) + dip(np.abs(face + .0085), .0009, .0006) * stitch(X + Z) * (out < .002) + dip(np.abs(pad - 1) * .038 - .0027, .0010, .0005) * (np.abs(X) > .045)
    v, f, n, _ = marching_cubes(nd.gaussian_filter(cloth, .55), 0, spacing=(STEP,) * 3); v += LOW; print('cap', len(v), len(f))
    me = bpy.data.meshes.new('cap-fine'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); o = link(bpy.data.objects.new('cap-fine', me)); bpy.context.view_layer.objects.active = o
    # Only the largest piece.
    bm = bmesh.new(); bm.from_mesh(me); seen, best = set(), []
    for q in bm.verts:
        if q in seen: continue
        part, todo = [], [q]; seen.add(q)
        while todo:
            z = todo.pop(); part.append(z)
            for e in z.link_edges:
                w = e.other_vert(z)
                if w not in seen: seen.add(w); todo.append(w)
        if len(part) > len(best): best = part
    keep = set(best); bmesh.ops.delete(bm, geom=[q for q in bm.verts if q not in keep], context='VERTS'); bm.to_mesh(me); bm.free(); o.data.shade_smooth()
    if sum(p.normal.dot(p.center - Vector(MID)) > 0 for p in o.data.polygons) < len(o.data.polygons) / 2: o.data.flip_normals()
    c = np.array([q.co[:] for q in me.vertices]); light = np.abs(c[:, 0]) < np.interp(c[:, 1], [-.05, .03, .11], [.034, .040, .030]); col = me.color_attributes.new('dye', 'FLOAT_COLOR', 'POINT')
    hem_ = np.zeros(len(c)); col.data.foreach_set('color', np.stack([light, hem_, hem_, np.ones(len(c))], 1).astype(np.float32).ravel())
    m = bpy.data.materials.new('cap'); t = m.node_tree if m.node_tree else (setattr(m, 'use_nodes', True) or m.node_tree); p = t.nodes['Principled BSDF']; k = t.nodes.new('ShaderNodeVertexColor'); k.layer_name = 'dye'; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.085, .046, .028, 1); x.inputs[7].default_value = (.66, .63, .57, 1); sep = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(k.outputs[0], sep.inputs[0]); t.links.new(sep.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .85; me.materials.append(m)
    booms(); lighter(o); bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('written')


def weave(m):
    """The cloth itself: a fine twill with a little fluff, and stitches beside every seam."""
    t = m.node_tree; p = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeNewGeometry'); v = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], v.inputs[0])
    def node(kind, **k): n = t.nodes.new(kind); [setattr(n, a, b) for a, b in k.items()]; return n
    def math_(op, a, b=None): n = node('ShaderNodeMath', operation=op); [(t.links.new(q, n.inputs[i]) if hasattr(q, 'node') else setattr(n.inputs[i], 'default_value', q)) for i, q in enumerate((a, b)) if q is not None]; return n.outputs[0]
    f = 2 * math.pi / .00115; one = math_('SINE', math_('MULTIPLY', math_('ADD', v.outputs[2], math_('MULTIPLY', v.outputs[1], .55)), f)); two = math_('SINE', math_('MULTIPLY', math_('SUBTRACT', v.outputs[1], math_('MULTIPLY', v.outputs[0], .8)), f * .9)); cloth = math_('MULTIPLY', one, two)
    n = node('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; n.inputs['Detail'].default_value = 3; t.links.new(g.outputs['Position'], n.inputs['Vector']); h = math_('ADD', math_('MULTIPLY', cloth, .5), n.outputs[0]); b = node('ShaderNodeBump'); b.inputs['Distance'].default_value = .00022; b.inputs['Strength'].default_value = .8; t.links.new(h, b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])


def lighter(fine):
    """A tenth of the triangles. What is lost goes into pictures."""
    s = bpy.context.scene; work = OUT.parent / 'maps'; work.mkdir(exist_ok=True); weave(fine.data.materials[0]); o = link(fine.copy()); o.data = fine.data.copy(); o.name = 'cap'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    q = o.modifiers.new('fewer', 'DECIMATE'); q.ratio = .075; bpy.ops.object.modifier_apply(modifier=q.name); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); o.data.uv_layers[0].name = 'UVMap'; print('cap', len(o.data.polygons), 'triangles')
    n = 1024; m = bpy.data.materials.new('cap'); m.use_nodes = True; t = m.node_tree; o.data.materials.clear(); o.data.materials.append(m); s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; s.render.bake.use_selected_to_active = True; s.render.bake.cage_extrusion = .0022; s.render.bake.max_ray_distance = .006; s.render.bake.margin = 10; got = {}
    for name, kind, samples in (('colour', 'DIFFUSE', 4), ('normal', 'NORMAL', 12), ('ao', 'AO', 48)):
        img = bpy.data.images.new(name, n, n, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples; bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=kind, **({'pass_filter': {'COLOR'}} if kind == 'DIFFUSE' else {})); a = np.empty(n * n * 4, np.float32); img.pixels.foreach_get(a); got[name] = a.reshape(n, n, 4)[::-1, :, :3].copy()
    s.render.bake.use_selected_to_active = False; rng = np.random.default_rng(6); wear = 1 + nd.gaussian_filter(rng.standard_normal((n, n)), 9)[..., None] * .5 + nd.gaussian_filter(rng.standard_normal((n, n)), 1)[..., None] * .10; ao = np.maximum(nd.gaussian_filter(got['ao'][:, :, 0], .8), .34); c = np.clip(got['colour'] * wear * (.62 + .38 * ao[..., None]), 0, 1); c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    save = lambda f, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(work / f); save('cap-colour.png', c); save('cap-normal.png', got['normal']); save('cap-orm.png', np.stack([ao, np.full_like(ao, .86), np.zeros_like(ao)], -1))
    t.nodes.clear(); out, p = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeBsdfPrincipled'); p.name = 'Principled BSDF'; t.links.new(p.outputs[0], out.inputs[0]); i, k, z = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeNormalMap'); i.image = bpy.data.images.load(str(work / 'cap-colour.png')); k.image = bpy.data.images.load(str(work / 'cap-normal.png')); k.image.colorspace_settings.name = 'Non-Color'; t.links.new(i.outputs[0], p.inputs['Base Color']); t.links.new(k.outputs[0], z.inputs[1]); t.links.new(z.outputs[0], p.inputs['Normal']); p.inputs['Roughness'].default_value = .86; fine.hide_render = True


def tube(m, path, radius, sides=8, caps=True):
    path = [Vector(p) for p in path]; rings = []; up = Vector((0, 0, 1))
    for i, p in enumerate(path):
        way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); a = way.cross(up).normalized(); b = way.cross(a); r = radius[i] if hasattr(radius, '__len__') else radius
        rings.append([m.verts.new(p + (a * math.cos(q) + b * math.sin(q)) * r) for q in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): m.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    if caps: m.faces.new(rings[0][::-1]); m.faces.new(rings[-1])


def curve(points, n):
    p = np.array(points, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [*out, p[-2]]


def booms():
    """The two microphones, on thin arms that come out of the pads."""
    arm, foam = bmesh.new(), bmesh.new()
    for s in (1, -1):
        way = curve([(s * .0905, .036, 1.590), (s * .0915, .018, 1.582), (s * .083, -.012, 1.568), (s * .064, -.043, 1.553), (s * .043, -.0635, 1.5445), (s * .031, -.0705, 1.542)], 9); tube(arm, way, .0017)
        tube(arm, [(s * .080, .040, 1.592), (s * .0885, .038, 1.591), (s * .0915, .037, 1.590), (s * .093, .0365, 1.590)], [.0075, .0075, .0068, .0045], 20); tube(arm, way[-4:-1], .0026, 10)
        a, b = Vector(way[-2]), Vector(way[-1]); d = (b - a).normalized(); tube(foam, [b + d * q for q in (-.001, 0, .002, .006, .0095, .0115, .012)], [.0028, .0040, .0050, .0054, .0047, .0028, .0008], 14)
    for name, m, colour, rough in (('boom', arm, (.02, .02, .022, 1), .42), ('foam', foam, (.018, .018, .02, 1), .95)):
        q = bpy.data.materials.new(name); q.use_nodes = True; k = q.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = colour; k['Roughness'].default_value = rough; mesh_of(name, m, q).data.shade_smooth()


main()
