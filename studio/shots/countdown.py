"""The launch site an hour later, for the second page of the space book: the sun has gone, the lamps are on, and the rocket is much nearer.
python3 studio/shots/countdown.py <out> <width> <height> <samples> [--plate|--sky|--ground|--pool|--near|--fire|--high|--around] [--crop=left,right,bottom,top]"""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import launch as L  # noqa: E402
from kit import *  # noqa: F403

EYE = .95
#: Everything on the far shore comes this much closer.
NEARER = 135.0
PAD = Vector((L.PAD.x - 19, L.PAD.y - NEARER, 0))
PLATE = dict(left=-54, right=54, bottom=-35, top=40)
#: The puddles lie where they mirror the rocket, and the lamps that count.
L.POOLS = ((.25, 3.3, 1.1, .75), (1.9, 5.4, 1.2, .9), (-2.0, 4.9, 1.0, .7), (-.6, 7.2, 1.9, .9), (3.3, 3.4, .8, .5), (-3.2, 3.2, .7, .4))
DUSK = math.radians(38)  # How far to the right the last light in the sky is.


def night():
    """The sky after sunset: blue above, and a last warm band where the sun went down. The stars are added when it is printed."""
    s = bpy.context.scene; w = s.world; t = w.node_tree; bg = t.nodes['Background']; env = bg.inputs[0].links[0].from_node
    def new(kind, **k): n = t.nodes.new('ShaderNode' + kind); [setattr(n, a, b) for a, b in k.items()]; return n
    def maths(op, a, b=0.0, c=None):
        n = new('Math', operation=op)
        for i, v in enumerate((a, b) if c is None else (a, b, c)): (n.inputs[i].__setattr__('default_value', v) if isinstance(v, (int, float)) else t.links.new(v, n.inputs[i]))
        return n.outputs[0]
    at, xyz = new('TexCoord'), new('SeparateXYZ'); t.links.new(at.outputs['Generated'], xyz.inputs[0]); up = maths('ARCSINE', xyz.outputs[2])
    side = maths('ADD', maths('MULTIPLY', xyz.outputs[0], math.sin(DUSK)), maths('MULTIPLY', xyz.outputs[1], math.cos(DUSK)))
    low = maths('EXPONENT', maths('MULTIPLY', maths('ABSOLUTE', up), -7.5)); warm = maths('MULTIPLY', maths('EXPONENT', maths('MULTIPLY', maths('ABSOLUTE', up), -13.0)), maths('POWER', maths('MAXIMUM', maths('MULTIPLY_ADD', side, .5, .5), 0.0), 5.0))
    grey = new('RGBToBW'); t.links.new(env.outputs[0], grey.inputs[0]); cloud = maths('MULTIPLY_ADD', maths('MINIMUM', grey.outputs[0], 1.6), .62, .52)
    mix = lambda f, a, b: (lambda n: ([(n.inputs[i].__setattr__('default_value', (*v, 1)) if isinstance(v, tuple) else t.links.new(v, n.inputs[i])) for i, v in ((6, a), (7, b))], t.links.new(f, n.inputs[0]), n.outputs[2])[2])(new('Mix', data_type='RGBA'))
    blue = mix(low, (.011, .019, .052), (.050, .078, .135)); c = new('VectorMath', operation='SCALE'); t.links.new(blue, c.inputs[0]); t.links.new(cloud, c.inputs['Scale']); glow = new('VectorMath', operation='SCALE'); glow.inputs[0].default_value = (1.05, .36, .115); t.links.new(maths('MULTIPLY', warm, maths('MULTIPLY_ADD', cloud, .55, .3)), glow.inputs['Scale'])
    both = new('VectorMath', operation='ADD'); t.links.new(c.outputs[0], both.inputs[0]); t.links.new(glow.outputs[0], both.inputs[1]); t.links.new(both.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0


def beam(name, at, to, wide, power, colour=(1, .93, .8)):
    """The light of a strong lamp in damp air."""
    a, b = Vector(at), Vector(to); long = (b - a).length; m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=False, segments=48, radius1=.6, radius2=wide, depth=long)
    n = Nodes('beam'); t = n.t; g = n.new('TexCoord'); z = n.new('SeparateXYZ'); n.link(g.outputs['Object'], z.inputs[0]); u = n.maths('ADD', n.maths('DIVIDE', z.outputs[2], long), .5)
    f = n.new('LayerWeight'); f.inputs[0].default_value = .5; core = n.maths('POWER', n.maths('SUBTRACT', 1.0, f.outputs['Facing']), 2.2); dim = n.maths('MULTIPLY', core, n.maths('POWER', n.maths('SUBTRACT', 1.0, n.maths('MINIMUM', u, 1.0)), 1.7)); dim = n.maths('MULTIPLY', dim, n.maths('DIVIDE', 1.0, n.maths('MULTIPLY_ADD', u, 5.0) if False else n.maths('ADD', n.maths('MULTIPLY', u, 5.0), 1.0)))
    e, tr, add = n.new('Emission'), n.new('BsdfTransparent'), n.new('AddShader'); e.inputs[0].default_value = (*colour, 1); n.link(n.maths('MULTIPLY', dim, power), e.inputs[1]); n.link(e.outputs[0], add.inputs[0]).link(tr.outputs[0], add.inputs[1]).link(add.outputs[0], n.out.inputs[0])
    o = mesh_of(name, m, n.m); o.data.shade_smooth(); o.location = (a + b) / 2; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); o.visible_shadow = False; o.visible_diffuse = False
    return o


def site():
    h = L.site(); bpy.context.view_layer.update()
    for o in list(bpy.data.objects):  # The far shore comes nearer. What belongs to something goes with it.
        if o.parent: continue
        if o.type == 'MESH' and o.data and not o.name.startswith(('copy',)):
            y = [((o.matrix_world @ Vector(c)).y) for c in o.bound_box]; far = min(y) > 200 or o.name in ('land',)
        else: far = o.location.y > 200
        if far and o.name != 'sun': o.location.y -= NEARER; o.location.x -= 19 if o.name != 'land' else 0
    bpy.data.objects.remove(bpy.data.objects['sun']); night()
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SPOT': o.data.energy = 3.4e6; o.data.color = (1, .92, .78)
    for m in bpy.data.materials:
        if m.name.startswith('xenon'): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 60
        if m.name.startswith('red'): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 60
        if m.name.startswith('warm'): m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 26
    heart = PAD + Vector((0, 0, h + 60))
    for i, (x, y, z) in enumerate(((-34, 372, 26), (92, 368, 26), (-60, 455, 30), (118, 450, 30))): beam(f'beam{i}', (x - 19, y - NEARER - 1.5, z), heart + Vector((0, 0, 40 if i < 2 else 62)) + (heart - Vector((x - 19, y - NEARER, z))) * .55, 26, .55)
    # A lamp on either side of the reader, out of the picture, so that one sees what the ground is made of.
    for x, y, z, w, c in ((-7.5, 5.5, 4.2, 620, (1, .70, .38)), (8.5, 8.0, 4.6, 760, (.62, .78, 1.0))):
        l = bpy.data.lights.new('yard', 'SPOT'); l.energy = w; l.color = c; l.spot_size = math.radians(110); l.spot_blend = .8; l.shadow_soft_size = .12; o = link(bpy.data.objects.new('yard', l)); o.location = (x, y, z); o.rotation_euler = (Vector((x * .1, 5, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    # Warm lamps on every landing of the tower, as on a ship at night.
    warm, rng = glowing('landing', (1, .60, .26), 34), np.random.default_rng(4)
    for k in range(13): ball(f'landing{k}', PAD + Vector((-29.5 + rng.uniform(-1, 1), -11, h + 20 + k * 8.6)), .42, warm)
    return h


def main():
    out, width, height, samples = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); what = next((a[2:] for a in sys.argv[5:] if a in ('--plate', '--ground', '--pool', '--near', '--fire', '--high', '--around', '--sky')), 'look'); h = site(); s = bpy.context.scene
    if what == 'look':
        if '--bare' not in sys.argv: L.rocket(PAD + Vector((0, 0, h + 16.6)), turn=math.radians(-24 + 90))
        crop = next((a[7:] for a in sys.argv if a.startswith('--crop=')), None); l, r, b, t = (float(q) for q in crop.split(',')) if crop else (0, 0, -15, 28.5)
        view((0, 0, EYE), top=t, bottom=b, width=width, height=height, **({'across': (l, r)} if crop else {}))
    elif what == 'sky':
        L.all_round((0, 0, EYE), width, height, left=-62, right=62, bottom=30, top=88)
        for o in bpy.data.objects: o.hide_render = True
    elif what == 'around': L.all_round((0, 4.4, .8), width, height)
    else: L.all_round((0, 0, EYE), width, height, **PLATE)
    if what in ('near', 'ground'):
        s.render.film_transparent = True
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and not (o.name.startswith(('apron', 'barrier', 'line', 'j')) or (o.name.startswith('copy') and o.location.y < 40)): o.hide_render = True
    if what == 'ground':  # Only what the ground is made of, whatever shines on it.
        for m in bpy.data.materials:
            if not m.node_tree or 'Material Output' not in m.node_tree.nodes: continue
            t = m.node_tree; p = t.nodes.get('Principled BSDF')
            if not p: continue
            e = t.nodes.new('ShaderNodeEmission'); i = p.inputs['Base Color']
            if i.links: t.links.new(i.links[0].from_socket, e.inputs[0])
            else: e.inputs[0].default_value = i.default_value
            t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0])
        s.cycles.max_bounces = 0
    if what == 'pool':
        L.exhaust(PAD, 0); t = bpy.data.materials['wet'].node_tree; e = t.nodes.new('ShaderNodeEmission'); t.links.new(t.nodes['pool'].outputs[0], e.inputs[0]); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs[0]); s.cycles.max_bounces = 0; s.cycles.use_denoising = False
        for m in bpy.data.materials:
            if m.name != 'wet' and m.node_tree and 'Material Output' in m.node_tree.nodes: q = m.node_tree.nodes.new('ShaderNodeEmission'); q.inputs[0].default_value = (0, 0, 0, 1); m.node_tree.links.new(q.outputs[0], m.node_tree.nodes['Material Output'].inputs[0])
    if what in ('fire', 'high'):
        for o in list(bpy.data.objects):
            if o.name.startswith(('beam', 'landing')): bpy.data.objects.remove(o)
        L.exhaust(PAD, 6e8, what == 'high')
    shoot(out, samples)


main()
