"""The alarm bell of the fire station: a red gong with a hammer, on an iron post, and a red lamp on top.
python3 studio/shots/bell.py <out.glb>. Its parts are called post, gong, hammer and glass; the app shakes them."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'maps'; WORK.mkdir(exist_ok=True); N = 1024
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def cloud(size, seed): g = np.random.default_rng(seed).standard_normal((size, size)).astype(np.float32); return cv2.resize(np.pad(g, 2, mode='wrap'), (N, N), interpolation=cv2.INTER_CUBIC) # noqa: E302


def paint(name, colour, under, rough, metal, chips):
    """Old paint on iron: brush marks, runs, chips down to the metal, and rust at their edges."""
    c = cloud(130, 1) * .5 + cloud(36, 2) * .5 + cloud(300, 3) * .25; gone = np.clip((c - chips) * 5, 0, 1); near = np.clip((cv2.GaussianBlur(gone, (0, 0), 5)) * 2, 0, 1); a = np.array(colour)[None, None] * (1 + .07 * cloud(16, 4) + .05 * cloud(420, 5))[..., None]; k = (near * (1 - gone))[..., None] * .6; a = a * (1 - k) + np.array((.17, .06, .025)) * k; a = a * (1 - gone[..., None]) + np.array(under) * gone[..., None]
    h = -gone * 2 + cloud(500, 6) * .12 + cloud(60, 7) * .3; gx, gy = np.gradient(cv2.GaussianBlur(h, (0, 0), .8), axis=1), np.gradient(cv2.GaussianBlur(h, (0, 0), .8), axis=0); n = np.stack([-gx * 1.6, gy * 1.6, np.ones((N, N))], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); r = np.clip(rough + .06 * cloud(40, 8) + .04 * cloud(300, 9) + gone * .25 + near * .2, .08, 1); o = np.stack([np.ones((N, N)), r, metal + (1 - metal) * gone * .7], -1)
    for part, q in (('colour', np.clip(a, 0, 1) ** (1 / 2.2)), ('normal', n * .5 + .5), ('orm', o)): Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f'{name}-{part}.png')
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; tex = {}
    for part in ('colour', 'normal', 'orm'): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f'{name}-{part}.png')); i.image.colorspace_settings.name = 'sRGB' if part == 'colour' else 'Non-Color'; tex[part] = i.outputs[0]
    s, k = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex['colour'], p.inputs['Base Color']); t.links.new(tex['orm'], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic']); t.links.new(tex['normal'], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal']); return m


RED, IRON, STEEL = paint("red", (.44, .014, .010), (.30, .29, .28), .22, 0, 1.55), paint('iron', (.045, .050, .052), (.26, .25, .24), .42, 0, 1.0), paint('steel', (.62, .62, .61), (.5, .5, .5), .22, 1, 3)
glass = bpy.data.materials.new('glass'); glass.use_nodes = True; glass.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .012, .006, 1); glass.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .08


def put(m, mat, at=(0, 0, 0), smooth=.7):
    """A shape, with its picture laid on from whichever side it faces."""
    uv = m.loops.layers.uv.new('UVMap')
    for f in m.faces:
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops: c = l.vert.co + Vector(at); l[uv].uv = [(c[1], c[2]), (c[0], c[2]), (c[0], c[1])][k][0] * 1.7, [(c[1], c[2]), (c[0], c[2]), (c[0], c[1])][k][1] * 1.7
    me = bpy.data.meshes.new('p'); m.to_mesh(me); m.free(); me.materials.append(mat); me.transform(Matrix.Translation(at)); o = bpy.data.objects.new('p', me); S.collection.objects.link(o); me.shade_smooth(); q = o.modifiers.new('e', 'EDGE_SPLIT'); q.split_angle = smooth; return o


def turned(line, mat, at=(0, 0, 0), n=64, lay=True):
    """Turned on a lathe: `line` is how far from the middle and how high. Lying down it faces the reader."""
    m = bmesh.new(); rows = [[m.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, h in line]
    for p, q in zip(rows, rows[1:]): [m.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i])) for i in range(n)]
    m.faces.new(rows[0][::-1]); m.faces.new(rows[-1]); bmesh.ops.remove_doubles(m, verts=m.verts, dist=1e-6); bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if lay: bmesh.ops.rotate(m, verts=m.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    m.normal_update(); return put(m, mat, at)


def block(size, mat, at, r=.006): m = bmesh.new(); bmesh.ops.create_cube(m, size=1); bmesh.ops.scale(m, vec=size, verts=m.verts); bmesh.ops.bevel(m, geom=m.edges, offset=r, segments=3, affect='EDGES'); m.normal_update(); return put(m, mat, at)


H = 1.86  # How high the middle of the gong is.
post = [turned([(.038, .02), (.038, 2.20)], IRON, lay=False, n=32), block((.34, .30, .022), IRON, (0, 0, .011)), turned([(.062, .02), (.062, .05), (.045, .075), (.038, .08)], IRON, lay=False, n=32), block((.15, .11, .24), RED, (0, -.085, H), .014), turned([(.050, 2.20), (.056, 2.205), (.056, 2.235), (.03, 2.24)], IRON, lay=False, n=40), block((.10, .016, .10), STEEL, (0, -.045, H + .22), .003)]
for x, y in ((-.13, -.11), (.13, -.11), (-.13, .11), (.13, .11)): post.append(turned([(.013, .02), (.013, .034), (.010, .037)], STEEL, (x, y, 0), 6, False))
for dx in (-.055, .055): post.append(turned([(.006, 0), (.006, .008), (.004, .010)], STEEL, (dx, -.140, H + .10), 12))
wire = [(-.052, -.03, .10 + z) for z in np.linspace(0, H - .32, 12)] + [(-.052 - .012 * math.sin(t * 3.14), -.03 - .05 * t, H - .22 + .10 * t) for t in np.linspace(0, 1, 8)]; m = bmesh.new(); rows = [[m.verts.new((p[0] + .009 * math.cos(a), p[1] + .009 * math.sin(a), p[2])) for a in np.linspace(0, 6.283, 10, endpoint=False)] for p in wire]; [m.faces.new((p[i], p[(i + 1) % 10], q[(i + 1) % 10], q[i])) for p, q in zip(rows, rows[1:]) for i in range(10)]; m.normal_update(); post.append(put(m, IRON))
# The gong is a bowl with a rolled edge, held by one nut.
g = [(.004, .072), (.03, .071), (.034, .060), (.060, .0585), (.092, .050), (.118, .034), (.134, .012), (.141, -.012), (.146, -.020), (.146, -.027), (.140, -.028), (.134, -.018), (.127, .008), (.110, .028), (.085, .043), (.05, .051), (.004, .052)]
gong = [turned(g, RED, (0, -.182, H), 96), turned([(.019, .070), (.019, .082), (.014, .086)], STEEL, (0, -.182, H), 6), turned([(.008, .08), (.008, .096), (.006, .098)], STEEL, (0, -.182, H), 16)]
hammer = [turned([(.0055, 0), (.0055, .10)], STEEL, (0, 0, 0), 12, False), turned([(.004, -.017), (.015, -.014), (.017, 0), (.015, .014), (.004, .017)], STEEL, (0, 0, .108), 24, False)]
lamp = [turned([(.047, 0), (.050, .03), (.049, .075), (.040, .108), (.022, .126), (.004, .130)], glass, (0, 0, 2.238), 48, False)]; cage = []
for k in range(6): a = k * math.pi / 3; cage.append([(math.cos(a) * r, math.sin(a) * r, 2.235 + h) for r, h in ((.058, 0), (.060, .08), (.048, .120), (.024, .142), (0, .146))])
for line in cage: m = bmesh.new(); rows = [[m.verts.new((p[0] + .0028 * math.cos(q), p[1] + .0028 * math.sin(q), p[2])) for q in np.linspace(0, 6.283, 6, endpoint=False)] for p in line]; [m.faces.new((p[i], p[(i + 1) % 6], q[(i + 1) % 6], q[i])) for p, q in zip(rows, rows[1:]) for i in range(6)]; m.normal_update(); post.append(put(m, STEEL))
for name, parts, at in (('post', post, (0, 0, 0)), ('gong', gong, (0, -.182, H)), ('hammer', hammer, None), ('glass', lamp, (0, 0, 2.238))):
    for o in parts:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; [bpy.ops.object.modifier_apply(modifier=q.name) for q in list(o.modifiers)]
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = parts[0]; o.name = o.data.name = name
    if at: o.data.transform(Matrix.Translation(-Vector(at))); o.location = at
    else: o.location = (.165, -.165, H - .125)  # It turns about its foot, beside the gong.
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_image_format='WEBP', export_image_quality=88, export_yup=True, export_tangents=False)
print('written', OUT.stat().st_size // 1024, 'KB')
if '--look' in sys.argv:
    w = S.world = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.7, .8, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6; l = bpy.data.lights.new('s', 'SUN'); l.energy = 4; o = bpy.data.objects.new('s', l); o.rotation_euler = (.9, 0, -.7); S.collection.objects.link(o); c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = .75; o = bpy.data.objects.new('c', c); o.location = (-1.2, -4, 2.3); o.rotation_euler = (math.radians(86), 0, math.radians(-16.5)); S.collection.objects.link(o); S.camera = o; S.render.engine = 'CYCLES'; S.cycles.samples = 32; S.render.resolution_x, S.render.resolution_y = 600, 760; S.render.filepath = str(OUT.with_suffix('.png')); bpy.ops.render.render(write_still=True)
