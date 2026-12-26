"""The police car, after "80s Generic police car" by Daniel Zhabotinsky: python3 studio/shots/police.py <out.glb> [size of its picture]
In metres, its nose towards -y, on its wheels. It is a mirror image of the model, because here they drive on the other side: so its driver sits next to us.
What was written on it is gone, and it has our own words, its own number plate, lamps that the app can light, and the window next to its driver is down."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link, start  # noqa: E402
from scan import LUMA, Own, apart, coloured, dress, faces, grain, group, light, step, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; WORK = OUT.parent / 'police'
#: Its axles as (y, z), how far its wheels are from the middle, and the middle of its steering wheel.
FRONT, REAR, OUTER, HELM = (-1.455, .297), (1.205, .297), .735, (-.34, -.40, .84)
DROP = ('Engine_bay', 'Hood_inner', 'Trunk_door_inner', 'Grill_badges', 'Trunk_badges', 'Numberplate', 'Door_Glass_FL', 'Fender_Front_Inner')
INK = (.014, .020, .055)
LOOKS = {'ink': (INK, .3, 0), 'pale': ((.74, .74, .72), .3, 0), 'dark': ((.02, .02, .022), .5, 0)}


def wear(c, r, z, p, n, shade, mine):
    """Black and white paint with rain on it, chrome that shines, and the road on whatever is low."""
    x, y, h = p.T; grey = c.max(-1) - c.min(-1) < .03; l = c @ LUMA; out = (np.abs(x) > .60) | (h > 1.30) | (np.abs(y) > 1.0); white = ~mine & (l > .9); black = ~mine & (l < .004) & out
    c = np.where(white[:, None], np.array([.76, .76, .74], np.float32), np.where(black[:, None], np.array([.0085, .0095, .013], np.float32), c)); r = np.where(white | black, .14 + .10 * step(grain(p, 5, 4, 5), .5, .8), r)
    chrome = ~mine & grey & (l > .30) & (l < .85) & out & (h > .28); z = np.where(chrome, .95, z); r = np.where(chrome, .13 + .12 * step(grain(p, 14, 3, 7), .45, .75), r); c = np.where(chrome[:, None], .80, c)
    low = step(h, .62, .16) * step(grain(p, 4, 5, 11), .38, .66) * .5 * (h > .02) * (np.abs(x) > .5); mud = np.array([.075, .055, .038], np.float32) * (.7 + .6 * grain(p, 30, 3, 6))[:, None]; return c * (1 - low[:, None]) + mud * low[:, None], r * (1 - low) + .75 * low, z * (1 - low)


def lenses(o):
    """The two halves of its light bar, each with a colour of its own."""
    def half(way):
        def build(b): b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().x * way < 0], context='FACES')
        return build
    red, blue = coloured('red', (.55, .010, .008), half(-1), .82, .08), coloured('blue', (.010, .045, .60), half(1), .82, .08)
    for q in (red, blue):
        while q.data.uv_layers: q.data.uv_layers.remove(q.data.uv_layers[0])
    return red, blue


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); bring('a-police'); move = Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 1.5), (0, 0, 0, 1))); cars = [o for o in bpy.data.objects if o.type == 'MESH']
    for o, m in [(o, move @ o.matrix_world) for o in cars]: o.parent = None; o.data = o.data.copy(); o.data.transform(m); o.data.flip_normals(); o.matrix_world = Matrix.Identity(4)
    for i in bpy.data.images:  # a bake that comes out quite black counts as one that missed
        if i.has_data or i.size[0]: a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); a.reshape(-1, 4)[:, :3].clip(.03, 1, out=a.reshape(-1, 4)[:, :3]); i.pixels.foreach_set(a); i.update()
    for o in list(bpy.data.objects):
        if o not in cars: bpy.data.objects.remove(o)
    for o in list(cars):
        if o.name.startswith(DROP): cars.remove(o); bpy.data.objects.remove(o)
    pick = lambda *names: [o for o in cars if o.name.startswith(names)]; clear = pick('Door_Glass', 'Wiendshield', 'Windows_rear'); bar = pick('Lightbar_glass')[0]; tyres = pick('Wheel_'); helm = pick('Steering_wheel'); rest = [o for o in cars if o not in (*clear, bar, *tyres, *helm)]
    b = bmesh.new(); [b.from_mesh(o.data) for o in rest]; tree = BVHTree.FromBMesh(b); b.free()
    def join(own, name): own = [link(o.copy()) for o in own]; [setattr(o, 'data', o.data.copy()) for o in own]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in own]; bpy.context.view_layer.objects.active = own[0]; bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; q.name = name; return q
    wheel = pick('Wheel_RR'); parts = [join(rest, 'body'), join(helm, 'helm'), join(wheel, 'wheel')]; s = join([*rest, *helm, *wheel], 'all of it'); [bpy.data.objects.remove(o) for o in cars if o not in (*clear, bar)]
    for o in parts: b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.to_mesh(o.data); b.free()
    side = lambda a: Matrix.Rotation(a * math.pi / 2, 4, 'Z'); flat = Matrix.Rotation(-math.pi / 2, 4, 'X'); ink, pale = Own('ink', 'ink'), Own('pale', 'pale')
    for a in (1, -1): ink.words('POLICE', (a * 1.2, .02, .60), .20, .004, side(a)); one = Own('five', 'pale').words('5', (a * 1.2, 1.90, .725), .17, .004, side(a)); one.stick(tree, (-a, 0, 0)); me = bpy.data.meshes.new('five'); one.b.to_mesh(me); pale.b.from_mesh(me)
    b = ink.b; [setattr(v, 'co', v.co) for v in b.verts]
    for a in (1, -1):
        for v in [v for v in b.verts if v.co.x * a > 0]:
            hit = tree.ray_cast(Vector((a * 2, v.co.y, v.co.z)), Vector((-a, 0, 0)), 3)[0]; v.co.x = hit.x + a * (.004 if v.co.x * a > 1.2 else -.004)
    hood = Own('hood', 'pale').words('POLICE', (0, -1.78, 1.3), .17, .004, flat)
    for q, way in ((hood, Vector((0, 0, -1))),):
        mid = sum((v.co.dot(way) for v in q.b.verts), 0) / len(q.b.verts)
        for v in q.b.verts: hit = tree.ray_cast(v.co - way * 1.5, way, 5)[0]; v.co += way * (hit.dot(way) - (.004 if v.co.dot(way) < mid else -.004) - v.co.dot(way))
    plates = Own('plates', 'pale').box((.44, -2.432, .305), (.74, -2.412, .455)).box((-.15, 2.352, .59), (.15, 2.372, .74)); say = Own('plate-words', 'ink').words('POP 5', (.59, -2.434, .38), .075, .004).words('POP 5', (0, 2.374, .665), .075, .004, Matrix.Rotation(math.pi, 4, 'Z')); extra = [ink.done(), pale.done(), hood.done(), plates.done(), say.done()]
    names = [((a * .8 - .15, -.62, .36), (a * .8 + .15, .05, .72), (0, a)) for a in (1, -1)] + [((a * .8 - .15, -1.10, .62), (a * .8 + .15, -.92, .75), (0, a)) for a in (1, -1)] + [((a * .8 - .15, 1.84, .55), (a * .8 + .15, 2.22, .78), (0, a)) for a in (1, -1)]
    o, called = dress(s, [*parts, *extra], SIZE, WORK, LOOKS, names, (), wear, reach=.006, repaint=clean); p = apart(o, called); bpy.data.objects.remove(s); root = Matrix.Identity(4)
    for q in clear:
        while q.data.uv_layers: q.data.uv_layers.remove(q.data.uv_layers[0])
    m = bpy.data.materials.new('glass'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .28
    pane = join(clear, 'glass'); pane.data.materials.clear(); pane.data.materials.append(m); [setattr(f, 'material_index', 0) for f in pane.data.polygons]; pane.data.shade_smooth(); domes = lenses(bar); [bpy.data.objects.remove(q) for q in (*clear, bar)]
    lamps = [coloured('bulb', (1, .95, .85), light(tree, .006, *[(a * x, .676, .072, .040, 8) for a in (1, -1) for x in (.495, .665)])), coloured('amber', (1, .45, .05), light(tree, .006, *[(a * .585, .600, .16, .018, 8) for a in (1, -1)])), coloured('stop', (1, .03, .02), light(tree, .006, *[(a * .645, .712, .092, .040, 8) for a in (1, -1)], way=-1))]
    wheels = []; hub = Vector((OUTER, *REAR)); p['wheel'].data.transform(Matrix.Translation(-hub))
    for name, (y, z), a in (('wheelFR', FRONT, -1), ('wheelFL', FRONT, 1), ('wheelBR', REAR, -1), ('wheelBL', REAR, 1)): e = link(bpy.data.objects.new(name, None)); e.location = (a * OUTER, y, z); q = link(p['wheel'].copy()); q.name = f'{name}-rim'; q.parent = e; q.matrix_local = Matrix.Rotation(0 if a > 0 else math.pi, 4, 'Z'); wheels.append(e)
    bpy.data.objects.remove(p['wheel']); body = group('body-joint', (0, 0, 0), [p[k] for k in ('body', 'ink', 'pale', 'hood', 'plates', 'plate-words')] + [pane, *domes, *lamps], root); group('helm-joint', HELM, [p['helm']], root, body); write([body, *wheels], OUT)


def clean(c, p, n):
    """Where the words were, it is as white or as black as the rest of it."""
    x, y, z = p.T; side = np.abs(x) > .70; door = side & (y > -.86) & (y < .92) & (z > .34) & (z < .84) & (np.abs(n[:, 0]) > .5); ends = (np.abs(x) < .32) & (((y < -1.3) & (n[:, 2] > .8)) | ((y > 2.2) & (z > .74) & (z < .92) & (n[:, 1] > .3)))
    l = c @ LUMA; c = c.copy(); c[door & ((np.abs(y + .30) < .34) & (z < .73) | (l > .9))] = 1; c[ends & ((l > .02))] = 0; c[side & ((y < -.90) & (y > -1.12) | (y > 1.80) & (y < 2.25)) & (z > .60) & (z < .80)] = 0; return c


main()
