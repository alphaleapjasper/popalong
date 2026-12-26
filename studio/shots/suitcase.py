"""The bunny's suitcase, after the old suitcase that MrZeuglodon scanned: python3 studio/shots/suitcase.py <out.glb>
Only the one that is shut. It hangs from its handle, which is the origin, and is as wide as the bunny can carry."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring  # noqa: E402

OUT = Path(sys.argv[1]); WIDE = .205
bpy.ops.wm.read_factory_settings(use_empty=True); parts = bring('a-suitcase')
for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
if len(parts) > 1: bpy.ops.object.join()
o = parts[0]; b = bmesh.new(); b.from_mesh(o.data); near = {}; mid = np.mean([(min(v.co.x for v in b.verts) + max(v.co.x for v in b.verts)) / 2])
for v in b.verts: near.setdefault(tuple(round(c, 3) for c in v.co), []).append(v)
seen, gone = set(), []
for v0 in list(b.verts):
    if v0 in seen: continue
    todo, own = [v0], []; seen.add(v0)
    while todo:
        v = todo.pop(); own.append(v)
        for w in [e.other_vert(v) for e in v.link_edges] + near[tuple(round(c, 3) for c in v.co)]:
            if w not in seen: seen.add(w); todo.append(w)
    if np.mean([v.co.x for v in own]) < mid: gone += own
bmesh.ops.delete(b, geom=gone, context='VERTS'); bmesh.ops.transform(b, matrix=Matrix.Rotation(-math.pi / 2, 4, 'X'), verts=b.verts); b.to_mesh(o.data); b.free()
v = np.array([q.co[:] for q in o.data.vertices]); lo, hi = np.percentile(v, .1, axis=0), np.percentile(v, 99.9, axis=0); print('size', (hi - lo).round(3)); k = WIDE / (hi[0] - lo[0]); top = v[np.abs(v[:, 0] - (lo[0] + hi[0]) / 2) < (hi[0] - lo[0]) * .06][:, 2].max(); o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -top))); o.name = 'suitcase'; o.data.name = 'suitcase'; o.material_slots[0].material.name = 'suitcase'
v = np.array([q.co[:] for q in o.data.vertices]); print('now', v.min(0).round(3), v.max(0).round(3)); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_tangents=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons))
