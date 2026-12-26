"""One sheet for everything a machine is made of, painted point by point: colour, how rough and how metallic it is, and how high it stands out."""
import math
from concurrent.futures import ThreadPoolExecutor

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

from kit import link
from scan import Own, apart, bake, glow, grain, group, lit, material, of_place, of_slope, spread, step, write  # noqa: F401


def piece(name, look, v, f):
    """A part out of plain numbers."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], [tuple(int(i) for i in q) for q in f]); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-7); bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 4]); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); o = link(bpy.data.objects.new(name, me)); o['look'] = look; return o


def loft(name, look, rings, ends=True):
    """A skin over rings that all have as many corners."""
    k = len(rings[0]); v = [q for r in rings for q in r]; f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(rings) - 1) for j in range(k)]
    if ends: f += [tuple(range(k)), tuple((len(rings) - 1) * k + j for j in range(k))]
    return piece(name, look, v, f)


def turned(own, line, at, axis, n=36, closed=False):
    """Something round: `line` is (how far out, how far along) and goes round the axis."""
    m = Matrix.Translation(Vector(at)) @ Vector(axis).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4(); rings = [[own.b.verts.new(m @ Vector((r * math.cos(a), r * math.sin(a), h))) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] if r > 1e-5 else [own.b.verts.new(m @ Vector((0, 0, h)))] for r, h in line]
    for a, b in zip(rings, rings[1:] + ([rings[0]] if closed else [])):
        if len(a) == 1 and len(b) == 1: continue
        for j in range(n):
            q = [a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]]; q = [v for i, v in enumerate(q) if v not in q[:i]]
            if len(q) > 2: own.b.faces.new(q)
    return own


def neat(own, **k): bmesh.ops.recalc_face_normals(own.b, faces=own.b.faces); return own.done(**k)


def painted(parts, size, out, brush, reach=.6, share=.2):
    """Lays all parts out on one sheet and paints them. `brush(names, who, place, slope, shade)` gives colour, roughness, metal and height for many points at once. Gives them back one by one."""
    out.mkdir(parents=True, exist_ok=True); names = [o.name for o in parts]
    for k, o in enumerate(parts):
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.data.materials.clear(); a = o.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), k, np.int32)); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.70)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = 'all'; m = bpy.data.materials.new('machine'); m.use_nodes = True; o.data.materials.append(m); [setattr(f, 'material_index', 0) for f in o.data.polygons]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0006, area_weight=share); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=.0010, margin_method='ADD', shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    who = Image.new('I', (size, size), -1); pen = ImageDraw.Draw(who); uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * size - .5; which = np.empty(len(o.data.polygons), np.int32); o.data.attributes['part'].data.foreach_get('value', which)
    for f, k in zip(o.data.polygons, which): pen.polygon([tuple(uv[i]) for i in f.loop_indices], fill=int(k))
    who = np.array(who); known = who >= 0; place = bake(o, None, size, 'EMIT', glow(of_place)); slope = bake(o, None, size, 'EMIT', glow(of_slope)); lit(o); s = bpy.context.scene; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = reach; shade = bake(o, None, size, 'AO', samples=24)[..., 0]
    near = known & np.roll(known, 1, 1); long_ = np.linalg.norm(place - np.roll(place, 1, 1), axis=-1); pixel = float(np.median(long_[near & (np.abs(place).sum(-1) > 1e-6)])); print('used', round(float(known.mean()), 2), 'a pixel is', round(pixel * 1000, 2), 'mm')
    all_ = [q[known] for q in (who, place, slope, shade)]; lots = np.array_split(np.arange(len(all_[0])), max(1, len(all_[0]) // 150000))
    with ThreadPoolExecutor(4) as hands: c, r, z, h = (np.concatenate(q) for q in zip(*hands.map(lambda i: brush(names, *(q[i] for q in all_)), lots)))
    colour, rough, metal, high = np.zeros((size, size, 3), np.float32), np.zeros((size, size), np.float32), np.zeros((size, size), np.float32), np.zeros((size, size), np.float32); colour[known], rough[known], metal[known], high[known] = c, r, z, h
    # How steep it is from one point of the sheet to the next. Where a piece ends, or the next point is far away, it is flat.
    def rise(ax): fore, back = np.roll(high, -1, ax), np.roll(high, 1, ax); ok = (np.roll(who, -1, ax) == who) & (np.roll(who, 1, ax) == who) & (np.linalg.norm(np.roll(place, -1, ax) - np.roll(place, 1, ax), axis=-1) < pixel * 4); return np.where(ok, (fore - back) / (2 * pixel), 0)
    bump = np.stack([-rise(1), -rise(0), np.ones_like(high)], -1); bump = bump / np.linalg.norm(bump, axis=-1, keepdims=True) * .5 + .5; orm = np.stack([.35 + .65 * shade, rough, metal], -1)
    for name, a, srgb in (('colour', colour, True), ('orm', orm, False), ('normal', bump, False)): a = spread(np.clip(a, 0, 1).astype(np.float32), known.copy()); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) if srgb else a; Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(out / f'{name}.png')
    material(m, out); return apart(o, names, .70)


def mixed(a, b, k): return a * (1 - k[:, None]) + np.asarray(b, np.float32) * k[:, None]
