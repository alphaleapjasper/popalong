"""Gives the suit real folds: its cloth is made a little too large, and falls into place over a body.
python3 studio/shots/cloth.py <out folder> [frames]. Writes suit-folds.npy, how far every point of the finer suit has moved."""
import sys
import time
from pathlib import Path

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link  # noqa: E402

OUT = Path(sys.argv[1]); FRAMES = int(sys.argv[2]) if len(sys.argv) > 2 else 45


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; parts = {o.material_slots[0].material.name: o for o in bring('a-suit')}; o = parts.pop('base_002'); [bpy.data.objects.remove(q) for q in parts.values()]
    o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); bpy.context.view_layer.objects.active = o; o.select_set(True); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.remove_doubles(m, verts=m.verts, dist=1e-5); m.to_mesh(o.data); m.free(); print('suit', len(o.data.vertices))
    for k in range(2):
        q = o.modifiers.new('fine', 'SUBSURF'); q.levels = 1; q.uv_smooth = 'PRESERVE_BOUNDARIES'; bpy.ops.object.modifier_apply(modifier=q.name)
        if len(o.data.vertices) > 20000: break
    v = points(o); print('finer', len(v)); o.data.shade_smooth(); n = np.empty(len(v) * 3); o.data.vertices.foreach_get('normal', n); n = n.reshape(-1, 3)
    # The body inside: the same shape, a little smaller.
    b = link(o.copy()); b.data = o.data.copy(); b.name = 'body'; b.data.vertices.foreach_set('co', (v - n * .010).astype(np.float32).ravel()); c = b.modifiers.new('hard', 'COLLISION'); b.collision.thickness_outer = .002; b.collision.cloth_friction = 12
    # It is held at the neck, the wrists and the ankles, where it is sewn to rings, and down the middle of the chest, where the connectors sit.
    edge = np.zeros(len(v)); edge = np.maximum(edge, np.clip((v[:, 2] - .60) / .04, 0, 1) * (np.abs(v[:, 0]) < .2)); hand = np.array([.548, .055, .118]); arm = np.array([.170, -.011, -.177]); arm /= np.linalg.norm(arm)
    for sign in (1, -1): t = (v * (sign, 1, 1) - hand) @ arm; edge = np.maximum(edge, np.clip((t + .03) / .03, 0, 1) * (v[:, 0] * sign > .4))
    edge = np.maximum(edge, np.clip((-.735 - v[:, 2]) / .03, 0, 1)); chest = np.exp(-(np.maximum(np.abs(v[:, 0]) - .13, 0) / .03) ** 2) * np.exp(-(np.maximum(np.abs(v[:, 2] - .32) - .16, 0) / .04) ** 2) * (v[:, 1] < 0); edge = np.maximum(edge, chest * .55)
    g = o.vertex_groups.new(name='held'); [g.add([int(i)], float(edge[i]), 'REPLACE') for i in np.flatnonzero(edge > .01)]
    k = o.modifiers.new('cloth', 'CLOTH'); q = k.settings; q.quality = 5; q.mass = .35; q.tension_stiffness = q.compression_stiffness = 22; q.shear_stiffness = 9; q.bending_stiffness = .55; q.tension_damping = q.compression_damping = 12; q.shear_damping = 8; q.bending_damping = .6; q.air_damping = 4; q.vertex_group_mass = 'held'; q.pin_stiffness = 1.0; q.shrink_min = -.055; q.effector_weights.gravity = .45; q.use_pressure = True; q.uniform_pressure_force = .35
    k.collision_settings.collision_quality = 3; k.collision_settings.distance_min = .0025; k.collision_settings.use_self_collision = False; k.point_cache.frame_start, k.point_cache.frame_end = 1, FRAMES; s.frame_start, s.frame_end = 1, FRAMES; t = time.time()
    for f in range(1, FRAMES + 1):
        s.frame_set(f)
        if f % 5 == 0 or f < 3:
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); d = np.empty(len(v) * 3); e.data.vertices.foreach_get('co', d); d = d.reshape(-1, 3) - v; np.savez(OUT / 'suit-folds.npz', v=v, d=d); print(f, round(time.time() - t), 's, moved', np.abs(np.einsum('ij,ij->i', d, n)).mean().round(5), 'most', np.linalg.norm(d, axis=1).max().round(4), flush=True)
    print('done')


main()
