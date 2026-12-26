"""The clothes of the firefighters: the shape is a figure of Microsoft's Rocketbox (studio/found/firefighter-dark.npz), put on Pip's bones.
Its cloth is made a little too large, and falls into place over the body, as cloth.py does it for the space suit.
python3 studio/shots/turnout.py <pip, unpacked .glb> <out folder> [frames]. Writes turnout.npz: the shape, its folds, and which bones it follows."""
import sys
import time
from pathlib import Path

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent; PIP, OUT = Path(sys.argv[1]), Path(sys.argv[2]); FRAMES = int(sys.argv[3]) if len(sys.argv) > 3 else 45
SIZE = 1.74


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def fitted(rig, z):
    """Where every point of the found clothes goes on her bones: each limb is turned and stretched until its joints are where hers are."""
    goal = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}; names = [n[6:] for n in z['names']]; turn = lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1)
    v = turn(z['v']) * SIZE; src = {n: turn(j[:3]) * SIZE for n, j in zip(names, z['joints'])}; nxt = {'Pelvis': 'Spine', 'Spine': 'Spine1', 'Spine1': 'Spine2', 'Spine2': 'Neck', 'Neck': 'Head'}; up = lambda n: names[z['above'][names.index(n)]] if z['above'][names.index(n)] >= 0 else 'Pelvis'
    for s in 'LR':
        nxt |= {f'{s} {a}': f'{s} {b}' for a, b in (('Clavicle', 'UpperArm'), ('UpperArm', 'Forearm'), ('Forearm', 'Hand'), ('Hand', 'Finger2'), ('Thigh', 'Calf'), ('Calf', 'Foot'), ('Foot', 'Toe0'))}
        for i in range(5): nxt |= {f'{s} Finger{i}': f'{s} Finger{i}1', f'{s} Finger{i}1': f'{s} Finger{i}2'}
    to, own = {}, {}
    for n in names:
        k = n
        while k not in goal: k = up(k)
        own[n] = k; a0, b0 = src[k], goal[k]; c = nxt.get(k)
        if c:
            a, b = src[c] - a0, goal[c] - b0; q = np.array(Vector(a).rotation_difference(Vector(b)).to_matrix()); u = a / np.linalg.norm(a); r = np.linalg.norm(b) / np.linalg.norm(a)
            if k in ('Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck'): q, u, r = np.eye(3), np.array([0, 0, 1.]), b[2] / a[2]
            if 'Foot' in k: r = 1
            if 'Clavicle' in k: q, r = np.eye(3), np.clip(r, .9, 1.1)
            m = q @ (np.eye(3) + (r - 1) * np.outer(u, u))
        else: m = to[up(k)][0] if k != 'Head' else np.eye(3)
        to[n] = m, b0 - m @ a0
    out = np.zeros_like(v); top = z['top'] / z['top'].sum(1, keepdims=True); kept = [b.name for b in rig.data.bones]; w = np.zeros((len(v), len(kept)), np.float32)
    for i in range(6):
        for b in np.unique(z['pick'][:, i]):
            on = (z['pick'][:, i] == b) & (top[:, i] > 0)
            if on.any(): m, t = to[names[b]]; out[on] += top[on, i:i + 1] * (v[on] @ m.T + t); w[on, kept.index(own[names[b]])] += top[on, i]
    return out, w, kept


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=str(PIP)); rig = next(o for o in s.objects if o.type == 'ARMATURE'); rig.data.pose_position = 'REST'
    z = np.load(HERE.parent / 'found' / 'firefighter-dark.npz'); v, w, kept = fitted(rig, z); at = z['v']; f = z['f'].astype(int); [bpy.data.objects.remove(o) for o in list(s.objects) if o.type == 'MESH']
    # What was welded together is one piece. Its head, its collar and its helmet go: she has a head, and gets a better collar and helmet.
    key, first = np.unique(np.round(at, 4), axis=0, return_index=True, return_inverse=True)[2].ravel(), np.unique(np.round(at, 4), axis=0, return_index=True)[1]; f = key[f]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; v, w, at, rgb = v[first], w[first], at[first], z['rgb'][first]
    edge = .797 + .012 * np.clip(-at[:, 2] / .05, -1, 1); f = f[(at[f][:, :, 1] < edge[f]).all(1)]
    m = bpy.data.meshes.new('turnout'); m.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('turnout', m); s.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); b = bmesh.new(); b.from_mesh(m); own = b.verts.layers.int.new('own')
    for q in b.verts: q[own] = q.index
    bmesh.ops.delete(b, geom=[q for q in b.verts if not q.link_faces], context='VERTS')
    # Only the largest piece is wanted.
    left, best = set(b.verts), []
    while left:
        start = left.pop(); piece, todo = [start], [start]
        while todo:
            for e in todo.pop().link_edges:
                for q in e.verts:
                    if q in left: left.discard(q); piece.append(q); todo.append(q)
        if len(piece) > len(best): best = piece
    best = set(best); bmesh.ops.delete(b, geom=[q for q in b.verts if q not in best], context='VERTS'); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.verts.index_update(); ids = [q[own] for q in b.verts]; b.to_mesh(m); b.free(); w, at, rgb = w[ids], at[ids], rgb[ids].astype(float); print('welded', len(m.vertices), len(m.polygons))
    m.shade_smooth(); old = o.copy(); old.data = m.copy(); of = [tuple(p.vertices) for p in old.data.polygons]; was_at = points(old); tree = BVHTree.FromPolygons([tuple(p) for p in was_at], of)
    # The same shape again, in squares that are all as large as each other: long thin triangles make cloth look like paper.
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); b.to_mesh(m); b.free(); q = o.modifiers.new('even', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .0078; bpy.ops.object.modifier_apply(modifier=q.name); q = o.modifiers.new('soft', 'SMOOTH'); q.factor, q.iterations = .5, 3; bpy.ops.object.modifier_apply(modifier=q.name)
    m = o.data; m.shade_smooth(); v = points(o); n = np.empty(len(v) * 3); m.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); own = np.zeros((len(v), 3), int); share = np.zeros((len(v), 3)); print('finer', len(v))
    for i, p in enumerate(v):
        hit, _, k, _ = tree.find_nearest(Vector(p)); q = was_at[list(of[k])]; e0, e1, e2 = q[1] - q[0], q[2] - q[0], np.array(hit) - q[0]; d = e0 @ e0 * (e1 @ e1) - (e0 @ e1) ** 2 + 1e-18; s1 = ((e1 @ e1) * (e2 @ e0) - (e0 @ e1) * (e2 @ e1)) / d; s2 = ((e0 @ e0) * (e2 @ e1) - (e0 @ e1) * (e2 @ e0)) / d; own[i] = of[k]; share[i] = np.clip((1 - s1 - s2, s1, s2), 0, 1)
    share /= share.sum(1, keepdims=True); mix = lambda a: (a[own] * share[..., None]).sum(1); w, at, rgb = mix(w), mix(at), mix(rgb / 255); w /= w.sum(1, keepdims=True)
    # Seams and edges are stiff, and stay where they are.
    e = np.array([q.vertices[:] for q in m.edges]); turn = 1 - np.einsum('ij,ij->i', n[e[:, 0]], n[e[:, 1]]); sharp = np.zeros(len(v)); np.maximum.at(sharp, e.ravel(), np.repeat(turn, 2)); sharp = np.clip((sharp - .22) / .25, 0, 1)
    for i in range(9): q = sharp.copy(); np.maximum.at(q, e[:, 0], sharp[e[:, 1]] - (0 if i < 2 else .14)); np.maximum.at(q, e[:, 1], sharp[e[:, 0]] - (0 if i < 2 else .14)); sharp = q
    keep = lambda *names: w[:, [i for i, k in enumerate(kept) if any(q in k for q in names)]].sum(1); ramp = lambda x: np.clip(x, 0, 1)
    body = o.copy(); body.data = o.data.copy(); s.collection.objects.link(body); body.data.vertices.foreach_set('co', (v - n * .011).astype(np.float32).ravel()); body.modifiers.new('hard', 'COLLISION'); body.collision.thickness_outer = .002; body.collision.cloth_friction = 10
    # Held at the neck, by the gloves, in the boots, and a little down the front, where it is closed, and over the shoulders.
    arms = keep('UpperArm', 'Forearm', 'Hand', 'Finger') > .5; t_ = np.zeros(len(v)); goal = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
    for side in 'LR': a, c = goal[f'{side} Forearm'], goal[f'{side} Hand']; on = (v[:, 0] > 0) == (side == 'L'); t_[on] = (((v - a) @ (c - a)) / ((c - a) @ (c - a)))[on]
    near = lambda x, w: np.exp(-(x / w) ** 2)
    # The hems are double, and the long cuffs of the gloves are leather.
    hems = np.maximum.reduce([.85 * near(at[:, 1] - .492, .018) * ~arms, .85 * ramp((.085 - at[:, 1]) / .025), ramp((t_ - .36) / .10) * arms])
    held = np.maximum.reduce([sharp, hems, ramp((at[:, 1] - .74) / .06), ramp((keep('Hand', 'Finger') - .25) / .3), ramp((.075 - at[:, 1]) / .02), .35 * np.exp(-((at[:, 0] + .012) / .012) ** 2) * (at[:, 2] > 0) * (at[:, 1] > .46), .25 * ramp((at[:, 1] - .72) / .05) * (np.abs(at[:, 0]) < .13)])
    g = o.vertex_groups.new(name='held'); [g.add([int(i)], float(held[i]), 'REPLACE') for i in np.flatnonzero(held > .01)]
    k = o.modifiers.new('cloth', 'CLOTH'); q = k.settings; q.quality = 5; q.mass = .45; q.tension_stiffness = q.compression_stiffness = 24; q.shear_stiffness = 9; q.bending_stiffness = 3.5; q.tension_damping = q.compression_damping = 12; q.shear_damping = 8; q.bending_damping = .8; q.air_damping = 4; q.vertex_group_mass = 'held'; q.pin_stiffness = 1.0; q.shrink_min = -.075; q.effector_weights.gravity = .35
    k.collision_settings.collision_quality = 3; k.collision_settings.distance_min = .0025; k.collision_settings.use_self_collision = False; k.point_cache.frame_start, k.point_cache.frame_end = 1, FRAMES; s.frame_start, s.frame_end = 1, FRAMES; t = time.time()
    faces = np.array([p.vertices[:] for p in m.polygons])
    for i in range(1, FRAMES + 1):
        s.frame_set(i)
        if i % 5 == 0:
            e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); d = np.empty(len(v) * 3); e.data.vertices.foreach_get('co', d); d = d.reshape(-1, 3) - v; np.savez_compressed(OUT / 'turnout.npz', v=v, n=n, d=d, f=faces, w=w, bones=kept, was=at, rgb=rgb, held=held); print(i, round(time.time() - t), 's, moved', np.abs(np.einsum('ij,ij->i', d, n)).mean().round(5), 'most', np.linalg.norm(d, axis=1).max().round(4), flush=True)


main()
