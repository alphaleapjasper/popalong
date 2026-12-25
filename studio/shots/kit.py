"""Tools for building real places at their true size, and for photographing them. Used by the shots next to it."""
import json
import math
import os
import struct
from functools import cache
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector

FOUND = Path(os.environ.get('FOUND', Path(__file__).resolve().parent.parent / 'places' / '.found'))


def link(o): bpy.context.scene.collection.objects.link(o); return o


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 6
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 8
    s.render.use_persistent_data = True


@cache
def inside(name):
    """The pictures inside a model that was fetched, in the order in which it names them."""
    file = next((FOUND / name).glob('*.glb')); raw = file.read_bytes(); long = struct.unpack_from('<I', raw, 12)[0]; book = json.loads(raw[20:20 + long]); body = 20 + long + 8
    views = [book['bufferViews'][i['bufferView']] for i in book['images']]
    return [raw[body + v.get('byteOffset', 0):body + v.get('byteOffset', 0) + v['byteLength']] for v in views]


def bring(name):
    """Brings in a model that was fetched. Only its meshes are kept, where they were."""
    folder = FOUND / name
    file = next(iter([*folder.glob('*.glb'), *folder.glob('*.gltf')]))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    new = [o for o in bpy.data.objects if o not in before]
    keep = [o for o in new if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    for o in keep:
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
    for o in new:
        if o not in keep: bpy.data.objects.remove(o)
    return keep


def keep_world_parent(o, root):
    w = o.matrix_world.copy(); o.parent = root; o.matrix_world = w


def colour_of(material):
    try: return tuple(material.node_tree.nodes['Principled BSDF'].inputs[0].default_value[:3])
    except (KeyError, AttributeError): return (.5, .5, .5)


# --- shapes ---------------------------------------------------------------------------------------


def mesh_of(name, m, mat):
    me = bpy.data.meshes.new(name); m.to_mesh(me); m.free(); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def plane(name, x0, x1, y0, y1, mat, z=0.0):
    m = bmesh.new(); m.faces.new([m.verts.new((x, y, z)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
    return mesh_of(name, m, mat)


def box(name, at, size, mat):
    m = bmesh.new(); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Diagonal((*size, 1)))
    o = mesh_of(name, m, mat); o.location = at
    return o


def ball(name, at, r, mat):
    m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=32, v_segments=20, radius=r)
    o = mesh_of(name, m, mat); o.location = at; o.data.shade_smooth()
    return o


def rods(name, bars, mat):
    """Square steel bars from one place to another."""
    v, f = [], []
    for a, b, w in bars:
        d = (b - a).normalized(); side = d.cross(Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((1, 0, 0))).normalized() * w / 2; up = d.cross(side).normalized() * w / 2
        n = len(v)
        for p in (a, b): v += [p + side + up, p - side + up, p - side - up, p + side - up]
        f += [(n + i, n + (i + 1) % 4, n + 4 + (i + 1) % 4, n + 4 + i) for i in range(4)] + [(n, n + 3, n + 2, n + 1), (n + 4, n + 5, n + 6, n + 7)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


# --- materials ------------------------------------------------------------------------------------


class Nodes:
    """A short way to write down a material."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True
        self.t = self.m.node_tree; self.p = self.t.nodes['Principled BSDF']; self.out = self.t.nodes['Material Output']
    def new(self, kind, **set_):
        n = self.t.nodes.new('ShaderNode' + kind)
        for k, v in set_.items(): setattr(n, k, v)
        return n
    def link(self, a, b): self.t.links.new(a, b); return self
    def place(self, scale=1.0, space='Object'):
        c = self.new('TexCoord'); m = self.new('Mapping'); m.inputs['Scale'].default_value = (scale,) * 3 if np.isscalar(scale) else scale
        self.link(c.outputs[space], m.inputs[0]); return m.outputs[0]
    def noise(self, at, scale, detail=6, rough=.55, ramp=None):
        n = self.new('TexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; self.link(at, n.inputs['Vector'])
        return self.ramp(n.outputs[0], *ramp) if ramp else n.outputs[0]
    def ramp(self, value, low, high, a=0.0, b=1.0):
        r = self.new('MapRange'); r.interpolation_type = 'SMOOTHSTEP'
        for i, v in enumerate((low, high, a, b)): r.inputs[i + 1].default_value = v
        self.link(value, r.inputs[0]); return r.outputs[0]
    def mix(self, by, a, b):
        x = self.new('Mix'); x.data_type = 'RGBA'
        for i, v in ((0, by), (6, a), (7, b)):
            if isinstance(v, (tuple, list)): x.inputs[i].default_value = (*v, 1)
            elif np.isscalar(v): x.inputs[i].default_value = v
            else: self.link(v, x.inputs[i])
        return x.outputs[2]
    def maths(self, op, a, b=0.0):
        x = self.new('Math'); x.operation = op
        for i, v in enumerate((a, b)):
            if np.isscalar(v): x.inputs[i].default_value = v
            else: self.link(v, x.inputs[i])
        return x.outputs[0]
    def bump(self, height, strength=.3, far=.01):
        b = self.new('Bump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = far; self.link(height, b.inputs['Height']); return b.outputs[0]
    def set(self, **k):
        names = dict(colour='Base Color', rough='Roughness', metal='Metallic', normal='Normal', glow='Emission Color', power='Emission Strength', coat='Coat Weight', spec='Specular IOR Level')
        for key, v in k.items():
            i = self.p.inputs[names[key]]
            if isinstance(v, (tuple, list)): i.default_value = (*v, 1)
            elif np.isscalar(v): i.default_value = v
            else: self.link(v, i)
        return self.m


@cache
def painted_(name, colour, rough, metal):
    n = Nodes(name); at = n.place()
    return n.set(colour=n.mix(n.noise(at, .8, 8, .6, (.35, .7)), colour, tuple(c * .72 for c in colour)), rough=n.ramp(n.noise(at, 2.2, 6), .3, .7, max(.05, rough - .12), rough + .12), metal=metal)
def painted(name, colour, rough=.6, metal=0.0): return painted_(name, tuple(colour), rough, metal)


@cache
def glowing(name, colour, power):
    n = Nodes(name); return n.set(colour=(0, 0, 0), glow=colour, power=power)


@cache
def weathered(colour, rust):
    """Painted steel that has stood by the sea for years."""
    n = Nodes('weathered'); at = n.place()
    patchy = n.noise(at, .16, 9, .68, (.62 - rust * .4, .78 - rust * .3)); streak = n.noise(n.place((1.4, 1.4, .09)), 1.0, 7, .6, (.45, .72))
    dirty = n.mix(streak, colour, tuple(c * .55 for c in colour))
    return n.set(colour=n.mix(patchy, dirty, (.11, .045, .022)), rough=n.ramp(patchy, 0, 1, .48, .85), metal=0.0, normal=n.bump(n.noise(at, 3, 6), .25, .03))


@cache
def weathered_concrete(size=1.0):
    n = Nodes('concrete'); at = n.place(1 / size)
    big, fine = n.noise(at, .35, 8, .62, (.3, .72)), n.noise(at, 6, 9, .7)
    streak = n.noise(n.place((1.1 / size, 1.1 / size, .05 / size)), 1.0, 7, .6, (.42, .75))
    return n.set(colour=n.mix(streak, n.mix(big, (.30, .285, .265), (.19, .18, .17)), (.075, .07, .066)), rough=.88, normal=n.bump(fine, .35, .02 * size))


@cache
def siding(colour, wide=1.2):
    """Metal sheets on a hall, with streaks under every seam."""
    n = Nodes('siding'); at = n.place(); w = n.new('TexWave'); w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = .35 / wide; w.inputs['Distortion'].default_value = 0; n.link(n.place((1, 1, 0)), w.inputs[0])
    streak = n.noise(n.place((.5, .5, .03)), 1.0, 8, .65, (.42, .75)); blot = n.noise(at, .05, 6, .6, (.35, .7))
    return n.set(colour=n.mix(n.maths('MULTIPLY', streak, .7), n.mix(blot, colour, tuple(c * .7 for c in colour)), tuple(c * .3 for c in colour)), rough=.6, normal=n.bump(w.outputs[0], .5, .12))


def pictures(n, name, size, tint=None):
    """The maps of a scan, laid over the ground."""
    at = n.place(1 / size); out = {}
    for part, space in (('Diffuse', 'sRGB'), ('Rough', 'Non-Color'), ('nor_gl', 'Non-Color'), ('Displacement', 'Non-Color')):
        f = next(iter(FOUND.glob(f'{name}/{part}.*')), None)
        if not f: continue
        i = n.new('TexImage'); i.image = bpy.data.images.load(str(f), check_existing=True); i.image.colorspace_settings.name = space; n.link(at, i.inputs[0]); out[part] = i.outputs[0]
    if tint:
        m = n.new('Mix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs[0].default_value = 1; n.link(out['Diffuse'], m.inputs[6]); m.inputs[7].default_value = (*tint, 1); out['Diffuse'] = m.outputs[2]
    k = n.new('NormalMap'); n.link(out['nor_gl'], k.inputs[1]); out['normal'] = k.outputs[0]; out['strength'] = k.inputs[0]
    return out


@cache
def scan(name, size, tint=None):
    n = Nodes(name); p = pictures(n, name, size, tint)
    return n.set(colour=p['Diffuse'], rough=p['Rough'], normal=p['normal'])


@cache
def wet_concrete(pools=()):
    """After the rain: dark where it is wet, and like a mirror where the water stands. `pools` are places where there is sure to be some: x, y, and how wide and deep."""
    n = Nodes('wet'); p = pictures(n, 'concrete_floor_02', 2.6); q = pictures(n, 'asphalt_02', 2.1); at = n.place()
    worn = n.noise(at, .22, 8, .6, (.42, .62))
    base = n.mix(worn, p['Diffuse'], q['Diffuse'])
    low = n.maths('ADD', n.noise(at, .33, 5, .5), n.maths('MULTIPLY', p['Displacement'], .12))
    for x, y, w, d in pools:
        c = n.new('Mapping'); c.vector_type = 'TEXTURE'; c.inputs['Location'].default_value = (x, y, 0); c.inputs['Scale'].default_value = (w, d, 1); t = n.new('TexCoord'); n.link(t.outputs['Object'], c.inputs[0])
        r = n.new('VectorMath'); r.operation = 'LENGTH'; n.link(c.outputs[0], r.inputs[0]); low = n.maths('SUBTRACT', low, n.ramp(r.outputs['Value'], 1.25, .1, 0, .17))
    pool, damp = n.ramp(low, .485, .455), n.ramp(low, .60, .46); pool.node.name = 'pool'
    dark = n.mix(damp, base, n.mix(.62, base, (.012, .013, .016)))
    n.link(n.ramp(pool, 0, 1, .9, .0), p['strength'])
    return n.set(colour=n.mix(pool, dark, (.012, .013, .015)), rough=n.ramp(n.maths('ADD', pool, n.maths('MULTIPLY', damp, .55)), 0, 1.4, .72, .025), normal=p['normal'], spec=.5)


@cache
def worn_paint(colour):
    n = Nodes('worn'); at = n.place(); gone = n.noise(at, 5, 9, .7, (.46, .6))
    m = n.set(colour=colour, rough=.5)
    through, mixed = n.new('BsdfTransparent'), n.new('MixShader'); n.link(gone, mixed.inputs[0]).link(n.p.outputs[0], mixed.inputs[1]).link(through.outputs[0], mixed.inputs[2]).link(mixed.outputs[0], n.out.inputs[0])
    return m


@cache
def lagoon():
    n = Nodes('lagoon'); at = n.place((1, .42, 1))
    waves = n.maths('ADD', n.noise(at, .9, 5, .5), n.maths('MULTIPLY', n.noise(at, .12, 4, .5), 1.6))
    calm = n.noise(n.place((.004, .02, 1)), 1.0, 4, .5, (.38, .62))
    return n.set(colour=(.008, .013, .016), rough=n.ramp(calm, 0, 1, .035, .16), normal=n.bump(waves, .16, .05), spec=.55)


@cache
def foam_orange():
    """Sprayed foam: every rocket has its own shades, seams and stains."""
    n = Nodes('foam'); at = n.place(space='Generated'); ob = n.place()
    patch, fine, seam = n.noise(ob, .9, 9, .65, (.3, .72)), n.noise(ob, 9, 9, .72), n.noise(n.place((.3, .3, 5)), 1.0, 3, .5, (.44, .6))
    c = n.mix(patch, (.42, .125, .03), (.60, .215, .06)); c = n.mix(n.maths('MULTIPLY', seam, .5), c, (.30, .085, .022))
    return n.set(colour=c, rough=.82, normal=n.bump(fine, .4, .02))


@cache
def rocket_white():
    n = Nodes('white'); ob = n.place(); streak = n.noise(n.place((3, 3, .16)), 1.0, 8, .65, (.5, .82)); fine = n.noise(ob, 6, 8)
    return n.set(colour=n.mix(n.maths('MULTIPLY', streak, .55), (.74, .735, .72), (.36, .34, .32)), rough=n.ramp(fine, .3, .7, .32, .5), normal=n.bump(fine, .06, .01), coat=.15)


# --- what grows -----------------------------------------------------------------------------------


def _clump(name, blades, tall, wide, colour, seed):
    rng = np.random.default_rng(seed); v, f = [], []
    for _ in range(blades):
        a, r = rng.uniform(0, 6.28), wide * rng.uniform(0, 1) ** .6; x, y = r * math.cos(a), r * math.sin(a); h = tall * rng.uniform(.55, 1.1); lean = np.array([math.cos(a), math.sin(a)]) * h * rng.uniform(.05, .45); w = .006 * rng.uniform(.7, 1.5) * (1 + tall)
        t = rng.uniform(0, 6.28); s = np.array([math.cos(t), math.sin(t)]) * w; n = len(v)
        for k in range(4):
            u = k / 3; p = np.array([x, y]) + lean * u ** 2; ww = s * (1 - u * .92); v += [(p[0] - ww[0], p[1] - ww[1], h * u), (p[0] + ww[0], p[1] + ww[1], h * u)]
        f += [(n + 2 * k, n + 2 * k + 1, n + 2 * k + 3, n + 2 * k + 2) for k in range(3)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    q = Nodes(name); at = q.place(); m = q.set(colour=q.mix(q.noise(at, 3, 4, .5, (.3, .7)), colour, tuple(c * 1.6 for c in colour)), rough=.6); q.p.inputs['Transmission Weight'].default_value = 0.0
    tr, mx = q.new('BsdfTranslucent'), q.new('MixShader'); tr.inputs[0].default_value = (*[min(1, c * 2.2) for c in colour], 1); mx.inputs[0].default_value = .35
    q.link(q.p.outputs[0], mx.inputs[1]).link(tr.outputs[0], mx.inputs[2]).link(mx.outputs[0], q.out.inputs[0])
    me.materials.append(m)
    return bpy.data.objects.new(name, me)


def strew(kinds, places, sizes, seed=0):
    """Puts many copies about. They all share the same few shapes."""
    rng = np.random.default_rng(seed)
    for (x, y, z), s in zip(places, sizes):
        o = bpy.data.objects.new('copy', kinds[rng.integers(len(kinds))].data); o.location = (x, y, z); o.scale = (s,) * 3; o.rotation_euler.z = rng.uniform(0, 6.28); link(o)


def reeds(name, y0, y1, many):
    rng = np.random.default_rng(3); kinds = [_clump(f'{name}{i}', 46, .9, .38, c, i) for i, c in enumerate(((.10, .085, .035), (.075, .08, .03), (.13, .10, .045), (.09, .075, .035)))]
    y = y0 + (y1 - y0) * rng.uniform(0, 1, many) ** 1.3; x = rng.uniform(-1, 1, many) * (14 + y * 1.1)
    keep = (np.sin(x * .21 + 1.3) + np.sin(x * .53 + y * .2) * .7 + rng.normal(0, .4, many)) > .15
    strew(kinds, np.stack([x, y, np.full(many, -.12)], 1)[keep], (rng.uniform(.22, .62, many) * (1 - .35 * np.sin(x * .13)))[keep], 5)


def trees(name, y0, y1, x, many):
    rng = np.random.default_rng(8); kinds = []
    leaf = Nodes('far trees'); at = leaf.place(); mat = leaf.set(colour=leaf.mix(leaf.noise(at, .6, 8, .7, (.35, .65)), (.018, .026, .012), (.05, .06, .028)), rough=.9, normal=leaf.bump(leaf.noise(at, 1.2, 8, .7), 1, .8))
    for i in range(5):
        m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=4, radius=1)
        r = np.random.default_rng(i); d = r.normal(size=(14, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; a = r.uniform(.1, .4, 14)
        for v in m.verts:
            q = np.array(v.co); k = 1 + float((a * np.maximum(0, d @ q) ** 6).sum()) + .12 * math.sin(q[0] * 9 + i) * math.sin(q[1] * 8) * math.sin(q[2] * 10); v.co = Vector((q[0] * k * 6, q[1] * k * 6, (q[2] * k * .8 + .7) * 6))
        me = bpy.data.meshes.new(f'{name}{i}'); m.to_mesh(me); m.free(); me.materials.append(mat); me.shade_smooth(); kinds.append(bpy.data.objects.new(f'{name}{i}', me))
    y = rng.uniform(y0, y1, many); strew(kinds, np.stack([rng.uniform(-x, x, many), y, np.zeros(many)], 1), rng.uniform(.6, 1.5, many), 9)


# --- light and camera -----------------------------------------------------------------------------


def sky(file, to_right=0.0, strength=1.0):
    """A photographed sky. Its brightest spot is put this far to the right of the view, in radians."""
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(FOUND / file)); env.interpolation = 'Cubic'
    c, m = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping'); t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], env.inputs[0]); t.links.new(env.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = strength
    wide, high = env.image.size; px = np.empty(wide * high * 4, dtype=np.float32); env.image.pixels.foreach_get(px); g = px.reshape(high, wide, 4)[::8, ::8, :3].mean(2)
    row, col = np.unravel_index(np.argmax(g), g.shape); u = (col + .5) / g.shape[1]
    was = math.pi * (1 - 2 * u)  # Angle from +x, anticlockwise, of the sun.
    want = math.pi / 2 - to_right
    m.inputs['Rotation'].default_value = (0, 0, was - want)
    sky.sun = dict(up=math.degrees((row + .5) / g.shape[0] * math.pi - math.pi / 2), was=math.degrees(was), power=float(g.max()))
    print('sun', sky.sun)


def sunlight(to_right, up, power, colour, wide=.6):
    """The sun itself, which a photograph of the sky never catches in full."""
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = colour; l.angle = math.radians(wide); o = link(bpy.data.objects.new('sun', l))
    d = Vector((math.sin(to_right) * math.cos(up), math.cos(to_right) * math.cos(up), math.sin(up))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return o


def view(at, top, bottom, width, height, focus=None, turn=0.0, across=None):
    """Looks level, and shows from `bottom` to `top` degrees by shifting the lens, so that whatever is upright stays upright."""
    s = bpy.context.scene; c = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); link(c); s.camera = c
    a, b = math.tan(math.radians(top)), math.tan(math.radians(bottom)); c.location = at; c.rotation_euler = (math.pi / 2, 0, -turn)
    s.render.resolution_x, s.render.resolution_y = width, height
    c.data.sensor_fit = 'HORIZONTAL'; c.data.sensor_width = 36; c.data.lens = 36 / ((a - b) * width / height); c.data.shift_y = (a + b) / 2 / ((a - b) * width / height); c.data.clip_start, c.data.clip_end = .05, 9000
    if across:
        l, r = (math.tan(math.radians(q)) for q in across); c.data.lens = 36 / (r - l); c.data.shift_x = (l + r) / 2 / (r - l); c.data.shift_y = (a + b) / 2 / (r - l); s.render.resolution_y = round(width * (a - b) / (r - l))
    if focus: c.data.dof.use_dof = True; c.data.dof.focus_distance = focus; c.data.dof.aperture_fstop = .9
    return c


def shoot(path, samples):
    """Takes the picture, with how far away everything is: colours as light, in an .npy file, and depth in another."""
    s = bpy.context.scene; s.cycles.samples = samples; s.view_layers[0].use_pass_z = True
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if hasattr(s.render.image_settings, 'media_type') is False else s.render.image_settings.file_format
    try: s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    except (AttributeError, TypeError): pass
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth = '16'
    s.render.filepath = path; s.render.use_file_extension = True
    bpy.ops.render.render(write_still=True)
