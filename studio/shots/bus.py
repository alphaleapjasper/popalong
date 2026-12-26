"""The big red bus: an AEC Regent III of 1947, after the model by Rene Koh. python3 studio/shots/bus.py <out.glb>
In metres, on its wheels, nose towards -y, so that its open platform is at +x. Four wheels turn, the front ones steer, the door at the back folds, and everything on springs is one body: paint that has seen some
rain, chrome, glass, seats, lamps, and signs with our own words on them."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import Nodes, bring, link, mesh_of, start  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'bus'; WORK.mkdir(parents=True, exist_ok=True); SIZE = 2048
RED, IVORY = (.42, .012, .010), (.62, .53, .36)


def box_of(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); return v.min(0), v.max(0)


def join(objects, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objects]; bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; return o


def lighter(o, tris):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > tris: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris / n; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
    return o


def paint(name, colour, rough=.5, metal=0.0, alpha=1.0, glow=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (*colour, 1); p['Roughness'].default_value = rough; p['Metallic'].default_value = metal; p['Alpha'].default_value = alpha
    if alpha < 1: m.surface_render_method = 'BLENDED'
    if glow: p['Emission Color'].default_value = (*glow, 1); p['Emission Strength'].default_value = 1
    return m


def words():
    """One picture with everything that is written on the bus."""
    k = 2; i = Image.new('RGB', (1024 * k, 1024 * k), (12, 12, 13)); d = ImageDraw.Draw(i); c = lambda *p: [q * k for q in p]; f = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', z * k); blind = (236, 230, 206); t = lambda x, y, s, z, col=blind, a='mm': d.text((x * k, y * k), s, font=f(z), fill=col, anchor=a)
    t(256, 62, 'SUNNY HILL', 68); t(256, 126, 'DUCK POND', 40); t(256, 176, 'STATION BRIDGE', 40); t(660, 104, '5', 176); t(256, 214, 'MARKET  ·  DUCK POND  ·  BRIDGE', 24); d.rectangle(c(0, 240, 512, 336), fill=(222, 220, 210)); t(256, 288, 'BEEP 5', 78, (18, 18, 20))
    for y, back, big, small, ink in ((350, (236, 184, 36), 'Fresh carrots!', 'every morning at the market', (120, 26, 16)), (562, (40, 104, 160), 'Splash!', 'boats and ducks on the pond', (250, 246, 232))):
        d.rectangle(c(4, y, 1020, y + 200), fill=back); d.rectangle(c(14, y + 10, 1010, y + 190), outline=ink, width=5 * k); t(300, y + 100, big, 66, ink); t(752, y + 102, small, 27, ink)
        for q in range(5) if 'carrots' in big else (): x = 548 + q * 0; d.polygon(c(536 + q * 9, y + 60, 552 + q * 9, y + 60, 540 + q * 7, y + 150), fill=(232, 96, 22)); d.line(c(544 + q * 9, y + 60, 540 + q * 14 - 12, y + 32), fill=(60, 120, 40), width=5 * k)
    for x, back, big, small, ink in ((0, (236, 230, 212), 'Read a story', 'to somebody you love', (40, 60, 110)), (512, (66, 112, 58), 'Up, up!', 'balloon rides on Sunday', (252, 240, 200))): d.rectangle(c(x + 4, 776, x + 508, 1016), fill=back); d.rectangle(c(x + 14, 786, x + 498, 1006), outline=ink, width=4 * k); t(x + 256, 868, big, 56, ink); t(x + 256, 944, small, 29, ink)
    g = np.asarray(i.resize((1024, 1024), Image.LANCZOS)).astype(np.float32); r = np.random.default_rng(2); g *= (1 - .16 * np.clip(nd.gaussian_filter(r.standard_normal((1024, 1024)), 14) * 26, 0, 1))[..., None]; Image.fromarray(g.astype(np.uint8)).save(WORK / 'words.png')


def sign(m, l, at, across, up, uv):
    """A flat picture somewhere on the bus. `uv` is which part of all the words, in pixels from the top left."""
    vs = [m.verts.new(at + across * x + up * y) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = m.faces.new(vs); x0, y0, x1, y1 = (q / 1024 for q in uv)
    for q, p in zip(f.loops, ((x0, 1 - y1), (x1, 1 - y1), (x1, 1 - y0), (x0, 1 - y0))): q[l].uv = p


def outwards(o):
    """Joins what is flat into whole panels, and turns every panel towards the street. In this model many faced inwards."""
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0006); bmesh.ops.dissolve_limit(b, angle_limit=.022, verts=b.verts, edges=b.edges, delimit={'MATERIAL'}); bmesh.ops.triangulate(b, faces=b.faces); b.normal_update(); tree = BVHTree.FromBMesh(b); turned = []
    def free(p, d): hit = tree.ray_cast(p + d * .004, d, 12); return 12 if hit[0] is None else hit[3]
    for f in b.faces:
        c, n = f.calc_center_median(), f.normal
        if n.length < .5: continue
        lean = [Vector((0, 0, .35)), Vector((0, 0, -.35)), Vector((0, .35, 0)), Vector((0, -.35, 0)), Vector()]; out, back = (sum(min(3, free(c, (n * k + q).normalized())) for q in lean) for k in (1, -1))
        if back > out + .5: turned.append(f)
    bmesh.ops.reverse_faces(b, faces=turned); print('turned', len(turned), 'of', len(b.faces)); b.to_mesh(o.data); b.free()


def tyre(r, wide, name, mat):
    """A tyre with a tread, round x."""
    m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); n = 72; w = wide / 2; line = [(-w * .80, r * .66), (-w * .98, r * .74), (-w, r * .84), (-w * .96, r * .93), (-w * .84, r * .982), (-w * .62, r * .997), (-w * .60, r * .980), (-w * .54, r * .980), (-w * .52, r), (-w * .18, r), (-w * .16, r * .982), (-w * .10, r * .982), (-w * .08, r)]; line += [(-x, y) for x, y in reversed(line)]
    rows = [[m.verts.new((x, math.cos(a) * y, math.sin(a) * y)) for x, y in line] for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(n):
        for j in range(len(line) - 1): f = m.faces.new((rows[i][j], rows[i][j + 1], rows[(i + 1) % n][j + 1], rows[(i + 1) % n][j])); [setattr(q[l], 'uv', p) for q, p in zip(f.loops, ((j / 25, i / n), ((j + 1) / 25, i / n), ((j + 1) / 25, (i + 1) / n), (j / 25, (i + 1) / n)))]
    bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of(name, m, mat); o.data.shade_smooth(); return o


def doors(red, glass, rubber, steel):
    """Four leaves that fold up in pairs, in front of the open platform at the back. Each turns about its own edge, and the inner ones hang on the outer ones."""
    ends, low, high, x, thick = (2.665, 3.945), .562, 2.575, 1.168, .030; wide = (ends[1] - ends[0]) / 4; out = []
    def leaf(name, hinge, way):
        m = bmesh.new(); looks = [red, glass, rubber, steel]; lo, hi = (0, way * wide) if way > 0 else (way * wide, 0); gap = .004; a, b = lo + gap, hi - gap
        def block(y0, y1, z0, z1, x0, x1, mat): c = bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))); [setattr(f, 'material_index', mat) for f in {f for v in c['verts'] for f in v.link_faces}]
        t = thick / 2; rail = .042; sill = 1.30
        for q in ((a, a + rail, low, high), (b - rail, b, low, high), (a + rail, b - rail, low, low + .06), (a + rail, b - rail, high - .06, high), (a + rail, b - rail, sill - .03, sill + .03)): block(*q, -t, t, 0)
        block(a + rail, b - rail, low + .06, sill - .03, -t * .45, t * .45, 0); block(a + rail, b - rail, sill + .03, high - .06, -.003, .003, 1)  # A panel below, and glass above.
        for z0, z1 in ((low + .06, sill - .03), (sill + .03, high - .06)):
            for q in ((a + rail, a + rail + .008, z0, z1), (b - rail - .008, b - rail, z0, z1), (a + rail, b - rail, z0, z0 + .008), (a + rail, b - rail, z1 - .008, z1)): block(*q, -t * .8, t * .8, 2)
        free = b if way > 0 else a
        if name in 'BC': block(free - .010, free + .010, low, high, -t * .7, t * .7, 2); block(free - way * .055 - .009, free - way * .055 + .009, .95, 1.75, t + .012, t + .030, 3); [block(free - way * .055 - .008, free - way * .055 + .008, z - .012, z + .012, t, t + .02, 3) for z in (.98, 1.72)]
        me = bpy.data.meshes.new(f'door{name}'); m.loops.layers.uv.new('UVMap'); m.to_mesh(me); m.free(); [me.materials.append(q) for q in looks]; o = link(bpy.data.objects.new(f'door{name}', me)); b_ = o.modifiers.new('b', 'BEVEL'); b_.width, b_.segments, b_.limit_method = .003, 1, 'ANGLE'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=b_.name); me.shade_smooth(); me.set_sharp_from_angle(angle=.5); o.location = (x, hinge, 0) if name in 'AD' else (0, hinge, 0); out.append(o); return o
    a = leaf('A', ends[0], 1); b = leaf('B', wide, 1); b.parent = a; d = leaf('D', ends[1], -1); c = leaf('C', -wide, -1); c.parent = d; return out


def main():
    start(); s = bpy.context.scene; parts = bring('bus-regent'); words(); groups = {}; tyres = []
    for o in parts:
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); lo, hi = box_of(o); m = o.material_slots[0].material.name.replace('aec_regent_iii_new', ''); mid = (lo + hi) / 2; low = hi[2] < 1.12 and hi[2] - lo[2] < 1.06
        axle = 'F' if abs(mid[1]) > 0 and mid[1] > 2.2 else 'B' if mid[1] < -1.2 else None; round_ = low and abs(mid[0]) > .62 and axle and abs(mid[2] - .5) < .2 and max(hi[1] - lo[1], hi[2] - lo[2]) < 1.06 and m in ('rubber1', 'chrome', 'aiStandardSurface4', 'ai_all', 'plastic')
        if 'tyre' in o.name.lower() and m == 'rubber1': tyres.append((lo, hi, axle, mid)); bpy.data.objects.remove(o); continue
        kind = f"wheel{axle}{'L' if mid[0] > 0 else 'R'}" if round_ and hi[0] - lo[0] < .62 else {'chrome': 'chrome', 'chrome_reflector': 'reflector', 'ai_all': 'chrome', 'aiStandardSurface16': 'chrome', 'glass45': 'glass', 'headlights': 'lens', 'orangey_back': 'amber', 'orange_plastic': 'amber', 'bulb': 'bulb', 'signtext': 'black', 'sign': 'black', 'plastic': 'black', 'rubber1': 'black', 'wiper': 'black', 'some_parts2': 'black', 'aiStandardSurface5': 'black', 'seats2': 'seats', 'aiStandardSurface1': 'floor', 'aiStandardSurface3': 'ivory', 'lambert1': 'amber'}.get(m, 'red')
        if kind == 'red' and any(q in o.name.lower() for q in ('floor', 'inside_board')): kind = 'floor'
        groups.setdefault(kind, []).append(o)
    for k, v in groups.items(): print(k, len(v), sum(len(o.data.polygons) for o in v))
    turn = Matrix.Rotation(math.pi, 4, 'Z')
    for v in groups.values(): [o.data.transform(turn) for o in v]
    # --- its wheels -----------------------------------------------------------------
    steel, red, rubber = paint('chrome', (.80, .80, .79), .13, 1.0), paint('wheel-red', RED, .34), paint('rubber', (.022, .021, .020), .86); done = []
    for name in ('wheelFL', 'wheelFR', 'wheelBL', 'wheelBR'):
        k = name[-1]; own = groups.pop(name); side = 1 if own and np.mean([np.mean([box_of(o)[0][0], box_of(o)[1][0]]) for o in own]) > 0 else -1; name = f"wheel{name[5]}{'L' if side > 0 else 'R'}"; hub = Vector((side * (1.02 if name[5] == 'F' else .885), -3.415 if name[5] == 'F' else 1.74, .545))
        for o in own: q = 'chrome' if o.material_slots[0].material.name.replace('aec_regent_iii_new', '') in ('chrome', 'ai_all') else 'red'; o.data.materials.clear(); o.data.materials.append(steel if q == 'chrome' else red)
        o = lighter(join(own, name), 7000); o.data.transform(Matrix.Translation(-hub)); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.7); more = [tyre(.522, .275, 'tyre', rubber)] if name[5] == 'F' else [tyre(.522, .275, 'tyre', rubber), tyre(.522, .275, 'tyre', rubber)]
        if len(more) == 2: more[0].data.transform(Matrix.Translation((.146, 0, 0))); more[1].data.transform(Matrix.Translation((-.146, 0, 0)))
        for q in (o, *more):
            while q.data.uv_layers: q.data.uv_layers.remove(q.data.uv_layers[0])
            q.data.uv_layers.new(name='UVMap')
        o = join([o, *more], name); o.location = hub; done.append(o)
    # --- its body, with the rain of many years on it -----------------------------------
    for o in groups['ivory']: o.data.materials.clear(); o.data.materials.append(paint('ivory', IVORY))
    body = join(groups.pop('red') + groups.pop('ivory'), 'body'); outwards(body)
    while body.data.uv_layers: body.data.uv_layers.remove(body.data.uv_layers[0])
    body.data.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0018); bpy.ops.object.mode_set(mode='OBJECT'); body.data.shade_smooth(); body.data.set_sharp_from_angle(angle=.55); w = body.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100; bpy.ops.object.modifier_apply(modifier=w.name)
    for g in ('glass', 'lens'): [setattr(o, 'hide_render', True) for o in groups[g]]
    floor = bpy.data.objects.new('street', bpy.data.meshes.new('street')); b = bmesh.new(); bmesh.ops.create_grid(b, size=9); b.to_mesh(floor.data); b.free(); link(floor); s.cycles.use_denoising = False; s.render.bake.margin = 8; px = {}
    for what in ('ao', 'where', 'edge'):
        i = bpy.data.images.new(what, SIZE, SIZE, float_buffer=True); i.colorspace_settings.name = 'Non-Color'
        for q in body.material_slots:
            m = q.material; m.use_nodes = True; t = m.node_tree; out = t.nodes['Material Output']; [t.nodes.remove(z) for z in list(t.nodes) if z.name.startswith('own')]; n = t.nodes.new('ShaderNodeTexImage'); n.name = 'own-target'; n.image = i; t.nodes.active = n; e = t.nodes.new('ShaderNodeEmission'); e.name = 'own-light'; g = t.nodes.new('ShaderNodeNewGeometry'); g.name = 'own-geometry'
            if what == 'where': v = t.nodes.new('ShaderNodeVectorMath'); v.name = 'own-sum'; v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = (1 / 3, 1 / 9, 1 / 5); v.inputs[2].default_value = (.5, .5, 0); t.links.new(g.outputs['Position'], v.inputs[0]); t.links.new(v.outputs[0], e.inputs[0])
            else: v = t.nodes.new('ShaderNodeCombineColor'); v.name = 'own-sum'; v.inputs[0].default_value = 1.0 if m.name.startswith('ivory') else 0.0; t.links.new(g.outputs['Pointiness'], v.inputs[1]); t.links.new(g.outputs['Backfacing'], v.inputs[2]); t.links.new(v.outputs[0], e.inputs[0])
            t.links.new((e if what != 'ao' else t.nodes['Principled BSDF']).outputs[0], out.inputs[0])
        s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .9; s.cycles.samples = 40 if what == 'ao' else 2; bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body; bpy.ops.object.bake(type='AO' if what == 'ao' else 'EMIT'); a = np.empty(SIZE * SIZE * 4, np.float32); i.pixels.foreach_get(a); px[what] = a.reshape(SIZE, SIZE, 4)[::-1, :, :3].copy()
    bpy.data.objects.remove(floor); ao = nd.gaussian_filter(px['ao'][..., 0], .8); at = (px['where'] - (.5, .5, 0)) * (3, 9, 5); x, y, z = at[..., 0], at[..., 1], at[..., 2]; ivory, sharp = px['edge'][..., 0] > .5, px['edge'][..., 1]
    r = np.random.default_rng(4); table = [nd.zoom(r.standard_normal((n_, n_)), 512 / n_, order=3)[:512, :512] for n_ in (8, 24, 80, 200)]; side = np.abs(x) > np.abs(y) * .27; u = np.where(side, y, x * 2 + 4)
    def field(k, su, sv): return nd.map_coordinates(table[k], [np.mod(z * sv, 511), np.mod(u * su, 511)], order=1)
    patch, fine, streak = field(0, 40, 40) * .5 + field(1, 40, 40) * .5, field(2, 60, 60) * .5 + field(3, 90, 90) * .5, field(2, 55, 3.0) * .6 + field(3, 60, 2.2) * .6; splash = np.clip((1.15 - z) / .85, 0, 1) ** 1.4; grime = np.clip(splash * (.55 + .5 * patch + .3 * fine) + np.clip(.72 - ao, 0, 1) * 1.1 + np.clip(streak - .55, 0, 1) * .22 * (z < 4.05), 0, 1); worn = np.clip((sharp - .60) * 9, 0, 1) * np.clip(fine * .9 - .35, 0, 1) * .5
    c = np.where(ivory[..., None], np.array(IVORY), np.array(RED)); c = c * (1 + .07 * patch + .03 * fine)[..., None]; c = c * (1 - grime[..., None] * .78) + np.array([.085, .072, .056]) * grime[..., None] * .78; c = c * (1 - worn[..., None] * .6) + np.array([.36, .34, .31]) * worn[..., None] * .6; c = np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); rough = np.clip(.20 + .06 * fine + grime * .55 + worn * .3, .08, .95); save = lambda f, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f); save('colour.png', c); save('orm.png', np.stack([.15 + .85 * ao, rough, ao * 0], -1))
    def pictured(name, colour, orm=None):
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / colour)); t.links.new(i.outputs[0], p.inputs['Base Color'])
        if orm: i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / orm)); i.image.colorspace_settings.name = 'Non-Color'; q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(i.outputs[0], q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic'])
        else: p.inputs['Roughness'].default_value = .35
        return m
    coat = pictured('body', 'colour.png', 'orm.png'); body.data.materials.clear(); body.data.materials.append(coat); [setattr(f, 'material_index', 0) for f in body.data.polygons]; done.append(body)
    # --- everything else on it ---------------------------------------------------------
    looks = dict(chrome=(steel, 16000), reflector=(paint('reflector', (.9, .9, .9), .05, 1.0), 900), black=(paint('black', (.028, .027, .027), .42), 9000), seats=(paint('seats', (.17, .012, .012), .72), 4400), floor=(paint('floor', (.12, .075, .045), .8), 1600), glass=(paint('glass', (.55, .66, .66), .03, 0, .16), 5200), lens=(paint('lens', (.95, .97, 1), .03, 0, .22), 300), amber=(paint('amber', (.62, .20, .015), .16, glow=(.5, .14, .0)), 500), bulb=(paint('bulb', (1, .95, .85), .3, glow=(1, .86, .62)), 700))
    for k, (m, most) in looks.items():
        for o in groups[k]: o.data.materials.clear(); o.data.materials.append(m)
        o = lighter(join(groups[k], k), most); o.hide_render = False
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.6); done.append(o)
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get()); X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); m = bmesh.new(); l = m.loops.layers.uv.new('UVMap')
    sign(m, l, Vector((.325, -3.835, 3.10)), X * .098, Z * .195, (556, 14, 764, 196)); sign(m, l, Vector((-.135, -3.835, 3.10)), X * .285, Z * .195, (24, 14, 488, 200)); sign(m, l, Vector((0, -3.862, 2.775)), X * .42, Z * .055, (20, 200, 492, 230)); sign(m, l, Vector((-.02, -4.128, .555)), X * .25, Z * .068, (10, 246, 502, 330))
    sign(m, l, Vector((0, 3.985, 3.07)), -X * .41, Z * .14, (24, 14, 488, 200)); sign(m, l, Vector((-.02, 3.995, 2.79)), -X * .44, Z * .045, (20, 200, 492, 230)); sign(m, l, Vector((-.5, 3.995, .615)), -X * .14, Z * .10, (556, 14, 764, 196))
    for sx, uv, uv2 in ((1, (4, 350, 1020, 550), (4, 776, 508, 1016)), (-1, (4, 562, 1020, 762), (516, 776, 1020, 1016))):
        hit = [tree.ray_cast(Vector((sx * 3, y_, z_)), Vector((-sx, 0, 0)))[0] for y_ in (-2.3, -1, .4) for z_ in (2.60, 2.90)]; print('side', sx, [round(h.x, 3) if h else None for h in hit]); x_ = max(abs(h.x) for h in hit if h) + .012; sign(m, l, Vector((sx * x_, -.95, 2.755)), Y * sx * 1.02, Z * .185, uv); sign(m, l, Vector((sx * 1.136, 3.08, 3.02)), Y * sx * .44, Z * .20, uv2)
    done.append(mesh_of('words', m, pictured('words', 'words.png'))); done += doors(paint('door-red', RED, .26), looks['glass'][0], rubber, steel)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in done]; bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB', {o.name: len(o.data.polygons) for o in done})


main()
