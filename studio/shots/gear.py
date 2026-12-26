"""The gloves and the helmet of Apollo 11, after the models by andriano82. Used by pip.py.

The glove is a left one. In its own measure its fingers point up (+z), its thumb is at -x and its palm looks to -y."""
import io
import math

import bpy
import bmesh  # isort: skip
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

from kit import bring, inside, link, mesh_of

#: Where the joints of a hand are inside the glove: the thumb, and then every finger from the index to the little one. The last place is the tip.
JOINTS = [
    [(-.150, .000, .150), (-.175, -.100, .310), (-.160, -.165, .425), (-.136, -.240, .555)],
    [(-.145, .045, .420), (-.115, -.015, .580), (-.075, -.095, .660), (-.035, -.200, .705)],
    [(.025, .055, .410), (.050, -.005, .560), (.075, -.090, .630), (.095, -.215, .660)],
    [(.155, .045, .365), (.175, -.030, .495), (.185, -.100, .558), (.193, -.205, .585)],
    [(.265, .020, .300), (.280, -.050, .408), (.283, -.105, .462), (.284, -.205, .487)],
]
WRIST = np.array([.035, .000, -.020]); SIZE = .200
#: Where the pictures of every part go on the one that they share: x, y and size, out of 2048, and which pictures of the model they are.
CELLS = {
    'R_G_LP': (0, 0, 1024, 'a-glove11', (9, 10, 11)), 'R_D_LP': (1024, 0, 1024, 'a-glove11', (3, 4, 5)), 'Helmet_01_LP': (0, 1024, 1024, 'a-helmet11', (6, 7, 8)),
    'R_P_LP': (1024, 1024, 512, 'a-glove11', (15, 16, 17)), 'R_L_LP': (1536, 1024, 512, 'a-glove11', (12, 13, 14)), 'R_D_L_LP': (1024, 1536, 512, 'a-glove11', (0, 1, 2)), 'Helmet_02_LP': (1536, 1536, 448, 'a-helmet11', (0, 1, 2)), 'Savovi': (1984, 1984, 64, None, None),
}
#: How many of its faces each part keeps.
KEPT = {'R_G_LP': 1.0, 'R_D_LP': .55, 'R_D_L_LP': .42, 'R_L_LP': 1.0, 'R_P_LP': .32, 'Savovi': .16, 'Helmet_01_LP': .62, 'Helmet_02_LP': .7, 'Glass_Helmet': .5}


def sheets(work):
    """One picture for all the colours, one for the slopes, and one for how rough everything is."""
    colour, normal, orm = (Image.new('RGB', (2048, 2048), c) for c in ((150, 142, 126), (128, 128, 255), (255, 190, 0)))
    for name, (x, y, size, model, which) in CELLS.items():
        if not model: continue
        c, r, n = (Image.open(io.BytesIO(inside(model)[i])).convert('RGB').resize((size, size), Image.LANCZOS) for i in which); a = np.asarray(c).astype(np.float32) / 255; q = np.asarray(r).astype(np.float32) / 255
        if name == 'R_P_LP':  # Silicone, as blue as it was.
            g = a.mean(2, keepdims=True); a = np.clip(g / max(g.mean(), .01), .75, 1.2) * np.array([.215, .365, .60]); q[:, :, 1] = np.clip(q[:, :, 1] * .9 + .08, .36, .6); q[:, :, 2] = 0
        elif name in ('R_G_LP', 'R_L_LP'):  # Woven out of fine steel, so it is grey and has a dull shine.
            a = np.clip(a * 1.12, 0, 1); q[:, :, 2] = np.clip(q[:, :, 2], 0, .35); q[:, :, 1] = np.clip(q[:, :, 1], .42, 1)
        elif name in ('R_D_LP', 'R_D_L_LP', 'Helmet_01_LP'):
            g = a.mean(2, keepdims=True); a = g + (a - g) * .6; q[:, :, 2] = 0; q[:, :, 1] = np.clip(q[:, :, 1], .62, 1)
        colour.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (x, y)); normal.paste(n, (x, y)); orm.paste(Image.fromarray((np.clip(np.stack([np.ones_like(q[:, :, 0]) if q[:, :, 0].mean() < .02 or name.startswith('R_P') else q[:, :, 0], q[:, :, 1], q[:, :, 2]], -1), 0, 1) * 255).astype(np.uint8)), (x, y))
    colour.save(work / 'gear-colour.png'); normal.save(work / 'gear-normal.png'); orm.resize((1024, 1024), Image.LANCZOS).save(work / 'gear-orm.png')


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def part(o, material):
    """Makes a part lighter and gives it its place on the shared picture."""
    name = o.material_slots[0].material.name; o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if KEPT[name] < 1:
        m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.remove_doubles(m, verts=m.verts, dist=1e-5); m.to_mesh(o.data); m.free(); q = o.modifiers.new('fewer', 'DECIMATE'); q.ratio = KEPT[name]; q.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier=q.name)
    while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
    if name in CELLS:
        x, y, size, *_ = CELLS[name]; layer = o.data.uv_layers[0].data; uv = np.empty(len(layer) * 2, np.float32); layer.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        if name == 'Savovi': uv[:] = .5
        uv = np.stack([(x + uv[:, 0] * size) / 2048, 1 - (y + (1 - uv[:, 1]) * size) / 2048], 1); layer.foreach_set('uv', uv.astype(np.float32).ravel())
    o.data.uv_layers[0].name = 'UVMap'; o.data.materials.clear(); o.data.materials.append(material); o.data.shade_smooth(); return name


def along(p, line):
    """How far every point is from a chain of joints, and how far along it, in joints."""
    best, where = np.full(len(p), 9.0), np.zeros(len(p)); n = len(line) - 1
    for i in range(n):
        a, b = np.array(line[i]), np.array(line[i + 1]); t = (p - a) @ (b - a) / ((b - a) @ (b - a)); t = t if i == 0 else np.maximum(t, 0); t = t if i == n - 1 else np.minimum(t, 1); d = np.linalg.norm(p - (a + np.clip(t, 0 if i else -9, 1)[:, None] * (b - a)), axis=1); m = d < best; best[m], where[m] = d[m], i + t[m]
    return best, where


def together(o, d):
    """Which finger every place belongs to. The thumb lies against the index finger, so how near it is does not tell: the way along the cloth does."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    v = points(o); first, same = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)[1:]; same = same.ravel(); p, q = v[first], d[:, first]; n = len(p); e = same[np.array([tuple(k.vertices) for k in o.data.edges])]; e = e[e[:, 0] != e[:, 1]]
    way = coo_matrix((np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1) + 1e-6, e.T), shape=(n, n)).tocsr(); mine = q.argmin(0); two = np.sort(q, axis=0); sure = two[1] - two[0] > .55; far = np.full((5, n), np.inf)
    for i in range(5):
        k = np.flatnonzero(sure & (mine == i))
        if len(k): far[i] = dijkstra(way, directed=False, indices=k, min_only=True)
    got = np.isfinite(far.min(0)); new = np.where(got, far.argmin(0), mine); print('cloth given back', int((new != mine).sum()), 'of', n); return new[same]


def near_joints(v):
    # Seen as shares of how thick each finger is there. They grow thinner towards their tips, the thumb most of all.
    d, t = (np.array(q) for q in zip(*(along(v, j) for j in JOINTS))); thick = np.stack([np.interp(t[0], [1.0, 1.6, 2.2], [.115, .084, .074]), *(np.interp(t[i], [.5, 1.4, 2.2], [root, .062, .052]) for i, root in ((1, .085), (2, .085), (3, .080), (4, .075)))]); return d / thick, t


def weights(o, index):
    """Which bone every point of the glove follows. Cloth bends over a few centimetres, not in one line."""
    v = points(o); w = np.zeros((len(v), len(index)), np.float32); smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1)); d, t = near_joints(v)
    which = together(o, d); finger = np.zeros(len(v))
    for i in range(5):
        # How much of it is a finger, and no longer the palm.
        # Between two fingers the cloth belongs to the hand, or it would be torn when they part.
        other = np.delete(d, i, 0).min(0); alone = np.clip((other - d[i]) * 2.2 + .15, 0, 1) if i else np.clip((other - d[i]) * 1.6 + .25, 0, 1); deep = smooth((t[i] - (1.0 if i == 1 else .55)) / .4)
        share = smooth((t[i] - (.02 if i else -.20)) / (.55 if i else .85)) * np.maximum(alone, deep) * (which == i); finger += share; one, two = smooth((t[i] - 1) / .36 + .5), smooth((t[i] - 2) / .44 + .5)
        w[:, index[f'L Finger{i}']] += share * (1 - one); w[:, index[f'L Finger{i}1']] += share * one * (1 - two); w[:, index[f'L Finger{i}2']] += share * two
    arm = smooth((-.02 - v[:, 2]) / .16) * .85; w[:, index['L Hand']] += (1 - finger) * (1 - arm); w[:, index['L Forearm']] += (1 - finger) * arm; return w


def evened(o, w, times):
    v = points(o); same = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel(); k = same.max() + 1; e = same[np.array([tuple(q.vertices) for q in o.data.edges])]; e = e[e[:, 0] != e[:, 1]]; s = np.zeros((k, w.shape[1]), np.float32); np.add.at(s, same, w); s /= np.bincount(same)[:, None]
    for _ in range(times): t, c = s.copy(), np.ones(k); np.add.at(t, e[:, 0], s[e[:, 1]]); np.add.at(t, e[:, 1], s[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1); s = t / c[:, None]
    w = s[same]; low = np.sort(w, axis=1)[:, -4][:, None]; w = np.where(w >= low, w, 0); return w / w.sum(1, keepdims=True)


def gloves(at, way, thumb, names, material):
    """A pair of gloves on hands at a place, whose fingers point one way and whose thumbs point another. Tells where the joints have gone."""
    z = np.array(way, float); z /= np.linalg.norm(z); x = -np.array(thumb, float); x -= z * (x @ z); x /= np.linalg.norm(x); y = np.cross(z, x); turn = np.stack([x, y, z], 1); place = lambda v: (np.asarray(v, float) - WRIST) * SIZE @ turn.T + np.array(at)
    index = {n: i for i, n in enumerate(names)}; out = {'L': [], 'R': []}; order = [index[('R' if n[0] == 'L' else 'L') + n[1:]] if n[:2] in ('L ', 'R ') else i for i, n in enumerate(names)]
    for o in bring('a-glove11'):
        name = part(o, material); v = points(o); w = evened(o, weights(o, index), 0 if name == 'Savovi' else 4); o.data.vertices.foreach_set('co', place(v).astype(np.float32).ravel()); o.data.update(); r = link(o.copy()); r.data = o.data.copy(); q = place(v) * (-1, 1, 1); r.data.vertices.foreach_set('co', q.astype(np.float32).ravel()); r.data.flip_normals(); out['L'].append((o, w)); out['R'].append((r, w[:, order]))
    joints = {}
    for i, j in enumerate(JOINTS):
        for k in range(3): p = place(j[k]); joints[f'L Finger{i}{k or ""}'] = Vector(p); joints[f'R Finger{i}{k or ""}'] = Vector(p * (-1, 1, 1))
    ends = {f'L Finger{i}2': Vector(place(j[3])) for i, j in enumerate(JOINTS)}; ends |= {'R' + n[1:]: Vector((-p.x, p.y, p.z)) for n, p in ends.items()}; return out, joints, ends


def helmet(middle, size, cloth, glass, ring):
    """The helmet with its gold visor, and a dark lining, because one looks into it when it is lifted. Its skirt hangs over the ring."""
    at, (wide, deep) = ring
    out = []
    for o in bring('a-helmet11'):
        name = part(o, cloth) if o.material_slots[0].material.name != 'Glass_Helmet' else part(o, glass); v = points(o)
        if name == 'Glass_Helmet': c = (v.max(0) + v.min(0)) / 2; v = c + (v - c) * .988
        v = v * size + np.array(middle)
        if name == 'Helmet_01_LP':
            # At the back it was cut too short for this ring, so there it grows longer, a little more the lower it is.
            q = v[:, :2] - at[:2]; a = np.arctan2(q[:, 1] / deep, q[:, 0] / wide); z = v[:, 2] - at[2] - .010 * np.sin(a); n = 48; k = ((a / (2 * math.pi) % 1) * n).astype(int) % n; hem = np.full(n, .10); np.minimum.at(hem, k, z); hem = np.max([np.roll(hem, j) for j in (-1, 0, 1)], axis=0); hem = np.mean([np.roll(hem, j) for j in range(-2, 3)], axis=0)
            here = np.interp(a / (2 * math.pi) % 1, (np.arange(-1, n + 1) + .5) / n, np.concatenate([hem[-1:], hem, hem[:1]])); share = np.clip((.105 - z) / (.105 - here), 0, 1.05) ** 1.5; v[:, 2] -= np.maximum(here + .026, 0) * share * (np.linalg.norm(q, axis=1) > .07); print('hem', hem.min().round(3), hem.max().round(3))
            # Everything moves outwards as far as the innermost layer has to, all the way round.
            q = v[:, :2] - at[:2]; a = np.arctan2(q[:, 1] / deep, q[:, 0] / wide); edge = np.hypot(wide * np.cos(a), deep * np.sin(a)); r = np.linalg.norm(q, axis=1) - edge; z = v[:, 2] - at[2] - .010 * np.sin(a); n = 60; k = ((a / (2 * math.pi) % 1) * n).astype(int) % n; low = np.full(n, .02); m = (z > -.024) & (z < .018); np.minimum.at(low, k[m], r[m])
            push = np.clip(np.where(np.abs((np.arange(n) + .5) / n - .75) < .09, .0185, .0150) - low, 0, .026); push = np.max([np.roll(push, j) for j in (-1, 0, 1)], axis=0); push = np.mean([np.roll(push, j) for j in range(-2, 3)], axis=0); band = np.clip((.056 - z) / .036, 0, 1); band = band * band * (3 - 2 * band); far = np.interp(a / (2 * math.pi) % 1, (np.arange(-1, n + 1) + .5) / n, np.concatenate([push[-1:], push, push[:1]])) * band; v[:, :2] = at[:2] + q * ((edge + r + far) / (edge + r))[:, None]; print('skirt moved out', far.max().round(4))
        o.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); o.data.update(); out.append(o)
    # Inside there is a padded dome, open at the bottom. One looks into it when the helmet is lifted.
    m = bmesh.new(); rows = [[m.verts.new(np.array(middle) + np.array([.66 * math.sin(a) * math.cos(q), .02 + .64 * math.sin(a) * math.sin(q), .10 + .80 * math.cos(a)]) * size) for q in np.linspace(0, 2 * math.pi, 36, endpoint=False)] for a in np.linspace(.04, 2.25, 16)]
    # It never comes through the cloth, which hangs closer to it at the back.
    cloth_ = next(o for o in out if len(o.data.vertices) == max(len(q.data.vertices) for q in out)); tree = BVHTree.FromPolygons([tuple(p) for p in points(cloth_)], [tuple(p.vertices) for p in cloth_.data.polygons]); heart = Vector(np.array(middle) + np.array([0, .02, .10]) * size)
    for p in (p for row in rows for p in row):
        way = p.co - heart; far = tree.ray_cast(heart, way)[3]
        if far: p.co = heart + way.normalized() * min(way.length, far - .009)
    for a, b in zip(rows, rows[1:]):
        for i in range(36): m.faces.new((a[i], a[(i + 1) % 36], b[(i + 1) % 36], b[i]))
    m.faces.new(rows[0]); bmesh.ops.recalc_face_normals(m, faces=m.faces); bmesh.ops.reverse_faces(m, faces=m.faces); dark = bpy.data.materials.new('lining'); dark.use_nodes = True; k = dark.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.055, .055, .06, 1); k['Roughness'].default_value = .9
    dome = mesh_of('dome', m, dark); dome.data.shade_smooth(); dome.data.uv_layers.new(name='UVMap'); return [*out, dome]
