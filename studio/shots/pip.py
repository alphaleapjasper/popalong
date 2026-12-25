"""Astronaut Pip. Her suit is after the space suit by IgorSholopov; she herself, her bones and the way she moves come from Microsoft's
Rocketbox. python3 studio/shots/pip.py <microsoft-rocketbox> <out.glb>

The bones are set where the joints of the suit are, each turned the way it is in the recordings when her limbs point as they do in the
suit. After that, a recorded turn means the same to her as it did to the person who made it."""
import math
import os
import re
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import FOUND, bring, link, mesh_of  # noqa: E402

BOX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
WORK = OUT.parent / 'pip-maps'; WORK.mkdir(parents=True, exist_ok=True)
WHO = 'Female_Adult_11'
#: Where the joints of the suit are, in the coordinates it was modelled in. The left side; the right is its mirror image.
JOINTS = {
    'Pelvis': (0, .02, .0), 'Spine': (0, .025, .12), 'Spine1': (0, .032, .25), 'Spine2': (0, .035, .38), 'Neck': (0, .045, .575), 'Head': (0, .036, .672),
    'L Clavicle': (.03, .035, .53), 'L UpperArm': (.178, .045, .53), 'L Forearm': (.378, .066, .295), 'L Hand': (.548, .055, .118),
    'L Thigh': (.1, .025, -.03), 'L Calf': (.135, .012, -.43), 'L Foot': (.14, .035, -.80), 'L Toe0': (.137, -.085, -.885),
}
KEPT = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LEye', 'REye'] + [f'{s} {b}' for s in 'LR' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', *(f'Finger{i}{j}' for i in range(5) for j in ('', '1', '2')), 'Thigh', 'Calf', 'Foot', 'Toe0')]
CHAIN = {'Clavicle': 'UpperArm', 'UpperArm': 'Forearm', 'Forearm': 'Hand', 'Thigh': 'Calf', 'Calf': 'Foot', 'Foot': 'Toe0'}
#: Shapes of her face that are used, by the names that ARKit gave them, and the ones for speaking.
SHAPES = {'EyeBlinkLeft': 'blinkL', 'EyeBlinkRight': 'blinkR', 'MouthSmileLeft': 'smileL', 'MouthSmileRight': 'smileR', 'BrowInnerUp': 'browUp', 'BrowOuterUpLeft': 'browL', 'BrowOuterUpRight': 'browR', 'JawOpen': 'jaw', 'EyeSquintLeft': 'squintL', 'EyeSquintRight': 'squintR', 'EyeWideLeft': 'wideL', 'EyeWideRight': 'wideR', 'CheekSquintLeft': 'cheekL', 'CheekSquintRight': 'cheekR', '01_PP': 'PP', '02_FF': 'FF', '10_aa': 'aa', '11_E': 'E', '13_O': 'O', '14_U': 'U', '07_SS': 'SS'}
def _room():
    """A space suit is thick: her arms and her legs stay further apart than those of the people who were recorded."""
    out = {}
    for s, sign in (('L', 1), ('R', -1)):
        arm, leg = Quaternion((0, 1, 0), math.radians(-9 * sign)), Quaternion((0, 1, 0), math.radians(-4 * sign))
        for b in ('UpperArm', 'Forearm', 'Hand', *(f'Finger{i}{j}' for i in range(5) for j in ('', '1', '2'))): out[f'{s} {b}'] = arm
        for b in ('Thigh', 'Calf'): out[f'{s} {b}'] = leg
    return out


ROOM = _room()
CLIPS = {'idle': ('static/f_idle_neutral_01', None), 'look': ('static/m_idle_look_around_01', None), 'cheer': ('static/m_cheer_03', None), 'wave': ('static/m_wave_01', None), 'clap': ('static/m_claphands_01', (1, 170))}


def bone_in(rig, name): return next(b for b in rig.bones if re.fullmatch(rf'Bip\d+ {name}', b.name))


def plain(name): return re.sub(r'^Bip\d+ ', '', name)


def load(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(path)); new = [o for o in bpy.data.objects if o not in before]
    return next(o for o in new if o.type == 'ARMATURE'), [o for o in new if o.type == 'MESH']


def turn_of(m): return m.to_3x3().normalized().to_quaternion()


# --- paint ----------------------------------------------------------------------------------------


def patch(size, ring, field, draw):
    k = 4; i = Image.new('RGBA', (size * k,) * 2, (0, 0, 0, 0)); d = ImageDraw.Draw(i); s = size * k
    d.ellipse((0, 0, s - 1, s - 1), fill=ring); d.ellipse((s * .07, s * .07, s * .93, s * .93), fill=field); draw(d, s)
    return i.resize((size, size), Image.LANCZOS)


def star(d, x, y, r, fill, n=5, inner=.42, turn=-90):
    d.polygon([(x + math.cos(math.radians(turn + 180 / n * i)) * r * (1 if i % 2 == 0 else inner), y + math.sin(math.radians(turn + 180 / n * i)) * r * (1 if i % 2 == 0 else inner)) for i in range(2 * n)], fill=fill)


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, int(size))
    return ImageFont.load_default(int(size))


def badges():
    def launch(d, s):
        for x, y, r in ((.27, .3, .028), (.73, .24, .022), (.2, .52, .018), (.8, .5, .026), (.6, .17, .016)): star(d, s * x, s * y, s * r, '#f4ead0', 4, .3, 0)
        d.pieslice((s * .12, s * .62, s * .88, s * 1.3), 180, 360, fill='#d8583a'); d.polygon([(s * .5, s * .16), (s * .585, s * .36), (s * .585, s * .62), (s * .415, s * .62), (s * .415, s * .36)], fill='#f3efe6')
        d.polygon([(s * .415, s * .5), (s * .32, s * .68), (s * .415, s * .64)], fill='#e4a83c'); d.polygon([(s * .585, s * .5), (s * .68, s * .68), (s * .585, s * .64)], fill='#e4a83c'); d.ellipse((s * .455, s * .37, s * .545, s * .46), fill='#22406e')
        d.polygon([(s * .44, s * .64), (s * .56, s * .64), (s * .5, s * .8)], fill='#f6c44c')
    def name(d, s):
        star(d, s * .5, s * .33, s * .19, '#f2c14a'); f = font(s * .27); d.text((s * .5, s * .66), 'PIP', font=f, fill='#f6f1e4', anchor='mm')
    return patch(118, '#e8e2d2', '#22406e', launch), patch(110, '#e4a83c', '#7a2230', name)


def suit_maps():
    """The colours of the suit, twice as fine as they came, with our own badges, and dirt where a suit gets dirty."""
    from_ = lambda n: Image.open(FOUND.parent / 'suit' / f'Image_{n}.png').convert('RGB')
    c = from_(23).resize((2048, 2048), Image.LANCZOS); orm = from_(24); d = ImageDraw.Draw(c); cloth = (177, 177, 177)
    d.ellipse((2 * 377 - 54, 2 * 655 - 54, 2 * 377 + 54, 2 * 655 + 54), fill=cloth); d.ellipse((2 * 531 - 50, 2 * 652 - 50, 2 * 531 + 50, 2 * 652 + 50), fill=cloth)
    for q in ([(736, 740), (800, 697), (846, 744), (826, 770), (756, 784)], [(606, 670), (626, 670), (646, 736), (636, 740), (606, 706)]): d.polygon([(2 * x, 2 * y) for x, y in q], fill=cloth)
    a = np.asarray(c).astype(np.float32) / 255; a = np.where(a.max(2, keepdims=True) < .2, np.array([.66, .66, .65], np.float32), a); ao = np.asarray(orm.resize((2048, 2048), Image.BICUBIC)).astype(np.float32)[:, :, :1] / 255
    rng = np.random.default_rng(4); noise = sum(np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((2048, 2048), Image.BICUBIC)).astype(np.float32) / 255 * w for n, w in ((9, .4), (37, .3), (150, .2), (600, .1)))[..., None]
    light = a.min(2, keepdims=True) > .55; a = np.where(light, a / .69 * np.array([.80, .79, .765], np.float32), a)
    a *= (.72 + .28 * ao ** .8) * (.90 + .16 * noise); a = np.clip(a, 0, 1); c = Image.fromarray((a * 255).astype(np.uint8))
    one, two = badges()
    for b, (x, y), t in ((one, (377, 655), 18), (two, (531, 652), -14)):
        b = b.transpose(Image.FLIP_TOP_BOTTOM).rotate(t, expand=True, resample=Image.BICUBIC); c.paste(b, (2 * x - b.width // 2, 2 * y - b.height // 2), b)
    c.save(WORK / 'suit-colour.png'); orm.save(WORK / 'suit-orm.png'); from_(25).save(WORK / 'suit-normal.png')


#: Where the maps of the small parts go on the one map they share: x, y and size, out of 2048.
CELLS = {'ventsmain_001': (0, 0, 1024, (20, 21, 22)), 'helmet': (1024, 0, 1024, (12, 13, 14)), 'gloves': (0, 1024, 512, (0, 1, 2)), 'boots': (512, 1024, 512, (3, 4, 5)), 'buttons': (1024, 1024, 512, (17, 18, 19)), 'helm_gold': (1536, 1024, 512, (6, 7, 8)), 'seal': (0, 1536, 256, (9, 10, 11)), 'helm_gold_det': (256, 1536, 256, (15, 16, None))}


def part_maps():
    for k, what in enumerate(('colour', 'orm', 'normal')):
        sheet = Image.new('RGB', (2048, 2048), ((128, 128, 128), (255, 160, 0), (128, 128, 255))[k])
        for x, y, size, maps in CELLS.values():
            if maps[k] is None: continue
            i = Image.open(FOUND.parent / 'suit' / f'Image_{maps[k]}.png').convert('RGB').resize((size, size), Image.LANCZOS)
            if k == 0 and maps[0] == 12: i = Image.fromarray(np.clip(np.asarray(i).astype(np.float32) * 1.12, 0, 255).astype(np.uint8))
            sheet.paste(i, (x, y))
        sheet.save(WORK / f'parts-{what}.png')


def face_maps():
    folder = BOX / 'Assets/Avatars/Adults' / WHO / 'Textures'
    Image.open(folder / 'f011_head_color.tga').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(WORK / 'head-colour.png')
    n = np.asarray(Image.open(folder / 'f011_head_normal.tga').convert('RGB').resize((1024, 1024), Image.LANCZOS)).copy(); Image.fromarray(n).save(WORK / 'head-normal.png')
    shine = np.asarray(Image.open(folder / 'f011_head_specular.tga').convert('L').resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255
    Image.fromarray(np.stack([np.full(shine.shape, 255), np.clip(.66 - shine * .5, .2, 1) * 255, np.zeros(shine.shape)], -1).astype(np.uint8)).save(WORK / 'head-orm.png')
    # Where there is no hair the map is white, and that would show as a pale edge round every curl. So the hair is spread outwards first.
    h = np.asarray(Image.open(folder / 'f011_opacity_color.tga').convert('RGBA').resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255; a = h[:, :, 3:]; c, w = h[:, :, :3] * a ** 2, a ** 2
    for r in (2, 6, 18, 60, 200):
        k = lambda i, q=r: cv2.blur(i, (2 * q + 1,) * 2).reshape(i.shape)
        cb, wb = k(c), k(w); need = w < .3; c, w = np.where(need, cb + 1e-6, c), np.where(need, wb + 1e-6, w)
    Image.fromarray((np.concatenate([np.clip(c / w, 0, 1), a], 2) * 255).astype(np.uint8)).save(WORK / 'hair-colour.png')
    Image.open(folder / 'f011_body_color.tga').convert('RGB').resize((512, 512), Image.LANCZOS).save(WORK / 'neck-colour.png')


def material(name, colour, orm=None, normal=None, alpha=False, metal=0.0, rough=.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']
    def tex(f, space='sRGB'): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f)); i.image.colorspace_settings.name = space; return i
    c = tex(colour); t.links.new(c.outputs[0], p.inputs['Base Color'])
    if alpha: t.links.new(c.outputs[1], p.inputs['Alpha'])
    if orm:
        o = tex(orm, 'Non-Color'); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(o.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic'])
    else: p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if normal:
        n = tex(normal, 'Non-Color'); k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal'])
    return m


# --- bones ----------------------------------------------------------------------------------------


def mirrored(p): return Vector((-p[0], p[1], p[2]))


def places(rig):
    """Where every bone starts in the suit, and which way it is turned there."""
    W = rig.matrix_world; at = {n: W @ bone_in(rig.data, n).head_local for n in KEPT}; was = {n: turn_of(W @ bone_in(rig.data, n).matrix_local) for n in KEPT}
    goal = {n: Vector(p) for n, p in JOINTS.items()}; goal |= {n.replace('L ', 'R ', 1): mirrored(p) for n, p in JOINTS.items() if n.startswith('L ')}
    glove = np.load(FOUND.parent / 'glove.npy'); tip = Vector(glove[np.argsort(((glove - np.array(JOINTS['L Hand'])) ** 2).sum(1))[-120:]].mean(0))
    turned = {}
    for n in KEPT:
        swing = Quaternion()
        side, _, part = n.rpartition(' ')
        if side and part in CHAIN:
            a, b = at[f'{side} {CHAIN[part]}'] - at[n], goal[f'{side} {CHAIN[part]}'] - goal[n]; swing = a.rotation_difference(b)
        elif side and (part == 'Hand' or part.startswith('Finger')):
            middle = at[f'{side} Finger2'] - at[f'{side} Hand']; to = (tip if side == 'L' else mirrored(tip)) - goal[f'{side} Hand']; swing = middle.rotation_difference(to)
        elif side and part == 'Toe0': swing = Quaternion()
        turned[n] = swing @ was[n]
        if n not in goal:  # Whatever hangs from a bone goes where that one takes it.
            up = f'{side} Hand' if part.startswith('Finger') else 'Head'
            goal[n] = goal[up] + (turned[up] @ was[up].inverted()) @ (at[n] - at[up]) * (1.06 if part.startswith('Finger') else .97)
    return at, was, goal, turned


def skeleton(goal, turned):
    data = bpy.data.armatures.new('Pip'); o = link(bpy.data.objects.new('Pip', data)); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    parent = {'Spine': 'Pelvis', 'Spine1': 'Spine', 'Spine2': 'Spine1', 'Neck': 'Spine2', 'Head': 'Neck', 'LEye': 'Head', 'REye': 'Head'}
    for s in 'LR':
        parent |= {f'{s} Clavicle': 'Spine2', f'{s} UpperArm': f'{s} Clavicle', f'{s} Forearm': f'{s} UpperArm', f'{s} Hand': f'{s} Forearm', f'{s} Thigh': 'Pelvis', f'{s} Calf': f'{s} Thigh', f'{s} Foot': f'{s} Calf', f'{s} Toe0': f'{s} Foot'}
        for i in range(5): parent |= {f'{s} Finger{i}': f'{s} Hand', f'{s} Finger{i}1': f'{s} Finger{i}', f'{s} Finger{i}2': f'{s} Finger{i}1'}
    for n in KEPT:
        b = data.edit_bones.new(n); b.head = (0, 0, 0); b.tail = (0, .05, 0); b.matrix = Matrix.Translation(goal[n]) @ turned[n].to_matrix().to_4x4()
        if n in parent: b.parent = data.edit_bones[parent[n]]
    bpy.ops.object.mode_set(mode='OBJECT')
    return o


def weights_of(mesh):
    """Which bones each point of her follows. Those of her face go to her head: it has shapes instead."""
    names = [plain(g.name) for g in mesh.vertex_groups]; out = np.zeros((len(mesh.data.vertices), len(KEPT)), np.float32); index = {n: i for i, n in enumerate(KEPT)}
    to = [index.get(n, index['Head']) if not re.fullmatch(r'[LR] (Finger.*Nub|Toe0Nub)', n) else index[n.split(' ')[0] + (' Hand' if 'Finger' in n else ' Toe0')] for n in names]
    for v in mesh.data.vertices:
        for g in v.groups: out[v.index, to[g.group]] += g.weight
    return out / np.maximum(out.sum(1, keepdims=True), 1e-6)


def bind(o, rig, w):
    for i, n in enumerate(KEPT):
        if w[:, i].max() < .004: continue
        g = o.vertex_groups.new(name=n)
        for v in np.flatnonzero(w[:, i] > .004): g.add([int(v)], float(w[v, i]), 'REPLACE')
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.parent = rig


def smoothed(o, w, times):
    """Evens out the weights between neighbours, so that cloth bends and does not break."""
    n = len(o.data.vertices); co = np.array([v.co[:] for v in o.data.vertices]); same = np.unique(np.round(co, 4), axis=0, return_inverse=True)[1].ravel(); k = same.max() + 1
    e = np.array([tuple(q.vertices) for q in o.data.edges]); e = same[e]; e = e[e[:, 0] != e[:, 1]]; s = np.zeros((k, w.shape[1]), np.float32); np.add.at(s, same, w); s /= np.bincount(same)[:, None]
    for _ in range(times):
        t = s.copy(); c = np.ones(k); np.add.at(t, e[:, 0], s[e[:, 1]]); np.add.at(t, e[:, 1], s[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1); s = t / c[:, None]
    w = s[same]; low = np.sort(w, axis=1)[:, -4][:, None]; w = np.where(w >= low, w, 0)
    return w / w.sum(1, keepdims=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    suit_maps(); part_maps(); face_maps()
    rig, meshes = load(BOX / 'Assets/Avatars/Adults' / WHO / 'Export' / f'{WHO}_facial.fbx'); her = meshes[0]
    at, was, goal, turned = places(rig); mine = skeleton(goal, turned); w = weights_of(her)
    # Her body, as it would stand inside the suit: that tells every fold of the cloth which bone it belongs to.
    co = np.array([tuple(her.matrix_world @ v.co) for v in her.data.vertices]); moved = np.zeros_like(co)
    for i, n in enumerate(KEPT):
        q = np.array((turned[n] @ was[n].inverted()).to_matrix()); moved += w[:, i:i + 1] * ((co - np.array(at[n])) @ q.T * (.97 if n in ('Head', 'LEye', 'REye', 'Neck') else 1) + np.array(goal[n]))
    faces = [tuple(p.vertices) for p in her.data.polygons]; tree = BVHTree.FromPolygons([tuple(p) for p in moved], faces)
    suit = bring('a-suit'); shared, big = material('parts', 'parts-colour.png', 'parts-orm.png', 'parts-normal.png'), material('suit', 'suit-colour.png', 'suit-orm.png', 'suit-normal.png')
    bodies, hats = [], []
    for o in suit:
        kind = o.material_slots[0].material.name; o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); v = np.array([q.co[:] for q in o.data.vertices])
        if kind in CELLS:
            x, y, size, _ = CELLS[kind]; uv = np.array([u.uv[:] for u in o.data.uv_layers[0].data]); uv = np.stack([(x + uv[:, 0] * size) / 2048, 1 - (y + (1 - uv[:, 1]) * size) / 2048], 1); o.data.uv_layers[0].data.foreach_set('uv', uv.astype(np.float32).ravel())
        o.material_slots[0].material = big if kind == 'base_002' else shared
        if kind in ('helmet', 'helm_gold', 'helm_gold_det'): hats.append(o); continue
        near = np.zeros((len(v), len(KEPT)), np.float32)
        if kind in ('base_002', 'gloves', 'boots'):
            for i, p in enumerate(v):
                hit, _, f, _ = tree.find_nearest(Vector(p))
                q = moved[list(faces[f])]; d = 1 / (np.linalg.norm(q - np.array(hit), axis=1) + 1e-4); near[i] = (w[list(faces[f])] * d[:, None]).sum(0) / d.sum()
            if kind == 'base_002':  # Her neck and her fingers have no business in the cloth.
                for n in KEPT:
                    j = KEPT.index(n)
                    if n in ('Head', 'Neck', 'LEye', 'REye'): near[:, KEPT.index('Spine2')] += near[:, j]; near[:, j] = 0
                    if 'Finger' in n: near[:, KEPT.index(n[0] + ' Hand')] += near[:, j]; near[:, j] = 0
            near = smoothed(o, near, {'base_002': 7, 'gloves': 1, 'boots': 2}[kind])
        elif kind == 'seal':  # The rings at her wrists.
            for s, sign in (('L', 1), ('R', -1)): near[v[:, 0] * sign > 0, KEPT.index(f'{s} Forearm')] = 1
        else: near[:, KEPT.index('Spine2')] = np.clip((v[:, 2] - .16) / .16, 0, 1); near[:, KEPT.index('Spine1')] = 1 - near[:, KEPT.index('Spine2')]
        bind(o, mine, near); bodies.append(o)
    # The ring that the helmet locks into.
    m = bmesh.new(); n, k = 72, 12
    ring = [[m.verts.new((.004 + (.133 + r * math.cos(b)) * math.cos(a), .041 + (.105 + r * math.cos(b)) * math.sin(a), .662 + r * 1.35 * math.sin(b) + .012 * math.sin(a))) for b in np.linspace(0, 2 * math.pi, k, endpoint=False)] for a in np.linspace(0, 2 * math.pi, n, endpoint=False) for r in (.011,)]
    for i in range(n):
        for j in range(k): m.faces.new((ring[i][j], ring[(i + 1) % n][j], ring[(i + 1) % n][(j + 1) % k], ring[i][(j + 1) % k]))
    steel = bpy.data.materials.new('ring'); steel.use_nodes = True; k_ = steel.node_tree.nodes['Principled BSDF'].inputs; k_['Base Color'].default_value = (.045, .13, .42, 1); k_['Metallic'].default_value = .85; k_['Roughness'].default_value = .32
    o = mesh_of('lock', m, steel); o.data.shade_smooth(); o.data.uv_layers.new(name=bodies[0].data.uv_layers[0].name)
    near = np.zeros((len(o.data.vertices), len(KEPT)), np.float32); near[:, KEPT.index('Spine2')] = 1; bind(o, mine, near); bodies.append(o)
    # Her head and her neck, down to where they go into the collar.
    keep = {i for i, p in enumerate(moved) if p[2] > .575 and abs(p[0]) < .13}
    her.data.materials[0], her.data.materials[1], her.data.materials[2] = material('neck', 'neck-colour.png', rough=.55), material('head', 'head-colour.png', 'head-orm.png', 'head-normal.png'), material('hair', 'hair-colour.png', alpha=True, rough=.5)
    blocks = her.data.shape_keys.key_blocks; basis = np.array([q.co[:] for q in blocks['Basis'].data]); W = np.array(her.matrix_world.to_3x3()); shapes = {}
    for k in blocks:
        for end, name in SHAPES.items():
            if k.name.endswith(end): shapes[name] = (np.array([q.co[:] for q in k.data]) - basis) @ W.T
    used = sorted(keep); new = {v: i for i, v in enumerate(used)}; polys = [p for p in her.data.polygons if all(v in new for v in p.vertices)]
    me = bpy.data.meshes.new('head'); me.from_pydata([tuple(moved[v]) for v in used], [], [tuple(new[v] for v in p.vertices) for p in polys])
    for m in her.data.materials: me.materials.append(m)
    old = her.data.uv_layers[0].data; uv = me.uv_layers.new(name='UVMap')
    for q, p in zip(me.polygons, polys):
        q.material_index = p.material_index; q.use_smooth = True
        for a, b in zip(q.loop_indices, p.loop_indices): uv.data[a].uv = old[b].uv
    face = link(bpy.data.objects.new('head', me)); face.shape_key_add(name='Basis')
    turn_head = np.array((turned['Head'] @ was['Head'].inverted()).to_matrix()) * .97
    for name, d in shapes.items():
        k = face.shape_key_add(name=name); d = d[used] @ turn_head.T
        k.data.foreach_set('co', (np.array([moved[v] for v in used]) + d).astype(np.float32).ravel())
    bind(face, mine, w[used])
    # Her hair is thin sheets, with gaps between them. Something dark inside keeps the sky from showing through.
    knot = moved[[v for q in polys if q.material_index == 2 for v in q.vertices]]; knot = knot[knot[:, 1] > np.percentile(knot[:, 1], 45)]; mid, wide = (knot.max(0) + knot.min(0)) / 2, np.ptp(knot, axis=0) / 2
    m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=20, v_segments=14, radius=1); [setattr(v, 'co', Vector(mid + np.array(v.co) * wide * .84)) for v in m.verts]
    dark = bpy.data.materials.new('knot'); dark.use_nodes = True; k_ = dark.node_tree.nodes['Principled BSDF'].inputs; k_['Base Color'].default_value = (.012, .008, .006, 1); k_['Roughness'].default_value = .6
    o = mesh_of('knot', m, dark); o.data.shade_smooth(); o.data.uv_layers.new(name=bodies[0].data.uv_layers[0].name); near = np.zeros((len(o.data.vertices), len(KEPT)), np.float32); near[:, KEPT.index('Head')] = 1; bind(o, mine, near); print('knot', mid.round(3), wide.round(3))
    print('shapes', len(shapes), sorted(shapes))
    for o in [rig, her, *(m for m in meshes[1:])]: bpy.data.objects.remove(o)
    for group, name in ((bodies, 'suit'), (hats, 'helmet')):
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in group]; bpy.context.view_layer.objects.active = group[0]; bpy.ops.object.join(); group[0].name = name
    hat = hats[0]; hat.parent = mine; hat.parent_type = 'BONE'; hat.parent_bone = 'Head'
    hat.matrix_world = Matrix.Identity(4)
    for name, (file, part) in CLIPS.items(): perform(mine, name, file, part, goal)
    # From the coordinates of the suit to metres on the ground.
    mine.scale = (.94,) * 3; mine.location = (0, 0, .909 * .94)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')))
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_optimize_animation_size=True, export_image_format='WEBP', export_image_quality=88, export_morph_normal=False, export_def_bones=False, export_yup=True, export_tangents=False)
    print('written', OUT.stat().st_size // 1024, 'KB', len(bodies[0].data.polygons), len(face.data.polygons))


def perform(mine, name, file, part, goal):
    """Has her do what somebody did when their motions were recorded."""
    source, extra = load(BOX / 'Assets/Animations' / ('all_animations_max_motextr_' + file + '.max.fbx')); s = bpy.context.scene
    a, b = part or tuple(int(q) for q in source.animation_data.action.frame_range); W = source.matrix_world; order = [n for n in KEPT if n not in ('LEye', 'REye')]
    hips = goal['Pelvis'].z + .909; s.frame_set(a); high = (W @ next(p for p in source.pose.bones if plain(p.name) == 'Pelvis').head)
    action = bpy.data.actions.new(name); mine.animation_data_create(); mine.animation_data.action = action
    rest = {n: mine.data.bones[n].matrix_local.to_quaternion() for n in KEPT}; up = {n: mine.data.bones[n].parent.name if mine.data.bones[n].parent else None for n in KEPT}
    for p in mine.pose.bones: p.rotation_mode = 'QUATERNION'
    was = {}
    for f in range(a, b + 1, 2):
        s.frame_set(f); there = {plain(p.name): p for p in source.pose.bones}; world = {}
        for n in order:
            world[n] = ROOM.get(n, Quaternion()) @ turn_of(W @ there[n].matrix); parent = up[n]
            local = (rest[parent].inverted() @ rest[n]).inverted() @ (world[parent].inverted() @ world[n]) if parent else rest[n].inverted() @ world[n]
            if n in was and was[n].dot(local) < 0: local.negate()
            was[n] = local.copy(); p = mine.pose.bones[n]; p.rotation_quaternion = local; p.keyframe_insert('rotation_quaternion', frame=(f - a) / 2, group=n)
        move = (W @ there['Pelvis'].head - high) * (hips / .92); p = mine.pose.bones['Pelvis']; p.location = rest['Pelvis'].inverted() @ move; p.keyframe_insert('location', frame=(f - a) / 2, group='Pelvis')
    track = mine.animation_data.nla_tracks.new(); track.name = name; track.strips.new(name, 0, action); mine.animation_data.action = None
    for o in [source, *extra]: bpy.data.objects.remove(o)
    print(name, (b - a) // 2, 'pictures')


bpy.context.scene.render.fps = 15
main()
