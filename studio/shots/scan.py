"""Turns the scan of a real machine into one that can move. A scan is a single skin with its picture in a thousand pieces. Here it is cut
where the real machine has its joints, what the camera never saw is added, and everything gets one new picture without anybody's name on it.
Used by digger.py, dumper.py, mixer.py, engine.py, copter.py and police.py."""
import math

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils.bvhtree import BVHTree  # isort: skip
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

from kit import bring, link

LUMA = np.array([.2126, .7152, .0722], np.float32)


# --- shapes ---------------------------------------------------------------------------------------


def corners(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def faces(o):
    """The middle of every triangle, and where it looks."""
    n = len(o.data.polygons); c, k = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); o.data.polygons.foreach_get('center', c); o.data.polygons.foreach_get('normal', k); return c.reshape(-1, 3), k.reshape(-1, 3)


def whole(name, drop=()):
    """The scan as one object, where it was, without the things that were only there for the photograph."""
    own = bring(name); gone = [o for o in own if o.name in drop or not len(o.data.polygons)]; own = [o for o in own if o not in gone]; [bpy.data.objects.remove(o) for o in gone]
    for o in own: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in own]; bpy.context.view_layer.objects.active = own[0]
    if len(own) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = 'source'; return o


def inside(shape, u, v):
    """Which of the points lie inside a shape with straight sides."""
    shape = np.asarray(shape, float); hit = np.zeros(len(u), bool); a, b = shape, np.roll(shape, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b): over = (y0 > v) != (y1 > v); hit ^= over & (u < (x1 - x0) * (v - y0) / ((y1 - y0) or 1e-9) + x0)
    return hit


def take(source, keep, name, most, smooth=.7):
    """Some of the triangles of the scan as a part of its own, with no more of them than it needs."""
    o = link(bpy.data.objects.new(name, source.data.copy())); b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(~keep)], context='FACES'); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(o.data); b.free(); n = len(o.data.polygons)
    if n > most: bpy.context.view_layer.objects.active = o; m = o.modifiers.new('fewer', 'DECIMATE'); m.ratio = most / n; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier=m.name)
    print(f'{name}: {n} -> {len(o.data.polygons)}'); return o


def hidden(o, others=(), rays=26, away=.02):
    """Which faces nobody can ever see, because in every direction something else is in the way."""
    b = bmesh.new(); b.from_mesh(o.data)
    for q in others: b.from_mesh(q.data)
    tree = BVHTree.FromBMesh(b); b.free(); c, n = faces(o); far = [Vector((math.cos(k * 2.39996) * math.sqrt(1 - z * z), math.sin(k * 2.39996) * math.sqrt(1 - z * z), z)) for k in range(rays) for z in (1 - (k + .5) * 2 / rays,)]; out = np.zeros(len(c), bool)
    for i, (p, m) in enumerate(zip(c, n)):
        p, m = Vector(p), Vector(m); out[i] = all(tree.ray_cast(p + m * away * (1 if d.dot(m) > 0 else -1), d)[0] is not None for d in far if d.dot(m) > .1)
    return out


def crumbs(o, least):
    """Throws away loose bits that are smaller than this. A scan is full of them."""
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); seen, gone = set(), []
    for v in b.verts:
        if v.index in seen: continue
        heap, own = [v], []
        while heap:
            q = heap.pop()
            if q.index in seen: continue
            seen.add(q.index); own.append(q); heap += [e.other_vert(q) for e in q.link_edges if e.other_vert(q).index not in seen]
        p = np.array([q.co for q in own])
        if np.ptp(p, 0).max() < least: gone += own
    bmesh.ops.delete(b, geom=gone, context='VERTS'); b.to_mesh(o.data); b.free(); return o


def mend(o, sides=90, most=9.0):
    """Closes the holes that the camera left. Edges that are longer all the way round than `most` were meant to be open."""
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-3); open_ = {e for e in b.edges if e.is_boundary}; loops = []
    while open_:
        heap, own = [open_.pop()], []
        while heap: e = heap.pop(); own.append(e); near = [q for v in e.verts for q in v.link_edges if q in open_]; open_.difference_update(near); heap += near
        if len(own) <= sides and sum(e.calc_length() for e in own) < most: loops += own
    n = len(b.faces); bmesh.ops.holes_fill(b, edges=loops, sides=0); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3]); print(f'{o.name}: {len(b.faces) - n} triangles over holes'); b.to_mesh(o.data); b.free(); return o


def lining(name, look, points, axis, share=50, side=.3, reach=.9):
    """A sheet in a wall, so that nobody can look through its holes. `points` are the middles of the triangles of that wall, `axis` is the way that it is thin, and `share` of 100 of them are in front of the sheet."""
    from scipy.spatial import ConvexHull, Delaunay
    u, v = [k for k in range(3) if k != axis]; flat = points[:, [u, v]]; mid = flat.mean(0); lo, hi = flat.min(0), flat.max(0); tree = cKDTree(flat); hull = Delaunay(mid + (flat[ConvexHull(flat).vertices] - mid) * .955)
    a, b = np.meshgrid(np.arange(lo[0], hi[0] + side, side), np.arange(lo[1], hi[1] + side, side), indexing='ij'); q = np.c_[a.ravel(), b.ravel()]; far, near = tree.query(q, k=36); deep = np.percentile(points[near, axis], share, axis=1); ok = (hull.find_simplex(q) >= 0) & (far[:, 0] < reach)
    o = Own(name, look); at = {}
    for i in np.flatnonzero(ok): c = [0, 0, 0]; c[axis], c[u], c[v] = deep[i], *q[i]; at[divmod(int(i), a.shape[1])] = o.b.verts.new(c)
    for (i, j), w in at.items():
        ring = [w, at.get((i + 1, j)), at.get((i + 1, j + 1)), at.get((i, j + 1))]
        if all(ring): o.b.faces.new(ring)
    print(f'{name}: {len(o.b.faces)} faces'); return o


class Own:
    """Parts of our own, built from bars, plates and pins."""
    def __init__(self, name, look): self.name, self.look, self.b = name, look, bmesh.new()
    def bar(self, a, b, r, r2=None, n=16):
        a, b = Vector(a), Vector(b); d = b - a; bmesh.ops.create_cone(self.b, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=d.length, matrix=Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return self
    def pin(self, y, z, r, x0, x1, n=20): return self.bar((x0, y, z), (x1, y, z), r, n=n)
    def box(self, lo, hi, turn=None):
        lo, hi = Vector(lo), Vector(hi); m = Matrix.Translation((lo + hi) / 2); bmesh.ops.create_cube(self.b, size=1, matrix=m @ (turn or Matrix.Identity(4)) @ Matrix.Diagonal((*(hi - lo), 1))); return self
    def plate(self, line, x0, x1):
        """A flat piece of steel with this outline in (y, z)."""
        line = np.asarray(line, float); area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(line, np.roll(line, -1, 0))); line = line if area > 0 else line[::-1]
        a, b = ([self.b.verts.new((x, y, z)) for y, z in line] for x in (x0, x1)); n = len(line); self.b.faces.new(b); self.b.faces.new(a[::-1]); [self.b.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]; return self
    def arm(self, p, q, r0, r1, x0, x1, n=9):
        """A plate that is round at both ends, from one pin to another."""
        p, q = np.array(p, float), np.array(q, float); a = math.atan2(*(q - p)[::-1]); line = [p + r0 * np.array([math.cos(a + math.pi / 2 + t), math.sin(a + math.pi / 2 + t)]) for t in np.linspace(0, math.pi, n)] + [q + r1 * np.array([math.cos(a - math.pi / 2 + t), math.sin(a - math.pi / 2 + t)]) for t in np.linspace(0, math.pi, n)]; return self.plate(line, x0, x1)
    def words(self, text, at, high, deep=.01, turn=None):
        """Raised letters, `at` in their middle. They look towards -y, unless `turn` turns them."""
        c = bpy.data.curves.new('words', 'FONT'); c.body = text; c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', check_existing=True); c.size = high / .73; c.extrude = deep / 2; c.resolution_u = 2; c.align_x = 'CENTER'; o = link(bpy.data.objects.new('words', c)); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        me.transform(Matrix.Translation(Vector(at)) @ (turn or Matrix.Identity(4)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation((0, -high / 2, 0))); self.b.from_mesh(me); bmesh.ops.remove_doubles(self.b, verts=self.b.verts, dist=1e-5); bpy.data.meshes.remove(me); return self
    def stick(self, tree, way, off=.003):
        """Presses what is in here against a body: every corner goes along `way` until it touches it."""
        way = Vector(way)
        for v in self.b.verts:
            hit = tree.ray_cast(v.co - way * 2, way, 6)[0]
            if hit: deep = v.co.dot(way); v.co += way * (hit.dot(way) - off * (1 if v.normal.dot(way) < .3 else -2) - deep)
        return self
    def done(self, sharp=.6, round_=0.0):
        me = bpy.data.meshes.new(self.name); bmesh.ops.triangulate(self.b, faces=[f for f in self.b.faces if len(f.verts) > 4]); self.b.to_mesh(me); self.b.free(); o = link(bpy.data.objects.new(self.name, me)); o['look'] = self.look
        if round_: bpy.context.view_layer.objects.active = o; m = o.modifiers.new('round', 'BEVEL'); m.width = round_; m.segments = 2; m.limit_method = 'ANGLE'; bpy.ops.object.modifier_apply(modifier=m.name)
        return o


def coloured(name, colour, build, alpha=1.0, rough=.12):
    """A part with a material of its own, because the app lights it."""
    b = bmesh.new(); build(b); me = bpy.data.meshes.new(name); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(me); b.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); m = bpy.data.materials.get(name.split('.')[0]) or bpy.data.materials.new(name.split('.')[0]); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (*colour, 1); q['Roughness'].default_value = rough; q['Alpha'].default_value = alpha
    me.materials.append(m); return link(bpy.data.objects.new(name, me))


def light(tree, off, *lamps, way=1):
    """Where a lamp shines: a flat shape right in front of its glass. (middle, half as wide, half as high, how round). `way` is -1 for those at the back."""
    def build(b):
        for x, z, w, h, n in lamps:
            hit = tree.ray_cast(Vector((x, -14 * way, z)), Vector((0, way, 0)), 13.6)[0]; y = hit.y - off * way; p = 2 / n
            b.faces.new([b.verts.new((x + w * math.copysign(abs(math.cos(a)) ** p, math.cos(a)), y, z + h * math.copysign(abs(math.sin(a)) ** p, math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)])
        bmesh.ops.recalc_face_normals(b, faces=b.faces); [f.normal_flip() for f in b.faces if f.normal.y * way > 0]
    return build


# --- its picture ----------------------------------------------------------------------------------


def grain(p, scale, layers=4, seed=0):
    """Noise that is fixed in space, between 0 and 1."""
    out = np.zeros(len(p), np.float32); total = 0
    for k in range(layers):
        q = p * scale * 2 ** k + 17.3 * k + seed; i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f); got = np.zeros(len(p), np.float32)
        for c in range(8):
            d = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); j = i + d; h = (j[:, 0] * 73856093 ^ j[:, 1] * 19349663 ^ j[:, 2] * 83492791 ^ (seed * 7919 + k)) & 0x7fffffff; h = (h * 1103515245 + 12345 & 0x7fffffff) >> 7; w = np.where(d, f, 1 - f).prod(1); got += w * ((h & 0xffff) / 65535).astype(np.float32)
        out += got * .5 ** k; total += .5 ** k
    return out / total


def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def bake(o, source, size, kind, wire=None, samples=1, reach=.05):
    """One map for the new skin. With a source, it is read from the scan right under it."""
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = False; m = o.data.materials[0]; t = m.node_tree; i = bpy.data.images.new('bake', size, size, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; w = t.nodes.new('ShaderNodeTexImage'); w.image = i; t.nodes.active = w
    if wire: wire(source if source else o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    if source: source.select_set(True); source.hide_render = False
    bpy.context.view_layer.objects.active = o; b = s.render.bake; b.margin = 0; b.use_clear = True; b.use_selected_to_active = bool(source); b.cage_extrusion = reach; b.max_ray_distance = reach * 2.6; bpy.ops.object.bake(type=kind)
    a = np.empty(size * size * 4, np.float32); i.pixels.foreach_get(a); t.nodes.remove(w); bpy.data.images.remove(i); return a.reshape(size, size, 4)[..., :3].copy()


def glow(value):
    """Lets every material of an object shine with one of its own values, so that it can be written down."""
    def wire(o):
        for slot in o.material_slots:
            t = slot.material.node_tree; e = t.nodes.get('shine') or t.nodes.new('ShaderNodeEmission'); e.name = 'shine'; [t.links.remove(k) for k in list(e.inputs[0].links)]; value(t, e.inputs[0]); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
    return wire


def of_input(name):
    def value(t, to):
        p = t.nodes['Principled BSDF'].inputs[name]
        if p.links: t.links.new(p.links[0].from_socket, to)
        else: v = p.default_value; to.default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
    return value


def of_place(t, to): g = t.nodes.get('where') or t.nodes.new('ShaderNodeNewGeometry'); g.name = 'where'; t.links.new(g.outputs['Position'], to)
def of_slope(t, to): g = t.nodes.get('where') or t.nodes.new('ShaderNodeNewGeometry'); g.name = 'where'; t.links.new(g.outputs['Normal'], to)
def lit(o):
    for slot in o.material_slots: t = slot.material.node_tree; t.links.new(t.nodes['Principled BSDF'].outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])


def spread(a, known, rounds=24):
    """Lets the picture run on past the edges of its pieces, so that no seams show."""
    for _ in range(rounds):
        if known.all(): break
        total, n = np.zeros_like(a), np.zeros(known.shape, np.float32)
        for ax, by in ((0, 1), (0, -1), (1, 1), (1, -1)): k = np.roll(known, by, ax); total += np.roll(a, by, ax) * k[..., None]; n += k
        new = ~known & (n > 0); a[new] = total[new] / n[new][:, None]; known = known | new
    return a


def dress(source, parts, size, out, looks, names=(), words=(), wear=None, reach=.05, labels=(), repaint=None):
    """One new picture for all the parts. `looks` are (colour, roughness, metal) for the parts that are our own, by their name.
    `names` are places where somebody has written something: (lowest corner, highest corner, the side it is on), and `words` are what we write ourselves, and `labels` the same on parts that are ours. `repaint` gives the scan other colours before anything is written on it, and `wear` may change what comes out."""
    mark = [];
    for k, o in enumerate(parts):
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.data.materials.clear(); a = o.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), k, np.int32)); o.data.shade_smooth(); mark.append((o.name, o.get('look')))
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = 'all'
    m = bpy.data.materials.new('machine'); m.use_nodes = True; o.data.materials.append(m); [setattr(f, 'material_index', 0) for f in o.data.polygons]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(76), island_margin=.0009, area_weight=.3); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin=.0009, margin_method='ADD', shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    who = Image.new('I', (size, size), -1); pen = ImageDraw.Draw(who); uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * size - .5; which = np.empty(len(o.data.polygons), np.int32); o.data.attributes['part'].data.foreach_get('value', which)
    for f, k in zip(o.data.polygons, which): pen.polygon([tuple(uv[i]) for i in f.loop_indices], fill=int(k))
    who = np.array(who); known = who >= 0; print('used', round(float(known.mean()), 2))
    if source: source.hide_render = True
    place = bake(o, None, size, 'EMIT', glow(of_place)); slope = bake(o, None, size, 'EMIT', glow(of_slope)); lit(o); s = bpy.context.scene; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = reach * 14; shade = bake(o, None, size, 'AO', samples=20)[..., 0]
    if source: colour = bake(o, source, size, 'EMIT', glow(of_input('Base Color')), reach=reach); rough = bake(o, source, size, 'EMIT', glow(of_input('Roughness')), reach=reach)[..., 0]; lit(source); bump = bake(o, source, size, 'NORMAL', reach=reach, samples=2)
    else: colour, rough, bump = np.zeros((size, size, 3), np.float32), np.zeros((size, size), np.float32), np.zeros((size, size, 3), np.float32)
    ours = np.isin(who, [k for k, (_, look) in enumerate(mark) if look]); missed = known & ~ours & ((colour.sum(-1) < 1e-5) | (bump.sum(-1) < 1e-5)); print('missed', round(float(missed.sum() / known.sum()), 3)); flat = ours | missed | ~known; bump[flat] = (.5, .5, 1); metal = np.zeros((size, size), np.float32)
    good = known & ~missed & ~ours
    if missed.any(): near = cKDTree(place[good]).query(place[missed], k=48, workers=-1)[1]; colour[missed], rough[missed] = np.percentile(colour[good][near], 65, axis=1), np.median(rough[good][near], axis=1)
    for lo, hi, side in names: forget(colour, rough, bump, place, slope, known & ~ours, np.array(lo), np.array(hi), side)
    if repaint: theirs = known & ~ours; colour[theirs] = repaint(colour[theirs], place[theirs], slope[theirs])
    for one in words: write_on(colour, place, slope, known & ~ours, *one)
    p, n = place[known], slope[known]
    for k, (name, look) in enumerate(mark):
        if not look: continue
        own = who == k; c, r, z = looks[look]; colour[own] = c; rough[own] = r; metal[own] = z
    for one in labels: write_on(colour, place, slope, known & ours, *one)
    c, r, z, a = colour[known], rough[known], metal[known], shade[known]; mine = ours[known]
    c[mine] *= (.25 + .75 * a[mine])[:, None]; tone = 1 + .16 * (grain(p, 60 / reach * .05, 2, 3) - .5) + .20 * (grain(p, 9 / reach * .05, 4, 5) - .5); c *= tone[:, None]; r = np.clip(r + .18 * (grain(p, 22 / reach * .05, 3, 8) - .5), .08, 1)
    if wear: c, r, z = wear(c, r, z, p, n, a, mine)
    colour[known], rough[known], metal[known] = c, r, z; bump = np.clip(bump, 0, 1); orm = np.stack([np.where(ours, 1, .5 + .5 * shade), rough, metal], -1)
    for name, a, srgb in (('colour', colour, True), ('orm', orm, False), ('normal', bump, False)):
        a = spread(np.clip(a, 0, 1).astype(np.float32), known.copy()); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) if srgb else a; Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(out / f'{name}.png')
    material(m, out); return o, [q for q, _ in mark]


def forget(colour, rough, bump, place, slope, known, lo, hi, side):
    """Takes writing off the paint: what is left is the paint round it, and how it fades from one side to the other."""
    size = hi - lo; box = known & (place > lo).all(-1) & (place < hi).all(-1); ring = known & (place > lo - size * .22).all(-1) & (place < hi + size * .22).all(-1) & ~box
    # Only the side that the writing is on: round the corner, the paint has seen other weather.
    same = slope[..., side[0]] * side[1] > .5; box, ring = box & same, ring & same
    if box.sum() < 20 or ring.sum() < 50: print('nothing written at', lo, hi, box.sum(), ring.sum()); return
    c = colour[ring]; l = c @ LUMA; ok = np.abs(l - np.median(l)) < .28 * np.median(l) + .01; at = lambda q: np.c_[np.ones(len(q)), (q - lo) / size]; way = np.linalg.lstsq(at(place[ring][ok]), c[ok], rcond=None)[0]; p = place[box]; low, high = np.percentile(c[ok], 4, 0), np.percentile(c[ok], 96, 0)
    colour[box] = np.clip(at(p) @ way, low, high) * (1 + .22 * (grain(p, 5 / size.max(), 4, 2) - .5))[:, None]; rough[box] = np.median(rough[ring][ok]); bump[box] = (.5, .5, 1)


def write_on(colour, place, slope, known, words, at, high, side, ink, seed=1):
    """Our own words in paint that has been out in the rain for a while. `side` is the axis they look along, and which way."""
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 220); x0, y0, x1, y1 = font.getbbox(words); im = Image.new('L', (x1 - x0 + 40, y1 - y0 + 40)); ImageDraw.Draw(im).text((20 - x0, 20 - y0), words, fill=255, font=font); sheet = np.asarray(im, np.float32) / 255; tall = high / (y1 - y0)
    axis, way = side; right = (1, 0)[axis]; sign = {0: way, 1: -way}[axis]; near = known & (slope[..., axis] * way > .5); p = place[near]; u = (p[:, right] - at[right]) * sign / tall + sheet.shape[1] / 2; v = (at[2] - p[:, 2]) / tall + sheet.shape[0] / 2; ok = (u > 1) & (u < sheet.shape[1] - 2) & (v > 1) & (v < sheet.shape[0] - 2) & (np.abs(p[:, axis] - at[axis]) < high * 1.5); i, j = u[ok].astype(int), v[ok].astype(int); f, g = u[ok] - i, v[ok] - j
    k = np.zeros(len(p), np.float32); k[ok] = (sheet[j, i] * (1 - f) + sheet[j, i + 1] * f) * (1 - g) + (sheet[j + 1, i] * (1 - f) + sheet[j + 1, i + 1] * f) * g; k *= .94 * step(grain(p, 7 / high, 4, seed), .24, .36); c = colour[near]; colour[near] = c * (1 - k[:, None]) + np.array(ink, np.float32) * k[:, None]


def material(m, out):
    t = m.node_tree; p = t.nodes['Principled BSDF']; [t.nodes.remove(n) for n in list(t.nodes) if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]
    def picture(name, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(out / f'{name}.png')); i.image.name = name; i.image.colorspace_settings.name = space; return i.outputs[0]
    t.links.new(picture('colour', 'sRGB'), p.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(picture('orm', 'Non-Color'), s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic'])
    n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(picture('normal', 'Non-Color'), n.inputs[1]); t.links.new(n.outputs[0], p.inputs['Normal']); t.links.new(p.outputs[0], next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL').inputs[0])


def apart(o, names, sharp=.62):
    """The parts again, each by itself, now that they share a picture."""
    out = {}; which = np.empty(len(o.data.polygons), np.int32); o.data.attributes['part'].data.foreach_get('value', which)
    for k, name in enumerate(names):
        c = link(bpy.data.objects.new(name, o.data.copy())); b = bmesh.new(); b.from_mesh(c.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(which != k)], context='FACES'); b.to_mesh(c.data); b.free(); c.data.attributes.remove(c.data.attributes['part']); c.data.shade_smooth(); c.data.set_sharp_from_angle(angle=sharp); out[name] = c
    bpy.data.objects.remove(o); return out


def group(name, at, own, to, parent=None):
    """A joint: a place that things turn round, with everything that turns with it. `to` brings a place in the scan to where it is in metres."""
    e = link(bpy.data.objects.new(name, None)); p = to @ Vector(at); e.location = p
    for o in own: o.data.transform(Matrix.Translation(-p) @ to); o.parent = e
    if parent: e.parent = parent; e.location = p - parent['at'].to_3d() if isinstance(parent['at'], Vector) else p - Vector(parent['at'])
    e['at'] = tuple(p); return e


def write(roots, file):
    def tree(o): return [o, *(q for c in o.children for q in tree(c))]
    everything = [q for r in roots for q in tree(r)]
    for q in everything:
        for k in ('at', 'look'):
            if k in q: del q[k]
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in everything]
    bpy.ops.export_scene.gltf(filepath=str(file), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_image_format='WEBP', export_image_quality=92); print('written', file.stat().st_size // 1024, 'KB', sum(len(q.data.polygons) for q in everything if q.type == 'MESH'), 'triangles')
