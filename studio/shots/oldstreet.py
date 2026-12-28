"""The street of the fire station, second try: an old brick station in the old town, on an evening after rain, for page 2 of the book about the fire engine.
The stones, the houses and the sky are real ones (studio/shots/harvest.py takes them out of the pictures of the bus and space books, where the scans were used);
the station is built brick by brick. X runs across the street towards the station, Y along it, away from us, in metres. The camera stands in the street at the
origin and looks WAY degrees to the right of Y; in the picture it looks along +y, as always. src/film/oldstreet.ts has the same numbers.
python3 studio/shots/oldstreet.py <out> <width> <height> <samples> --stuff=<harvest folder> [--plate|--around|--shine] [--crop=l,r,b,t] [--bare] [--sun=right,high] [--grey]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
from hall import ARG, beam, drum, glass, pipe, soft, steel  # noqa: E402
from kit import *  # noqa: F403

PLATE = dict(left=-58, right=58, bottom=-38, top=46)
WAY, EYE = 21.0, 1.35
SIDE, MID = 11.0, 20.0  # Where the front of the station is, and the middle of it along the street.
HALF, GATES, OPEN = 10.6, (-6.6, 0.0, 6.6), 2  # In the station's own direction: to the right as one looks at it, which is towards us.
GATE = (4.2, 3.9, .95)
KERB, LEFT = 7.4, -9.4
SUN = tuple(float(q) for q in (ARG('sun') or '-118,11').split(','))
POWER, TINT = 17.0, (1, .66, .38)
STUFF = Path(ARG('stuff') or Path(__file__).resolve().parents[2] / 'made/harvest')
#: Where rain is still standing: across, along, half as wide, half as long, how deep.
POOLS = ((-.7, 3.3, .62, .42, .030), (1.5, 5.4, 1.3, .62, .034), (-2.6, 6.2, 1.1, .8, .030), (4.6, 8.6, 1.5, 1.5, .034), (.4, 9.4, 1.7, .8, .030), (-4.2, 11.5, 1.8, 1.4, .034), (2.6, 14.5, 1.6, 2.0, .032), (6.6, 12.6, .7, 2.6, .036), (-1.4, 18, 2.2, 1.8, .034), (4.6, 21, 1.6, 2.6, .034), (-5.0, 24, 2.4, 2.6, .034), (1.5, 29, 2.2, 3.5, .036), (6.7, 25.5, .6, 3.2, .034), (-3, 37, 3, 3.6, .036))
rng = np.random.default_rng(11)


# --- the ground -----------------------------------------------------------------------------------


COBBLE, FLAG, SHIFT, CUT = 2.2, 1.7, .37, .767


def picture(name):
    """A picture from the harvest, as something Blender can lay on things."""
    f = STUFF / f'{name}.png'
    i = bpy.data.images.load(str(f), check_existing=True); return i


@cache
def relief(name): return np.load(STUFF / f'{name}_h.npy')


def look_up(h, u, v):
    from scipy.ndimage import map_coordinates
    n = len(h); return map_coordinates(h, [(1 - (v % 1)) * n - .5, (u % 1) * n - .5], order=1, mode='grid-wrap')


def lie(x, y):
    """How high the street lies, without its stones."""
    low = .010 * np.sin(x * .9 + 1.0) * np.sin(y * .55 + .4) + .007 * np.sin(x * 1.9 + y * 1.3) + .005 * np.sin(x * 3.1 - y * 2.3 + 2)
    z = .05 * (1 - ((x - (KERB + LEFT) / 2) / ((KERB - LEFT) / 2)) ** 2) + low
    for px, py, w, d, deep in POOLS: r = np.hypot((x - px) / w, (y - py) / d) + .10 * np.sin(x * 5 + y * 3) + .07 * np.sin(y * 7 - x * 4); z = z - (deep + .016) * np.exp(-r ** 2 * .9)
    return z


def dropped(y):
    """Where the kerb goes down, so that an engine can come out."""
    return np.max([1 / (1 + np.exp((np.abs(y - (MID - g)) - 2.9) * 5)) for g in GATES], axis=0)


def height(x, y):
    k = np.floor(y / COBBLE - CUT); stones = look_up(relief('cobble'), x / COBBLE + k * SHIFT, y / COBBLE) - .020
    walk = .105 - .085 * dropped(y) * np.clip((SIDE - x) / (SIDE - KERB), 0, 1); flags = look_up(relief('flags'), y / FLAG, x / FLAG) - .006
    right, left = x > KERB, x < LEFT
    return np.where(right, walk + flags, np.where(left, .105 + flags, lie(x, y) + stones)), right | left


def stones_look(name, where, size, wet, tint, grey, flags=False):
    n = Nodes(name); g = n.new('TexCoord'); s = n.new('SeparateXYZ'); n.link(g.outputs['Object'], s.inputs[0]); x, y = s.outputs[0], s.outputs[1]; j = n.new('CombineXYZ')
    if flags: n.link(n.maths('DIVIDE', y, size), j.inputs[0]).link(n.maths('DIVIDE', x, size), j.inputs[1])
    else: v = n.maths('DIVIDE', y, size); k = n.maths('FLOOR', n.maths('SUBTRACT', v, CUT)); n.link(n.maths('ADD', n.maths('DIVIDE', x, size), n.maths('MULTIPLY', k, SHIFT)), j.inputs[0]).link(v, j.inputs[1])
    def img(what, space): i = n.new('TexImage'); i.image = picture(what); i.image.colorspace_settings.name = space; i.interpolation = 'Cubic'; n.link(j.outputs[0], i.inputs[0]); return i.outputs[0]  # noqa: E306
    c = img(where + '_c', 'Non-Color'); h = img(where + '_h', 'Non-Color'); at = n.place(); hue = n.new('HueSaturation'); hue.inputs['Saturation'].default_value = grey; n.link(c, hue.inputs['Color']); m = n.new('Mix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1; n.link(hue.outputs[0], m.inputs[6]); m.inputs[7].default_value = (*(t * 2 for t in tint), 1); c = m.outputs[2]
    # Wheels have polished two tracks, dirt has gathered elsewhere, and it is wetter wherever it lies low.
    big = n.noise(at, .23, 6, .6, (.34, .68)); mid = n.noise(at, 1.3, 8, .66, (.34, .7)); c = n.mix(n.maths('MULTIPLY', mid, .45), c, n.mix(.62, c, (.030, .026, .020))); damp = n.maths('MULTIPLY', n.ramp(n.maths('ADD', big, n.maths('MULTIPLY', mid, .45)), .12, .85), wet); low = n.ramp(h, .62, .12); soak = n.maths('MAXIMUM', damp, n.maths('MULTIPLY', low, min(1, wet * 1.1)))
    c = n.mix(n.maths('MULTIPLY', low, .55), c, n.mix(.5, c, (.018, .016, .011))); c = n.mix(n.maths('MULTIPLY', soak, .62), c, (.006, .006, .006)); fine = n.noise(at, 48, 9, .80); pit = n.noise(at, 21, 9, .78, (.36, .66)); c = n.mix(n.maths('MULTIPLY', n.ramp(fine, .44, .64), .50), c, n.mix(.62, c, (.012, .010, .008))); c = n.mix(n.maths('MULTIPLY', n.ramp(fine, .50, .34), .30), c, (.34, .32, .28))
    rough = n.ramp(n.maths('ADD', soak, n.maths('MULTIPLY', n.maths('SUBTRACT', fine, .5), .35)), 0, 1, .80, .22)
    return n.set(colour=c, rough=rough, normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', fine, .8), n.maths('ADD', n.maths('MULTIPLY', pit, 1.1), n.maths('MULTIPLY', h, .5))), .62, .006), spec=.5)


@cache
def water():
    """Rain that stands between the stones: one sees them through it, and the sky on it."""
    n = Nodes('pool'); at = n.place(); t, g, m, f = n.new('BsdfTransparent'), n.new('BsdfGlossy'), n.new('MixShader'), n.new('Fresnel'); t.inputs[0].default_value = (.42, .40, .36, 1); g.inputs['Roughness'].default_value = .012; f.inputs[0].default_value = 1.36; b = n.bump(n.noise(at, 9, 4, .5), .012, .01); n.link(b, g.inputs['Normal']).link(b, f.inputs['Normal']).link(f.outputs[0], m.inputs[0]).link(t.outputs[0], m.inputs[1]).link(g.outputs[0], m.inputs[2]).link(m.outputs[0], n.out.inputs[0]); return n.m


def ground():
    """Every stone near us is really there. The net gets wider with the distance, just as one sees less of it."""
    a = np.radians(np.arange(-68, 68, .11) + WAY); r = 1.15 * np.exp(np.arange(0, math.log(46 / 1.15), .0042)); x, y = np.sin(a)[None] * r[:, None], np.cos(a)[None] * r[:, None]; z, side = height(x, y); n, m = x.shape; print('net', n, m)
    i = np.arange(n * m).reshape(n, m); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); kind = side[:-1, :-1].reshape(-1)
    me = bpy.data.meshes.new('ground'); me.vertices.add(n * m); me.vertices.foreach_set('co', np.stack([x, y, z], -1).astype(np.float32).ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.update(calc_edges=True)
    road, walk = stones_look('road', 'cobble', COBBLE, .52, (.185, .176, .160), .95), stones_look('walk', 'flags', FLAG, .70, (.165, .155, .140), .35, True); me.materials.append(road); me.materials.append(walk); me.polygons.foreach_set('material_index', kind.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); link(bpy.data.objects.new('ground', me))
    plane('far', -400, 400, -200, 500, road, -.075); plane('farwalk', KERB, SIDE + 1, 40, 60, walk, .10); plane('farleft', -60, LEFT, -20, 90, walk, .095); plane('hallfloor', SIDE, SIDE + 14, MID - 11, MID + 11, wet_floor(), .035)
    for px, py, w, d, deep in POOLS:  # Water finds its own level.
        m_ = bmesh.new(); bmesh.ops.create_circle(m_, cap_ends=True, segments=64, radius=1, matrix=Matrix.Translation((px, py, float(lie(np.array(px), np.array(py))) + deep * .60)) @ Matrix.Diagonal((w * 1.45, d * 1.45, 1, 1))); mesh_of('pool', m_, water())
    kerbs()


@cache
def wet_floor():
    n = Nodes('hallfloor'); at = n.place(); c = n.mix(n.noise(at, .8, 8, .65, (.35, .7)), (.13, .12, .105), (.075, .070, .062)); return n.set(colour=c, rough=n.noise(at, 1.1, 7, .6, (.3, .7)), normal=n.bump(n.noise(at, 30, 7), .1, .004))


@cache
def ashlar(name='ashlar', base=(.300, .262, .205), wet=0.0):
    """Stone that has been out in the weather for a hundred and thirty years. Every block has its own shade."""
    n = Nodes(name); at = n.place(); g = n.new('NewGeometry'); own = g.outputs['Random Per Island']; o = n.new('ObjectInfo'); own = n.maths('FRACT', n.maths('ADD', own, o.outputs['Random'])); w = n.new('TexCoord'); wp = n.new('Mapping'); wp.inputs['Scale'].default_value = (1, 1, 1); geo = n.new('NewGeometry'); pos = geo.outputs['Position']
    def noise(k, scale, d, ro, ramp): m = n.new('Mapping'); m.inputs['Scale'].default_value = scale; n.link(pos, m.inputs[0]); return n.noise(m.outputs[0], k, d, ro, ramp)  # noqa: E306
    c = n.mix(own, base, tuple(q * k for q, k in zip(base, (.62, .64, .68)))); c = n.mix(n.maths('MULTIPLY', noise(1.7, (1, 1, 1), 9, .68, (.35, .72)), .75), c, tuple(q * .36 for q in base)); c = n.mix(n.maths('MULTIPLY', noise(1.0, (2.6, 2.6, .20), 8, .66, (.40, .66)), .80), c, (.040, .035, .029)); c = n.mix(n.maths('MULTIPLY', noise(14, (1, 1, 1), 6, .7, (.60, .72)), .5), c, (.10, .09, .07)); s = n.new('SeparateXYZ'); n.link(pos, s.inputs[0]); foot = n.maths('MULTIPLY', n.ramp(n.maths('ADD', s.outputs[2], n.maths('MULTIPLY', noise(2.2, (1, 1, .5), 7, .65, (.2, .8)), .5)), 1.05, .25), .72); c = n.mix(foot, c, (.040, .040, .024))
    pits = noise(26, (1, 1, 1), 10, .78, (.30, .72)); chip = noise(6, (1, 1, 1), 10, .74, (.32, .60)); return n.set(colour=c, rough=n.ramp(foot, 0, 1, .86, .45), normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', pits, .6), chip), .75, .010), spec=.35)


def block(at, size, mat, turn=0.0, round_=.014, jitter=.003):
    """One dressed stone, no longer quite straight."""
    m = bmesh.new(); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Diagonal((*size, 1))); bmesh.ops.bevel(m, geom=m.edges[:], offset=min(round_, min(size) * .3), segments=2, profile=.6, affect='EDGES')
    for v in m.verts: v.co += Vector(rng.normal(0, jitter * .5, 3))
    o = mesh_of('block', m, mat); o.location = Vector(at) + Vector(rng.normal(0, jitter, 3)); o.rotation_euler.z = turn + rng.normal(0, .002); return o


def kerbs():
    mat = ashlar('kerb', (.23, .215, .19)); y = -8.0
    while y < 50:
        w = rng.uniform(.75, 1.2); drop = float(dropped(np.array(y + w / 2))); block((KERB, y + w / 2, .035 - .072 * drop), (.17, w - .014, .16), mat, round_=.022, jitter=.005); y += w
    y = -8.0
    while y < 90: w = rng.uniform(.75, 1.2); block((LEFT, y + w / 2, .035), (.17, w - .014, .16), mat, round_=.022, jitter=.005); y += w


# --- bricks ---------------------------------------------------------------------------------------


@cache
def brick_look():
    n = Nodes('bricks'); a = n.new('Attribute'); a.attribute_name = 'tint'; geo = n.new('NewGeometry'); pos = geo.outputs['Position']
    def noise(k, scale, d, ro, ramp): m = n.new('Mapping'); m.inputs['Scale'].default_value = scale; n.link(pos, m.inputs[0]); return n.noise(m.outputs[0], k, d, ro, ramp)  # noqa: E306
    c = n.mix(.22, a.outputs[0], (.075, .030, .018)); c = n.mix(n.maths('MULTIPLY', noise(38, (1, 1, 1), 8, .74, (.42, .74)), .55), c, n.mix(.7, c, (.030, .018, .014))); c = n.mix(n.maths('MULTIPLY', noise(21, (1, 1, 1), 7, .7, (.60, .74)), .45), c, (.34, .24, .17)); soot = n.maths('MULTIPLY', noise(.55, (1, 1, 1), 8, .66, (.36, .70)), .80); c = n.mix(soot, c, n.mix(.80, c, (.016, .013, .012))); run = noise(1.0, (3.4, 3.4, .16), 8, .68, (.50, .76)); c = n.mix(n.maths('MULTIPLY', run, .70), c, (.022, .019, .016)); lime = noise(1.0, (1.7, 1.7, .55), 8, .7, (.66, .80)); c = n.mix(n.maths('MULTIPLY', lime, .30), c, (.42, .38, .33)); s = n.new('SeparateXYZ'); n.link(pos, s.inputs[0]); foot = n.maths('MULTIPLY', n.ramp(n.maths('ADD', s.outputs[2], n.maths('MULTIPLY', noise(1.6, (1, 1, .6), 7, .65, (.2, .8)), .9)), 2.0, .5), .60); c = n.mix(foot, c, (.026, .024, .014)); c = n.mix(n.maths('MULTIPLY', n.ramp(s.outputs[2], 8.7, 9.6), .5), c, (.020, .017, .015))
    pits = noise(60, (1, 1, 1), 9, .78, (.28, .72)); lump = noise(17, (1, 1, 1), 8, .7, (.3, .7)); return n.set(colour=c, rough=n.ramp(foot, 0, .6, .84, .5), normal=n.bump(n.maths('ADD', pits, n.maths('MULTIPLY', lump, 1.2)), .8, .006), spec=.32)


@cache
def mortar():
    n = Nodes('mortar'); at = n.place(); c = n.mix(n.noise(at, 2.5, 8, .7, (.35, .7)), (.20, .18, .145), (.070, .060, .048)); return n.set(colour=c, rough=.95, normal=n.bump(n.noise(at, 70, 8, .75), .7, .005))


@cache
def shades():
    return np.load(STUFF / 'bricks.npy')


def brickwork(origin, u, out, long, z0, z1, holes=lambda a, z: np.zeros(a.shape, bool), seed=1):
    """A wall of single bricks, laid in the Flemish way: long, short, long, short. They stand a few millimetres out of the mortar, each a little differently."""
    r = np.random.default_rng(seed); high, gap = .0765, .0105; rows = int((z1 - z0) / high); L_, S_ = .218, .106; step = L_ + S_ + 2 * gap; A, Z, W = [], [], []
    for k in range(rows):
        n = int(long / step) + 2; s = (np.arange(n) * step - (step / 2 if k % 2 else 0)); A += [s + L_ / 2, s + L_ + gap + S_ / 2]; W += [np.full(n, L_), np.full(n, S_)]; Z += [np.full(n * 2, z0 + (k + .5) * high)]
    a, z, w = np.concatenate(A), np.concatenate(Z), np.concatenate(W); keep = (a - w / 2 > -.02) & (a + w / 2 < long + .02) & ~holes(a, z); a, z, w = a[keep], z[keep], w[keep]; n = len(a); u, out = np.array((*u, 0.0)), np.array((*out, 0.0)); up = np.array((0, 0, 1.0)); w = w + r.normal(0, .0025, n); h = high - gap + r.normal(0, .0022, n); far = .0075 + r.normal(0, .0026, n); tip = r.normal(0, .006, (n, 2)); ch = r.uniform(.003, .008, n); deep = r.uniform(0, 1, n) < .025; far = np.where(deep, -.006, far)
    c = np.array(origin)[None] + a[:, None] * u + z[:, None] * up; v = np.empty((n, 8, 3))
    for q, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        v[:, q] = c + (sx * w / 2)[:, None] * u + (sz * h / 2)[:, None] * up - .012 * out; v[:, q + 4] = c + (sx * (w / 2 - ch * r.uniform(.6, 1.6, n)))[:, None] * u + (sz * (h / 2 - ch * r.uniform(.6, 1.6, n)))[:, None] * up + (far + sx * tip[:, 0] * w / 2 + sz * tip[:, 1] * h)[:, None] * out
    turn = np.dot(np.cross(u, up), out) > 0; f0 = np.array(((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))); f0 = f0 if turn else f0[:, ::-1]; f = (np.arange(n)[:, None, None] * 8 + f0[None]).reshape(-1, 4)
    me = bpy.data.meshes.new('bricks'); me.from_pydata(v.reshape(-1, 3), [], f); pal = shades(); t = pal[r.integers(len(pal), size=n)] * r.uniform(.78, 1.2, (n, 1)); t = np.where(r.uniform(0, 1, (n, 1)) < .06, t * (.38, .45, .55), t); at = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.repeat(np.c_[t, np.ones(n)], 8, 0).astype(np.float32).ravel()); me.materials.append(brick_look()); return link(bpy.data.objects.new('bricks', me))


# --- the station ----------------------------------------------------------------------------------


TOP, WINDOWS = 9.7, tuple(-HALF + 1.55 + i * (2 * HALF - 3.1) / 7 for i in range(8))
SASH, LEVEL = (1.12, 2.05), 7.55


def gate_line(w, h, rise, out=0.0, many=40):
    r = (w * w / 4 + rise * rise) / (2 * rise); a = math.asin(w / 2 / r); return [(-w / 2 - out, 0), *(((r + out) * math.sin(t), h + rise - r + (r + out) * math.cos(t)) for t in np.linspace(-a, a, many)), (w / 2 + out, 0)]


def prism(name, line, y0, y1, mat):
    m = bmesh.new(); a = [m.verts.new((x, y0, z)) for x, z in line]; b = [m.verts.new((x, y1, z)) for x, z in line]; n = len(line); m.faces.new(a); m.faces.new(b[::-1]); [m.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n])) for i in range(n)]; bmesh.ops.recalc_face_normals(m, faces=m.faces); return mesh_of(name, m, mat)


@cache
def red_paint(name='gatepaint', colour=(.185, .0095, .0075)):
    """Thick old paint on wood: brush strokes, a grey bloom, dirt where hands and boots have been, and flakes that have come off."""
    n = Nodes(name); at = n.place(); geo = n.new('NewGeometry'); s = n.new('SeparateXYZ'); n.link(geo.outputs['Position'], s.inputs[0]); c = n.mix(n.noise(n.place((22, 22, .8)), 1.0, 6, .6, (.35, .7)), colour, tuple(q * .62 for q in colour)); c = n.mix(n.maths('MULTIPLY', n.noise(at, 1.3, 8, .65, (.42, .75)), .40), c, (.21, .060, .046)); c = n.mix(n.maths('MULTIPLY', n.noise(n.place((7, 7, .35)), 1.0, 8, .68, (.46, .72)), .62), c, (.026, .012, .010)); low = n.maths('MULTIPLY', n.ramp(n.maths('ADD', s.outputs[2], n.maths('MULTIPLY', n.noise(at, 2.4, 8, .7), 1.0)), 1.45, .55), .75); c = n.mix(low, c, (.030, .022, .016)); flake = n.maths('ADD', n.noise(n.place((9, 9, 2.6)), 1.0, 11, .76), n.maths('MULTIPLY', low, .10)); gone, edge = n.ramp(flake, .612, .624), n.ramp(flake, .580, .612); c = n.mix(n.maths('MULTIPLY', edge, .5), c, (.20, .12, .08)); c = n.mix(gone, c, n.mix(n.noise(n.place((60, 60, 3)), 1.0, 5), (.17, .125, .085), (.075, .055, .040)))
    return n.set(colour=c, rough=n.ramp(n.maths('ADD', n.maths('ADD', gone, low), n.maths('MULTIPLY', n.noise(at, 3, 7), .3)), 0, 1.2, .24, .85), normal=n.bump(n.maths('ADD', n.maths('MULTIPLY', gone, -1.2), n.maths('MULTIPLY', n.noise(n.place((45, 45, 1.2)), 1.0, 6, .6), .35)), .5, .003), coat=.25)


@cache
def old_glass(name='oldpane'):
    """Drawn glass: every pane hangs a little differently, so that each one shows another piece of the sky."""
    n = Nodes(name); at = n.place(); g, t, m, f = n.new('BsdfGlossy'), n.new('BsdfTransparent'), n.new('MixShader'), n.new('Fresnel'); f.inputs[0].default_value = 1.75; g.inputs['Roughness'].default_value = .02; t.inputs[0].default_value = (.62, .66, .62, 1); b = n.bump(n.noise(at, 5.5, 3, .5), .10, .02); n.link(b, g.inputs['Normal']).link(f.outputs[0], m.inputs[0]).link(t.outputs[0], m.inputs[1]).link(g.outputs[0], m.inputs[2]).link(m.outputs[0], n.out.inputs[0]); return n.m


def pane(x, y, z, w, h):
    m = bmesh.new(); m.faces.new([m.verts.new((sx * w / 2, 0, sz * h / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); o = mesh_of('pane', m, old_glass()); o.location = (x, y, z); o.rotation_euler = (rng.normal(0, .010), 0, rng.normal(0, .010)); return o


def window(x, y, z, w, h, frame, lit=0.0, curtain=True, cols=2, rows_=4):
    """A sash window, standing back in the wall, with a dark or a lit room behind it."""
    q = lambda name, at, size, mat=frame, r=.006: soft(box(name, at, size, mat), r)
    [q('jamb', (x + s * (w / 2 - .035), y, z), (.075, .10, h)) for s in (-1, 1)]; [q('rail', (x, y, z + s * (h / 2 - .04)), (w, .10, .085)) for s in (-1, 1)]; q('meet', (x, y - .02, z), (w - .1, .07, .055)); cw, ch = (w - .15) / cols, (h - .17) / rows_
    [q('bar', (x - w / 2 + .075 + cw * i, y - (.015 if j else -.02), z + (h / 4 if j else -h / 4)), (.026, .035, h / 2 - .05), frame, .004) for i in range(1, cols) for j in (0, 1)]; [q('bar', (x, y - (.015 if j * 2 >= rows_ else -.02), z - h / 2 + .085 + ch * j), (w - .12, .035, .026), frame, .004) for j in range(1, rows_) if j * 2 != rows_]
    [pane(x - w / 2 + .075 + cw * (i + .5), y - (.015 if j * 2 >= rows_ else -.02), z - h / 2 + .085 + ch * (j + .5), cw, ch) for i in range(cols) for j in range(rows_)]
    room = glowing(f'room{lit}', (1, .56, .24), lit) if lit else painted('room', (.022, .020, .018), .9); box('dark', (x, y + (.9 if lit else .6), z), (w * 1.6, .02, h * 1.3), room)
    if curtain:
        for s in (-1, 1):  # Cloth in folds.
            m = bmesh.new(); xs = np.linspace(0, w * (.30 + .1 * rng.uniform()), 40); f = .018 * np.sin(xs / xs[-1] * rng.uniform(26, 34)) + .008 * np.sin(xs * 90); a = [m.verts.new((x + s * (w / 2 - .05 - q_), y + .10 + g, z - h / 2)) for q_, g in zip(xs, f)]; b = [m.verts.new((x + s * (w / 2 - .05 - q_), y + .10 + g * .8, z + h / 2)) for q_, g in zip(xs, f)]; [m.faces.new((a[i], a[i + 1], b[i + 1], b[i])) for i in range(39)]; o = mesh_of('curtain', m, painted('linen', (.42, .38, .30), .9)); o.data.shade_smooth()


def leaf(at, turn, w, h, paint, iron):
    """One leaf of a gate: boards in a heavy frame, with small panes above."""
    p = []; q = lambda name, a, s, m=paint, r=.007: p.append(soft(box(name, a, s, m), r)); boards = 5; bw = (w - .02) / boards; [q('board', (-w / 2 + .01 + bw * (i + .5), .012 + rng.normal(0, .002), 1.35), (bw - .006, .035, 2.6), paint, .005) for i in range(boards)]; [q('stile', (s * (w / 2 - .07), -.018, h / 2), (.135, .05, h)) for s in (-1, 1)]; [q('leafrail', (0, -.020, z), (w - .02, .05, t)) for z, t in ((.14, .27), (1.42, .15), (2.62, .17), (h - .11, .21))]; a, b = 2.71, h - .22; cw, ch = (w - .28) / 2, (b - a) / 3; q('bar', (0, -.012, (a + b) / 2), (.034, .04, b - a), paint, .004); [q('bar', (0, -.012, a + ch * i), (w - .27, .04, .034), paint, .004) for i in (1, 2)]; p += [pane((i - .5) * cw, -.004, a + ch * (j + .5), cw, ch) for i in (0, 1) for j in range(3)]; p.append(box('behind', (0, .30, (a + b) / 2), (w * .98, .01, b - a), painted('room', (.022, .020, .018), .9))) if turn == 0 else None
    beam_ = box('brace', (0, -.018, .78), (.12, .03, 1.42), paint); beam_.rotation_euler.y = math.atan2(w - .3, 1.05); p.append(soft(beam_, .006)); [q('strap', (-.12, -.050, z), (w * .62, .010, .055), iron, .003) for z in (.36, 2.62, h - .11)]; m = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z'); bpy.context.view_layer.update()
    for o in p: o.matrix_world = m @ o.matrix_world


def lantern(at, power=60.0, r=.17, name='lamp'):
    """A round lamp of milky glass, with a light in it."""
    x, y, z = at; iron = steel('iron', (.022, .026, .026), .42); pipe('arm', [(x, 0, z + .28), (x, y * .5, z + .46), (x, y, z + .42), (x, y, z + .24)], .017, iron); drum('rose', (x, -.015, z + .28), .07, .03, iron, Matrix.Rotation(math.pi / 2, 3, 'X')); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=40, radius1=r * 1.55, radius2=.05, depth=.13); o = mesh_of('shade', m, iron); o.location = (x, y, z + .20); ball('globe', (x, y, z), r, glowing('globe', (1, .62, .30), 11.0)); l = bpy.data.lights.new(name, 'POINT'); l.energy, l.color, l.shadow_soft_size = power, (1, .60, .30), r; o = link(bpy.data.objects.new(name, l)); o.location = (x, y - .02, z - .05)


def station():
    trim, dark, paint = ashlar(), ashlar('foot', (.215, .205, .185)), red_paint(); iron, brass, cream = steel('iron', (.022, .026, .026), .42), painted('brass', (.62, .40, .14), .30, 1.0), red_paint('sashpaint', (.50, .46, .37)); w, h, rise = GATE; deep = 13.0
    line = gate_line(w, h, rise); xs, zs = np.array(line).T
    def open_(a, z, more=.17):  # noqa: E306
        x = a - HALF; hit = np.zeros(a.shape, bool)
        for g in GATES: d = np.abs(x - g); hit |= (d < w / 2 + more) & (z < np.interp(np.clip(x - g, -w / 2, w / 2), xs[1:-1], zs[1:-1]) + more * 1.05)
        for q in WINDOWS: hit |= (np.abs(x - q) < SASH[0] / 2 + .10) & (np.abs(z - LEVEL) < SASH[1] / 2 + .10)
        return hit | (z < .88) | ((z > 5.52) & (z < 6.04))
    brickwork((-HALF, 0, 0), (1, 0), (0, -1), 2 * HALF, 0, TOP, open_, 3); brickwork((HALF, 0, 0), (0, 1), (1, 0), deep, 0, TOP, seed=4); front = box('front', (0, .22, TOP / 2), (2 * HALF, .44, TOP), mortar())
    def cut(shape): shape.hide_render = True; q = front.modifiers.new('cut', 'BOOLEAN'); q.object, q.solver = shape, 'EXACT'  # noqa: E306
    for g in GATES: c = prism('cut', line, -.5, 1.0, trim); c.location.x = g; cut(c)
    for x in WINDOWS: cut(box('cut', (x, .2, LEVEL), (SASH[0] + .04, 1.2, SASH[1] + .04), trim))
    # Round each gate: stones like wedges, a larger one at the top, and jambs of long and short blocks.
    r_ = (w * w / 4 + rise * rise) / (2 * rise); a_ = math.asin(w / 2 / r_); zc = h + rise - r_
    for g in GATES:
        n = 13
        for i in range(n):
            t0, t1 = -a_ + 2 * a_ * i / n + .004, -a_ + 2 * a_ * (i + 1) / n - .004; key = i == n // 2; o = .50 if key else (.36 if i % 2 else .30); p = [(r_ * math.sin(t), zc + r_ * math.cos(t)) for t in np.linspace(t0, t1, 5)] + [((r_ + o) * math.sin(t), zc + (r_ + o) * math.cos(t)) for t in np.linspace(t1, t0, 5)]; q = prism('wedge', p, -.075 if key else -.045 + rng.normal(0, .003), .42, trim); q.location.x = g; soft(q, .010, 2)
        for s in (-1, 1):
            z, i = .02, 0
            while z < h - .05: hh = min(.36, h - z); bw = .40 if i % 2 else .27; block((g + s * (w / 2 + bw / 2 - .005), .19, z + hh / 2), (bw, .47, hh - .010), trim); z += hh; i += 1
            drum('guard', (g + s * (w / 2 + .13), -.30, .34), .115, .78, iron, None, 24); ball('guardtop', (g + s * (w / 2 + .13), -.30, .73), .118, iron)
    # Bands, sills, heads, a cornice with teeth, and the wall above it.
    def course(z, hh, y, out, each, mat=trim, a=-HALF, b=HALF, r=.014):  # noqa: E306
        x = a
        while x < b - .02: bw = min(each * rng.uniform(.8, 1.25), b - x); bw = b - x if b - x - bw < .25 else bw; block((x + bw / 2, y, z), (bw - .006, out, hh), mat, round_=r); x += bw
    course(5.78, .50, .06, .24, 1.35); course(6.07, .10, .0, .40, 1.5, r=.02); course(5.50, .07, .03, .32, 1.5)
    for x in WINDOWS:
        lit = {WINDOWS[2]: 1.6, WINDOWS[6]: 2.2, WINDOWS[7]: 1.3}.get(x, 0.0); window(x, .19, LEVEL, *SASH, cream, lit); block((x, -.02, LEVEL - SASH[1] / 2 - .06), (SASH[0] + .46, .34, .13), trim, round_=.02)
        for i in range(5): t = (i - 2) * .275; block((x + t, .05, LEVEL + SASH[1] / 2 + .17 + (.05 if i == 2 else 0)), (.262, .22, .33 + (.10 if i == 2 else 0)), trim)
        for s in (-1, 1): [block((x + s * (SASH[0] / 2 + (.085 if j % 2 else .055)), .07, LEVEL - SASH[1] / 2 + .17 + j * .342), (.17 if j % 2 else .11, .18, .332), trim) for j in range(6)]
    course(TOP + .06, .12, .05, .50, 1.4); [block((x, -.16, TOP + .20), (.13, .20, .15), trim, round_=.01) for x in np.arange(-HALF + .12, HALF, .29)]; course(TOP + .20, .16, .12, .40, 1.4); course(TOP + .37, .16, -.03, .74, 1.5, r=.03); brickwork((-HALF, .10, TOP + .45), (1, 0), (0, -1), 2 * HALF, 0, .70, seed=8); box('parapet', (0, .32, TOP + .8), (2 * HALF, .43, .72), mortar()); course(TOP + 1.22, .12, .30, .60, 1.2, r=.025)
    spans = [(-HALF, GATES[0] - w / 2 - .28), (GATES[0] + w / 2 + .28, GATES[1] - w / 2 - .28), (GATES[1] + w / 2 + .28, GATES[2] - w / 2 - .28), (GATES[2] + w / 2 + .28, HALF)]
    for a, b in spans: course(.24, .46, .10, .36, .95, dark, a, b, .02); course(.66, .36, .11, .32, .95, dark, a, b, .02); course(.88, .07, .08, .36, 1.1, dark, a, b, .02)
    # Its name, in letters of brass on the band.
    c = bpy.data.curves.new('name', 'FONT'); c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'); c.body = 'FIRE  STATION'; c.size, c.extrude, c.bevel_depth, c.align_x, c.align_y, c.space_character = .60, .026, .006, 'CENTER', 'CENTER', 1.30; c.materials.append(painted('gilt', (.72, .46, .15), .28, 1.0)); o = link(bpy.data.objects.new('name', c)); o.location = (0, -.095, 5.76); o.rotation_euler.x = math.pi / 2
    # The gates. The one next to us stands open.
    lw = w / 4
    for k, g in enumerate(GATES):
        hh = h - .02
        if k != OPEN: [leaf((g - w / 2 + lw * (i + .5), .30 + (.02 if i in (1, 2) else 0), .03), 0, lw - .010, hh, paint, iron) for i in range(4)]; [pipe('handle', [(g + s * .10, .24, 1.05), (g + s * .10, .19, 1.09), (g + s * .10, .19, 1.45), (g + s * .10, .24, 1.49)], .013, brass) for s in (-1, 1)]
        else:
            for s in (-1, 1): [leaf((g + s * (w / 2 + .05 + .085 * i), -.10 - lw / 2 - .02 * i, .03), s * math.radians(90 + 5 * i - 3), lw - .010, hh, paint, iron) for i in range(2)]
        if k != OPEN:  # A fan of glass above them.
            o = prism('fan', [(x, z) for x, z in line[1:-1]] + [], .33, .335, old_glass()); o.location.x = g; box('fandark', (g, .55, h + .4), (w, .02, 1.0), painted('room', (.022, .020, .018), .9)); soft(box('transom', (g, .28, h + .02), (w, .12, .11), paint), .008); [beam('spoke', (g, .32, h + .05), (g + math.sin(t) * 2.0, .32, h + .05 + math.cos(t) * (rise - .02)), .035, .045, paint) for t in np.linspace(-1.12, 1.12, 5)]
    for x in (-3.3, 3.3, 9.6): lantern((x, -.46, 4.55), 75)
    for x in (-HALF + .16, HALF - .16): pipe('downpipe', [(x, -.10, .35), (x, -.10, TOP - .4), (x, -.22, TOP - .1), (x, -.30, TOP + .25)], .055, iron); [box('clip', (x, -.06, z), (.17, .1, .05), iron) for z in np.arange(1.2, 9.3, 1.9)]; soft(box('hopper', (x, -.13, TOP - .35), (.26, .22, .26), iron), .02)
    inside(GATES[OPEN], deep, w); roof(deep, trim)


def inside(g, deep, w):
    """What one sees through the open gate: glazed bricks, coats on hooks, hoses on the wall, and warm lamps."""
    n = Nodes('glazed'); geo = n.new('NewGeometry'); s = n.new('SeparateXYZ'); tc = n.new('TexCoord'); n.link(tc.outputs['Object'], s.inputs[0]); j = n.new('CombineXYZ'); n.link(n.maths('ADD', s.outputs[0], s.outputs[1]), j.inputs[0]).link(s.outputs[2], j.inputs[1]); t = n.new('TexBrick'); n.link(j.outputs[0], t.inputs[0]); [setattr(t.inputs[k], 'default_value', v) for k, v in (('Scale', 1), ('Brick Width', .23), ('Row Height', .078), ('Mortar Size', .004))]; t.inputs['Color1'].default_value, t.inputs['Color2'].default_value, t.inputs['Mortar'].default_value = (.60, .53, .39, 1), (.50, .43, .31, 1), (.16, .13, .10, 1); green = n.ramp(s.outputs[2], -1.22, -1.23); c = n.mix(green, t.outputs[0], (.045, .105, .070)); c = n.mix(n.maths('MULTIPLY', t.outputs[1], .8), c, (.10, .08, .06)); at = n.place(); c = n.mix(n.maths('MULTIPLY', n.noise(at, 1.2, 8, .68, (.42, .74)), .5), c, (.09, .07, .05)); tile_ = n.set(colour=c, rough=n.ramp(n.noise(at, 4, 6), .3, .7, .10, .32), normal=n.bump(t.outputs[1], -.6, .006), coat=.3)
    [box('hallwall', (g + s_ * 3.0, deep / 2 + .44, 2.7), (.2, deep, 5.4), tile_) for s_ in (-1, 1)]; box('hallroof', (g, deep / 2 + .4, 5.35), (6.2, deep, .1), painted('ceiling', (.34, .30, .23), .9)); [soft(box('hallbeam', (g, y, 5.14), (6.0, .16, .34), painted('oldgreen', (.035, .070, .050), .5)), .01) for y in (2.4, 5.2, 8.0, 10.8)]; box('hallback', (g, deep + .3, 2.7), (6.2, .2, 5.4), tile_)
    for y in (2.0, 5.6, 9.4):  # Lamps like plates, on long rods.
        pipe('rod', [(g, y, 5.3), (g, y, 4.35)], .012, steel('iron', (.022, .026, .026), .42)); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=False, segments=48, radius1=.27, radius2=.06, depth=.16); o = mesh_of('plate', m, painted('enamel', (.05, .11, .08), .25)); o.location = (g, y, 4.30); ball('bulb', (g, y, 4.22), .075, glowing('bulb', (1, .66, .34), 160)); l = bpy.data.lights.new('hall', 'POINT'); l.energy, l.color, l.shadow_soft_size = 520, (1, .62, .33), .12; o = link(bpy.data.objects.new('hall', l)); o.location = (g, y, 4.12)
    # Along the far wall: a rail with coats, helmets above them and boots below.
    cloth = [painted('coat-a', (.23, .16, .085), .92), painted('coat-b', (.035, .040, .050), .92)]; band = painted('band', (.62, .60, .30), .5); x0 = g - 2.88; soft(box('rail', (x0 + .03, 3.4, 1.86), (.05, 4.4, .10), painted('oak', (.16, .085, .040), .5)), .01)
    for i in range(8):
        y = 1.55 + i * .53; m = bmesh.new(); rr = np.random.default_rng(60 + i); rows_ = 14; cols = 22; v = []
        for a in range(rows_):
            t = a / (rows_ - 1); z = 1.84 - t * 1.0; wide = .030 + .125 * min(1, (a / 3.2)) ** .7 + .035 * t; v.append([m.verts.new((x0 + .07 + .085 * (min(1, a / 2.5)) * math.sin(math.pi * b / (cols - 1)) ** .6 + (.022 * math.sin(b * 1.35 + i * 2) + .012 * math.sin(b * 2.9 + a * .22 + i)) * (.3 + t), y + (b / (cols - 1) * 2 - 1) * wide + .012 * math.sin(a * .8 + i) + rr.normal(0, .003), z + .02 * math.sin(b * .9 + i) * t)) for b in range(cols)])
        [pipe('sleeve', [(x0 + .09, y + s_ * .10, 1.70), (x0 + .13, y + s_ * .165, 1.50), (x0 + .15 + rr.normal(0, .02), y + s_ * .175, 1.28), (x0 + .15, y + s_ * .16, 1.10 + rr.normal(0, .03))], .048, cloth[i % 3 % 2], 14) for s_ in (-1, 1)]
        [m.faces.new((v[a][b], v[a][b + 1], v[a + 1][b + 1], v[a + 1][b])) for a in range(rows_ - 1) for b in range(cols - 1)]; o = mesh_of('coat', m, cloth[i % 3 % 2]); o.data.materials.append(band); o.data.shade_smooth(); [setattr(f, 'material_index', 1) for k_, f in enumerate(o.data.polygons) if k_ // (cols - 1) in (6, 10)]; hat = ball('hat', (x0 + .13, y, 2.02), .125, painted('hat', (.50, .34, .05) if i % 3 else (.36, .02, .015), .25)); hat.scale.z = .78; brim = drum('brim', (x0 + .14, y, 1.975), .165, .012, painted('hat', (.50, .34, .05) if i % 3 else (.36, .02, .015), .25)); brim.scale.x = 1.12; [soft(box('boot', (x0 + .16, y + q * .07, .17), (.27, .09, .30), painted('rubber', (.018, .018, .018), .4)), .035) for q in (-1, 1)]
    for i, y in enumerate((6.6, 7.7, 8.8)):  # Hoses, rolled up.
        [bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.032, location=(x0 + .09, y, 1.75), rotation=(0, math.pi / 2, 0), major_segments=48, minor_segments=8) or bpy.context.object.data.materials.append(painted('hose', (.40, .33, .20) if i % 2 == 0 else (.34, .035, .022), .8)) for r in (.10, .16, .22, .28, .34)]


@cache
def slates(name='slates', a=(.060, .066, .076), b=(.092, .096, .104)):
    n = Nodes(name); at = n.place(); t = n.new('TexBrick'); n.link(at, t.inputs['Vector']); [setattr(t.inputs[k], 'default_value', v) for k, v in (('Scale', 1), ('Mortar Size', .004), ('Mortar Smooth', .3), ('Brick Width', .27), ('Row Height', .19))]; t.inputs['Color1'].default_value = (*a, 1); t.inputs['Color2'].default_value = (*b, 1); t.inputs['Mortar'].default_value = (.012, .012, .012, 1); s = n.new('SeparateXYZ'); n.link(at, s.inputs[0]); step = n.maths('SUBTRACT', 1.0, n.maths('FRACT', n.maths('DIVIDE', s.outputs[1], .19))); c = n.mix(n.maths('MULTIPLY', n.noise(at, .8, 9, .7, (.5, .72)), .6), t.outputs[0], (.060, .062, .030)); return n.set(colour=c, rough=n.ramp(n.noise(at, 5, 7), .3, .7, .22, .5), normal=n.bump(n.maths('ADD', step, n.maths('MULTIPLY', t.outputs['Fac'], -.7)), .9, .02))


def roof(deep, trim):
    slate = slates(); long = math.hypot(deep / 2 + .1, 3.4); o = box('roof', (0, .6 + deep / 4, TOP + 1.9), (2 * HALF - .3, long, .12), slate); o.rotation_euler.x = math.atan2(3.4, deep / 2)
    for x in (-6.0, 5.2): brickwork((x - .5, 5.2, TOP + 2.2), (1, 0), (0, -1), 1.0, 0, 2.9, seed=20); brickwork((x + .5, 5.2, TOP + 2.2), (0, 1), (1, 0), .7, 0, 2.9, seed=21); box('stack', (x, 5.55, TOP + 3.65), (.99, .69, 2.9), mortar()); block((x, 5.55, TOP + 5.16), (1.2, .9, .14), trim); [drum('pot', (x + d, 5.55, TOP + 5.5), .12, .55, painted('pot', (.30, .11, .06), .85)) for d in (-.26, .26)]
    # The tower stands at the far end of it: hoses hang in it to dry.
    x, w, top = -HALF - 1.95, 3.9, 17.0; y = 1.55; hole = lambda a, z: ((np.abs(a - w / 2) < .85) & (np.abs(z - 14.6) < 1.35)) | (np.hypot(a - w / 2, z - 11.55) < .98) | ((z > 5.5) & (z < 6.1)) | (z < .88)
    for o_, u, out, s in (((x - w / 2, y - w / 2, 0), (1, 0), (0, -1), 31), ((x + w / 2, y - w / 2, 0), (0, 1), (1, 0), 32)): brickwork(o_, u, out, w, 0, top, hole, s)
    box('towercore', (x, y, 6.5), (w - .02, w - .02, 13.0), mortar()); [box('pier', (x + sx * (w / 2 - .56), y + sy * (w / 2 - .56), 14.8), (1.10, 1.10, 4.4), mortar()) for sx in (-1, 1) for sy in (-1, 1)]; box('towertop', (x, y, 16.6), (w - .02, w - .02, .9), mortar())
    for z, out, t in ((5.78, .06, .52), (10.1, .10, .20), (13.0, .08, .24), (17.0, .22, .22), (17.2, .36, .14)): [block((x + dx, y + dy, z), (wx, wy, t), trim, round_=.02) for dx, dy, wx, wy in ((0, -w / 2 - out / 2 + .1, w + 2 * out, .2 + out), (w / 2 + out / 2 - .1, 0, .2 + out, w + 2 * out), (-w / 2 - out / 2 + .1, 0, .2 + out, w + 2 * out))]
    [block((x + sx * (w / 2 + .02 - q / 2), y - w / 2 - .02 + p / 2, z), (q, p, .33), trim) for sx in (-1, 1) for i, z in enumerate(np.arange(.2, 16.8, .345)) for q, p in (((.46, .30) if i % 2 else (.30, .46)),)]
    for turn, cx, cy in ((0, x, y - w / 2), (math.pi / 2, x + w / 2, y)):  # Two of its clocks.
        n_ = Vector((math.sin(turn), -math.cos(turn), 0)); u = Vector((math.cos(turn), math.sin(turn), 0)); up = Matrix.Rotation(math.pi / 2, 3, 'X'); up.rotate(Matrix.Rotation(turn, 3, 'Z')); mid = Vector((cx, cy, 11.55)); f = mid + n_ * .05; drum('dialrim', tuple(mid + n_ * .02), 1.0, .16, trim, up, 72); drum('dial', tuple(f + n_ * .04), .82, .03, glowing('dial', (1, .80, .52), .55), up, 72); iron = steel('iron', (.022, .026, .026), .42)
        for i in range(12): t = i * math.pi / 6; o = box('mark', tuple(f + n_ * .06 + u * math.sin(t) * .68 + Vector((0, 0, math.cos(t) * .68))), (.045 if i % 3 else .075, .012, .17), iron); o.rotation_euler = (0, t, turn)
        for t, l_, wd in ((math.radians(192), .42, .065), (math.radians(150), .62, .045)): o = box('hand', tuple(f + n_ * .075 + u * math.sin(t) * l_ * .42 + Vector((0, 0, math.cos(t) * l_ * .42))), (wd, .012, l_), iron); o.rotation_euler = (0, t, turn)
    m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=4, radius1=(w / 2 + .42) * math.sqrt(2), radius2=.04, depth=3.6, matrix=Matrix.Rotation(math.pi / 4, 4, 'Z')); o = mesh_of('spire', m, slates()); o.location = (x, y, 19.05)


# --- the town -------------------------------------------------------------------------------------


def front_of(name, cut, line, at, turn, wide=None, tint=(1, 1, 1), much=1.0, flip=False, deep=7.0):
    """A row of real houses, taken from a picture: `cut` says which part (metres), and `line` where it ends against the sky."""
    f = STUFF / f'{name}.png'; i = bpy.data.images.load(str(f), check_existing=True); i.colorspace_settings.name = 'sRGB'; (U0, U1, V1) = ROWS[name]; m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); vs = [m.verts.new((-(x - (cut[0] + cut[1]) / 2) if flip else x - (cut[0] + cut[1]) / 2, 0, z)) for x, z in [(cut[0], 0), (cut[1], 0), *line]]; q = m.faces.new(vs)
    for k, (x, z) in zip(q.loops, [(cut[0], 0), (cut[1], 0), *line]): k[l].uv = ((x - U0) / (U1 - U0), z / V1)
    n = Nodes(f'{name}{at}'); t = n.new('TexImage'); t.image = i; t.interpolation = 'Cubic'; uv = n.new('UVMap'); n.link(uv.outputs[0], t.inputs[0]); mm = n.new('Mix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1; n.link(t.outputs[0], mm.inputs[6]); mm.inputs[7].default_value = (*(much * q_ for q_ in tint), 1); bw = n.new('RGBToBW'); n.link(t.outputs[0], bw.inputs[0]); mat = n.set(colour=mm.outputs[2], rough=n.ramp(bw.outputs[0], .02, .12, .12, .85), normal=n.bump(bw.outputs[0], .25, .05)); o = mesh_of('row', m, mat); o.location = at;
    if deep:  # What is behind the picture: side walls and a roof, going back.
        edge = [(cut[0], 0), *line[::-1], (cut[1], 0)]; b = bmesh.new(); lay = lambda y: [b.verts.new((-(x - (cut[0] + cut[1]) / 2) if flip else x - (cut[0] + cut[1]) / 2, y, z)) for x, z in edge]; p, q = lay(.02), lay(deep)  # noqa: E731
        for j in range(len(edge) - 1): fc = b.faces.new((p[j], p[j + 1], q[j + 1], q[j])); fc.material_index = int(abs(edge[j + 1][0] - edge[j][0]) > .25)
        bmesh.ops.recalc_face_normals(b, faces=b.faces); k = mesh_of('back', b, painted('oldplaster', (.30, .26, .20), .9)); k.data.materials.append(slates()); k.location = at; k.rotation_euler.z = turn
    o.rotation_euler.z = turn; o.scale = (1,) * 3; return o


#: From where to where the pictures of the rows go, and how high they are.
ROWS = {'row4': (-3.5, 31.0, 16.0), 'row1': (4.5, 40.0, 16.0), 'row4r': (0.0, 20.5, 16.0)}


#: Houses next to the station, further down the street: which part of the picture, their outline, and where.
HOUSES1 = (((13.0, 20.9), [(20.9, 10.9), (15.9, 10.9), (15.9, 12.3), (14.4, 12.0), (14.4, 11.0), (13.0, 11.0)], 42.4), ((21.0, 29.0), [(29.0, 7.4), (27.3, 9.2), (21.6, 9.0), (21.0, 7.0)], 50.4))


def town():
    roofs4 = [(20.7, 9.6), (17.2, 11.4), (12.9, 9.5), (12.7, 11.0), (12.0, 11.0), (12.0, 10.2), (9.65, 10.2), (9.65, 11.0), (8.6, 11.0), (8.6, 10.2), (7.9, 10.3), (7.9, 12.6), (6.6, 12.6), (6.6, 10.3), (4.4, 10.25), (4.4, 11.7), (4.0, 12.95), (3.4, 12.95), (3.4, 13.2), (1.1, 13.15), (-.2, 12.6), (-2.0, 11.6), (-2.0, 0)]
    front_of('row4', (-2.0, 20.7), roofs4, (-4.6, 56, .1), 0); front_of('row4', (-2.0, 20.7), roofs4, (18.5, 57, .1), 0, flip=True)
    roofs4r = [(20.4, 7.3), (18.9, 7.5), (15.9, 7.9), (17.9, 9.2), (19.4, 10.2), (15, 12.8), (11.05, 15.85), (7.2, 11.0), (8.2, 12.6), (4.15, 14.3), (1.3, 10.7), (0, 11.8), (0, 0)]
    front_of('row4r', (0, 20.4), roofs4r, (-17.5, 43, .1), math.pi / 2)
    # What throws the long shadows: the houses on the left, which one hardly sees, with a gap between them where the sun comes through.
    wall = painted('shade', (.20, .17, .14), .9)
    for y0, y1, hh in ((-40, float((ARG("gap") or "-.5,25").split(",")[0]), 11), (float((ARG("gap") or "-.5,25").split(",")[1]), 60, 10.5)): box('left', (-23, (y0 + y1) / 2, hh / 2), (11, y1 - y0, hh), wall)
    timber = [(12.4, 11.3), (12.9, 11.8), (11.8, 13.6), (9.6, 15.9), (7.4, 15.9), (5.2, 12.9), (4.75, 11.4)]; white = [(20.9, 10.9), (15.9, 10.9), (15.9, 12.3), (14.4, 12.0), (14.4, 11.0), (13.0, 11.0)]
    for c, l, y in (((13.0, 20.9), white, 4.9), ((4.75, 12.4), timber, -3.0), ((13.0, 20.9), white, -10.9), ((21.0, 29.0), HOUSES1[1][1], -19)): front_of('row1', c, l, (SIDE - .02, y, .1), -math.pi / 2, much=.85)
    front_of('row4', (-2.0, 4.3), [(4.3, 11.7), (4.0, 12.95), (3.4, 12.95), (3.4, 13.2), (1.1, 13.15), (-.2, 12.6), (-2.0, 11.6)], (-17.45, 28.9, .1), math.pi / 2); front_of('row4', (12.9, 20.7), [(20.7, 9.6), (17.2, 11.4), (12.9, 9.5)], (-21.6, 24.9, .1), 0, flip=True)
    box('behind', (0, -46, 6), (90, 8, 12), wall); box('right', (SIDE + 7, -14, 4.5), (12, 40, 9), wall); [front_of('row1', c, l, (SIDE - .2, y, .1), -math.pi / 2, much=1.0) for c, l, y in HOUSES1]


def lamp_post(x, y, power=0.0):
    iron = steel('lampiron', (.018, .030, .026), .35); [drum('foot', (x, y, z), r, h, iron) for z, r, h in ((.12, .17, .24), (.36, .125, .26), (.60, .15, .07), (.95, .075, .7), (1.34, .10, .06))]; pipe('post', [(x, y, .5), (x, y, 3.5)], .046, iron); drum('collar', (x, y, 3.45), .08, .08, iron); pipe('cross', [(x - .30, y, 3.28), (x + .30, y, 3.28)], .016, iron); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=False, segments=4, radius1=.17, radius2=.27, depth=.50, matrix=Matrix.Rotation(math.pi / 4, 4, 'Z')); o = mesh_of('lampglass', m, old_glass()); o.location = (x, y, 3.80); m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=4, radius1=.34, radius2=.07, depth=.24, matrix=Matrix.Rotation(math.pi / 4, 4, 'Z')); o = mesh_of('hat', m, iron); o.location = (x, y, 4.17); ball('knob', (x, y, 4.34), .05, iron); [pipe('rib', [(x + sx * .12, y + sy * .12, 3.55), (x + sx * .19, y + sy * .19, 4.05)], .011, iron) for sx in (-1, 1) for sy in (-1, 1)]; ball('mantle', (x, y, 3.78), .055, glowing('mantle', (1, .60, .28), 260))
    if power: l = bpy.data.lights.new('street', 'POINT'); l.energy, l.color, l.shadow_soft_size = power, (1, .60, .30), .07; q = link(bpy.data.objects.new('street', l)); q.location = (x, y, 3.70)


def furniture():
    for x, y in ((-10.0, 9.5), (-10.0, 26), (-10.0, 42), (8.2, 34), (8.2, 46)): lamp_post(x, y, 120)
    iron = steel('bollard', (.020, .022, .022), .45)
    for y in (3.4, 9.7, 16.7, 23.3, 30.2): x = 7.75; [drum('bollard', (x, y, z), r, h, iron, None, 28) for z, r, h in ((.45, .070, .80), (.12, .095, .16), (.82, .085, .05), (.70, .082, .03))]; ball('bollardtop', (x, y, .89), .075, iron)
    lid = Nodes('lid'); at = lid.place(); v = lid.new('TexVoronoi'); v.inputs['Scale'].default_value = 16; v.distance = 'CHEBYCHEV'; lid.link(at, v.inputs[0]); lid = lid.set(colour=lid.mix(lid.noise(at, 3, 7, .6, (.3, .7)), (.055, .045, .038), (.09, .055, .035)), rough=.42, metal=.7, normal=lid.bump(lid.ramp(v.outputs[0], .3, .5), .8, .01)); drum('lid', (2.7, 7.0, float(lie(np.array(2.7), np.array(7.0))) - .004), .33, .04, lid)
    # Leaves that the storm has brought down.
    r = np.random.default_rng(6); leaves = []
    for i, c in enumerate(((.26, .12, .02), (.20, .06, .015), (.13, .12, .025), (.32, .18, .035), (.10, .05, .02))):
        m = bmesh.new(); k = np.linspace(0, 2 * math.pi, 44, endpoint=False); rad = .040 * (1 + .55 * np.abs(np.cos(2.5 * k)) ** 1.6 - .42 * (np.cos(k + math.pi) > .92)) * (1 + .10 * np.sin(k * 11)); curl = r.uniform(.1, .5); vs = [m.verts.new((math.cos(a) * q, math.sin(a) * q, .010 * curl * math.sin(a * 2 + i) + .012 * (q / .06) ** 2 * curl)) for a, q in zip(k, rad)]; c0 = m.verts.new((0, 0, 0)); [m.faces.new((c0, vs[j], vs[(j + 1) % 44])) for j in range(44)]; me = bpy.data.meshes.new(f'leaf{i}'); m.to_mesh(me); m.free(); me.materials.append(painted(f'leaf{i}', c, .38)); me.shade_smooth(); leaves.append(bpy.data.objects.new(f'leaf{i}', me))
    n = 1500; x = np.where(r.random(n) < .5, KERB - .15 - r.exponential(.45, n), np.where(r.random(n) < .4, LEFT + .2 + r.exponential(.6, n), r.uniform(LEFT, SIDE, n))); y = 1.0 + r.exponential(11, n); z, _ = height(x, y); strew(leaves, np.stack([x, y, z + .006], 1), r.uniform(.6, 1.25, n), 4)


def stand_ins():
    """The fire engine and the people, only to see how much room they take and how the light falls on them."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='/home/user/s/fire/engine-plain.glb'); new = [o for o in bpy.data.objects if o not in before]; root = link(bpy.data.objects.new('engine', None)); [keep_world_parent(o, root) for o in new if o.parent is None]; root.location, root.rotation_euler.z = (.4, 13.4, 0), math.radians(28)
    skin = painted('s-skin', (.5, .30, .2), .5)
    for x, y in ((4.7, 6.4), (3.9, 9.6)): box('s-body', (x, y, .85), (.45, .28, 1.25), painted('s-coat', (.23, .16, .085), .9)); ball('s-head', (x, y, 1.62), .12, skin)
    ball('s-dog', (2.2, 5.0, .25), .16, painted('s-dog', (.6, .58, .55), .8))


def site():
    start(); ground(); before = set(bpy.data.objects); station(); root = link(bpy.data.objects.new('station', None)); bpy.context.view_layer.update(); [keep_world_parent(o, root) for o in bpy.data.objects if o not in before and o is not root and o.parent is None]; root.rotation_euler.z = -math.pi / 2; root.location = (SIDE, MID, 0); town(); furniture()
    if '--bare' not in sys.argv and not any(a in sys.argv for a in ('--plate', '--around', '--shine')): stand_ins()
    bpy.context.view_layer.update(); world = link(bpy.data.objects.new('world', None)); [setattr(o, 'parent', world) for o in list(bpy.data.objects) if o.parent is None and o is not world]; world.rotation_euler.z = math.radians(WAY)
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(str(STUFF / 'sky.exr')); e.interpolation = 'Cubic'; c, m = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping'); m.inputs['Rotation'].default_value = (0, 0, -math.pi / 2 + math.radians(SUN[0] - 4)); t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = float(ARG('sky') or .38); sunlight(math.radians(SUN[0]), math.radians(SUN[1]), float(ARG('power') or POWER), TINT, wide=.7)
    if '--grey' in sys.argv: bpy.context.view_layer.material_override = painted('grey', (.45, .45, .45), .6)


if __name__ == '__main__':
    out, width, high, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--around', '--shine')), 'look'); site(); s = bpy.context.scene; at = (0, 0, EYE)
    if what == 'look':
        if ARG('crop'): l, r, b, t = (float(q) for q in ARG('crop').split(',')); view(at, top=t, bottom=b, width=width, height=high, across=(l, r))
        else: view(at, top=20.5, bottom=-16, width=width, height=high)
    if what in ('plate', 'shine'): L.all_round(at, width, high, **PLATE)
    if what == 'around': L.all_round((2.0, 9.0, 1.6), width, high)
    if what == 'shine':
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); v = 1.0 if m.name == 'pool' else 0.0; e.inputs[0].default_value = (v, v, v, 1)
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; s.cycles.max_bounces = 0; s.cycles.use_denoising = False
    if ARG('part'): r = s.render; r.use_border, r.use_crop_to_border = True, False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (float(q) for q in ARG('part').split(','))
    shoot(out, samples)
