"""Turns the models into Blender's own meshes, surfaces and hair, for the pictures that are path traced by studio/places/cover.py.

How it is done, with procedural surfaces, hair curves, a real lens and a film response, follows Squirrel View by Zambrini (see
THIRD-PARTY.md). Needs the models from studio/build.py first.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from clay import turn  # noqa: E402

KINDS = json.loads((ROOT / "src/data/surfaces.json").read_text())
NUMBER = {k["name"]: i for i, k in enumerate(KINDS)}
HAIR_MOST = 0.25
F = np.float32


# --- reading models ------------------------------------------------------------------------------


@dataclass
class Shape:
    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    base: np.ndarray
    over: np.ndarray
    surf: np.ndarray
    kind: np.ndarray
    hair: np.ndarray
    #: Where each point was before the model took up its pose, which is where its surface is fixed.
    rest: np.ndarray
    facing: np.ndarray


@cache
def read(name: str, pose: str) -> Shape:
    """Opens a raw model and puts it in one of its poses."""
    raw = (HERE / ".raw" / f"{name}.glb").read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20 : 20 + size])
    body = raw[28 + size :]

    def get(index: int) -> np.ndarray:
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        kind = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        wide = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        out = np.frombuffer(body, kind, a["count"] * wide, view["byteOffset"]).reshape(-1, wide)
        return out.astype(F) / 255 if a.get("normalized") else out

    primitive = doc["meshes"][0]["primitives"][0]
    at = primitive["attributes"]
    v, n, f = get(at["POSITION"]), get(at["NORMAL"]), get(primitive["indices"]).reshape(-1, 3).astype(np.int64)
    rest, facing = v.copy(), n.copy()
    hair = get(at["_HAIR"]).astype(F).copy() if "_HAIR" in at else np.zeros((len(v), 4), F)
    if hair.max() > 1.5:
        hair /= 255
    hair[:, :3] = hair[:, :3] * 2 - 1
    extras = doc["scenes"][0]["extras"]
    if "JOINTS_0" in at:
        joints, weights = get(at["JOINTS_0"]).astype(int), get(at["WEIGHTS_0"])
        nodes = doc["nodes"]
        order = doc["skins"][0]["joints"]
        parent = {c: i for i, node in enumerate(nodes) for c in node.get("children", [])}
        world: dict[int, np.ndarray] = {}
        home_: dict[int, np.ndarray] = {}
        gone: set[int] = set()
        for i in order:
            node = nodes[i]
            p = extras["poses"][pose].get(node["name"], {})
            home = np.array(node["translation"])
            m = np.eye(4)
            m[:3, 3] = home + np.array(p.get("t", (0, 0, 0)))
            m[:3, :3] = turn(p.get("r", (0, 0, 0))) * np.array(p.get("s", (1, 1, 1)))
            up = parent.get(i)
            world[i] = world[up] @ m if up in world else m
            home_[i] = home + (home_[up] if up in home_ else 0)
            if node["name"] in extras["hidden"][pose] or up in gone:
                gone.add(i)
        skin = []
        for i in order:
            back = np.eye(4)
            back[:3, 3] = -home_[i]
            skin.append(world[i] @ back)
        blend = np.einsum("ij,ijkl->ikl", weights, np.stack(skin)[joints])
        v = np.einsum("ijk,ik->ij", blend[:, :3, :3], v) + blend[:, :3, 3]
        n = np.einsum("ijk,ik->ij", blend[:, :3, :3], n)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        hair[:, :3] = np.einsum("ijk,ik->ij", blend[:, :3, :3], hair[:, :3])
        hidden = [order.index(i) for i in gone]
        f = f[~np.isin(joints[f[:, 0], 0], hidden)]
    kind = get(at["_KIND"])
    kind = (kind * 255).round().astype(int) if kind.max() <= 1.001 and kind.dtype != np.uint8 else kind.astype(int)
    return Shape(v, n, f, get(at["_BASE"]), get(at["_OVER"]), get(at["_SURF"]), kind, hair, rest, facing)


def linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb(hexed: str) -> tuple[float, float, float, float]:
    h = hexed.lstrip("#")
    return (*(float(linear(np.array(int(h[i : i + 2], 16) / 255))) for i in (0, 2, 4)), 1.0)


def upright(p: np.ndarray) -> np.ndarray:
    """From the app's axes to Blender's."""
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], axis=1)


# --- materials -----------------------------------------------------------------------------------


#: Windows are only lit after dark.
NIGHT_NOW = [False]


class Nodes:
    """A shorter way to write shader networks."""

    def __init__(self, tree) -> None:
        self.tree = tree

    def add(self, kind: str, inputs: dict | None = None, **settings):
        node = self.tree.nodes.new(kind)
        for key, value in settings.items():
            setattr(node, key, value)
        for key, value in (inputs or {}).items():
            self.put(node.inputs[key], value)
        return node

    def put(self, socket, value) -> None:
        if hasattr(value, "is_output"):
            self.tree.links.new(value, socket)
        elif hasattr(value, "outputs"):
            self.tree.links.new(value.outputs[0], socket)
        else:
            socket.default_value = value

    def maths(self, how: str, *values, clamp: bool = False):
        node = self.add("ShaderNodeMath", operation=how, use_clamp=clamp)
        for i, value in enumerate(values):
            self.put(node.inputs[i], value)
        return node.outputs[0]

    def mix(self, t, a, b, how: str = "MIX"):
        node = self.add("ShaderNodeMix", data_type="RGBA", blend_type=how)
        self.put(node.inputs["Factor"], t)
        self.put(node.inputs[6], a)
        self.put(node.inputs[7], b)
        return node.outputs[2]


def attribute(t: Nodes, name: str):
    return t.add("ShaderNodeAttribute", attribute_name=name)


@cache
def picture(name: str) -> bpy.types.Image:
    """The tint and the height of a surface, side by side in one picture."""
    from PIL import Image

    file = ROOT / f"public/surfaces/full/{name}.webp"
    sheet = np.asarray(Image.open(file).convert("L"), dtype=F) / 255 if file.exists() else np.full((8, 8), 0.5, F)
    k = sheet.shape[0] // 2
    out = np.ones((k, k, 4), F)
    out[..., 0], out[..., 1] = sheet[k:, :k], sheet[k:, k:]
    image = bpy.data.images.new(name, k, k, float_buffer=True, is_data=True)
    image.pixels.foreach_set(out[::-1].ravel())
    image.pack()
    return image


def surface(code: int) -> bpy.types.Material:
    """One of the app's surfaces, for Cycles. Its texture is looked at from three sides at once, just as in the app."""
    name = f"surface-{code}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    kind = KINDS[code % 64]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = Nodes(m.node_tree)
    skin = m.node_tree.nodes["Principled BSDF"]
    base, over, surf, spot, face = (attribute(t, n) for n in ("base", "over", "surf", "spot", "face"))
    paint = t.mix(t.maths("GREATER_THAN", over.outputs["Alpha"], 0.5), base.outputs["Color"], over.outputs["Color"])
    parts = t.add("ShaderNodeSeparateColor", {0: surf.outputs["Color"]})
    rough, metal, glow = parts.outputs[0], parts.outputs[1], parts.outputs[2]

    where, way = t.add("ShaderNodeSeparateXYZ", {0: spot.outputs["Vector"]}), t.add("ShaderNodeSeparateXYZ", {0: face.outputs["Vector"]})
    x, y, z = (where.outputs[i] for i in range(3))
    weights = [t.maths("POWER", t.maths("ABSOLUTE", way.outputs[i]), 6.0) for i in range(3)]
    total = t.maths("ADD", t.maths("ADD", weights[0], weights[1]), t.maths("ADD", weights[2], 1e-4))
    sums = [None, None]
    for w, (u, v) in zip(weights, ((z, y), (x, z), (x, y))):
        uv = t.add("ShaderNodeCombineXYZ", {0: u, 1: v})
        look = t.add("ShaderNodeSeparateColor", {0: t.add("ShaderNodeTexImage", {0: uv.outputs[0]}, image=picture(kind["name"])).outputs[0]})
        share = t.maths("DIVIDE", w, total)
        for i in (0, 1):
            part = t.maths("MULTIPLY", look.outputs[i], share)
            sums[i] = part if sums[i] is None else t.maths("ADD", sums[i], part)
    tint, high = sums
    tone = t.maths("ADD", t.maths("MULTIPLY", t.maths("SUBTRACT", t.maths("MULTIPLY", tint, 2.0), 1.0), float(kind["tint"])), 1.0)
    colour = t.mix(1.0, paint, t.add("ShaderNodeCombineColor", {0: tone, 1: tone, 2: tone}).outputs[0], "MULTIPLY")
    # No two things are quite the same colour.
    luck = t.add("ShaderNodeObjectInfo").outputs["Random"]
    colour = t.add("ShaderNodeHueSaturation", {"Hue": t.maths("ADD", 0.494, t.maths("MULTIPLY", luck, 0.012)), "Value": t.maths("ADD", 0.93, t.maths("MULTIPLY", luck, 0.14)), "Color": colour}).outputs[0]
    t.put(skin.inputs["Base Color"], colour if kind["name"] != "ember" else t.mix(1.0, colour, (0.55, 0.62, 0.12, 1), "MULTIPLY"))
    t.put(skin.inputs["Roughness"], t.maths("ADD", rough, t.maths("MULTIPLY", t.maths("SUBTRACT", 0.5, high), 1.6 * kind["spread"]), clamp=True))
    t.put(skin.inputs["Metallic"], metal)
    # Film turns bright yellow into cream, so the sun starts out more golden than it should look.
    t.put(skin.inputs["Emission Color"], paint if kind["name"] != "ember" else t.mix(1.0, paint, (0.86, 1.12, 0.1, 1), "MULTIPLY"))
    t.put(skin.inputs["Emission Strength"], t.maths("MULTIPLY", t.maths("GREATER_THAN", glow, 0.5 if not NIGHT_NOW[0] else 0.3), t.maths("MULTIPLY", glow, 0.8 if kind["name"] == "ember" else 0.75 if kind["name"] == "regolith" else 2.4)))
    t.put(skin.inputs["Sheen Weight"], t.maths("MULTIPLY", surf.outputs["Alpha"], 0.3))
    skin.inputs["Sheen Roughness"].default_value = 0.45
    bump = t.add("ShaderNodeBump", {"Strength": min(1.0, 0.8 * kind["bump"]) * {"metal": 0.1, "plain": 0.15, "wood": 0.6}.get(kind["name"], 1.0), "Distance": 0.034 / kind["repeat"], "Height": high})
    if kind["name"] in ("plain", "metal"):  # Glass and polished paint are smooth.
        t.put(bump.inputs["Strength"], t.maths("MULTIPLY", 0.12, t.maths("SUBTRACT", t.maths("MULTIPLY", rough, 4.0), 0.9), clamp=True))
    if kind["bump"]:
        t.put(skin.inputs["Normal"], bump)
    if kind["name"] in ("face", "skin", "leather", "fleece"):
        skin.inputs["Subsurface Weight"].default_value = {"face": 0.35, "skin": 0.12}.get(kind["name"], 0.04)
        skin.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.18)
        skin.inputs["Subsurface Scale"].default_value = 0.02
    out = m.node_tree.nodes["Material Output"]
    if kind["name"] == "leaf":
        soak = t.add("ShaderNodeBsdfTranslucent", {"Color": colour, "Normal": bump})
        t.put(out.inputs[0], t.add("ShaderNodeMixShader", {0: 0.38, 1: skin, 2: soak}))
    if kind["name"] == "vapour":  # Mist: no edge to it, and light goes right through.
        lumps = t.add("ShaderNodeTexNoise", {"Vector": spot.outputs["Vector"], "Scale": 9.0, "Detail": 8.0, "Roughness": 0.62}).outputs[0]
        edge = t.add("ShaderNodeLayerWeight", {"Blend": 0.42, "Normal": t.add("ShaderNodeBump", {"Strength": 0.7, "Distance": 0.05, "Height": lumps})}).outputs["Facing"]
        solid = t.maths("MULTIPLY", t.maths("SUBTRACT", 1.0, edge), t.maths("MULTIPLY", 1.9, lumps), clamp=True)
        solid = t.maths("POWER", solid, 1.3)
        paint = t.mix(0.34, paint, (0.8, 0.84, 0.88, 1.0))  # Light bounces about inside a cloud, and washes its colour out.
        soft = t.add("ShaderNodeMixShader", {0: 0.5, 1: t.add("ShaderNodeBsdfDiffuse", {"Color": paint}), 2: t.add("ShaderNodeBsdfTranslucent", {"Color": paint})})
        soft = t.add("ShaderNodeAddShader", {0: soft, 1: t.add("ShaderNodeEmission", {"Color": paint, "Strength": 0.0 if NIGHT_NOW[0] else 0.16})})
        burn = t.add("ShaderNodeEmission", {"Color": paint, "Strength": 6.0})
        either = t.add("ShaderNodeMixShader", {0: t.maths("GREATER_THAN", glow, 0.5), 1: soft, 2: burn})
        t.put(out.inputs[0], t.add("ShaderNodeMixShader", {0: solid, 1: t.add("ShaderNodeBsdfTransparent"), 2: either}))
    return m


def hair_material() -> bpy.types.Material:
    if "hair" in bpy.data.materials:
        return bpy.data.materials["hair"]
    m = bpy.data.materials.new("hair")
    m.use_nodes = True
    t = Nodes(m.node_tree)
    p = t.add("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR")
    along = t.add("ShaderNodeHairInfo").outputs["Intercept"]
    shade = attribute(t, "shade").outputs["Color"]
    t.put(p.inputs["Color"], t.mix(along, t.mix(1.0, shade, (0.62, 0.58, 0.55, 1), "MULTIPLY"), shade))
    for name, value in (("Roughness", 0.36), ("Radial Roughness", 0.5), ("IOR", 1.4), ("Random Roughness", 0.25), ("Coat", 0.0)):
        p.inputs[name].default_value = value
    t.put(m.node_tree.nodes["Material Output"].inputs[0], p)
    return m


# --- turning models into Blender's meshes and hair -------------------------------------------------


def mesh_of(name: str, s: Shape) -> bpy.types.Mesh:
    used, f = np.unique(s.f, return_inverse=True)
    f = f.reshape(-1, 3)
    pick = lambda a: a[used]  # noqa: E731
    mesh = bpy.data.meshes.new(name)
    v = upright(pick(s.v)).astype(F)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", v.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    base, over, surf = pick(s.base).copy(), pick(s.over).copy(), pick(s.surf)
    base[:, :3], over[:, :3] = linear(base[:, :3]), linear(over[:, :3])
    for label, data in (("base", base), ("over", over), ("surf", surf)):
        mesh.attributes.new(label, "FLOAT_COLOR", "POINT").data.foreach_set("color", data.astype(F).ravel())
    codes = np.where(over[:, 3] > 0.5, pick(s.kind)[:, 1], pick(s.kind)[:, 0])
    axis = (codes // 64)[:, None]
    repeat = np.array([k["repeat"] for k in KINDS], F)[codes % 64][:, None]
    grain = lambda p: np.where(axis == 0, p, np.where(axis == 1, p[:, [1, 0, 2]], p[:, [0, 2, 1]]))  # noqa: E731
    mesh.attributes.new("spot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", (grain(pick(s.rest)) * repeat).astype(F).ravel())
    mesh.attributes.new("face", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", grain(pick(s.facing)).astype(F).ravel())
    kinds = np.sort(codes[f], axis=1)[:, 1]
    names = np.unique(kinds)
    for k in names:
        mesh.materials.append(surface(int(k)))
    mesh.polygons.foreach_set("material_index", np.searchsorted(names, kinds).astype(np.int32))
    mesh.update()
    mesh.normals_split_custom_set_from_vertices(upright(pick(s.n)).tolist())
    mesh["low"], mesh["tall"] = float(v[:, 2].min()), float(v[:, 2].max() - v[:, 2].min())
    return mesh


def coat_of(name: str, s: Shape, thick: float, most: int) -> bpy.types.Curves | None:
    """Every hair, growing the way the app grows it, only finer and closer together."""
    kind = s.kind[:, 0] % 64
    long = s.hair[:, 3] * HAIR_MOST * (kind != NUMBER["vapour"])
    f = s.f[long[s.f].max(axis=1) > 0.004]
    if len(f) < 20:
        return None
    a, b, c = (s.v[f[:, i]] for i in range(3))
    room = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 * np.where(kind[f[:, 0]] == NUMBER["tress"], 5, 1)
    count = int(min(most, room.sum() * thick))
    if count < 40:
        return None
    g = np.random.default_rng(len(f))
    who = f[g.choice(len(f), count, p=room / room.sum())]
    u, v = g.random((2, count))
    over = u + v > 1
    u, v = np.where(over, 1 - u, u), np.where(over, 1 - v, v)
    w = np.stack([1 - u - v, u, v], axis=1)
    blend = lambda q: np.einsum("ij,ijk->ik", w, q[who])  # noqa: E731
    root, up, lie, size = blend(s.v), blend(s.n), blend(s.hair[:, :3]), np.einsum("ij,ij->i", w, long[who])
    up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9
    lie /= np.linalg.norm(lie, axis=1, keepdims=True) + 1e-9
    luck = g.random((count, 1))
    stuff = kind[who[:, 0]]
    fluffy = np.isin(stuff, [NUMBER["fleece"], NUMBER["cloth"], NUMBER["knit"]])[:, None].astype(F)
    sleek = (stuff == NUMBER["tress"])[:, None]
    tuft = np.sin(root[:, [1, 2, 0]] * 43 + np.sin(root[:, [2, 0, 1]] * 29) * 2) * 0.26 + np.sin(root[:, [2, 0, 1]] * 131 + luck * 6) * 0.16
    reach = (size[:, None] * (0.62 + 0.62 * luck)).astype(F)
    step = lambda x, lo, hi: (lambda q: q * q * (3 - 2 * q))(np.clip((x - lo) / (hi - lo), 0, 1))  # noqa: E731
    hangs = step(size[:, None], 0.06, 0.13) * (1 - fluffy)
    flat = step(size[:, None], 0.03, 0.012) * (1 - fluffy)
    out = (up * (0.9 + (0.42 - 0.9) * flat) + lie * 0.85) * (1 - fluffy * 0.6) + up * fluffy * 0.6
    out = out * (1 - hangs) + hangs * (lie + up * 0.5) + tuft * (0.55 + 1.05 * fluffy)
    out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    down = lie * 1.25 + up * 0.18 + tuft * 0.8
    down /= np.linalg.norm(down, axis=1, keepdims=True) + 1e-9
    joints = 7
    t = np.linspace(0, 1, joints)[None, :, None]
    p = root[:, None] + reach[:, None] * (out[:, None] * t * (1 - 0.42 * t) + down[:, None] * t * t * (0.72 + (0.1 - 0.72) * fluffy)[:, None])
    p[..., 1] -= (reach[:, None] * t * t)[..., 0] * (0.12 + 0.42 * hangs)
    p += (fluffy * reach)[:, None] * 0.34 * np.concatenate([np.sin(t * 9 + luck[:, None] * 40), np.cos(t * 8 + luck[:, None] * 60), np.sin(t * 7 + luck[:, None] * 20)], axis=2) * t
    lock = np.sin(root[:, [1, 2, 0]] * 61 + np.sin(root[:, [2, 0, 1]] * 37) * 2)
    comb = lie[:, None] + up[:, None] * 0.1 + lock[:, None] * 0.13 * t + (luck - 0.5)[:, None] * 0.16 * lock[:, None][..., [2, 0, 1]]
    comb /= np.linalg.norm(comb, axis=2, keepdims=True) + 1e-9
    hung = root[:, None] + up[:, None] * reach[:, None] * (0.05 + 0.2 * luck[:, None]) * t * (1.35 - t) + reach[:, None] * t * comb
    hung[..., 1] -= (reach[:, None] * t * t)[..., 0] * 0.2
    p = np.where(sleek[:, None], hung, p)
    curves = bpy.data.hair_curves.new(name)
    curves.add_curves([joints] * count)
    curves.attributes["position"].data.foreach_set("vector", upright(p.reshape(-1, 3)).astype(F).ravel())
    wide = (0.00045 + reach * 0.0052) * np.where(sleek, 0.55, 1)
    radius = (wide[:, None] * (1 - 0.86 * t**1.6)).astype(F)
    (curves.attributes.get("radius") or curves.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", radius.ravel())
    past = np.einsum("ij,ij->i", w, s.over[who][..., 3]) * 2 - 1 + (g.random(count) - 0.5) * 0.7
    shade = np.where((past > 0)[:, None], blend(s.over[:, :3]), blend(s.base[:, :3])) * g.uniform(0.84, 1.16, (count, 1))
    colour = np.ones((count, 4), F)
    colour[:, :3] = linear(np.clip(shade, 0.004, 0.96))
    curves.attributes.new("shade", "FLOAT_COLOR", "CURVE").data.foreach_set("color", colour.ravel())
    curves.materials.append(hair_material())
    return curves


# --- the picture ---------------------------------------------------------------------------------


def develop(shot: Path) -> "Image.Image":  # noqa: F821
    """What the camera does after the shutter: a little halation, darker corners, and grain."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter

    a = np.asarray(Image.open(shot).convert("RGB"), dtype=F) / 255
    high, wide = a.shape[:2]
    glow = np.clip(a - 0.72, 0, 1)
    halo = np.stack([gaussian_filter(glow[..., i], s * wide / 1000) for i, s in enumerate((18, 11, 7))], axis=2)
    a = 1 - (1 - a) * (1 - halo * np.array([0.5, 0.3, 0.2], F))
    y, x = np.mgrid[-1:1:high * 1j, -1:1:wide * 1j]
    a *= (1 - 0.13 * np.clip(np.hypot(x * 0.8, y * 0.9) - 0.45, 0, 1) ** 1.5)[..., None]
    g = np.random.default_rng(1)
    grain = gaussian_filter(g.normal(0, 1, (high, wide)).astype(F), 0.6)
    a += (grain / grain.std() * 0.011 * (1 - np.abs(a.mean(axis=2) - 0.4)))[..., None]
    grey = a @ np.array([0.2126, 0.7152, 0.0722], F)
    a = grey[..., None] + (a - grey[..., None]) * 1.1
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
