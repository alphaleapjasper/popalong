"""Astronaut Pip. Her suit is after the space suit by IgorSholopov; her bones and the way she moves come from Microsoft's Rocketbox. Her head
is made by head.py, cap.py and face.py, the folds of her suit by cloth.py, and her gloves and her helmet by gear.py.
python3 studio/shots/pip.py <microsoft-rocketbox> <folder with face.blend and suit-folds.npz> <out.glb>

The bones are set where the joints of the suit are, each turned the way it is in the recordings when her limbs point as they do in the
suit. After that, a recorded turn means the same to her as it did to the person who made it."""
import io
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
import gear  # noqa: E402
from kit import bring, inside, link, mesh_of  # noqa: E402

BOX, MADE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
WORK = MADE / 'maps'; WORK.mkdir(parents=True, exist_ok=True)
WHO = 'Female_Adult_11'
#: Where the joints of the suit are, in the coordinates it was modelled in. The left side; the right is its mirror image.
JOINTS = {
    'Pelvis': (0, .02, .0), 'Spine': (0, .025, .12), 'Spine1': (0, .032, .25), 'Spine2': (0, .035, .38), 'Neck': (0, .045, .588), 'Head': (0, .034, .694),
    'L Clavicle': (.03, .035, .53), 'L UpperArm': (.178, .045, .53), 'L Forearm': (.378, .066, .295), 'L Hand': (.548, .055, .118),
    'L Thigh': (.1, .025, -.03), 'L Calf': (.135, .012, -.43), 'L Foot': (.14, .035, -.80), 'L Toe0': (.137, -.085, -.885),
}
KEPT = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LEye', 'REye'] + [f'{s} {b}' for s in 'LR' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', *(f'Finger{i}{j}' for i in range(5) for j in ('', '1', '2')), 'Thigh', 'Calf', 'Foot', 'Toe0')]
CHAIN = {'Clavicle': 'UpperArm', 'UpperArm': 'Forearm', 'Forearm': 'Hand', 'Thigh': 'Calf', 'Calf': 'Foot', 'Foot': 'Toe0'}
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
    """Two embroidered patches, 512 dots across: a picture of the colours, and one of the threads."""
    def launch(d, s):
        for x, y, r in ((.27, .3, .028), (.73, .24, .022), (.2, .52, .018), (.8, .5, .026), (.6, .17, .016)): star(d, s * x, s * y, s * r, '#f4ead0', 4, .3, 0)
        d.pieslice((s * .12, s * .62, s * .88, s * 1.3), 180, 360, fill='#c9502f'); d.polygon([(s * .5, s * .16), (s * .585, s * .36), (s * .585, s * .62), (s * .415, s * .62), (s * .415, s * .36)], fill='#f3efe6')
        d.polygon([(s * .415, s * .5), (s * .32, s * .68), (s * .415, s * .64)], fill='#dda036'); d.polygon([(s * .585, s * .5), (s * .68, s * .68), (s * .585, s * .64)], fill='#dda036'); d.ellipse((s * .455, s * .37, s * .545, s * .46), fill='#22406e')
        d.polygon([(s * .44, s * .64), (s * .56, s * .64), (s * .5, s * .8)], fill='#f6c44c')
    def name(d, s):
        star(d, s * .5, s * .33, s * .19, '#f2c14a'); f = font(s * .27); d.text((s * .5, s * .66), 'PIP', font=f, fill='#f6f1e4', anchor='mm')
    sheet, slope = Image.new('RGB', (1024, 512), (90, 80, 70)), Image.new('RGB', (1024, 512), (128, 128, 255)); y, x = np.mgrid[0:512, 0:512].astype(np.float32); rng = np.random.default_rng(12)
    for k, (ring, field, draw) in enumerate((('#d9d2c0', '#1f3a66', launch), ('#dda036', '#6d1f2b', name))):
        c = np.asarray(patch(512, ring, field, draw).convert('RGB')).astype(np.float32) / 255; r, a = np.hypot(x - 255.5, y - 255.5), np.arctan2(y - 255.5, x - 255.5); grey = cv2.GaussianBlur(c.mean(2), (0, 0), 1.5)
        # Every colour is sewn in its own direction, and the edge is wound round with thick thread.
        turn = np.floor(grey * 7) * .7 + .4; thread = np.sin((x * np.cos(turn) + y * np.sin(turn)) * 2 * np.pi / 5.2) + .35 * cv2.GaussianBlur(rng.standard_normal((512, 512)).astype(np.float32), (0, 0), 1.2) * 3; rim = r > 236; thread = np.where(rim, np.sin(a * 190 + (r - 246) * .10) * 1.3, thread); h = thread * .5 + np.where(rim, 2.6 * np.sqrt(np.clip(1 - ((r - 246) / 11) ** 2, 0, 1)), 0) - 1.6 * np.exp(-((r - 233) / 2.5) ** 2); h += cv2.GaussianBlur(np.abs(cv2.Laplacian(grey, cv2.CV_32F)), (0, 0), 1.5) * -14
        gx, gy = np.gradient(h, axis=1) * .55, np.gradient(h, axis=0) * .55; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); c = c * (.80 + .20 * np.clip(thread * .5 + .5, 0, 1))[..., None] * (1 - .10 * rng.random((512, 512, 1))); sheet.paste(Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)), (512 * k, 0)); slope.paste(Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)), (512 * k, 0))
    sheet.save(WORK / 'patch-colour.png'); slope.save(WORK / 'patch-normal.png')


def cloud(n, size, seed): g = np.random.default_rng(seed).standard_normal((size, size)).astype(np.float32); return cv2.resize(np.pad(g, 2, mode='wrap'), (n, n), interpolation=cv2.INTER_CUBIC)


def suit_maps(ao, slope, high):
    """The colours of the suit, twice as fine as they came: worn, a little yellow, and dirty where a suit gets dirty. `ao`, `slope` and `high` were
    baked from the folds: how much light reaches the cloth, the way it faces, and how high above the ground it is."""
    from_ = lambda n: Image.open(io.BytesIO(inside('a-suit')[n])).convert('RGB'); N = 2048
    c = from_(23).resize((N, N), Image.LANCZOS); orm = from_(24); d = ImageDraw.Draw(c); cloth = (177, 177, 177)
    d.ellipse((2 * 377 - 54, 2 * 655 - 54, 2 * 377 + 54, 2 * 655 + 54), fill=cloth); d.ellipse((2 * 531 - 50, 2 * 652 - 50, 2 * 531 + 50, 2 * 652 + 50), fill=cloth)
    for q in ([(736, 740), (800, 697), (846, 744), (826, 770), (756, 784)], [(606, 670), (626, 670), (646, 736), (636, 740), (606, 706)]): d.polygon([(2 * x, 2 * y) for x, y in q], fill=cloth)
    a = np.asarray(c).astype(np.float32) / 255; a = np.where(a.max(2, keepdims=True) < .2, np.array([.66, .66, .65], np.float32), a); was = np.asarray(orm.resize((N, N), Image.BICUBIC)).astype(np.float32) / 255; collar = (cv2.GaussianBlur(high, (0, 0), 2) > .909 + .575)[..., None]; a = np.where(collar, np.array([.69, .69, .68], np.float32), a); light = a.min(2, keepdims=True) > .55; a = np.where(light, a / .69 * np.array([.765, .750, .715], np.float32), a)
    # Dust gathers in the folds and rubs off on the ridges, and there is more of it further down.
    hollow = np.clip((cv2.GaussianBlur(ao, (0, 0), 14) - ao) * 5, 0, 1); ridge = np.clip((ao - cv2.GaussianBlur(ao, (0, 0), 10)) * 6, 0, 1); spots = np.clip(cloud(N, 90, 5) * .5 + cloud(N, 24, 6) * .6 - .55, 0, 1); low = np.clip((.62 - high) / .55, 0, 1) ** 1.5; dirt = np.clip(hollow * .30 + spots * (.10 + .32 * low) + low * .16 + np.clip(1 - was[:, :, 0], 0, 1) * .25, 0, .75)[..., None]
    a = a * (1 - dirt) + a * np.array([.60, .52, .42]) * dirt; a *= (1 + ridge * .05 + cloud(N, 700, 7) * .012 + cloud(N, 12, 8) * .018)[..., None]
    # The weave: threads over and under each other, half a millimetre wide.
    y, x = np.mgrid[0:N, 0:N]; t = np.sin(x * 2 * np.pi / 3.1) * np.sin(y * 2 * np.pi / 3.1); a *= (1 + t * .010)[..., None]; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / 'suit-colour.png')
    own = np.asarray(from_(25).resize((N, N), Image.BICUBIC)).astype(np.float32) / 255 * 2 - 1; n = slope * 2 - 1; y, x = np.mgrid[0:N, 0:N].astype(np.float32); bend = [cloud(N, 22, k) * 26 for k in (31, 32)]; run = lambda size, seed, sx, sy: cv2.remap(cloud(N, size, seed), (x * sx + bend[0]) % N, (y * sy + bend[1]) % N, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    # Small creases run across the cloth here and there, some this way and some that way. In between it is smooth.
    here = np.clip(cloud(N, 26, 33) * .6 + .25, 0, 1) + hollow * .5; crease = -np.exp(-(run(70, 9, .45, 1) / .16) ** 2) * here - np.exp(-(run(70, 10, 1, .4) / .16) ** 2) * np.clip(1 - here, 0, 1) * .8; crease = cv2.GaussianBlur(crease, (0, 0), 1.1) * .85 + cloud(N, 420, 34) * .035 + t * .035; gx, gy = np.gradient(crease, axis=1) * 1.5, np.gradient(crease, axis=0) * 1.5
    # Folds, then what was sewn, then small creases on top.
    m = np.stack([n[:, :, 0] / np.maximum(n[:, :, 2], .2) + own[:, :, 0] / np.maximum(own[:, :, 2], .2) * 1.1 - gx, n[:, :, 1] / np.maximum(n[:, :, 2], .2) + own[:, :, 1] / np.maximum(own[:, :, 2], .2) * 1.1 + gy, np.ones((N, N))], -1); m /= np.linalg.norm(m, axis=2, keepdims=True); Image.fromarray(((m * .5 + .5) * 255 + .5).astype(np.uint8)).save(WORK / 'suit-normal.png')
    q = np.stack([np.clip(ao, 0, 1) * (.35 + .65 * was[:, :, 0]), np.clip(.80 + dirt[..., 0] * .15 - ridge * .08, .5, 1), np.where(light[..., 0], 0, was[:, :, 2])], -1); Image.fromarray((np.clip(q, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(WORK / 'suit-orm.png')


#: Where the maps of the small parts go on the one map they share: x, y and size, out of 2048.
CELLS = {'ventsmain_001': (0, 0, 1024, (20, 21, 22)), 'boots': (1024, 0, 1024, (3, 4, 5)), 'buttons': (0, 1024, 1024, (17, 18, 19))}


def part_maps():
    for k, what in enumerate(('colour', 'orm', 'normal')):
        sheet = Image.new('RGB', (2048, 2048), ((128, 128, 128), (255, 160, 0), (128, 128, 255))[k])
        for x, y, size, maps in CELLS.values():
            if maps[k] is None: continue
            i = (Image.open(WORK / f'boots-{what}.png') if maps[0] == 3 else Image.open(io.BytesIO(inside('a-suit')[maps[k]]))).convert('RGB').resize((size, size), Image.LANCZOS)
            sheet.paste(i, (x, y))
        (sheet if k == 0 else sheet.resize((1024, 1024), Image.LANCZOS)).save(WORK / f'parts-{what}.png')


def material(name, colour, orm=None, normal=None, alpha=False, metal=0.0, rough=.6, uv=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']
    def tex(f, space='sRGB'): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f)); i.image.colorspace_settings.name = space; return i
    if isinstance(colour, tuple): p.inputs['Base Color'].default_value = (*colour, 1)
    else: c = tex(colour); t.links.new(c.outputs[0], p.inputs['Base Color'])
    if alpha: t.links.new(c.outputs[1], p.inputs['Alpha'])
    if orm:
        o = tex(orm, 'Non-Color'); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(o.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic'])
    else: p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if normal:
        n = tex(normal, 'Non-Color'); k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal'])
    return m


# --- bones ----------------------------------------------------------------------------------------


def mirrored(p): return Vector((-p[0], p[1], p[2]))


def places(rig, joints=None, ends=None, eyes=None):
    """Where every bone starts in the suit, and which way it is turned there. The glove knows best where its fingers are."""
    W = rig.matrix_world; at = {n: W @ bone_in(rig.data, n).head_local for n in KEPT}; was = {n: turn_of(W @ bone_in(rig.data, n).matrix_local) for n in KEPT}
    goal = {n: Vector(p) for n, p in JOINTS.items()}; goal |= {n.replace('L ', 'R ', 1): mirrored(p) for n, p in JOINTS.items() if n.startswith('L ')}
    tip = Vector((.6495, .0758, -.019))  # Where the fingers of its gloves end.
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
    if joints:
        nxt = lambda n: f'{n[:-1]}' if False else (n + '1' if re.search(r'Finger\d$', n) else n[:-1] + '2')
        for n, p in joints.items():
            last = n.endswith('2') and len(n.split('Finger')[1]) == 2; old = (at[nxt(n)] - at[n]) if not last else (at[n] - at[n[:-1] + '1']); new = (ends[n] if last else joints[nxt(n)]) - p; goal[n] = p; turned[n] = old.rotation_difference(new) @ was[n]
    if eyes is not None:
        for n, p in zip(('LEye', 'REye'), eyes): goal[n] = goal['Head'] + (turned['Head'] @ was['Head'].inverted()) @ (Vector(p) - at['Head']) * .97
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


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def told(tree, faces, w, v):
    """The bones that a point follows, from the nearest place on something that already knows."""
    out = np.zeros((len(v), w.shape[1]), np.float32)
    for i, p in enumerate(v):
        hit, _, f, _ = tree[0].find_nearest(Vector(p)); q = tree[1][list(faces[f])]; d = 1 / (np.linalg.norm(q - np.array(hit), axis=1) + 1e-4); out[i] = (w[list(faces[f])] * d[:, None]).sum(0) / d.sum()
    return out


def one(names, n):
    out = np.zeros((n, len(KEPT)), np.float32)
    for k, share in names.items(): out[:, KEPT.index(k)] = share
    return out


def islands(o):
    """Which points hang together, wherever they are in the list."""
    same = np.unique(np.round(points(o), 5), axis=0, return_inverse=True)[1].ravel(); up = np.arange(same.max() + 1)
    def top(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for e in o.data.edges:
        a, b = top(same[e.vertices[0]]), top(same[e.vertices[1]])
        if a != b: up[a] = b
    return np.unique([top(a) for a in same], return_inverse=True)[1]


def folded(suit, hard):
    """The suit as it fell, and a lighter one that keeps the folds in pictures: how it slopes, where light gets in, and how high it is."""
    k = np.load(MADE / 'suit-folds.npz'); o = suit; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.remove_doubles(m, verts=m.verts, dist=1e-5); m.to_mesh(o.data); m.free()
    q = o.modifiers.new('fine', 'SUBSURF'); q.levels = 1; q.uv_smooth = 'PRESERVE_BOUNDARIES'; bpy.ops.object.modifier_apply(modifier=q.name); assert np.abs(points(o) - k['v']).max() < 1e-4
    # A fold is as deep as it is, but whole parts of the suit should not wander off.
    e = np.array([tuple(q.vertices) for q in o.data.edges]); n = np.bincount(e.ravel(), minlength=len(k['v']))[:, None]; wide = k['d'].copy()
    for _ in range(60): t = np.zeros_like(wide); np.add.at(t, e[:, 0], wide[e[:, 1]]); np.add.at(t, e[:, 1], wide[e[:, 0]]); wide = .3 * wide + .7 * t / n
    d = (k['d'] - wide) * 1.0 + wide * .25; far = np.linalg.norm(d, axis=1, keepdims=True); d *= np.minimum(1, .020 / np.maximum(far, 1e-9))
    # Straps, flaps and pockets were sewn on. They are too thin to be let loose, so nothing moves where the suit bends sharply already.
    v = k['v']; nb = np.zeros_like(v); np.add.at(nb, e[:, 0], v[e[:, 1]]); np.add.at(nb, e[:, 1], v[e[:, 0]]); sharp = np.linalg.norm(nb / n - v, axis=1); long = np.zeros(len(v)); np.add.at(long, e.ravel(), np.repeat(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), 2)); sharp = np.clip(sharp / (long / n[:, 0]) * 6 - .75, 0, 1)
    for i in range(26):
        t = sharp.copy(); (np.maximum.at if i < 3 else np.add.at)(t, e[:, 0], sharp[e[:, 1]]); (np.maximum.at if i < 3 else np.add.at)(t, e[:, 1], sharp[e[:, 0]]); sharp = t if i < 3 else t / (n[:, 0] + 1)
    d *= 1 - np.clip(sharp * 1.5, 0, 1)[:, None]; v = v + d
    # The sleeve goes into the cuff of the glove, so it is narrower there.
    hand, arm = np.array(JOINTS['L Hand']), np.array(JOINTS['L Hand']) - np.array(JOINTS['L Forearm']); arm /= np.linalg.norm(arm)
    for sign in (1, -1): q = v * (sign, 1, 1) - hand; t = q @ arm; round_ = q - np.outer(t, arm); in_ = np.clip((t + .155) / .05, 0, 1) * (v[:, 0] * sign > .3); v = v - (round_ * (.24 * in_)[:, None]) * (sign, 1, 1)
    # And under whatever is screwed on, the cloth is pressed flat.
    for x, y, z, r in hard: q = np.clip(1.25 - np.hypot(v[:, 0] - x, v[:, 2] - z) / r * .75, 0, 1); q = np.clip(q * 2.2, 0, 1) * (v[:, 1] < 0); v[:, 1] = np.where(q > 0, v[:, 1] + (np.maximum(v[:, 1], y) - v[:, 1]) * q, v[:, 1])
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); o.data.update(); o.data.shade_smooth()
    fine = link(o.copy()); fine.data = o.data.copy(); q = fine.modifiers.new('fine', 'SUBSURF'); q.levels = q.render_levels = 1; q = o.modifiers.new('fewer', 'DECIMATE'); q.ratio = .55; q.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier=q.name); print('suit', len(o.data.polygons))
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; b = s.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .006; b.max_ray_distance = .014; b.margin = 16; mat = bpy.data.materials.new('bake'); mat.use_nodes = True; t = mat.node_tree; o.data.materials.clear(); o.data.materials.append(mat); g = {}
    high = bpy.data.materials.new('high'); high.use_nodes = True; z = high.node_tree; a, x, l = z.nodes.new('ShaderNodeNewGeometry'), z.nodes.new('ShaderNodeSeparateXYZ'), z.nodes.new('ShaderNodeEmission'); z.links.new(a.outputs['Position'], x.inputs[0]); w = z.nodes.new('ShaderNodeMath'); w.operation = 'ADD'; w.inputs[1].default_value = .909; z.links.new(x.outputs[2], w.inputs[0]); z.links.new(w.outputs[0], l.inputs[0]); z.links.new(l.outputs[0], z.nodes['Material Output'].inputs[0]); fine.data.materials.clear(); fine.data.materials.append(high)
    others = [q for q in bpy.data.objects if q not in (o, fine) and not q.hide_render]; [setattr(q, 'hide_render', True) for q in others]  # Or they would stand in the light.
    for name, kind, samples, size in (('slope', 'NORMAL', 4, 2048), ('ao', 'AO', 40, 1024), ('high', 'EMIT', 1, 512)):
        img = bpy.data.images.new(name, size, size, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples; bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind)
        a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1, :, :3].copy(); g[name] = a if name == 'slope' else cv2.resize(cv2.GaussianBlur(a[:, :, 0], (0, 0), 1.2), (2048, 2048), interpolation=cv2.INTER_CUBIC)
    b.use_selected_to_active = False; bpy.data.objects.remove(fine); [setattr(q, 'hide_render', False) for q in others]; return g


def patches(suit, cloth):
    """The two patches, sewn on to the suit: they lie on it, wherever it is."""
    m = bmesh.new(); tree = BVHTree.FromObject(suit, bpy.context.evaluated_depsgraph_get()); uv = m.loops.layers.uv.new('UVMap')
    for k, (x, z, r, turn) in enumerate(((-.1090, .5030, .0350, -8), (.1050, .4960, .0315, 8))):
        rings, a0 = [], math.radians(turn); spots = {}
        for q in np.linspace(0, 1, 9)[1:].tolist() + [1.0]:
            ring = []
            for a in np.linspace(0, 2 * math.pi, 40, endpoint=False):
                dx, dz = math.cos(a) * r * q, math.sin(a) * r * q; hit, n, _, _ = tree.ray_cast(Vector((x + dx, -.4, z + dz)), Vector((0, 1, 0))); lift = .0034 if len(rings) < 8 else -.0015; v = m.verts.new(hit + n * lift); spots[v] = (.25 + .5 * k + .25 * q * .985 * math.cos(a + a0), .5 + .5 * q * .985 * math.sin(a + a0)); ring.append(v)
            rings.append(ring)
        hit, n, _, _ = tree.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0))); mid = m.verts.new(hit + n * .0036); spots[mid] = (.25 + .5 * k, .5)
        # Embroidery is stiff: it does not go down into every fold.
        for _ in range(12):
            for i, ring in enumerate(rings[:8]):
                for j, v in enumerate(ring): near = [ring[j - 1], ring[(j + 1) % 40], rings[i - 1][j] if i else mid, rings[min(i + 1, 7)][j]]; v.co.y = min(v.co.y, .5 * v.co.y + .5 * sum(q.co.y for q in near) / 4)
        new = [m.faces.new((mid, rings[0][i], rings[0][(i + 1) % 40])) for i in range(40)] + [m.faces.new((a[i], b[i], b[(i + 1) % 40], a[(i + 1) % 40])) for a, b in zip(rings, rings[1:]) for i in range(40)]
        for f in new:
            for l in f.loops: l[uv].uv = spots[l.vert]
    bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('patches', m, cloth); o.data.shade_smooth()
    if sum(p.normal.y for p in o.data.polygons) > 0: o.data.flip_normals()
    return o


def collar(steel):
    """The ring that the helmet locks into: turned out of aluminium, with a groove for the seal, bolts, and a lock that slides."""
    m = bmesh.new(); mid = np.array([.001, .0445, .668]); n = 128; line = [(-.004, -.016), (.0065, -.016), (.0085, -.0145), (.0085, -.0085), (.0060, -.0070), (.0060, -.0035), (.0100, -.0020), (.0112, .0000), (.0112, .0050), (.0100, .0065), (.0055, .0070), (.0050, .0050), (.0030, .0050), (.0025, .0085), (.0005, .0100), (-.0040, .0100), (-.0055, .0085), (-.0055, -.0140)]; rings = []
    at = lambda a, r, z: mid + np.array([(.1235 + r) * math.cos(a), (.1120 + r) * math.sin(a), z + .010 * math.sin(a)])
    for a in np.linspace(0, 2 * math.pi, n, endpoint=False): rings.append([m.verts.new(at(a, r, z)) for r, z in line])
    for i in range(n):
        for j in range(len(line)): k = (j + 1) % len(line); m.faces.new((rings[i][j], rings[(i + 1) % n][j], rings[(i + 1) % n][k], rings[i][k]))
    def knob(a, r, z, size, deep, sides=12):
        c, out = at(a, r, z), np.array([math.cos(a), math.sin(a), 0]); side, up = np.array([-math.sin(a), math.cos(a), 0]), np.array([0, 0, 1.0]); rows = [[m.verts.new(c + out * d + (side * math.cos(q) * w[0] + up * math.sin(q) * w[1])) for q in np.linspace(0, 2 * math.pi, sides, endpoint=False)] for d, w in ((-.001, size), (deep * .8, size), (deep, (size[0] * .8, size[1] * .8)), (deep, (size[0] * .45, size[1] * .45)), (deep * .5, (size[0] * .4, size[1] * .4)))]
        for a_, b_ in zip(rows, rows[1:]):
            for i in range(sides): m.faces.new((a_[i], a_[(i + 1) % sides], b_[(i + 1) % sides], b_[i]))
        m.faces.new(rows[-1])
    for a in np.linspace(0, 2 * math.pi, 24, endpoint=False): knob(a + .13, .0085, -.0115, (.0020, .0020), .0012)
    knob(-math.pi / 2, .0112, .0025, (.0125, .0042), .0042, 24); knob(-math.pi / 2 + .32, .0112, .0025, (.0050, .0036), .0030, 16); knob(-math.pi / 2 - .32, .0112, .0025, (.0050, .0036), .0030, 16)
    bmesh.ops.recalc_face_normals(m, faces=m.faces); o = mesh_of('lock', m, steel); o.data.uv_layers.new(name='UVMap'); q = o.modifiers.new('edge', 'EDGE_SPLIT'); q.split_angle = math.radians(38); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.shade_smooth(); bpy.ops.object.modifier_apply(modifier=q.name); return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig, meshes = load(BOX / 'Assets/Avatars/Adults' / WHO / 'Export' / f'{WHO}_facial.fbx'); her = meshes[0]; eyes = np.load(MADE / 'head.npz')['eyes']
    # First the hands of the people who were recorded, which say how a glove has to be turned. Then the glove says where its fingers are.
    at, was, goal, turned = places(rig); hand = goal['L Hand']; gear.sheets(WORK); shared = material('gear', 'gear-colour.png', 'gear-orm.png', 'gear-normal.png'); pairs, joints, ends = gear.gloves(hand, goal['L Finger2'] - hand, goal['L Finger1'] - goal['L Finger4'], KEPT, shared)
    at, was, goal, turned = places(rig, joints, ends, eyes); mine = skeleton(goal, turned); w = weights_of(her)
    # Her body, as it would stand inside the suit: that tells every fold of the cloth which bone it belongs to.
    co = np.array([tuple(her.matrix_world @ v.co) for v in her.data.vertices]); moved = np.zeros_like(co)
    for i, n in enumerate(KEPT):
        q = np.array((turned[n] @ was[n].inverted()).to_matrix()); moved += w[:, i:i + 1] * ((co - np.array(at[n])) @ q.T * (.97 if n in ('Head', 'LEye', 'REye', 'Neck') else 1) + np.array(goal[n]))
    faces = [tuple(p.vertices) for p in her.data.polygons]; body = (BVHTree.FromPolygons([tuple(p) for p in moved], faces), moved); part_maps(); badges(); bodies, hats = [], []
    small, cloth, sewn = material('parts', 'parts-colour.png', 'parts-orm.png', 'parts-normal.png'), material('suit', 'suit-colour.png', 'suit-orm.png', 'suit-normal.png') if (WORK / 'suit-colour.png').exists() else None, material('patch', 'patch-colour.png', normal='patch-normal.png', rough=.78)
    suit = {o.material_slots[0].material.name: o for o in bring('a-suit')}
    # She has better boots than the ones that came with it.
    bpy.data.objects.remove(suit['boots'])
    with bpy.data.libraries.load(str(MADE / 'boots.blend')) as (src, dst): dst.objects = ['bootL', 'bootR']
    bpy.ops.object.select_all(action='DESELECT'); [link(q).select_set(True) for q in dst.objects]; bpy.context.view_layer.objects.active = dst.objects[0]; bpy.ops.object.join(); suit['boots'] = dst.objects[0]
    for kind, o in list(suit.items()):
        if kind not in ('base_002', *CELLS): bpy.data.objects.remove(o); del suit[kind]; continue
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        if kind in CELLS:
            x, y, size, _ = CELLS[kind]; uv = np.array([u.uv[:] for u in o.data.uv_layers[0].data]); uv = np.stack([(x + uv[:, 0] * size) / 2048, 1 - (y + (1 - uv[:, 1]) * size) / 2048], 1); o.data.uv_layers[0].data.foreach_set('uv', uv.astype(np.float32).ravel()); o.material_slots[0].material = small
    v = points(suit['ventsmain_001']); hard = []
    for x, z in ((.045, .4375), (.0765, .351), (.0765, .272)):
        for sx in (1, -1): m = np.hypot(v[:, 0] - sx * x, v[:, 2] - z); hard.append((sx * x, np.median(v[(m > .024) & (m < .032), 1]) + .0035, z, .031))
    o = suit['base_002']; g = folded(o, hard); suit_maps(g['ao'], g['slope'], g['high']); cloth = material('suit', 'suit-colour.png', 'suit-orm.png', 'suit-normal.png'); o.data.materials.clear(); o.data.materials.append(cloth); near = told(body, faces, w, points(o))
    for n in KEPT:  # Her neck and her fingers have no business in the cloth.
        j = KEPT.index(n)
        if n in ('Head', 'Neck', 'LEye', 'REye'): near[:, KEPT.index('Spine2')] += near[:, j]; near[:, j] = 0
        if 'Finger' in n: near[:, KEPT.index(n[0] + ' Hand')] += near[:, j]; near[:, j] = 0
    near = smoothed(o, near, 14); bind(o, mine, near); bodies.append(o); skin = (BVHTree.FromPolygons([tuple(p) for p in points(o)], [tuple(p.vertices) for p in o.data.polygons]), points(o)); of = [tuple(p.vertices) for p in o.data.polygons]
    for kind in CELLS:  # Whatever is screwed on goes where the cloth under it goes, in one piece.
        o = suit[kind]; v = points(o)
        if kind == 'boots':  # A sole like that does not bend. Its shaft goes with her leg.
            q = np.zeros((len(v), len(KEPT)), np.float32); leg = np.clip((v[:, 2] + .909 - .098) / .085, 0, 1); leg = leg * leg * (3 - 2 * leg)
            for side, on in (('L', v[:, 0] > 0), ('R', v[:, 0] <= 0)): q[on, KEPT.index(f'{side} Calf')] = leg[on]; q[on, KEPT.index(f'{side} Foot')] = 1 - leg[on]
        else:
            part = islands(o); q = np.zeros((len(v), len(KEPT)), np.float32); mids = np.array([v[part == k].mean(0) for k in range(part.max() + 1)])
            if kind == 'ventsmain_001':  # Six connectors, each made of many pieces.
                hubs = np.array([(sx * x, -.10, z) for sx in (1, -1) for x, z in ((.045, .4375), (.0765, .351), (.0765, .272))]); own = np.abs(mids[:, None, [0, 2]] - hubs[None][:, :, [0, 2]]).sum(2).argmin(1); mids = hubs[own]
            q = told(skin, of, near, mids)[part]
        bind(o, mine, q); bodies.append(o)
    o = patches(suit['base_002'], sewn); mids = np.array([[-.109, -.09, .503], [.105, -.09, .496]]); bind(o, mine, told(skin, of, near, mids)[(points(o)[:, 0] > 0).astype(int)]); bodies.append(o)
    steel = material('ring', (.035, .105, .36), metal=.9, rough=.30); o = collar(steel); bind(o, mine, one({'Spine2': 1}, len(o.data.vertices))); bodies.append(o)
    for side in 'LR':
        for o, q in pairs[side]: bind(o, mine, q); bodies.append(o)
    # Her head comes with everything that is on it.
    with bpy.data.libraries.load(str(MADE / 'face.blend')) as (src, dst): dst.objects = [n for n in src.objects if n in ('skin', 'hairs', 'eyeL', 'eyeR', 'Gums', 'Teeth', 'ScleraL', 'ScleraR', 'DripMeshL', 'DripMeshR', 'cap', 'boom', 'foam')]
    turn = np.array((turned['Head'] @ was['Head'].inverted()).to_matrix()); put = lambda v: (v - np.array(at['Head'])) @ turn.T * .97 + np.array(goal['Head']); face = []; mouth = material('mouth', 'mouth.png', rough=.28); wet = material('wet', (0, 0, 0), rough=.04); cap = material('cap', 'cap-colour.png', 'cap-orm.png', 'cap-normal.png'); black = material('black', (.02, .02, .022), rough=.5)
    looks = {'skin': material('skin', 'skin-colour.png', 'skin-orm.png', 'skin-normal.png'), 'hairs': material('lash', (.042, .025, .017), rough=.5), 'eyeL': (eye := material('eye', 'eye-colour.png', rough=.3)), 'eyeR': eye, 'Gums': mouth, 'Teeth': mouth, 'cap': cap, 'boom': black, 'foam': black}
    for o in dst.objects:
        link(o); v = put(points(o)); keys = o.data.shape_keys
        if keys: [k.data.foreach_set('co', put(np.array([q.co[:] for q in k.data])).astype(np.float32).ravel()) for k in keys.key_blocks]
        o.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); o.data.update(); which = [f.material_index for f in o.data.polygons]; o.data.materials.clear(); o.data.materials.append(looks.get(o.name, wet))
        if o.name == 'hairs': o.data.materials.append(material('flesh', (.50, .175, .135), rough=.22)); o.data.polygons.foreach_set('material_index', which)
        if o.name in ('Gums', 'Teeth') and len(o.data.polygons) > 3000: pass
        while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(next(u for u in o.data.uv_layers if u.name != 'skin') if 'skin' in o.data.uv_layers else o.data.uv_layers[-1])
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers[0].name = 'UVMap'
        if o.name.startswith('Sclera'):  # How open the sky is for every place on her eye, between her lids.
            lids = next(q for q in dst.objects if q.name == 'skin'); tree = BVHTree.FromPolygons([tuple(p) for p in (points(lids) if lids in face else put(points(lids)))], [tuple(p.vertices) for p in lids.data.polygons]); mid = (v.max(0) + v.min(0)) / 2; rng = np.random.default_rng(1); open_ = np.zeros(len(v))
            for i, p in enumerate(v):
                n = (p - mid) / np.linalg.norm(p - mid); d = rng.standard_normal((64, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d = d + n * 1.02; open_[i] = 0 if n[1] > -.1 else np.mean([tree.ray_cast(Vector(p + n * .0004), Vector(q), .03)[0] is None for q in d])
            lv = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', lv); o.data.uv_layers[0].data.foreach_set('uv', np.stack([np.clip(open_ * 1.35 + .05, 0, 1), np.zeros(len(v))], 1)[lv].astype(np.float32).ravel())
        elif o.name.startswith('Drip'): o.data.uv_layers[0].data.foreach_set('uv', np.tile(np.float32((1, 0)), len(o.data.loops)))
        if o.name == 'skin':
            q = told(body, faces, w, v)
            for n in ('LEye', 'REye'): q[:, KEPT.index('Head')] += q[:, KEPT.index(n)]; q[:, KEPT.index(n)] = 0  # Her lids are part of her head, whatever her eyes do.
            keep = [KEPT.index(k) for k in ('Head', 'Neck', 'Spine2')]; rest = q.sum(1) - q[:, keep].sum(1); q[:, [i for i in range(len(KEPT)) if i not in keep]] = 0; q[:, KEPT.index('Spine2')] += rest; bind(o, mine, smoothed(o, q, 6))
        else: bind(o, mine, one({{'eyeL': 'LEye', 'eyeR': 'REye'}.get(o.name, 'Head'): 1}, len(v)))
        face.append(o)
    top = max(points(o)[:, 2].max() for o in face); front = min(points(o)[:, 1].min() for o in face); print('head reaches', round(top, 3), 'and', round(front, 3))
    hats = gear.helmet((.001, .010, .806), .186, shared, material('visor', (.95, .62, .24), metal=1.0, rough=.045), (np.array([.001, .0445, .668]), (.1235, .1120)))
    for o in [rig, *meshes]: bpy.data.objects.remove(o)
    still = [o for o in face if not o.data.shape_keys]; alive = [o for o in face if o.data.shape_keys]
    for group, name in ((bodies, 'suit'), (still, 'head'), (hats, 'helmet')):
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in group]; bpy.context.view_layer.objects.active = group[0]; bpy.ops.object.join(); group[0].name = name
    hat = hats[0]; hat.parent = mine; hat.parent_type = 'BONE'; hat.parent_bone = 'Head'; hat.matrix_world = Matrix.Identity(4)
    for name, (file, part) in CLIPS.items(): perform(mine, name, file, part, goal)
    # From the coordinates of the suit to metres on the ground.
    mine.scale = (.94,) * 3; mine.location = (0, 0, .909 * .94)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')))
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_optimize_animation_size=True, export_image_format='WEBP', export_image_quality=90, export_morph_normal=False, export_def_bones=False, export_yup=True, export_tangents=True)
    print('written', OUT.stat().st_size // 1024, 'KB', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'})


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
