"""Renders the app icon in Blender: python3 studio/covers.py --icon. Needs the models from studio/build.py first.

It can also photograph the models as covers, which is how the 3D edition's first covers were made. The app now uses paintings instead (see covers.mjs).

The same toys that are in the books are set up in a little studio in Blender and rendered with real light. Upright phones
have narrower books, so every cover is photographed twice: once wide, and once tall.
"""
from __future__ import annotations

import json
import math
import random
import struct
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from clay import Clay, clay, turn  # noqa: E402
from lettering import Letters  # noqa: E402

@dataclass(frozen=True)
class Frame:
    """The shape of a cover, and where the camera stands for it."""

    size: tuple[int, int]
    #: How much the camera sees, from top to bottom, in degrees.
    view: float
    #: What it looks at, in metres off the ground.
    aim: float
    #: Share of the width the title may use, and its largest size as a share of half the height.
    room: float
    largest: float


FRAMES = {
    "wide": Frame((840, 1000), 23.4, 1.24, 0.8, 0.44),
    "tall": Frame((700, 1180), 28.6, 1.4, 0.9, 0.4),
}
#: Lawns, from root to tip.
LAWNS = {"grass": ("#3c9040", ("#b4f86c", "#98ea58", "#c8fb86", "#84dc50")), "grass-night": ("#1f4a63", ("#5a9cb4", "#4688a2", "#74b6c6", "#3a7690")), "grass-tall": ("#a06c1c", ("#f6cc62", "#e4b244", "#fbdc88", "#d29a36"))}
TILTS = (-5, 4, -3, 6, -4, 2, 5, -4)


# --- reading models ------------------------------------------------------------------------------


@dataclass
class Shape:
    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    base: np.ndarray
    over: np.ndarray
    surf: np.ndarray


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
        return out.astype(np.float32) / 255 if a.get("normalized") else out

    primitive = doc["meshes"][0]["primitives"][0]
    at = primitive["attributes"]
    v, n, f = get(at["POSITION"]), get(at["NORMAL"]), get(primitive["indices"]).reshape(-1, 3).astype(np.int64)
    extras = doc["scenes"][0]["extras"]
    if "JOINTS_0" in at:
        joints, weights = get(at["JOINTS_0"]).astype(int), get(at["WEIGHTS_0"])
        nodes = doc["nodes"]
        order = doc["skins"][0]["joints"]
        parent = {c: i for i, node in enumerate(nodes) for c in node.get("children", [])}
        world: dict[int, np.ndarray] = {}
        rest: dict[int, np.ndarray] = {}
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
            rest[i] = home + (rest[up] if up in rest else 0)
            if node["name"] in extras["hidden"][pose] or up in gone:
                gone.add(i)
        skin = []
        for i in order:
            back = np.eye(4)
            back[:3, 3] = -rest[i]
            skin.append(world[i] @ back)
        blend = np.einsum("ij,ijkl->ikl", weights, np.stack(skin)[joints])
        v = np.einsum("ijk,ik->ij", blend[:, :3, :3], v) + blend[:, :3, 3]
        n = np.einsum("ijk,ik->ij", blend[:, :3, :3], n)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        hidden = [order.index(i) for i in gone]
        f = f[~np.isin(joints[f[:, 0], 0], hidden)]
    return Shape(v, n, f, get(at["_BASE"]), get(at["_OVER"]), get(at["_SURF"]))


def linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb(hexed: str) -> tuple[float, float, float, float]:
    h = hexed.lstrip("#")
    return (*(float(linear(np.array(int(h[i : i + 2], 16) / 255))) for i in (0, 2, 4)), 1.0)


# --- the studio ----------------------------------------------------------------------------------


def clay_material() -> bpy.types.Material:
    """The same paint as in the app, but lit properly: light soaks into the clay and comes out softer."""
    m = bpy.data.materials.new("clay")
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    skin = nodes["Principled BSDF"]
    attribute = {}
    for name in ("base", "over", "surf"):
        node = nodes.new("ShaderNodeAttribute")
        node.attribute_name = name
        attribute[name] = node
    past = nodes.new("ShaderNodeMath")
    past.operation = "GREATER_THAN"
    past.inputs[1].default_value = 0.5
    link(attribute["over"].outputs["Alpha"], past.inputs[0])
    paint = nodes.new("ShaderNodeMix")
    paint.data_type = "RGBA"
    link(past.outputs[0], paint.inputs["Factor"])
    link(attribute["base"].outputs["Color"], paint.inputs[6])
    link(attribute["over"].outputs["Color"], paint.inputs[7])
    link(paint.outputs[2], skin.inputs["Base Color"])
    surface = nodes.new("ShaderNodeSeparateColor")
    link(attribute["surf"].outputs["Color"], surface.inputs[0])
    link(surface.outputs[0], skin.inputs["Roughness"])
    link(surface.outputs[1], skin.inputs["Metallic"])
    link(paint.outputs[2], skin.inputs["Emission Color"])
    glow = nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY"
    glow.inputs[1].default_value = 1.1
    link(surface.outputs[2], glow.inputs[0])
    link(glow.outputs[0], skin.inputs["Emission Strength"])
    fuzz = nodes.new("ShaderNodeMath")
    fuzz.operation = "MULTIPLY"
    fuzz.inputs[1].default_value = 0.35
    link(attribute["surf"].outputs["Alpha"], fuzz.inputs[0])
    link(fuzz.outputs[0], skin.inputs["Sheen Weight"])
    skin.inputs["Subsurface Weight"].default_value = 0.12
    skin.inputs["Subsurface Radius"].default_value = (0.09, 0.05, 0.035)
    # Fingerprints and tiny dents.
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26
    noise.inputs["Detail"].default_value = 3
    where = nodes.new("ShaderNodeTexCoord")
    link(where.outputs["Object"], noise.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.012
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], skin.inputs["Normal"])
    return m


def flat_material(name: str, hexed: str, rough: float = 0.6, coat: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    skin = m.node_tree.nodes["Principled BSDF"]
    skin.inputs["Base Color"].default_value = rgb(hexed)
    skin.inputs["Roughness"].default_value = rough
    skin.inputs["Coat Weight"].default_value = coat
    skin.inputs["Subsurface Weight"].default_value = 0.08
    return m


class Studio:
    def __init__(self, sky: str, floor: str, night: bool, draft: bool, frame: Frame) -> None:
        self.frame = frame
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.paint = clay_material()
        self.shapes: dict[tuple[str, str], bpy.types.Mesh] = {}
        self.night = night
        scene = self.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 12 if draft else 24
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.03
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 5
        scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False
        scene.render.resolution_x, scene.render.resolution_y = frame.size
        scene.render.resolution_percentage = 36 if draft else 100
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.1
        scene.render.dither_intensity = 1.0
        self._world(sky)
        self._camera()
        self._lamps()
        self._floor(floor, sky)

    def _world(self, sky: str) -> None:
        world = bpy.data.worlds.new("sky")
        world.use_nodes = True
        nodes, link = world.node_tree.nodes, world.node_tree.links.new
        back = nodes["Background"]
        ramp = nodes.new("ShaderNodeValToRGB")
        r, g, b, _ = rgb(sky)
        ramp.color_ramp.elements[0].position = 0.44
        ramp.color_ramp.elements[1].position = 0.7
        ramp.color_ramp.elements[0].color = (*(c + (1 - c) * (0.06 if self.night else 0.14) for c in (r, g, b)), 1)
        ramp.color_ramp.elements[1].color = (r, g, b, 1)
        where, split = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ")
        shift = nodes.new("ShaderNodeMath")
        shift.operation = "MULTIPLY_ADD"
        shift.inputs[1].default_value = shift.inputs[2].default_value = 0.5
        link(where.outputs["Generated"], split.inputs[0])
        link(split.outputs[2], shift.inputs[0])
        link(shift.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], back.inputs[0])
        # What the camera sees may be brighter than what lights the toys.
        ray, power = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMix")
        power.inputs[2].default_value = 0.42 if self.night else 0.46
        power.inputs[3].default_value = 1.0 if self.night else 1.08
        link(ray.outputs["Is Camera Ray"], power.inputs[0])
        link(power.outputs[0], back.inputs[1])
        self.scene.world = world

    def _camera(self) -> None:
        lens = bpy.data.cameras.new("camera")
        lens.sensor_fit = "VERTICAL"
        lens.angle_y = math.radians(self.frame.view)
        self.camera = bpy.data.objects.new("camera", lens)
        self.scene.collection.objects.link(self.camera)
        self.camera.location = (0, -8.2, 2.55)
        aim = Vector((0, 0, self.frame.aim)) - self.camera.location
        self.camera.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        lens.dof.use_dof = True
        lens.dof.focus_distance = 7.9
        lens.dof.aperture_fstop = 0.9
        self.scene.camera = self.camera

    def _lamps(self) -> None:
        def lamp(name: str, at: tuple, power: float, size: float, colour: str) -> None:
            light = bpy.data.lights.new(name, "AREA")
            light.energy, light.size, light.color = power, size, rgb(colour)[:3]
            thing = bpy.data.objects.new(name, light)
            thing.location = at
            thing.rotation_euler = (Vector((0, 0, 0.9)) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
            self.scene.collection.objects.link(thing)

        k = 0.62 if self.night else 1
        lamp("key", (-4.4, -4.4, 6.2), 900 * k, 1.5, "#fff6e6" if not self.night else "#dfe6ff")
        lamp("fill", (5.2, -5.0, 2.6), 130 * k, 5, "#dfeaff")
        lamp("rim", (2.6, 4.6, 5.0), 760 * k, 2.2, "#ffffff" if not self.night else "#a8b8ff")

    def _floor(self, floor: str, sky: str) -> None:
        """Rolling ground that runs back to the sky."""
        steps = 90
        points, faces = [], []
        for i in range(steps + 1):
            for j in range(steps + 1):
                x, y = (i / steps - 0.5) * 26, -7 + (j / steps) * 26
                far = max(0, y - 1.2)
                z = 0.1 * math.sin(x * 0.9 + 1) * min(1, far) + 0.42 * math.sin(x * 0.55 + y * 0.3) * min(1, far * 0.4) - 0.015 * far * far
                points.append((x, y, z))
                if i < steps and j < steps:
                    a = i * (steps + 1) + j
                    faces.append((a, a + steps + 1, a + steps + 2, a + 1))
        mesh = bpy.data.meshes.new("floor")
        mesh.from_pydata(points, [], faces)
        mesh.shade_smooth()
        material = flat_material("floor", floor, 0.9)
        nodes, link = material.node_tree.nodes, material.node_tree.links.new
        skin = nodes["Principled BSDF"]
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 3.2
        noise.inputs["Detail"].default_value = 5
        blend = nodes.new("ShaderNodeMix")
        blend.data_type = "RGBA"
        r, g, b, _ = rgb(floor)
        blend.inputs[6].default_value = (r * 0.78, g * 0.82, b * 0.78, 1)
        blend.inputs[7].default_value = (min(1, r * 1.18), min(1, g * 1.15), min(1, b * 1.12), 1)
        link(noise.outputs[0], blend.inputs["Factor"])
        link(blend.outputs[2], skin.inputs["Base Color"])
        fine = nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 60
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.03
        link(fine.outputs[0], bump.inputs["Height"])
        link(bump.outputs[0], skin.inputs["Normal"])
        mesh.materials.append(material)
        self.scene.collection.objects.link(bpy.data.objects.new("floor", mesh))

    def shape(self, name: str, pose: str) -> tuple[bpy.types.Mesh, float, float]:
        """A model as a Blender mesh, with its lowest point and its height."""
        key = (name, pose)
        if key not in self.shapes:
            s = read(name, pose)
            mesh = bpy.data.meshes.new(f"{name}-{pose}")
            v = np.stack([s.v[:, 0], -s.v[:, 2], s.v[:, 1]], axis=1)
            mesh.from_pydata(v.tolist(), [], s.f.tolist())
            for label, data in (("base", s.base), ("over", s.over), ("surf", s.surf)):
                c = data.copy()
                if label != "surf":
                    c[:, :3] = linear(c[:, :3])
                layer = mesh.attributes.new(label, "FLOAT_COLOR", "POINT")
                layer.data.foreach_set("color", c.astype(np.float32).ravel())
            mesh.shade_smooth()
            mesh.normals_split_custom_set_from_vertices(np.stack([s.n[:, 0], -s.n[:, 2], s.n[:, 1]], axis=1).tolist())
            mesh.materials.append(self.paint)
            used = v[np.unique(s.f)]
            mesh["low"], mesh["tall"] = float(used[:, 2].min()), float(used[:, 2].max() - used[:, 2].min())
            self.shapes[key] = mesh
        mesh = self.shapes[key]
        return mesh, mesh["low"], mesh["tall"]

    def put(self, name: str, x: float, near: float, tall: float, yaw: float = 0, pose: str = "a", lift: float = 0, tilt: float = 0) -> None:
        """Stands a toy on the set. `near` is how far it is towards the camera."""
        mesh, low, height = self.shape(name, pose)
        thing = bpy.data.objects.new(name, mesh)
        k = tall / height
        thing.scale = (k, k, k)
        thing.location = (x, -near, lift - max(low, 0) * k if low > 0 or lift else 0)
        thing.rotation_euler = (0, math.radians(tilt), math.radians(yaw))
        self.scene.collection.objects.link(thing)

    def sprinkle(self, name: str, count: int, tall: tuple[float, float], x: tuple[float, float], near: tuple[float, float], dice: random.Random, clear: list[tuple[float, float, float]]) -> None:
        placed = tries = 0
        while placed < count and tries < count * 10:
            tries += 1
            at = dice.uniform(*x), dice.uniform(*near)
            if any(math.hypot(at[0] - cx, at[1] - cy) < r for cx, cy, r in clear):
                continue
            self.put(name, *at, dice.uniform(*tall), dice.uniform(0, 360))
            placed += 1

    def lawn(self, kind: str, clear: list[tuple[float, float, float]], dice: random.Random) -> None:
        """Thousands of blades of grass, thickest near the camera."""
        root, tips = LAWNS[kind]
        chance = np.random.default_rng(dice.randrange(10**6))
        count = 30000
        x, y = chance.uniform(-2.9, 2.9, count), chance.uniform(-3.4, 4.2, count)
        keep = np.ones(count, bool)
        for cx, near, r in clear:
            keep &= np.hypot(x - cx, y + near) > r * 0.45
        x, y = x[keep], y[keep]
        n = len(x)
        far = np.maximum(0, y - 1.2)
        z = 0.1 * np.sin(x * 0.9 + 1) * np.minimum(1, far) + 0.42 * np.sin(x * 0.55 + y * 0.3) * np.minimum(1, far * 0.4) - 0.015 * far * far
        tall = chance.uniform(0.07, 0.15, n) * (1 + 0.35 * np.sin(x * 2.3) * np.cos(y * 2.9))
        turn, face = chance.uniform(0, 2 * math.pi, n), chance.uniform(0, math.pi, n)
        lean = chance.uniform(0.2, 0.7, n) * tall
        wide = chance.uniform(0.006, 0.012, n)
        rows = []
        for up, w in ((0, 1), (0.55, 0.8), (1, 0)):
            for s in ((-1, 1) if w else (0,)):
                rows.append(np.stack([x + np.cos(turn) * lean * up * up + np.cos(face) * wide * w * s, y + np.sin(turn) * lean * up * up + np.sin(face) * wide * w * s, z - 0.01 + tall * up], axis=1))
        v = np.stack(rows, axis=1).reshape(-1, 3)
        first = np.arange(n)[:, None] * 5
        f = np.concatenate([first + np.array(t) for t in ((0, 1, 2), (1, 3, 2), (2, 3, 4))])
        dark, light = np.array(rgb(root)[:3]), np.array([rgb(t)[:3] for t in tips])[chance.integers(0, len(tips), n)]
        up = np.array([0, 0, 0.55, 0.55, 1])[None, :, None]
        paint = np.ones((n * 5, 4), np.float32)
        paint[:, :3] = (dark[None, None] * (1 - up) + light[:, None] * up).reshape(-1, 3)
        mesh = bpy.data.meshes.new("lawn")
        mesh.from_pydata(v.tolist(), [], f.tolist())
        still = {"base": paint, "over": np.zeros_like(paint), "surf": np.tile(np.array([0.7, 0, 0, 0.6], np.float32), (n * 5, 1))}
        for label, data in still.items():
            mesh.attributes.new(label, "FLOAT_COLOR", "POINT").data.foreach_set("color", data.ravel())
        # Lit as one soft carpet, not as thousands of little mirrors.
        lit = np.stack([np.cos(turn) * 0.35, np.sin(turn) * 0.35, np.ones(n)], axis=1)
        lit /= np.linalg.norm(lit, axis=1, keepdims=True)
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(np.repeat(lit, 5, axis=0).tolist())
        mesh.materials.append(self.paint)
        self.scene.collection.objects.link(bpy.data.objects.new("lawn", mesh))

    def title(self, lines: list[str], colours: list[str], edge: str, letters: "Alphabet") -> None:
        """Plump clay letters, hung in front of the camera so that they cast a shadow on the scene."""
        away = 6.6
        half_high = away * math.tan(math.radians(self.frame.view / 2))
        room = half_high * 2 * self.frame.size[0] / self.frame.size[1] * self.frame.room
        paints = {c: flat_material(f"letter{c}", c, 0.22, 0.5) for c in colours}
        rim = flat_material("rim", edge, 0.45, 0.2)
        y = half_high * (0.95 if self.frame.room < 0.85 else 0.93)
        count = 0
        for line in lines:
            natural = sum(letters.width(c) * 1.04 for c in line)
            size = min(half_high * self.frame.largest, room / natural)
            y -= size * 0.84
            x = -natural * size / 2
            for ch in line:
                wide = letters.width(ch) * size * 1.04
                if ch != " ":
                    tilt = math.radians(TILTS[count % len(TILTS)])
                    for part, back, material in (("rim", -0.11, rim), ("face", 0.0, paints[colours[count % len(colours)]])):
                        thing = bpy.data.objects.new(part, letters.mesh(ch, part))
                        thing.data = thing.data.copy()
                        thing.data.materials.append(material)
                        thing.parent = self.camera
                        middle = Matrix.Translation((x + wide / 2, y + size * 0.33, -away + back * size))
                        thing.matrix_local = middle @ Matrix.Rotation(tilt, 4, "Z") @ Matrix.Scale(size, 4) @ Matrix.Translation((-letters.width(ch) / 2, -0.33, 0))
                        self.scene.collection.objects.link(thing)
                    count += 1
                x += wide
            y -= size * 0.1

    def shoot(self, to: Path) -> None:
        self.scene.render.filepath = str(to)
        self.scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)


# --- the covers ----------------------------------------------------------------------------------


@dataclass
class Cover:
    lines: list[str]
    letters: list[str]
    edge: str
    sky: str
    floor: str
    #: Name, across, towards the camera, height, turn, pose, lift, tilt.
    cast: list[tuple]
    props: list[tuple] = field(default_factory=list)
    #: Name, how many, and how tall.
    meadow: list[tuple] = field(default_factory=list)
    night: bool = False


CREAM = "#fff6df"
FLOWERS = [("daisy", 14, (0.2, 0.32)), ("poppy", 8, (0.2, 0.3)), ("grass", 90, (0.1, 0.2))]

COVERS: dict[str, Cover] = {
    "sun": Cover(["Wake Up,", "Sun!"], ["#e2402f", "#ffa51f", "#3a9a5f", "#2f9fdc"], "#fffaf0", "#6cc4f4", "#7cc250",
        [("sun-sleepy", 0.66, -1.2, 1.3, 0, "a", 0.86), ("rooster", -0.52, 0.75, 1.42, 30, "b"), ("chick", 0.55, 1.35, 0.62, -14)],
        [("barn", 0.35, -2.2, 1.4, -14), ("tree-round", -1.35, -1.9, 1.9, 0), ("tree-round", 1.9, -2.4, 1.8, 0), ("fence", 1.05, 0.1, 0.42, 10), ("fence", 1.85, 0.0, 0.42, 4)], FLOWERS),
    "sea": Cover(["One, Two,", "Splash!"], ["#fff6df", "#ffd23f", "#ff7a59", "#fff6df"], "#1a7fa8", "#6fd2f0", "#3ab4de",
        [("whale", -0.12, 0.2, 1.55, 34, "b"), ("fish", 0.95, 1.2, 0.5, -52, "b", 0.24), ("fish", -1.0, 1.4, 0.46, 50, "a", 0.16), ("starfish", 0.42, 1.75, 0.5, -6)],
        [("wave", 1.5, -1.0, 0.95, 0), ("wave", -1.6, -1.2, 0.85, 0), ("wave", 0.4, -2.2, 0.8, 0), ("lighthouse", -1.45, -2.8, 1.7, 0), ("cloud", 1.3, -4.0, 0.6, 0, "a", 1.9), ("cloud", -0.6, -4.4, 0.5, 0, "a", 1.75)]),
    "coco": Cover(["What Colour", "Is Coco?"], ["#ffd23f", "#ff6f59", "#fff6df", "#7fe0ff"], "#2f7a3f", "#a4e49a", "#5dbb5a",
        [("coco-rainbow", -0.05, 0.6, 1.35, 42, "a"), ("butterfly", 0.98, 0.5, 0.62, -14, "a", 1.1), ("frog-green", -1.02, 1.2, 0.56, 28)],
        [("tree-jungle", -1.9, -1.4, 2.6, 0), ("tree-jungle", 2.0, -1.6, 2.6, 90), ("monstera", 1.25, 0.2, 0.8, 0), ("monstera", -1.5, 0.1, 0.8, 60), ("fern", 0.8, -0.8, 0.7, 0), ("fern", -0.7, -0.9, 0.7, 40), ("mushroom", 0.85, 1.5, 0.3, 0)],
        [("grass", 80, (0.12, 0.22)), ("tulip", 8, (0.22, 0.3))]),
    "bus": Cover(["Beep Beep,", "Big Red Bus!"], ["#fff6df", "#ffd23f", "#8fd8f2", "#fff6df"], "#b92f22", "#7cc8f4", "#8fcf66",
        [("bus", -0.05, 0.4, 1.6, 42, "b"), ("bunny-traveller", 0.95, 1.35, 0.78, -20, "b")],
        [("house-yellow", -1.25, -1.6, 1.5, 0), ("house-pink", -0.45, -1.9, 1.6, 0), ("house-blue", 0.4, -1.8, 1.75, 0), ("house-green", 1.2, -1.7, 1.6, 0), ("tree-round", 1.95, -1.2, 1.4, 0), ("tree-round", -2.0, -1.2, 1.4, 0), ("lamppost", 1.15, 0.1, 0.95, 0)],
        [("daisy", 14, (0.18, 0.28)), ("tulip", 12, (0.2, 0.28)), ("grass", 70, (0.1, 0.18))]),
    "night": Cover(["Sleepy", "Little Forest"], ["#ffe08a", "#fff6df", "#d4c4ff", "#ffe08a"], "#2c3a80", "#3c4a9c", "#3f7088",
        [("moon", 0.52, -1.4, 1.25, 0, "b", 0.84), ("owl", -0.62, 0.55, 1.15, 14, "b"), ("fox", 0.5, 0.75, 0.72, 20, "b"), ("mouse", -0.16, 1.1, 0.34, 24, "b")],
        [("tree-pine", -1.6, -1.4, 2.0, 0), ("tree-pine", 1.7, -1.3, 2.1, 0), ("tree-pine", -0.8, -2.6, 1.7, 0), ("tree-pine", 1.1, -2.8, 1.5, 0), ("mushroom-glow", 1.15, 1.1, 0.3, 0), ("mushroom-glow", -1.2, 1.4, 0.26, 40), ("star", -1.1, -2.0, 0.2, 0, "a", 1.95), ("star", 1.35, -2.0, 0.16, 0, "a", 2.0), ("star", -0.35, -2.4, 0.13, 0, "a", 1.85)],
        [("grass-night", 90, (0.12, 0.22)), ("bluebell", 16, (0.2, 0.3))], True),
    "hare": Cover(["The Tortoise", "and the Hare"], ["#ffd23f", "#ff7a59", "#fff6df", "#8fe0ff"], "#2c7348", "#8fdcf2", "#93d45f",
        [("tortoise-ready", 0.32, 1.1, 0.95, 32), ("hare-run", -0.6, 0.0, 1.35, 52, "a")],
        [("tree-round", -1.7, -1.3, 1.9, 0), ("tree-round", 1.7, -1.6, 1.9, 0), ("tree-cypress", 1.05, -2.6, 1.5, 0), ("cottage", 0.3, -2.8, 0.95, -8), ("signpost", 1.2, 0.2, 0.75, -8), ("cloud", -0.75, -4.4, 0.42, 0, "a", 1.42)], FLOWERS),
    "grapes": Cover(["The Fox", "and the Grapes"], ["#ffd23f", "#ff9a4d", "#fff6df", "#c4f08a"], "#5f3a8c", "#d6b8f4", "#93d45f",
        [("fox-jump", -0.42, 0.7, 1.45, 24, "b", 0.1), ("grape-bunch", 0.62, 0.5, 0.92, 0, "a", 1.06)],
        [("pergola", 0.75, -0.1, 2.2, 0), ("tree-cypress", -1.6, -1.8, 1.8, 0), ("villa", -0.9, -2.8, 1.2, 10), ("vine-row", 0.6, -1.7, 0.75, 0), ("vine-row", 1.9, -1.7, 0.75, 0)],
        [("lavender", 12, (0.3, 0.44)), *FLOWERS]),
    "wolf": Cover(["The Boy Who", "Cried Wolf"], ["#fff6df", "#ffd23f", "#ff8a5c", "#c4f08a"], "#235a86", "#8fd4f4", "#8fcf66",
        [("shepherd-shout", -0.35, 0.6, 1.5, 16, "b"), ("sheep", 0.75, 0.5, 0.95, -26, "b"), ("lamb", 0.35, 1.5, 0.52, -14)],
        [("mountain", -0.9, -5, 2.1, 0), ("mountain", 1.3, -5.4, 2.2, 0), ("tree-pine", -1.7, -1.6, 1.9, 0), ("tree-pine", 1.8, -1.6, 2.0, 0), ("fence", 1.3, -0.5, 0.42, 0), ("fence", 2.2, -0.5, 0.42, 0)], [("bluebell", 12, (0.2, 0.3)), *FLOWERS]),
    "lion": Cover(["The Lion", "and the Mouse"], ["#fff6df", "#ffd23f", "#ff5a4a", "#fff6df"], "#a8481c", "#ffb03c", "#efc25c",
        [("lion-laugh", -0.2, 0.3, 1.62, 16, "a"), ("mouse-plead", 0.72, 1.35, 0.72, -24, "b")],
        [("tree-acacia", -1.7, -1.6, 2.0, 0), ("tree-acacia", 1.6, -2.4, 1.8, 90), ("rocks-red", 1.35, -0.5, 0.6, 0), ("rocks-red", -1.4, 0.3, 0.45, 40)],
        [("grass-tall", 46, (0.24, 0.42)), ("rock", 8, (0.08, 0.14))]),
    "wind": Cover(["The North Wind", "and the Sun"], ["#ffd23f", "#fff6df", "#ff9a4d", "#fff6df"], "#2c5f96", "#8fd0f4", "#8cce62",
        [("wind", 0.66, -1.0, 0.92, -8, "a", 1.14), ("sun-awake", -0.72, -1.0, 1.05, 8, "b", 1.08), ("traveller", 0.02, 1.0, 1.15, 14, "a")],
        [("tree-round", -1.7, -1.6, 1.4, 0), ("tree-bent", 1.6, -1.4, 1.5, 0), ("cottage", 0.35, -2.9, 0.85, -6)], FLOWERS),
    "dino": Cover(["Stomp, Stomp,", "Dinosaurs!"], ["#ffd23f", "#ff8a5c", "#fff6df", "#c4f08a"], "#146058", "#84dccc", "#8cc760",
        [("trex", 0.28, 0.0, 1.72, 26, "b"), ("triceratops", -0.75, 1.0, 0.92, 24, "a"), ("dino-egg", 0.82, 1.6, 0.5, 0)],
        [("volcano", -0.95, -2.8, 1.7, 0, "b"), ("tree-fern", -1.75, -1.0, 2.1, 0), ("tree-palm", 1.75, -1.4, 2.2, 0), ("tree-fern", 1.2, -2.6, 2.0, 0), ("fern", 1.3, 0.6, 0.55, 0), ("fern", -1.4, 1.5, 0.45, 30)],
        [("grass", 80, (0.12, 0.22)), ("fern", 5, (0.2, 0.32))]),
    "fire": Cover(["How a Fire", "Engine Works"], ["#ffd23f", "#fff6df", "#ff8a5c", "#ffd23f"], "#a8281a", "#8fd4f6", "#e9c98e",
        [("fire-engine", -0.05, 0.3, 1.3, 42, "b"), ("dalmatian", 0.92, 1.35, 0.7, -16, "b"), ("firefighter-slide", -1.02, 1.1, 0.95, 22, "b")],
        [("fire-station", 0.0, -2.0, 1.9, 0), ("tree-round", -1.75, -1.6, 1.7, 0), ("tree-round", 1.95, -1.7, 1.7, 0), ("cone", 1.35, 0.7, 0.3, 0), ("cone", -1.5, 1.6, 0.28, 0)], []),
    "space": Cover(["Zoom to", "the Moon!"], ["#ffd23f", "#fff6df", "#ff8a5c", "#8fe0ff"], "#2c2370", "#4a3fa4", "#a9abbe",
        [("rocket", 0.15, -0.3, 1.8, 0, "b", 0.0, -8), ("astronaut-bounce", -0.78, 1.0, 1.05, 24, "b", 0.16), ("alien", 0.85, 1.35, 0.6, -8, "b")],
        [("planet-pink", -1.2, -3.5, 0.6, 0, "a", 1.75), ("planet-teal", 1.35, -3.5, 0.75, 0, "a", 1.5), ("crater", -1.3, -0.4, 0.09, 0), ("crater", 1.5, 0.2, 0.09, 0), ("rocks-moon", -1.6, -1.2, 0.5, 0), ("rocks-moon", 1.7, -1.4, 0.55, 80), ("star", -0.55, -2.4, 0.2, 0, "a", 2.05), ("star", 0.95, -2.4, 0.16, 0, "a", 2.1), ("star", -1.45, -2.6, 0.15, 0, "a", 2.3), ("star", 1.7, -2.4, 0.18, 0, "a", 2.4)],
        [("rocks-moon", 10, (0.06, 0.13))], True),
    "seed": Cover(["The Little", "Seed"], ["#ffd23f", "#c4f08a", "#fff6df", "#ff9a4d"], "#6f4220", "#9fdcf4", "#8fd05c",
        [("sunflower", 0.28, -0.2, 1.95, -6, "b"), ("seed", -0.52, 1.15, 0.78, 10, "b"), ("bee", 1.02, 0.7, 0.5, -44, "a", 0.95), ("snail", 0.68, 1.6, 0.42, -40)],
        [("tree-blossom", -1.65, -1.6, 1.7, 0), ("shed", 1.55, -2.2, 1.3, -10), ("fence-picket", -0.9, -0.9, 0.42, 0), ("fence-picket", -1.75, -0.9, 0.42, 0)], [("tulip", 14, (0.22, 0.32)), *FLOWERS]),
    "feel": Cover(["How Do", "You Feel?"], ["#ffd23f", "#fff6df", "#8fe0ff", "#c4f08a"], "#a83f66", "#ffb8c4", "#93d45f",
        [("elephant-happy", -0.1, -0.2, 1.62, 8, "b"), ("tiger-angry", 0.9, 0.95, 1.0, -16, "b"), ("penguin-sad", -0.92, 1.0, 0.92, 18, "b"), ("bunny-scared", 0.05, 1.65, 0.58, 0, "b")],
        [("rainbow", 0.0, -3.2, 2.0, 0, "a", 0.3), ("tree-round", -1.9, -1.6, 1.6, 0), ("tree-round", 1.9, -1.6, 1.6, 0)], FLOWERS),
}


class Alphabet:
    """Letters for the titles, each sculpted once."""

    def __init__(self) -> None:
        self.letters = Letters()
        self.width = self.letters.width
        self.made: dict[tuple[str, str], tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    def mesh(self, ch: str, part: str) -> bpy.types.Mesh:
        if (ch, part) not in self.made:
            lump = self.letters.lump(Clay(0.004, 130, 12000, 0.01), ch, clay("#ffffff"), part == "rim")
            v, f = lump.sculpt()
            self.made[ch, part] = (v, f, lump.slope(v))
        v, f, n = self.made[ch, part]
        mesh = bpy.data.meshes.new(f"{part}{ch}")
        mesh.from_pydata(v.tolist(), [], f.tolist())
        mesh.shade_smooth()
        mesh.normals_split_custom_set_from_vertices(n.tolist())
        return mesh


def make(book: str, draft: bool, letters: Alphabet, shape: str) -> None:
    from PIL import Image

    cover = COVERS[book]
    frame = FRAMES[shape]
    studio = Studio(cover.sky, cover.floor, cover.night, draft, frame)
    dice = random.Random(book)
    # The tall picture is narrower, so everybody huddles together.
    huddle = 0.8 if shape == "tall" else 1
    cast = [(name, x * huddle, *rest) for name, x, *rest in cover.cast]
    for spot in cover.props + cast:
        name, x, near, tall, yaw, *more = spot
        near = min(near, 1.1 + max(0, near - 1.1) * 0.35)  # Nobody's feet may be cut off.
        studio.put(name, x, near, tall, yaw, *more)
    clear = [(x, near, tall * 0.34) for _, x, near, tall, _, *more in cast if len(more) < 2 or more[1] < 0.5]
    for name, count, tall in cover.meadow:
        if name in LAWNS:
            studio.lawn(name, clear, dice)
            if name == "grass":
                continue
        if name in ("daisy", "poppy", "tulip", "bluebell", "lavender"):
            tall = (tall[0] * 1.35, tall[1] * 1.35)  # Over the top of the grass.
        studio.sprinkle(name, count, tall, (-2.1, 2.1), (-1.6, 2.9), dice, clear)
    studio.title(cover.lines, cover.letters, cover.edge, letters)
    shot = Path(tempfile.gettempdir()) / f"popalong-cover-{book}-{shape}.png"
    studio.shoot(shot)
    picture = Image.open(shot).convert("RGB")
    out = ROOT / "studio/.raw/covers"  # Not where the app looks, so that they cannot replace the painted ones by mistake.
    (out / "small").mkdir(parents=True, exist_ok=True)
    if shape == "tall":
        picture.save(out / f"cover-{book}-tall.webp", quality=88, method=6)
    else:
        picture.resize(frame.size, Image.LANCZOS).save(out / f"cover-{book}.webp", quality=88, method=6)
        picture.resize((588, 700), Image.LANCZOS).save(out / "small" / f"cover-{book}.webp", quality=86, method=6)
    print(book, shape, flush=True)


def book_shape(studio: Studio) -> None:
    """An open book for the sun to rise out of."""

    def slab(name: str, half: tuple, at: tuple, lean: float, colour: str, soft: float) -> None:
        bpy.ops.mesh.primitive_cube_add(size=2, location=at, rotation=(0, math.radians(lean), 0))
        thing = bpy.context.object
        thing.name, thing.scale = name, half
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        edge = thing.modifiers.new("soft", "BEVEL")
        edge.width, edge.segments = soft, 5
        thing.data.materials.append(flat_material(name, colour, 0.45, 0.3))
        bpy.ops.object.shade_smooth()

    for s in (-1, 1):
        slab(f"cover{s}", (1.02, 0.95, 0.05), (s * 0.99, 0, 0.17), s * -9, "#e2402f", 0.045)
        slab(f"pages{s}", (0.94, 0.87, 0.075), (s * 0.95, 0, 0.29), s * -9, "#fff8ea", 0.05)


def make_icon() -> None:
    """The picture for phones and tabs: the sun, popping out of a book."""
    from PIL import Image

    studio = Studio("#7fd2f8", "#7fd2f8", False, False, FRAMES["wide"])
    studio.scene.render.resolution_x = studio.scene.render.resolution_y = 512
    studio.camera.data.angle_y = math.radians(20.5)
    studio.camera.location = (0, -8.2, 2.6)
    studio.camera.rotation_euler = (Vector((0, 0, 0.86)) - studio.camera.location).to_track_quat("-Z", "Y").to_euler()
    book_shape(studio)
    studio.put("sun-awake", 0, 0.05, 1.62, 0, "a", 0.42)
    for name, x, near, tall in (("tulip", -0.95, 0.35, 0.46), ("daisy", 0.98, 0.4, 0.46), ("tulip", 1.28, 0.05, 0.4), ("daisy", -1.3, 0.1, 0.4), ("grass", -0.7, 0.5, 0.22), ("grass", 0.72, 0.52, 0.22)):
        studio.put(name, x, near, tall, 0, "a", 0.4)
    shot = Path(tempfile.gettempdir()) / "popalong-icon.png"
    studio.shoot(shot)
    picture = Image.open(shot).convert("RGB")
    for size in (512, 192, 180):
        picture.resize((size, size), Image.LANCZOS).save(ROOT / f"public/icon-{size}.png", optimize=True)
    print("icon", flush=True)


if __name__ == "__main__":
    if "--icon" in sys.argv:
        sys.exit(make_icon())
    asked = [a for a in sys.argv[1:] if not a.startswith("--")] or list(COVERS)
    alphabet = Alphabet()
    shapes = [a.split("=")[1] for a in sys.argv if a.startswith("--only=")] or list(FRAMES)
    for each in asked:
        for shape in shapes:
            make(each, "--draft" in sys.argv, alphabet, shape)
