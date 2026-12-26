"""The cement mixer, after the model by Andrej Grave, and a wheelbarrow of our own to pour into: python3 studio/shots/mixer.py <out.glb>
In metres, on the ground, its mouth towards -y. Its drum turns round its own axis, and the yoke that holds it tips to pour. The barrow stands on its
wheel and its two feet, with its wheel towards -y."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from scan import Own, apart, corners, dress, grain, group, step, whole, write  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'mixer'
#: The shaft that its yoke tips round, as (y, z) once it looks towards -y, and the pieces of the model that turn with the drum and with the yoke.
SHAFT = (.004, 1.040); DRUM = {7, 23, 24, 25, 33}; YOKE = {*range(6), *range(8, 23)} - {6, 13} | {35, 38, 39, 41, 43, 44, 45, 46, 48, 51, 53, 54, 55, 62, 77}
LOOKS = {'tin': ((.27, .27, .26), .42, .75), 'frame': ((.045, .085, .055), .5, .1), 'wood': ((.27, .16, .080), .72, 0), 'rubber': ((.030, .030, .032), .86, 0), 'hub': ((.52, .30, .05), .5, 0)}


def pieces(o):
    n = len(o.data.vertices); v = corners(o); q = np.unique(np.round(v, 3), axis=0, return_inverse=True)[1].ravel(); e = np.empty(len(o.data.edges) * 2, np.int64); o.data.edges.foreach_get('vertices', e); e = q[e.reshape(-1, 2)]; k = q.max() + 1; return v, connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (k, k)), directed=False)[1][q]


def cut(o, name, keep):
    c = link(bpy.data.objects.new(name, o.data.copy())); b = bmesh.new(); b.from_mesh(c.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(~keep)], context='VERTS'); b.to_mesh(c.data); b.free(); return c


def barrow():
    """A builder's barrow: a tin tray on a tube frame, wooden grips, and one fat wheel."""
    tray = Own('tray', 'tin'); rim = [(-.52, .20), (-.30, .335), (.36, .335), (.52, .27)]; low = [(-.22, .12), (-.12, .20), (.22, .20), (.30, .17)]; levels = [(.330, 0.0), (.40, .33), (.50, .68), (.615, 1.0)]
    def ring(t, inn=0.0): p = [(np.array(a) * (1 - t) + np.array(b) * t) for a, b in zip(low, rim)]; return [(x * (1 - inn / .3), y * (1 - inn / .5)) for y, x in p]
    def skin(inn, up, flip):
        rows = [[tray.b.verts.new((s * x, y, z + up)) for s in (1, -1) for x, y in (ring(t, inn) if s > 0 else ring(t, inn)[::-1])] for z, t in levels]
        for a, b in zip(rows, rows[1:]): [tray.b.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i])[::flip]) for i in range(8)]
        tray.b.faces.new(rows[0][::-flip]); return rows[-1]
    a, b = skin(0, 0, 1), skin(.012, .006, -1); [tray.b.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i])) for i in range(8)]; edge = [Vector(v.co) for v in a]
    for u, v in zip(edge, edge[1:] + edge[:1]): tray.bar(u, v, .011, n=8)
    bmesh.ops.recalc_face_normals(tray.b, faces=tray.b.faces); frame, grips = Own('frame', 'frame'), Own('grips', 'wood'); hub = Vector((0, -.60, .19))
    for s in (-1, 1):
        line = [Vector((s * .075, -.62, .19)), Vector((s * .10, -.40, .30)), Vector((s * .20, -.10, .322)), Vector((s * .24, .36, .322)), Vector((s * .27, .58, .46)), Vector((s * .275, .74, .54))]
        for u, v in zip(line, line[1:]): frame.bar(u, v, .016, n=10); bmesh.ops.create_icosphere(frame.b, subdivisions=1, radius=.016, matrix=Matrix.Translation(v))
        frame.bar((s * .235, .22, .32), (s * .265, .30, .012), .014, n=10).bar((s * .24, .36, .32), (s * .265, .42, .012), .014, n=10).bar((s * .265, .27, .014), (s * .265, .45, .014), .014, n=10); grips.bar((s * .273, .66, .50), (s * .277, .84, .60), .021, .019, n=12)
    frame.bar((-.262, .34, .16), (.262, .34, .16), .011, n=8).bar((-.10, -.60, .19), (.10, -.60, .19), .011, n=8); tyre, disc = Own('tyre', 'rubber'), Own('disc', 'hub'); n, m = 30, 10
    p = [[tyre.b.verts.new((.043 * math.sin(b) * 1.15, math.cos(a) * (.145 + .043 * math.cos(b)), math.sin(a) * (.145 + .043 * math.cos(b)))) for b in np.linspace(0, 2 * math.pi, m, endpoint=False)] for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    [tyre.b.faces.new((p[i][j], p[i][(j + 1) % m], p[(i + 1) % n][(j + 1) % m], p[(i + 1) % n][j])) for i in range(n) for j in range(m)]; bmesh.ops.recalc_face_normals(tyre.b, faces=tyre.b.faces); disc.bar((-.022, 0, 0), (.022, 0, 0), .115, n=24).bar((-.05, 0, 0), (.05, 0, 0), .03, n=12); wheel = [tyre.done(), disc.done()]
    for o in wheel: o.data.transform(Matrix.Translation(hub))
    return [tray.done(sharp=.5), frame.done(), grips.done()], wheel, hub


def wear(c, r, z, p, n, shade, mine):
    """Concrete that nobody has washed off, rust, and mud on the wheel."""
    set_ = step(grain(p, 7, 5, 4), .50, .60) * step(p[:, 2], .28, .52); c = c * (1 - set_[:, None]) + np.array([.42, .40, .37], np.float32) * (.75 + .4 * grain(p, 40, 3, 9))[:, None] * set_[:, None]; r = r * (1 - set_) + .92 * set_; z = z * (1 - set_)
    rust = step(grain(p, 11, 5, 14), .58, .70) * (z > .3); c = c * (1 - rust[:, None]) + np.array([.17, .062, .024], np.float32) * rust[:, None]; r = r * (1 - rust) + .85 * rust; z = z * (1 - rust); mud = step(p[:, 2], .30, .05) * step(grain(p, 9, 4, 24), .36, .56) * .7
    return c * (1 - mud[:, None]) + np.array([.115, .072, .042], np.float32) * mud[:, None], r * (1 - mud) + .93 * mud, z * (1 - mud)


def crate(tall=.56):
    """A wooden crate from Poly Haven, for somebody who has to reach the lever. It stands on its end."""
    o = whole('wooden_crate_02'); v = corners(o); lo, hi = v.min(0), v.max(0); k = tall / (hi[0] - lo[0]); m = o.data.materials[0]; m.name = 'crate'
    for i in m.node_tree.nodes:
        if i.type == 'TEX_IMAGE' and i.image: i.image.scale(512, 512); i.image.name = 'crate-' + ('colour' if i.image.colorspace_settings.name == 'sRGB' else 'normal' if any(q.to_node.type == 'NORMAL_MAP' for q in i.outputs[0].links) else 'orm')
    to = Matrix.Scale(k, 4) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Translation((-lo[0], -(lo[1] + hi[1]) / 2, -(lo[2] + hi[2]) / 2)); g = group('crate-joint', (0, 0, 0), [o], Matrix.Identity(4)); o.data.transform(to); v = corners(o); o.data.transform(Matrix.Translation((-(v[:, 0].min() + v[:, 0].max()) / 2, 0, -v[:, 2].min()))); v = corners(o); print('crate', v.min(0).round(3), v.max(0).round(3), len(o.data.polygons)); return g


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); s = whole('a-mixer', ('cement_mixer_closed_lp_cement_mixer_closed_0', 'cement_mixer_open_lp_cement_mixer_open_0'))
    v, k = pieces(s); turn = Matrix.Rotation(-math.pi / 2, 4, 'Z'); band = v[k == 25]; mid = band.mean(0); axis = np.linalg.svd(band - mid, full_matrices=False)[2][2]; axis = axis if axis[2] > 0 else -axis; print('drum', mid.round(3), axis.round(3), math.degrees(math.asin(axis[2])))
    spins, tips = np.isin(k, list(DRUM)), np.isin(k, list(YOKE)); parts = [cut(s, 'drum', spins), cut(s, 'yoke', tips), cut(s, 'stand', ~spins & ~tips)]; bpy.data.objects.remove(s); m = parts[0].data.materials[0]; m.name = 'mixer'
    for i in m.node_tree.nodes:
        if i.type == 'TEX_IMAGE' and i.image: i.image.name = 'mixer-' + ('colour' if i.image.colorspace_settings.name == 'sRGB' else 'normal' if any(q.to_node.type == 'NORMAL_MAP' for q in i.outputs[0].links) else 'orm')
    for o in parts: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=.7)
    centre = Vector((0, float(mid[1]), 0)); to = turn @ Matrix.Translation(-centre); stand = group('stand-joint', tuple(centre), [parts[2]], to); at = to.inverted() @ Vector((0, *SHAFT)); yoke = group('yoke-joint', tuple(at), [parts[1]], to, stand); drum = group('drum-joint', tuple(mid), [parts[0]], to, yoke)
    way = (to.to_3x3() @ Vector(axis)).normalized(); face = Vector((0, 0, 1)).rotation_difference(way)  # The drum turns round its own z.
    parts[0].data.transform(face.to_matrix().to_4x4().inverted()); drum.rotation_mode = 'QUATERNION'; drum.rotation_quaternion = face; q = corners(parts[0]); print('mouth', q.min(0).round(3), q.max(0).round(3), 'way', [round(a, 3) for a in way], 'at', list(drum['at']))
    body, wheel, hub = barrow(); o, called = dress(None, [*body, *wheel], 1024, WORK, LOOKS, (), (), wear, reach=.03); o.data.materials[0].name = 'barrow'; [setattr(i.image, 'name', 'barrow-' + i.image.name) for i in o.data.materials[0].node_tree.nodes if i.type == 'TEX_IMAGE']; p = apart(o, called); own = Matrix.Identity(4)
    b = group('barrow-joint', (0, 0, 0), [p[k] for k in ('tray', 'frame', 'grips')], own); group('barrow-wheel', tuple(hub), [p['tyre'], p['disc']], own, b); write([stand, b, crate()], OUT)


main()
