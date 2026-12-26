"""The rescue helicopter, after a scan of a real one by artfletch: python3 studio/shots/copter.py <out.glb> [size of its picture]
In metres, on its wheels, its nose towards -y. The scan was in the colours of an army, and there was a gun in its door. This one is yellow, and has a cabin with
seats and a winch. Its blades are not here: they turn so quickly that the app draws only what is left of them in a photograph."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from scan import LUMA, Own, apart, corners, crumbs, dress, faces, grain, group, hidden, mend, step, take, whole, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; WORK = OUT.parent / 'copter'
#: Metres for one of the units of the scan, and what of it is at the middle of the ground below it.
K, AT = 100 / 3.4, (-.05086, -.05052, -.35214)
#: The middle of both rotors, where the winch hangs, and where somebody sits, all in metres with its nose towards +x, as in the scan.
HEAD, TAIL, WINCH, SEAT, DOOR = (1.50, 0, 2.76), (-5.03, .36, 2.38), (2.42, -1.02, 2.02), (3.30, -.34, 1.30), (2.42, -.62, .98)
YELLOW, STRIPE = np.array([.80, .42, .010], np.float32), np.array([.52, .016, .014], np.float32)
LOOKS = {'ink': ((.018, .020, .030), .4, 0), 'radome': ((.030, .031, .034), .38, 0), 'dark': ((.020, .021, .024), .6, 0), 'wall': ((.20, .21, .22), .7, 0), 'seat': ((.10, .030, .020), .6, 0), 'steel': ((.32, .32, .33), .38, .85), 'yellow': (tuple(YELLOW), .34, 0), 'chrome': ((.8, .8, .8), .1, 1.0)}


def repaint(c, p, n):
    """Yellow, with a red band round the tail and a dark belly. What the scan knows about dirt, rivets and shadows is kept, but not the pattern it was painted in."""
    l = c @ LUMA; x, y, z = p.T; green = c[:, 1] > c[:, 2] * 1.45; tone = np.ones(len(c), np.float32)
    for k in (green, ~green): tone[k] = np.clip(l[k] / np.median(l[k]), .02, 1.3) ** .38
    paint = np.tile(YELLOW, (len(c), 1)); band = ((x > -4.12) & (x < -3.55)) | ((x < -4.75) & (z > 1.9)) | (np.abs(z - .885 - .06 * np.clip(x - 3.2, 0, 3)) < .045) & (x > .9); paint[band] = STRIPE; paint[(z < .74) & (x > .3)] = (.030, .030, .034)
    # The mouths of its engines, what comes out of them, its tyres, its struts and all that turns stay what they are.
    mouth = (np.hypot((x - 1.02) * .95, z - 2.23) < .36) & (np.abs(y) > .40); pipe = (x > -1.35) & (x < -.35) & (np.abs(y) > .50) & (z > 2.08); wheels = z < .52; turns = z > 2.60
    out = paint * tone[:, None]; out[mouth | wheels] = c[mouth | wheels]; out[pipe] = .035 + .3 * l[pipe, None]; out[turns] = .05 + .9 * l[turns, None]; return out


def wear(c, r, z, p, n, shade, mine):
    r = np.where(mine, r, np.where(c.max(-1) > .25, .36, .55)); soot = step(p[:, 0], .2, -1.4) * step(p[:, 2], 1.7, 2.35) * step(grain(p, 3.0, 4, 8), .35, .7) * .45 * ~mine; return c * (1 - soot[:, None]) + .02 * soot[:, None], r * (1 - soot) + .8 * soot, z


def nose(s):
    """Its nose is a cap that radar can look through. The scan had cameras on it."""
    v = corners(s); near = v[(np.abs(v[:, 0] - 4.88) < .06) & (v[:, 2] > .82) & (v[:, 2] < 1.75) & (np.abs(v[:, 1]) < .7)]; low, high = np.percentile(near[:, 2], (3, 97)); mid = np.array([0, (low + high) / 2]); half = np.percentile(np.abs(near[:, 1]), 97), (high - low) / 2; turn = np.linspace(-math.pi, math.pi, 32, endpoint=False); wide = (np.abs(np.cos(turn) / half[0]) ** 2.3 + np.abs(np.sin(turn) / half[1]) ** 2.3) ** (-1 / 2.3); print('nose', mid, half)
    o = Own('nose', 'radome'); b = o.b; rings = [[b.verts.new((4.86 + .50 * t, w * k * math.cos(q), mid[1] - .10 * t * t + w * k * math.sin(q))) for q, w in zip(turn, wide * 1.03)] for t in (0, .2, .4, .6, .76, .88, .96) for k in (math.sqrt(1 - t * t),)]; end = b.verts.new((5.36, 0, mid[1] - .10))
    for one, two in zip(rings, rings[1:]): [b.faces.new((one[i], one[(i + 1) % 32], two[(i + 1) % 32], two[i])) for i in range(32)]
    [b.faces.new((rings[-1][i], rings[-1][(i + 1) % 32], end)) for i in range(32)]; bmesh.ops.recalc_face_normals(b, faces=b.faces); return o.done()


def frames(clear):
    """Rubber round every pane."""
    b = bmesh.new(); b.from_mesh(clear.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-3); rim = Own('rims', 'dark')
    for e in b.edges:
        if len(e.link_faces) == 1: v, w = (q.co.copy() for q in e.verts); d = (w - v) * .04; rim.bar(v - d, w + d, .021, n=6)
    b.free(); return rim.done()


def behind(s, clear, most=.55):
    """Which faces of the scan are right in front of a pane or behind it: what it saw of the cockpit through the glass."""
    b = bmesh.new(); b.from_mesh(clear.data); tree = BVHTree.FromBMesh(b); mid = Vector((3.4, 0, 1.4)); ways = []
    for f in b.faces:
        n = f.normal * (1 if f.normal.dot(f.calc_center_median() - mid) > 0 else -1)
        if f.calc_area() > .004 and all(n.dot(w) < .97 for w in ways): ways.append(n.copy())
    b.free(); c, _ = faces(s); near = (c[:, 0] > 2.6) & (c[:, 0] < 4.6) & (c[:, 2] > .9); out = np.zeros(len(c), bool); print('ways', len(ways))
    for i in np.flatnonzero(near):
        p = Vector(c[i])
        for n in ways:
            hit, m, _, _ = tree.ray_cast(p - n * .12, n, most + .12)
            if hit is not None and abs(m.dot(n)) > .90: out[i] = True; break
    return out


def soften(s):
    """Sheet metal is smooth. A scan of it is not."""
    b = bmesh.new(); b.from_mesh(s.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); own = [v for v in b.verts if not v.is_boundary and .62 < v.co.z < 2.62 and v.co.x < 4.95 and (v.co.z > .8 or v.co.x > 3.3)]
    for _ in range(5): bmesh.ops.smooth_vert(b, verts=own, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # And what still sticks out like a thorn was never there.
    for _ in range(14):
        for v in own: mid = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges); v.co = v.co.lerp(mid, min(1, max(0, (v.co - mid).length - .012) * 30))
    b.to_mesh(s.data); b.free()


def cabin():
    """Floor, walls and roof of the cabin, two seats in front, a bench, and what the pilot looks at."""
    room = Own('room', 'wall').box((.55, -.70, .84), (4.05, .70, .93)).box((.55, -.62, .9), (.62, .62, 1.98)).box((.60, -.64, 1.96), (3.35, .64, 2.0)); rug = Own('rug', 'dark').box((.62, -.66, .93), (3.1, .66, .945)).box((3.78, -.52, .93), (4.02, .52, 1.36)).box((3.70, -.50, 1.34), (3.98, .50, 1.44)).box((3.05, -.08, .93), (3.75, .08, 1.12)); seat = Own('seats', 'seat')
    for y in (-.34, .34): seat.box((3.10, y - .21, 1.12), (3.52, y + .21, 1.24)).box((3.02, y - .21, 1.2), (3.12, y + .21, 1.78)); rug.box((3.16, y - .16, .93), (3.46, y + .16, 1.12)).bar((3.60, y, 1.0), (3.56, y, 1.36), .014, n=8)
    seat.box((.68, -.58, 1.16), (1.02, .58, 1.24)).box((.63, -.58, 1.2), (.70, .58, 1.72)); return [room.done(), rug.done(round_=.02), seat.done(round_=.03)]


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); s = whole('a-heli'); s.data.transform(Matrix.Scale(K, 4) @ Matrix.Translation(-Vector(AT))); soften(s); names_ = [m.name.split('.')[0] for m in s.data.materials]; pane = np.empty(len(s.data.polygons), np.int32); s.data.polygons.foreach_get('material_index', pane); glass = pane == names_.index('blinn1'); c, n = faces(s); x, y, z = c.T; print('panes', glass.sum())
    far = np.hypot(x - HEAD[0], y); rotor = ((z > 2.60) & (far < 1.0)) | ((z > 2.55) & (far >= .75) & (x > -3.4) & (z > 2.62)) | ((far > 1.0) & (z > 2.6) & (x > -3.6)); tail = (np.hypot(x - TAIL[0], z - TAIL[2]) < 1.12) & (y > .235); gun = ((x > 2.2) & (x < 2.95) & (y < -.80) & (z > .78) & (z < 1.85)) | ((x > 2.25) & (x < 2.90) & (y < -.785) & (z > .70) & (z < 1.0)); under = (z < .98) & (x > 4.86) & (np.abs(y) < .4) | ((x > 5.18) & (z < 1.36)) | ((x > 4.3) & (z < .74)); hang = (z < 1.24) & (x < -1.0) & (x > -2.8) & (z < 1.32 - .0 * x) & (np.abs(y) < .5) & (z < np.interp(x, [-2.8, -2.4, -1.4, -1.0], [1.24, 1.27, 1.33, 1.16]) - .06)
    inner = (x > 1.0) & (x < 3.6) & (np.abs(y) < .55) & (z > .98) & (z < 1.93) | (x > 3.5) & (x < 4.1) & (np.abs(y) < .60) & (z > .98) & (z < 1.93 - (x - 3.5) * .85); body = ~(rotor | tail | gun | under | hang | glass | inner); head = (z > 2.60) & (far < .92)
    clear = take(s, glass, 'glass', 1500); body &= ~hidden(s) & ~behind(s, clear) & (x < 4.9); tip = nose(s); parts = [take(s, body, 'body', 26000), take(s, head & ~glass, 'head', 3600)]; mend(crumbs(parts[0], .16), sides=70, most=1.0); crumbs(parts[1], .12)
    hub = Own('tail-hub', 'steel').bar((TAIL[0], .16, TAIL[2]), (TAIL[0], .44, TAIL[2]), .055, n=16).bar((TAIL[0], .34, TAIL[2]), (TAIL[0], .40, TAIL[2]), .13, n=18); w = Vector(WINCH); hoist = Own('hoist', 'steel').bar(w + Vector((0, .55, .10)), w + Vector((0, 0, .06)), .035, n=10).bar(w + Vector((-.10, .02, -.02)), w + Vector((.16, .02, -.02)), .085, n=18).bar(w + Vector((0, .0, -.13)), w + Vector((0, 0, -.05)), .025, n=10)
    lamp = Own('search', 'dark').bar((4.42, 0, .86), (4.42, 0, .68), .035, n=8).bar((4.34, 0, .66), (4.52, 0, .60), .085, .11, n=20); step_ = Own('steps', 'steel').bar((2.0, -.86, .74), (2.95, -.86, .74), .022, n=8).bar((2.1, -.70, .82), (2.1, -.86, .74), .016, n=6).bar((2.85, -.70, .82), (2.85, -.86, .74), .016, n=6); room = cabin(); own = [tip, frames(clear), hub.done(), hoist.done(), lamp.done(), step_.done()]
    both = lambda lo, hi: [((lo[0], min(a * .05, a * 1.1), lo[1]), (hi[0], max(a * .05, a * 1.1), hi[1]), (1, a)) for a in (1, -1)]; names = [*both((-.42, 1.28), (.06, 1.80)), *both((-2.0, 1.36), (-1.28, 1.68)), *both((-3.42, 1.26), (-2.62, 1.60)), *both((-4.42, 1.16), (-3.72, 1.48)), *both((3.05, 1.30), (3.18, 1.50))]
    b = bmesh.new(); b.from_mesh(parts[0].data); tree = BVHTree.FromBMesh(b); b.free(); say = []
    for text, x, y, z, high in (('RESCUE', -2.16, .25, 1.62, .25), ('POPALONG', 1.32, .70, 1.10, .11), ('7', 4.42, .5, 1.24, .20)):
        for a in (1, -1): one = Own(f'say{len(say)}', 'ink').words(text, (x, a * (y + .4), z), high, .004, Matrix.Rotation(math.pi if a > 0 else 0, 4, 'Z')).stick(tree, (0, -a, 0), .006); say.append(one.done())
    o, called = dress(s, [*parts, *own, *room, *say], SIZE, WORK, LOOKS, names, (), wear, reach=.03, repaint=repaint); p = apart(o, called); bpy.data.objects.remove(s); to = Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Translation((-1.5, 0, 0))
    while clear.data.uv_layers: clear.data.uv_layers.remove(clear.data.uv_layers[0])
    m = bpy.data.materials.new('glass'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .3; clear.data.materials.clear(); clear.data.materials.append(m); [setattr(f, 'material_index', 0) for f in clear.data.polygons]; clear.data.shade_smooth()
    root = group('copter-joint', (1.5, 0, 0), [p[k] for k in ('body', 'nose', 'rims', 'hoist', 'search', 'steps', 'room', 'rug', 'seats', *(k for k in called if k.startswith('say')))] + [clear], to); group('head-joint', HEAD, [p['head']], to, root); group('tail-joint', TAIL, [p['tail-hub']], to, root); write([root], OUT)
    show = lambda q: [round(v, 3) for v in to @ Vector(q)]; print('PLACES', {k: show(q) for k, q in dict(head=HEAD, tail=TAIL, winch=WINCH, seat=SEAT, door=DOOR, lamp=(4.52, 0, .60)).items()})


main()
