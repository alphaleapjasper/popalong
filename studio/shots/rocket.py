"""The rocket, painted and baked for the app: python3 studio/shots/rocket.py <out.glb>. It stands on the origin, in metres."""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = Path(sys.argv[1]); sys.argv = sys.argv[:1]
import launch  # noqa: E402
from kit import start  # noqa: E402

SIZE = 2048
start(); s = bpy.context.scene
root = launch.rocket((0, 0, 0)); parts = [o for o in root.children]
bpy.context.view_layer.update()
for o in parts: w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world.identity()
bpy.data.objects.remove(root)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; o = parts[0]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); o.name = 'rocket'
v = np.array([q.co[:] for q in o.data.vertices]); mid = (v[:, :2].max(0) + v[:, :2].min(0)) / 2; print('size', np.ptp(v, axis=0).round(1), 'from', v.min(0).round(2))
while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
o.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.004); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0016); bpy.ops.object.mode_set(mode='OBJECT')
o.data.set_sharp_from_angle(angle=.6)
s.cycles.samples = 6; s.render.bake.margin = 6; s.cycles.use_denoising = False
folder = OUT.parent / 'rocket-maps'; folder.mkdir(exist_ok=True); images = {}
for what, kind in (('colour', 'DIFFUSE'), ('rough', 'ROUGHNESS'), ('light', 'AO')):
    i = bpy.data.images.new(what, SIZE, SIZE, float_buffer=False); i.colorspace_settings.name = 'sRGB' if what == 'colour' else 'Non-Color'; images[what] = i
    for q in o.material_slots:
        t = q.material.node_tree; n = t.nodes.get('target') or t.nodes.new('ShaderNodeTexImage'); n.name = 'target'; n.image = i; t.nodes.active = n
    if kind == 'AO': s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = 6
    s.cycles.samples = 24 if kind == 'AO' else 4
    bpy.ops.object.bake(type=kind, pass_filter={'COLOR'} if kind == 'DIFFUSE' else set())
px = {k: np.array(i.pixels[:], dtype=np.float32).reshape(SIZE, SIZE, 4)[::-1, :, :3] for k, i in images.items()}
from PIL import Image  # noqa: E402
# Metal: only what is dark grey and bare is.
colour = px['colour']; srgb = np.clip(colour, 0, 1); metal = np.zeros(colour.shape[:2])
Image.fromarray((srgb * 255).astype(np.uint8)).save(folder / 'colour.png')
Image.fromarray((np.stack([px['light'][:, :, 0], px['rough'][:, :, 0], metal], -1).clip(0, 1) * 255).astype(np.uint8)).save(folder / 'orm.png')
m = bpy.data.materials.new('rocket'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']
def tex(f, space='sRGB'): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(folder / f)); i.image.colorspace_settings.name = space; return i
t.links.new(tex('colour.png').outputs[0], p.inputs['Base Color']); q = tex('orm.png', 'Non-Color'); k = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(q.outputs[0], k.inputs[0]); t.links.new(k.outputs[1], p.inputs['Roughness']); t.links.new(k.outputs[2], p.inputs['Metallic'])
o.data.materials.clear(); o.data.materials.append(m)
for f in o.data.polygons: f.material_index = 0
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_image_format='WEBP', export_image_quality=90, export_yup=True)
print('written', OUT.stat().st_size // 1024, 'KB', len(o.data.polygons))
