"""The rocket as it is in space: its two boosters have fallen off long ago. python3 studio/shots/ship.py <rocket.glb> <out.glb>
It stands on the origin, in metres. It has windows, with somebody at home, and its own emblem instead of the panel that was black."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import mesh_of  # noqa: E402

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]); WORK = OUT.parent / 'ship'; WORK.mkdir(parents=True, exist_ok=True)


def paint(name, colour, rough=.5, metal=0.0, glow=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (*colour, 1); p['Roughness'].default_value = rough; p['Metallic'].default_value = metal
    if glow: p['Emission Color'].default_value = (*glow, 1); p['Emission Strength'].default_value = 1
    return m


def emblem():
    k = 4; i = Image.new('RGB', (512 * k, 512 * k), (218, 218, 212)); d = ImageDraw.Draw(i); c = lambda *p: [q * k for q in p]
    d.ellipse(c(26, 26, 486, 486), (214, 66, 44)); d.ellipse(c(44, 44, 468, 468), (238, 232, 216)); d.ellipse(c(56, 56, 456, 456), (24, 38, 96))
    r = np.random.default_rng(3)
    for _ in range(46):
        a, q, s = r.uniform(0, 6.28), 190 * math.sqrt(r.uniform()), r.uniform(1.2, 3.6); x, y = 256 + math.cos(a) * q, 256 + math.sin(a) * q; d.ellipse(c(x - s, y - s, x + s, y + s), (240, 236, 226))
    d.arc(c(96, 176, 416, 366), 150, 392, (246, 190, 60), 9 * k); d.polygon(c(256, 96, 296, 176, 296, 290, 216, 290, 216, 176), (240, 236, 226)); d.polygon(c(216, 230, 176, 318, 216, 290), (214, 66, 44)); d.polygon(c(296, 230, 336, 318, 296, 290), (214, 66, 44)); d.ellipse(c(236, 168, 276, 208), (80, 160, 230), (214, 66, 44), 6 * k); d.polygon(c(230, 296, 256, 392, 282, 296), (250, 176, 50)); f = WORK / 'emblem.png'; i.resize((512, 512), Image.LANCZOS).save(f)
    m = paint('emblem', (1, 1, 1), .5); t = m.node_tree; q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(str(f)); t.links.new(q.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(SRC)); o = next(q for q in bpy.data.objects if q.type == 'MESH'); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4); b = bmesh.new(); b.from_mesh(o.data); uv = b.loops.layers.uv.active; near = {}
    for v in b.verts: near.setdefault(tuple(round(c, 3) for c in v.co), []).append(v)
    seen = set(); gone = []; panel = []
    for v0 in b.verts:
        if v0 in seen: continue
        todo, own = [v0], []; seen.add(v0)
        while todo:
            v = todo.pop(); own.append(v)
            for w in [e.other_vert(v) for e in v.link_edges] + near[tuple(round(c, 3) for c in v.co)]:
                if w not in seen: seen.add(w); todo.append(w)
        c = np.array([v.co[:] for v in own]); mid = (c.min(0) + c.max(0)) / 2
        if (abs(mid[1]) > 4.4 or np.abs(c[:, 1]).max() > 5.0) and c[:, 2].max() < 66 and not (np.abs(mid[1]) < 1 and len(own) > 2000): gone += own
    print('gone', len(gone), 'of', len(b.verts)); bmesh.ops.delete(b, geom=gone, context='VERTS')
    img = next(n.image for n in o.material_slots[0].material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.colorspace_settings.name == 'sRGB'); w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    o.data.materials.append(paint('white', (.70, .70, .67), .45)); black = 0; o.data.materials.append(paint('foam', (.40, .150, .045), .8)); white = 0
    for f in b.faces:
        c = f.calc_center_median(); u = np.mean([l[uv].uv[:] for l in f.loops], 0); q = px[int(u[1] * h) % h, int(u[0] * w) % w, :3]
        if 36 < c.z < 62 and q.max() - q.min() < .16 and q.max() > .3 and f.calc_area() > .15: f.material_index = 2; white += 1; continue  # Where a booster was held.
        if not 76.5 < c.z < 87: continue
        if q.max() < .16: f.material_index = 1; black += 1; panel.append((c.z, math.hypot(c.x, c.y)))
    print('white', white, 'black', black, np.min(panel, 0).round(2), np.max(panel, 0).round(2)); b.to_mesh(o.data); b.free(); o.name = 'ship'; v = np.array([q.co[:] for q in o.data.vertices]); print('size', v.min(0).round(2), v.max(0).round(2))
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()); mark = emblem()
    def cast(a, z): d = Vector((math.cos(a), math.sin(a), 0)); hit = tree.ray_cast(d * 12 + Vector((0, 0, z)), -d); return hit[0].xy.length if hit[0] else 0
    # A clean sleeve over the panel that used to be black, with seams.
    steps = [76.7, 76.8, 77.6, 77.64, 77.68, *np.linspace(78.5, 83.7, 8), 84.0, 84.04, 84.08, 84.8, 85.4, 85.9, 86.0]; most = [float(np.median([cast(t, z) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])) for z in steps]; print('sleeve', np.round(most, 2)); r = max(most) + .05; edge = [q + .05 for q in most]; edge[0] -= .12; edge[-1] -= .12; edge[3] -= .05; edge[14] -= .05; m = bmesh.new(); m.loops.layers.uv.new('UVMap'); n = 72
    rings = [[m.verts.new((math.cos(t) * q, math.sin(t) * q, z)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for z, q in zip(steps, edge)]; [m.faces.new((a[k], a[(k + 1) % n], b_[(k + 1) % n], b_[k])) for a, b_ in zip(rings, rings[1:]) for k in range(n)]; q = mesh_of('sleeve', m, bpy.data.materials['white']); q.data.shade_smooth(); q.data.set_sharp_from_angle(angle=.5)
    def skin(a, z, off): d = Vector((math.cos(a), math.sin(a), 0)); return tree.ray_cast(d * 12 + Vector((0, 0, z)), -d)[0] + d * off
    at_ = lambda z: float(np.interp(z, steps, edge))
    for a0 in (math.pi / 2, -math.pi / 2, 0, math.pi):  # Its emblem, on every side.
        m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); half, n, rows = 2.0, 40, 9; to = lambda x, y: Vector((math.cos(a0 + x * half / r) * (at_(80.9 + y * half) + .02), math.sin(a0 + x * half / r) * (at_(80.9 + y * half) + .02), 80.9 + y * half)); at = [[(math.cos(t) * k / rows * .91, math.sin(t) * k / rows * .91) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for k in range(1, rows + 1)]; hub = m.verts.new(to(0, 0)); grid = [[m.verts.new(to(*p)) for p in row] for row in at]
        def face(vs, ps): f = m.faces.new(vs); [setattr(q[l], 'uv', (x / 2 + .5, y / 2 + .5)) for q, (x, y) in zip(f.loops, ps)]
        for k in range(n):
            z = (k + 1) % n; face((hub, grid[0][k], grid[0][z]), ((0, 0), at[0][k], at[0][z]))
            for w in range(rows - 1): face((grid[w][k], grid[w + 1][k], grid[w + 1][z], grid[w][z]), (at[w][k], at[w + 1][k], at[w + 1][z], at[w][z]))
        q = mesh_of('emblem', m, mark); q.data.shade_smooth()
    frame, glass = paint('frame', (.55, .55, .56), .35, 1.0), paint('window', (.02, .02, .03), .06, 0, (1.0, .62, .26))
    for z in (75.6,):  # Round windows, with warm light behind them.
        for i in range(9):
            a = (i + .5) / 9 * 2 * math.pi; p = skin(a, z, 0); up = (skin(a, z + .4, 0) - skin(a, z - .4, 0)).normalized(); d = Vector((math.cos(a), math.sin(a), 0)); side = up.cross(d).normalized(); d = side.cross(up); k = Matrix((side, up, d)).transposed().to_4x4(); k.translation = p; m = bmesh.new(); r = .50
            rings = [[m.verts.new(k @ Vector((math.cos(t) * (r + math.cos(q) * .13), math.sin(t) * (r + math.cos(q) * .13), math.sin(q) * .13))) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)] for t in np.linspace(0, 2 * math.pi, 22, endpoint=False)]; [m.faces.new((rings[x][y], rings[(x + 1) % 22][y], rings[(x + 1) % 22][(y + 1) % 8], rings[x][(y + 1) % 8])) for x in range(22) for y in range(8)]; m.loops.layers.uv.new('UVMap'); q = mesh_of('frame', m, frame); q.data.shade_smooth()
            m = bmesh.new(); m.faces.new([m.verts.new(k @ Vector((math.cos(t) * r, math.sin(t) * r, .05))) for t in np.linspace(0, 2 * math.pi, 22, endpoint=False)]); m.loops.layers.uv.new('UVMap'); mesh_of('glass', m, glass)
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons))


main()
