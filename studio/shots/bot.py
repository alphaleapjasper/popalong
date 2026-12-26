"""The robot on one wheel, after the Wheeled Robot by milinam2002: python3 studio/shots/bot.py <out.glb>
It is made of loose pieces, so every one of them can have the bone that a real one would turn on."""
import heapq
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link  # noqa: E402

OUT = Path(sys.argv[1]); BIG = .60; LINKS = 9


def pieces(o):
    v = np.array([q.co[:] for q in o.data.vertices]); f = np.array([[*p.vertices][:3] for p in o.data.polygons]); same = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel(); of = np.arange(same.max() + 1)
    while True:
        low = of.copy(); np.minimum.at(low, same[f].ravel(), np.repeat(of[same[f]].min(1), 3)); low = low[low]
        if (low == of).all(): return v, f, same, of[same]
        of = low


def along(v, f, same, mine, start):
    """How far every point of a hose is from where it starts, as an ant would walk."""
    ids = np.unique(same[mine]); at = {k: v[np.flatnonzero(same == k)[0]] for k in ids}; near = {k: set() for k in ids}
    for a, b, c in same[f]:
        if a in near: near[a] |= {b, c}; near[b] |= {a, c}; near[c] |= {a, b}
    far = {k: 1e9 for k in ids}; heap = []
    for k in ids:
        if np.linalg.norm(at[k] - start) < .09: far[k] = 0; heap.append((0, k))
    heapq.heapify(heap)
    while heap:
        d, k = heapq.heappop(heap)
        if d > far[k]: continue
        for j in near[k]:
            e = d + np.linalg.norm(at[j] - at[k])
            if e < far[j]: far[j] = e; heapq.heappush(heap, (e, j))
    return np.array([far[k] for k in same[mine]])


def plate(work, name, big_, small_, w, h, at, lean, front=True):
    """A plate of brushed steel with something engraved, screwed on where there was a sticker that nobody could read."""
    r, t = .0040, .0022; n = 512; m = int(n * h / w); big = 4; size = (n * big, m * big); font = lambda q: ImageFont.truetype(str(next(Path('/usr/share/fonts').rglob('DejaVuSans-Bold.ttf'))), int(q * big)); ink = Image.new('L', size, 0); d = ImageDraw.Draw(ink); mid = size[0] / 2
    d.text((mid, m * big * .42), big_, 255, font(m * .52), anchor='mm', stroke_width=big); d.text((mid, m * big * .80), small_, 255, font(m * .135), anchor='mm'); d.rounded_rectangle([9 * big, 9 * big, size[0] - 9 * big, size[1] - 9 * big], 14 * big, outline=255, width=3 * big)
    screw = Image.new('L', size, 0); d = ImageDraw.Draw(screw); slot = Image.new('L', size, 0); e = ImageDraw.Draw(slot)
    for x, a in ((40, .5), (n - 40, 1.9)): c = (x * big, m * big * .5); d.ellipse([c[0] - 15 * big, c[1] - 15 * big, c[0] + 15 * big, c[1] + 15 * big], 255); e.line([c[0] - 13 * big * math.cos(a), c[1] - 13 * big * math.sin(a), c[0] + 13 * big * math.cos(a), c[1] + 13 * big * math.sin(a)], 255, 4 * big)
    ink, screw, slot = (np.asarray(i.resize((n, m), Image.LANCZOS), np.float32) / 255 for i in (ink, screw, slot)); rng = np.random.default_rng(3); soft = lambda a, x, y: np.asarray(Image.fromarray(a.astype(np.float32)).resize((max(1, n // x), max(1, m // y)), Image.BOX).resize((n, m), Image.BICUBIC)); brush = soft(rng.standard_normal((m, n)), 40, 1) * 6; grime = np.clip(soft(rng.standard_normal((m, n)), 14, 14) * 5 + .1, 0, 1); ink = ink * (1 - screw)
    edge = np.minimum.outer(np.minimum(np.arange(m), np.arange(m)[::-1]), np.full(n, 99)).clip(0, 14) / 14; steel = np.array([.63, .62, .60]) * (1 + brush * .05)[..., None] * (1 - grime * .22)[..., None] * (.8 + .2 * edge)[..., None]; c = steel * (1 - ink[..., None]) + np.array([.045, .048, .055]) * ink[..., None]; c = c * (1 - slot * .8)[..., None]; high = brush * .02 - ink * .5 + screw * .8 - slot * 1.2; gx, gy = np.gradient(high, axis=1), np.gradient(high, axis=0); q = np.stack([-gx, gy, np.ones_like(gx)], -1); q /= np.linalg.norm(q, axis=2, keepdims=True)
    work.mkdir(parents=True, exist_ok=True); save = lambda file, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(work / file); save(f'{name}-colour.png', c); save(f'{name}-normal.png', q * .5 + .5); save(f'{name}-orm.png', np.stack([1 - slot * .6 - grime * .1, .34 + grime * .25 + ink * .35 + brush * .05, 1 - ink - slot * .5], -1))
    ring = []
    for a, b, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)): ring += [(a, b, math.radians(start + k * 18)) for k in range(6)]
    V, F, U = [], [], []; k = len(ring)
    for inset, deep in ((0, 0), (0, t - .0008), (.0008, t)):
        for a, b, x in ring: q = (a * (w / 2 - r) + math.cos(x) * (r - inset), b * (h / 2 - r) + math.sin(x) * (r - inset)); V.append((q[0], -deep, q[1])); U.append((.5 + q[0] / w, .5 + q[1] / h))
    F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(2) for i in range(k)]; F.append([2 * k + i for i in range(k)])
    side = 1 if front else -1; V = [(x * side / BIG, (at[0] + side * (y * math.cos(lean) - z * math.sin(lean))) / BIG, (at[1] + y * math.sin(lean) + z * math.cos(lean)) / BIG) for x, y, z in V]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.uv_layers.new(name='UVMap'); me.uv_layers[0].data.foreach_set('uv', np.array([U[i] for f in F for i in f], np.float32).ravel()); me.validate(); me.update()
    if (me.polygons[-1].normal.y > 0) == front: me.flip_normals()
    mat = bpy.data.materials.new(name); mat.use_nodes = True; tree = mat.node_tree; b = tree.nodes['Principled BSDF']
    def tex(file, space): i = tree.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(work / file)); i.image.colorspace_settings.name = space; return i.outputs[0]
    sep, bump = tree.nodes.new('ShaderNodeSeparateColor'), tree.nodes.new('ShaderNodeNormalMap'); tree.links.new(tex(f'{name}-colour.png', 'sRGB'), b.inputs['Base Color']); tree.links.new(tex(f'{name}-orm.png', 'Non-Color'), sep.inputs[0]); tree.links.new(sep.outputs[1], b.inputs['Roughness']); tree.links.new(sep.outputs[2], b.inputs['Metallic']); tree.links.new(tex(f'{name}-normal.png', 'Non-Color'), bump.inputs[1]); tree.links.new(bump.outputs[0], b.inputs['Normal'])
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); o.vertex_groups.new(name='body').add(list(range(len(V))), 1.0, 'REPLACE'); return o


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = bring('a-wheelbot')[0]; o.data.transform(o.matrix_world); o.matrix_world.identity(); o.name = 'bot'
    v, f, same, whole = pieces(o); names, bones, weight = [], {}, {}
    def bone(name, at, up=None): bones[name] = (Vector(at), up); return name
    bone('wheel', (0, -.03, .335)); bone('fork', (0, -.03, .335)); bone('spring', (0, -.05, .56), 'fork'); bone('body', (0, 0, .90)); bone('iris', (0, -.2, 1.28), 'body'); bone('mast', (.075, 0, 1.86), 'body')
    of = np.empty(len(v), object); part = {}
    for k in np.unique(whole):
        m = whole == k; lo, hi, n = v[m].min(0), v[m].max(0), int(m.sum()); c = (lo + hi) / 2; side = 'L' if c[0] > 0 else 'R'
        if n == 3716: part[side] = np.flatnonzero(m); continue
        if abs(c[0]) > .55: name = ('claw', side, k, n, c)
        elif n in (1831, 680): name = 'wheel'
        elif n in (1409, 378): name = 'spring'
        elif hi[2] < .80 and lo[2] < .6: name = 'fork'
        elif n == 540: name = 'iris'
        elif lo[2] > 1.84: name = 'mast'
        else: name = 'body'
        if isinstance(name, str): of[m] = name
        else: part.setdefault('claw' + side, []).append((n, c, np.flatnonzero(m)))
    groups = {}
    def give(name, who, how): groups.setdefault(name, []).append((who, how))
    for name in ('wheel', 'fork', 'spring', 'body', 'iris', 'mast'): who = np.flatnonzero(of == name); give(name, who, np.ones(len(who)))
    for side, s in (('L', 1), ('R', -1)):
        who = part[side]; far = along(v, f, same, who, np.array([s * .22, .02, 1.42])); long = np.percentile(far, 99); u = np.clip(far / long, 0, 1) * LINKS; mid = [v[who][np.abs(u - i) < .35].mean(0) for i in range(LINKS + 1)]
        up = 'body'
        for i in range(LINKS): up = bone(f'arm{side}{i}', mid[i], up)
        for i in range(LINKS): give(f'arm{side}{i}', who, np.clip(1 - np.abs(u - .5 - i), 0, 1) if 0 < i < LINKS - 1 else np.clip(1.5 - u, 0, 1) if i == 0 else np.clip(u - LINKS + 1.5, 0, 1))
        hand = bone(f'hand{side}', mid[-1], up); fingers = [p for p in part['claw' + side] if p[0] == 310]; rest = [p for p in part['claw' + side] if p[0] != 310]; palm = next(p for p in rest if p[0] == 312)
        give(hand, palm[2], np.ones(len(palm[2])))
        for j, (_, c, who_) in enumerate(fingers):
            q = v[who_]; root = q[np.argsort(np.linalg.norm(q - palm[1], axis=1))[:40]].mean(0); b = bone(f'finger{side}{j}', root, hand); give(b, who_, np.ones(len(who_)))
        for n, c, who_ in rest:
            if n == 312: continue
            j = int(np.argmin([np.linalg.norm(c - q[1]) for q in fingers])); give(f'finger{side}{j}', who_, np.ones(len(who_)))
    data = bpy.data.armatures.new('Bot'); rig = link(bpy.data.objects.new('Bot', data)); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for name, (at, up) in bones.items():
        b = data.edit_bones.new(name); b.head = at; b.tail = at + Vector((0, 0, .05)); b.roll = 0
        if up: b.parent = data.edit_bones[up]
    bpy.ops.object.mode_set(mode='OBJECT')
    for name, all_ in groups.items():
        g = o.vertex_groups.new(name=name)
        for who, how in all_:
            for i, w in zip(who, how):
                if w > .004: g.add([int(i)], float(w), 'REPLACE')
    # The sticker goes, and the plate comes.
    sticker = o.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node.image; n = sticker.size[0]; a = np.empty(n * n * 4, np.float32); sticker.pixels.foreach_get(a); a = a.reshape(n, n, 4); a[572:646, 598:628, :3] = a[166:242, 76:135, :3] = np.array([.050, .050, .056]); sticker.pixels.foreach_set(a.ravel()); sticker.update(); sticker.pack()
    maps = OUT.parent / 'pip' / 'maps'; all_plates = [plate(maps, 'plate', 'BEEP', 'LAUNCH CREW', .0890, .0320, (-.1741, .6125), -math.atan2(.29, .96)), plate(maps, 'plate-back', '07', 'KEEP CLEAR OF WHEEL', .0840, .0400, (.1335, .700), math.atan2(.1, 1), False)]; bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in all_plates]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.parent = rig; rig.scale = (BIG,) * 3
    print({k: tuple(round(x, 3) for x in p) for k, (p, _) in bones.items()})
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')))
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_image_format='WEBP', export_image_quality=90, export_yup=True)
    print('written', OUT.stat().st_size // 1024, 'KB')


main()
