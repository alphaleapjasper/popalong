"""Turns a real animal, modelled or scanned from life, into something a storybook can move: python3 studio/tame.py lion <model.glb>

It poses the animal's own skeleton, keeps as many triangles as a page can afford, looks up the colour of the coat at every
point, and remembers which bones each point follows. The result is studio/found/<name>.npz. The animals stand on the floor,
one unit tall, looking towards +z, with their left at +x, like everything else in the studio. `studio/beasts.py` lists them.
Give the person who made the animal their credit in THIRD-PARTY.md."""
from __future__ import annotations

import math
import re
import sys
from dataclasses import replace
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

from beasts import BEASTS, Beast

HERE = Path(__file__).resolve().parent
#: From Blender (x, y away from the reader, z up) to the studio (x, y up, z towards the reader).
FLIP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=np.float32)


def peeled(skins: list, least: int):
    """Makes one skin of a model that has several in the same place, and leaves out its twigs and pebbles."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in skins:
        o.data = o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active = skins[0]
    if len(skins) > 1:
        bpy.ops.object.join()
    one = skins[0]
    whole = bmesh.new()
    whole.from_mesh(one.data)
    seen, spare = set(), []
    for face in whole.faces:
        key = tuple(sorted(tuple(round(c, 4) for c in p.co) for p in face.verts))
        if key in seen:
            spare.append(face)
        seen.add(key)
    bmesh.ops.delete(whole, geom=spare, context="FACES")
    bmesh.ops.remove_doubles(whole, verts=whole.verts, dist=1e-4)
    whole.to_mesh(one.data)
    small = {int(p) for island in islands(one.data) if len(island) < least for p in island}
    whole.verts.ensure_lookup_table()
    bmesh.ops.delete(whole, geom=[whole.verts[p] for p in small], context="VERTS")
    whole.to_mesh(one.data)
    whole.free()
    return one


def rigged(spec: Beast):
    """Gives an animal without a skeleton one of its own, and joins its skin to it."""
    scene = bpy.context.scene
    skins = chosen(spec)
    if spec.layers:
        skins = [peeled(skins, spec.least)]
    balls = [o for o in scene.objects if o.type == "MESH" and spec.eyes and re.search(spec.eyes, o.name) and o not in skins and (not spec.keep or re.search(spec.keep, o.name))]
    corners = np.array([o.matrix_world @ v.co for o in skins for v in o.data.vertices]) @ np.array(upright(spec).to_3x3()).T
    low, high = corners.min(axis=0), corners.max(axis=0)
    fit = Matrix.Scale(1 / (high[2] - low[2]), 4) @ Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])) @ upright(spec)
    skins += balls
    for o in skins:
        o.data = o.data.copy()
        o.data.transform(fit @ o.matrix_world)
        o.parent, o.matrix_world = None, Matrix()
        # A skin that is split along the seams of its picture would come apart there.
        whole = bmesh.new()
        whole.from_mesh(o.data)
        bmesh.ops.remove_doubles(whole, verts=whole.verts, dist=1e-4)
        whole.to_mesh(o.data)
        whole.free()
    rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for chain, joints in spec.bones:
        for side, s in (("L", 1), ("R", -1)) if "*" in chain else (("", 1),):
            name, _, parent = chain.replace("*", side).partition("<")
            before = rig.data.edit_bones.get(parent) if parent else None
            for i, (a, b) in enumerate(zip(joints, joints[1:])):
                bone = rig.data.edit_bones.new(name + (str(i + 1) if i else ""))
                bone.head, bone.tail = ((s * p[0], -p[2], p[1]) for p in (a, b))
                bone.parent, before = before, bone
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in scene.objects:
        o.select_set(o in skins or o == rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    # What the heat did not reach (teeth, tongues, whiskers) goes with the nearest bone.
    ends = [(b.name, np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones]
    alone = {o.name: [v for v in o.data.vertices if sum(g.weight for g in v.groups) < 0.01] for o in skins}
    share_ = sum(map(len, alone.values())) / sum(len(o.data.vertices) for o in skins)
    print(f"{share_:.0%} of the points found no bone by themselves")
    # If that is more than a few teeth, none of them can be trusted: neighbours would follow different bones, and the skin would crack.
    scanned = share_ > spec.loose
    for o in skins:
        if scanned:
            o.vertex_groups.clear()
        for v in o.data.vertices if scanned else alone[o.name]:
            p = np.array(v.co)
            far = [np.linalg.norm(p - a - (b - a) * np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)) for _, a, b in ends]
            if not scanned:
                share = {int(np.argmin(far)): 1.0}
            else:  # A scan has too many holes for the heat to spread, so every point follows the bones around it, the nearest most.
                near = 1 / (np.array(far) ** 2 + 2e-4) ** 2.5
                pick = np.argsort(-near)[:4]
                share = {int(k): float(near[k] / near[pick].sum()) for k in pick}
            for k, much in share.items():
                if much > 0.02:
                    (o.vertex_groups.get(ends[k][0]) or o.vertex_groups.new(name=ends[k][0])).add([v.index], much, "REPLACE")
    bpy.context.view_layer.update()
    return rig


def upright(spec: Beast) -> Matrix:
    return Matrix.Rotation(math.radians(spec.tip), 4, "X") @ Matrix.Rotation(math.radians(spec.turn), 4, "Z")


def bend(rig, spec: Beast) -> None:
    """Turns the bones, in the order they are written. Angles are degrees about the animal's own left, up and forwards."""
    way = upright(spec).to_3x3().inverted()
    axes = [way @ Vector(a) for a in ((1, 0, 0), (0, 0, 1), (0, -1, 0))]
    frame = rig.matrix_world.to_3x3().normalized()
    for name, turns in spec.pose:
        pb = next((b for b in rig.pose.bones if re.fullmatch(name + r"(_\d+)?", b.name)), None)
        if not pb:
            sys.exit(f"There is no bone called {name}.")
        q = Quaternion()
        for axis, angle in zip(axes, turns):
            q = Quaternion(frame.inverted() @ axis, math.radians(angle)) @ q
        head = pb.matrix.translation.copy()
        pb.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pb.matrix
        bpy.context.view_layer.update()


def islands(mesh) -> list[list[int]]:
    """The separate pieces of a mesh."""
    root = list(range(len(mesh.vertices)))

    def find(i: int) -> int:
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    # Points in the same place count as joined, wherever the picture of the skin has its seams.
    seen: dict[tuple, int] = {}
    for i, p in enumerate(mesh.vertices):
        root[find(i)] = find(seen.setdefault(tuple(round(c, 4) for c in p.co), i))
    for e in mesh.edges:
        root[find(e.vertices[0])] = find(e.vertices[1])
    out: dict[int, list[int]] = {}
    for i in range(len(root)):
        out.setdefault(find(i), []).append(i)
    return list(out.values())


#: Pictures that lie beside a model rather than in it, by the name of their material.
PICTURES: dict[str, Path] = {}


class Paint:
    """The colours of a material, blurred a little, so that one point stands for the patch of coat around it."""

    def __init__(self, material, size: int) -> None:
        self.image, self.flat, self.holes = None, np.array([0.5, 0.5, 0.5], dtype=np.float32), None
        if material and material.name.lower() in PICTURES:
            picture = bpy.data.images.load(str(PICTURES[material.name.lower()]))
            self.image = self.load(picture, size)
            self.holes = self.load(picture, size, slice(3, 4))
            if self.holes.min() > 0.4:
                self.holes = None
            return
        node = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if material and material.use_nodes else None
        if not node:
            if material and material.node_tree and (picture := next((n for n in material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)):
                self.image = self.load(picture.image, size)
            return
        self.flat = np.array(node.inputs["Base Color"].default_value[:3], dtype=np.float32) ** (1 / 2.2)
        seen, todo = set(), [node.inputs["Base Color"]]
        while todo:
            for link in todo.pop().links:
                n = link.from_node
                if n.type == "TEX_IMAGE" and n.image:
                    self.image = self.load(n.image, size)
                    return
                if n not in seen:
                    seen.add(n)
                    todo += list(n.inputs)

    @staticmethod
    def load(image, size: int, what: slice = slice(0, 3)) -> np.ndarray:
        w, h = image.size
        px = np.empty(w * h * 4, dtype=np.float32)
        image.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)[..., what]
        f = max(1, w // size)
        return px[: h // f * f, : w // f * f].reshape(h // f, f, w // f, f, px.shape[2]).mean(axis=(1, 3))

    def at(self, u: float, v: float) -> np.ndarray:
        if self.image is None:
            return self.flat
        h, w, _ = self.image.shape
        return self.image[int((v % 1) * h) % h, int((u % 1) * w) % w]

    def there(self, uv: list) -> bool:
        """Whether there is anything at the middle of a triangle: hair is cut out of a picture."""
        if self.holes is None:
            return True
        h, w, _ = self.holes.shape
        u, v = np.mean(uv, axis=0)
        return bool(self.holes[int((v % 1) * h) % h, int((u % 1) * w) % w, 0] > 0.5)


def finer(spec: Beast) -> None:
    """Cuts long edges in half until there are none, and the picture on them is cut the same way."""
    mine = chosen(spec)
    ends = np.array([o.matrix_world @ Vector(c) for o in mine for c in o.bound_box])
    limit = spec.split * np.ptp(ends @ np.array(upright(spec).to_3x3()).T, axis=0)[2]
    for o in mine:
        mesh = bmesh.new()
        mesh.from_mesh(o.data)
        scale = o.matrix_world.to_scale().x
        for _ in range(9):
            bmesh.ops.triangulate(mesh, faces=mesh.faces)
            long = [e for e in mesh.edges if e.calc_length() * scale > limit]
            if not long:
                break
            bmesh.ops.subdivide_edges(mesh, edges=long, cuts=1)
        o.data = o.data.copy()
        mesh.to_mesh(o.data)
        mesh.free()


def creased(v: np.ndarray, f: np.ndarray, limit: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Which old point each new one is, the faces again, and the normals: a point on a sharp edge becomes one for each side."""
    flat = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    way = flat / (np.linalg.norm(flat, axis=1, keepdims=True) + 1e-12)
    around: list[list[tuple[int, int]]] = [[] for _ in v]
    for i, tri in enumerate(f):
        for k, at in enumerate(tri):
            around[at].append((i, k))
    old, out, normals = [], f.copy(), []
    least = math.cos(math.radians(limit))
    for at, corners in enumerate(around):
        groups: list[list] = []
        for i, k in sorted(corners, key=lambda c: -np.linalg.norm(flat[c[0]])):
            for g in groups:
                if g[0] @ way[i] / (np.linalg.norm(g[0]) + 1e-12) > least:
                    g[0] = g[0] + flat[i]
                    g[1].append((i, k))
                    break
            else:
                groups.append([flat[i].copy(), [(i, k)]])
        for total, members in groups:
            for i, k in members:
                out[i, k] = len(old)
            old.append(at)
            normals.append(total / (np.linalg.norm(total) + 1e-12))
    return np.array(old), out, np.array(normals, dtype=np.float32)


def chosen(spec: Beast) -> list:
    return [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons) and not o.name.startswith("Icosphere") and (not spec.keep or re.search(spec.keep, o.name)) and not (spec.drop and re.search(spec.drop, o.name))]


def rest(spec: Beast, turn: Matrix) -> tuple[np.ndarray, np.ndarray]:
    """Every point of the animal as it is now, and how much each belongs to its tail."""
    graph, points, tails = bpy.context.evaluated_depsgraph_get(), [], []
    for o in chosen(spec):
        mesh = o.evaluated_get(graph).to_mesh()
        mesh.transform(turn @ o.matrix_world)
        points.append(np.array([p.co for p in mesh.vertices], dtype=np.float32))
        tail = {g.index for g in o.vertex_groups if spec.tail and re.search(spec.tail, g.name)}
        tails.append(np.array([sum(g.weight for g in p.groups if g.group in tail) for p in o.data.vertices], dtype=np.float32))
    return np.concatenate(points), np.concatenate(tails)


def fitted(v: np.ndarray, trailing: np.ndarray) -> tuple[float, np.ndarray]:
    """How tall it is, and the point under the middle of its body, wherever its tail is."""
    low, high = v[trailing < 0.2].min(axis=0), v.max(axis=0)
    return high[2] - low[2], np.array([np.median(v[:, 0]), np.percentile(v[:, 1], (4, 96)).mean(), low[2]], dtype=np.float32)


def main() -> None:
    name, source = sys.argv[1:3]
    spec = BEASTS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if source.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=source)
        for picture in (Path(source).parent.parent / "Textures").glob("*_color*.tga"):  # A second head is called "A" in one place or the other.
            PICTURES[picture.stem.replace("_color", "").lower()] = picture
            if (called := re.fullmatch(r"([a-z]+\d+)_(\w+)_color_(\w)", picture.stem)):
                PICTURES[f"{called[1]}_{called[3]}_{called[2]}".lower()] = picture
    else:
        bpy.ops.import_scene.gltf(filepath=source)
    scene = bpy.context.scene
    rig = next((o for o in scene.objects if o.type == "ARMATURE"), None)
    if rig and spec.still:
        rig.animation_data_clear()
        for pb in rig.pose.bones:
            pb.matrix_basis = Matrix()
    elif rig:
        scene.frame_set(spec.frame)
        kept = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
        rig.animation_data_clear()
        for pb in rig.pose.bones:
            pb.matrix_basis = kept[pb.name]
    if spec.bones:
        rig = rigged(spec)
        spec = replace(spec, turn=0, tip=0)
    bpy.context.view_layer.update()
    socket, first_size = None, 1.0
    if rig and spec.eye:  # Measured before it is posed, and then it goes along with the head.
        *p, _, holder = spec.eye
        if not spec.bones:
            size, middle = fitted(*rest(spec, upright(spec)))
            first_size = size
            p = [p[0] * size + middle[0], p[1] * size + middle[2], p[2] * size - middle[1]]
        holder = next(b for b in rig.pose.bones if re.fullmatch(holder + r"(_\d+)?", b.name))
        inside = (upright(spec) @ rig.matrix_world @ holder.matrix).inverted()
        socket = holder, [inside @ Vector((p[0], -p[2], p[1])), inside @ Vector(((0 if spec.bones else 2 * middle[0]) - p[0], -p[2], p[1]))]
    if rig:
        bend(rig, spec)
    if spec.round:
        for o in chosen(spec):
            more = o.modifiers.new("round", "SUBSURF")
            more.levels, more.uv_smooth = spec.round, "PRESERVE_BOUNDARIES"
    if spec.split:
        finer(spec)
    graph = bpy.context.evaluated_depsgraph_get()
    turn = upright(spec)

    # The whole animal as one lot of triangles, with the colour and the bones of every corner.
    points, normals, colours, faces, bones, parts = [], [], [], [], [], []
    names = [b.name for b in rig.data.bones] if rig else []
    order = {n: i for i, n in enumerate(names)}
    first = 0
    paints: dict[str, Paint] = {}
    balls: list[list[float]] = []
    stuff: list[str] = []
    for o in chosen(spec):
        whole = o.evaluated_get(graph).to_mesh()
        whole.transform(turn @ o.matrix_world)
        whole.calc_loop_triangles()
        uv = whole.uv_layers.active
        v = np.array([p.co for p in whole.vertices], dtype=np.float32)
        weight = np.zeros((len(v), max(1, len(names))), dtype=np.float32)
        if names:
            called = [g.name for g in o.vertex_groups]
            for i, p in enumerate(whole.vertices if spec.round else o.data.vertices):
                for g in p.groups:
                    if called[g.group] in order:
                        weight[i, order[called[g.group]]] += g.weight
        total, count = np.zeros((len(v), 3), dtype=np.float32), np.zeros(len(v), dtype=np.float32)
        solid = []
        for t in whole.loop_triangles:
            material = o.material_slots[t.material_index].material if o.material_slots else None
            key = material.name if material else ""
            if key not in paints:
                paints[key] = Paint(material, spec.detail)
            solid.append(paints[key].there([uv.data[corner].uv for corner in t.loops] if uv else [(0, 0)]))
            for corner, at in zip(t.loops, t.vertices):
                total[at] += paints[key].at(*(uv.data[corner].uv if uv else (0, 0)))
                count[at] += 1
        tris = np.array([t.vertices for t in whole.loop_triangles], dtype=np.int64)[np.array(solid)]
        for n in [n for n in names if spec.sees and re.search(spec.sees, n)]:
            ball = weight[:, order[n]] > 0.5
            low_, high_ = v[ball].min(axis=0), v[ball].max(axis=0)
            balls.append([*((low_ + high_) / 2), (high_ - low_).max() / 2])
            tris = tris[~ball[tris].all(axis=1)]
        if spec.ball or spec.least:
            keep, floor_ = np.ones(len(v), dtype=bool), v[:, 2].min() + 0.14 * np.ptp(v[:, 2])
            for island in islands(whole):
                if spec.ball and len(island) == spec.ball:
                    low_, high_ = v[island].min(axis=0), v[island].max(axis=0)
                    balls.append([*((low_ + high_) / 2), (high_ - low_).max() / 2])
                    keep[island] = False
                elif len(island) < spec.least and v[island][:, 2].mean() > floor_:
                    keep[island] = False
            tris = tris[keep[tris].all(axis=1)]
            shown = np.zeros(len(v), dtype=bool)
            shown[np.unique(tris)] = True
            place = np.cumsum(shown) - 1
            v, weight, total, count, tris = v[shown], weight[shown], total[shown], count[shown], place[tris]
        points.append(v)
        colours.append(total / np.maximum(count, 1)[:, None])
        bones.append(weight)
        faces.append(tris + first)
        parts.append(np.full(len(v), len(parts)))
        stuff.append(o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else "")
        first += len(v)
        print("part", len(parts) - 1, o.name, len(whole.loop_triangles))
    v, rgb, w, f = np.concatenate(points), np.concatenate(colours), np.concatenate(bones), np.concatenate(faces)
    low, high = v.min(axis=0), v.max(axis=0)
    if spec.floor:  # Whatever it stands on in the museum is left behind.
        keep = v[:, 2] > low[2] + spec.floor * (high[2] - low[2]) - spec.slope * (v[:, 1] - (low[1] + high[1]) / 2)
        f = f[keep[f].all(axis=1)]
        used, f = np.unique(f, return_inverse=True)
        f = f.reshape(-1, 3)
        v, rgb, w, parts = v[used], rgb[used], w[used], [np.concatenate(parts)[used]]
        low, high = v[np.unique(f)].min(axis=0), v[np.unique(f)].max(axis=0)
    trailing = w[:, [i for i, n in enumerate(names) if spec.tail and re.search(spec.tail, n)]].sum(axis=1)
    if spec.tail:
        low[2] = v[trailing < 0.2][:, 2].min()
        thick = 0.012 * (high[2] - low[2])
        near = np.clip((low[2] + thick * 3 - v[:, 2]) / (thick * 3), 0, None)
        v[:, 2] = np.where((trailing > 0.2) & (near > 0), low[2] + thick * 3 * np.exp(-near), v[:, 2])
    seen = np.unique(f)
    size, middle = fitted(v[seen], trailing[seen])
    v = (v - middle) / size

    near = 0.00004 if spec.round else 0.0004
    # Every point's own way out. Points that were split along the seams of the pictures belong together.
    whose = np.concatenate(parts)
    face_n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    smooth = np.zeros_like(v)
    for k in range(3):
        np.add.at(smooth, f[:, k], face_n)
    _, same = np.unique(np.round(v / near).astype(np.int64), axis=0, return_inverse=True)
    pooled = np.zeros((same.max() + 1, 3), dtype=np.float32)
    np.add.at(pooled, same.ravel(), smooth)
    smooth = pooled[same.ravel()]
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True) + 1e-9

    # Fewer triangles, spent where the shape needs them, and the pattern of the coat.
    # Both sides of a seam in the picture have to be raised by the same, or the skin would tear there.
    bright = np.bincount(same.ravel(), rgb @ np.array([0.3, 0.6, 0.1])) / np.bincount(same.ravel())
    raised = v + smooth * bright[same.ravel()][:, None].astype(np.float32) * spec.relief if spec.relief else v
    mesh = bpy.data.meshes.new("all")
    mesh.from_pydata(raised.tolist(), [], f.tolist())
    o = bpy.data.objects.new("all", mesh)
    scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    weld = o.modifiers.new("weld", "WELD")
    weld.merge_threshold = near
    less = o.modifiers.new("less", "DECIMATE")
    graph = bpy.context.evaluated_depsgraph_get()
    less.ratio = 1
    graph.update()
    whole = o.evaluated_get(graph).to_mesh()
    whole.calc_loop_triangles()
    less.ratio = min(1, spec.tris / len(whole.loop_triangles))
    graph.update()
    thin = o.evaluated_get(graph).to_mesh()
    thin.calc_loop_triangles()
    nv = np.array([p.co for p in thin.vertices], dtype=np.float32)
    nf = np.array([t.vertices for t in thin.loop_triangles], dtype=np.int64)

    # Everything else is looked up on the real animal, at the nearest place on its skin.
    tree = BVHTree.FromPolygons(raised.tolist(), f.tolist())
    normal, colour, weight, part = np.zeros_like(nv), np.zeros_like(nv), np.zeros((len(nv), w.shape[1]), dtype=np.float32), np.zeros(len(nv), dtype=np.uint8)
    for i, p in enumerate(nv):
        at, _, face, _ = tree.find_nearest(Vector(p))
        a, b, c = (raised[f[face, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        area = n @ n + 1e-20
        q = np.array(at) - a
        share_c = np.cross(b - a, q) @ n / area
        share_b = np.cross(q, c - a) @ n / area
        s = np.clip(np.array([1 - share_b - share_c, share_b, share_c], dtype=np.float32), 0, 1)
        s /= s.sum()
        colour[i], weight[i], normal[i] = s @ rgb[f[face]], s @ w[f[face]], s @ smooth[f[face]]
        if np.linalg.norm(normal[i]) < 0.3:  # On a sharp edge the two sides cancel out.
            normal[i] = n / math.sqrt(area)
        part[i] = whose[f[face, 0]]
        if spec.relief:  # Laid flat again.
            nv[i] = s @ v[f[face]]
    if spec.hard:
        old, nf, normal = creased(nv, nf, spec.hard)
        nv, colour, weight, part = nv[old], colour[old], weight[old], part[old]
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9
    weight /= weight.sum(axis=1, keepdims=True) + 1e-9
    pick = np.argsort(-weight, axis=1)[:, :6]
    top = np.take_along_axis(weight, pick, axis=1)
    joints = np.zeros((len(names), 6), dtype=np.float32)
    above = np.array([order[b.parent.name] if b.parent else -1 for b in rig.data.bones] if rig else [], dtype=np.int16)
    stand = lambda p: FLIP @ ((np.array(turn @ rig.matrix_world @ p) - middle) / size)  # noqa: E731
    for i, n in enumerate(names):
        pb = rig.pose.bones[n]
        joints[i, :3] = stand(pb.head)
        # Which way it points: at the next bone, or on from the one before.
        young = [stand(c.head) for c in pb.children]
        way = np.mean(young, axis=0) - joints[i, :3] if young else joints[i, :3] - stand(pb.parent.head) if pb.parent else np.array([0, 0, 1])
        joints[i, 3:] = way / (np.linalg.norm(way) + 1e-9) * (-1 if spec.against and re.search(spec.against, n) else 1)
    eyes = [[*(FLIP @ ((np.array(b[:3]) - middle) / size)), b[3] / size] for b in balls]
    for o in [o for o in scene.objects if o.type == "MESH" and spec.eyes and re.search(spec.eyes, o.name) and (not spec.keep or re.search(spec.keep, o.name))]:
        whole = o.evaluated_get(graph).to_mesh()
        whole.transform(turn @ o.matrix_world)
        for island in islands(whole):
            p = np.array([whole.vertices[i].co for i in island])
            a, b = p.min(axis=0), p.max(axis=0)
            eyes.append([*(FLIP @ (((a + b) / 2 - middle) / size)), (b - a).max() / 2 / size])
    if spec.eye:
        holder, both = socket
        eyes = [[*stand(holder.matrix @ p), spec.eye[3] * first_size / size] for p in both]
    eyes = sorted(eyes, key=lambda e: -e[3])[:2]
    eyes = np.array(sorted(eyes, key=lambda e: -e[0]), dtype=np.float32).reshape(-1, 4)
    out = HERE / "found" / f"{name}.npz"
    np.savez_compressed(
        out, v=(nv @ FLIP.T).astype(np.float32), n=np.round(normal @ FLIP.T * 127).astype(np.int8), f=nf.astype(np.uint16 if len(nv) < 65536 else np.uint32),
        rgb=np.round(np.clip(colour, 0, 1) * 255).astype(np.uint8), part=part, pick=pick.astype(np.uint8), top=np.round(top * 255).astype(np.uint8), names=np.array(names), joints=joints, eyes=eyes, stuff=np.array(stuff), above=above,
    )
    print(f"{name}: {len(nf)} of {len(f)} triangles, {len(nv)} points, {len(eyes)} eyes, {out.stat().st_size // 1024} KB, size {np.round((high - low) / size, 2)}")


main()
