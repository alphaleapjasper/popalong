"""The digger, after a scan of a real one by thesidekick: python3 studio/shots/digger.py <out.glb> [size of its picture]
In metres, on its tracks, its arm towards -y. Everything is in the pose of the scan. The house turns on the tracks, and the boom, the stick and the
bucket turn round their real pins (PINS). The rams are ours: each is a barrel and a rod, along +z, that the app stretches between two pins."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from scan import LUMA, Own, apart, corners, crumbs, dress, faces, grain, group, inside, mend, step, take, whole, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; WORK = OUT.parent / 'digger'
#: Metres for one of the units of the scan, and how high the ground is in it.
K, FLOOR = .63, 1.0
#: Where everything turns, as (y, z): the foot of the boom, its end, the end of the stick, the pins of the linkage, and both ends of every ram.
PINS = {'boom': (-.25, 4.02), 'stick': (-9.12, 6.10), 'bucket': (-11.57, 2.05), 'rocker': (-11.24, 2.65), 'joint': (-11.50, 3.56), 'hook': (-11.95, 2.74), 'lowA': (-1.22, 3.02), 'lowB': (-3.36, 6.36), 'topA': (-4.72, 7.04), 'topB': (-8.86, 7.43), 'endA': (-10.32, 6.14), 'endB': (-11.50, 3.56)}
BOOM = [(-9.55, 5.7), (-9.6, 6.3), (-9.2, 6.62), (-8.55, 6.70), (-6.5, 6.90), (-5.25, 7.0), (-5.2, 7.7), (-3.4, 7.7), (-2.2, 7.0), (-.75, 5.35), (.0, 4.7), (.13, 3.88), (-.42, 3.66), (-.80, 3.92), (-2.2, 4.98), (-3.0, 5.36), (-4.0, 5.68), (-9.0, 5.70)]
STICK = [(-8.58, 7.2), (-8.62, 7.8), (-9.4, 7.7), (-9.95, 7.2), (-10.55, 6.15), (-10.5, 5.95), (-10.22, 5.85), (-10.52, 5.1), (-10.98, 4.0), (-11.32, 3.1), (-11.52, 2.5), (-11.85, 2.2), (-11.85, 1.72), (-11.3, 1.78), (-10.45, 3.1), (-8.95, 5.75), (-8.80, 6.5)]
BUCKET = [(-14.4, -.2), (-14.4, 2.3), (-13.4, 2.65), (-12.55, 3.1), (-12.25, 3.35), (-11.95, 3.0), (-11.66, 2.93), (-11.60, 2.4), (-11.27, 2.3), (-11.25, 1.85), (-11.5, 1.55), (-12.3, 1.45), (-12.4, .9), (-13.2, -.2)]
#: Its windows: on the left as (y, z), and in front and at the back as (x, z).
SIDE = [[(-1.41, 5.37), (-.25, 5.37), (-.23, 4.29), (-1.55, 4.27)], [(.05, 5.53), (.71, 5.53), (.71, 4.74), (.36, 4.36), (.10, 4.25)], [(-1.31, 4.01), (-.70, 4.04), (-1.02, 3.72), (-1.42, 3.60)]]
FRONT = [[(.80, 5.50), (2.10, 5.50), (2.06, 3.97), (.86, 3.97)], [(.86, 3.86), (2.03, 3.86), (2.0, 3.21), (.88, 3.21)]]
BACK = [[(.82, 5.46), (1.98, 5.46), (1.98, 4.62), (.82, 4.62)]]
LOOKS = {'dark': ((.018, .019, .021), .62, 0), 'seat': ((.026, .027, .030), .78, 0), 'steel': ((.055, .050, .046), .52, .55), 'worn': ((.16, .145, .13), .40, .9), 'barrel': ((.020, .026, .036), .42, .1), 'rod': ((.62, .62, .63), .13, 1.0), 'amber': ((.85, .24, .02), .25, 0)}


def panes(source):
    """Cuts the painted windows out of the scan along straight lines, and puts flat glass and a rubber seal where they were."""
    glass, seal = bmesh.new(), Own('seal', 'seat'); b = bmesh.new(); b.from_mesh(source.data)
    for axis, way, shapes, near, deep in ((0, 1, SIDE, 2.0, 1.0), (1, -1, FRONT, 1.25, .9), (1, 1, BACK, .85, .5)):
        other = 1 - axis; mine = lambda f, grow: (q := f.calc_center_median(), f.normal[axis] * way > .30 and near < q[axis] * way < near + deep and q.x > .6 and all((q[other] - m[0]) * (q[other] - m[0]) < w[0] ** 2 * grow and (q.z - m[1]) ** 2 < w[1] ** 2 * grow for m, w in [box]))[1]
        for shape in shapes:
            s = np.array(shape); mid = s.mean(0); box = ((s.min(0) + s.max(0)) / 2, np.ptp(s, 0) / 2 + .06)
            for a, e in zip(s, np.roll(s, -1, 0)):
                d = e - a; flat = Vector((0, 0, 0)); flat[other], flat.z = d[1], -d[0]; at = Vector((0, 0, 0)); at[other], at.z = a; own = [f for f in b.faces if mine(f, 1.2)]; bmesh.ops.bisect_plane(b, geom=[*own, *{e_ for f in own for e_ in f.edges}, *{v for f in own for v in f.verts}], plane_co=at, plane_no=flat, dist=1e-5)
            hit = [f for f in b.faces if mine(f, 1.0)]; q = np.array([f.calc_center_median() for f in hit]); ok = inside(s, q[:, other], q[:, 2]); p = q[ok]; print('pane', axis, way, len(p)); k = np.linalg.lstsq(np.c_[np.ones(len(p)), p[:, other], p[:, 2]], p[:, axis], rcond=None)[0]; bmesh.ops.delete(b, geom=[f for f, o in zip(hit, ok) if o], context='FACES'); ring = []
            # Where the camera saw through the glass, or into it, the scan has bulges behind it. In the cab there is only what we put there.
            rest = list(b.faces); q = np.array([f.calc_center_median() for f in rest]); inner = (q[:, axis] * way > near - 1.05) & (q[:, axis] * way < near + deep) & (q[:, 0] > .70) & inside(s, q[:, other], q[:, 2]); print('behind', int(inner.sum())); bmesh.ops.delete(b, geom=[f for f, o in zip(rest, inner) if o], context='FACES')
            for a, c in s: d = k[0] + k[1] * a + k[2] * c; ring.append(Vector((d, a, c) if axis == 0 else (a, d, c)))
            f = glass.faces.new([glass.verts.new(v) for v in ring]); f.normal_update()
            if f.normal[axis] * way < 0: f.normal_flip()
            for u, v in zip(ring, ring[1:] + ring[:1]): seal.bar(u, v, .034, n=8)
            for v in ring: bmesh.ops.create_icosphere(seal.b, subdivisions=1, radius=.036, matrix=Matrix.Translation(v))
    b.to_mesh(source.data); b.free(); bmesh.ops.triangulate(glass, faces=glass.faces); me = bpy.data.meshes.new('glass'); glass.to_mesh(me); glass.free(); m = bpy.data.materials.new('glass'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .3; me.materials.append(m); return link(bpy.data.objects.new('glass', me)), seal.done()


def cab():
    """What is in the cab: a floor, dark walls, a seat, and two levers on its arms."""
    room = Own('room', 'dark'); b = room.b; lo, hi = (.74, -1.62, 3.02), (2.22, .98, 5.62)
    def wall(*p): b.faces.new([b.verts.new(q) for q in p])
    (x0, y0, z0), (x1, y1, z1) = lo, hi; wall((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)); wall((x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)); wall((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1))
    wall((x0, y1, z0), (x1, y1, z0), (x1, y1, 4.58), (x0, y1, 4.58)); wall((x1, y0, z0), (x1, y0, 4.2), (x1, y1, 4.2), (x1, y1, z0))
    room.box((.80, -.55, 3.02), (1.02, .55, 4.16)).box((1.90, -.55, 3.02), (2.12, .55, 4.16)).box((.9, -1.55, 3.02), (1.2, -1.3, 4.2)).box((1.15, -.25, 3.02), (1.75, .5, 3.7)); room = room.done()
    seat = Own('seat', 'seat').box((1.08, -.32, 3.70), (1.84, .48, 3.92)).box((1.10, .38, 3.85), (1.82, .60, 5.0)).box((1.25, .42, 5.04), (1.67, .60, 5.32)).done(round_=.05)
    levers = Own('levers', 'steel').bar((.91, -.38, 4.1), (.93, -.44, 4.5), .022, n=8).bar((2.01, -.38, 4.1), (1.99, -.44, 4.5), .022, n=8).bar((.93, -.44, 4.46), (.94, -.46, 4.66), .05, .035, n=10).bar((1.99, -.44, 4.46), (1.98, -.46, 4.66), .05, .035, n=10).bar((1.36, -1.2, 3.0), (1.36, -.95, 4.35), .02, n=8).bar((1.56, -1.2, 3.0), (1.56, -.95, 4.35), .02, n=8).done(); return [room, seat, levers]


def rams():
    """Barrels and rods, each from its own pin along +z."""
    long = lambda a, b: math.dist(PINS[a], PINS[b]); out = {}
    for name, a, b, r, xs in (('low', 'lowA', 'lowB', .125, (-.50, .50)), ('top', 'topA', 'topB', .150, (0,)), ('end', 'endA', 'endB', .135, (0,))):
        # At its shortest a ram is a little longer than its barrel.
        body = long(a, b) * {'low': .66, 'top': .71, 'end': .80}[name]; barrel, rod = Own(f'{name}-barrel', 'barrel'), Own(f'{name}-rod', 'rod'); eye = Own(f'{name}-eye', 'steel')
        for x in xs:
            barrel.bar((x, 0, .10), (x, 0, body), r, n=20).bar((x, 0, body - .30), (x, 0, body), r * 1.22, n=20).bar((x, 0, .06), (x, 0, .22), r * 1.18, n=20).bar((x - r * 1.05, 0, 0), (x + r * 1.05, 0, 0), r * 1.35, n=18).bar((x + r * 1.1, 0, .3), (x + r * 1.1, 0, body - .15), .028, n=8)
            rod.bar((x, 0, -body * .94), (x, 0, 0), r * .56, n=18); eye.bar((x - r, 0, 0), (x + r, 0, 0), r * 1.25, n=18).bar((x, 0, -.34), (x, 0, -.05), r * .8, n=16)
        out[name] = (barrel.done(), rod.done(), eye.done())
    return out


def lever():
    """Two arms on the stick, and the link from them to the bucket. Both start at their own pin, in the pose of the scan."""
    p = PINS; w = Own('arms', 'steel').arm(p['rocker'], p['joint'], .13, .15, -.42, -.32).arm(p['rocker'], p['joint'], .13, .15, .32, .42).pin(*p['rocker'], .085, -.47, .47).pin(*p['joint'], .10, -.47, .47)
    q = Own('links', 'steel').arm(p['joint'], p['hook'], .16, .15, -.30, -.17).arm(p['joint'], p['hook'], .16, .15, .17, .30).pin(*p['hook'], .08, -.36, .36); mid = (np.array(p['joint']) + p['hook']) / 2; q.pin(*mid, .07, -.2, .2); return w.done(), q.done()


def wear(c, r, z, p, n, shade, mine):
    """Mud on whatever is low, dust on whatever looks up, and bare steel where it has been knocked."""
    # A scan is paler than the real thing.
    grey = (c @ LUMA)[:, None]; c = np.where(mine[:, None], c, np.clip(grey + (c - grey) * 1.32, .002, 1) * .92)
    low = step(p[:, 2], 3.3, 1.2) * step(grain(p, 1.7, 5, 11), .40, .60); mud = np.array([.115, .072, .042], np.float32) * (.7 + .6 * grain(p, 14, 3, 6))[:, None]; k = np.where(mine, .55, .42) * low; c = c * (1 - k[:, None]) + mud * k[:, None]; r = r * (1 - k) + .93 * k; z = z * (1 - k)
    dust = step(n[:, 2], .45, .95) * step(grain(p, 1.1, 5, 21), .42, .66) * .34; c = c * (1 - dust[:, None]) + np.array([.24, .18, .12], np.float32) * dust[:, None]; r = r * (1 - dust) + .92 * dust
    bright = c[:, 0] > .30; chip = bright & (grain(p, 6.5, 5, 31) > .735); c[chip] = np.array([.075, .052, .040]) * (.7 + .6 * grain(p[chip], 30, 2, 2))[:, None]; r[chip] = .7; return c, r, z


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); s = whole('a-excavator', ('Object_5',)); glass, seal = panes(s); c, n = faces(s); x, y, z = c.T; slim = np.abs(x) < .66
    arm = y < -2.02; pin = lambda k, r: np.hypot(y - PINS[k][0], z - PINS[k][1]) < r; wide = np.abs(x) > .295
    stick = inside(STICK, y, z) & (np.abs(x) < .40) & (~pin('stick', .62) | ~wide); bucket = inside(BUCKET, y, z) & ~(inside(STICK, y, z) & (np.abs(x) < .24)); boom = inside(BOOM, y, z) & (np.abs(x) < .47) & ~(pin('stick', .62) & ~wide) & (y > -9.75)
    ram = np.abs((y - PINS['lowA'][0]) * (PINS['lowB'][1] - PINS['lowA'][1]) - (z - PINS['lowA'][1]) * (PINS['lowB'][0] - PINS['lowA'][0])) / math.dist(PINS['lowA'], PINS['lowB']) < .30; ram &= (np.abs(x) > .33) & slim & (z > 3.0) & (z < 6.75)
    boom &= ~ram | (np.abs(x) < .43); tracks = (z < 2.60) & (y > -3.2) & (z > .99); house = (z >= 2.60) & ~boom & ~arm & ~(ram & (y < -1.0)) & ~(slim & inside(BOOM, y, z))
    house |= arm & (np.abs(x) > .70) & (y > -2.7) & (z > 2.60)
    parts = [take(s, k, name, most) for k, name, most in ((tracks, 'tracks', 9000), (house, 'house', 19000), (boom, 'boom', 6000), (stick, 'stick', 4200), (bucket, 'bucket', 8500))]
    for o in parts: crumbs(o, .22)
    v = corners(parts[2]); k = (np.abs(v[:, 0]) > .40) & (v[:, 1] > -3.7) & (v[:, 1] < -1.7) & (v[:, 2] < 6.2); v[k, 0] = np.sign(v[k, 0]) * (.40 + (np.abs(v[k, 0]) - .40) * .1); parts[2].data.vertices.foreach_set('co', v.ravel()); mend(parts[2], most=1.5); mend(parts[3], most=1.5)
    # The old rams and hoses go away altogether, or they would be painted onto what is behind them.
    b = bmesh.new(); b.from_mesh(s.data); b.faces.ensure_lookup_table(); gone = (ram & (np.abs(x) > .425)) | ((np.abs(x) > .36) & (y < -8.6) & (y > -11.2) & (z > 2.9) & ~pin('stick', .5)); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(gone)], context='FACES'); b.to_mesh(s.data); b.free()
    extra = [*cab(), seal]; bosses = [Own('foot', 'steel').pin(*PINS['boom'], .20, -.52, .52).pin(*PINS['lowA'], .13, -.64, .64).box((-.62, -1.35, 2.62), (.62, .55, 2.95)).box((-.70, .12, 2.7), (.62, .30, 4.0)).done(), Own('pinB', 'steel').pin(*PINS['stick'], .17, -.46, .46).pin(*PINS['lowB'], .15, -.62, .62).pin(*PINS['topA'], .12, -.22, .22).done(), Own('pinS', 'steel').pin(*PINS['topB'], .12, -.24, .24).pin(*PINS['endA'], .12, -.24, .24).pin(*PINS['bucket'], .12, -.40, .40).done()]
    lamp = Own('beacon', 'amber').bar((.95, 1.10, 5.83), (.95, 1.10, 6.0), .085, .075).done(); r = rams(); w, q = lever(); flat = [o for k in r.values() for o in k]
    # While they are painted, the rams lie far away from everything, so that nothing is in their light.
    for i, o in enumerate(flat): o.data.transform(Matrix.Translation((8 + (i // 3) * 2, 0, 6)) if i % 3 == 0 else Matrix.Translation((8 + (i // 3) * 2, 3, 6)))
    everything = [*parts, *extra, *bosses, lamp, w, q, *flat]; both = lambda x0, x1, lo, hi: [((min(a * x0, a * x1), *lo), (max(a * x0, a * x1), *hi), (0, a)) for a in (1, -1)]
    # Names of makers, what is left of the old rods on the side of the boom, and a badge.
    ends = [*(e for y0, z0 in zip(np.linspace(-3.05, -2.1, 5), np.linspace(5.86, 4.72, 5)) for e in both(.2, .9, (y0 - .30, z0 - .30), (y0 + .30, z0 + .30))), *both(.2, .9, (-7.55, 5.95), (-5.05, 6.52)), *both(1.7, 2.6, (2.75, 2.98), (3.9, 3.60)), *both(1.7, 2.6, (-.25, 2.84), (1.8, 3.07)), ((-1.45, 3.7, 4.02), (1.35, 4.8, 4.42), (1, 1)), ((-2.05, 3.7, 3.40), (2.05, 4.8, 3.98), (1, 1)), ((-1.95, -2.2, 3.1), (-1.0, -1.35, 3.5), (1, -1)), ((-1.95, -2.2, 3.52), (-1.0, -1.3, 4.05), (1, -1))]
    ink = (.012, .013, .016); words = [('DIGBY', (.35, -6.3, 6.22), .36, (0, 1), ink), ('DIGBY', (-.35, -6.3, 6.22), .36, (0, -1), ink), ('DIGBY', (0, 4.3, 3.70), .40, (1, 1), (.62, .60, .56)), ('22', (2.1, 3.3, 3.28), .30, (0, 1), (.62, .60, .56)), ('22', (-2.1, 3.3, 3.28), .30, (0, -1), (.62, .60, .56))]
    whole_, names = dress(s, everything, SIZE, WORK, LOOKS, ends, words, wear, reach=.05); p = apart(whole_, names); bpy.data.objects.remove(s)
    for i, o in enumerate(flat_ := [p[k] for k in names[-len(flat):]]): o.data.transform(Matrix.Translation((-8 - (i // 3) * 2, 0 if i % 3 == 0 else -3, -6)))
    to = Matrix.Scale(K, 4) @ Matrix.Translation((0, 0, -FLOOR)); at = lambda k: (0, *PINS[k]); beam = p['beacon']; m = beam.data.materials[0].copy(); m.name = 'beacon'; beam.data.materials[0] = m
    p['tracks'].data.transform(Matrix.Rotation(math.pi / 2, 4, 'Z')); roots = [group('tracks-joint', (0, 0, FLOOR), [p['tracks']], to)]; house = group('house-joint', (0, 0, 2.6), [p[k] for k in ('house', 'room', 'seat', 'levers', 'seal', 'foot', 'beacon')] + [glass], to); roots.append(house)
    boom = group('boom-joint', at('boom'), [p['boom'], p['pinB']], to, house); stick = group('stick-joint', at('stick'), [p['stick'], p['pinS']], to, boom); group('bucket-joint', at('bucket'), [p['bucket']], to, stick); group('arms-joint', at('rocker'), [p['arms']], to, stick); group('links-joint', at('joint'), [p['links']], to, stick)
    scale = Matrix.Scale(K, 4)
    for i, name in enumerate(r): b, rod, eye = flat_[i * 3:i * 3 + 3]; roots += [group(f'{name}-ram', (0, 0, 0), [b], scale), group(f'{name}-rod-joint', (0, 0, 0), [rod, eye], scale)]
    write(roots, OUT); print('PINS', {k: [round(v[0] * K, 3), round((v[1] - FLOOR) * K, 3)] for k, v in PINS.items()})


main()
