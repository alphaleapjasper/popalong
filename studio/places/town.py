"""A small town square: python3 studio/places/town.py. The page is a stretch of the street that runs through it."""
import sys
from kit import *
import time
t0 = time.time(); a = dict(x.split('=') for x in sys.argv[1:]); r = random.Random(4)
sc = start()
sky(f'{S}/golden_gate_hills/golden_gate_hills_{a.get("res", "8k")}.exr', strength=float(a.get('sky', 1)))
sun(2.6)
road, walk, cobble, lawn, dirt = scanned('asphalt_02', 1.6), scanned('pavement_02', 0.9), scanned('cobblestone_floor_04', 0.75), scanned('leafy_grass', 1.3, tint=(.34, .46, .2)), scanned('grass_path_2', 1.4)
Z = (-0.8, 1.2)  # the road, the same as on the page
slab(-40, 40, *Z, -0.02, road)
slab(-40, 40, -3.3, Z[0], 0.03, walk, 0.1, 0.01); slab(-40, 40, Z[1], 2.25, 0.03, walk, 0.1, 0.01)
slab(-60, 60, 2.25, 30, 0.0, lawn); slab(-120, 120, -260, -3.2, -0.05, lawn)
slab(-3.7, 2.9, -36, -3.3, -0.01, cobble)
H = {n: bring(f'{S}/{n}/model.glb', n) for n in ['h-nivelles8', 'h-dijon1', 'h-troyes6', 'h-brussels', 'h-nivelles9', 'h-troyes3', 'h-nivelles2', 'h-troyes4', 'church-fagnolle', 'lamp-victorian']}
def size(n): lo, hi = box(H[n]); return (hi.x - lo.x) * METRE, (hi.y - lo.y) * METRE
def terrace(names, x, z, way):
    """A row of houses side by side. `way`: 0 faces the reader, 1 lines the left of the street and -1 the right."""
    for n in names:
        w, d = size(n)
        if way == 0: stand(H[n], x + w / 2, z - d / 2, scale=METRE); x += w + 0.01
        else: stand(H[n], x - way * d / 2, z - w / 2, scale=METRE, turn=90 * way); z -= w + 0.01
wl = sum(size(n)[0] for n in ['h-troyes3', 'h-brussels'])
terrace(['h-nivelles2', 'h-troyes3', 'h-brussels'], -3.75 - wl - size('h-nivelles2')[0], -3.35, 0)
terrace(['h-nivelles8', 'h-dijon1', 'h-troyes6', 'h-nivelles9', 'h-troyes4'], -3.75, -3.35 - size('h-brussels')[1], 1)
terrace(['h-dijon1', 'h-nivelles9', 'h-troyes6', 'h-nivelles8'], 2.95, -3.35, 0)
terrace(['h-troyes4', 'h-nivelles2', 'h-nivelles8', 'h-brussels', 'h-dijon1'], 2.95, -3.35 - size('h-dijon1')[1], -1)
stand(H['church-fagnolle'], -1.3, -33, scale=METRE * 1.3)
tree, isle = bring(f'{S}/tree_small_02/tree_small_02.gltf'), bring(f'{S}/island_tree_02/island_tree_02.gltf')
stand(tree, -4.6, -2.3, height=3.1); stand(tree, 4.5, -2.35, height=2.7, turn=130); stand(isle, -2.6, -9, height=2.6, turn=50); stand(tree, 1.9, -13, height=3, turn=20); stand(isle, -2.9, -17, height=3, turn=150)
for c in (tree, isle): alive(c, 0.35)
for i in range(60):
    x = r.uniform(-45, 45); z = r.uniform(-95, -38); stand((tree, isle)[i % 2], x, z, height=r.uniform(3.5, 6.5), turn=r.uniform(0, 360), y=-0.1)
for x, z in [(-2.9, -1.15), (3.1, -1.15), (-3.3, -7.5), (2.5, -7.5), (-3.3, -13), (2.5, -13)]: stand(H['lamp-victorian'], x, z, height=1.6)
shrub = bring(f'{S}/shrub_02/shrub_02.gltf')
for x in (-6.4, -5.6, 5.7, 6.5): stand(shrub, x, -3.1, height=0.42, turn=x * 90)
g1, g2, dand = bring(f'{S}/grass_medium_01/grass_medium_01.gltf'), bring(f'{S}/grass_medium_02/grass_medium_02.gltf'), bring(f'{S}/dandelion_01/dandelion_01.gltf')
def verge(n, z0, z1, x0=-9, x1=9):
    for _ in range(n):
        z = z0 + (z1 - z0) * r.random() ** 1.3; yield r.uniform(x0, x1), z, r.uniform(0.7, 1.3)
daisy = bring(f'{S}/flower_gazania/flower_gazania.gltf')
for c in (g1, g2, dand, daisy): alive(c, tint=(.95, 1.1, .8) if c in (g1, g2) else (1, 1, 1))
carpet([g1, g2], -9, 9, 2.42, 8.42, 1100, METRE * 1.15, 1); carpet([dand], -9, 9, 2.6, 8.6, 9, METRE * 2.2, 2, kinds=6); carpet([daisy], -9, 9, 2.6, 8.6, 7, METRE * 1.9, 3, kinds=7)
paint = bpy.data.materials.new('line'); paint.use_nodes = True; pb = paint.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (.72, .7, .64, 1); pb.inputs['Roughness'].default_value = .75
tn = paint.node_tree; nz = tn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 26; nz.inputs['Detail'].default_value = 8; cr = tn.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .4; cr.color_ramp.elements[1].position = .52
co = tn.nodes.new('ShaderNodeTexCoord'); tn.links.new(co.outputs['Object'], nz.inputs['Vector']); tn.links.new(nz.outputs[0], cr.inputs[0]); tn.links.new(cr.outputs[0], pb.inputs['Alpha'])
for i in range(-34, 35):
    x = i * 1.0 + 0.2; up = 0.207 if abs(x) < 2.75 else -0.018
    if abs(abs(x) - 3) > 0.3: slab(x - 0.29, x + 0.29, 0.18, 0.225, up, paint, 0.001)
tall = [alive(bring(f'{S}/{n}/{n}.gltf')) for n in ('flower_gazania', 'dandelion_01', 'grass_medium_01', 'grass_medium_02')]
for side in (-1, 1): carpet(tall, *((side * 5.2 - 1.4, side * 5.2 + 1.4)), 7.2, 9.4, 130, METRE * 2.2, 11 + side, kinds=2)
paper = bpy.data.materials.new('paper'); paper.use_nodes = True; paper.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.8, .77, .7, 1)
red = bpy.data.materials.new('red'); red.use_nodes = True; red.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.35, .03, .02, 1)
slab(-3.1, 3.1, -1.85, 1.85, 0.09, red, 0.06, 0.02); slab(-3, 3, -1.75, 1.75, 0.2, paper, 0.11, 0.015); slab(-3, 3, *Z, 0.205, road, 0.02); slab(-3, 3, -1.75, Z[0], 0.225, walk, 0.05, 0.008); slab(-3, 3, Z[1], 1.75, 0.225, walk, 0.05, 0.008)
for o in list(sc.objects)[-5:]: o['book'] = 1
for o in sc.objects:
    if o.name.startswith('Cube') and o.location.length < 1 and len(o.data.vertices) and max(v.co.z for v in o.data.vertices) > 0.2: o['book'] = 1
bus = bring(f'{S}/bus-regent/model.glb', 'bus')
p = bpy.data.materials['aec_regent_iii_newai_all'].node_tree.nodes.get('Principled BSDF') if 'aec_regent_iii_newai_all' in bpy.data.materials else None
for m in bus.objects:
    for s in m.material_slots:
        b = s.material.node_tree.nodes.get('Principled BSDF')
        if b: print(s.material.name, [round(v, 2) for v in b.inputs['Base Color'].default_value][:3], round(b.inputs['Roughness'].default_value, 2), round(b.inputs['Metallic'].default_value, 2), round(b.inputs['Alpha'].default_value, 2)) if m.name.endswith('00') else None
stand(bus, 0.25, 0.1, height=1.55, turn=90 + 14, y=0.21).name = 'the bus'
save('town'); print('built', round(time.time() - t0), flush=True)
