"""Pip's head. The shape and the pores are after the "Female Head Textured" by Dessen; her proportions, the colours of her skin and her
expressions come from Microsoft's Rocketbox. python3 studio/shots/head.py <microsoft-rocketbox> <out.blend>

The same 478 places were marked on both faces (studio/shots/marks.npz). They say how one becomes the other, so that a smile that was made for
one of them fits the other as well."""
import math
import re
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link  # noqa: E402

BOX, OUT = Path(sys.argv[1]), Path(sys.argv[2]); HERE = Path(__file__).resolve().parent
WHO = 'Female_Adult_11'
#: How much of old Pip there is in the shape of her face.
SHARE = .55
SHAPES = {'EyeSquintLeft': 'squintL', 'EyeSquintRight': 'squintR', 'EyeWideLeft': 'wideL', 'EyeWideRight': 'wideR', 'MouthSmileLeft': 'smileL', 'MouthSmileRight': 'smileR', 'BrowInnerUp': 'browUp', 'BrowOuterUpLeft': 'browL', 'BrowOuterUpRight': 'browR', 'JawOpen': 'jaw', 'CheekSquintLeft': 'cheekL', 'CheekSquintRight': 'cheekR'}


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)


def tree_of(v, faces): return BVHTree.FromPolygons([tuple(p) for p in v], faces)


def marked(tree, marks, view):
    """Where the marks are on the face itself: a straight look from the front."""
    out = np.full((len(marks), 3), np.nan)
    for i, (x, y, _) in enumerate(marks):
        at, n, _, _ = tree.ray_cast(Vector((view[0] + (x / 1024 - .5) * view[2], view[3], view[1] - (y / 1024 - .5) * view[2])), Vector((0, 1, 0)))
        if at and -n.y > .25: out[i] = at
    return out


class Warp:
    """Takes places to other places, smoothly, so that the marks end up where they should."""

    def __init__(self, a, b, soft=4e-5):
        self.a, self.mid = a, a.mean(0); self.r = np.abs(a - self.mid).max(); n = len(a); d = np.linalg.norm(a[:, None] - a[None], axis=2) / self.r; P = np.hstack([np.ones((n, 1)), (a - self.mid) / self.r])
        self.w = np.linalg.solve(np.block([[d - np.eye(n) * soft * n, P], [P.T, np.zeros((4, 4))]]), np.vstack([b - a, np.zeros((4, 3))]))

    def __call__(self, v):
        out = np.empty_like(v)
        for i in range(0, len(v), 4000):
            q = v[i:i + 4000]; d = np.linalg.norm(q[:, None] - self.a[None], axis=2) / self.r
            # Far away from every mark it stops mattering, or the back of her head would go off somewhere.
            fade = np.exp(-(np.maximum(d.min(1) - .35, 0) / .55) ** 2)[:, None]; out[i:i + 4000] = q + (np.hstack([d, np.ones((len(q), 1)), (q - self.mid) / self.r]) @ self.w) * fade
        return out


def similar(a, b):
    """Turns, scales and moves one set of places on to another."""
    ma, mb = a.mean(0), b.mean(0); u, s, vt = np.linalg.svd((b - mb).T @ (a - ma)); d = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]); R = u @ d @ vt; k = np.trace(np.diag(s) @ d) / ((a - ma) ** 2).sum()
    return lambda v: (v - ma) @ R.T * k + mb


def near(tree, faces, values, v, kind=None, kinds=None):
    """What another surface has at the place nearest to each point."""
    out = np.empty((len(v), *values.shape[1:])); far = np.empty(len(v))
    for i, p in enumerate(v):
        at, _, f, d = tree.find_nearest(Vector(p))
        if kind is not None and kind[i]:  # A lower lip learns from a lower lip.
            for at_, _, f_, d_ in sorted(tree.find_nearest_range(Vector(p), .03), key=lambda q: q[3]):
                if (kinds[list(faces[f_])] == kind[i]).all(): at, f, d = at_, f_, d_; break
        q = tree_points[id(tree)][list(faces[f])]; w = 1 / (np.linalg.norm(q - np.array(at), axis=1) + 1e-5); w /= w.sum(); out[i] = np.tensordot(w, values[list(faces[f])], 1); far[i] = d
    return out, far


tree_points = {}


def evened(v, edges, times, keep=.5):
    n = np.bincount(edges.ravel(), minlength=len(v))[:, None]
    for _ in range(times):
        t = np.zeros_like(v); np.add.at(t, edges[:, 0], v[edges[:, 1]]); np.add.at(t, edges[:, 1], v[edges[:, 0]]); v = keep * v + (1 - keep) * t / np.maximum(n, 1)
    return v


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); marks = np.load(HERE / 'marks.npz')
    # Old Pip, with her expressions.
    bpy.ops.import_scene.fbx(filepath=str(BOX / 'Assets/Avatars/Adults' / WHO / 'Export' / f'{WHO}_facial.fbx')); her = next(o for o in bpy.data.objects if o.type == 'MESH')
    old = points(her); names = [m.name.lower() for m in her.data.materials]; faces = [tuple(p.vertices) for p in her.data.polygons if 'opac' not in names[p.material_index]]; W = np.array(her.matrix_world.to_3x3())
    blocks = her.data.shape_keys.key_blocks; base = np.array([q.co[:] for q in blocks['Basis'].data]); given = {name: (np.array([q.co[:] for q in k.data]) - base) @ W.T for k in blocks for end, name in SHAPES.items() if k.name.endswith(end)}
    skin = tree_of(old, faces); tree_points[id(skin)] = old; before = set(bpy.data.objects)
    uv_old = np.zeros((len(old), 2)); layer = her.data.uv_layers[0].data
    for p in her.data.polygons:
        if 'head' in names[p.material_index]:
            for l, v in zip(p.loop_indices, p.vertices): uv_old[v] = layer[l].uv[:]
    # The new one.
    parts = {re.sub(r'(Mesh1?|Material_0)|_', ' ', o.name).split()[0] + ('' if 'Mesh' in o.name and 'Drip' not in o.name else ''): o for o in bring('a-headd')}; print(list(parts))
    head = parts['Head']; where = {k: points(o) for k, o in parts.items()}; new_faces = [tuple(p.vertices) for p in head.data.polygons]
    a, b = marked(tree_of(where['Head'], new_faces), marks['new'], marks['new_view']), marked(skin, marks['old'], marks['old_view']); ok = ~np.isnan(a).any(1) & ~np.isnan(b).any(1); every = a.copy(); ok[468:] = False  # Not the irises: there is no skin there.
    a, b = a[ok], b[ok]; near_by = similar(a, b)(a)
    # What lies much deeper on one of them than on the other fell through an eye, a nostril or the mouth.
    odd = np.array([np.linalg.norm((d := b - near_by)[i] - np.median(d[np.argsort(np.linalg.norm(b - b[i], axis=1))[:9]], axis=0)) for i in range(len(a))]); good = odd < .0035
    # And of those that are nearly in the same place, one will do.
    order = []
    for i in np.flatnonzero(good):
        if all(np.linalg.norm(b[i] - b[j]) > .0035 for j in order): order.append(i)
    a, b = a[order], b[order]; print('marks', ok.sum(), good.sum(), len(order))
    fit = similar(a, b); where = {k: fit(v) for k, v in where.items()}; a = fit(a); print('apart', np.linalg.norm(a - b, axis=1).mean() * 1000, 'mm')
    own = Warp(a, a + (b - a) * SHARE); every[~np.isnan(every).any(1)] = own(fit(every[~np.isnan(every).any(1)])); v = own(where['Head']); there = Warp(a + (b - a) * SHARE, b)(v)  # Where every point of her would be on old Pip.
    eyes = {}
    for s in ('Left', 'Right'):
        c = where[f'{s}Sclera']; mid = (c.max(0) + c.min(0)) / 2; r = np.ptp(c, axis=0).max() / 2; to = own(mid[None])[0]; eyes[s] = (mid, to, r); print(s, 'eye', to.round(4), 'radius', round(r * 1000, 2), 'mm')
    # A finer mesh, because every facet would show against the light.
    head.data.transform(head.matrix_world); head.matrix_world = Matrix.Identity(4); head.parent = None; head.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); print('verts', len(v))
    edges = np.array([tuple(e.vertices) for e in head.data.edges])
    # The same point may be there several times, once for each side of a seam.
    _, first, same = np.unique(np.round(where['Head'], 7), axis=0, return_index=True, return_inverse=True); same = same.ravel(); joined = same[edges]; joined = joined[joined[:, 0] != joined[:, 1]]; k = len(first)
    # The two lips touch, but they do not move together.
    old_edges = np.array(sorted({(min(p, q), max(p, q)) for f in faces for p, q in zip(f, f[1:] + f[:1])})); _, o1, os = np.unique(np.round(old, 6), axis=0, return_index=True, return_inverse=True); os = os.ravel()
    mark = lambda i: marked(skin, marks['old'][i:i + 1], marks['old_view'])[0]; chin, nose, mouth = mark(199), mark(164), (mark(0) + mark(17)) / 2 + np.array([0, .012, 0]); size = np.array([.038, .034, .026])
    kinds = halves(old[o1], os[old_edges], chin, nose, mouth, size)[os]; back = Warp(b, a + (b - a) * SHARE); q = back(np.array([chin, nose, mouth])); kind = halves(v[first], joined, q[0], q[1], q[2], size); print('lips', (kind == 1).sum(), (kind == 2).sum(), 'old', (kinds == 1).sum(), (kinds == 2).sum())
    lips = joined[(kind[joined[:, 0]] == kind[joined[:, 1]]) | (kind[joined] == 0).any(1)]
    all_shapes = {}
    for name, d in given.items():
        got, far = near(skin, faces, d, there[first], kind, kinds); got *= np.exp(-(np.maximum(far - .004, 0) / .012) ** 2)[:, None]; all_shapes[name] = evened(got, lips, 6)[same]; print(name, 'most', round(np.linalg.norm(all_shapes[name], axis=1).max() * 1000, 1), 'mm')
    np.savez(OUT.with_suffix('.npz'), marks=every, eyes=np.array([eyes['Left'][1], eyes['Right'][1]]), v=v, there=there, same=same, edges=edges)
    olduv, far = near(skin, faces, uv_old, there); layer = head.data.uv_layers.new(name='old'); loops = np.array([l.vertex_index for l in head.data.loops]); layer.data.foreach_set('uv', olduv[loops].astype(np.float32).ravel())
    head.shape_key_add(name='Basis'); rings = openings(v, same, new_faces)
    for name, d in all_shapes.items(): head.shape_key_add(name=name).data.foreach_set('co', (v + d).astype(np.float32).ravel())
    for s, side in (('Left', 'L'), ('Right', 'R')):
        head.shape_key_add(name=f'blink{side}').data.foreach_set('co', (v + shut(v, eyes[s][1] + np.array([0, .0004, 0]), .0202, rings[side], tree_of(v, new_faces))).astype(np.float32).ravel())
        mid, to, r = eyes[s]
        for what in ('Sclera', 'Eyeball', 'DripMesh'):
            o = parts.get(f'{s}{what}') or parts.get(f'{s}Drip'); key = next(k for k, q in parts.items() if q is o); o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
            o.data.vertices.foreach_set('co', ((own(where[key]) if what == 'DripMesh' else where[key] - mid + to)).astype(np.float32).ravel()); o.name = f'{what}{side}'
    for key in ('Gums', 'Teeth'):
        o = parts[key]; o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None; o.data.vertices.foreach_set('co', own(where[key]).astype(np.float32).ravel()); o.name = key
    # The lower teeth, the gums under them and the tongue go down with the jaw.
    moves = all_shapes['jaw'][np.argmin(np.linalg.norm(v - back(mark(152)[None])[0], axis=1))]; hinge = np.array([0, .035, 1.585]); chin_at = back(mark(152)[None])[0]; turn = np.arctan2(np.linalg.norm(moves[1:]), np.linalg.norm((chin_at - hinge)[1:]))
    for key in ('Gums', 'Teeth'):
        o = parts[key]; q = np.array([p.co[:] for p in o.data.vertices]); split = own(where['Teeth'])[:, 2]; line = (split.max() + split.min()) / 2 - .0005; low = np.clip((line - q[:, 2]) / .002 + .5, 0, 1)[:, None]; d = q - hinge
        down = np.stack([d[:, 0], d[:, 1] * np.cos(turn) - d[:, 2] * np.sin(turn), d[:, 1] * np.sin(turn) + d[:, 2] * np.cos(turn)], 1) + hinge; o.shape_key_add(name='Basis'); o.shape_key_add(name='jaw').data.foreach_set('co', (q + (down - q) * low).astype(np.float32).ravel())
    print('jaw turns', round(math.degrees(turn), 1))
    done = dict(np.load(OUT.with_suffix('.npz'))); np.savez(OUT.with_suffix('.npz'), **done, **{f'lid{s}{k}': q for s, pair in zip('LR', LIDS) for k, q in zip(('Up', 'Low'), pair)})
    head.name = 'head'
    for o in list(bpy.data.objects):
        if o in before: bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('written')


def openings(v, same, faces):
    """The edges of the holes that her eyes look out of: two rings of points."""
    count = {}
    for f in faces:
        q = [same[i] for i in f]
        for a, b in zip(q, q[1:] + q[:1]): k = (min(a, b), max(a, b)); count[k] = count.get(k, 0) + 1
    free = {}
    for (a, b), n in count.items():
        if n == 1: free.setdefault(a, []).append(b); free.setdefault(b, []).append(a)
    first = {}; [first.setdefault(q, i) for i, q in enumerate(same)]; rings, seen = [], set()
    for a in free:
        if a in seen: continue
        ring, todo = [], [a]; seen.add(a)
        while todo:
            q = todo.pop(); ring.append(first[q])
            for b in free[q]:
                if b not in seen: seen.add(b); todo.append(b)
        rings.append(np.array(ring))
    return {('L' if v[q][:, 0].mean() > 0 else 'R'): q for q in rings if len(q) < 60}


#: The edges of her lids as one sees them: the upper and the lower one, for both eyes.
LIDS = []


def shut(v, c, r, ring, skin):
    """Her eyelids slide over the eye, as lids do, until they meet a little above the lower one."""
    q = v - c; far = np.linalg.norm(q, axis=1); across, up = np.arctan2(q[:, 0], -q[:, 1]), np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1]))
    # How far the eye can be seen, for every direction: look at it from outside, and see whether there is skin in the way.
    def seen(a, e): d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); hit = skin.ray_cast(Vector(c) + d * r * 1.9, -d, r * .92); return hit[0] is None
    a_, tops, lows = [], [], []; edge = across[ring]; lo, hi = edge.argmin(), edge.argmax(); corner = ([edge[lo], edge[hi]], [up[ring][lo], up[ring][hi]])
    for a in np.linspace(edge.min(), edge.max(), 73):
        # From the middle of the opening up and down, as far as it goes.
        e0 = np.interp(a, *corner); go = lambda way: next((k for k in range(60) if not seen(a, e0 + way * k * .01)), 60) * .01
        t, l = go(1), go(-1)
        if 0 < t < .45 and 0 < l < .45: a_.append(a); tops.append(e0 + t); lows.append(e0 - l)
    a_, tops, lows = np.array(a_), np.array(tops), np.array(lows); print('eye seen from', a_[0].round(2), 'to', a_[-1].round(2), 'most', (tops - lows).max().round(2))
    top, low = np.interp(across, a_, tops), np.interp(across, a_, lows); inside = np.clip(np.minimum(across - a_[0], a_[-1] - across) / .08 + 1, 0, 1); front = (q[:, 1] < 0) & (far < r * 2.1)
    # The upper lid comes down a little further than the lower one comes up, so that nothing is left open between them.
    gap = np.maximum(top - low, 0) * .97 * inside; rise = np.maximum(top - low, 0) * .13 * inside; upper = up > (top + low) / 2
    over, under = np.clip((up - top) / .36, 0, 1), np.clip((low - up) / .25, 0, 1); skin_only = np.clip((1.75 - far / r) / .35, 0, 1) * front
    share = np.where(upper, -gap * (1 - over * over * (3 - 2 * over)), rise * (1 - under) ** 2) * skin_only
    # Open, a lid stands off the eye a little. When it closes it comes to lie on it, or one could look under it from below.
    off = lambda a, e: next((float(np.linalg.norm(np.array(h[0]) - c)) for q_ in (.03, .06, .10) if (h := skin.ray_cast(Vector(c) + (d := Vector((math.sin(a) * math.cos(e + q_ * way), -math.cos(a) * math.cos(e + q_ * way), math.sin(e + q_ * way)))) * r * 1.9, -d, r * .8))[0]), r * 1.05)
    way = 1; high = np.interp(across, a_, [off(a, e) for a, e in zip(a_, tops)]); way = -1; deep = np.interp(across, a_, [off(a, e) for a, e in zip(a_, lows)]); w = np.clip(np.abs(share) / np.maximum(np.where(upper, gap, rise), 1e-4), 0, 1) * (np.maximum(gap, 0) > .03); near_ = np.where(upper, np.maximum(high - r * 1.045, 0), np.maximum(deep - r * 1.035, 0)) * w; print('lids stand off', round((high.mean() / r - 1) * 20, 1), 'mm')
    # A lid has some thickness, and the eye bulges in the middle.
    e = up + share; flat = np.hypot(q[:, 0], q[:, 1]) + 1e-9; least = r * np.interp(np.hypot(across, e), [0, .25, .5], [1.08, 1.06, 1.03]); far2 = far - near_; floor = least - np.where(far > np.where(upper, high, deep) - .0006, 0, .00045); push = np.clip(np.abs(share) / .05, 0, 1); long = np.where(far2 < floor, far2 + (floor - far2) * push, far2)
    out = np.stack([q[:, 0] / flat * np.cos(e) * long, q[:, 1] / flat * np.cos(e) * long, np.sin(e) * long], 1) + c - v
    at = lambda e: c + np.stack([np.sin(a_) * np.cos(e), -np.cos(a_) * np.cos(e), np.sin(e)], 1) * r * 1.03
    LIDS.append((at(tops), at(lows))); return out * (np.abs(share) > 1e-4)[:, None]

def halves(v, edges, chin, nose, mouth, wide):
    """Which points near the mouth belong to the lower lip: those that are nearer to the chin than to the nose, along the skin."""
    import heapq
    near = {}
    for a, b in edges: d = float(np.linalg.norm(v[a] - v[b])); near.setdefault(int(a), []).append((int(b), d)); near.setdefault(int(b), []).append((int(a), d))
    def walk(start):
        d = np.full(len(v), 9.0); d[start] = 0; todo = [(0.0, start)]
        while todo:
            q, a = heapq.heappop(todo)
            if q > d[a] or q > .16: continue
            for b, e in near.get(a, []):
                if q + e < d[b]: d[b] = q + e; heapq.heappush(todo, (q + e, b))
        return d
    at = lambda p: int(np.argmin(np.linalg.norm(v - p, axis=1))); here = np.linalg.norm((v - mouth) / wide, axis=1) < 1
    return np.where(here, np.where(walk(at(chin)) < walk(at(nose)), 1, 2), 0)


main()
