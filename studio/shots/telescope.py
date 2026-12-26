"""The telescope that has flown round the Earth since 1990, after the Hubble Space Telescope by ycq201, without its emblems.
python3 studio/shots/telescope.py <out.glb>   In metres round its middle. It looks towards -x in Blender. Its wings, its dishes and its lid are parts of their own."""
import io
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageFilter
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, inside, link, mesh_of  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'telescope'; WORK.mkdir(parents=True, exist_ok=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); parts = {o.name[:9]: o for o in bring('m-hubble')}
    for name in list(parts):
        if not name.startswith('OUTSIDE'): bpy.data.objects.remove(parts.pop(name))
    pics = [Image.open(io.BytesIO(b)).convert('RGB') for b in inside('m-hubble')]; looks = {}
    for name, o in parts.items():
        t = o.material_slots[0].material.node_tree; near = {}
        for n in t.nodes:
            if n.type == 'TEX_IMAGE': near[n.image.name] = n
        looks[name] = [(n.image.name, tuple(l.to_socket.name for l in n.outputs[0].links)) for n in near.values()]; print(name, looks[name])
    all_ = list(parts.values())
    for o in all_:
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.data.transform(Matrix.Translation((20.0, .16, -.145)))
        # Without the red letters on its side.
        for n in o.material_slots[0].material.node_tree.nodes:
            if n.type != 'TEX_IMAGE' or n.image.colorspace_settings.name != 'sRGB': continue
            w, h = n.image.size; a = np.empty(w * h * 4, np.float32); n.image.pixels.foreach_get(a); a = a.reshape(h, w, 4); bad = (a[..., 0] > a[..., 1] * 1.32) & (a[..., 0] > a[..., 2] * 1.32) & (np.abs(a[..., 1] - a[..., 2]) < a[..., 0] * .16) & (a[..., 0] > .10) if o is parts['OUTSIDE_A'] else np.zeros((h, w), bool); bad = nd.binary_dilation(bad, iterations=5)
            lab, k = nd.label(bad); keep = [i for i, s in enumerate(nd.find_objects(lab), 1) if (s[0].stop - s[0].start) < 140 and (s[1].stop - s[1].start) < 140]; bad = np.isin(lab, keep); fill = a.copy(); i = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); fill = a[i[0], i[1]]; a[bad] = fill[bad]; print('letters', o.name[:9], int(bad.sum()))
            n.image.pixels.foreach_set(a.ravel()); n.image.update(); n.image.pack()
    # What is loose is a piece of its own, and belongs to whatever it sits on.
    o = parts['OUTSIDE_B']; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); seen, group = {}, {}
    for v in bm.verts:
        if v in seen: continue
        todo, own = [v], []; seen[v] = 1
        while todo:
            q = todo.pop(); own.append(q)
            for e in q.link_edges:
                z = e.other_vert(q)
                if z not in seen: seen[z] = 1; todo.append(z)
        c = np.array([q.co[:] for q in own]); lo, hi = c.min(0), c.max(0); mid = (lo + hi) / 2; which = 'wingL' if mid[1] > 2.45 else 'wingR' if mid[1] < -2.45 else 'dishT' if mid[2] > 2.75 else 'dishB' if mid[2] < -2.75 else 'lid' if hi[0] < -6.6 or (mid[0] < -7.0) else 'body'
        if len(own) > 60 or which != 'body': print(which, len(own), lo.round(1), hi.round(1)) if len(own) > 200 else None
        for q in own: group[q] = which
    layer = bm.faces.layers.int.new('part'); names = ['body', 'wingL', 'wingR', 'dishT', 'dishB', 'lid']
    for f in bm.faces: f[layer] = names.index(group[f.verts[0]])
    out = {}
    for i, name in enumerate(names):
        b = bm.copy(); l = b.faces.layers.int['part']; bmesh.ops.delete(b, geom=[f for f in b.faces if f[l] != i], context='FACES')
        if not b.faces: b.free(); continue
        me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(o.material_slots[0].material); me.shade_smooth(); q = link(bpy.data.objects.new(name, me)); out[name] = q; c = np.array([v.co[:] for v in me.vertices]); print(name, len(me.polygons), c.min(0).round(2), c.max(0).round(2))
    bm.free(); bpy.data.objects.remove(o); a = parts['OUTSIDE_A']; a.name = 'tube'
    # Inside it is black, with a mirror at the bottom.
    m = bmesh.new(); rings = [[m.verts.new((x, math.cos(t) * r, math.sin(t) * r)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)] for x, r in ((-6.55, 1.46), (1.0, 1.40))]
    for i in range(40): m.faces.new((rings[0][i], rings[1][i], rings[1][(i + 1) % 40], rings[0][(i + 1) % 40]))
    dark = bpy.data.materials.new('dark'); dark.use_nodes = True; k = dark.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.012, .012, .014, 1); k['Roughness'].default_value = .7; bmesh.ops.recalc_face_normals(m, faces=m.faces); bmesh.ops.reverse_faces(m, faces=m.faces); q = mesh_of('bore', m, dark); q.data.shade_smooth(); q.data.uv_layers.new(name='UVMap')
    m = bmesh.new(); bmesh.ops.create_circle(m, cap_ends=True, segments=40, radius=1.4, matrix=Matrix.Translation((.9, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')); glass = bpy.data.materials.new('mirror'); glass.use_nodes = True; k = glass.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.8, .82, .85, 1); k['Metallic'].default_value = 1; k['Roughness'].default_value = .05; q = mesh_of('mirror', m, glass); q.data.uv_layers.new(name='UVMap')
    # Every part turns about its own place.
    for name, at in (('wingL', (0, 2.3, 0)), ('wingR', (0, -2.3, 0)), ('dishT', (0, 0, 2.6)), ('dishB', (0, 0, -2.6))):
        if name in out: v = np.array([q.co[:] for q in out[name].data.vertices]); at = (v[:, 0].mean() if name.startswith('dish') else (v[:, 0].min() + v[:, 0].max()) / 2, at[1], at[2] if name.startswith('dish') else (v[:, 2].min() + v[:, 2].max()) / 2); out[name].data.transform(Matrix.Translation(-Vector(at))); out[name].location = at
    if 'lid' in out: v = np.array([q.co[:] for q in out['lid'].data.vertices]); print('lid', v.min(0).round(2), v.max(0).round(2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_yup=True, export_tangents=False); print('written', OUT.stat().st_size // 1024, 'KB')


main()
