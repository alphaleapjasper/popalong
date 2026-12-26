"""A building site at the edge of the old town, for the third page of the bus book: earth with the tracks of machines in it, a trench that has to be
filled, a house that is half built, and a crane. Metres; the camera stands at the origin and looks along +y. src/film/works.ts has the same numbers.
python3 studio/shots/works.py <out> <width> <height> <samples> [--plate|--pool|--around] [--crop=left,right,bottom,top]
[--only=left,right,bottom,top] draws a part of the plate again: call it patch.exr, and print.py puts it into the plate"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
import town as T  # noqa: E402
from kit import *  # noqa: F403

EYE = 2.1
PLATE = dict(left=-58, right=58, bottom=-38, top=46)
SUN, HIGH = math.radians(-128), math.radians(38)
#: The trench: left, right, near, far, and how deep.
TRENCH = (-1.75, .75, 5.10, 6.85, 2.3)
#: Where the digger stands, in a wide picture and in a tall one, and where the heap of earth is, which is alive.
DIGGER, HEAP = ((4.3, 14.4), (3.2, 17.6)), ((0, 18.3), (-.9, 20.6))
#: Where rain is still standing: across, ahead, how long and how wide.
POOLS = ((1.9, 9.6, 1.5, .42), (-3.3, 9.0, 1.1, .30), (-.2, 13.4, 1.7, .36), (7.4, 10.4, 1.6, .5), (-7.6, 14.5, 2.0, .5), (2.4, 21.5, 2.2, .5))
DAMP = (.115, .078, .046)


def bend(*points, step=.05):
    """A road through some points, as many points close together."""
    p = np.array(points, float); p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(np.linalg.norm(c - b) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def turn(x, y, r, to):
    """The way of the dump truck: from its place it goes right round a corner, until it looks at the trench."""
    a = np.linspace(0, math.pi / 2, 12); return [(x - 14, y + 1.6), (x - 7, y + .4), (x - 3, y), (x, y), *((x + r * math.sin(q), y - r + r * math.cos(q)) for q in a[1:]), (x + r, to)]


#: Who has driven here: the middle of the road, half the distance between its two tracks, half the width of one, how far apart the marks are, and how deep.
ROADS = ((bend(*turn(-3.4, 11.9, 2.9, 7.6)), .65, .15, .17, .072), (bend((-2.1, 12.4), (-1.2, 11.3), (-.65, 9.6), (-.5, 7.6)), .65, .15, .17, .045), (bend((-9, 16), (-3, 14.7), (4, 13.2), (11, 10.0), (20, 6)), .65, .15, .17, .060), (bend((4, 7.6), (2.6, 8.7), (2.2, 10.8), (4.6, 12.0), (12, 12.6)), .65, .15, .17, .050),
         (bend((22, 20), (12, 16.5), (4.3, 14.4), (3.4, 14.05)), .98, .29, .128, .085), (bend((21, 24), (12, 19.6), (3.2, 17.6), (2.2, 17.2)), .98, .29, .128, .070), (bend((-16, 21), (-6, 20.5), (0, 23.5), (9, 27)), .98, .29, .128, .062))


def rough(x, y, seed=0):
    """Hills and lumps of every size, as a sum of waves that do not repeat."""
    r = np.random.default_rng(seed); h = np.zeros_like(x)
    for k in range(26): f = .25 * 1.30 ** k; a = r.uniform(0, 6.283); h += np.sin((x * math.cos(a) + y * math.sin(a)) * f + r.uniform(0, 6.283) + 1.2 * np.sin((y * math.cos(a) - x * math.sin(a)) * f * .7 + k)) * .060 / f ** .82 * (.55 if f < .7 else 1)
    return h


def earth():
    """The ground, finest where it is nearest: a fan of points round the camera."""
    a = np.radians(np.linspace(-84, 84, 1500)); d = np.concatenate([np.geomspace(1.2, 34, 760), np.geomspace(34.5, 90, 60)]); A, D = np.meshgrid(a, d); x, y = np.sin(A) * D, np.cos(A) * D; h = rough(x, y) * .55 * np.clip((D - 2) / 6, .35, 1); flat = h.shape; marks = np.zeros(flat)
    for road, half, wide, lug, deep in ROADS:
        tree = cKDTree(road); far, i = tree.query(np.stack([x.ravel(), y.ravel()], 1), workers=-1, distance_upper_bound=half + wide + .5); on = np.isfinite(far); i = i[on]; way = np.gradient(road, axis=0); way /= np.linalg.norm(way, axis=1)[:, None]; q = np.stack([x.ravel()[on], y.ravel()[on]], 1) - road[i]; side = q[:, 0] * way[i, 1] - q[:, 1] * way[i, 0]; along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(road, axis=0), axis=1))][i] + (q * way[i]).sum(1)
        u = np.abs(side) - half; inn = np.clip((wide + .02 - np.abs(u)) / .05, 0, 1); rim = np.exp(-((np.abs(u) - wide - .05) / .05) ** 2); worn = .55 + .45 * np.sin(along * .9 + 1.3 * np.sin(along * .31)); slant = along + (np.abs(u) * .9 if lug > .15 else 0) * np.sign(side); tread = np.clip(np.sin(slant / lug * 2 * math.pi) * 2.2, -1, 1); add = -deep * inn * (1 + .30 * tread) * worn + deep * .42 * rim * worn
        old = h.ravel(); keep = old[on]; old[on] = keep * (1 - inn * .75) + add; m = marks.ravel(); m[on] = np.maximum(m[on], inn * worn)
    for px, py, w, q in POOLS: r = np.hypot((x - px) / w, (y - py) / q); h = h * np.clip(r, .25, 1) - .055 * np.exp(-(r / .95) ** 4)
    # Earth that was thrown out of the trench lies along its sides.
    l, r_, n, f, _ = TRENCH; out = np.maximum(np.maximum(l - x, x - r_), np.maximum(n - y, y - f)); h += .10 * np.exp(-((out - .30) / .22) ** 2) * ((x < l) | (x > r_)) * np.clip((y - n + .3) / .4, 0, 1) * np.clip((f + .3 - y) / .4, 0, 1); h = np.where((out < .25) & (y > f), h * .3, h)
    v = np.stack([x.ravel(), y.ravel(), h.ravel()], 1).astype(np.float32); i = np.arange(v.shape[0]).reshape(flat); f_ = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); hole = (out < 0).ravel(); f_ = f_[~hole[f_].any(1)]
    me = bpy.data.meshes.new('earth'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(len(f_) * 4); me.loops.foreach_set('vertex_index', f_.ravel().astype(np.int32)); me.polygons.add(len(f_)); me.polygons.foreach_set('loop_start', np.arange(0, len(f_) * 4, 4, dtype=np.int32)); me.update(calc_edges=True); w = me.attributes.new('driven', 'FLOAT', 'POINT'); w.data.foreach_set('value', marks.ravel().astype(np.float32)); me.shade_smooth(); me.materials.append(soil('soil', True)); link(bpy.data.objects.new('earth', me)); [plane('all', *q, scan('leafy_grass', 3.2, tint=(.9, .95, .6)), -.30) for q in ((-600, 600, -600, 1.6), (-600, 600, 60, 600), (-600, -8, 1.6, 60), (8, 600, 1.6, 60))]


def soil(name, wet=False, tint=(1.75, 1.32, .92)):
    """Clay with stones in it. It is darker where it is damp, and in the deepest places there is still some water."""
    n = Nodes(name); p, q, s = pictures(n, 'brown_mud_03', 2.3, tint), pictures(n, 'gravelly_sand', 2.0, (.80, .74, .66)), pictures(n, 'dry_mud_field_001', 1.5, (1.15, .90, .66)); at = n.place(); c = n.mix(n.noise(at, .30, 7, .62, (.44, .62)), p['Diffuse'], n.mix(n.noise(at, .55, 6, .6, (.40, .60)), q['Diffuse'], s['Diffuse'])); g = n.new('NewGeometry'); z = n.new('SeparateXYZ'); n.link(g.outputs['Position'], z.inputs[0])
    if not wet: return n.set(colour=c, rough=.95, normal=n.bump(n.maths('ADD', p['Displacement'], n.maths('MULTIPLY', n.noise(at, 14, 8, .7), .3)), 1.0, .05), spec=.2)
    a = n.new('Attribute'); a.attribute_name = 'driven'; low = n.maths('ADD', z.outputs[2], n.maths('MULTIPLY', n.noise(at, 2.6, 5, .6), .05)); damp = n.maths('MAXIMUM', n.ramp(low, .012, -.030), n.maths('MULTIPLY', a.outputs['Fac'], .60)); damp = n.maths('MAXIMUM', damp, n.noise(at, .16, 5, .6, (.54, .70))); near = None
    for x, y, w, d in POOLS: m = n.new('Mapping'); m.vector_type = 'TEXTURE'; m.inputs['Location'].default_value = (x, y, 0); m.inputs['Scale'].default_value = (w, d, 1); t = n.new('TexCoord'); n.link(t.outputs['Object'], m.inputs[0]); r = n.new('VectorMath'); r.operation = 'LENGTH'; flat = n.new('VectorMath'); flat.operation = 'MULTIPLY'; flat.inputs[1].default_value = (1, 1, 0); n.link(m.outputs[0], flat.inputs[0]).link(flat.outputs[0], r.inputs[0]); near = r.outputs['Value'] if near is None else n.maths('MINIMUM', near, r.outputs['Value'])
    damp = n.maths('MAXIMUM', damp, n.ramp(near, 1.9, 1.0)); mud = n.mix(damp, c, n.mix(.60, c, (.030, .019, .011))); return n.set(colour=mud, rough=n.ramp(damp, 0, 1, .94, .44), normal=n.bump(n.maths('ADD', p['Displacement'], n.maths('MULTIPLY', n.noise(at, 16, 8, .7), .25)), .85, .035), spec=.35)


def pools():
    """Brown water in the dips."""
    n = Nodes('puddle'); at = n.place(); m = n.set(colour=(.055, .036, .021), rough=.025, normal=n.bump(n.noise(at, 5, 3, .5), .015, .01), spec=.55)
    for x, y, w, d in POOLS: plane('puddle', x - w * 1.5, x + w * 1.5, y - d * 1.5, y + d * 1.5, m, -.036)


def timber(name, along=False, tint=(1.0, .82, .60), size=.9):
    """Sawn wood, with the grain along each board, and every board from another part of the tree."""
    n = Nodes(name); at = n.new('TexCoord'); o = n.new('SeparateXYZ'); n.link(at.outputs['Object'], o.inputs[0]); x, y, z = o.outputs; own = n.maths('MULTIPLY', n.new('ObjectInfo').outputs['Random'], 7.0); c = n.new('CombineXYZ'); across = n.maths('ADD', n.maths('ADD', y, z) if along else n.maths('ADD', x, y), own); [n.link(q, c.inputs[k]) for k, q in enumerate((across, x, x) if along else (across, across, z))]; scale = n.new('VectorMath'); scale.operation = 'SCALE'; scale.inputs['Scale'].default_value = 1 / size; n.link(c.outputs[0], scale.inputs[0]); out = {}
    for part, space in (('Diffuse', 'sRGB'), ('Displacement', 'Non-Color')): i = n.new('TexImage'); i.image = bpy.data.images.load(str(next(FOUND.glob(f'rough_wood/{part}.*'))), check_existing=True); i.image.colorspace_settings.name = space; i.projection, i.projection_blend = 'BOX', 0; n.link(scale.outputs[0], i.inputs[0]); out[part] = i.outputs[0]
    t = n.new('Mix'); t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'; t.inputs[0].default_value = 1; n.link(out['Diffuse'], t.inputs[6]); t.inputs[7].default_value = (*tint, 1); mud = n.maths('MULTIPLY', n.noise(n.place(), 1.7, 6, .6, (.48, .70)), .7); return n.set(colour=n.mix(mud, t.outputs[2], (.20, .125, .070)), rough=.9, normal=n.bump(out['Displacement'], .7, .008), spec=.25)


def trench():
    """Its walls are held by planks, and a beam at its edge stops the wheels of whoever comes to tip something into it."""
    l, r, n, f, deep = TRENCH; wood, lies, clay, rng = timber('planks'), timber('beams', True), soil('clay', tint=(1.5, 1.05, .70)), np.random.default_rng(5); box('bottom', ((l + r) / 2, (n + f) / 2, -deep - .1), (r - l + 1, f - n + 1, .2), clay)
    for a, b in (((l - .3, n - .3), (l, f + .3)), ((r, n - .3), (r + .3, f + .3)), ((l - .3, f), (r + .3, f + .3)), ((l - .3, n - .3), (r + .3, n))): box('side', ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -deep / 2 - .06), (b[0] - a[0], b[1] - a[1], deep), clay)
    def plank(at, size): o = box('plank', at, size, lies if size[0] > size[2] else wood); o.rotation_euler = (rng.normal() * .012, rng.normal() * .012, rng.normal() * .01); b = o.modifiers.new('b', 'BEVEL'); b.width = .006
    for x in np.arange(l + .12, r, .245): plank((x, f - .03, -1.0 + rng.uniform(-.05, .03)), (.225, .045, 2.25)) if rng.random() < .93 else None
    for y in np.arange(n + .12, f, .245): [plank((x, y, -1.0 + rng.uniform(-.06, .05)), (.045, .225, 2.3)) for x in (l + .03, r - .03)]
    for z in (-.42, -1.35): plank(((l + r) / 2, f - .11, z), (r - l - .1, .11, .16)); [plank((x, (n + f) / 2, z), (.11, f - n - .1, .16)) for x in (l + .11, r - .11)]
    beam = box('beam', ((l + r) / 2 + .04, f + .24, .085), (2.36, .22, .20), lies); beam.rotation_euler.z = .012; b = beam.modifiers.new('b', 'BEVEL'); b.width, b.segments = .014, 2
    rods('pegs', [(Vector((x, f + .10, -.1)), Vector((x, f + .10, .34)), .03) for x in (l + .35, r - .3)], weathered((.10, .09, .085), .5)); lamp = painted('cone', (.62, .11, .02), .5)
    for x, y in ((l - .42, n + .35), (l - .50, f + .40)):  # Cones.
        m = bmesh.new(); bmesh.ops.create_cone(m, segments=28, radius1=.125, radius2=.022, depth=.50, cap_ends=True, matrix=Matrix.Translation((x, y, .30))); mesh_of('cone', m, lamp).data.shade_smooth(); box('foot', (x, y, .035), (.34, .34, .035), painted('rubber', (.03, .03, .03), .8)); m = bmesh.new(); bmesh.ops.create_cone(m, segments=28, radius1=.090, radius2=.066, depth=.115, cap_ends=False, matrix=Matrix.Translation((x, y, .34))); mesh_of('band', m, painted('white', (.70, .70, .68), .35))


def bricks(x, y, turn_, rows=8, k=1.0):
    """A pallet of bricks. Somebody has already taken some off the top."""
    rng = np.random.default_rng(int(abs(x * 31 + y * 17))); root = link(bpy.data.objects.new('stack', None)); red = Nodes('brick'); at = red.place(); tone = red.new('ObjectInfo'); mat = red.set(colour=red.mix(tone.outputs['Random'], (.25, .072, .040), (.40, .145, .080)), rough=.88, normal=red.bump(red.noise(at, 26, 8, .7), .4, .006)); m = bmesh.new(); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Diagonal((.215, .1025, .065, 1))); base = mesh_of('one', m, mat); b = base.modifiers.new('b', 'BEVEL'); b.width = .004; base.location = (0, 0, -300)
    for z in range(rows):
        for i in range(5):
            for j in range(10):
                if z >= rows - 2 and rng.random() < (.35 if z == rows - 2 else .75) and i + j * .5 > 3: continue
                o = link(bpy.data.objects.new('one', base.data)); o.location = ((i - 2) * .2185 + rng.normal() * .002, (j - 4.5) * .106 + rng.normal() * .0015, .155 + z * .0665 + .033); o.rotation_euler.z = rng.normal() * .012; o.parent = root
    wood = scan('rough_wood', 1.0, tint=(1.1, .9, .7))
    for j in np.linspace(-.48, .48, 6): o = box('slat', (0, j, .125), (1.12, .12, .022), wood); o.parent = root
    for i in (-.48, 0, .48): o = box('block', (i, 0, .06), (.10, 1.08, .10), wood); o.parent = root
    root.location = (x, y, 0); root.rotation_euler.z = turn_; root.scale = (k,) * 3


def wall(name, a, b, high, holes, mat, thick=.29, top=None):
    """A wall between two places, with openings in it: left, right, bottom and top of each. `top` says how high it already is, along it."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); long = (b - a).length; way = (b - a).normalized(); xs = sorted({0, long, *(q for h in holes for q in h[:2]), *np.arange(0, long, .9)}); m = bmesh.new(); face = Matrix((( way.x, -way.y, 0, a.x), (way.y, way.x, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    for l, r in zip(xs, xs[1:]):
        if r - l < .01: continue
        mid = (l + r) / 2; full = high if top is None else top(mid); z = [0.0]
        for _, _, z0, z1 in sorted((h for h in holes if h[0] < mid < h[1]), key=lambda h: h[2]): z += [min(z0, full), min(z1, full)]
        z.append(full)
        for z0, z1 in zip(z[::2], z[1::2]):
            if z1 - z0 > .01: bmesh.ops.create_cube(m, size=1, matrix=face @ Matrix.Translation((mid, thick / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((r - l + .002, thick, z1 - z0, 1)))
    return mesh_of(name, m, mat)


def laid(name='laid', size=1.35, tint=(1.12, .98, .90)):
    n = Nodes(name); out = {}
    for part, space in (('Diffuse', 'sRGB'), ('Displacement', 'Non-Color')): i = n.new('TexImage'); i.image = bpy.data.images.load(str(next(FOUND.glob(f'red_brick_03/{part}.*'))), check_existing=True); i.image.colorspace_settings.name = space; i.projection, i.projection_blend = 'BOX', 0; n.link(n.place(1 / size), i.inputs[0]); out[part] = i.outputs[0]
    at = n.place(); t = n.new('Mix'); t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'; t.inputs[0].default_value = 1; n.link(out['Diffuse'], t.inputs[6]); t.inputs[7].default_value = (*tint, 1); pale = n.noise(n.place((.8, .8, .25)), 1.0, 7, .6, (.52, .78)); return n.set(colour=n.mix(n.maths('MULTIPLY', pale, .45), t.outputs[2], (.44, .39, .34)), rough=.9, normal=n.bump(out['Displacement'], .9, .012), spec=.25)


def shell():
    """The house that is being built. Its walls grow from left to right, and there is a scaffold in front of them."""
    x0, x1, y0, y1 = -18.5, -7.6, 23.0, 30.5; red, grey = laid(), weathered_concrete(1.0); steps = lambda x: 5.55 if x < 3.4 else 5.55 - .30 * math.floor((x - 3.4) / .45) if x < 7.4 else 2.95 + (.30 if x < 8.6 else 0); holes = [(1.2, 2.5, .95, 2.25), (3.6, 4.7, 0, 2.2), (6.0, 7.3, .95, 2.25), (8.7, 10.0, .95, 2.25), (1.2, 2.5, 3.85, 5.1), (3.55, 4.75, 3.85, 5.1)]
    wall('front', (x0, y0), (x1, y0), 5.5, holes, red, top=steps); wall('side', (x1, y0), (x1, y1), 5, [(2.6, 4.0, .95, 2.25)], red, top=lambda q: 2.95 if q > 1.1 else 3.25); wall('back', (x0, y1), (x1, y1), 5.5, [(2, 3.4, .95, 2.25), (7, 8.4, .95, 2.25), (2, 3.4, 3.85, 5.1)], red, top=lambda q: 5.5 if q < 5 else 2.95); wall('left', (x0 + .29, y0), (x0 + .29, y1), 5.5, [], red)
    box('floor', ((x0 + x1) / 2 - 1.6, (y0 + y1) / 2, 2.86), (x1 - x0 - 3.4, y1 - y0 - .3, .18), grey); box('slab', ((x0 + x1) / 2, (y0 + y1) / 2, .02), (x1 - x0 + .8, y1 - y0 + .8, .22), grey)
    for l, r, _, z in holes: box('lintel', (x0 + (l + r) / 2, y0 + .13, z + .10), (r - l + .42, .315, .20), grey); box('sill', (x0 + (l + r) / 2, y0 + .10, _ - .03), (r - l + .16, .42, .06), grey) if _ > .1 else None
    wood = scan('rough_wood', 1.3, tint=(1.15, .92, .62)); rods('joists', [(Vector((x, y0 + .2, 5.62)), Vector((x, y1, 5.62)), .10) for x in np.arange(x0 + .5, x0 + 3.6, .45)], wood)
    # Two of the trusses of its roof are already up.
    for y in (y0 + .4, y0 + 1.3, y0 + 2.2, y0 + 3.1): c = (x0 + 1.9, 7.55); rods('truss', [(Vector((x0 - .3, y, 5.60)), Vector((c[0], y, c[1])), .10), (Vector((x0 + 4.1, y, 5.60)), Vector((c[0], y, c[1])), .10), (Vector((x0 - .3, y, 5.66)), Vector((x0 + 4.1, y, 5.66)), .09), (Vector((c[0], y, 5.6)), Vector((c[0], y, c[1])), .07)], wood)
    pole, board = weathered((.40, .41, .42), .30), timber('boards', True, (1.25, 1.02, .74)); bars = []; xs = np.linspace(x0 - .3, x1 + .3, 7); near, back = y0 - 1.35, y0 - .30
    for x in xs: top = 6.9 if x < x0 + 6 else 4.6; bars += [(Vector((x, near, 0)), Vector((x, near, top)), .05), (Vector((x, back, 0)), Vector((x, back, top)), .05), *((Vector((x, near, z)), Vector((x, back, z)), .05) for z in (1.95, 3.95, 5.85) if z < top)]
    for z in (1.95, 2.95, 3.95, 4.9, 5.85, 6.8): r = x1 + .5 if z < 4.6 else xs[3] + .3; bars += [(Vector((x0 - .5, near, z)), Vector((r, near, z)), .05), (Vector((x0 - .5, back, z)), Vector((r, back, z)), .05)] if z in (1.95, 3.95, 5.85) else [(Vector((x0 - .5, near, z)), Vector((r, near, z)), .05)]
    for i in (0, 2, 4): bars.append((Vector((xs[i], near - .05, .1)), Vector((xs[i + 1], near - .05, 3.95)), .05))
    rods('scaffold', bars, pole); rng = np.random.default_rng(2)
    for z, r in ((2.0, x1 + .5), (4.0, xs[4]), (5.9, xs[3])):
        for y in np.linspace(near + .12, back - .12, 4): x = x0 - .5; [box('board', ((x + (k + .5) * (r - x) / 3) + rng.normal() * .04, y + rng.normal() * .008, z + .02 + rng.uniform(0, .008)), ((r - x) / 3 + .1, .225, .038), board) for k in range(3)]
        box('toe', ((x0 - .5 + r) / 2, near + .02, z + .13), (r - x0 + .5, .035, .17), board)
    ladder = T.models('ladder_sectioned_01', 4.4); ladder.location = (x1 - 1.5, near - .75, 0); ladder.rotation_euler = (math.radians(-13), 0, .1)


def sign():
    """What is going to be here. The words and the picture on it are ours."""
    from PIL import Image, ImageDraw, ImageFont
    w, h, k = 1000, 620, 2; i = Image.new('RGB', (w * k, h * k), (236, 232, 220)); d = ImageDraw.Draw(i); font = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', z * k); q = lambda *p: [a * k for a in p]
    d.rectangle(q(0, 0, w, h * .30), fill=(26, 92, 112)); d.text((w * k / 2, 60 * k), 'COMING SOON', font=font(62), fill=(255, 255, 255), anchor='mm'); d.text((w * k / 2, 134 * k), 'A new playground for everyone', font=font(41), fill=(255, 214, 92), anchor='mm'); d.rectangle(q(0, 500, w, h), fill=(104, 158, 74)); d.rectangle(q(0, 186, w, 500), fill=(168, 210, 226)); d.ellipse(q(812, 208, 900, 296), fill=(252, 208, 84))
    d.line(q(250, 300, 470, 520), fill=(214, 48, 40), width=34 * k); [d.line(q(236, y, 160, y), fill=(120, 74, 40), width=10 * k) for y in range(330, 520, 36)]; [d.line(q(x, 290, x, 530), fill=(120, 74, 40), width=14 * k) for x in (160, 238)]; d.line(q(560, 290, 850, 290), fill=(70, 80, 96), width=14 * k); [d.line(q(x, 290, x + s, 530), fill=(70, 80, 96), width=12 * k) for x, s in ((564, -40), (564, 40), (846, -40), (846, 40))]
    for x in (650, 760): d.line(q(x, 292, x + 24, 452), fill=(60, 60, 60), width=5 * k); d.line(q(x + 40, 292, x + 64, 452), fill=(60, 60, 60), width=5 * k); d.rectangle(q(x + 14, 450, x + 74, 464), fill=(214, 48, 40))
    d.rectangle(q(0, 0, w - 1, h - 1), outline=(60, 62, 64), width=8 * k); f = Path(bpy.app.tempdir) / 'soon.png'; i.resize((1500, 930), Image.LANCZOS).save(f); n = Nodes('soon'); t = n.new('TexImage'); t.image = bpy.data.images.load(str(f)); t.image.pack(); grime = n.noise(n.place((1.5, 1.5, .5)), 1.0, 7, .6, (.50, .80)); m = n.set(colour=n.mix(n.maths('MULTIPLY', grime, .35), t.outputs[0], (.20, .16, .12)), rough=.45)
    b = bmesh.new(); l = b.loops.layers.uv.new('UVMap'); x, y, z, a, c = -3.0, HOARD - .10, 1.45, 1.95, 1.21; p = [b.verts.new(v) for v in ((x - a, y, z), (x + a, y, z), (x + a, y, z + c * 2), (x - a, y, z + c * 2))]; g = b.faces.new(p)
    for o, uv in zip(g.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): o[l].uv = uv
    mesh_of('soon', b, m); wood = scan('rough_wood', 1.3, tint=(.9, .75, .55)); [box('post', (x + s, y + .09, 1.9), (.10, .10, 3.95), wood) for s in (-1.7, 1.7)]


#: How far away the boards are that stand round the site.
HOARD = 33.0


def hoarding():
    rng = np.random.default_rng(9); colours = [painted(f'board{i}', c, .62) for i, c in enumerate(((.060, .170, .200), (.066, .180, .205), (.055, .155, .19)))]; wood = scan('rough_wood', 1.3, tint=(.8, .66, .5)); x = -62.0
    while x < 62: box('hoard', (x + .61, HOARD + rng.normal() * .012, 1.12), (1.205, .03, 2.15 + rng.uniform(-.02, .03)), colours[rng.integers(3)]); x += 1.22
    box('rail', (0, HOARD - .04, 2.23), (124, .09, .05), timber('rail', True, (.8, .66, .5))); sign()


def crane(x, y, high=36, reach=30, turn_=math.radians(200)):
    """A tower crane, as thin and tall as they are."""
    paint = weathered((.62, .33, .035), .08); bars = []; w = .8; n = int(high / 1.6)
    c = [Vector((a * w, b * w, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; up = lambda v, z: v + Vector((0, 0, z))
    for i in range(n):
        z0, z1 = high * i / n, high * (i + 1) / n
        for a, b in zip(c, c[1:] + c[:1]): bars += [(up(a, z0), up(a, z1), .15), (up(a, z0), up(b, z0), .07), (up(a, z0), up(b, z1), .07) if i % 2 else (up(b, z0), up(a, z1), .07)]
    tall = 1.5; m = int(reach / 1.7)
    for i in range(-6, m):
        a0, a1 = i * 1.7, (i + 1) * 1.7; z = high + 1.6; k = lambda q: max(.55, 1 - .4 * max(0, q) / reach)
        for s in (-.65, .65): bars += [(Vector((a0, s, z)), Vector((a1, s, z)), .11), (Vector((a0, s, z)), Vector(((a0 + a1) / 2, 0, z + tall * k(a0))), .06), (Vector((a1, s, z)), Vector(((a0 + a1) / 2, 0, z + tall * k(a0))), .06)]
        bars += [(Vector((a0, -.65, z)), Vector((a0, .65, z)), .06), (Vector(((a0 + a1) / 2, 0, z + tall * k(a0))), Vector(((a0 + a1) / 2 + 1.7, 0, z + tall * k(a1))), .11)]
    top = Vector((0, 0, high + 8.5)); bars += [(Vector((a, b, high + 1.6)), top, .14) for a, b in ((-.6, -.6), (.6, -.6), (.6, .6), (-.6, .6))] + [(top, Vector((q, 0, high + 1.6 + tall * .8)), .05) for q in (reach * .42, reach * .85, -9)]
    hook = reach * .62; bars += [(Vector((hook + s, 0, high + 1.6)), Vector((hook + s * .4, 0, high - 13)), .03) for s in (-.3, .3)]; o = rods('crane', bars, paint); o.location = (x, y, 0); o.rotation_euler.z = turn_; r = link(bpy.data.objects.new('top', None))
    for q in (box('weight', (-9.2, 0, high + .5), (2.4, 1.0, 2.2), weathered_concrete()), box('cabin', (1.5, -1.25, high + .5), (1.7, 1.2, 1.9), painted('cabin', (.55, .56, .55), .35)), box('pane', (2.1, -1.25, high + .7), (.6, 1.22, 1.1), painted('pane', (.03, .05, .06), .08)), box('hook', (hook, 0, high - 13.4), (.5, .3, .8), paint)): q.parent = r
    r.location = o.location; r.rotation_euler.z = turn_


def lump(i):
    """A clod of earth, as big as 1."""
    m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=2, radius=1); r = np.random.default_rng(i); w = r.normal(size=(9, 3)); w /= np.linalg.norm(w, axis=1)[:, None]; cut = r.uniform(.55, .92, 9)
    for v in m.verts: q = np.array(v.co); k = 1 / max(1e-6, float(np.max((w @ q) / cut)) if (w @ q).max() > 0 else 1); v.co *= min(1, k) * (1 + .05 * math.sin(q[0] * 9 + i) * math.sin(q[1] * 11)); v.co.z *= .72
    me = bpy.data.meshes.new(f'lump{i}'); m.to_mesh(me); m.free(); me.materials.append(soil('clods', tint=(1.9, 1.42, .98))); return bpy.data.objects.new(f'lump{i}', me)


def clutter():
    """What lies about on a building site."""
    bricks(-5.05, 8.9, .20); bricks(-6.6, 9.9, -.10, 9); bricks(-7.4, 18.6, .35, 9); bricks(-5.4, 19.8, .1, 7); bricks(8.2, 21.5, .5, 9)
    clay, rust, rng = weathered_concrete(.8), weathered((.20, .10, .06), .8), np.random.default_rng(12)
    for x, y, z, t in ((9.0, 25.0, .52, .10), (10.15, 25.1, .52, .10), (11.3, 25.2, .52, .10), (9.6, 25.05, 1.48, .10), (10.75, 25.15, 1.48, .10)):  # Concrete pipes, on top of one another.
        m = bmesh.new(); n = 48; s = [[m.verts.new((math.cos(a) * r, q, math.sin(a) * r)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] for r, q in ((.40, -1.2), (.52, -1.2), (.52, 1.2), (.40, 1.2))]; [m.faces.new((s[k][i], s[k][(i + 1) % n], s[(k + 1) % 4][(i + 1) % n], s[(k + 1) % 4][i])) for k in range(4) for i in range(n)]; bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('pipe', m, clay); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.7); o.location, o.rotation_euler.z = (x, y, z), t
    rods('steel', [(Vector((-3.2 + q[0], 24.0 + q[1], .12 + q[2])), Vector((2.8 + q[0] + q[3], 24.3 + q[1], .12 + q[2])), .018) for q in np.stack([rng.uniform(-.2, .2, 60), rng.uniform(-.35, .35, 60), rng.uniform(0, .16, 60), rng.uniform(-.3, .3, 60)], 1)], rust); wood = timber('sawn', True, (1.45, 1.14, .74))
    for i in range(5):
        for j in range(6): o = box('timber', (-10.2 + rng.normal() * .05, 17.0 + j * .175, .16 + i * .105), (3.6, .16, .095), wood); o.rotation_euler.z = .12 + rng.normal() * .006
    bag = T.models('cement_bag', None); T.far_away(bag); [T.again(bag, x, y, z, turn=t) for x, y, z, t in ((3.62, 6.75, 0, .3), (3.66, 6.72, .13, -.2), (3.60, 6.78, .26, .5), (4.30, 6.45, 0, 1.2), (-6.2, 12.6, 0, .4))]
    barrier = T.models('concrete_road_barrier', .85); T.far_away(barrier); [T.again(barrier, x, y, 0, turn=t) for x, y, t in ((6.6, 28.4, 0), (4.4, 28.5, .04), (13.4, 28.2, -.06), (15.8, 28.0, 0))]; can = T.models('metal_jerrycan', .48); T.far_away(can); [T.again(can, x, y, 0, turn=t) for x, y, t in ((8.2, 14.4, .4), (8.55, 14.7, 1.3))]; chest = T.models('metal_tool_chest', .62); T.again(chest, -7.9, 11.6, 0, turn=.5); T.far_away(chest); bucket = T.models('wooden_bucket_01', .34); T.far_away(bucket); T.again(bucket, 3.2, 7.35, 0, turn=.6)
    # Sand for the mixer, with a shovel in it.
    m = bmesh.new(); bmesh.ops.create_grid(m, x_segments=90, y_segments=90, size=1.25)
    for v in m.verts: r = math.hypot(v.co.x, v.co.y * 1.12); g = float(rough(np.array(v.co.x * 2.2 + 9), np.array(v.co.y * 2.2), 3)); v.co.z = max(-.05, .62 - r * .66 + .05 * math.exp(-(r / .2) ** 2) * -1 + g * .22 * min(1, r * 2)) - .01
    o = mesh_of('sand', m, scan('gravelly_sand', 1.1, tint=(1.35, 1.12, .82))); o.data.shade_smooth(); o.location = (4.55, 8.2, 0); steel = weathered((.25, .25, .26), .25); rods('shovel', [(Vector((4.32, 8.0, .42)), Vector((3.98, 7.72, 1.36)), .032), (Vector((3.90, 7.78, 1.36)), Vector((4.05, 7.66, 1.38)), .030)], wood); s = box('blade', (4.40, 8.06, .32), (.20, .02, .28), steel); s.rotation_euler = (.42, .2, .7)
    lamp = T.models('lamp-victorian', 4.6); T.far_away(lamp); [T.again(lamp, x, 38, 0) for x in (-26, -9, 8, 24)]; r = np.random.default_rng(4); stone = [f'namaqualand_boulder_0{i}' for i in (3, 5)]; rocks = [T.models(n, .22) for n in stone]; [T.far_away(o) for o in rocks]
    for _ in range(46): x, y = r.uniform(-11, 11), r.uniform(4, 27); T.again(rocks[r.integers(2)], x, y, -.05, turn=r.uniform(0, 6), k=r.uniform(.18, .75)) if not (TRENCH[0] - .5 < x < TRENCH[1] + .5 and y < 8.5) and abs(x + .5) > 1.4 else None
    lumps = [lump(i) for i in range(6)]; n = 9000; a, d = np.radians(r.uniform(-62, 62, n)), 3.4 * (30 / 3.4) ** r.random(n); x, y = np.sin(a) * d, np.cos(a) * d; keep = ~((x > TRENCH[0] - .1) & (x < TRENCH[1] + .1) & (y > TRENCH[2] - .1) & (y < TRENCH[3] + .1)); strew(lumps, np.stack([x, y, np.full(n, .0)], 1)[keep], (.007 + .034 * r.random(n) ** 3.6)[keep], 6)
    n = 1500; x = r.uniform(-34, 34, n); y = np.where(r.random(n) < .72, HOARD - .2 - r.exponential(1.1, n), r.uniform(12, 30, n)); keep = (np.abs(x) > 6.5) | (y > 30.5); strew([_clump(f'weed{i}', 40, .62, .26, q, i) for i, q in enumerate(((.10, .13, .035), (.075, .10, .03), (.15, .14, .05)))], np.stack([x, y, np.full(n, -.03)], 1)[keep], r.uniform(.35, 1.1, n)[keep], 5)


def beyond():
    """The old town on the other side of the boards."""
    known = {n: T.house(n) for n in ('h-nivelles2', 'h-troyes3', 'h-brussels', 'h-dijon1', 'h-nivelles9', 'h-troyes4', 'h-york', 'h-troyes6', 'h-nivelles8', 'h-conwy', 'h-angers2')}; put = lambda n, x, y, t=0, k=1.0: T.again(known[n][0], x, y, -.1, turn=math.radians(t), k=k); plane('road', -90, 90, HOARD + 3, HOARD + 13, scan('cobblestone_floor_04', 2.2), -.02); x = -46.0
    for n in ('h-troyes6', 'h-brussels', 'h-nivelles2', 'h-york', 'h-dijon1', 'h-conwy', 'h-troyes3', 'h-nivelles9', 'h-angers2', 'h-troyes4', 'h-nivelles8', 'h-brussels', 'h-troyes6', 'h-dijon1', 'h-nivelles2', 'h-york', 'h-troyes3', 'h-nivelles9'): w = known[n][1]; x += w / 2; put(n, x, 46 + .010 * x * x * (1 if abs(x) > 12 else 0)); x += w / 2 + .05
    for n, x, y in (('h-dijon1', -20, 72), ('h-troyes4', -33, 74), ('h-york', 27, 76), ('h-brussels', 41, 74), ('h-troyes3', 9, 80)): put(n, x, y)
    church = T.house('church-fagnolle')[0]; church.location = (-5, 128, 0); church.scale = (1.5,) * 3; church.rotation_euler.z = math.radians(-14)
    for r_, _, _ in known.values(): T.far_away(r_)
    kinds = [T.models('tree_small_02', 6.4), T.models('jacaranda_tree', 8.5), T.models('island_tree_02', 7.5)]; [T.far_away(k) for k in kinds]; r = np.random.default_rng(8)
    for x, y, k, t in ((-24, 36.5, 0, .4), (-14.5, 37, 1, 2), (13, 36.6, 0, 3), (3.4, 36.8, 0, 1.2), (25, 36.6, 1, 4), (-37, 37, 1, 5), (38, 37, 0, 1.0), (19, 36.8, 2, 2.2)): T.again(kinds[k], x, y, 0, turn=t, k=r.uniform(.85, 1.15))
    for _ in range(46): x, y = r.uniform(-110, 110), r.uniform(90, 190); T.again(kinds[r.integers(3)], x, y, 0, turn=r.uniform(0, 6.28), k=r.uniform(1.0, 1.7)) if abs(x + 5) > 14 else None
    crane(17.5, 58)


def stand_ins():
    """The machines, only to see how much room they take."""
    made = Path(next((a[7:] for a in sys.argv if a.startswith('--made=')), '')); tall = '--tall' in sys.argv; i = int(tall)
    def put(name, x, y, t, keep=lambda o, up: True):
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(made / f'{name}.glb')); new = [o for o in bpy.data.objects if o not in before]; r = link(bpy.data.objects.new(name, None))
        for o in new:
            if o.parent is None: o.parent = r
            if 'ram' in o.name or o.name.split('-')[0] in ('end', 'low', 'top') or not keep(o, o.parent.name if o.parent else ''): o.hide_render = True
        r.location, r.rotation_euler.z = (x, y, 0), t; return r
    dx, dy = DIGGER[i]; hx, hy = HEAP[i]; put('digger', dx, dy, math.atan2(-2.6 - dx, dy - 12.0) + math.radians(-14)); p = ((-3.4, 11.9, math.radians(90)) if not tall else (-2.1, 12.4, math.radians(38))); put('dumper', *p); m = ((2.55, 6.0, math.radians(-52)) if not tall else (1.75, 8.3, math.radians(-52))); put('mixer', *m, keep=lambda o, up: 'barrow' not in up); a = m[2]; put('mixer', m[0] + .86 * math.sin(a), m[1] - .86 * math.cos(a), math.radians(25), keep=lambda o, up: 'barrow' in up)
    b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=160, y_segments=160, size=3.9)
    for v in b.verts: r = math.hypot(v.co.x, v.co.y * 1.15); v.co.z = max(-.05, 2.35 - r * .72 - .3 * math.exp(-(r / .5) ** 2) + float(rough(np.array(v.co.x + 40), np.array(v.co.y), 7)) * .9 * min(1, r))
    o = mesh_of('heap', b, soil('heap')); o.data.shade_smooth(); o.location = (hx, hy, 0)


def site():
    start(); earth(); pools(); trench(); shell(); hoarding(); clutter(); beyond(); sky(SKY, to_right=SUN, strength=1.15); sunlight(SUN, HIGH, 8.8, (1, .91, .78), wide=.6)


SKY = 'air_museum_playground/air_museum_playground_8k.exr'


if __name__ == '__main__':
    from kit import _clump  # noqa: F401
    out, width, height_, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--pool', '--around')), 'look'); site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: stand_ins()
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None)
        if crop: l, r, b, t = (float(q) for q in crop.split(',')); view((0, 0, EYE), top=t, bottom=b, width=width, height=height_, across=(l, r))
        else: view((0, 0, EYE), top=21, bottom=-20, width=width, height=height_)
    if what in ('plate', 'pool'): L.all_round((0, 0, EYE), width, height_, **PLATE)
    only = next((a[7:] for a in sys.argv if a.startswith('--only=')), None)
    if only:
        l, r, b, t = (float(q) for q in only.split(',')); q = s.render; w, h = PLATE['right'] - PLATE['left'], PLATE['top'] - PLATE['bottom']; q.use_border, q.use_crop_to_border = True, False
        q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = (l - PLATE['left']) / w, (r - PLATE['left']) / w, (b - PLATE['bottom']) / h, (t - PLATE['bottom']) / h
    if what == 'around': L.all_round((0, 11, 1.6), width, height_)
    if what == 'pool':  # White where water stands, and black everywhere else.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 1, 1, 1) if m.name.startswith('puddle') else (0, 0, 0, 1); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    shoot(out, samples)
