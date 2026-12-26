"""The scooter that the bear rides, after the model by Pavlo_Holubov: python3 studio/shots/scooter.py <out.glb>
In metres, on its wheels, nose towards -y. Its wheels roll, everything in front turns with the handlebar, and its stand folds up. Without the names
of any maker on it."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import bring, link, start  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / "scooter"
#: Metres for one of its own units, and how high its wheels stand in them.
K, FLOOR = .48, .04
#: Where the handlebar turns, and how far that axis leans back.
HEAD, RAKE = (.84, 0, 1.285), 27
NAMES = ((60, 442, 79, 491), (616, 892, 663, 916), (111, 652, 151, 668), (81, 627, 101, 649))


def pieces(o):
    """Which loose part every vertex belongs to."""
    n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); q = np.unique(np.round(v, 3), axis=0, return_inverse=True)[1].ravel(); e = np.empty(len(o.data.edges) * 2, np.int64); o.data.edges.foreach_get('vertices', e); e = q[e.reshape(-1, 2)]; k = q.max() + 1; return v, connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (k, k)), directed=False)[1][q]


def cut(o, kinds, piece):
    """One object for every kind of part."""
    out = {}
    for kind in sorted(set(kinds.values())):
        c = o.copy(); c.data = o.data.copy(); link(c); c.name = kind; own = {k for k, v in kinds.items() if v == kind}; import bmesh; b = bmesh.new(); b.from_mesh(c.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in range(len(piece)) if piece[i] not in own], context='VERTS'); b.to_mesh(c.data); b.free(); out[kind] = c
    bpy.data.objects.remove(o); return out


def clean(image, name, quiet=False):
    """Paints over names and badges with the colour that is round them."""
    w, h = image.size; a = np.empty(w * h * 4, np.float32); image.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1].copy()
    for x0, y0, x1, y1 in NAMES: t = np.linspace(0, 1, x1 - x0)[None, :, None]; a[y0:y1, x0:x1] = a[y0:y1, x0 - 1:x0] * (1 - t) + a[y0:y1, x1:x1 + 1] * t
    f = WORK / f'{name}.png'; Image.fromarray((np.clip(a[..., :3], 0, 1) * 255 + .5).astype(np.uint8)).save(f); return f


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); parts = [o for o in bring("a-scooter") if len(o.data.polygons) != 144]; done = {}
    for o in parts: o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    turn = Matrix.Scale(K, 4) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Translation((0, 0, -FLOOR)); to = lambda p: turn @ Vector(p)
    for o in parts:
        v, piece = pieces(o); kinds = {}
        for k in range(piece.max() + 1):
            w = v[piece == k]; lo, hi = w.min(0), w.max(0); x, _, z = (lo + hi) / 2; round_ = abs(hi[0] - lo[0] - .87) < .03 and abs(hi[2] - lo[2] - .87) < .03
            kinds[k] = ('wheelF' if x > 0 else 'wheelB') if round_ else 'stand' if hi[2] < .56 and lo[2] < .12 and -.3 < x < 0 else 'steer' if (x > .40 and z > 1.70) or x > .80 else 'body'
        print({k: list(kinds.values()).count(k) for k in set(kinds.values())}); mat = o.material_slots[0].material; nodes = mat.node_tree
        for i in nodes.nodes:
            if i.type == 'TEX_IMAGE' and i.image and not i.image.name.startswith('clean'): kind = 'colour' if i.image.colorspace_settings.name == 'sRGB' else f'data-{i.image.name}'; f = clean(i.image, f'{mat.name}-{kind}'); space = i.image.colorspace_settings.name; i.image = bpy.data.images.load(str(f)); i.image.colorspace_settings.name = space; i.image.name = f'clean-{kind}'
        mat.name = 'glass' if len(o.data.polygons) < 200 else 'scooter'
        for k, c in cut(o, kinds, piece).items(): c.name = f'{k}-{mat.name}'; done.setdefault(k, []).append(c)
    at = {'steer': HEAD, 'wheelF': (1.12, 0, .475), 'wheelB': (-1.335, 0, .475), 'stand': (-.17, 0, .53), 'body': (0, 0, FLOOR)}; roots = {}
    for k, own in done.items():
        root = roots[k] = link(bpy.data.objects.new(k, None)); p = to(at[k]); root.location = p
        for c in own: c.data.transform(Matrix.Translation(-p) @ turn); c.parent = root; c.data.shade_smooth(); c.data.set_sharp_from_angle(angle=.7)
    roots['wheelF'].parent = roots['steer']; roots['wheelF'].location = to(at['wheelF']) - to(at['steer']); print({k: [round(q, 3) for q in to(p)] for k, p in at.items()})
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for k, own in done.items() for q in (*own, roots[k])]; bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_image_format='WEBP', export_image_quality=90); print('written', OUT.stat().st_size // 1024, 'KB')


if __name__ == "__main__": main()
