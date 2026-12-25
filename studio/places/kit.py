"""Builds real places in Blender. The app's measures: x to the right, y up, z to the reader; here that is (x, -z, y)."""
import json, math, os, random, subprocess, sys
import bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, '.found')
BUILT = os.path.join(HERE, '.built')
os.makedirs(BUILT, exist_ok=True)
METRE = 0.34  # app units in a metre
def at(x, y, z): return Vector((x, -z, y))
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 8
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03; sc.cycles.sample_clamp_indirect = 6; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'
    return sc
def sky(path, sun_at=(-5.6, 6.6, 4.1), sun_in_photo=None, strength=1.0, tilt=0):
    """Turns the photograph so that its sun stands where the app's lamp does."""
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree
    env = t.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(path); env.interpolation = 'Cubic'
    turn = t.nodes.new('ShaderNodeMapping'); co = t.nodes.new('ShaderNodeTexCoord')
    t.links.new(co.outputs['Generated'], turn.inputs[0]); t.links.new(turn.outputs[0], env.inputs[0]); t.links.new(env.outputs[0], t.nodes['Background'].inputs[0])
    t.nodes['Background'].inputs[1].default_value = strength
    az, el = sun_in_photo or find_sun(env.image)
    lamp = at(*sun_at); want = math.atan2(lamp.y, lamp.x)
    turn.inputs['Rotation'].default_value = (0, 0, az - want + math.radians(tilt))
    print('sun azimuth', round(math.degrees(az)), 'elevation', round(math.degrees(el)), flush=True)
    return el
def find_sun(img):
    import numpy as np
    known = bpy.path.abspath(img.filepath) + '.sun'
    if os.path.exists(known): return tuple(json.load(open(known)))
    sun_ = _brightest(img); json.dump(sun_, open(known, 'w')); return sun_
def _brightest(img):
    import numpy as np
    w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); lum = px.reshape(h, w, 4)[..., :3].sum(-1)
    y, x = np.unravel_index(np.argmax(lum), lum.shape)
    u, v = (x + 0.5) / w, (y + 0.5) / h
    return -(u - 0.5) * 2 * math.pi, (v - 0.5) * math.pi
def bring(path, name=None):
    """Fetches a model into a collection of its own. Unpacking is slow, so what comes out is kept for the next time."""
    name = name or os.path.basename(os.path.dirname(path)); kept = os.path.join(BUILT, 'unpacked', name + '.blend')
    if os.path.exists(kept):
        with bpy.data.libraries.load(kept) as (there, here): here.collections = [name]
        # Where things are is only worked out for what is in the scene, and these never are, only their copies.
        for o in here.collections[0].objects: o.matrix_world = o.matrix_basis.copy()
        return here.collections[0]
    col = unpack(path, name); os.makedirs(os.path.dirname(kept), exist_ok=True); bpy.data.libraries.write(kept, {col}, path_remap='ABSOLUTE'); return col
#: What is cut out of a model before it is used: whole objects by name, and boxes (low corner, high corner) of anything in them.
#: A shop's sign and its drinks machine carry a company's name, and that has no business in a children's book.
LEFT_OUT = {'barn2': (['polySurface52', 'polySurface53'], [((15.8, -6.85, 4.0), (18.1, -6.6, 4.85)), ((16.1, -7.4, 0.8), (17.0, -6.6, 2.62))])}
def cut_out(objects, name):
    names, boxes = LEFT_OUT.get(name, ([], []))
    for o in objects:
        if any(o.name.startswith(n) for n in names): o.data.clear_geometry(); continue
        for low, high in boxes:
            import bmesh
            b = bmesh.new(); b.from_mesh(o.data); inside = lambda f: all(all(l <= c <= h for l, c, h in zip(low, o.matrix_world @ v.co, high)) for v in f.verts)
            bmesh.ops.delete(b, geom=[f for f in b.faces if inside(f)], context='FACES'); b.to_mesh(o.data); b.free()
def unpack(path, name):
    sc = bpy.context.scene; before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in sc.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    cut_out(meshes, name)
    col = bpy.data.collections.new(name or os.path.basename(os.path.dirname(path)))
    for o in meshes:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    return col
def alive(col, through=0.42, tint=(1, 1, 1)):
    """Lets the sun shine through leaves and grass."""
    for m in {s.material for o in col.objects for s in o.material_slots if s.material}:
        t = m.node_tree; p = t.nodes.get('Principled BSDF')
        if not p or m.get('alive') or not p.inputs['Alpha'].is_linked: continue
        m['alive'] = 1; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        colour, alpha = p.inputs['Base Color'].links[0].from_socket, p.inputs['Alpha'].links[0].from_socket
        t.links.remove(p.inputs['Alpha'].links[0]); p.inputs['Alpha'].default_value = 1
        warm = t.nodes.new('ShaderNodeMix'); warm.data_type = 'RGBA'; warm.blend_type = 'MULTIPLY'; warm.inputs[0].default_value = 1; warm.inputs[7].default_value = (*tint, 1); t.links.new(colour, warm.inputs[6]); t.links.new(warm.outputs[2], p.inputs['Base Color'])
        gain = t.nodes.new('ShaderNodeMix'); gain.data_type = 'RGBA'; gain.blend_type = 'MULTIPLY'; gain.clamp_result = False; gain.inputs[0].default_value = 1; gain.inputs[7].default_value = (1.7, 1.9, 0.9, 1); t.links.new(warm.outputs[2], gain.inputs[6])
        thin = t.nodes.new('ShaderNodeBsdfTranslucent'); t.links.new(gain.outputs[2], thin.inputs[0])
        a = t.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value = through; t.links.new(p.outputs[0], a.inputs[1]); t.links.new(thin.outputs[0], a.inputs[2])
        clear = t.nodes.new('ShaderNodeBsdfTransparent'); b = t.nodes.new('ShaderNodeMixShader'); t.links.new(alpha, b.inputs[0]); t.links.new(clear.outputs[0], b.inputs[1]); t.links.new(a.outputs[0], b.inputs[2]); t.links.new(b.outputs[0], out.inputs[0])
    return col
def sun(power, colour=(1, .93, .82), at_=(-5.6, 6.6, 4.1), soft=0.6):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = colour; l.angle = math.radians(soft); o = bpy.data.objects.new('sun', l); o.rotation_euler = at(*at_).to_track_quat('Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def box(col):
    p = [o.matrix_world @ Vector(c) for o in col.objects for c in o.bound_box]
    return Vector(min(v[i] for v in p) for i in range(3)), Vector(max(v[i] for v in p) for i in range(3))
def apart(col, known={}):
    """Many models are several plants side by side. Gives each of them on its own, and how tall it is next to the tallest."""
    if col.name in known: return known[col.name]
    things = list(col.objects); edges = []
    for o in things:
        p = [o.matrix_world @ Vector(c) for c in o.bound_box]; edges.append([f(v[i] for v in p) for i in (0, 1) for f in (min, max)])
    group = list(range(len(things)))
    for i, a in enumerate(edges):
        for j, b in enumerate(edges[:i]):
            if min(a[1], b[1]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[2], b[2]): old, new = group[i], group[j]; group = [new if g == old else g for g in group]
    if len(set(group)) < 2: known[col.name] = [(col, 1.0)]; return known[col.name]
    lo, hi = box(col); alone = []
    for k in sorted(set(group)):
        c = bpy.data.collections.new(f'{col.name}-{k}')
        for o, g in zip(things, group):
            if g == k: c.objects.link(o)
        a, b = box(c); alone.append((c, (b.z - a.z) / (hi.z - lo.z)))
    known[col.name] = alone; return alone
def stand(col, x, z, height=None, scale=None, turn=0, y=0, flip=False):
    """Stands a copy of something with the middle of its foot at a place. `height` is in app units; `turn` in degrees."""
    lo, hi = box(col); s = scale or height / (hi.z - lo.z)
    e = bpy.data.objects.new(col.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    foot = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    m = Matrix.Translation(at(x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((-s if flip else s, s, s, 1)) @ Matrix.Translation(-foot)
    e.matrix_world = m; bpy.context.scene.collection.objects.link(e); return e
def scanned(name, size, res='', tint=None, bump=1.0, rough=None):
    """A scanned surface. `size` is how many app units one tile covers."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; d = f'{S}/{name}'
    co = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; t.links.new(co.outputs['Object'], mp.inputs[0])
    def pic(part, data=True):
        f = next((f'{d}/{part}.{e}' for e in ('jpg', 'png') if os.path.exists(f'{d}/{part}.{e}')), None)
        if not f: return None
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f, check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; t.links.new(mp.outputs[0], n.inputs[0]); return n
    c = pic('Diffuse', False); out = c.outputs[0]
    if tint:
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(out, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); out = x.outputs[2]
    t.links.new(out, p.inputs['Base Color'])
    r = pic('Rough')
    if r: t.links.new(r.outputs[0], p.inputs['Roughness'])
    n = pic('nor_gl')
    if n: nm = t.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = bump; t.links.new(n.outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], p.inputs['Normal'])
    return m
def slab(x0, x1, z0, z1, top, mat, thick=0.05, bevel=0.0):
    """A block, made straight from its corners: asking Blender for a cube takes longer the more there is in the scene."""
    v = [at(x, y, z) for y in (top - thick, top) for z in (z1, z0) for x in (x0, x1)]
    me = bpy.data.meshes.new('Cube'); me.from_pydata(v, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); me.materials.append(mat)
    o = bpy.data.objects.new('Cube', me); bpy.context.scene.collection.objects.link(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    return o
def scatter(cols, places, size, seed=1, lean=6):
    """Plants copies all over. `places` yields (x, z, scale)."""
    r = random.Random(seed); n = 0
    parts = [(o, c) for c in cols for o in c.objects] if not isinstance(cols[0], bpy.types.Object) else [(o, None) for o in cols]
    for x, z, s in places:
        o, _ = r.choice(parts); e = bpy.data.objects.new('s', o.data)
        base = o.matrix_world.copy(); base.translation = Vector()
        e.matrix_world = Matrix.Translation(at(x, 0, z)) @ Matrix.Rotation(r.random() * 6.283, 4, 'Z') @ Matrix.Rotation(math.radians(r.uniform(-lean, lean)), 4, 'X') @ Matrix.Scale(size * s * r.uniform(0.7, 1.25), 4) @ base
        bpy.context.scene.collection.objects.link(e); n += 1
    return n
def carpet(cols, x0, x1, z0, z1, many, size, seed=1, lean=8, tall=lambda x, z: 1.0, cell=1.0, kinds=3):
    """Covers a stretch of ground with plants. A few square patches are planted and then laid like turf, each turned another way."""
    r = random.Random(seed); objects = [o for c in cols for o in c.objects]; patches = []
    for k in range(kinds):
        c = bpy.data.collections.new(f'patch{seed}-{k}'); patches.append(c)
        for _ in range(many):
            o = r.choice(objects); e = bpy.data.objects.new('p', o.data); base = o.matrix_world.copy(); base.translation = Vector()
            e.matrix_world = Matrix.Translation(((r.random() - 0.5) * cell, (r.random() - 0.5) * cell, 0)) @ Matrix.Rotation(r.random() * 6.283, 4, 'Z') @ Matrix.Rotation(math.radians(r.uniform(-lean, lean)), 4, 'X') @ Matrix.Scale(size * r.uniform(0.65, 1.3), 4) @ base
            c.objects.link(e)
    x = x0 + cell / 2
    while x < x1:
        z = z0 + cell / 2
        while z < z1:
            e = bpy.data.objects.new('turf', None); e.instance_type = 'COLLECTION'; e.instance_collection = r.choice(patches); t = tall(x, z)
            e.matrix_world = Matrix.Translation(at(x, 0, z)) @ Matrix.Rotation(r.randrange(4) * math.pi / 2, 4, 'Z') @ Matrix.Diagonal((1, 1, t, 1)); bpy.context.scene.collection.objects.link(e); z += cell
        x += cell
def camera(pitch, fov, distance, shift, width, height):
    c = bpy.data.objects.new('camera', bpy.data.cameras.new('camera')); sc = bpy.context.scene; sc.collection.objects.link(c); sc.camera = c
    p = math.radians(pitch); c.location = at(0, math.sin(p) * distance, math.cos(p) * distance); c.rotation_euler = (math.pi / 2 - p, 0, 0)
    c.data.sensor_fit = 'VERTICAL'; c.data.angle_y = math.radians(fov); c.data.shift_y = shift; c.data.clip_start = 0.1; c.data.clip_end = 2000
    sc.render.resolution_x, sc.render.resolution_y = width, height; return c
def shoot(path, samples, crop=None):
    sc = bpy.context.scene; sc.cycles.samples = samples; sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def save(name): bpy.ops.wm.save_as_mainfile(filepath=f'{BUILT}/{name}.blend', compress=False)


# --- places made from a recipe ------------------------------------------------------------------------

def fetched(kind, name, res='1k'):
    """Where a scan is kept. It is fetched the first time."""
    there = {'model': f'{S}/{name}/{name}.gltf', 'hdri': f'{S}/{name}/{name}_{res}.exr', 'texture': f'{S}/{name}/Diffuse.jpg', 'house': f'{S}/{name}/model.glb'}[kind]
    if not os.path.exists(there) and not os.path.exists(there.replace('.jpg', '.png')):
        subprocess.run([sys.executable, os.path.join(HERE, 'fetch.py'), f'{kind}:{name}:{res}'], check=True)
    return there

def mixed(name, scans, size, tint=None, patch=2.2, bump=1.0, wet=0.0, far=None):
    """Ground made of two scans that come and go across it, so that it never looks tiled. `scans` is one name or two."""
    scans = [scans] if isinstance(scans, str) else scans
    for n in scans: fetched('texture', n, '2k')
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; co = t.nodes.new('ShaderNodeTexCoord')
    def layer(n, k):
        mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / (size * (1 + 0.37 * k)),) * 3; mp.inputs['Rotation'].default_value = (0, 0, 0.6 * k); t.links.new(co.outputs['Object'], mp.inputs[0]); out = {}
        for part in ('Diffuse', 'Rough', 'nor_gl'):
            f = next((f'{S}/{n}/{part}.{e}' for e in ('jpg', 'png') if os.path.exists(f'{S}/{n}/{part}.{e}')), None)
            if f: q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(f, check_existing=True); q.image.colorspace_settings.name = 'sRGB' if part == 'Diffuse' else 'Non-Color'; q.projection = 'BOX'; q.projection_blend = 0.12; t.links.new(mp.outputs[0], q.inputs[0]); out[part] = q.outputs[0]
        return out
    layers = [layer(n, k) for k, n in enumerate(scans if len(scans) > 1 else scans * 2)]
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1 / patch; nz.inputs['Detail'].default_value = 6; t.links.new(co.outputs['Object'], nz.inputs['Vector'])
    ramp = t.nodes.new('ShaderNodeMapRange'); ramp.inputs[1].default_value, ramp.inputs[2].default_value = 0.3, 0.7; t.links.new(nz.outputs[0], ramp.inputs[0])
    def both(part, kind='RGBA'):
        have = [l[part] for l in layers if part in l]
        if len(have) < 2: return have[0] if have else None
        x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; t.links.new(ramp.outputs[0], x.inputs[0]); t.links.new(have[0], x.inputs[6]); t.links.new(have[1], x.inputs[7]); return x.outputs[2]
    colour = both('Diffuse')
    # Large soft patches, as real ground has.
    big = t.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.23; big.inputs['Detail'].default_value = 4; t.links.new(co.outputs['Object'], big.inputs['Vector'])
    shade = t.nodes.new('ShaderNodeMapRange'); shade.inputs[1].default_value, shade.inputs[2].default_value, shade.inputs[3].default_value, shade.inputs[4].default_value = 0.3, 0.7, 0.72, 1.18; t.links.new(big.outputs[0], shade.inputs[0])
    x = t.nodes.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; t.links.new(colour, x.inputs[0]); t.links.new(shade.outputs[0], x.inputs[3]); colour = x.outputs[0]
    if tint: y = t.nodes.new('ShaderNodeVectorMath'); y.operation = 'MULTIPLY'; t.links.new(colour, y.inputs[0]); y.inputs[1].default_value = tint; colour = y.outputs[0]
    if far:
        # From a distance you see what grows on the ground, not the ground.
        length = t.nodes.new('ShaderNodeVectorMath'); length.operation = 'LENGTH'; t.links.new(co.outputs['Object'], length.inputs[0]); away = t.nodes.new('ShaderNodeMapRange'); away.inputs[1].default_value, away.inputs[2].default_value, away.inputs[4].default_value = 9, 34, 0.9; t.links.new(length.outputs['Value'], away.inputs[0])
        tone = t.nodes.new('ShaderNodeVectorMath'); tone.operation = 'SCALE'; tone.inputs[0].default_value = far; t.links.new(shade.outputs[0], tone.inputs[3]); q = t.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'; t.links.new(away.outputs[0], q.inputs[0]); t.links.new(colour, q.inputs[6]); t.links.new(tone.outputs[0], q.inputs[7]); colour = q.outputs[2]
    # Seen at a slant, dry ground does not mirror the sky.
    p.inputs['Specular IOR Level'].default_value = wet * 0.6
    t.links.new(colour, p.inputs['Base Color']); r = both('Rough'); n = both('nor_gl')
    if r:
        q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = 1 - wet; t.links.new(r, q.inputs[0]); t.links.new(q.outputs[0], p.inputs['Roughness'])
    if n: nm = t.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = bump; t.links.new(n, nm.inputs[1]); t.links.new(nm.outputs[0], p.inputs['Normal'])
    return m

def wavy(x, z, seed=0):
    """Soft rolling, about -1 to 1. Far away only the long waves are left."""
    far = max(0.0, max(abs(x), abs(z)) - 14); fine = 1 / (1 + far * 0.25)
    return fine * (math.sin(x * 0.31 + seed) * math.cos(z * 0.27 + seed * 1.7) + 0.5 * math.sin(x * 0.83 + z * 0.41 + seed * 2.3) + 0.25 * math.sin(x * 1.9 - z * 1.3 + seed)) / 1.75

def paint(name, colour, rough=0.6, metal=0.0, glow=0.0, clear=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*colour, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if glow: p.inputs['Emission Color'].default_value = (*colour, 1); p.inputs['Emission Strength'].default_value = glow
    if clear: p.inputs['Transmission Weight'].default_value = clear; p.inputs['IOR'].default_value = 1.33
    return m

#: Half as wide and half as deep as the open book: on a wide screen, or on an upright phone, whose book is narrower.
BOOKS = {'wide': (3.0, 1.75), 'tall': (2.15, 1.8)}
SHAPE = ['wide']
class Spot:
    """Where a recipe is being followed. The ground is at 0, and the page is at `top`."""
    def __init__(self, name):
        self.wide, self.deep = BOOKS[SHAPE[0]]
        n = int(name.split('-')[1]); self.name = name; self.top = round(max(0.13 + 0.042 * (5 - n), 0.136 if n == 1 else 0.13 + 0.042 * (n - 1)) + 0.004, 3)
        self.dice = random.Random(sum(ord(c) * (i + 3) for i, c in enumerate(name))); self.exposure = 0.95; self.night = 0; self.haze = [0.74, 0.81, 0.88]; self.mist = 62; self.thick = 0.2; self.clear_to = 13; self.samples = 10; self.lens = 0.003; self.cols = {}
        self.lamp = (-5.6, 6.6, 4.1); self.sun_colour = '#ffe9cc'; self.sun_power = 0; self.photo_sun = 2.6
        self.fill = 1.0  # More than 1 where the sun stands behind everybody: extra light from the sky, for them alone.
    def sky(self, photo, look, res='8k', ev=0.95, sun=1.5, colour=(1, .93, .82), photo_sun=2.6, strength=1.0, high=None):
        """`look` is which part of the photograph is behind the book, from 0 at its left edge to 1 at its right."""
        w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree
        env = t.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(fetched('hdri', photo, res)); env.interpolation = 'Cubic'
        turn = t.nodes.new('ShaderNodeMapping'); co = t.nodes.new('ShaderNodeTexCoord'); t.links.new(co.outputs['Generated'], turn.inputs[0]); t.links.new(turn.outputs[0], env.inputs[0]); t.links.new(env.outputs[0], t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value = strength
        az, el = find_sun(env.image); theta = -(look - 0.5) * 2 * math.pi - math.pi / 2; turn.inputs['Rotation'].default_value = (0, 0, theta)
        a = az - theta; el = math.radians(high) if high else max(el, math.radians(9)); d = (math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)); self.lamp = (d[0] * 9.6, d[2] * 9.6, -d[1] * 9.6)
        self.exposure, self.sun_power, self.photo_sun = ev, sun, photo_sun; self.sun_colour = '#%02x%02x%02x' % tuple(int(255 * min(1, c) ** 0.4545) for c in colour)
        if sun: globals()['sun'](sun, colour, self.lamp)
        print('sun from', [round(v, 1) for v in self.lamp], 'elevation', round(math.degrees(el)), flush=True)
    def get(self, name, kind='model', alive_=True, tint=(1, 1, 1), through=0.4):
        if (name, tint) not in self.cols:
            c = bring(fetched(kind, name) if kind == 'model' else f'{S}/{name}/model.glb', name); self.cols[name, tint] = alive(c, through, tint) if alive_ and kind == 'model' else c
        return self.cols[name, tint]
    def land(self, mat, rise=0.5, near=3.7, front=13, back=170, seed=0, far=0.0, shape=None):
        """Ground out to the horizon: flat round the book, then rolling. `far` lifts it towards the back."""
        import numpy as np
        xs = np.concatenate([-np.geomspace(150, 10, 34), np.linspace(-9.7, 9.7, 78), np.geomspace(10, 150, 34)]); zs = np.concatenate([-np.geomspace(back, 9, 60), np.linspace(-8.8, front, 96)]); v = []
        for z in zs:
            for x in xs:
                out = max(abs(x) - near, abs(z) - near * 0.72, 0); k = min(1, out / 5); k = k * k * (3 - 2 * k) * (0.3 if z > 2 else 1)
                h = rise * k * wavy(x, z, seed) * (1 + max(0, -z - 8) * 0.012) + far * max(0, -z - 6) ** 1.2 * 0.02 * (1 + 0.5 * wavy(x * 0.1, z * 0.1, seed + 3))
                v.append(at(x, h + (shape(x, z) if shape else 0), z))
        n = len(xs); f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n - 1)]
        me = bpy.data.meshes.new('land'); me.from_pydata(v, [], f); me.materials.append(mat); o = bpy.data.objects.new('land', me); bpy.context.scene.collection.objects.link(o)
        for q in me.polygons: q.use_smooth = True
        if me.polygons[0].normal.z < 0: me.flip_normals()
        self.height = lambda x, z: (lambda out: (lambda k: rise * k * k * (3 - 2 * k) * (0.3 if z > 2 else 1) * wavy(x, z, seed) * (1 + max(0, -z - 8) * 0.012) + far * max(0, -z - 6) ** 1.2 * 0.02 * (1 + 0.5 * wavy(x * 0.1, z * 0.1, seed + 3)) + (shape(x, z) if shape else 0))(min(1, out / 5)))(max(abs(x) - near, abs(z) - near * 0.72, 0))
        return o
    def book(self, mat, board=(.35, .03, .02)):
        """The open book, with this ground on its pages."""
        t, w, d = self.top, self.wide, self.deep; made = [slab(-w - 0.1, w + 0.1, -d - 0.1, d + 0.1, 0.13, paint('board', board), 0.13, 0.03), slab(-w, w, -d, d, t - 0.004, paint('pages', (.62, .57, .47), 0.9), t - 0.13, 0.012), slab(0.005 - w, w - 0.005, 0.005 - d, d - 0.005, t, mat, 0.012, 0.004)]
        for o in made: o['book'] = 1
        return made
    def on_page(self, x, z): return abs(x) < self.wide + 0.02 and abs(z) < self.deep + 0.02
    def ground(self, x, z): return self.top if self.on_page(x, z) else self.height(x, z)
    def put(self, thing, x, z, tall=None, turn=0, scale=None, sink=0.0, **kw):
        """Stands something on whatever ground there is."""
        c = self.get(thing, **kw); return stand(c, x, z, height=tall, scale=scale, turn=turn, y=self.ground(x, z) - sink)
    def strew(self, things, n, x0, x1, z0, z1, tall, clear=None, sink=0.02, upright=0, **kw):
        """Many of something, here and there, never where `clear` says somebody has to stand."""
        things = [things] if isinstance(things, str) else things; r = self.dice; done = tries = 0
        plants = [q for t in things for q in apart(self.get(t, **kw))]; n = round(n * min(4, len(plants) / len(things)))
        while done < n and tries < n * 12:
            tries += 1; x, z = r.uniform(x0, x1), r.uniform(z0, z1)
            if clear and clear(x, z): continue
            # Nothing tall stands on the book, or between it and the reader.
            high = tall[1] if isinstance(tall, tuple) else tall
            if high > 0.45 and abs(x) < self.wide + 0.3 + min(high, 2) * 0.35 and -2.1 - min(high, 1.5) * 0.3 < z < 4.8: continue
            plant, share = r.choice(plants); size = (r.uniform(*tall) if isinstance(tall, tuple) else tall) * max(share, 0.45)
            stand(plant, x, z, height=size, turn=r.uniform(0, 360), y=self.ground(x, z) - sink); done += 1
    def turf(self, things, many, tall=1.0, x0=-9, x1=9, z0=-9, z1=8, cell=0.5, thin=None, seed=1, page=0.55, lean=10, tint=(1, 1, 1), kinds=5, through=0.4, front=2.35):
        """Grass and small plants everywhere, but not in `front` of the book, where tall ones would hide it. `thin(x, z)` says how much of it grows at a place, from 0 to 1. On the page it is shorter."""
        r = random.Random(seed + 77); cols = [self.get(t, tint=tint, through=through) for t in things]; objects = [o for c in cols for o in c.objects]; patches = []
        for share in (1.0, 0.5, 0.22):
            row = []
            for k in range(kinds):
                c = bpy.data.collections.new(f'turf{seed}-{share}-{k}'); row.append(c)
                for _ in range(max(1, round(many * share * cell * cell))):
                    o = r.choice(objects); e = bpy.data.objects.new('p', o.data); base = o.matrix_world.copy(); base.translation = Vector()
                    e.matrix_world = Matrix.Translation(((r.random() - 0.5) * cell * 1.1, (r.random() - 0.5) * cell * 1.1, 0)) @ Matrix.Rotation(r.random() * 6.283, 4, 'Z') @ Matrix.Rotation(math.radians(r.uniform(-lean, lean)), 4, 'X') @ Matrix.Scale(METRE * r.uniform(0.6, 1.3), 4) @ base; c.objects.link(e)
            patches.append(row)
        x = x0 + cell / 2
        while x < x1:
            z = z0 + cell / 2
            while z < z1:
                k = thin(x, z) if thin else 1.0
                if k > 0.08 and not (not self.on_page(x, z) and abs(x) < self.wide + 0.35 + (front - 2.35) * 0.2 and -2.0 < z < front):
                    e = bpy.data.objects.new('turf', None); e.instance_type = 'COLLECTION'; e.instance_collection = r.choice(patches[0 if k > 0.72 else 1 if k > 0.36 else 2]); h = tall * (page if self.on_page(x, z) else min(1, 0.45 + max(0, z - 2.3) * 0.4) if abs(x) < self.wide + 0.6 and 0 < z < 3.8 else 1) * (0.75 + 0.5 * k)
                    e.matrix_world = Matrix.Translation(at(x, self.ground(x, z) - 0.01, z)) @ Matrix.Rotation(r.randrange(4) * math.pi / 2, 4, 'Z') @ Matrix.Diagonal((1, 1, h, 1)); bpy.context.scene.collection.objects.link(e)
                z += cell
            x += cell
    def track(self, mat, middle, half, x0=-40, x1=40, seed=0, soft=0.42):
        """A path along the ground, over the page and off both ends of it. `middle(x)` is where it runs. Its edges are ragged."""
        import numpy as np
        xs = np.unique(np.concatenate([np.linspace(x0, -6, 60), np.linspace(-6, 6, 120), np.linspace(6, x1, 60)])); across = 9 if half < 1 else 85; v, e, f = [], [], []; edge_ = self.deep + 0.02
        for x in xs:
            for j in range(across):
                k = j / (across - 1) * 2 - 1; z = middle(x) + k * half * 1.35; v.append(at(x, self.ground(x, z) + 0.008, z)); e.append(abs(k))
        n = len(xs)
        for i in range(n - 1):
            steps = (abs(xs[i]) - self.wide - 0.02) * (abs(xs[i + 1]) - self.wide - 0.02) < 0
            for j in range(across - 1):
                square = (i * across + j, (i + 1) * across + j, (i + 1) * across + j + 1, i * across + j + 1); beside = [abs(v[q][1]) < edge_ for q in square]
                # It goes past the book, and over it, but not up its sides.
                if (steps and any(beside)) or (any(beside) and not all(beside) and min(abs(v[q][0]) for q in square) < self.wide + 0.02): continue
                f.append(square)
        me = bpy.data.meshes.new('track'); me.from_pydata(v, [], f); edge = me.attributes.new('edge', 'FLOAT', 'POINT'); edge.data.foreach_set('value', e)
        m = mat.copy(); t = m.node_tree; p = t.nodes['Principled BSDF']; a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'edge'; nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.5; nz.inputs['Detail'].default_value = 8; co = t.nodes.new('ShaderNodeTexCoord'); t.links.new(co.outputs['Object'], nz.inputs['Vector'])
        s = t.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = 1.1; s.inputs[2].default_value = -0.55; t.links.new(nz.outputs[0], s.inputs[0]); q = t.nodes.new('ShaderNodeMath'); q.operation = 'ADD'; t.links.new(a.outputs['Fac'], q.inputs[0]); t.links.new(s.outputs[0], q.inputs[1])
        r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = 1 - soft, 0.92, 1, 0; t.links.new(q.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], p.inputs['Alpha'])
        me.materials.append(m); o = bpy.data.objects.new('track', me); bpy.context.scene.collection.objects.link(o)
        if me.polygons[0].normal.z < 0: me.flip_normals()
        return o
    def water(self, level, x0, x1, z0, z1, deep=(.012, .035, .032), waves=0.12, scale=2.2, rough=0.03):
        """Still or rippled water, as dark as deep water is, with the sky in it."""
        me = bpy.data.meshes.new('water'); me.from_pydata([at(x0, level, z1), at(x1, level, z1), at(x1, level, z0), at(x0, level, z0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('water', me); bpy.context.scene.collection.objects.link(o)
        m = paint('water', deep, rough); t = m.node_tree; p = t.nodes['Principled BSDF']; p.inputs['IOR'].default_value = 1.333; p.inputs['Specular IOR Level'].default_value = 0.6; co = t.nodes.new('ShaderNodeTexCoord'); last = None
        for k, (much, size) in enumerate(((1, 1), (0.5, 3.1))):
            nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * size; nz.inputs['Detail'].default_value = 5; mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.55, 1.6, 1); mp.inputs['Rotation'].default_value = (0, 0, 0.3 * k); t.links.new(co.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], nz.inputs['Vector'])
            b = t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = waves * much; b.inputs['Distance'].default_value = 0.12 / size; t.links.new(nz.outputs[0], b.inputs['Height'])
            if last: t.links.new(last.outputs[0], b.inputs['Normal'])
            last = b
        t.links.new(last.outputs[0], p.inputs['Normal']); o.data.materials.append(m); return o

# --- for the recipes ------------------------------------------------------------------------------

def register():
    """A list of places, and a mark to put on the recipe of each."""
    places = {}
    def place(name):
        def keep(make): places[name] = make; return make
        return keep
    return places, place
def oval(cx, cz, rx, rz):
    """Room on the page. It is measured on the wide book, and moves inwards on the narrow one, as everybody does."""
    return lambda x, z: math.hypot((x - cx * BOOKS[SHAPE[0]][0] / 3) / rx, (z - cz) / rz) < 1
def any_of(*tests): return lambda x, z: any(t(x, z) for t in tests)
def feet(*spots):
    """Room for whoever stands on the page. Each spot is as in the book: across from -1 to 1, forward from -1 to 1, and how wide."""
    return any_of(*(oval(x * 3, z * 1.75, w, w * 0.62) for x, z, w in spots))
