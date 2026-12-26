"""What hangs on the pegs in the hall: a coat with its sleeves down, a helmet and a pair of boots.
python3 studio/shots/pegs.py <firefighter.blend> <maps> <out.blend>"""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Matrix, Vector

bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); s = bpy.context.scene; rig = next(o for o in s.objects if o.type == 'ARMATURE'); rig.data.pose_position = 'POSE'
if rig.animation_data: rig.animation_data_clear()
for p in rig.pose.bones: p.matrix_basis = Matrix()
bpy.context.view_layer.update(); W = rig.matrix_world
for side, sx in (('L', 1), ('R', -1)):
    for bone, turn in (('UpperArm', 38), ('Forearm', 5)):
        p = rig.pose.bones[f'{side} {bone}']; m = W @ p.matrix; at = m.translation.copy(); r = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn * sx), 4, 'Y') @ Matrix.Rotation(math.radians(-7 if bone == 'Forearm' else 0), 4, 'X') @ Matrix.Translation(-at); p.matrix = W.inverted() @ r @ m; bpy.context.view_layer.update()
one = s.objects['turnout']; names = [g.name for g in one.vertex_groups]; hand = {i for i, n in enumerate(names) if 'Hand' in n or 'Finger' in n}; arm = {i for i, n in enumerate(names) if 'Arm' in n or 'arm' in n} | hand; rest = np.array([one.matrix_world @ v.co for v in one.data.vertices]); goal = {b.name: np.array(W @ b.head_local) for b in rig.data.bones}; gone = np.zeros(len(rest), bool)
for v in one.data.vertices:
    a = sum(g.weight for g in v.groups if g.group in arm); p = rest[v.index]; side = 'L' if p[0] > 0 else 'R'; e, h = goal[f'{side} Forearm'], goal[f'{side} Hand']; t = (p - e) @ (h - e) / ((h - e) @ (h - e)); gone[v.index] = (a > .5 and t > .47) or (a <= .5 and p[2] < .845)
e = one.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); m = bmesh.new(); m.from_mesh(me); m.verts.ensure_lookup_table(); bmesh.ops.delete(m, geom=[v for v in m.verts if gone[v.index]], context='VERTS'); m.to_mesh(me); m.free(); me.transform(one.matrix_world); v = np.array([q.co[:] for q in me.vertices])
# On a hook it hangs from its collar, and is flatter than with somebody in it.
v[:, 2] -= 1.44; v[:, 1] = (v[:, 1] - .03) * (.62 + .25 * np.clip(v[:, 2] / -.55, 0, 1)); v[:, 0] *= .90 + .02 * np.sin(v[:, 2] * 9); me.vertices.foreach_set('co', v.ravel()); keep = []
def put(name, me, mat=None): # noqa: E302
    o = bpy.data.objects.new(name, me); s.collection.objects.link(o); keep.append(o)
    if mat: me.materials.clear(); me.materials.append(mat)
    return o
put('coat', me); mat = me.materials[0].copy(); mat.name = 'turnout-tan'; image = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and 'colour' in n.image.name); image.image = bpy.data.images.load(str((Path(sys.argv[2]) / 'tan-colour.png').resolve())); put('coat-tan', me.copy(), mat)
def joined(name, parts, at): # noqa: E302
    m = bmesh.new(); mats = []
    for o in parts:
        q = o.data.copy(); q.transform(o.matrix_world); k = len(mats); mats += [x.material for x in o.material_slots]; [setattr(p, 'material_index', p.material_index + k) for p in q.polygons]; m.from_mesh(q)
    q = bpy.data.meshes.new(name); m.to_mesh(q); m.free(); [q.materials.append(x) for x in mats]; q.transform(Matrix.Translation(-Vector(at))); return put(name, q)
v = lambda o: np.array([o.matrix_world @ q.co for q in o.data.vertices]); hat = [s.objects['helmet-shape'], s.objects['visor']]; a = v(hat[0]); shell = a[:, 2] > 1.47; h = joined('peg-helmet', hat, (0, .03, 1.478)); m = bmesh.new(); m.from_mesh(h.data); bmesh.ops.delete(m, geom=[q for q in m.verts if q.co.z < -.012], context='VERTS'); m.to_mesh(h.data); m.free()
boots = [s.objects['bootL'], s.objects['bootR']]; a = np.concatenate([v(o) for o in boots]); b = joined('peg-boots', boots, (0, a[:, 1].mean(), 0)); [setattr(q.co, 'x', q.co.x - math.copysign(.035, q.co.x)) for q in b.data.vertices]
[i.pack() for i in bpy.data.images if i.users and i.source == 'FILE' and not i.packed_file]; bpy.data.libraries.write(sys.argv[3], set(keep), fake_user=True); print({o.name: len(o.data.polygons) for o in keep})
