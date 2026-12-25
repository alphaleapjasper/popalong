"""The robot on one wheel, after the Wheeled Robot by milinam2002: python3 studio/shots/bot.py <out.glb>
It is made of loose pieces, so every one of them can have the bone that a real one would turn on."""
import heapq
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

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
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.parent = rig; rig.scale = (BIG,) * 3
    print({k: tuple(round(x, 3) for x in p) for k, (p, _) in bones.items()})
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend')))
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=False, export_image_format='WEBP', export_image_quality=90, export_yup=True)
    print('written', OUT.stat().st_size // 1024, 'KB')


main()
