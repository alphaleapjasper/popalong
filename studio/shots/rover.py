"""The buggy that three crews drove on the Moon, built after the real one: a frame of aluminium tubes, wheels woven out of wire, two seats of webbing,
orange fenders, and a dish like an umbrella. Its wheels are the LRV Wheel by gfjarvis3. python3 studio/shots/rover.py <out.glb>
In metres, on the ground, driving towards -y in Blender, which is towards the reader in the app."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link, mesh_of  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'rover'; WORK.mkdir(parents=True, exist_ok=True)
#: Half the distance between the wheels, sideways and lengthways, their radius, and how high the floor is.
SIDE, LONG, RADIUS, FLOOR = .92, 1.145, .410, .54
rng = np.random.default_rng(6)


def bevelled(m, at, size, r=.006, turn=None, parts=2):
    """A box with rounded edges."""
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1, matrix=Matrix.Diagonal((*size, 1))); bmesh.ops.bevel(b, geom=b.edges[:], offset=min(r, min(size) * .45), segments=parts, affect='EDGES', profile=.6); q = Matrix.Translation(at) @ (turn or Matrix.Identity(4)); b.transform(q); me = bpy.data.meshes.new('t'); b.to_mesh(me); b.free(); m.from_mesh(me); bpy.data.meshes.remove(me)


def tube(m, path, r, sides=12):
    p = [Vector(q) for q in path]; rings = []; side = None
    for i, q in enumerate(p):
        way = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized(); up = way.cross(side); k = r[i] if hasattr(r, '__len__') else r; rings.append([m.verts.new(q + (side * math.cos(a) + up * math.sin(a)) * k) for a in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
    for a, b in zip(rings, rings[1:]):
        for i in range(sides): m.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    m.faces.new(rings[0][::-1]); m.faces.new(rings[-1])


def bent(points, r=.06, n=6):
    """Tubes are bent, not folded."""
    p = [Vector(q) for q in points]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]): k = min((a - b).length * .45, (c - b).length * .45, r); s, e = b + (a - b).normalized() * k, b + (c - b).normalized() * k; out += [s * float((1 - t) ** 2) + b * float(2 * t * (1 - t)) + e * float(t * t) for t in np.linspace(0, 1, n)]
    return [*out, p[-1]]


def paint(name, colour, rough, metal=0.0, picture=None, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; k = t.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (*colour, 1); k['Roughness'].default_value = rough; k['Metallic'].default_value = metal
    if picture: i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / picture)); t.links.new(i.outputs[0], k['Base Color']); alpha and t.links.new(i.outputs[1], k['Alpha'])
    return m


def soft(shape, size, seed): r = np.random.default_rng(seed); a = r.standard_normal((max(2, shape[0] // size), max(2, shape[1] // size))).astype(np.float32); return np.asarray(Image.fromarray(a).resize((shape[1], shape[0]), Image.BICUBIC))


def dirt(shape, much=.5): d = soft(shape, 90, 1) * .5 + soft(shape, 22, 2) * .35 + soft(shape, 5, 3) * .2; return np.clip(d * .5 + much, 0, 1)[..., None]


def pictures():
    save = lambda n, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / n); dust = np.array([.40, .39, .37]); n = 512; y, x = np.mgrid[0:n, 0:n]
    # Webbing: broad straps, woven over and under each other, with gaps through which one sees.
    k = 64; u, v = x % k, y % k; a, b = (np.abs(u - k / 2) < k * .40), (np.abs(v - k / 2) < k * .40); over = ((x // k + y // k) % 2 == 0); shade = np.where(over, np.where(a, np.cos((v - k / 2) / k * 2.6), .72), np.where(b, np.cos((u - k / 2) / k * 2.6), .72)); rib = 1 + .10 * np.sin(np.where(over & a, u, v) * 2 * math.pi / 5); c = np.array([.70, .685, .62]) * (shade * rib * .8 + .12)[..., None]; c = c * (1 - dirt((n, n), .22) * .5) + dust * dirt((n, n), .22) * .5; save('web.png', np.dstack([c, (a | b).astype(float)]))
    # Gold foil over boxes, crumpled. And white quilting on the rest.
    h = soft((n, n), 40, 7) + soft((n, n), 16, 8) * .5 + soft((n, n), 7, 9) * .25; gx, gy = np.gradient(h, axis=1) * 9, np.gradient(h, axis=0) * 9; q = np.stack([-gx, gy, np.ones_like(gx)], -1); q /= np.linalg.norm(q, axis=2, keepdims=True); save('foil-normal.png', q * .5 + .5)
    # The console: dials, switches, and letters that nobody can read from far away.
    w, z = 512, 384; i = Image.new('RGB', (w * 2, z * 2), (52, 54, 56)); d = ImageDraw.Draw(i); f = lambda s: ImageFont.truetype(str(next(Path('/usr/share/fonts').rglob('DejaVuSans-Bold.ttf'))), s)
    for cx, cy, r, t in ((190, 190, 118, 'SPEED'), (460, 170, 96, 'HEADING'), (700, 150, 74, 'BEARING'), (880, 150, 74, 'RANGE')):
        d.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], (150, 150, 148)); d.ellipse([cx - r, cy - r, cx + r, cy + r], (14, 15, 17)); d.text((cx, cy + r + 34), t, (225, 224, 215), f(26), anchor='mm')
        for a_ in np.linspace(.75, 2.25, 11) * math.pi: d.line([cx + math.cos(a_) * r * .92, cy + math.sin(a_) * r * .92, cx + math.cos(a_) * r * .72, cy + math.sin(a_) * r * .72], (235, 234, 226), 5)
        a_ = rng.uniform(.9, 2.0) * math.pi; d.line([cx, cy, cx + math.cos(a_) * r * .8, cy + math.sin(a_) * r * .8], (232, 92, 40), 8); d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], (200, 200, 196))
    for r_ in range(3):
        for c_ in range(9): cx, cy = 90 + c_ * 105, 440 + r_ * 110; d.rounded_rectangle([cx - 30, cy - 34, cx + 30, cy + 34], 8, (30, 31, 33)); d.ellipse([cx - 13, cy - 13 + (12 if (r_ + c_) % 3 else -12), cx + 13, cy + 13 + (12 if (r_ + c_) % 3 else -12)], (208, 207, 200)); d.text((cx, cy - 46), ('LF', 'RF', 'LR', 'RR', 'BUS A', 'BUS B', 'PWR', 'NAV', 'AUX')[c_], (225, 224, 215), f(17), anchor='mm')
    a = np.asarray(i.resize((w, z), Image.LANCZOS), np.float32) / 255; save('console.png', a * (1 - dirt((z, w), .10) * .35) + dust * dirt((z, w), .10) * .35)
    # The plate at the back, with its own number, and a decal of our own.
    i = Image.new('RGB', (1024, 256), (226, 224, 216)); d = ImageDraw.Draw(i); d.rounded_rectangle([14, 14, 1010, 242], 30, outline=(40, 60, 130), width=10); d.text((512, 130), 'MOON 04', (40, 60, 130), f(150), anchor='mm'); a = np.asarray(i.resize((512, 128), Image.LANCZOS), np.float32) / 255; save('plate.png', a * (1 - dirt((128, 512), .3) * .6) + dust * dirt((128, 512), .3) * .6)
    c = np.array([.80, .24, .05]) * np.ones((n, n, 1)); g = np.clip((y / n)[..., None] * .7 + dirt((n, n), .05) * .6 - .25, 0, .92); save('fender.png', c * (1 - g) + dust * g); c = np.array([.60, .60, .59]) * np.ones((n, n, 1)); g = dirt((n, n), .18) * .6; save('alu.png', c * (1 - g) + dust * .9 * g)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); pictures(); tubes, black, web, orange, gold, white, dial, deck, cord = paint('tubes', (.62, .62, .61), .42, .75), paint('black', (.02, .02, .022), .55), paint('web', (1, 1, 1), .85, 0, 'web.png', True), paint('fender', (1, 1, 1), .62, 0, 'fender.png'), paint('foil', (.86, .56, .17), .26, 1), paint('white', (.62, .61, .58), .7), paint('console', (1, 1, 1), .5, 0, 'console.png'), paint('deck', (1, 1, 1), .55, .35, 'alu.png'), paint('cord', (.55, .54, .50), .8)
    t = gold.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / 'foil-normal.png')); i.image.colorspace_settings.name = 'Non-Color'; k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(i.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    t = white.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images['foil-normal.png']; k = t.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = .35; t.links.new(i.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    body, arms, things = [], {}, []
    def add(name, m, mat, group=body, uv=1.0, angle=35):
        bmesh.ops.recalc_face_normals(m, faces=m.faces); l = m.loops.layers.uv.verify()
        for q in m.faces:  # Pictures lie on it as if they had been projected from the side it faces.
            a = max(range(3), key=lambda j: abs(q.normal[j])); u, v = [(1, 2), (0, 2), (0, 1)][a]
            for z in q.loops: z[l].uv = (z.vert.co[u] * uv, z.vert.co[v] * uv)
        o = mesh_of(name, m, mat); o.data.shade_smooth(); q = o.modifiers.new('e', 'EDGE_SPLIT'); q.split_angle = math.radians(angle); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=q.name); group.append(o); return o
    # The frame, with floor panels between its tubes.
    m = bmesh.new(); w, f = .46, FLOOR
    for s in (1, -1): tube(m, bent([(s * w, -1.40, f + .02), (s * w, -.55, f), (s * w, .62, f), (s * w, 1.36, f + .02)], .05), .030); tube(m, bent([(s * .60, -.46, f), (s * .60, .52, f)]), .022); tube(m, bent([(s * .60, -.46, f), (s * w, -.62, f)]), .022); tube(m, bent([(s * .60, .52, f), (s * w, .68, f)]), .022)
    for y in (-1.40, -.98, -.55, .62, .98, 1.36): tube(m, [(-w, y, f + (.02 if abs(y) > 1.3 else 0)), (w, y, f + (.02 if abs(y) > 1.3 else 0))], .026)
    for x in (-.20, .20): tube(m, [(x, -.55, f - .01), (x, .62, f - .01)], .018)
    add('frame', m, tubes); m = bmesh.new()
    for x0, x1, y0, y1 in ((-.58, -.03, -.53, .60), (.03, .58, -.53, .60)):
        n = 7
        for j in range(n): y = y0 + (j + .5) * (y1 - y0) / n; bevelled(m, ((x0 + x1) / 2, y, f + .024), (x1 - x0, (y1 - y0) / n - .010, .012), .003)
    bevelled(m, (0, -1.18, f + .038), (.80, .40, .016), .004); bevelled(m, (0, 1.17, f + .038), (.80, .36, .016), .004); add('deck', m, deck, uv=1.6)
    # Boxes in front and behind: batteries under quilted covers, tools, and bags for stones.
    m = bmesh.new(); bevelled(m, (-.21, -1.17, f + .155), (.34, .33, .22), .03, parts=3); bevelled(m, (.22, -1.17, f + .135), (.30, .33, .18), .03, parts=3); bevelled(m, (.25, 1.20, f + .20), (.32, .30, .30), .03, parts=3); add('boxes', m, white, uv=1.5); m = bmesh.new()
    # Straps hold them down.
    for x, y, w_, d_, h_ in ((-.21, -1.17, .34, .33, .265), (.22, -1.17, .30, .33, .225), (.25, 1.20, .32, .30, .35)):
        for k_ in (-.09, .09): bevelled(m, (x + k_, y, f + h_ + .002), (.026, d_ + .012, .004), .001); [bevelled(m, (x + k_, y + s_ * (d_ / 2 + .004), f + h_ / 2 + .02), (.026, .004, h_ - .03), .001) for s_ in (1, -1)]
    add('straps', m, orange, uv=.2)
    m = bmesh.new(); bevelled(m, (-.18, 1.20, f + .24), (.42, .32, .38), .022, parts=2); bevelled(m, (0, -.68, f - .075), (.70, .22, .12), .02); add('foil', m, gold, uv=2.4)
    m = bmesh.new(); bevelled(m, (0, 1.392, f + .10), (.40, .010, .10), .003); o = add('plate', m, paint('plate', (1, 1, 1), .5, 0, 'plate.png')); l = o.data.uv_layers[0].data
    for p in o.data.polygons:
        for li in p.loop_indices: c = o.data.vertices[o.data.loops[li].vertex_index].co; l[li].uv = (.5 - c.x / .40, .5 + (c.z - f - .10) / .10)
    # Two chairs.
    m, g = bmesh.new(), bmesh.new()
    for x in (-.30, .30):
        for s in (1, -1): a = x + s * .225; tube(m, bent([(a, -.22, f + .33), (a, .17, f + .30), (a, .33, f + .78)], .08), .014); tube(m, [(a, -.18, f + .02), (a, -.20, f + .33)], .012); tube(m, [(a, .16, f + .02), (a, .17, f + .30)], .012)
        for y, z in ((-.22, f + .33), (.33, f + .78)): tube(m, [(x - .225, y, z), (x + .225, y, z)], .014)
        l = g.loops.layers.uv.verify(); path = [(-.21, .335), (-.02, .305), (.14, .305), (.20, .36), (.32, .765)]
        for (y0, z0), (y1, z1) in zip(path, path[1:]): q = [g.verts.new((x + sx * .215, y, f + z)) for sx, y, z in ((-1, y0, z0), (1, y0, z0), (1, y1, z1), (-1, y1, z1))]; g.faces.new(q)
    add('chairs', m, tubes); o = add('webbing', g, web, uv=4.2)
    # Between them a post with the console, and the handle that steers, drives and brakes.
    m = bmesh.new(); tube(m, bent([(0, -.30, f), (0, -.34, f + .42), (0, -.42, f + .55)], .05), .026); bevelled(m, (0, -.10, f + .33), (.12, .40, .035), .01); add('post', m, tubes)
    m = bmesh.new(); tilt = Matrix.Rotation(math.radians(-38), 4, 'X'); bevelled(m, (0, -.50, f + .64), (.40, .10, .30), .014, tilt); add('case', m, deck, uv=2.0); m = bmesh.new(); q = [Vector(c) for c in ((-.185, .0515, -.135), (.185, .0515, -.135), (.185, .0515, .135), (-.185, .0515, .135))]; v = [m.verts.new(Vector((0, -.50, f + .64)) + tilt.to_3x3() @ c) for c in q]; fc = m.faces.new(v[::-1]); o = add('console', m, dial); l = o.data.uv_layers[0].data; inv = tilt.to_3x3().inverted()
    for li in range(len(l)): c = inv @ (o.data.vertices[o.data.loops[li].vertex_index].co - Vector((0, -.50, f + .64))); l[li].uv = (.5 - c.x / .37, .5 + c.z / .27)
    m = bmesh.new(); tube(m, [(0, .02, f + .35), (0, .0, f + .46)], .014); tube(m, [(-.055, -.002, f + .465), (.055, -.002, f + .465)], .017); add('handle', m, black)
    # The camera in front, the thin aerial, and the great dish: a gold net on ribs.
    m = bmesh.new(); tube(m, [(-.36, -1.32, f + .03), (-.36, -1.32, f + .62)], .012); bevelled(m, (-.36, -1.33, f + .70), (.12, .26, .13), .014, parts=2); add('camera', m, white); m = bmesh.new(); tube(m, [(-.36, -1.455, f + .70), (-.36, -1.54, f + .70)], .036, 20); tube(m, [(.40, .95, f), (.42, 1.0, f + 1.15)], [.007, .003], 6); add('lens', m, black)
    c, aim = Vector((.34, -1.30, f + 1.12)), Vector((-.25, -.35, .80)).normalized(); s = aim.orthogonal().normalized(); u = aim.cross(s); m = bmesh.new(); tube(m, bent([(.34, -1.32, f + .03), (.34, -1.32, f + .95), tuple(c - aim * .05)], .06), .016); tube(m, [c - aim * .06, c + aim * .30], .011); add('mast', m, tubes); m, ribs = bmesh.new(), bmesh.new(); R = .47; rows = []
    for j in range(8):
        r = R * j / 7; rows.append([m.verts.new(c + aim * (r * r * .62) + (s * math.cos(a) + u * math.sin(a)) * (r * (1 - .035 * (1 - abs(math.cos(a * 6))) * (j / 7)))) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    for a, b in zip(rows, rows[1:]):
        for i in range(48): m.faces.new((a[i], a[(i + 1) % 48], b[(i + 1) % 48], b[i]))
    for a in np.linspace(0, 2 * math.pi, 12, endpoint=False): tube(ribs, [c + aim * (r * r * .62 - .004) + (s * math.cos(a) + u * math.sin(a)) * r for r in np.linspace(.02, R, 8)], .0045, 5)
    add('dish', m, paint('net', (.80, .60, .28), .42, .85), uv=3); add('ribs', ribs, tubes)
    # Every wheel hangs on two arms with a spring, and has a fender that keeps the dust down.
    wheel = bring('m-wheel'); [o.data.transform(o.matrix_world) or setattr(o, 'matrix_world', Matrix.Identity(4)) for o in wheel]; v = np.concatenate([np.array([q.co[:] for q in o.data.vertices]) for o in wheel]); lo, hi = v.min(0), v.max(0); size = hi - lo; thin = int(size.argmin()); print('wheel', size.round(3), 'axis', thin); k = 2 * RADIUS / sorted(size)[1]; mid = Vector((lo + hi) / 2); face = Matrix.Rotation(math.pi / 2, 4, {1: 'Z', 2: 'Y'}.get(thin, 'X')) if thin else Matrix.Identity(4); wheels = []
    for sx, sy, name in ((1, -1, 'FL'), (-1, -1, 'FR'), (1, 1, 'BL'), (-1, 1, 'BR')):
        hub = Vector((sx * SIDE, sy * LONG, RADIUS)); own = []
        for o in wheel: q = link(o.copy()); q.data = o.data.copy(); q.data.transform(Matrix.Scale(k, 4) @ face @ Matrix.Translation(-mid)); own.append(q)
        bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in own]; bpy.context.view_layer.objects.active = own[0]; bpy.ops.object.join(); q = own[0]; q.name = f'wheel{name}'; q.location = hub; q.rotation_euler = (0, 0, 0); wheels.append(q); z = q.modifiers.new('d', 'DECIMATE'); z.ratio = .10; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier=z.name)
        if len(wheels) > 1: q.data = wheels[0].data; q.scale.x = sx  # They all share one shape.
        own = []; m = bmesh.new()
        for dy, dz in ((-.10, .05), (.10, .05), (0, -.07)): tube(m, [(sx * .47, hub.y + dy * 1.6, f - .03 + dz), (sx * (SIDE - .16), hub.y + dy * .5, RADIUS + dz * .8)], .015)
        tube(m, [(sx * .48, hub.y + .03, f + .10), (sx * (SIDE - .20), hub.y + .03, RADIUS - .02)], .021); add('arm', m, tubes, own); m = bmesh.new(); tube(m, [(sx * (SIDE - .19), hub.y, RADIUS), (sx * (SIDE - .06), hub.y, RADIUS)], .085, 24); add('motor', m, gold, own, uv=5); m = bmesh.new(); rows = []
        for a in np.linspace(math.radians(18), math.radians(162), 22): r = RADIUS + .062; rows.append([m.verts.new((sx * SIDE + x, hub.y + math.cos(a) * (r + d), RADIUS + math.sin(a) * (r + d))) for x, d in ((-.135, -.045), (-.128, -.012), (-.10, .006), (.10, .006), (.128, -.012), (.135, -.045))])
        for a, b in zip(rows, rows[1:]):
            for i in range(5): m.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        z = add('fender', m, orange, own, uv=1.1); q = z.modifiers.new('s', 'SOLIDIFY'); q.thickness = .004; bpy.context.view_layer.objects.active = z; bpy.ops.object.modifier_apply(modifier=q.name); arms[name] = own
    for o in wheel: bpy.data.objects.remove(o)
    def join(group, name): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in group]; bpy.context.view_layer.objects.active = group[0]; bpy.ops.object.join(); group[0].name = name; return group[0]
    body = join(body, 'body')
    for name, own in arms.items(): o = join(own, f'arm{name}')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_yup=True, export_tangents=False); print('written', OUT.stat().st_size // 1024, 'KB', {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})


main()
