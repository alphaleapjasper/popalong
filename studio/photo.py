"""Photographs the models for the covers and the app icon: python3 studio/photo.py [book...] [--draft] [--icon].

The models that are in the books are set out of doors in Blender, under a physical sky, and path traced: light really
bounces, soaks through leaves and ears, and runs along every hair. How it is done, with procedural surfaces, hair curves,
a real lens and a film response, follows Squirrel View by Zambrini (see THIRD-PARTY.md). No photograph goes in.

Needs the models from studio/build.py first. The pictures are kept in art/photos, and `npm run covers` adds the titles.
"""
from __future__ import annotations

import json
import math
import random
import struct
import sys
import tempfile
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from clay import noise, turn  # noqa: E402

KINDS = json.loads((ROOT / "src/data/surfaces.json").read_text())
NUMBER = {k["name"]: i for i, k in enumerate(KINDS)}
HAIR_MOST = 0.25
#: The whole picture is for tall books. Wide ones use the lower part of it, and leave out some of the sky.
SIZE = (1000, 1686)
WIDE = 1190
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


# --- the set -------------------------------------------------------------------------------------


@dataclass
class Light:
    """The time of day."""

    #: How high the sun is, and which way it comes from: 0 is from behind the camera, and 90 from the left.
    high: float = 34
    round_: float = 58
    power: float = 3.4
    colour: str = "#ffe9cc"
    sky: float = 0.32
    #: Colour of the air at the horizon and overhead, for what the camera sees.
    air: str = "#cfdde4"
    top: str = "#4f86b8"
    night: bool = False
    exposure: float = 0.0


DAY = Light(40, 48, 6.4, "#ffe9c8", 0.2, "#c4dcec", "#2868b8", exposure=0.1)
MORNING = Light(25, 50, 6.6, "#ffcf98", 0.19, "#fbd8a4", "#4c88c4", exposure=0.15)
GOLDEN = Light(21, 54, 7.0, "#ffbc78", 0.18, "#fdc680", "#6c94c0", exposure=0.1)
NIGHT = Light(40, 42, 3.4, "#b0c8f4", 0.05, "#34507c", "#070c20", True, 0.9)
SPACE = Light(30, 58, 6.0, "#fff6ea", 0.012, "#04050a", "#010104", True, 0.0)
DEEP = Light(44, 46, 5.6, "#fff0d4", 0.24, "#b8dcea", "#2474bc", exposure=0.12)


@dataclass
class Land:
    surface: str = "turf"
    colours: tuple[str, str] = ("#5c7034", "#7c7c44")
    grass: tuple[str, ...] | None = ("#4c6c28", "#64802f", "#7c8c3c", "#5c7430")
    tall: tuple[float, float] = (0.05, 0.14)
    roll: float = 1.0
    wet: bool = False


MEADOW = Land()
SAVANNAH = Land("turf", ("#a08c54", "#8c7440"), ("#b89c54", "#a88c48", "#c8ac64", "#8c7c40"), (0.08, 0.26))
FOREST = Land("litter", ("#4c3c28", "#5c4c30"), ("#2c4424", "#38502a", "#44602c"), (0.04, 0.12))
JUNGLE = Land("litter", ("#44402a", "#4c4c2c"), ("#2c5424", "#38642a", "#447430"), (0.04, 0.14))
STREET = Land("asphalt", ("#5c5c5c", "#6c6a66"), None, roll=0.0)
MOON = Land("regolith", ("#7c7a76", "#94908a"), None, roll=0.7)
WATERS = Land("vapour", ("#1c4c5c", "#2c6c78"), None, wet=True)


class Studio:
    def __init__(self, light: Light, land: Land, draft: bool, size: tuple[int, int] = SIZE, view: float = 23.4, seed: int = 1) -> None:
        for made in (read, picture):
            made.cache_clear()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.light, self.land, self.draft = light, land, draft
        self.shapes: dict[tuple[str, str], tuple] = {}
        NIGHT_NOW[0] = light.night
        self.dice = np.random.default_rng(seed)
        scene = self.scene
        scene.render.engine = "CYCLES"
        c = scene.cycles
        c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", 20 if draft else 32, True, 0.05
        c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
        c.max_bounces, c.transparent_max_bounces, c.transmission_bounces = 6, 12, 4
        c.caustics_reflective = c.caustics_refractive = False
        c.sample_clamp_indirect = 6
        scene.cycles_curves.shape = "RIBBONS"
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.render.resolution_percentage = 34 if draft else 84
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.view_settings.exposure = light.exposure
        self._sky()
        self._camera(size, view)
        self._ground()

    def _sky(self) -> None:
        light = self.light
        world = bpy.data.worlds.new("sky")
        world.use_nodes = True
        self.scene.world = world
        t = Nodes(world.node_tree)
        az = math.radians(-light.round_ - 90)
        real = t.add("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING", sun_disc=False, sun_elevation=math.radians(light.high), sun_rotation=math.radians(light.round_ + 180), altitude=100)
        lit = t.add("ShaderNodeBackground", {0: real.outputs[0], 1: light.sky}) if not light.night else t.add("ShaderNodeBackground", {0: rgb(light.air), 1: 1.1 if light is NIGHT else 0.06})
        up = t.add("ShaderNodeSeparateXYZ", {0: t.add("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]
        ramp = t.add("ShaderNodeValToRGB", {0: up})
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.0, 0.34
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgb(light.air), rgb(light.top)
        colour = ramp.outputs[0]
        if light.night:  # Stars.
            cells = t.add("ShaderNodeTexVoronoi", {"Scale": 130.0, "Randomness": 1.0})
            spark = t.maths("MULTIPLY", t.maths("LESS_THAN", cells.outputs["Distance"], 0.055), t.maths("POWER", t.add("ShaderNodeSeparateColor", {0: cells.outputs["Color"]}).outputs[0], 5.0))
            star = t.add("ShaderNodeCombineColor", {0: t.maths("MULTIPLY", spark, 7.0), 1: t.maths("MULTIPLY", spark, 7.4), 2: t.maths("MULTIPLY", spark, 8.0)})
            colour = t.mix(1.0, colour, star.outputs[0], "ADD")
        seen = t.add("ShaderNodeBackground", {0: colour, 1: 1.3 if not light.night else 0.9})
        both = t.add("ShaderNodeMixShader", {0: t.add("ShaderNodeLightPath").outputs["Is Camera Ray"], 1: lit, 2: seen})
        t.put(world.node_tree.nodes["World Output"].inputs[0], both)
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy, sun.angle, sun.color = light.power, math.radians(1.4 if not light.night else 3), rgb(light.colour)[:3]
        thing = bpy.data.objects.new("sun", sun)
        high = math.radians(light.high)
        way = Vector((math.cos(az) * math.cos(high), math.sin(az) * math.cos(high), math.sin(high)))
        thing.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
        self.scene.collection.objects.link(thing)

    def _camera(self, size: tuple[int, int], view: float) -> None:
        lens = bpy.data.cameras.new("camera")
        lens.sensor_fit = "VERTICAL"
        # `view` is what a wide cover sees, from top to bottom. A tall one sees the same, and more sky above it.
        extra = size[1] / WIDE if size == SIZE else 1
        lens.angle_y = 2 * math.atan(math.tan(math.radians(view / 2)) * extra)
        lens.shift_y = (size[1] - WIDE) / 2 / size[1] if size == SIZE else 0
        self.camera = bpy.data.objects.new("camera", lens)
        self.scene.collection.objects.link(self.camera)
        self.camera.location = (0, -8.2, 1.7)
        self.look((0, 0, 1.12), 7.75, 0.75)
        self.scene.camera = self.camera

    def look(self, at: tuple[float, float, float], focus: float, stop: float) -> None:
        aim = Vector(at) - self.camera.location
        self.camera.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        dof = self.camera.data.dof
        dof.use_dof, dof.focus_distance, dof.aperture_fstop = True, focus, stop

    def height(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """The lie of the land: flat where the cast stands, and rolling away behind them."""
        far = np.maximum(0, y - 1.0)
        p = np.stack([x, 0 * x, y], axis=1).astype(F)
        z = 0.02 * noise(p, 1.6, 3, 3) + self.land.roll * np.minimum(1, far / 9) * (1.5 * noise(p, 0.16, 5, 3) + 0.4) * 0.9
        return z - 0.0006 * far**2 * (1 - 0.4 * self.land.roll)

    def _ground(self) -> None:
        land, light = self.land, self.light
        steps = 260
        u = np.linspace(-1, 1, steps + 1)
        x, y = np.meshgrid(np.sign(u) * np.abs(u) ** 1.7 * 46, -7.5 + np.linspace(0, 1, steps + 1) ** 2 * 110, indexing="ij")
        x, y = x.ravel(), y.ravel()
        z = self.height(x, y)
        i, j = np.meshgrid(np.arange(steps), np.arange(steps), indexing="ij")
        a = (i * (steps + 1) + j).ravel()
        mesh = bpy.data.meshes.new("ground")
        mesh.from_pydata(np.stack([x, y, z], axis=1).tolist(), [], np.stack([a, a + steps + 1, a + steps + 2, a + 1], axis=1).tolist())
        mesh.shade_smooth()
        m = bpy.data.materials.new("ground")
        m.use_nodes = True
        t = Nodes(m.node_tree)
        skin = m.node_tree.nodes["Principled BSDF"]
        where = t.add("ShaderNodeTexCoord").outputs["Object"]
        patch = t.add("ShaderNodeTexNoise", {"Vector": where, "Scale": 0.5, "Detail": 6.0}).outputs[0]
        colour = t.mix(t.add("ShaderNodeMapRange", {0: patch, 1: 0.35, 2: 0.65}).outputs[0], rgb(land.colours[0]), rgb(land.colours[1]))
        if land.wet:  # Open water: small waves on bigger ones.
            colour = t.mix(1.0, colour, (0.7, 0.8, 0.85, 1), "MULTIPLY")
            skin.inputs["Roughness"].default_value, skin.inputs["IOR"].default_value = 0.06, 1.33
            swell = [t.maths("MULTIPLY", t.add("ShaderNodeTexNoise", {"Vector": where, "Scale": s, "Detail": 4.0, "Distortion": 0.6}).outputs[0], p) for s, p in ((0.9, 1.0), (3.4, 0.34), (11.0, 0.1))]
            t.put(skin.inputs["Normal"], t.add("ShaderNodeBump", {"Strength": 1.0, "Distance": 0.22, "Height": t.maths("ADD", t.maths("ADD", swell[0], swell[1]), swell[2])}))
        else:
            size = {"asphalt": 0.9, "regolith": 0.55}.get(land.surface, 0.8)
            look = t.add("ShaderNodeSeparateColor", {0: t.add("ShaderNodeTexImage", {0: t.add("ShaderNodeVectorMath", {0: where, 1: (size, size, 0)}, operation="MULTIPLY").outputs[0]}, image=picture(land.surface)).outputs[0]})
            tone = t.maths("MULTIPLY", look.outputs[0], 2.0)
            colour = t.mix(1.0, colour, t.add("ShaderNodeCombineColor", {0: tone, 1: tone, 2: tone}).outputs[0], "MULTIPLY")
            skin.inputs["Roughness"].default_value = 0.92
            t.put(skin.inputs["Normal"], t.add("ShaderNodeBump", {"Strength": 0.9, "Distance": 0.05, "Height": look.outputs[1]}))
        t.put(skin.inputs["Base Color"], colour)
        # Far away, the air takes over.
        haze = t.maths("SUBTRACT", 1.0, t.maths("EXPONENT", t.maths("MULTIPLY", t.maths("MAXIMUM", t.maths("SUBTRACT", t.add("ShaderNodeCameraData").outputs["View Distance"], 14.0), 0.0), -0.017)))
        if light is not SPACE:
            t.put(m.node_tree.nodes["Material Output"].inputs[0], t.add("ShaderNodeMixShader", {0: haze, 1: skin, 2: t.add("ShaderNodeEmission", {0: rgb(light.air), 1: 0.95 if not light.night else 0.5})}))
        mesh.materials.append(m)
        self.scene.collection.objects.link(bpy.data.objects.new("ground", mesh))

    def shape(self, name: str, pose: str, hero: bool) -> tuple:
        key = (name, pose)
        if key not in self.shapes:
            s = read(name, pose)
            mesh = mesh_of(f"{name}-{pose}", s)
            thick, most = ((90000, 150000) if hero else (36000, 40000))
            if self.draft:
                thick, most = thick * 0.4, most // 3
            self.shapes[key] = (mesh, coat_of(f"{name}-{pose}-hair", s, thick, most), mesh["low"], mesh["tall"])
        return self.shapes[key]

    def put(self, name: str, x: float, near: float, tall: float, yaw: float = 0, pose: str = "a", lift: float = 0, tilt: float = 0, hero: bool = False) -> None:
        """Stands a model on the set. `near` is how far it is towards the camera."""
        mesh, hair, low, height = self.shape(name, pose, hero)
        k = tall / height
        z = lift + float(self.height(np.array([x], F), np.array([-near], F))[0]) - (max(low, 0) * k if low > 0 or lift else 0)
        for thing_ in (mesh, hair):
            if thing_ is None:
                continue
            thing = bpy.data.objects.new(name, thing_)
            thing.scale = (k, k, k)
            thing.location = (x, -near, z)
            thing.rotation_euler = (0, math.radians(tilt), math.radians(yaw))
            self.scene.collection.objects.link(thing)

    def lawn(self, clear: list[tuple[float, float, float]], dense: float = 1.0) -> None:
        """Real blades of grass, tens of thousands of them, shorter round everybody's feet."""
        land = self.land
        if not land.grass:
            return
        g = self.dice
        count = int((60000 if not self.draft else 26000) * dense)
        y = -5.2 + 11 * g.random(count) ** 1.25
        x = g.uniform(-1, 1, count) * (1.5 + 0.34 * (y + 6.0))
        patch = noise(np.stack([x, 0 * x, y], axis=1).astype(F), 1.3, 9, 3)
        keep = g.random(count) < 0.72 + 1.2 * patch
        x, y, patch = x[keep], y[keep], patch[keep]
        n = len(x)
        room = np.ones(n)
        for cx, near, r in clear:
            room = np.minimum(room, 0.3 + 0.7 * np.clip((np.hypot(x - cx, y + near) - r * 0.35) / (r * 0.8), 0, 1))
        tall = g.uniform(*land.tall, n) * (1 + 0.8 * patch) * room
        turn_, face = g.uniform(0, 2 * math.pi, n), g.uniform(0, math.pi, n)
        lean = g.uniform(0.15, 0.8, n) * tall
        wide = g.uniform(0.0028, 0.0062, n)
        z = self.height(x, y)
        rows, joints = [], 5
        for q in range(joints):
            up = q / (joints - 1)
            w = wide * (1 - up**2.2)
            for s in (-1, 1):
                rows.append(np.stack([x + np.cos(turn_) * lean * up**1.8 + np.cos(face) * w * s, y + np.sin(turn_) * lean * up**1.8 + np.sin(face) * w * s, z - 0.006 + tall * (up - 0.24 * up**2.6 * lean / np.maximum(tall, 1e-4))], axis=1))
        v = np.stack(rows, axis=1).reshape(-1, 3)
        k = joints * 2
        faces = np.array([(q * 2, q * 2 + 1, q * 2 + 3, q * 2 + 2) for q in range(joints - 1)])
        f = (np.arange(n)[:, None, None] * k + faces[None]).reshape(-1, 4)
        hue = np.array([rgb(h)[:3] for h in land.grass])[g.integers(0, len(land.grass), n)] * g.uniform(0.7, 1.3, (n, 1))
        dead = g.random(n) < 0.07
        hue[dead] = np.array(rgb("#b09c60")[:3])
        up = np.repeat(np.linspace(0, 1, joints), 2)[None, :, None]
        paint = np.ones((n * k, 4), F)
        paint[:, :3] = (hue[:, None] * (0.45 + 0.75 * up)).reshape(-1, 3)
        mesh = bpy.data.meshes.new("lawn")
        mesh.from_pydata(v.tolist(), [], f.tolist())
        mesh.attributes.new("shade", "FLOAT_COLOR", "POINT").data.foreach_set("color", paint.ravel())
        mesh.shade_smooth()
        m = bpy.data.materials.new("blades")
        m.use_nodes = True
        t = Nodes(m.node_tree)
        skin = m.node_tree.nodes["Principled BSDF"]
        shade = attribute(t, "shade").outputs["Color"]
        t.put(skin.inputs["Base Color"], shade)
        skin.inputs["Roughness"].default_value = 0.42
        soak = t.add("ShaderNodeBsdfTranslucent", {"Color": t.mix(1.0, shade, (1.0, 1.0, 0.5, 1), "MULTIPLY")})
        t.put(m.node_tree.nodes["Material Output"].inputs[0], t.add("ShaderNodeMixShader", {0: 0.42, 1: skin, 2: soak}))
        mesh.materials.append(m)
        self.scene.collection.objects.link(bpy.data.objects.new("lawn", mesh))

    def sprinkle(self, name: str, count: int, tall: tuple[float, float], x: tuple[float, float], near: tuple[float, float], clear: list[tuple[float, float, float]]) -> None:
        g = self.dice
        placed = tries = 0
        while placed < count and tries < count * 12:
            tries += 1
            at = float(g.uniform(*x)), float(g.uniform(*near))
            if any(math.hypot(at[0] - cx, at[1] - cy) < r for cx, cy, r in clear):
                continue
            self.put(name, *at, float(g.uniform(*tall)), float(g.uniform(0, 360)))
            placed += 1

    def woods(self, names: tuple[str, ...], count: int, tall: tuple[float, float] = (2.4, 4.4)) -> None:
        """Trees along the hills, out of focus."""
        g = self.dice
        for i in range(count):
            y = 9 + 34 * g.random() ** 1.4
            self.put(names[i % len(names)], float(g.uniform(-1, 1) * (3 + y * 0.42)), -float(y), float(g.uniform(*tall)), float(g.uniform(0, 360)))

    def shoot(self, to: Path) -> None:
        self.scene.render.filepath = str(to)
        self.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)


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


# --- the covers ----------------------------------------------------------------------------------


@dataclass
class Cover:
    light: Light
    land: Land
    #: Name, across, towards the camera, height, turn, pose, lift, tilt.
    cast: list[tuple]
    props: list[tuple] = field(default_factory=list)
    #: Name, how many, and how tall.
    meadow: list[tuple] = field(default_factory=list)
    #: Trees on the hills behind.
    woods: tuple[str, ...] = ("tree-round", "tree-oak")


FLOWERS = [("daisy", 26, (0.14, 0.24)), ("poppy", 14, (0.16, 0.26))]
COVERS: dict[str, Cover] = {
    "sun": Cover(MORNING, MEADOW,
        [("sun-sleepy", 0.98, -2.6, 1.42, 0, "a", 0.86), ("rooster", -0.5, 0.9, 1.4, 34, "b"), ("chick", 0.5, 1.45, 0.52, -48)],
        [("barn", -0.35, -3.8, 1.7, 14), ("fence", 1.0, 0.1, 0.46, 8), ("fence", 1.72, 0.0, 0.46, 3), ("fence", -1.75, -0.6, 0.46, -4)], FLOWERS),
    "sea": Cover(DEEP, WATERS,
        [("whale", -0.1, 0.1, 1.5, 36, "b", 0.16), ("fish", 0.86, 1.3, 0.42, -56, "b", 0.22), ("fish", -0.95, 1.5, 0.38, 56, "b", 0.2)],
        [("lighthouse", -1.75, -6.5, 2.7, 0), ("sea-rock", -1.9, -6.2, 0.7, 20), ("cliff-white", 3.0, -13.0, 2.0, 0)], [], ()),
    "coco": Cover(DAY, JUNGLE,
        [("coco-rainbow", 0.0, 0.75, 1.24, 44, "a", 0.42), ("butterfly", 0.82, 1.15, 0.5, -24, "a", 1.18), ("frog-green", -0.85, 1.7, 0.46, 30)],
        [("log", 0.0, 0.72, 0.52, 4), ("tree-jungle", -2.4, -2.2, 3.6, 0), ("tree-jungle", 2.6, -2.8, 3.8, 90), ("monstera", 1.35, -0.1, 1.05, 20), ("monstera", -1.45, -0.3, 1.1, 70), ("fern", 0.75, -1.0, 0.8, 0), ("fern", -0.6, -1.2, 0.8, 40), ("tree-fern", 0.4, -4.2, 3.0, 0), ("tree-palm", -1.2, -5.0, 3.4, 0)],
        [("fern", 8, (0.18, 0.32))], ("tree-jungle", "tree-palm")),
    "bus": Cover(DAY, STREET,
        [("bus", -0.05, 0.35, 1.62, 40, "b"), ("bunny-traveller", 0.92, 1.5, 0.78, -22, "b")],
        [("house-yellow", -2.1, -4.0, 2.5, 0), ("house-pink", -0.85, -4.2, 2.6, 0), ("house-blue", 0.5, -4.1, 2.8, 0), ("house-green", 1.85, -4.0, 2.6, 0), ("lamppost", 1.35, -0.9, 1.7, 0), ("tree-round", -2.1, -2.0, 1.9, 0)],
        [], ()),
    "night": Cover(NIGHT, FOREST,
        [("moon", 0.62, -5.4, 1.7, 0, "b", 1.0), ("owl", -0.62, 0.4, 0.98, 18, "a", 0.4), ("fox", 0.42, 1.15, 0.56, -34, "b"), ("mouse", -0.3, 1.75, 0.24, 26, "b")],
        [("log", -0.62, 0.4, 0.62, 8), ("tree-pine", -1.7, -2.0, 3.2, 0), ("tree-pine", 1.9, -2.4, 3.4, 40), ("tree-pine", -0.75, -5.0, 3.0, 0), ("mushroom-glow", 1.02, 1.2, 0.26, 0), ("mushroom-glow", -1.12, 1.55, 0.22, 40)],
        [("fern", 10, (0.16, 0.34)), ("bluebell", 18, (0.18, 0.28))], ("tree-pine",)),
    "hare": Cover(DAY, MEADOW,
        [("tortoise-ready", 0.42, 1.25, 0.82, 34), ("hare-run", -0.55, 0.3, 1.28, 54, "a")],
        [("cottage", 0.9, -8.5, 1.7, -8), ("signpost", 1.25, -0.2, 0.95, -8)], FLOWERS, ("tree-round", "tree-oak", "tree-cypress")),
    "grapes": Cover(GOLDEN, MEADOW,
        [("fox-jump", -0.42, 0.75, 1.34, 26, "b", 0.06), ("grape-bunch", 0.6, 0.75, 0.8, 0, "a", 1.02)],
        [("pergola", 0.75, -0.1, 2.5, 0), ("villa", -1.4, -9.5, 2.3, 10), ("vine-row", 0.4, -3.2, 0.95, 0), ("vine-row", 2.3, -3.6, 0.95, 0), ("vine-row", -1.8, -4.0, 0.95, 0)],
        [("lavender", 22, (0.2, 0.34)), *FLOWERS], ("tree-cypress",)),
    "wolf": Cover(DAY, MEADOW,
        [("shepherd-shout", -0.42, 0.75, 1.46, 18, "a"), ("sheep", 0.66, 0.6, 0.86, -28, "b"), ("lamb", 0.34, 1.65, 0.46, -16)],
        [("sheep", 1.5, -2.6, 0.8, 40), ("sheep", -1.6, -3.4, 0.8, -60), ("mountain", -3.0, -26, 7.5, 0), ("mountain", 4.2, -30, 8.5, 60), ("fence", 1.5, -1.0, 0.48, 0)], FLOWERS, ("tree-pine",)),
    "lion": Cover(GOLDEN, SAVANNAH,
        [("lion-laugh", -0.2, 0.35, 1.52, 18, "a"), ("mouse-plead", 0.66, 1.6, 0.5, -26, "b")],
        [("tree-acacia", -2.2, -7.5, 3.4, 0), ("tree-acacia", 2.6, -11.0, 3.8, 90), ("rocks-red", 1.5, -0.8, 0.6, 0)],
        [("rock", 8, (0.06, 0.12))], ("tree-acacia",)),
    "wind": Cover(MORNING, MEADOW,
        [("wind", 0.66, -2.6, 1.12, -8, "a", 1.12), ("sun-awake", -0.78, -2.8, 1.2, 8, "a", 1.12), ("traveller", 0.0, 0.95, 1.3, 16, "a")],
        [("tree-bent", 1.75, -2.2, 1.9, 0), ("cottage", 1.3, -10, 1.6, -6)], FLOWERS),
    "dino": Cover(GOLDEN, Land("turf", ("#5c6434", "#746c44"), ("#4c6430", "#5c7434", "#74803c"), (0.05, 0.16)),
        [("trex", 0.24, -0.1, 1.78, 34, "b"), ("triceratops", -0.62, 1.15, 0.86, 30, "a"), ("dino-egg", 0.78, 1.8, 0.4, 0)],
        [("volcano", -2.4, -13.0, 4.6, 0, "b"), ("tree-fern", -1.9, -1.8, 2.9, 0), ("tree-palm", 2.1, -2.4, 3.3, 0), ("tree-fern", 1.5, -4.8, 3.0, 0), ("fern", 1.3, 0.6, 0.55, 0), ("fern", -1.35, 0.2, 0.5, 30)],
        [("fern", 14, (0.18, 0.36))], ("tree-fern", "tree-palm")),
    "fire": Cover(DAY, STREET,
        [("fire-engine", -0.05, 0.25, 1.36, 40, "b"), ("dalmatian", 0.86, 1.55, 0.62, -20, "b"), ("firefighter-hose", -0.92, 1.35, 0.98, 26, "a")],
        [("fire-station", 0.0, -4.2, 3.0, 0), ("tree-round", -2.6, -3.0, 2.4, 0), ("tree-round", 2.7, -3.2, 2.5, 0), ("cone", 1.4, 0.7, 0.28, 0)], [], ()),
    "space": Cover(SPACE, MOON,
        [("rocket", 0.42, -1.2, 2.1, 0, "a", 0.0, 0), ("astronaut-bounce", -0.55, 1.05, 1.16, 24, "b", 0.1), ("alien", 0.72, 1.65, 0.44, -10, "b")],
        [("earth", -0.95, -14.0, 2.4, 0, "a", 2.9), ("crater", -1.5, -1.4, 0.1, 0), ("rocks-moon", 1.7, -1.6, 0.5, 80)],
        [("rocks-moon", 16, (0.04, 0.12))], ()),
    "seed": Cover(DAY, MEADOW,
        [("sunflower", 0.3, -0.1, 1.86, -8, "b"), ("seed", -0.5, 1.35, 0.62, 10, "b"), ("bee", 0.92, 1.0, 0.36, -46, "a", 1.05), ("snail", 0.62, 1.75, 0.32, -44)],
        [("shed", -1.5, -4.4, 1.7, 14), ("fence-picket", -0.9, -1.4, 0.46, 0), ("fence-picket", -2.06, -1.43, 0.46, 0), ("fence-picket", 1.2, -1.4, 0.46, 0)], [("tulip", 24, (0.2, 0.3)), *FLOWERS]),
    "feel": Cover(DAY, MEADOW,
        [("elephant-happy", -0.08, -0.2, 1.62, 10, "b"), ("tiger-angry", 0.86, 1.15, 0.86, -20, "a"), ("penguin-sad", -0.86, 1.2, 0.8, 22, "b"), ("bunny-scared", 0.06, 1.75, 0.5, 0, "b")],
        [], FLOWERS),
}


def make(book: str, draft: bool) -> None:
    cover = COVERS[book]
    s = Studio(cover.light, cover.land, draft, seed=sum(map(ord, book)))
    for name, x, near, tall, yaw, *more in cover.props:
        s.put(name, x, near, tall, yaw, *more)
    for name, x, near, tall, yaw, *more in cover.cast:
        s.put(name, x, near, tall, yaw, *more, hero=True)
    clear = [(x, near, tall * 0.34) for _, x, near, tall, _, *more in cover.cast if len(more) < 2 or more[1] < 0.5]
    s.lawn(clear, {MEADOW.surface: 1.0}.get(cover.land.surface, 0.5))
    for name, count, tall in cover.meadow:
        s.sprinkle(name, count, tall, (-2.3, 2.3), (-3.0, 2.6), clear)
    if cover.woods:
        s.woods(cover.woods, 46 if not draft else 24)
    if cover.light is DAY or cover.light is MORNING or cover.light is DEEP:
        g = s.dice
        for x, y, z, tall in ((-9, 46, 10.5, 3.4), (7, 52, 12.5, 4.2), (1.5, 60, 17, 3.6), (-15, 58, 16, 4.4), (15, 60, 15, 3.8)):
            x, z, tall = x + float(g.uniform(-5, 5)), z + float(g.uniform(-2.5, 2.5)), tall * float(g.uniform(0.7, 1.25))
            s.put("cloud", x, -y, tall, float(g.choice([0, 180])) + float(g.uniform(-20, 20)), "a", z - float(s.height(np.array([x], F), np.array([y], F))[0]))
    shot = Path(tempfile.gettempdir()) / f"popalong-cover-{book}.png"
    s.shoot(shot)
    out = HERE / ".raw/photos" if draft else ROOT / "art/photos"
    out.mkdir(parents=True, exist_ok=True)
    develop(shot).save(out / f"cover-{book}.webp", quality=92, method=6)
    print(book, flush=True)


def make_icon(draft: bool) -> None:
    """The picture for phones and tabs: the rooster's sun, coming up out of a meadow."""
    from PIL import Image

    s = Studio(MORNING, MEADOW, draft, (640, 640), 15.5)
    s.look((0, 0, 0.98), 7.9, 0.8)
    s.put("sun-awake", 0, 0.0, 1.62, 0, "a", 0.16, hero=True)
    s.lawn([(0, 0.4, 0.4)])
    for name, x, near, tall in (("daisy", -0.72, 0.9, 0.3), ("poppy", 0.76, 0.95, 0.32), ("daisy", 0.5, 1.2, 0.24), ("poppy", -0.95, 0.6, 0.3), ("daisy", 0.98, 0.5, 0.28)):
        s.put(name, x, near, tall, x * 90)
    s.woods(("tree-round", "tree-oak"), 24)
    shot = Path(tempfile.gettempdir()) / "popalong-icon.png"
    s.shoot(shot)
    icon = develop(shot)
    if draft:
        return icon.save(HERE / ".raw/photos/icon.webp")
    for size in (512, 192, 180):
        icon.resize((size, size), Image.LANCZOS).save(ROOT / f"public/icon-{size}.png", optimize=True)
    print("icon", flush=True)


if __name__ == "__main__":
    quick = "--draft" in sys.argv
    asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--icon" in sys.argv:
        make_icon(quick)
    for each in asked or ([] if "--icon" in sys.argv else list(COVERS)):
        make(each, quick)
