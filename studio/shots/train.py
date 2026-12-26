"""The express that crosses the viaduct: an A4 pacific with its tender after the model by timblewee, and coaches of our own.
python3 studio/shots/train.py <out.glb>
In metres, on the rails, nose towards -y. We only ever see it from below, and only its right side, so that is all there is left of it. Its driving
wheels turn, the coupling rod goes round with them, and the connecting rod goes to and fro. Every coach is the same one."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link, start  # noqa: E402

OUT = Path(sys.argv[1])
#: How high its own rails are, and where its driving wheels are along it.
RAIL, DRIVE = .49, (-6.06, -3.84, -1.615)
#: Whoever looks at it stands about 38 metres away and 8 metres lower than the rails.
EYES = [Vector((-37, y, -7.6)) for y in (0, -26, 26, -52, 52, -80, 80)]
#: Parts of the machinery on its right side that move: which numbers they have in the model.
MOVES = {'coupling': (116,), 'connecting': (112,), 'crank': (124, 126), 'eccentric': (301, 302), 'crosshead': (294,)}
LOOKS = {'green': ((.0085, .046, .024), .13, 0), 'black': ((.012, .012, .013), .30, 0), 'soot': ((.022, .020, .019), .72, 0), 'iron': ((.050, .046, .043), .55, .6), 'steel': ((.46, .45, .43), .30, 1.0), 'brass': ((.62, .40, .15), .24, 1.0), 'red': ((.34, .016, .012), .32, 0), 'line': ((.62, .22, .03), .45, 0), 'white': ((.68, .66, .60), .4, 0), 'coal': ((.018, .018, .020), .55, 0), 'dark': ((.010, .012, .014), .05, 0), 'crimson': ((.17, .008, .012), .15, 0), 'cream': ((.60, .47, .28), .18, 0), 'roof': ((.105, .105, .110), .68, 0), 'glass': ((.030, .038, .042), .03, 0), 'curtain': ((.55, .40, .22), .9, 0), 'lamp': ((1.0, .72, .38), .5, 0), 'wood': ((.20, .085, .032), .4, 0)}
KIND = {'Black_Paint.001': 'red', 'Button_Silver': 'steel', 'Silver_Gold': 'brass', 'Roof_Black': 'soot', 'Black_Paint': 'black', 'Copper': 'brass', 'Wheels': 'iron', 'Body': 'green', 'Gold': 'line', 'Red.001': 'red', 'Emergency_White': 'white', 'Black_Plastic': 'black', 'Body.001': 'green', 'material': 'red', 'material_0': 'white', 'Glass': 'dark', 'Orange': 'line', 'Black_Plastic.001': 'coal', 'Roof_Grey': 'iron', 'Dark_Blue': 'black'}
#: How many triangles each of them may have in the end.
MOST = {'green': 15000, 'black': 9000, 'soot': 7000, 'iron': 6500, 'steel': 7000, 'brass': 3500, 'red': 1500, 'line': 5000, 'white': 1500, 'coal': 2600, 'dark': 300}
MATS = {}


def mat(name):
    if name not in MATS:
        c, r, k = LOOKS[name]; m = MATS[name] = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (*c, 1); p['Roughness'].default_value = r; p['Metallic'].default_value = k
        if name == 'lamp': p['Emission Color'].default_value = (1, .60, .26, 1); p['Emission Strength'].default_value = 1
        a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Color'; q = m.node_tree.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; q.inputs[6].default_value = (*c, 1); m.node_tree.links.new(a.outputs[0], q.inputs[7]); m.node_tree.links.new(q.outputs[2], p['Base Color'])
    return MATS[name]


def arrays(o): n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def join(objects, name): bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in objects]; bpy.context.view_layer.objects.active = objects[0]; bpy.ops.object.join() if len(objects) > 1 else None; o = bpy.context.view_layer.objects.active; o.name = name; return o


def seen(objects, blockers):
    """Throws away every face that nobody can see from down there, and turns the others towards us."""
    trees = []; vs, fs, base = [], [], 0
    for o in blockers: v = arrays(o); vs.append(v); fs += [tuple(base + i for i in p.vertices) for p in o.data.polygons]; base += len(v)
    tree = BVHTree.FromPolygons(np.concatenate(vs).tolist(), fs, epsilon=0); cast = tree.ray_cast; total = kept = 0
    for o in objects:
        b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); drop, turn = [], []
        for f in b.faces:
            c, n = f.calc_center_median(), f.normal; ok = False
            for p in ([c, *(c.lerp(q.co, k) for q in f.verts for k in (.5, .93))] if f.calc_area() > .0015 else [c]):
                for e in EYES:
                    d = (e - p).normalized(); s = n.dot(d)
                    if abs(s) < .02: continue
                    if cast(p + d * .006, d, 30)[0] is None: ok = True; break
                if ok: break
            if not ok: drop.append(f)
            elif s < 0: turn.append(f)
        total += len(b.faces); keep = set(b.faces) - set(drop); kept += len(keep); bmesh.ops.reverse_faces(b, faces=turn); bmesh.ops.delete(b, geom=drop, context='FACES'); b.to_mesh(o.data); b.free()
    print('seen', kept, 'of', total); return tree


def finish(o, most, ground=True):
    """Fewer triangles, soft corners, and the dirt and shade in every corner written into it."""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0008); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(o.data); n = len(b.faces); b.free(); bpy.context.view_layer.objects.active = o
    if n > most: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = most / n; bpy.ops.object.modifier_apply(modifier=m.name)
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.62); w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; bpy.ops.object.modifier_apply(modifier=w.name); return o


def shade(objects, tree, low=.0):
    """How much of the sky every corner sees, and soot: written down as a colour."""
    r = np.random.default_rng(2); way = r.standard_normal((20, 3)); way /= np.linalg.norm(way, axis=1, keepdims=True)
    for o in objects:
        v = arrays(o); n = np.empty(len(v) * 3, np.float32); o.data.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); m = o.matrix_world; w = np.array(m)[:3, :3]; P, N = v @ w.T + np.array(m.translation), n @ w.T; out = np.empty(len(v))
        for i, (p, q) in enumerate(zip(P, N)):
            d = q * 1.02 + way; d /= np.linalg.norm(d, axis=1, keepdims=True); p = Vector(p + q * .012); free = sum(tree.ray_cast(p, Vector(k), 1.1)[0] is None for k in d); out[i] = free / 20
        z = P[:, 2]; patch = np.sin(P[:, 1] * 3.1 + 1) * np.sin(P[:, 1] * 1.3 + z * 4) * .5 + .5; dirt = np.clip((1.5 - z) / 1.5, 0, 1) * .42 + .10 * patch + np.clip(z - 3.35, 0, 1) * .25; k = (.16 + .84 * out ** 1.25) * (1 - dirt * .7); c = np.stack([k, k * .985, k * .96, np.ones(len(k))], 1).astype(np.float32); a = o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', c.ravel()); o.data.color_attributes.active_color = a


def nodes(name, at): e = link(bpy.data.objects.new(name, None)); e.location = at; return e


def letters(words, size, at, lean=0.0):
    """Our own name and number, in raised brass. They are read from the right side of the engine."""
    c = bpy.data.curves.new('words', 'FONT'); c.body, c.size, c.extrude, c.align_x, c.align_y, c.resolution_u = words, size, .012, 'CENTER', 'CENTER', 3; c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'); t = link(bpy.data.objects.new('t', c)); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    me.transform(Matrix.Translation(at) @ Matrix(((0, math.sin(lean), -math.cos(lean), 0), (-1, 0, 0, 0), (0, math.cos(lean), math.sin(lean), 0), (0, 0, 0, 1)))); me.materials.clear(); me.materials.append(mat('line')); return link(bpy.data.objects.new('words', me))


def engine():
    parts = bring('a-train'); wheels, moves, rest = {}, {k: [] for k in MOVES}, []; number = lambda o: int(o.name.split('_')[1].split('.')[0]); which = {n: k for k, v in MOVES.items() for n in v}
    for o in list(parts):
        o.data.transform(Matrix.Translation((0, 0, -RAIL)) @ o.matrix_world); o.matrix_world = Matrix.Identity(4); kind = KIND.get(o.material_slots[0].material.name.split('.0')[0] if o.material_slots[0].material.name not in KIND else o.material_slots[0].material.name)
        v = arrays(o); lo, hi = v.min(0), v.max(0); wide, long, high = hi - lo; mid = (lo + hi) / 2
        if kind is None or number(o) in (184, 281): bpy.data.objects.remove(o); continue
        o.data.materials.clear(); o.data.materials.append(mat(kind)); [setattr(f, 'material_index', 0) for f in o.data.polygons]; n = number(o)
        if n in which: moves[which[n]].append(o)
        elif abs(long - high) < .09 and long > .7 and wide > 1.2 and lo[2] < .12 and abs(mid[2] - long / 2) < .12: wheels.setdefault(round(float(mid[1]), 1), []).append(o)
        elif hi[0] > .85 and lo[0] > .80 and hi[2] < 2.0 and mid[1] < 0: bpy.data.objects.remove(o)  # Machinery on the side that we never see.
        else: rest.append(o)
    plate = next(o for o in rest if o.name.startswith('Object_185')); v = arrays(plate); v = v[v[:, 0] < 0]; print('plate', v.round(3).tolist()); lean = math.atan2(*(np.ptp(v[:, k]) for k in (0, 2))) if len(v) else 0; mid = v.mean(0); rest += [letters('SUNNY  HILL', .150, Vector(mid) + Vector((-.008, 0, 0)), min(lean, .5)), letters('25', .30, Vector((-1.343, 1.36, 2.62 - RAIL)))]; print('wheels at', {k: len(v) for k, v in sorted(wheels.items())}, {k: len(v) for k, v in moves.items()}); tree = seen(rest, rest); kinds = {}
    for o in rest: kinds.setdefault(o.data.materials[0].name, []).append(o)
    body = [finish(join(v, f'engine-{k}'), MOST[k]) for k, v in kinds.items()]; root = nodes('engine', (0, 0, 0)); done = []
    for o in body: o.parent = root
    merged = []
    for y, own in sorted(wheels.items()):
        v = np.concatenate([arrays(o) for o in own]); mid = (v.min(0) + v.max(0)) / 2; big = v[:, 2].max() > 1.5; e = nodes(f"{'driver' if big else 'wheel'}{len(done)}", (0, mid[1], mid[2])); done.append(e); sorts = {}
        for o in own: sorts.setdefault('red' if o.data.materials[0].name == 'red' else 'steel', []).append(o)
        for k, q in sorts.items():
            o = join(q, f'{e.name}-{k}'); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().x > -.30], context='FACES'); b.to_mesh(o.data); b.free(); o.data.materials.clear(); o.data.materials.append(mat(k if big or k == 'steel' else 'iron')); finish(o, (2600 if k == 'red' else 1300) if big else (900 if k == 'red' else 700)); o.data.transform(Matrix.Translation((0, -mid[1], -mid[2]))); o.parent = e; merged.append(o)
    for k, own in moves.items():
        o = join(own, f'{k}-shape'); v = arrays(o); mid = (v.min(0) + v.max(0)) / 2; e = nodes(k, (0, 0, 0)); finish(o, 1100); o.parent = e; merged.append(o); done.append(e); print(k, v.min(0).round(3).tolist(), v.max(0).round(3).tolist())
    bpy.context.view_layer.update(); shade(body + merged, tree); return [root, *done, *body, *merged]


def coach():
    """Eighteen metres of an express coach: crimson below, cream round the windows, lamps and curtains behind them."""
    long, wide, floor, eaves, top = 17.6, 1.40, 1.12, 3.02, 3.72; m = {k: bmesh.new() for k in ('crimson', 'cream', 'roof', 'glass', 'black', 'iron', 'steel', 'curtain', 'lamp', 'wood', 'brass')}; h = long / 2
    def block(k, x0, x1, y0, y1, z0, z1): bmesh.ops.create_cube(m[k], size=1, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)))
    def out(z): return -wide + .075 * (max(0, 1.75 - z) / .7) ** 2 + .05 * (max(0, z - 2.3) / .8) ** 2  # Its side is a little round.
    bays = [(-h + .95 + i * 1.76, 1.18) for i in range(9)] + []; doors = (-h + .42, h - .42); low, high = 1.86, 2.70; holes = [(c - w / 2 + .29, c + w / 2 + .29) for c, w in bays]
    def skin(y0, y1, z0, z1):
        zs = np.linspace(z0, z1, max(2, int((z1 - z0) / .16) + 1))
        for a, b in zip(zs, zs[1:]): k = 'cream' if 1.74 < (a + b) / 2 < 2.80 else 'crimson'; f = m[k].faces.new([m[k].verts.new((out(z), y, z)) for y, z in ((y1, a), (y0, a), (y0, b), (y1, b))])
    zs = (floor, 1.74, low, high, 2.80, eaves); ys = [-h] + [q for p in holes for q in p] + [h]
    for a, b in zip(zs, zs[1:]):
        for i, (y0, y1) in enumerate(zip(ys, ys[1:])):
            if a == low and i % 2: continue
            skin(y0, y1, a, b)
    for i, (y0, y1) in enumerate(holes):  # Frames, glass, a small window above that slides, and what is behind it.
        x = out(2.3); block('glass', x + .045, x + .050, y0, y1, low, high)
        for q in ((y0, y0 + .03, low, high), (y1 - .03, y1, low, high), (y0, y1, low, low + .03), (y0, y1, high - .03, high), (y0, y1, 2.48, 2.50)): block('brass', x + .010, x + .045, *q)
        for y, s in ((y0 + .04, 1), (y1 - .04, -1)):
            for j in range(4): block('curtain', x + .07 + .02 * (j % 2), x + .085 + .02 * (j % 2), y + s * j * .055, y + s * (j + 1) * .055, low, high)
        block('lamp', x + .16, x + .24, (y0 + y1) / 2 - .045, (y0 + y1) / 2 + .045, low + .10, low + .24); block('brass', x + .18, x + .22, (y0 + y1) / 2 - .012, (y0 + y1) / 2 + .012, low, low + .10); block('wood', x + .3, x + 1.0, y0 - .1, y0 + .02, floor, 2.42)
    block('wood', -.25, -.22, -h + .1, h - .1, floor, eaves); block('curtain', -wide + .1, 0, -h + .1, h - .1, 2.98, 3.0)
    for y in doors:
        for q in (-.33, .33): block('black', out(2) - .004, out(2) + .01, y + q - .006, y + q + .006, floor + .02, 2.86)
        block('steel', out(1.7) - .05, out(1.7) - .02, y + .24, y + .27, 1.45, 2.05); block('brass', out(1.6) - .05, out(1.6), y + .16, y + .26, 1.60, 1.63)
    for z in (1.735, 2.805): block('line' if 'line' in m else 'brass', out(z) - .006, out(z) + .01, -h, h, z - .012, z + .012)
    n = 12; ring = [(-math.cos(a) * (wide + .02) if a < math.pi / 2 else 0, eaves + math.sin(a) ** .85 * (top - eaves)) for a in np.linspace(0, math.pi / 2, n)]; ring = [(-wide - .035, eaves - .03), (-wide - .035, eaves + .03), *ring[1:]]
    for (xa, za), (xb, zb) in zip(ring, ring[1:]): m['roof'].faces.new([m['roof'].verts.new(p) for p in ((xa, h, za), (xa, -h, za), (xb, -h, zb), (xb, h, zb))])
    for s in (-1, 1):  # Its ends, and the bellows between two coaches.
        line = [(out(z), z) for z in np.linspace(floor, eaves, 8)] + ring[2:]; b = m['black']; mid = [b.verts.new((0, s * h, z)) for _, z in line]; edge = [b.verts.new((x, s * h, z)) for x, z in line]; [b.faces.new((edge[i], edge[i + 1], mid[i + 1], mid[i])) for i in range(len(line) - 1)]
        for j in range(5): block('black', -.52, .1, s * (h + .05 + j * .10) - .035, s * (h + .05 + j * .10) + .035, floor - .05, 3.15 - .02 * (j % 2))
        block('black', -1.2, 0, s * h - .06 * s, s * (h + .02), .92, floor); bmesh.ops.create_cone(m['steel'], cap_ends=True, segments=14, radius1=.21, radius2=.21, depth=.05, matrix=Matrix.Translation((-.86, s * (h + .42), 1.02)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); block('steel', -.92, -.80, s * h, s * (h + .42), .96, 1.08)
    for i in range(7): y = -h + 1.6 + i * 2.4; block('roof', -.42, -.18, y - .16, y + .16, top - .12, top + .10)
    block('black', -1.30, 0, -h + .1, h - .1, .95, floor); block('black', -1.10, -1.02, -4.6, 4.6, .86, .97)  # Its frame, with a truss, tanks and boxes for the batteries.
    for y0, y1, z0, z1 in ((-4.6, -1.6, .86, .52), (4.6, 1.6, .86, .52), (-1.6, 1.6, .52, .52)): a, b = Vector((-1.06, y0, z0)), Vector((-1.06, y1, z1)); d = b - a; bmesh.ops.create_cone(m['black'], cap_ends=True, segments=8, radius1=.035, radius2=.035, depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    for y in (-1.6, 1.6): block('black', -1.10, -1.02, y - .05, y + .05, .52, .9)
    block('black', -1.02, -.45, -1.2, .25, .50, .92); bmesh.ops.create_cone(m['black'], cap_ends=True, segments=18, radius1=.22, radius2=.22, depth=1.5, matrix=Matrix.Translation((-.72, 2.9, .68)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    trucks = []
    for c in (-h + 2.5, h - 2.5):  # Two bogies.
        block('black', -1.06, -.96, c - 1.75, c + 1.75, .52, .74); block('black', -1.04, -.4, c - .22, c + .22, .40, .80)
        for q in (-.34, 0, .34): bmesh.ops.create_cone(m['iron'], cap_ends=True, segments=12, radius1=.075, radius2=.075, depth=.30, matrix=Matrix.Translation((-1.02, c + q, .52)))
        for q in (-1.3, 1.3): block('iron', -1.12, -.98, c + q - .15, c + q + .15, .32, .62); block('iron', -1.10, -1.0, c + q - .42, c + q + .42, .64, .70); trucks.append(c + q)
    objects = []
    for k, b in m.items():
        if not b.verts: continue
        me = bpy.data.meshes.new(k); b.to_mesh(me); b.free(); me.materials.append(mat(k)); o = link(bpy.data.objects.new(f'coach-{k}', me)); objects.append(o)
    wheel = bmesh.new(); bmesh.ops.create_cone(wheel, cap_ends=True, segments=32, radius1=.455, radius2=.455, depth=.11, matrix=Matrix.Translation((-.775, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')); bmesh.ops.create_cone(wheel, cap_ends=True, segments=32, radius1=.485, radius2=.485, depth=.03, matrix=Matrix.Translation((-.71, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    for i in range(6): a = i * math.pi / 3; bmesh.ops.create_cone(wheel, cap_ends=True, segments=10, radius1=.055, radius2=.055, depth=.02, matrix=Matrix.Translation((-.836, math.cos(a) * .25, math.sin(a) * .25)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    me = bpy.data.meshes.new('disc'); wheel.to_mesh(me); wheel.free(); me.materials.append(mat('steel')); rolls = []
    for i, y in enumerate(trucks): e = nodes(f'coachwheel{i}', (0, y, .455)); o = link(bpy.data.objects.new(f'disc{i}', me)); o.parent = e; rolls += [e, o]
    trees = seen([o for o in objects if o.data.materials[0].name != 'glass'], [o for o in objects if o.data.materials[0].name != 'glass'])
    for o in objects: finish(o, 3000)
    root = nodes('coach', (0, 0, 0)); bpy.context.view_layer.update(); shade(objects, trees); shade([o for o in rolls if o.type == 'MESH'][:1], trees)
    for o in (*objects, *(e for e in rolls if e.type == 'EMPTY')): o.parent = root
    print('coach', {o.name: len(o.data.polygons) for o in objects}); return [root, *objects, *rolls]


def main():
    start(); everything = engine() + coach(); print({o.name: len(o.data.polygons) for o in everything if o.type == 'MESH'}, sum(len(o.data.polygons) for o in everything if o.type == 'MESH')); bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in everything]
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_vertex_color='MATERIAL'); print('written', OUT.stat().st_size // 1024, 'KB')


main()
