"""A traffic light for the bus book, with a button for whoever wants to cross: python3 studio/shots/traffic.py <out.glb>
Metres; it stands on the origin and shines towards -y. Its lenses are called red, amber, green and wait, so that the app can light them."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'signal'; WORK.mkdir(parents=True, exist_ok=True); R = .105; HEAD = 2.02


def paint(name, colour, rough=.5, metal=0.0, file=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*colour, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if file: i = m.node_tree.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(file)); m.node_tree.links.new(i.outputs[0], p.inputs['Base Color'])
    return m


def thing(name, m, mat, bevel=0.0, smooth=.6):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(m, faces=m.faces); m.to_mesh(me); m.free(); me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments, b.limit_method = bevel, 2, 'ANGLE'; bpy.ops.object.modifier_apply(modifier=b.name)
    me.shade_smooth(); me.set_sharp_from_angle(angle=smooth)
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    return o


def block(name, at, size, mat, bevel=.006): m = bmesh.new(); bmesh.ops.create_cube(m, size=1, matrix=Matrix.Translation(at) @ Matrix.Diagonal((*size, 1))); return thing(name, m, mat, bevel)


def turned(name, line, mat, n=32, at=(0, 0, 0), lying=False, part=(0, 2 * math.pi)):
    """Whatever a lathe can make: a line of (radius, height) pairs. `lying` points it towards the reader."""
    whole = part[1] - part[0] > 6.2; m = bmesh.new(); ts = np.linspace(*part, n, endpoint=not whole); rows = [[m.verts.new((math.cos(t) * r, math.sin(t) * r, z)) for r, z in line] for t in ts]
    for i in range(n if whole else n - 1):
        for j in range(len(line) - 1): a = rows[i]; b = rows[(i + 1) % n]; m.faces.new([v for k, v in enumerate((a[j], b[j], b[j + 1], a[j + 1])) if not (k == 1 and line[j][0] == 0) and not (k == 2 and line[j + 1][0] == 0)] if 0 in (line[j][0], line[j + 1][0]) else (a[j], b[j], b[j + 1], a[j + 1]))
    bmesh.ops.remove_doubles(m, verts=m.verts, dist=1e-6)
    if lying: bmesh.ops.transform(m, matrix=Matrix.Rotation(math.pi / 2, 4, 'X'), verts=m.verts)
    bmesh.ops.translate(m, vec=at, verts=m.verts); return thing(name, m, mat)


def button():
    i = Image.new('RGB', (512, 768), (238, 178, 20)); d = ImageDraw.Draw(i); f = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', z); d.rounded_rectangle((20, 20, 492, 748), 30, outline=(20, 20, 22), width=8); d.rounded_rectangle((60, 60, 452, 230), 18, fill=(14, 14, 16)); d.text((256, 300), 'PRESS', font=f(64), fill=(20, 20, 22), anchor='mm'); d.text((256, 364), 'and wait', font=f(44), fill=(20, 20, 22), anchor='mm')
    for x, y, w, h in ((206, 640, 100, 60),): d.rounded_rectangle((x, y, x + w, y + h), 12, fill=(20, 20, 22))
    d.polygon(((256, 648), (232, 672), (248, 672), (248, 694), (264, 694), (264, 672), (280, 672)), fill=(238, 178, 20)); i.save(WORK / 'button.png'); return paint('button', (1, 1, 1), .4, file=WORK / 'button.png')


def main():
    start(); iron, black, white, steel, dark = paint('iron', (.045, .047, .050), .42), paint('black', (.020, .020, .021), .55), paint('white', (.72, .72, .69), .4), paint('steel', (.48, .48, .47), .35, .9), paint('dark', (.008, .008, .008), .9); parts = []
    parts.append(turned('foot', [(0, 0), (.125, 0), (.125, .035), (.105, .05), (.085, .16), (.078, .19), (.060, .21), (.057, 1.52), (.057, HEAD + .62), (.050, HEAD + .64), (0, HEAD + .655)], iron)); parts += [turned('band', [(.0585, z), (.0605, z + .004), (.0605, z + .30), (.0585, z + .304)], white) for z in (.52, 1.16)]
    parts += [turned(f'nut{k}', [(0, 0), (.012, 0), (.012, .016), (0, .018)], steel, 6, (math.cos(a) * .105, math.sin(a) * .105, .035)) for k, a in enumerate(np.linspace(.4, 6.68, 6, endpoint=False))]
    y0 = -.115; parts.append(block('board', (0, y0 + .035, HEAD), (.44, .012, 1.10), black, .004)); edge = .012
    for x, z, w, h in ((0, .544, .44, edge), (0, -.544, .44, edge), (.214, 0, edge, 1.10), (-.214, 0, edge, 1.10)): parts.append(block('edge', (x, y0 + .026, HEAD + z), (w, .006, h), white, .001))
    for z, name, col in ((.31, 'red', (.32, .010, .008)), (0, 'amber', (.36, .16, .010)), (-.31, 'green', (.010, .20, .10))):
        c = (0, y0, HEAD + z); parts.append(block('housing', (0, y0 - .045, HEAD + z), (.285, .16, .300), black, .018)); front = y0 - .125
        parts.append(turned('ring', [(R + .016, 0), (R + .016, .012), (R + .002, .016), (R, .004)], black, 40, (0, front, HEAD + z), True)); dome = [(R * math.sin(a), .020 * math.cos(a) - .006) for a in np.linspace(math.pi / 2, 0, 9)]
        q = turned(name, dome, paint(name, col, .12), 40, (0, front, HEAD + z), True); uv = q.data.uv_layers[0].data
        for poly in q.data.polygons:
            for li in poly.loop_indices: co = q.data.vertices[q.data.loops[li].vertex_index].co; uv[li].uv = (co.x / R * .5 + .5, (co.z - HEAD - z) / R * .5 + .5)
        parts.append(q); rim = R + .013  # Its hood keeps the sun out.
        m = bmesh.new(); ts = np.linspace(math.radians(-24), math.radians(204), 34); rows = [[m.verts.new((math.cos(t) * (rim + k * .003), front - s * (.055 + .125 * max(0, math.sin(t)) ** .8), HEAD + z + math.sin(t) * (rim + k * .003) - s * .010)) for s in (0, .33, .66, 1)] for t in ts for k in (0,)]
        [m.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1])) for i in range(len(rows) - 1) for j in range(3)]; q = thing('hood', m, black); s_ = q.modifiers.new('s', 'SOLIDIFY'); s_.thickness = .004; bpy.ops.object.modifier_apply(modifier=s_.name); parts.append(q)
    for z in (-.44, .44): parts.append(block('arm', (0, y0 / 2 + .02, HEAD + z), (.09, abs(y0) + .02, .04), iron, .006))
    y = -.105; parts.append(block('box', (0, y, 1.05), (.155, .10, .245), black, .012)); m = bmesh.new(); l = m.loops.layers.uv.new('UVMap'); f = m.faces.new([m.verts.new((sx * .068, y - .0515, 1.05 + sz * .112)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for q, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): q[l].uv = uv
    parts.append(thing('plate', m, button())); parts.append(turned('push', [(.026, 0), (.026, .006), (.021, .008), (.020, .013), (0, .015)], steel, 28, (0, y - .051, 1.05 - .035), True)); parts.append(block('wait', (0, y - .0525, 1.05 + .0695), (.104, .002, .040), paint('wait', (.25, .02, .01), .3), 0))
    # The light that does not get into every corner, remembered in the points themselves.
    s = bpy.context.scene; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .22; s.cycles.samples = 48; s.cycles.use_denoising = False
    for o in parts:
        if o.name.split('.')[0] in ('foot', 'band', 'board', 'board'): b = bmesh.new(); b.from_mesh(o.data); long = [e for e in b.edges if e.calc_length() > .12]; bmesh.ops.subdivide_edges(b, edges=long, cuts=5, use_grid_fill=True) if long else None; b.to_mesh(o.data); b.free()
        o.data.color_attributes.new(name='Col', type='FLOAT_COLOR', domain='POINT')
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    for o in parts:
        a = o.data.color_attributes['Col']; v = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', v); v = v.reshape(-1, 4); z = np.array([p.co.z for p in o.data.vertices]); g = np.ones_like(v[:, :1]) if o.name.split('.')[0] in ('edge', 'plate', 'wait', 'push', 'red', 'amber', 'green') else np.clip(.30 + .85 * v[:, :1], 0, 1); g = g * (1 - .35 * np.clip((.35 - z) / .35, 0, 1))[:, None]; v[:, :3] = g; v[:, 3] = 1; a.data.foreach_set('color', v.ravel().astype(np.float32))
    keep = {n: [o for o in parts if o.name == n] for n in ('red', 'amber', 'green', 'wait')}; rest = [o for o in parts if not any(o in q for q in keep.values())]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in rest]; bpy.context.view_layer.objects.active = rest[0]; bpy.ops.object.join(); rest[0].name = 'post'
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_vertex_color='ACTIVE', export_image_format='WEBP'); print('written', OUT.stat().st_size // 1024, 'KB', {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})


main()
