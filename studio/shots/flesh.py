"""Tools for growing animals as one body, like something that is alive: a shape made of soft masses, a skeleton inside it, colours, and fur that is combed.
Everything looks towards -y in Blender, which is towards the reader in the app. The left side is grown, and the right one is its mirror image."""
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy import ndimage as nd
from skimage.measure import marching_cubes

from kit import link, mesh_of


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Space:
    """Places, and how far they are from the masses that make up a body. Everything is the same on both sides."""
    def __init__(self, P): self.x, self.y, self.z = P; self.ax = np.abs(self.x)
    def ball(self, c, r):
        r = np.broadcast_to(np.asarray(r, float), 3); a, b, d = (self.ax - c[0]) / r[0], (self.y - c[1]) / r[1], (self.z - c[2]) / r[2]; q = np.sqrt(a * a + b * b + d * d)
        return (q - 1) * r[0] if r.min() == r.max() else (q - 1) * q / np.maximum(np.sqrt((a / r[0]) ** 2 + (b / r[1]) ** 2 + (d / r[2]) ** 2), 1e-6)
    def bone(self, a, b, ra, rb): a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((self.ax - a[0]) * d[0] + (self.y - a[1]) * d[1] + (self.z - a[2]) * d[2]) / (d @ d), 0, 1); return np.sqrt((self.ax - a[0] - t * d[0]) ** 2 + (self.y - a[1] - t * d[1]) ** 2 + (self.z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)
    def frame(self, a, b, face):
        """Coordinates along something flat, such as an ear: across it, through it and along it (0 to 1). `face` is where its hollow side looks."""
        a, b = np.array(a, float), np.array(b, float); w = b - a; long = np.linalg.norm(w); w /= long; f = np.array(face, float); f -= w * (f @ w); f /= np.linalg.norm(f); u = np.cross(f, w); q = np.stack([self.ax - a[0], self.y - a[1], self.z - a[2]]); return np.tensordot(u, q, 1), np.tensordot(f, q, 1), np.tensordot(w, q, 1) / long, long


def noise(v, size, seed): g = nd.gaussian_filter(np.random.default_rng(seed).standard_normal((40, 40, 40)), .8, mode='wrap'); g /= g.std(); return nd.map_coordinates(g, (v / size % 40).T, order=1, mode='grid-wrap')


def paint(work, name, dye=(1, 1, 1), rough=.5, metal=0.0, alpha=1.0, **pictures):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*dye, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha
    def tex(f, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(work / f)); i.image.colorspace_settings.name = space; return i.outputs[0]
    if 'colour' in pictures: t.links.new(tex(pictures['colour'], 'sRGB'), p.inputs['Base Color'])
    if 'orm' in pictures: q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex(pictures['orm'], 'Non-Color'), q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic'])
    if 'normal' in pictures: q = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex(pictures['normal'], 'Non-Color'), q.inputs[1]); t.links.new(q.outputs[0], p.inputs['Normal'])
    return m


class Body:
    """`shape(P)` gives how far places are from the skin and from each part, `skin(v, n, parts)` a colour, a roughness and a coat: which way hair is combed, and how long it is."""
    def __init__(self, name, work, joints, up, shape, skin, low, high, step=.0024, tris=16000, size=1024, spread=.016, stiff=(), bumps=None, cage=(.004, .011)):
        self.name, self.work, self.shape = name, work, shape; work.mkdir(parents=True, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; low, high = np.array(low), np.array(high)
        n = np.ceil((high - low) / step).astype(int); G = np.meshgrid(*((low[i] + np.arange(n[i]) * step).astype(np.float32) for i in range(3)), indexing='ij'); d, _ = shape(G); v, f, _, _ = marching_cubes(nd.gaussian_filter(d, .55), 0, spacing=(step,) * 3); v += low; print('fine', len(v)); del G, d
        me = bpy.data.meshes.new('fine'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); fine = link(bpy.data.objects.new('fine', me)); me.shade_smooth()
        if sum(p.normal.dot(p.center - Vector(v.mean(0))) for p in list(me.polygons)[::37]) < 0: me.flip_normals()
        normal = np.empty(len(v) * 3); me.vertices.foreach_get('normal', normal); normal = normal.reshape(-1, 3); _, parts = shape(v.T); c, rough, coat = skin(v, normal, parts); put = lambda k, q: me.color_attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([q, np.ones((len(q), 1))], 1).astype(np.float32).ravel()); put('dye', c); put('shine', np.stack([coat[:, 3] * 20, rough, rough * 0], 1))
        m = bpy.data.materials.new('fine'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; a, b = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeVertexColor'); a.layer_name, b.layer_name = 'dye', 'shine'; t.links.new(a.outputs[0], p.inputs['Base Color']); t.links.new(b.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1; me.materials.append(m)
        if bumps: bumps(t, p)
        o = link(fine.copy()); o.data = me.copy(); o.name = 'skin'; self.pick(o); z = o.modifiers.new('fewer', 'DECIMATE'); z.ratio = tris / len(f); bpy.ops.object.modifier_apply(modifier=z.name); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.005); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); o.data.uv_layers[0].name = 'UVMap'
        k = bpy.data.materials.new('b'); k.use_nodes = True; t = k.node_tree; o.data.materials.clear(); o.data.materials.append(k); s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; e = s.render.bake; e.use_selected_to_active = True; e.cage_extrusion, e.max_ray_distance, e.margin = *cage, 10; got = {}
        for what, kind, samples in (('colour', 'DIFFUSE', 4), ('shine', 'EMIT', 4), ('normal', 'NORMAL', 8), ('ao', 'AO', 24)):
            img = bpy.data.images.new(what, size, size, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples
            if what == 'ao': [m.node_tree.links.remove(k_) for k_ in list(p.inputs['Normal'].links)]; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .10
            bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind, **({'pass_filter': {'COLOR'}} if kind == 'DIFFUSE' else {})); q = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(q); got[what] = q.reshape(size, size, 4)[::-1, :, :3].copy()
        ao = nd.gaussian_filter(got['ao'][:, :, 0], 1); save = lambda n_, q: Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(work / f'{name}-{n_}.png'); save('colour', srgb(got['colour'])); save('normal', got['normal']); save('orm', np.stack([np.maximum(ao, .12), got['shine'][:, :, 1], ao * 0], -1)); bpy.data.objects.remove(fine)
        o.data.materials.clear(); o.data.materials.append(paint(work, name, colour=f'{name}-colour.png', orm=f'{name}-orm.png', normal=f'{name}-normal.png')); self.skin = o; w = self.w = np.array([q.co[:] for q in o.data.vertices]); nw = np.array([q.normal[:] for q in o.data.vertices]); _, parts = shape(w.T); coat = skin(w, nw, parts)[2]
        # Which way its hair lies, along the skin.
        comb = coat[:, :3] - nw * (coat[:, :3] * nw).sum(1, keepdims=True); comb /= np.maximum(np.linalg.norm(comb, axis=1, keepdims=True), 1e-6); put_ = o.data.attributes.new('_comb', 'FLOAT_VECTOR', 'POINT'); put_.data.foreach_set('vector', np.stack([comb[:, 0], comb[:, 2], -comb[:, 1]], 1).astype(np.float32).ravel()); hair = o.data.attributes.new('_hair', 'FLOAT', 'POINT'); hair.data.foreach_set('value', coat[:, 3].astype(np.float32))
        self.rig(joints, up, parts, spread, stiff)

    @staticmethod
    def pick(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o

    def rig(self, joints, up, parts, spread, stiff):
        """The bones, and how much of its skin goes with each."""
        names = self.names = {}
        for k, p in joints.items():
            names[k] = (Vector(p), up.get(k))
            if k.endswith('L') or 'L' in k: names[k.replace('L', 'R', 1)] = (Vector((-p[0], p[1], p[2])), (up.get(k) or '').replace('L', 'R', 1) or None)
        data = bpy.data.armatures.new(self.name); rig = self.bones = link(bpy.data.objects.new(self.name, data)); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
        for k, (at, _) in names.items(): b = data.edit_bones.new(k); b.head = at; b.tail = at + Vector((0, 0, .03)); b.roll = 0
        for k, (_, u) in names.items():
            if u: data.edit_bones[k].parent = data.edit_bones[u]
        bpy.ops.object.mode_set(mode='OBJECT'); o, w = self.skin, self.w; order = [k for k in joints if k in parts]; near = np.stack([parts[k] for k in order], 1); wide = np.array([spread if isinstance(spread, float) else spread.get(k, spread['']) for k in order]); g = np.exp(-np.maximum(near - near.min(1, keepdims=True), 0) / wide); mirrored = np.abs(w) * (1, 0, 0) + w * (0, 1, 1)
        for a, b, soft in stiff:  # A joint bends over a little length, not in one line.
            i, j = order.index(a), order.index(b); axis = np.array(joints[a]) - np.array(joints[b]); axis /= np.linalg.norm(axis); q = (mirrored - joints[a]) @ axis; both = g[:, i] + g[:, j]; k = smooth(-soft, soft, q); inside = np.maximum(g[:, i], g[:, j]) > .35; g[:, i] = np.where(inside, both * k, g[:, i]); g[:, j] = np.where(inside, both * (1 - k), g[:, j])
        g /= g.sum(1, keepdims=True); self.groups = {k: o.vertex_groups.new(name=k) for k in names}
        for i, row in enumerate(g):
            for j in np.argsort(row)[-4:]:
                if row[j] > .01: k = order[j]; k = k.replace('L', 'R', 1) if 'L' in k and w[i, 0] < 0 else k; self.groups[k].add([i], float(row[j]), 'REPLACE')
        self.bind(o)

    def key(self, name, move):
        """Another way for its face to be, written down as another shape of the same skin."""
        o = self.skin
        if not o.data.shape_keys: o.shape_key_add(name='Basis')
        o.shape_key_add(name=name).data.foreach_set('co', (self.w + move).astype(np.float32).ravel()); o.data.shape_keys.key_blocks[name].value = 0

    def bind(self, q, bone=None, weights=None):
        q.parent = self.bones; r = q.modifiers.new('rig', 'ARMATURE'); r.object = self.bones
        if bone: q.vertex_groups.new(name=bone).add(list(range(len(q.data.vertices))), 1.0, 'REPLACE')
        for k, w in (weights or {}).items(): z = q.vertex_groups.new(name=k); [z.add([i], float(x), 'REPLACE') for i, x in enumerate(w) if x > .01]
        return q

    def add(self, name, m, mat, bone=None, weights=None):
        q = mesh_of(name, m, mat); q.data.shade_smooth()
        if not q.data.uv_layers: q.data.uv_layers.new(name='UVMap')
        return self.bind(q, bone, weights)

    def eye(self, side, at, r, ball, wet, lid, turn=0.0, upper=(40, 150), lower=(-44, -140), tip=0.0):
        """An eye, the film of water on it, and two lids that turn about it."""
        sx = 1 if side == 'L' else -1; at = np.array(at) * (sx, 1, 1); t = Matrix.Rotation(math.radians(turn * sx), 4, 'Z') @ Matrix.Rotation(math.radians(tip), 4, 'X'); back = t.inverted(); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=36, v_segments=24, radius=r * .965); uv = m.loops.layers.uv.new('UVMap')
        for f in m.faces:
            for l in f.loops: q = back @ l.vert.co; l[uv].uv = (.5 + q.x / r / .965 * .5, .5 + q.z / r / .965 * .5)
        m.transform(Matrix.Translation(at)); self.add(f'eye{side}-shape', m, ball, f'eye{side}'); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=36, v_segments=24, radius=r); m.transform(Matrix.Translation(at)); q = self.add(f'wet{side}', m, wet, f'eye{side}'); q.data.uv_layers[0].data.foreach_set('uv', np.tile(np.float32((1, 0)), len(q.data.loops)))
        for part, keep, k in (('upper', upper, 1.045), ('lower', lower, 1.036)):
            m = bmesh.new(); uv = m.loops.layers.uv.new('UVMap'); rows, cols = 12, 26; g = []
            for i in range(rows + 1):
                e = math.radians(keep[0] + (keep[1] - keep[0]) * i / rows); g.append([m.verts.new(Vector(at) + t @ (Vector((math.sin(a), -math.cos(a) * math.cos(e), math.cos(a) * math.sin(e))).normalized() * r * k * (1 + .035 * math.exp(-(i / 1.1) ** 2)))) for a in (math.radians(-98 + 196 * j / cols) for j in range(cols + 1))])
            for i in range(rows):
                for j in range(cols):
                    for l, (u, v) in zip(m.faces.new((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])).loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[uv].uv = (u / cols, v / rows)
            q = self.add(f'{part}{side}-shape', m, lid, f'{part}{side}')
            if sum(p.normal.dot(p.center - Vector(at)) for p in q.data.polygons) < 0: q.data.flip_normals()

    def save(self, out):
        bpy.ops.wm.save_as_mainfile(filepath=str(out.with_suffix('.blend'))); bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_animations=False, export_yup=True, export_morph_normal=False, export_tangents=True, export_attributes=True, export_vertex_color='NONE'); print('written', out.stat().st_size // 1024, 'KB', {q.name: len(q.data.polygons) for q in bpy.data.objects if q.type == 'MESH'})
