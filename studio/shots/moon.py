"""The Moon, for the fourth page of the space book: a valley between rounded mountains, the lander that brought everybody, and the Earth in a black
sky. Metres; the camera stands at the origin and looks along +y.
python3 studio/shots/moon.py <out> <width> <height> <samples> [--plate|--near|--around] [--crop=left,right,bottom,top]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
from kit import *  # noqa: F403

EYE = 1.15
PLATE = dict(left=-54, right=54, bottom=-40, top=36)
#: Which way the sun is: to the right and a little behind the reader, low, so that every pebble throws a shadow.
SUN, HIGH = math.radians(107), math.radians(20)
#: Where people walk and drive it is level: the middle, and how far that goes.
STAGE = (0.2, 6.6, 6.2, 4.3)
#: A few craters that have a part in the story: x, y, radius.
CRATERS = ((-2.05, 4.05, .62), (.66, 3.55, .46), (3.2, 3.55, .48), (-4.6, 8.6, 1.5), (5.9, 9.4, 1.9), (1.2, 12.8, 2.6), (-1.1, 19, 4.2), (-13, 17, 6.5), (15, 24, 8))


def crater(d, r, fresh=1.0):
    """How high the ground is at a distance from the middle of a crater."""
    u = d / r; bowl = np.where(u < 1, (u ** 2 - 1) * .34, 0); rim = np.exp(-((u - 1.02) / np.where(u < 1, .16, .42)) ** 2) * .085; return (bowl + rim) * r * fresh


def rough(n, step, seed, first, last, fall=1.0):
    """Hills of every size, the small ones lower than the large ones."""
    r = np.random.default_rng(seed); out = np.zeros((n, n)); size = first
    while size > last:
        k = max(4, int(n * step / size) + 3); g = nd.zoom(r.standard_normal((k, k)), (n / (k - 3) + 1e-6), order=3)[:n + 8, :n + 8]; o = r.integers(0, 8, 2); g = g[o[0] % max(1, g.shape[0] - n + 1):, o[1] % max(1, g.shape[1] - n + 1):][:n, :n]
        out[:g.shape[0], :g.shape[1]] += g * size ** fall; size /= 2.03
    return out


def field(name, x0, y0, n, step, high, mat, hole=None):
    """A piece of ground from a table of heights."""
    x, y = x0 + np.arange(n) * step, y0 + np.arange(n) * step; X, Y = np.meshgrid(x, y); v = np.stack([X.ravel(), Y.ravel(), high.ravel()], 1).astype(np.float32); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    if hole: mx, my = X[:-1, :-1].ravel() + step / 2, Y[:-1, :-1].ravel() + step / 2; f = f[~((mx > hole[0]) & (mx < hole[1]) & (my > hole[2]) & (my < hole[3]))]
    me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(len(f) * 4); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f)) * 4); me.polygons.foreach_set('loop_total', np.full(len(f), 4)); me.update(); me.validate(); me.materials.append(mat); me.shade_smooth()
    return link(bpy.data.objects.new(name, me))


@cache
def regolith(size=1.0):
    """Dust as fine as flour, with grit in it. A scan of an imitation of the ground there, and a little of our own."""
    n = Nodes('regolith'); p = pictures(n, 'moon_01', 3.2 * size); q = pictures(n, 'moon_dusted_01', 2.3 * size); at = n.place(); by = n.noise(at, .5 / size, 5, .55, (.4, .62)); fine = n.noise(at, 46 / size, 8, .72); grit = n.noise(at, 11 / size, 6, .66)
    c = n.mix(by, p['Diffuse'], q['Diffuse']); g = n.new('RGBToBW'); n.link(c, g.inputs[0]); k = n.maths('ADD', n.maths('MULTIPLY', g.outputs[0], .56), .080); k = n.maths('MULTIPLY', k, n.ramp(n.noise(at, .13 / size, 5, .6), .25, .75, .80, 1.18)); t = n.new('CombineColor'); [n.link(n.maths('MULTIPLY', k, m), t.inputs[i]) for i, m in enumerate((1.03, 1.0, .955))]
    b = n.new('Bump'); b.inputs['Strength'].default_value = .85; b.inputs['Distance'].default_value = .010 * size; n.link(n.maths('ADD', n.maths('MULTIPLY', fine, .5), grit), b.inputs['Height']); n.link(p['normal'], b.inputs['Normal'])
    return n.set(colour=t.outputs[0], rough=1.0, normal=b.outputs[0], spec=.0)


def stage(x, y):
    """1 where it is level, 0 far from there."""
    u = np.sqrt(((x - STAGE[0]) / STAGE[2]) ** 2 + ((y - STAGE[1]) / STAGE[3]) ** 2); t = np.clip((1.55 - u) / .55, 0, 1); return t * t * (3 - 2 * t)


def ground():
    r = np.random.default_rng(21); n, step, x0, y0 = 1180, .055, -32.4, -6.0; X, Y = np.meshgrid(x0 + np.arange(n) * step, y0 + np.arange(n) * step); level = stage(X, Y)
    h = rough(n, step, 1, 26, 3, 1.0) * .020 * (1 - level); h += rough(n, step, 2, 2.2, .16, 1.0) * .010 * (.35 + .65 * (1 - level))
    # Craters of every size: ten times as many whenever they are a third as large.
    for lo, hi, many in ((1.0, 2.6, 26), (.42, 1.0, 150), (.17, .42, 760), (.075, .17, 2600)):
        for _ in range(many):
            a = lo * (hi / lo) ** (r.uniform() ** 2.0); x, y = r.uniform(x0, x0 + n * step), r.uniform(y0, y0 + n * step); s = stage(x, y)
            if s > .4 and a > .13: continue
            i0, i1, j0, j1 = (int(np.clip(v, 0, n)) for v in ((y - 2.6 * a - y0) / step, (y + 2.6 * a - y0) / step + 1, (x - 2.6 * a - x0) / step, (x + 2.6 * a - x0) / step + 1))
            if i1 > i0 and j1 > j0: d = np.hypot(X[i0:i1, j0:j1] - x, Y[i0:i1, j0:j1] - y); h[i0:i1, j0:j1] += crater(d, a, r.uniform(.25, .9))
    for x, y, a in CRATERS: h += crater(np.hypot(X - x, Y - y), a, .95)
    # What people left behind: rows of footprints, and the tracks of the buggy.
    def press(px, py, turn, long, wide, deep, bars=0):
        i0, i1, j0, j1 = (int(np.clip(v, 0, n)) for v in ((py - .4 - y0) / step, (py + .4 - y0) / step + 1, (px - .4 - x0) / step, (px + .4 - x0) / step + 1)); u, w = X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py; a, b = u * math.sin(turn) + w * math.cos(turn), u * math.cos(turn) - w * math.sin(turn); e = np.maximum(np.abs(a) / long, np.abs(b) / wide); h[i0:i1, j0:j1] += np.where(e < 1, -deep, 0) + np.exp(-((e - 1.18) / .22) ** 2) * deep * .5
    for x, y, turn, count in ((-6.2, 16.5, 2.6, 13), (-5.6, 16.6, 2.9, 12), (2.2, 11.5, 4.1, 12), (4.8, 6.0, 5.2, 9)):
        for k in range(count): s = 1 if k % 2 else -1; press(x + math.sin(turn) * k * .52 + math.cos(turn) * .13 * s, y + math.cos(turn) * k * .52 - math.sin(turn) * .13 * s, turn, .16, .07, .026)
    for t in np.linspace(0, 1, 900):
        x, y = 9.5 - 11.5 * t + 2.2 * math.sin(t * 5), 9.6 + 1.3 * math.sin(t * 6 + .6) + 7 * t ** 3; turn = math.atan2(-11.5 + 11 * math.cos(t * 5), 7.8 * math.cos(t * 6 + .6) + 21 * t * t)
        for s in (-.92, .92): px, py = x + math.cos(turn) * s, y - math.sin(turn) * s; i, j = int((py - y0) / step), int((px - x0) / step); 0 < i < n - 2 and 0 < j < n - 2 and h.__setitem__((slice(i - 1, i + 2), slice(j - 1, j + 2)), np.minimum(h[i - 1:i + 2, j - 1:j + 2], h[i, j] * .0 - .018 * (.9 + .1 * math.sin(t * 900))))
    h = nd.gaussian_filter(h, .55); field('close', x0, y0, n, step, h, regolith())
    global HEIGHT; HEIGHT = lambda x, y: float(h[int(np.clip((y - y0) / step, 0, n - 1)), int(np.clip((x - x0) / step, 0, n - 1))])
    # Further off, and then the mountains: no wind and no water ever gave them an edge.
    m, big = 900, 2.4; bx, by = -m * big / 2, -60; X, Y = np.meshgrid(bx + np.arange(m) * big, by + np.arange(m) * big); far = np.clip((np.hypot(X, Y - 20) - 34) / 90, 0, 1); g = rough(m, big, 5, 420, 12, 1.0) * .030 * far
    for _ in range(420):
        a = 5 * (r.uniform(.05, 1) ** -.75); a = min(a, 95); x, y = r.uniform(bx, bx + m * big), r.uniform(by, by + m * big)
        if math.hypot(x, y - 20) < a * 1.6 + 36: continue
        i0, i1, j0, j1 = (int(np.clip(v, 0, m)) for v in ((y - 2.6 * a - by) / big, (y + 2.6 * a - by) / big + 1, (x - 2.6 * a - bx) / big, (x + 2.6 * a - bx) / big + 1)); d = np.hypot(X[i0:i1, j0:j1] - x, Y[i0:i1, j0:j1] - y); g[i0:i1, j0:j1] += crater(d, a, r.uniform(.2, .75))
    field('further', bx, by, m, big, g - .02 - .25 * (1 - far), regolith(7.0), hole=(x0 + .6, x0 + n * step - .6, y0 + .6, y0 + n * step - .6))
    m, big = 640, 24.0; bx, by = -m * big / 2, 300; X, Y = np.meshgrid(bx + np.arange(m) * big, by + np.arange(m) * big); g = np.zeros((m, m))
    for x, y, wide, deep, tall in ((-2700, 5200, 1500, 1700, 1150), (-900, 7600, 1500, 1500, 820), (1500, 8800, 1900, 1700, 760), (3300, 5600, 1500, 1800, 1300), (5400, 6800, 1900, 2400, 1500), (-5200, 6300, 1900, 2300, 1420), (450, 9800, 1300, 1200, 980)):
        u = np.sqrt(((X - x) / wide) ** 2 + ((Y - y) / deep) ** 2); g = np.maximum(g, tall * np.exp(-(u / .62) ** 2.3))
    g = nd.gaussian_filter(g, 3) * (1 + rough(m, big, 7, 2600, 90, 1.0) * .00018) + rough(m, big, 8, 900, 60, 1.0) * .022 * np.clip(g / 240, .12, 1)
    field('mountains', bx, by, m, big, g - 9 - 60 * np.clip((Y.min() + 900 - Y) / 900, 0, 1), regolith(60.0))


def rocks():
    kinds = []
    for k in ('01', '02', '03', '05', '07'):
        for o in bring(f'moon_rock_{k}'):
            o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); v = np.array([q.co[:] for q in o.data.vertices]); s = (v.max(0) - v.min(0)).max(); o.data.transform(Matrix.Scale(1 / s, 4) @ Matrix.Translation(-Vector((v.max(0) + v.min(0)) / 2))); n = Nodes('rock'); at = n.place(); o.data.materials.clear(); o.data.materials.append(n.set(colour=n.mix(n.noise(at, 5, 8, .65, (.35, .7)), (.17, .162, .15), (.105, .10, .094)), rough=1, spec=.1, normal=n.bump(n.noise(at, 22, 9, .7), .7, .02))); kinds.append(o)
    r = np.random.default_rng(33); places, sizes = [], []
    for lo, hi, many, near in ((.03, .10, 1500, 1), (.10, .3, 240, 0), (.3, .9, 46, 0), (.9, 2.6, 9, 0)):
        for _ in range(many):
            s = lo * (hi / lo) ** (r.uniform() ** 1.7); y = r.uniform(2.0, 52) if near else r.uniform(4, 54); x = r.uniform(-1, 1) * min(30, 3 + y)
            if stage(x, y) > (.98 if s < .055 else .02) or (abs(x + 9.5) < 6 and abs(y - 25) < 7 and s > .3): continue
            places.append((x, y, HEIGHT(x, y) + s * .10)); sizes.append(s)
    strew(kinds, places, sizes, 4)
    for x, y, s, a in ((-2.95, 4.75, .72, .6), (-1.15, 3.25, .20, 2), (4.5, 4.4, .46, 1.2), (-6.4, 6.4, 1.5, 3), (8.3, 7.6, 1.2, 4), (6.9, 13, 2.2, 5)):
        o = link(kinds[int(a * 7) % len(kinds)].copy()); o.location = (x, y, HEIGHT(x, y) + s * .16); o.scale = (s,) * 3; o.rotation_euler = (a, a * 2, a * 3)
    for o in kinds: o.hide_render = True


def lander(at, turn):
    """The real one, scanned where it stands in a museum, and stood on the Moon again."""
    root = bpy.data.objects.new('lander', None); link(root); parts = bring('m-lander')
    for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    # Without the floor, the rocks and the wall that are round it in the museum.
    mid, floor, k = Vector((1.14, -30.97, 0)), -21.57, 7.0 / 4.02
    for o in parts:
        m = bmesh.new(); m.from_mesh(o.data); gone = []
        for q in m.verts:
            x, y, z = q.co.x - mid.x, q.co.y - mid.y, q.co.z - floor; far = math.hypot(x, y)
            if z < .085 or far > 2.95 or (z < .55 and far > 2.0 and min(abs(x), abs(y)) < 1.15): gone.append(q)
        bmesh.ops.delete(m, geom=gone, context='VERTS'); m.to_mesh(o.data); m.free(); o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-mid.x, -mid.y, -floor - .10))); o.parent = root
    root.location = at; root.rotation_euler.z = turn; return root


def earth():
    """The photograph that the crew of Apollo 17 took of it, much larger than one would see it from there."""
    f = next((FOUND / 'earth').glob('*.jpg')); far = 9000; up, side, r = math.radians(22.5), math.radians(-12), math.radians(4.3) * far; at = Vector((math.sin(side) * math.cos(up), math.cos(side) * math.cos(up), math.sin(up))) * far
    m = bmesh.new(); bmesh.ops.create_circle(m, cap_ends=True, segments=128, radius=r); uv = m.loops.layers.uv.new('UVMap')
    for q in m.faces:
        for l in q.loops: l[uv].uv = (.5 + l.vert.co.x / r / 2 * EARTH[2], .5 + l.vert.co.y / r / 2 * EARTH[2])
    n = Nodes('earth'); i = n.new('TexImage'); i.image = bpy.data.images.load(str(f)); e = n.new('Emission'); n.link(i.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.35; n.link(e.outputs[0], n.out.inputs[0]); o = mesh_of('earth', m, n.m); o.location = at; o.rotation_euler = (-at).to_track_quat('Z', 'Y').to_euler(); o.visible_diffuse = o.visible_glossy = o.visible_shadow = False


EARTH = (0, 0, .984)


def flag(at):
    """Our own, with a rod along its top, because there is no wind."""
    steel = painted('pole', (.6, .6, .6), .35, metal=1); rods('pole', [(Vector((0, 0, -.2)), Vector((0, 0, 2.15)), .028), (Vector((0, 0, 2.12)), Vector((1.24, 0, 2.12)), .02)], steel).location = at; m = bmesh.new(); nx, nz = 70, 44; g = [[m.verts.new((x * 1.2 / nx + .02, .030 * math.sin(x * .34 + z * .12) * (.4 + x / nx) + .02 * math.sin(z * .4 + x * .1), 2.11 - z * .78 / nz - .02 * math.sin(x * .3) * z / nz)) for x in range(nx + 1)] for z in range(nz + 1)]; uv = m.loops.layers.uv.new('UVMap')
    for z in range(nz):
        for x in range(nx):
            for l, (a, b) in zip(m.faces.new((g[z][x], g[z][x + 1], g[z + 1][x + 1], g[z + 1][x])).loops, ((x, z), (x + 1, z), (x + 1, z + 1), (x, z + 1))): l[uv].uv = (a / nx, 1 - b / nz)
    from PIL import Image, ImageDraw
    k = 4; i = Image.new('RGB', (512 * k, 332 * k), (28, 44, 104)); d = ImageDraw.Draw(i); c = lambda *q: [v * k for v in q]; r = np.random.default_rng(5)
    for _ in range(26): x, y, s = r.uniform(12, 500), r.uniform(12, 320), r.uniform(1.4, 3.4); d.ellipse(c(x - s, y - s, x + s, y + s), (240, 236, 220))
    d.polygon(c(256, 34, 292, 110, 292, 214, 220, 214, 220, 110), (240, 236, 226)); d.polygon(c(220, 160, 182, 236, 220, 214), (214, 66, 44)); d.polygon(c(292, 160, 330, 236, 292, 214), (214, 66, 44)); d.ellipse(c(238, 104, 274, 140), (60, 130, 200), (214, 66, 44), 5 * k); d.polygon(c(232, 218, 256, 300, 280, 218), (250, 176, 50)); f = Path(bpy.app.tempdir) / 'flag.png'; i.resize((512, 332), Image.LANCZOS).save(f)
    n = Nodes('flag'); t = n.new('TexImage'); t.image = bpy.data.images.load(str(f)); t.image.pack(); o = mesh_of('flag', m, n.set(colour=t.outputs[0], rough=.7)); o.location = at; o.data.shade_smooth(); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .002; o.rotation_euler.z = bpy.data.objects['pole'].rotation_euler.z = math.radians(-14)


def site():
    start(); s = bpy.context.scene; w = bpy.data.worlds.new('black'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); s.cycles.max_bounces = 5
    sunlight(SUN, HIGH, 13.5, (1, .965, .91), wide=.53); ground(); rocks(); lander((-9.4, 25.5, HEIGHT(-9.4, 25.5) - .06), math.radians(88)); flag((-4.4, 19.5, HEIGHT(-4.4, 19.5))); earth()


if __name__ == '__main__':
    out, width, height, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--near', '--around')), 'look'); site(); s = bpy.context.scene
    if what == 'look': crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None); l, r, b, t = (float(q) for q in crop.split(',')) if crop else (0, 0, -19, 27); view((0, 0, EYE), top=t, bottom=b, width=width, height=height, **({'across': (l, r)} if crop else {}))
    elif what == 'around': L.all_round((0, 5.6, 1.3), width, height); bpy.data.objects['earth'].visible_glossy = True
    else: L.all_round((0, 0, EYE), width, height, **PLATE)
    if what == 'near':
        s.render.film_transparent = True
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name in ('mountains', 'earth', 'further'): o.hide_render = True
    shoot(out, samples)
