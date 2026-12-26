"""The sailing boat on the river, after the model by Yevhenii_D: python3 studio/shots/boat.py <out.glb>
In metres, nose towards -y, with the water at 0. Its mainsail swings round the mast with its boom and gaff, and every point of a sail knows how
loose the cloth is there."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link, start  # noqa: E402
from scooter import pieces  # noqa: E402

OUT = Path(sys.argv[1])
#: Metres for one of its own units, how much of it is under water, and where its mast is.
K, WATER, MAST = .30, 3.35, 2.32


def share(o, keep):
    """Splits an object in two: the parts whose loose pieces are wanted, and the rest."""
    c = o.copy(); c.data = o.data.copy(); link(c)
    for q, want in ((c, True), (o, False)): b = bmesh.new(); b.from_mesh(q.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in range(len(keep)) if keep[i] != want], context='VERTS'); b.to_mesh(q.data); b.free()
    return c


def join(objects, name): bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in objects]; bpy.context.view_layer.objects.active = objects[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o


def main():
    start(); parts = bring('a-sailboat'); spars, sails = [], {}
    for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    for o in list(parts):
        v, piece = pieces(o); lo, hi = np.array([v[piece == k].min(0) for k in range(piece.max() + 1)]), np.array([v[piece == k].max(0) for k in range(piece.max() + 1)])
        if o.material_slots[0].material.name.startswith('lambert16'):
            for k in range(piece.max() + 1): sails['main' if lo[k][1] < 0 else 'jib'] = share(o, piece == k) if k < piece.max() else o
            parts.remove(o); continue
        # The boom, the gaff and the ropes from the top of the mast to it all swing with the sail.
        own = (np.abs(lo[:, 0]) < .3) & (hi[:, 0] < .3) & (hi[:, 1] < 2.6) & (((lo[:, 1] < -8) & (lo[:, 2] > 6.2) & (hi[:, 2] < 8)) | ((lo[:, 2] > 15) & (lo[:, 1] < -1.9))); print(o.name, 'swings', int(own.sum()))
        if own.any(): spars.append(share(o, own[piece]))
    for q in (*parts, *spars, *sails.values()):
        m = q.modifiers.new('d', 'DECIMATE'); n = len(q.data.polygons); m.ratio = .52 if q in parts else 1.0; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier=m.name)
    hull, spar = join(parts, 'hull-shape'), join(spars, 'spars'); mats = {}
    for o, name in ((hull, 'boat'), (sails['main'], 'sail')): mats[name] = o.material_slots[0].material; mats[name].name = name
    # How loose the cloth is: not at all along the mast, the gaff and the boom, and most of all in the middle and at the edge that nothing holds.
    for k, o in sails.items():
        v = np.array([q.co[:] for q in o.data.vertices]); y, z = v[:, 1], v[:, 2]
        if k == 'main': edges = [((2.09, 6.8), (2.09, 15.6)), ((2.09, 15.6), (-2.5, 20.58)), ((2.09, 6.8), (-8.6, 7.4))]; wide = 5.0
        else: edges = [((18.64, 6.45), (6.59 + .9, 17.09)), ((6.59, 6.45), (6.7, 6.6))]; wide = 4.2
        near = np.min([np.hypot(y - (a[0] + (t := np.clip(((y - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)) * (b[0] - a[0])), z - (a[1] + t * (b[1] - a[1]))) for a, b in edges], 0); loose = np.clip(near / wide, 0, 1); loose = loose * loose * (3 - 2 * loose); q = o.data.attributes.new('_loose', 'FLOAT', 'POINT'); q.data.foreach_set('value', loose.astype(np.float32)); print(k, len(v), round(float(loose.max()), 2)); o.name = f'{k}-sail'
    turn = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(K, 4) @ Matrix.Translation((0, 0, -WATER)); mast = turn @ Vector((0, MAST, WATER)); swing, jib, root = (link(bpy.data.objects.new(n, None)) for n in ('swing', 'jib', 'hull')); swing.location = mast; tack = turn @ Vector((0, 18.64, 6.45)); jib.location = tack
    for o, up, p in ((hull, root, Vector()), (spar, swing, mast), (sails['main'], swing, mast), (sails['jib'], jib, tack)): o.data.transform(Matrix.Translation(-p) @ turn); o.parent = up; o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.7)
    everything = [hull, spar, *sails.values(), swing, jib, root]; v = np.concatenate([np.array([q.co[:] for q in o.data.vertices]) + np.array(o.parent.location) for o in (hull, spar, *sails.values())]); print('from', v.min(0).round(2), 'to', v.max(0).round(2), 'mast', mast[:], 'tack', tack[:], sum(len(o.data.polygons) for o in (hull, spar, *sails.values())))
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in everything]; bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_attributes=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB')


main()
