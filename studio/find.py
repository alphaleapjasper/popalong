"""Takes a real model apart, once, into a small file the studio can build from: python3 studio/find.py bus-regent <model.glb>

What it finds goes to studio/found/<name>.npz: for every part its name, material, points, normals and faces, in metres, facing
the reader (x to its left, y up, z ahead). Give the person who made it their credit in THIRD-PARTY.md."""
from __future__ import annotations

import sys
from pathlib import Path

import bpy
import numpy as np

#: Triangles kept for a part, for each metre across it, and the fewest for any part.
DETAIL = {"bus-regent": (170, 8)}

#: The material of its bodywork.
FLAT = {"bus-regent": "aiStandardSurface4"}

#: Lettering to add: the words, how tall, where (as Blender sees it), and which way it faces, in degrees.
WORDS = {
    "bus-regent": [
        ("15", 0.3, (-0.325, 3.835, 3.0), 180), ("MARKET", 0.125, (0.135, 3.835, 3.14), 180), ("SQUARE", 0.125, (0.135, 3.835, 2.965), 180),
        ("OLD TOWN", 0.085, (0, 3.862, 2.745), 180), ("POPALONG", 0.17, (1.138, -3.08, 2.96), 90), ("POPALONG", 0.17, (-1.138, -3.08, 2.96), -90),
        ("15  MARKET SQUARE", 0.085, (0, -3.985, 3.04), 0), ("POP 1950", 0.11, (0.02, 4.128, 0.515), 180), ("POP 1950", 0.085, (-0.5, -3.985, 0.58), 0),
    ]
}


def letter(name: str) -> None:
    font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf").exists() else None
    for words, tall, at, way in WORDS.get(name, []):
        text = bpy.data.curves.new("words", "FONT")
        text.body, text.size, text.align_x, text.resolution_u, text.extrude = words, tall * 1.35, "CENTER", 2, 0.0015
        if font:
            text.font = font
        o = bpy.data.objects.new("words", text)
        o.location, o.rotation_euler = at, (np.radians(90), 0, np.radians(way))
        o.scale.x = 0.8
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        mesh = bpy.data.objects.new("words", bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())))
        mesh.matrix_world = o.matrix_world
        mesh.data.materials.clear()
        mesh.data.materials.append(bpy.data.materials.get("words") or bpy.data.materials.new("words"))
        bpy.context.scene.collection.objects.link(mesh)
        bpy.data.objects.remove(o)


def main() -> None:
    name, source = sys.argv[1:3]
    per_metre, fewest = DETAIL.get(name, (900, 16))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=source)
    letter(name)
    bpy.context.view_layer.update()
    parts, total = {}, 0
    objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for k, o in enumerate(objects):
        mesh = o.data
        mesh.transform(o.matrix_world)
        o.matrix_world.identity()
        weld = o.modifiers.new("weld", "WELD")
        weld.merge_threshold = 0.0004
        size = np.array([v.co for v in mesh.vertices])
        across = float(np.linalg.norm(size.max(0) - size.min(0)))
        wanted = max(fewest, across * per_metre)
        sheet = across > 2 and FLAT.get(name, "nothing") in o.material_slots[0].material.name
        if sheet:
            # Sheet metal: only what is truly flat is put together, or every reflection would show a dent.
            flat = o.modifiers.new("flat", "DECIMATE")
            flat.decimate_type, flat.angle_limit = "DISSOLVE", np.radians(4.5)
            even = o.modifiers.new("even", "WEIGHTED_NORMAL")
            even.keep_sharp = True
        elif len(mesh.polygons) > wanted:
            thin = o.modifiers.new("thin", "DECIMATE")
            thin.ratio = wanted / len(mesh.polygons)
        mesh.set_sharp_from_angle(angle=np.radians(32))
        done = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        done.calc_loop_triangles()
        if not sheet:
            done.set_sharp_from_angle(angle=np.radians(38))
        loops = np.array([t.loops for t in done.loop_triangles], dtype=np.int64)
        if not len(loops):
            continue
        at = np.array([v.co for v in done.vertices], dtype=np.float32)[np.array([l.vertex_index for l in done.loops])]
        n = np.array([c.vector for c in done.corner_normals], dtype=np.float32)
        # Corners that share a point and a normal become one.
        key = np.round(np.hstack([at * 4000, n * 60])).astype(np.int64)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        v, n, f = at[first], n[first], back.reshape(-1)[loops]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        way = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], dtype=np.float32)
        parts[f"{k}v"], parts[f"{k}n"], parts[f"{k}f"] = v @ way.T, np.round(n @ way.T, 2), f.astype(np.uint16 if len(v) < 65536 else np.uint32)
        parts[f"{k}name"] = np.array([o.name, o.material_slots[0].material.name])
        total += len(f)
    out = Path(__file__).parent / "found" / f"{name}.npz"
    np.savez_compressed(out, **parts)
    print(f"{len(objects)} parts, {total} triangles, {out.stat().st_size // 1024} KB")


main()
