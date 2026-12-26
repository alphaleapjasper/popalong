"""Makes one thing for the app out of a scan from Poly Haven: python3 studio/shots/prop.py <name of the scan> <out.glb> [--tall=metres] [--turn=degrees] [--size=pixels] [--tris=number]
It stands on the origin."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring  # noqa: E402

NAME, OUT = sys.argv[1], Path(sys.argv[2]); FLAGS = dict((a[2:] + '=').split('=')[:2] for a in sys.argv[3:]); SIZE = int(FLAGS.get('size') or 1024)
bpy.ops.wm.read_factory_settings(use_empty=True); parts = bring(NAME); bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
if len(parts) > 1: bpy.ops.object.join()
o = parts[0]; o.data.transform(Matrix.Rotation(math.radians(float(FLAGS.get('turn') or 0)), 4, 'Z')); v = np.array([q.co[:] for q in o.data.vertices]); lo, hi = v.min(0), v.max(0); k = float(FLAGS['tall']) / (hi[2] - lo[2]) if FLAGS.get('tall') else 1; o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); o.name = o.data.name = OUT.stem
n = sum(len(p.vertices) - 2 for p in o.data.polygons)
if FLAGS.get('tris') and n > int(FLAGS['tris']): m = o.modifiers.new('d', 'DECIMATE'); m.ratio = int(FLAGS['tris']) / n; bpy.ops.object.modifier_apply(modifier=m.name)
for s in o.material_slots:
    s.material.name = OUT.stem
    for t in s.material.node_tree.nodes:
        if t.type == 'TEX_IMAGE' and max(t.image.size) > SIZE: t.image.scale(SIZE, SIZE)
v = np.array([q.co[:] for q in o.data.vertices]); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_tangents=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons), v.min(0).round(3), v.max(0).round(3))
