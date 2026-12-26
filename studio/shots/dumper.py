"""The site dumper that the digger fills, after a scan of a real one by leoskateman: python3 studio/shots/dumper.py <out.glb> [size of its picture]
In metres, on its wheels, its skip towards -y. It bends in the middle to steer: `front` and `rear` meet at the joint, and the skip tips over its front
edge. The scan stood on tyres that were flat below, so one whole wheel is made from the upper half of one. Its roll bar and its steering wheel are ours."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from scan import LUMA, Own, apart, crumbs, dress, faces, grain, group, inside, lining, mend, step, take, whole, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; WORK = OUT.parent / 'dumper'
#: Metres for one of the units of the scan, and how high the ground is in it.
K, FLOOR = .143, -.14
#: As (x, z) in the scan: its axles, where it bends, the front edge that the skip tips over, both ends of the ram, and where whoever drives it sits.
FRONT, REAR, BEND, HINGE, RAM, SEAT = (-6.95, 2.60), (5.95, 2.60), .25, (-8.85, 5.45), ((-1.6, 4.1), (-3.6, 5.07)), (7.9, 9.55)
ROUND, TYRE = 2.74, (3.55, 5.95)
SKIP = [(-13.5, 12), (3, 12), (1.9, 9.6), (.7, 7.4), (.15, 5.86), (-3.2, 5.82), (-3.3, 5.40), (-9.5, 5.36), (-9.9, 6.7), (-12.6, 8.6), (-13.6, 8.8)]
LOOKS = {'black': ((.016, .016, .018), .5, 0), 'rubber': ((.028, .028, .030), .8, 0), 'barrel': ((.03, .03, .032), .45, .1), 'tin': ((.105, .058, .030), .85, .1), 'rod': ((.62, .62, .63), .13, 1.0)}


def wheel(source, c):
    """The upper half of one tyre, twice."""
    x, y, z = c.T; r = np.hypot(x - FRONT[0], z - FRONT[1]); half = take(source, (r < ROUND + .16) & (y < -TYRE[0]) & (y > -TYRE[1] - .1) & (z > FRONT[1] - .5) & ~((r > ROUND - .1) & (z > 5.4)), 'wheel', 2600); crumbs(half, .8)
    b = bmesh.new(); b.from_mesh(half.data); p = Vector((FRONT[0], 0, FRONT[1])); bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=p - Vector((0, 0, .32)), plane_no=(0, 0, 1), clear_inner=True); other = bmesh.ops.duplicate(b, geom=[*b.verts, *b.edges, *b.faces])['geom']; bmesh.ops.rotate(b, cent=p, matrix=Matrix.Rotation(math.pi, 3, 'Y'), verts=[v for v in other if isinstance(v, bmesh.types.BMVert)]); b.to_mesh(half.data); b.free(); return half


def wear(c, r, z, p, n, shade, mine):
    grey = (c @ LUMA)[:, None]; c = np.where(mine[:, None], c, np.clip(grey + (c - grey) * 1.16, .002, 1) * .95); mud = np.array([.115, .072, .042], np.float32) * (.7 + .6 * grain(p, 3, 3, 6))[:, None]
    low = step(p[:, 2], 5.6, .4) * step(grain(p, .5, 5, 11), .42, .64) * .62; dust = step(n[:, 2], .45, .95) * step(grain(p, .34, 5, 21), .42, .66) * .34; k = np.maximum(low, dust); return c * (1 - k[:, None]) + mud * (1 + dust[:, None] * 1.2) * k[:, None], r * (1 - k) + .93 * k, z * (1 - k)


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); s = whole('a-dump'); c, n = faces(s); x, y, z = c.T; side = np.abs(y); tyres = np.zeros(len(c), bool)
    for ax, az in (FRONT, REAR): tyres |= (side > TYRE[0]) & (((np.hypot(x - ax, z - az) < ROUND + .2) & ((z < 4.9) | (ax < 0))) | ((np.abs(x - ax) < 3.0) & (z < 4.4)))
    skip = inside(SKIP, x, z) & ~tyres; bar = ((z > 10.1) & (x > 9.6) & ~((side < 1.5) & (x < 10.35))) | ((z > 8.75) & (x > 11.75)) | ((x > 12.95) & (z > 6.3)); helm = (z > 11.0) & (x > 3.4) & (x < 6.2)
    front = (x < BEND) & ~skip & ~tyres; rear = (x >= BEND) & ~skip & ~tyres & ~bar & ~helm
    parts = [wheel(s, c), *(take(s, k, name, most) for k, name, most in ((skip, 'skip', 6500), (front, 'front', 4200), (rear, 'rear', 11000)))]
    for o in parts[1:]: mend(crumbs(o, 1.1), sides=240, most=26 if o.name == 'skip' else 12)
    # Its skip has rusted through, but there is still something behind the holes.
    lined = lining('lining', 'tin', c[skip & (z > 6.2) & (np.abs(n[:, 0]) > .55) & (x > -1.6)], 0, share=84).done()
    # Up at the back, over the head of the driver.
    hoop = Own('hoop', 'black'); posts = [(11.0, -3.05, 8.5), (11.15, -3.05, 16.2), (11.15, -2.4, 16.9), (11.15, 2.4, 16.9), (11.15, 3.05, 16.2), (11.0, 3.05, 8.5)]
    for a, b in zip(posts, posts[1:]): hoop.bar(a, b, .27, n=14)
    for a in posts[1:-1]: bmesh.ops.create_icosphere(hoop.b, subdivisions=2, radius=.27, matrix=Matrix.Translation(a))
    hoop.bar((11.05, -3.0, 12.2), (11.05, 3.0, 12.2), .2, n=12); helm_ = Own('helm', 'rubber'); mid, up = Vector((4.75, 0, 11.75)), Vector((.52, 0, .85)).normalized(); turn = up.to_track_quat('Z', 'Y').to_matrix(); ring = [mid + turn @ Vector((1.25 * math.cos(a), 1.25 * math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 29)]
    for a, b in zip(ring, ring[1:]): helm_.bar(a, b, .12, n=8)
    for k in range(3): helm_.bar(mid - up * .2, ring[k * 9 + 2], .09, n=8)
    helm_.bar(mid - up * .3, mid + up * .02, .3, n=14); post = Own('post', 'black').bar((4.05, 0, 10.6), mid - up * .15, .14, n=10)
    long = math.dist(*RAM); barrel = Own('ram', 'barrel').bar((0, 0, 0), (0, 0, long * .8), .42, n=18).bar((-.6, 0, 0), (.6, 0, 0), .45, n=14); rod = Own('ram-rod', 'rod').bar((0, 0, -long * .75), (0, 0, 0), .24, n=16).bar((-.6, 0, 0), (.6, 0, 0), .4, n=14); flat = [barrel.done(), rod.done()]
    for i, o in enumerate(flat): o.data.transform(Matrix.Translation((30 + i * 4, 0, 8)))
    # Under the seat and in the tub nothing of the scan shows through.
    fill = Own('fill', 'black').box((6.2, -2.4, 6.4), (11.6, 2.4, 8.2)).box((-7.6, -2.0, 3.2), (-2.0, 2.0, 5.1)).done(); everything = [*parts, hoop.done(), helm_.done(), post.done(), fill, lined, *flat]
    names = [((-9.6, -6.2, 8.15), (-6.25, -4.0, 9.62), (1, -1)), ((-9.6, 4.0, 8.15), (-6.25, 6.2, 9.62), (1, 1)), ((12.2, -1.5, 4.75), (13.6, 1.5, 5.5), (0, 1))]; ink = (.014, .014, .016); words = [('TIPPY', (-7.6, -5.0, 8.85), .75, (1, -1), ink), ('TIPPY', (-7.6, 5.0, 8.85), .75, (1, 1), ink)]
    # A wheel that is painted together with its other half would have its shade in the wrong places, so it is painted where the scan is.
    o, called = dress(s, everything, SIZE, WORK, LOOKS, names, words, wear, reach=.22); p = apart(o, called); bpy.data.objects.remove(s)
    for i, o in enumerate((p['ram'], p['ram-rod'])): o.data.transform(Matrix.Translation((-30 - i * 4, 0, -8)))
    turn = Matrix.Rotation(math.pi / 2, 4, 'Z'); to = Matrix.Scale(K, 4) @ turn @ Matrix.Translation((-BEND, 0, -FLOOR)); scale = Matrix.Scale(K, 4) @ turn
    front = group('front-joint', (BEND, 0, FLOOR), [p['front']], to); rear = group('rear-joint', (BEND, 0, FLOOR), [p[k] for k in ('rear', 'hoop', 'post', 'fill')], to); group('skip-joint', (HINGE[0], 0, HINGE[1]), [p[k] for k in ('skip', 'lining')], to, front); group('helm-joint', tuple(mid), [p['helm']], to, rear)
    mid = Vector((FRONT[0], -(TYRE[0] + TYRE[1]) / 2, FRONT[1])); p['wheel'].data.transform(Matrix.Scale(K, 4) @ turn @ Matrix.Translation(-mid))
    for name, (ax, az), way, on in (('wheelFR', FRONT, -1, front), ('wheelFL', FRONT, 1, front), ('wheelBR', REAR, -1, rear), ('wheelBL', REAR, 1, rear)):
        e = link(bpy.data.objects.new(name, None)); q = link(p['wheel'].copy()); q.name = f'{name}-tyre'; q.parent = e; e.parent = on; e.location = to @ Vector((ax, -way * mid.y, az)) - Vector(on['at']); q.matrix_local = Matrix.Rotation(math.pi if way > 0 else 0, 4, 'Z')
    bpy.data.objects.remove(p['wheel']); roots = [front, rear, group('ram-joint', (0, 0, 0), [p['ram']], scale), group('ram-rod-joint', (0, 0, 0), [p['ram-rod']], scale)]; write(roots, OUT)
    show = lambda a, b=0: [round(v, 3) for v in to @ Vector((a[0], b, a[1]))]; print('PLACES', {'front': show(FRONT), 'rear': show(REAR), 'hinge': show(HINGE), 'ram': [show(q) for q in RAM], 'seat': show(SEAT), 'helm': [round(v, 3) for v in to @ Vector((4.75, 0, 11.75))], 'wide': round(-mid.y * K, 3), 'round': round(ROUND * K, 3)})


main()
