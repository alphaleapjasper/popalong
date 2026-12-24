"""Builds real places in Blender. The app's measures: x to the right, y up, z to the reader; here that is (x, -z, y)."""
import math, os, random, sys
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
    sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 12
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
    w, h = img.size; px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px); lum = px.reshape(h, w, 4)[..., :3].sum(-1)
    y, x = np.unravel_index(np.argmax(lum), lum.shape)
    u, v = (x + 0.5) / w, (y + 0.5) / h
    return -(u - 0.5) * 2 * math.pi, (v - 0.5) * math.pi
def bring(path, name=None):
    sc = bpy.context.scene; before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in sc.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == 'MESH']
    for o in meshes:
        m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    for o in new:
        if o.type != 'MESH': bpy.data.objects.remove(o)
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
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.data.transform(Matrix.Translation(at((x0 + x1) / 2, top - thick / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, z1 - z0, thick, 1)))
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    o.data.materials.append(mat); return o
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
