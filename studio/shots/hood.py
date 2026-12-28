"""The hood a firefighter wears under the helmet: one knitted piece, from her forehead round her face, under her chin, and down into the collar.
It falls into place as cloth does, and once more for every way she can turn her head, so that its folds are where folds would be.
python3 studio/shots/hood.py <pip, unpacked .glb> <out folder> [up|down|left|right]. Each way writes a file of its own, so they can run side by side;
without one it puts them together: hood.npz has its shape, its faces, its bones, and how it lies when she looks up, down and round."""
import math
import sys
import time
from pathlib import Path

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

PIP, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True); ROUND, DOWN = 104, 92
ramp = lambda x: np.clip(x, 0, 1)
step = lambda x: ramp(x) ** 2 * (3 - 2 * ramp(x))
#: How she turns her head for each picture of the hood, in degrees: up and down, round, and to one side. The neck takes part of it.
POSES = {'up': (-34, 0, 0), 'down': (24, 0, 0), 'left': (0, 42, 0), 'right': (0, -42, 0)}
NECK = .45


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def around(a, r): k = np.exp(-(np.arange(-24, 25) / max(r, .01)) ** 2); k /= k.sum(); return np.convolve(np.r_[a[-24:], a, a[:24]], k, 'same')[24:-24]


def along(a, r): k = np.exp(-(np.arange(-24, 25) / r) ** 2); k /= k.sum(); return np.apply_along_axis(lambda c: np.convolve(np.r_[2 * c[0] - c[24:0:-1], c, 2 * c[-1] - c[-2:-26:-1]], k, 'same')[24:-24], 0, a)


def shape(tree):
    """Rings from the edge round her face, over her head and under her chin, to the neck, and from there straight down. Each lies a little off her head."""
    U = np.linspace(0, 2 * math.pi, ROUND, endpoint=False); c = np.cos(U); side = np.abs(np.sin(U)); P = np.array([0, -.047, 1.466]); rows = []; turn = 62
    first = np.where(c > 0, -7 + 0 * c, 2) + 13 * side ** 2.2; first = around(first, 5)
    for k in range(DOWN):
        if k < turn:
            phi = np.radians(first + (90 - first) * (k / turn)); e = np.stack([0 * phi, np.sin(phi), np.cos(phi)], 1); mid = P + e * (.080 + .022 * np.sin(2 * np.maximum(phi, 0)))[:, None]; way = e * c[:, None] + np.array([1., 0, 0]) * np.sin(U)[:, None]
        else: way = np.stack([np.sin(U), c, 0 * U], 1); mid = np.tile(P + np.array([0, .080, -.150 * ((k - turn) / (DOWN - 1 - turn))]), (ROUND, 1))
        r = []
        for m, w in zip(mid, way): h = tree.ray_cast(Vector(m + w * .22), Vector(-w), .22); r.append(.22 - h[3] if h[0] is not None else .0)
        r = np.array(r); r = np.maximum(r, np.maximum(around(r, 1.6), 0)); t = np.clip((k - turn) / (DOWN - 1 - turn), 0, 1); low = step((k / turn - .55) / .45)  # From her chin it hangs, and does not go in to the neck.
        least = np.interp(t, (0, .25, .5, .75, 1), (.0575, .0570, .0590, .070, .092)) + (.011 * (1 - .8 * t)) * np.clip(-c, 0, 1) ** 2 - .004 * np.clip(c, 0, 1); r = np.maximum(r, least * low); rows.append((mid, way, r))
    R = np.stack([around(r, 1.6) for _, _, r in rows]); R = np.maximum(along(R, 2.4), R - .002); return np.stack([m + w * (q + .0035)[:, None] for (m, w, _), q in zip(rows, R)])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=str(PIP)); rig = next(o for o in s.objects if o.type == 'ARMATURE'); rig.animation_data_clear(); [setattr(b, 'matrix_basis', Matrix.Identity(4)) for b in rig.pose.bones]; rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    # What the cloth lies on: her skin, and the cap she had, which is the shape of her hair under a hood.
    V, F, W = [], [], []
    for o in list(s.objects):
        if o.type != 'MESH': continue
        kinds = [m.material.name.split('.')[0] if m.material else '' for m in o.material_slots]
        if not {'skin', 'cap'} & set(kinds): continue
        M = np.array(o.matrix_world); v = points(o) @ M[:3, :3].T + M[:3, 3]; k = len(V); V += v.tolist(); F += [tuple(i + k for i in p.vertices) for p in o.data.polygons if kinds[p.material_index] in ('skin', 'cap')]
        names = [g.name for g in o.vertex_groups]; W += [{names[g.group]: g.weight for g in q.groups} for q in o.data.vertices]
    V = np.array(V); keep = [f for f in F if V[list(f), 2].min() > 1.445 and np.abs(V[list(f), 0]).max() < .098]; tree = BVHTree.FromPolygons([tuple(p) for p in V], keep); grid = shape(tree); n = grid.reshape(-1, 3)
    faces = [(i * ROUND + j, i * ROUND + (j + 1) % ROUND, (i + 1) * ROUND + (j + 1) % ROUND, (i + 1) * ROUND + j) for i in range(DOWN - 1) for j in range(ROUND)]
    me = bpy.data.meshes.new('hood'); me.from_pydata(n.tolist(), [], faces); o = bpy.data.objects.new('hood', me); s.collection.objects.link(o); m = bmesh.new(); m.from_mesh(me); bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if sum(f.normal.dot(f.calc_center_median() - Vector((0, .03, 1.56))) for f in m.faces) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(me); m.free(); faces = [tuple(p.vertices) for p in me.polygons]
    # Bones: her head carries it down to the jaw, her chest carries what is inside the collar, and between them it goes over from one to the other.
    down = np.repeat(np.arange(DOWN), ROUND); c = np.cos(np.tile(np.linspace(0, 2 * math.pi, ROUND, endpoint=False), DOWN)); start = np.where(c > 0, 44, 58) * 1. - 0; high = step((down - (start - 4)) / 16); chest = step((down - 64) / 18); w = {'Head': (1 - high), 'Neck': high * (1 - chest), 'Spine2': high * chest}
    for name, a in w.items(): g = o.vertex_groups.new(name=name); [g.add([int(i)], float(a[i]), 'REPLACE') for i in np.flatnonzero(a > 1e-3)]
    # What holds it: her face opening is elastic, her helmet keeps it on her head, and the coat lies on its lower end.
    held = np.maximum(1 - step((down - np.where(c > 0, 34, 40 - 8 * np.clip(-c, 0, 1))) / 14), step((down - 78) / 9)); g = o.vertex_groups.new(name='held'); [g.add([int(i)], float(held[i]), 'REPLACE') for i in np.flatnonzero(held > .004)]
    body = bpy.data.meshes.new('body'); body.from_pydata(V.tolist(), [], keep); b = bpy.data.objects.new('body', body); s.collection.objects.link(b)
    for name in ('Head', 'Neck', 'Spine2'): g = b.vertex_groups.new(name=name); [g.add([i], q[name], 'REPLACE') for i, q in enumerate(W) if name in q]
    for q in (o, b): a = q.modifiers.new('rig', 'ARMATURE'); a.object = rig
    b.modifiers.new('hard', 'COLLISION'); b.collision.thickness_outer = .0022; b.collision.cloth_friction = 8; b.hide_render = True
    # A little more cloth than there is neck.
    o.shape_key_add(name='Basis'); more = o.shape_key_add(name='more'); wide = step((down - 46) / 16) * (1 - step((down - 84) / 8)); mid = np.array([0, .033]); rng = np.random.default_rng(3); p = n.copy(); p[:, :2] = mid + (p[:, :2] - mid) * (1 + .13 * wide)[:, None]; p[:, 2] = p[:, 2] - .030 * step((down - 50) / 34); more.data.foreach_set('co', p.astype(np.float32).ravel())
    k = o.modifiers.new('cloth', 'CLOTH'); q = k.settings; q.quality = 7; q.mass = .22; q.tension_stiffness = q.compression_stiffness = 14; q.shear_stiffness = 4; q.bending_stiffness = .10; q.tension_damping = q.compression_damping = 8; q.shear_damping = 5; q.bending_damping = .4; q.air_damping = 3; q.vertex_group_mass = 'held'; q.pin_stiffness = 1; q.rest_shape_key = more
    k.collision_settings.collision_quality = 3; k.collision_settings.distance_min = .0018; k.collision_settings.use_self_collision = True; k.collision_settings.self_distance_min = .0012
    if len(sys.argv) < 4:
        for name in POSES: a = np.load(OUT / f'{name}.npz'); out_ = {**(out_ if name != 'up' else {}), 'rest': a['rest'], name: a['moved']}
        o.modifiers.remove(k); rig.data.pose_position = 'POSE'; np.savez(OUT / 'hood.npz', f=np.array(faces), row=down, **{f'w_{a}': x for a, x in w.items()}, **out_)
    basis = {b_: rig.data.bones[b_].matrix_local.to_3x3() for b_ in ('Neck', 'Head')}; rig.data.pose_position = 'POSE'; rest = 26; turn, stay = 26, 14; out = {}; t = time.time(); world = rig.matrix_world.to_3x3().normalized()
    def pose(up, yaw, roll):
        for name, share in (('Neck', NECK), ('Head', 1 - NECK)):
            r = Matrix.Rotation(math.radians(yaw * share), 3, 'Z') @ Matrix.Rotation(math.radians(roll * share), 3, 'Y') @ Matrix.Rotation(math.radians(up * share), 3, 'X'); r = world.inverted() @ r @ world; rig.pose.bones[name].rotation_mode = 'QUATERNION'; rig.pose.bones[name].rotation_quaternion = (basis[name].inverted() @ r @ basis[name]).to_quaternion()
    def cloth(): e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); v = np.empty(len(n) * 3); e.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
    def moved():
        """Where the bones alone would put it: one matrix for each point."""
        inv = rig.matrix_world.inverted(); B = {b_: np.array(rig.matrix_world @ rig.pose.bones[b_].matrix @ rig.data.bones[b_].matrix_local.inverted() @ inv) for b_ in w}; return sum(w[b_][:, None, None] * B[b_][None] for b_ in w)
    if len(sys.argv) < 4: return look(o, out_, rig, pose, w)
    for name, goal in [(sys.argv[3], POSES[sys.argv[3]])]:
        k.point_cache.frame_start, k.point_cache.frame_end = 1, rest + turn + stay; s.frame_start, s.frame_end = 1, rest + turn + stay; bpy.ops.ptcache.free_bake_all()
        for f in range(1, rest + turn + stay + 1):
            u = float(step((f - rest) / turn)); [rig.pose.bones[b_].keyframe_delete('rotation_quaternion') if False else None for b_ in ('Neck', 'Head')]; s.frame_set(f); pose(*[a * u for a in goal]); bpy.context.view_layer.update()
            if f == rest and 'rest' not in out: out['rest'] = cloth()
        M = moved(); v = cloth(); back = np.linalg.inv(M); own = np.einsum('nij,nj->ni', back[:, :3, :3], v) + back[:, :3, 3]; out[name] = own - out['rest']; print(name, round(time.time() - t), 's, away from the bones', np.linalg.norm(out[name], axis=1).max().round(4)); pose(0, 0, 0)
    np.savez(OUT / f'{name}.npz', rest=out['rest'], moved=out[name])


def look(o, out, rig, pose, w):
    s = bpy.context.scene; o.shape_key_clear(); o.data.shade_smooth(); q = o.modifiers.new('fine', 'SUBSURF'); q.levels = q.render_levels = 1; [setattr(x, 'hide_render', True) for x in s.objects if x.type == 'MESH' and x.name.startswith('Icos')]
    grey = bpy.data.materials.new('knit'); grey.use_nodes = True; grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.11, .105, .10, 1); grey.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; o.data.materials.append(grey); wo = s.world = bpy.data.worlds.new('w'); wo.use_nodes = True; wo.node_tree.nodes['Background'].inputs[1].default_value = .5
    for x in list(s.objects):
        if x.type == 'MESH' and x is not o:
            if any(m.material and m.material.name.split('.')[0] in ('suit', 'gear', 'parts', 'patch', 'ring', 'visor', 'lining', 'cap', 'black') for m in x.material_slots) and not any(m.material and m.material.name.split('.')[0] == 'skin' for m in x.material_slots): x.hide_render = 'eye' not in ' '.join(m.material.name for m in x.material_slots if m.material)
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 5; l.angle = .05; a = bpy.data.objects.new('s', l); a.rotation_euler = (math.radians(55), 0, math.radians(-50)); s.collection.objects.link(a); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 85; s.render.engine = 'CYCLES'; s.cycles.samples = 10; s.cycles.use_denoising = False; s.render.resolution_x = s.render.resolution_y = 380; s.view_settings.view_transform = 'Standard'
    from PIL import Image; sheet = Image.new('RGB', (380 * 5, 380 * 2)); rest = out['rest']
    for i, name in enumerate(('rest', 'up', 'down', 'left', 'up')):
        o.data.vertices.foreach_set('co', (rest + (out[name] if name != 'rest' and i < 4 else 0)).astype(np.float32).ravel()); o.data.update(); pose(*POSES.get(name, (0, 0, 0))); mid = Vector((0, .02, 1.50))
        for j, way in enumerate(((.55, -.95, .02), (1.1, .12, .0))): cam.location = mid + Vector(way); cam.rotation_euler = (mid - cam.location).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = str(OUT / 'v.png'); bpy.ops.render.render(write_still=True); sheet.paste(Image.open(OUT / 'v.png').convert('RGB'), (380 * i, 380 * j))
    sheet.save(OUT / 'hood.png')


if __name__ == '__main__': main()
