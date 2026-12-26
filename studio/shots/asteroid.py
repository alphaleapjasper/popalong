"""A very small world to stand on, for the last page of the space book: python3 studio/shots/asteroid.py <out.glb>
About a metre from the middle to the ground, all the way round. Its two moons, and those of Mars, are the same stone further away."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from PIL import Image
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND, Nodes, link, start  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'asteroid'; WORK.mkdir(parents=True, exist_ok=True); SIZE = 2048


def shape(d):
    """How far the ground is from the middle, for every direction."""
    r = np.random.default_rng(11); h = np.ones(len(d))
    for f, a, n in ((1.3, .085, 5), (2.6, .040, 9), (5.5, .016, 14), (12, .0065, 22), (26, .0030, 30), (55, .0014, 34)):
        w = r.standard_normal((n, 3)); w /= np.linalg.norm(w, axis=1, keepdims=True); h += (np.sin(d @ (w * f * r.uniform(.7, 1.3, (n, 1))).T + r.uniform(0, 7, n))).sum(1) * a / math.sqrt(n / 2)
    for i in range(520):
        c = r.standard_normal(3); c /= np.linalg.norm(c); a = .035 * (1 / r.uniform(.012, 1)) ** .50; a = min(a, .34)
        if c[2] > .55 and a > .16: continue
        u = np.arccos(np.clip(d @ c, -1, 1)) / a; m = u < 3; q = u[m]; h[m] += (np.where(q < 1, (q ** 2 - 1) * .30, 0) + np.exp(-((q - 1.02) / np.where(q < 1, .16, .42)) ** 2) * .095) * a * r.uniform(.35, .95)
    return h


def world(name, fine):
    m = bmesh.new(); bmesh.ops.create_icosphere(m, subdivisions=fine, radius=1); me = bpy.data.meshes.new(name); m.to_mesh(me); m.free(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v /= np.linalg.norm(v, axis=1, keepdims=True); me.vertices.foreach_set('co', (v * shape(v)[:, None] * (1.04, .98, .96)).ravel()); me.update(); me.shade_smooth(); return link(bpy.data.objects.new(name, me))


def main():
    start(); s = bpy.context.scene; fine, o = world('fine', 9), world('asteroid', 6)
    n = Nodes('stone'); at = n.place(); got = {}
    for name, size in (('moon_01', 1.5), ('moon_dusted_01', 1.1)):
        for part, space in (('Diffuse', 'sRGB'), ('Displacement', 'Non-Color')): i = n.new('TexImage'); i.projection = 'BOX'; i.projection_blend = .35; i.image = bpy.data.images.load(str(next(FOUND.glob(f'{name}/{part}.*')))); i.image.colorspace_settings.name = space; n.link(n.place(1 / size), i.inputs[0]); got[name, part] = i.outputs[0]
    by = n.noise(at, 1.7, 5, .55, (.4, .62)); c = n.mix(by, got['moon_01', 'Diffuse'], got['moon_dusted_01', 'Diffuse']); g = n.new('RGBToBW'); n.link(c, g.inputs[0]); k = n.maths('ADD', n.maths('MULTIPLY', g.outputs[0], .80), .045); k = n.maths('MULTIPLY', k, n.ramp(n.noise(at, 1.1, 5, .6), .25, .75, .72, 1.25)); warm = n.noise(at, .8, 4, .6, (.35, .65)); t = n.new('CombineColor')
    for i, (a, b) in enumerate(((1.16, 1.00), (.98, .985), (.80, .96))): n.link(n.maths('MULTIPLY', k, n.ramp(warm, 0, 1, a, b)), t.inputs[i])
    b = n.new('Bump'); b.inputs['Strength'].default_value = 1; b.inputs['Distance'].default_value = .012; n.link(n.maths('ADD', n.maths('MULTIPLY', got['moon_01', 'Displacement'], 1.0), n.maths('MULTIPLY', n.noise(at, 60, 8, .7), .35)), b.inputs['Height']); fine.data.materials.append(n.set(colour=t.outputs[0], rough=1.0, normal=b.outputs[0], spec=.0))
    m = bpy.data.materials.new('asteroid'); m.use_nodes = True; t = m.node_tree; o.data.materials.append(m); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=2.4, correct_aspect=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
    e = s.render.bake; e.use_selected_to_active = True; e.cage_extrusion, e.max_ray_distance, e.margin = .03, .07, 12; s.cycles.use_denoising = False; px = {}
    for what, kind, many in (('colour', 'DIFFUSE', 3), ('normal', 'NORMAL', 3), ('ao', 'AO', 14)):
        i = bpy.data.images.new(what, SIZE, SIZE, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; w = t.nodes.new('ShaderNodeTexImage'); w.image = i; t.nodes.active = w; s.cycles.samples = many
        if kind == 'AO': s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .25
        bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind, pass_filter={'COLOR'} if kind == 'DIFFUSE' else set()); a = np.empty(SIZE * SIZE * 4, np.float32); i.pixels.foreach_get(a); px[what] = a.reshape(SIZE, SIZE, 4)[::-1, :, :3].copy()
    ao = nd.gaussian_filter(px['ao'][..., 0], .7); c = np.clip(px['colour'], 0, 1); c = np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); save = lambda f, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f)
    save('colour.png', c); save('normal.png', px['normal']); save('orm.png', np.stack([ao, np.ones_like(ao), ao * 0], -1)); [t.nodes.remove(q) for q in list(t.nodes) if q.type == 'TEX_IMAGE']; p = t.nodes['Principled BSDF']
    def tex(f, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f)); i.image.colorspace_settings.name = space; return i.outputs[0]
    t.links.new(tex('colour.png', 'sRGB'), p.inputs['Base Color']); q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('orm.png', 'Non-Color'), q.inputs[0]); t.links.new(q.outputs[1], p.inputs['Roughness']); t.links.new(q.outputs[2], p.inputs['Metallic']); q = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('normal.png', 'Non-Color'), q.inputs[1]); t.links.new(q.outputs[0], p.inputs['Normal'])
    bpy.data.objects.remove(fine); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_tangents=True, export_image_format='WEBP', export_image_quality=88); print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons))


main()
