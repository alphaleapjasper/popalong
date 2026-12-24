"""Turns a sculpted Model into a GLB: paint, creases and skin weights are baked into its points."""
from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass

import numpy as np

from clay import F, Clay, Mat, Model, code, turn

#: The longest hair there can be, in model units.
HAIR_MOST = 0.25
#: How far from a paint edge the distance to it is still recorded, in model units.
EDGE_REACH = 0.05
RAYS = 26


@dataclass
class Baked:
    """One merged mesh. `base` and `over` are the paints either side of the nearest paint edge."""

    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    base: np.ndarray  # rgb + occlusion
    over: np.ndarray  # rgb + distance past the edge
    surf: np.ndarray  # rough, metal, glow, fuzz
    joints: np.ndarray
    weights: np.ndarray
    kind: np.ndarray  # surface either side of the edge, whether it is a leaf, 0
    hair: np.ndarray  # which way it lies, and its length
    leaf: np.ndarray  # number of the leaf it belongs to, or -1
    root: np.ndarray  # where that leaf is joined on


#: Surfaces that belong to living things are never one even colour.
LIVELY = {"fur": 0.13, "fleece": 0.06, "feather": 0.1, "skin": 0.06, "scales": 0.12, "fishscale": 0.08, "bark": 0.12, "rock": 0.1, "moss": 0.12, "leaf": 0.05, "face": 0.035, "tress": 0.14, "leather": 0.06}


def _mottle(p: np.ndarray, seed: int = 0) -> np.ndarray:
    """Soft patches, about -1 to 1."""
    r = np.random.default_rng(seed)
    total = np.zeros(len(p), dtype=F)
    for scale, power in ((4, 0.5), (9, 0.35), (21, 0.25)):
        for _ in range(3):
            d = r.normal(size=3)
            total += power * np.sin(p @ (d / np.linalg.norm(d)).astype(F) * scale + r.random() * 6.28 + 1.3 * np.sin(p @ r.normal(size=3).astype(F) * scale * 0.7))
    return total / 1.9


def _alive(rgb: np.ndarray, mat: Mat, p: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Darker along the back, paler underneath, and a little uneven all over."""
    power = LIVELY.get(mat.stuff, 0.0)
    if not power:
        return rgb
    under = 0.0 if mat.stuff in ("bark", "rock", "moss", "leaf", "face", "leather") else 0.09 * np.clip(-n[:, 1], 0, 1) - 0.07 * np.clip(n[:, 1], 0, 1)
    return np.clip(rgb * (1 + power * _mottle(p, len(mat.hex)) + under)[:, None], 0, 1)


def _surface(mat: Mat) -> tuple[float, float, float, float]:
    return mat.rough, mat.metal, mat.glow, mat.fuzz


def _bake_clay(model: Model, clay: Clay, order: dict[str, int]) -> Baked:
    v, f = clay.sculpt()
    n = clay.slope(v)
    mats, scores = clay.paint(v)
    who = scores.argmax(axis=1)
    tri = who[f]
    low, high = tri.min(axis=1), tri.max(axis=1)
    # Where three paints meet, one of them has to give way.
    keys = np.stack([f.ravel(), np.repeat(low, 3), np.repeat(high, 3)], axis=1)
    unique, index = np.unique(keys, axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    at, lo, hi = unique.T
    colours = np.array([m.rgb for m in mats], dtype=F)
    surfaces = np.array([_surface(m) for m in mats], dtype=F)
    past = np.where(lo == hi, -EDGE_REACH, (scores[at, hi] - scores[at, lo]) / 2)
    own = np.where(past > 0, hi, lo)
    by_bone = clay.weights(v[at])
    names = list(by_bone)
    w = np.stack([by_bone[b] for b in names], axis=1)
    joints, weights = _strongest(w, np.array([order[b] for b in names]))
    ones = np.ones((len(at), 1), dtype=F)
    here, facing = v[at], n[at]
    near, far = colours[lo].copy(), colours[hi].copy()
    for i, mat in enumerate(mats):
        for side, which in ((near, lo), (far, hi)):
            mine = which == i
            if mine.any():
                side[mine] = _alive(side[mine], mat, here[mine], facing[mine])
    for blush in clay.blushes:
        t = np.clip(0.5 - blush.region(here) / blush.soft, 0, 1)
        t = (blush.amount * t * t * (3 - 2 * t))[:, None]
        tint = np.array(Mat(blush.hex).rgb, dtype=F)
        near, far = near * (1 - t) + tint * t, far * (1 - t) + tint * t
    if clay.dye:
        near, far = clay.dye(here, near).astype(F), clay.dye(here, far).astype(F)
    codes = np.array([code(m) for m in mats], dtype=np.uint8)
    kind = np.stack([codes[lo], codes[hi], np.zeros(len(at), np.uint8), np.zeros(len(at), np.uint8)], axis=1)
    # Cloud keeps the size of its puffs where fur keeps its length.
    long = np.array([m.hair or (0.075 if m.stuff == "vapour" else 0) for m in mats], dtype=F)[own]
    hair = np.zeros((len(at), 4), dtype=F)
    if long.max() > 0:
        way = sum(by_bone[b][:, None] * model.lie(b, here) for b in names)
        way = way - facing * np.einsum("ij,ij->i", way, facing)[:, None]
        hair[:, :3] = way / (np.linalg.norm(way, axis=1, keepdims=True) + 1e-9)
        hair[:, 3] = np.clip(long * clay.length(here) / HAIR_MOST, 0, 1)
    return Baked(
        here, facing, index,
        np.hstack([near, ones]),
        np.hstack([far, np.clip(past / EDGE_REACH, -1, 1)[:, None] * 0.5 + 0.5]),
        surfaces[own], joints, weights, kind, hair, np.full(len(at), -1), here.copy(),
    )


def _strongest(w: np.ndarray, bones: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The four bones with the most say over each point."""
    pick = np.argsort(-w, axis=1)[:, :4]
    top = np.take_along_axis(w, pick, axis=1)
    top[top < 0.02] = 0
    top /= top.sum(axis=1, keepdims=True)
    joints = np.where(top > 0, bones[pick], 0)
    pad = 4 - top.shape[1]
    if pad:
        joints, top = np.pad(joints, ((0, 0), (0, pad))), np.pad(top, ((0, 0), (0, pad)))
    return joints.astype(np.uint8), top.astype(F)


def _outside_out(solid) -> np.ndarray:
    """Faces, all turned the same way as the normals beside them."""
    a, b, c = (solid.v[solid.f[:, i]] for i in range(3))
    way = np.einsum("ij,ij->i", np.cross(b - a, c - a), solid.n[solid.f].sum(axis=1))
    return np.where((way < 0)[:, None], solid.f[:, ::-1], solid.f)


def _bake_solid(bone: str, mat: Mat, solid, order: dict[str, int]) -> Baked:
    count = len(solid.v)
    joints = np.zeros((count, 4), dtype=np.uint8)
    joints[:, 0] = order[bone]
    weights = np.zeros((count, 4), dtype=F)
    weights[:, 0] = 1
    colour = np.tile(np.array(mat.rgb, dtype=F), (count, 1))
    if solid.tone is not None:
        colour = np.clip(colour * solid.tone, 0, 1).astype(F)
    colour = _alive(colour, mat, solid.v, solid.n)
    kind = np.zeros((count, 4), dtype=np.uint8)
    kind[:, 0] = kind[:, 1] = code(mat)
    kind[:, 2] = 0 if solid.leaf is None else 1
    hair = np.zeros((count, 4), dtype=F)
    if mat.hair:
        hair[:, 1], hair[:, 3] = -1, min(1, mat.hair / HAIR_MOST)
    return Baked(
        solid.v.astype(F), solid.n.astype(F), _outside_out(solid).astype(np.int64),
        np.hstack([colour, np.ones((count, 1), dtype=F)]),
        np.hstack([colour, np.zeros((count, 1), dtype=F)]),
        np.tile(np.array(_surface(mat), dtype=F), (count, 1)), joints, weights, kind, hair,
        np.full(count, -1) if solid.leaf is None else solid.leaf.astype(np.int64), solid.v.astype(F) if solid.root is None else solid.root.astype(F),
    )


def _merge(parts: list[Baked]) -> Baked:
    base = np.cumsum([0] + [len(p.v) for p in parts[:-1]])
    pick = lambda name: np.concatenate([getattr(p, name) for p in parts])  # noqa: E731
    faces = np.concatenate([p.f + b for p, b in zip(parts, base)])
    first = 0
    for p in parts:  # No two leaves on one model share a number.
        if p.leaf.max(initial=-1) >= 0:
            p.leaf = np.where(p.leaf >= 0, p.leaf + first, -1)
            first = int(p.leaf.max()) + 1
    return Baked(pick("v"), pick("n"), faces, pick("base"), pick("over"), pick("surf"), pick("joints"), pick("weights"), pick("kind"), pick("hair"), pick("leaf"), pick("root"))


def thinned(mesh: Baked, keep: float = 0.42) -> Baked:
    """The same model with fewer, bigger leaves, for phones."""
    count = int(mesh.leaf.max(initial=-1)) + 1
    if count < 60:
        return mesh
    stays = np.random.default_rng(count).random(count) < keep
    gone = (mesh.leaf >= 0) & ~stays[mesh.leaf]
    where = np.cumsum(~gone) - 1
    left = lambda a: a[~gone]  # noqa: E731
    v = np.where((mesh.leaf >= 0)[:, None], mesh.root + (mesh.v - mesh.root) * (0.9 / math.sqrt(keep)), mesh.v).astype(F)
    faces = where[mesh.f[~gone[mesh.f].any(axis=1)]]
    return Baked(left(v), left(mesh.n), faces, left(mesh.base), left(mesh.over), left(mesh.surf), left(mesh.joints), left(mesh.weights), left(mesh.kind), left(mesh.hair), left(mesh.leaf), left(mesh.root))


def _hemisphere(count: int) -> np.ndarray:
    i = np.arange(count) + 0.5
    r, a = np.sqrt(i / count), i * 2.399963
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], axis=1)


def shade_creases(mesh: Baked, blockers: np.ndarray, reach: float) -> None:
    """Darkens places that light has trouble getting into. `blockers` are the triangles that cast this shade."""
    import bpy  # noqa: F401  (mathutils comes with Blender)
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons(mesh.v.tolist(), mesh.f[blockers].tolist())
    rays = _hemisphere(RAYS)
    # Points shared by several paints only need asking once.
    spots, back = np.unique(np.round(np.hstack([mesh.v, mesh.n * 0.2]), 4), axis=0, return_inverse=True)
    at, normal = spots[:, :3], spots[:, 3:] * 5
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9
    helper = np.where(np.abs(normal[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]])
    x = np.cross(helper, normal)
    x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
    y = np.cross(normal, x)
    ways = rays[:, 0][None, :, None] * x[:, None] + rays[:, 1][None, :, None] * y[:, None] + rays[:, 2][None, :, None] * normal[:, None]
    starts = at + normal * reach * 0.015
    cast = tree.ray_cast
    shade = np.empty(len(at), dtype=F)
    for i, (o, ds) in enumerate(zip(starts.tolist(), ways.tolist())):
        o = Vector(o)
        dark = 0.0
        for d in ds:
            far = cast(o, d, reach)[3]
            if far is not None:
                dark += 1 - (far / reach) ** 1.0
        shade[i] = 1 - dark / RAYS
    mesh.base[:, 3] = np.clip(shade, 0.12, 1)[back.ravel()]


def bake(model: Model) -> Baked:
    order = {name: i for i, name in enumerate(model.bones)}
    parts, blocks = [], []
    coming_and_going = model.hidden["a"] | model.hidden["b"]
    for pelt in model.pelts:
        parts.append(pelt.bake(model, order))
        blocks.append(True)
    for clay in model.clays:
        parts.append(_bake_clay(model, clay, order))
        blocks.append(clay.lumps[0].pieces[0][0] not in coming_and_going)
    for bone, mat, solid in model.solids:
        parts.append(_bake_solid(bone, mat, solid, order))
        blocks.append(bone not in coming_and_going)
    mesh = _merge(parts)
    if "stretch" in model.traits:
        _stretch(model, mesh, order, *model.traits["stretch"])
    blockers = np.concatenate([np.full(len(p.f), b) for p, b in zip(parts, blocks)])
    if not blockers.any():
        blockers[:] = True
    seen = mesh.v[np.unique(mesh.f[blockers])]
    shade_creases(mesh, blockers, 0.36 * float((seen.max(axis=0) - seen.min(axis=0)).max()))
    lit = np.isin(mesh.joints[:, 0], [i for i, name in enumerate(model.bones) if _within(model, name, model.bright)])
    mesh.base[lit, 3] = 1 - (1 - mesh.base[lit, 3]) * 0.2
    return mesh


def _stretch(model: Model, mesh: Baked, order: dict[str, int], long: float, small: float) -> None:
    """Gives a vehicle the proportions of a real one: longer, on smaller wheels that stay round."""
    wheels = {i: model.bones[n] for n, i in order.items() if n.startswith("wheel")}
    drop = min((w.at[1] for w in wheels.values()), default=0) * (1 - small)
    turning = np.isin(mesh.joints[:, 0], list(wheels))
    for i, w in wheels.items():
        mine = mesh.joints[:, 0] == i
        mesh.v[mine] = (mesh.v[mine] - w.at) * small + w.at * vec_(1, small, long)
        w.at = w.at * vec_(1, small, long)
    mesh.v[~turning] = mesh.v[~turning] * vec_(1, 1, long) - vec_(0, drop, 0)
    mesh.n[~turning] /= vec_(1, 1, long)
    mesh.n /= np.linalg.norm(mesh.n, axis=1, keepdims=True) + 1e-9
    mesh.root = mesh.v.copy()
    for name, bone in model.bones.items():
        if not name.startswith("wheel") and name != "root":
            bone.at = bone.at * vec_(1, 1, long) - vec_(0, drop, 0)
    if "axles" in model.traits:
        model.traits["axles"], model.traits["wheel"] = round(model.traits["axles"] * long, 3), round(model.traits["wheel"] * small, 3)


def vec_(*xyz: float) -> np.ndarray:
    return np.array(xyz, dtype=F)


def _within(model: Model, bone: str | None, group: set[str]) -> bool:
    while bone:
        if bone in group:
            return True
        bone = model.bones[bone].parent
    return False


# --- posing --------------------------------------------------------------------------------------


def posed(model: Model, mesh: Baked, which: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points, normals and visible faces in one of the two poses, for measuring and for Blender."""
    world: dict[str, np.ndarray] = {}
    for name, bone in model.bones.items():
        pose = model.poses[which].get(name, {})
        m = np.eye(4)
        origin = bone.at - (model.bones[bone.parent].at if bone.parent else 0)
        m[:3, 3] = origin + np.array(pose.get("t", (0, 0, 0)))
        m[:3, :3] = turn(pose.get("r", (0, 0, 0))) * np.array(pose.get("s", (1, 1, 1)))
        world[name] = world[bone.parent] @ m if bone.parent else m
    skin = []
    for name, bone in model.bones.items():
        back = np.eye(4)
        back[:3, 3] = -bone.at
        skin.append(world[name] @ back)
    mats = np.stack(skin)
    blend = np.einsum("ij,ijkl->ikl", mesh.weights, mats[mesh.joints])
    v = np.einsum("ijk,ik->ij", blend[:, :3, :3], mesh.v) + blend[:, :3, 3]
    n = np.einsum("ijk,ik->ij", blend[:, :3, :3], mesh.n)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    gone = {i for i, name in enumerate(model.bones) if _is_hidden(model, name, which)}
    keep = ~np.isin(mesh.joints[mesh.f[:, 0], 0], list(gone)) if gone else np.ones(len(mesh.f), dtype=bool)
    return v.astype(F), n.astype(F), mesh.f[keep]


def _is_hidden(model: Model, bone: str, which: str) -> bool:
    return _within(model, bone, model.hidden[which])


# --- saving --------------------------------------------------------------------------------------


def to_glb(model: Model, mesh: Baked) -> bytes:
    """A standard GLB file, with a skin if the model has any bones to move."""
    moves = len(model.bones) > 1
    chunks: list[bytes] = []
    views, accessors = [], []

    def put(data: np.ndarray, kind: str, component: int, normalised: bool = False, target: int | None = 34962, span: bool = False) -> int:
        raw = data.tobytes()
        offset = sum(len(c) for c in chunks)
        chunks.append(raw + b"\0" * (-len(raw) % 4))
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(raw), **({"target": target} if target else {})})
        entry = {"bufferView": len(views) - 1, "componentType": component, "count": len(data), "type": kind}
        if normalised:
            entry["normalized"] = True
        if span:
            entry |= {"min": data.min(axis=0).tolist(), "max": data.max(axis=0).tolist()}
        accessors.append(entry)
        return len(accessors) - 1

    byte = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)  # noqa: E731
    attributes = {
        "POSITION": put(mesh.v.astype("<f4"), "VEC3", 5126, span=True),
        "NORMAL": put(mesh.n.astype("<f4"), "VEC3", 5126),
        "_BASE": put(byte(mesh.base), "VEC4", 5121, True),
        "_OVER": put(byte(mesh.over), "VEC4", 5121, True),
        "_SURF": put(byte(mesh.surf), "VEC4", 5121, True),
        "_KIND": put(mesh.kind, "VEC4", 5121),
    }
    if mesh.hair[:, 3].any():
        attributes["_HAIR"] = put(byte(np.hstack([mesh.hair[:, :3] * 0.5 + 0.5, mesh.hair[:, 3:]])), "VEC4", 5121, True)
    if moves:
        attributes["JOINTS_0"] = put(mesh.joints, "VEC4", 5121)
        w = np.floor(mesh.weights * 255 + 0.5).astype(int)
        w[:, 0] += 255 - w.sum(axis=1)
        attributes["WEIGHTS_0"] = put(w.astype(np.uint8), "VEC4", 5121, True)
    small = len(mesh.v) < 65536
    indices = put(mesh.f.astype("<u2" if small else "<u4").ravel(), "SCALAR", 5123 if small else 5125, target=34963)

    names = list(model.bones)
    nodes: list[dict] = [{"name": "toy", "mesh": 0}]
    skins = None
    if moves:
        nodes[0]["skin"] = 0
        for name in names:
            bone = model.bones[name]
            origin = bone.at - (model.bones[bone.parent].at if bone.parent else 0)
            children = [names.index(b.name) + 1 for b in model.bones.values() if b.parent == name]
            nodes.append({"name": name, "translation": [round(float(x), 5) for x in origin], **({"children": children} if children else {})})
        inverse = np.tile(np.eye(4, dtype="<f4"), (len(names), 1, 1))
        inverse[:, 3, :3] = -np.stack([model.bones[n].at for n in names])
        skins = [{"joints": list(range(1, len(names) + 1)), "inverseBindMatrices": put(inverse.reshape(-1, 16), "MAT4", 5126, target=None)}]
    extras = {
        "yaw": model.yaw,
        "poses": {k: {b: {c: [round(x, 4) for x in xs] for c, xs in p.items()} for b, p in v.items()} for k, v in model.poses.items()},
        "hidden": {k: sorted(v) for k, v in model.hidden.items()},
        **model.traits,
    }
    body = b"".join(chunks)
    document = {
        "asset": {"version": "2.0", "generator": "Popalong studio"},
        "scene": 0,
        "scenes": [{"nodes": [0] + ([1] if moves else []), "extras": extras}],
        "nodes": nodes,
        "meshes": [{"name": model.name, "primitives": [{"attributes": attributes, "indices": indices, "material": 0}]}],
        "materials": [{"name": "clay", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.6}}],
        "buffers": [{"byteLength": len(body)}],
        "bufferViews": views,
        "accessors": accessors,
        **({"skins": skins} if skins else {}),
    }
    text = json.dumps(document, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(body)
    return struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(body), b"BIN\0") + body


def measure(model: Model, mesh: Baked) -> dict[str, object]:
    """How big the model is in each pose, as the app sees it."""
    sizes = {}
    for which in ("a", "b"):
        v, _, f = posed(model, mesh, which)
        used = v[np.unique(f)]
        low, high = used.min(axis=0), used.max(axis=0)
        sizes[which] = {"low": [round(float(x), 3) for x in low], "high": [round(float(x), 3) for x in high]}
    return {"triangles": len(mesh.f), **sizes}
