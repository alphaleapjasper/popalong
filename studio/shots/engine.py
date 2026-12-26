"""The fire engine, after a scan of a real ladder truck by Phil Devine: python3 studio/shots/engine.py <out.glb> [size of its picture]
In metres, on its wheels, its nose towards -y. The cab and the body are the scan. What moves is ours: a turntable, a ladder in three parts that slide out of
one another, a cage at its tip that stays level, four legs that come out at the sides, blue and red lamps with mirrors that spin, and all of its glass."""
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
from scan import LUMA, Own, apart, coloured, crumbs, dress, faces, grain, group, inside, light, mend, step, take, whole, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; WORK = OUT.parent / 'engine'
#: Metres for one of the units of the scan, how high the ground is in it, and what is halfway between its axles.
K, FLOOR, MID = .395, .52, 1.27
#: As (y, z) in the scan: its axles, and how large its wheels are.
FRONT, REAR, ROUND = (-5.97, 1.80), (8.50, 1.80), 1.285
#: Its windows at the sides, as (y, z), and where the windscreen begins and ends: how high, how far round, and the post in its middle.
SIDE = [[(-9.10, 5.47), (-7.79, 5.47), (-7.79, 4.12), (-8.98, 4.12), (-9.40, 4.42)], [(-7.02, 5.47), (-4.20, 5.47), (-4.20, 4.13), (-7.02, 4.13)]]
SCREEN, PILLAR, POST = (4.04, 5.70), (-9.90, -9.46), .10
#: The middle of the turntable, the pin that the ladder turns on, both ends of the rams that lift it, and where the cage hangs: as (y, z).
TABLE, HEEL, RAM, TIP = (10.2, 5.62), (11.7, 7.02), ((10.45, 6.02), (6.7, 6.42)), (-12.75, 6.50)
#: The three parts of the ladder: half as wide as they are, from where to where, how high the rails are, and how high the handrail.
PARTS = {'base': (1.06, 12.3, -11.9, 6.45, 7.90), 'mid': (.88, 11.2, -12.2, 6.60, 7.78), 'fly': (.70, 10.1, -12.6, 6.74, 7.66)}
#: Where the four legs come out: along the body, and how high.
LEGS = {'jackF': (6.24, 2.36), 'jackB': (11.24, 2.36)}
RED = (.40, .012, .014)
LOOKS = {'red': (RED, .28, 0), 'dark': ((.024, .024, .026), .55, 0), 'rubber': ((.022, .022, .024), .75, 0), 'seat': ((.085, .034, .022), .5, 0), 'alloy': ((.36, .37, .385), .60, .40), 'tread': ((.46, .47, .48), .42, .85), 'steel': ((.20, .20, .21), .42, .8), 'chrome': ((.78, .78, .80), .10, 1.0), 'rod': ((.70, .70, .71), .12, 1.0), 'brass': ((.75, .48, .14), .16, 1.0), 'white': ((.66, .66, .63), .35, 0), 'yellow': ((.62, .60, .04), .45, 0)}


def straighten(o):
    """Brings it level, with its nose towards -y and its middle at x = 0. Its colours were kept as light, and become paint."""
    for slot in o.material_slots:
        t = slot.material.node_tree; i = next(n.image for n in t.nodes if n.type == 'TEX_IMAGE'); t.nodes.clear(); a, p, e = (t.nodes.new(f'ShaderNode{k}') for k in ('TexImage', 'BsdfPrincipled', 'OutputMaterial')); a.image = i; p.inputs['Roughness'].default_value = .5; t.links.new(a.outputs[0], p.inputs['Base Color']); t.links.new(p.outputs[0], e.inputs[0])
    up = Vector((.03228, .01278, 1)).normalized(); o.data.transform(Matrix.Translation((-.65, 0, 0)) @ up.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4() @ Matrix.Rotation(math.radians(133.75), 4, 'Z')); return o


def rim(tree, z, ends, n=26):
    """The outline of the cab at one height, from one side round the front to the other, as somebody would feel it from outside."""
    out = []
    for a in np.linspace(-1, 1, n * 2 + 1):
        # Round the corners there are more points, as that is where it bends.
        t = math.copysign(abs(a) ** .8, a); mid = Vector((0, -7.6, z)); w = math.radians(180 + t * 62) ; way = Vector((-math.sin(w), math.cos(w), 0)); hit = tree.ray_cast(mid + way * 9, -way, 9); out.append(hit[0] if hit[0] else None)
    return out


def windscreen(source):
    """Two bent panes, from the edge of the paint below them to the edge of the roof."""
    b = bmesh.new(); b.from_mesh(source.data); tree = BVHTree.FromBMesh(b); b.free(); low, high = rim(tree, SCREEN[0] - .13, PILLAR), rim(tree, SCREEN[1] + .10, PILLAR); keep = [(p, q) for p, q in zip(low, high) if p and q]
    # Both sides are the same, so that a lump on one of them does not show.
    n = len(keep); even = [((Vector((p.x - r.x, p.y + r.y, 0)) / 2 + Vector((0, 0, SCREEN[0]))), (Vector((q.x - s.x, q.y + s.y, 0)) / 2 + Vector((0, 0, SCREEN[1])))) for (p, q), (r, s) in zip(keep, keep[::-1])]
    even = [(p, q) for p, q in even if p.y < PILLAR[0] + .02]; print('screen', len(even), [round(v, 2) for v in even[0][0]], [round(v, 2) for v in even[len(even) // 2][0]], [round(v, 2) for v in even[len(even) // 2][1]]); return even


def clear(source, screen):
    """Takes away what the camera saw in the windows, and everything in the cab and above it. Returns the flat panes at the sides."""
    b = bmesh.new(); b.from_mesh(source.data)
    for way in (1, -1):
        for shape in SIDE:
            s = np.array(shape); mid = (s.min(0) + s.max(0)) / 2; half = np.ptp(s, 0) / 2 + .1; near = lambda f, g=1.15: (c := f.calc_center_median(), c.x * way > 2.2 and abs(c.y - mid[0]) < half[0] * g and abs(c.z - mid[1]) < half[1] * g)[1]
            for a, e in zip(s, np.roll(s, -1, 0)): d = e - a; own = [f for f in b.faces if near(f)]; bmesh.ops.bisect_plane(b, geom=[*own, *{x for f in own for x in f.edges}, *{v for f in own for v in f.verts}], plane_co=(0, *a), plane_no=(0, d[1], -d[0]), dist=1e-5)
            hit = [f for f in b.faces if near(f, 1.0)]; q = np.array([f.calc_center_median() for f in hit]); ok = inside(s, q[:, 1], q[:, 2]); bmesh.ops.delete(b, geom=[f for f, o in zip(hit, ok) if o], context='FACES')
    # The windscreen, along the lines of our own panes.
    rows = [(np.array([p.x for p, _ in screen]), np.array([p.y for p, _ in screen]))]
    for z, no in ((SCREEN[0], 1), (SCREEN[1], 1)): own = [f for f in b.faces if abs(f.calc_center_median().z - z) < .2 and f.calc_center_median().y < -9.3]; bmesh.ops.bisect_plane(b, geom=[*own, *{x for f in own for x in f.edges}, *{v for f in own for v in f.verts}], plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-5)
    for x in (-POST, POST): own = [f for f in b.faces if abs(f.calc_center_median().x - x) < .2 and f.calc_center_median().y < -9.6 and SCREEN[0] - .1 < f.calc_center_median().z < SCREEN[1] + .1]; bmesh.ops.bisect_plane(b, geom=[*own, *{e for f in own for e in f.edges}, *{v for f in own for v in f.verts}], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
    gone = []; skin = lambda x: np.interp(x, *rows[0])
    for f in b.faces:
        c = f.calc_center_median(); t = (c.z - SCREEN[0]) / (SCREEN[1] - SCREEN[0])
        if c.y > -3.7 and not (c.z > 6.17): continue
        back = PILLAR[0] + (PILLAR[1] - PILLAR[0]) * t
        if 0 < t < 1 and c.y < back + .07 and abs(c.x) > POST: gone.append(f); continue
        if c.z > 6.13 or (c.z > SCREEN[1] - .05 and c.y < -10.75): gone.append(f); continue
        # What is left of the seats, and the inside of the walls.
        if c.y < -4.35 and abs(c.x) < (2.93 if t > 0 else 2.76) and 2.55 < c.z < 5.72 and c.y > skin(c.x) + .34 + max(0, t) * .45: gone.append(f); continue
        if c.y < -4.35 and abs(c.x) < 2.45 and c.z >= 5.72 and c.y > -9.75: gone.append(f)
    print('cleared', len(gone)); bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(source.data); b.free()


def panes(screen):
    """All of its glass, and the rubber round it."""
    glass, seal = bmesh.new(), Own('seal', 'rubber'); mid = len(screen) // 2
    def tube(ring, r=.045):
        for u, v in zip(ring, ring[1:] + ring[:1]): seal.bar(u, v, r, n=8)
        for v in ring: bmesh.ops.create_icosphere(seal.b, subdivisions=1, radius=r * 1.02, matrix=Matrix.Translation(v))
    for part in (screen[:mid + 1], screen[mid:]):
        part = [(p.copy(), q.copy()) for p, q in part]; k = 0 if part[0][0].x > -1 and abs(part[0][0].x) < .5 else -1
        for v in part[k]: v.x += POST * (1 if part[len(part) // 2][0].x > 0 else -1)
        a, c = ([glass.verts.new(v) for v in r] for r in zip(*part)); [glass.faces.new((a[i], a[i + 1], c[i + 1], c[i])) for i in range(len(a) - 1)]; tube([p for p, _ in part] + [q for _, q in part[::-1]])
    for v, w in (screen[0], screen[-1]): out = Vector((.02 if v.x > 0 else -.02, .06, 0)); seal.bar(v + out - Vector((0, 0, .06)), w + out + Vector((0, 0, .08)), .105, n=10)
    for way in (1, -1):
        for shape in SIDE: ring = [Vector((way * (3.02 if z < 4.6 else 2.965), y, z)) for y, z in shape]; glass.faces.new([glass.verts.new(v) for v in ring]); tube(ring, .04)
    bmesh.ops.recalc_face_normals(glass, faces=glass.faces); bmesh.ops.triangulate(glass, faces=glass.faces); me = bpy.data.meshes.new('glass'); glass.to_mesh(me); glass.free(); me.shade_smooth(); m = bpy.data.materials.new('glass'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .3; me.materials.append(m)
    return link(bpy.data.objects.new('glass', me)), seal.done()


def cab(screen):
    """A roof, and what is under it: a floor, a dark wall behind, a dashboard, two seats in front and a bench."""
    top = [Vector((q.x * .985, q.y + .04, 6.02)) for _, q in screen]; back = [Vector((x, -3.92, 6.02)) for x in (2.93, -2.93)]; ring = top + (back if top[-1].x > 0 else back[::-1]); roof = Own('roof', 'red'); low = [roof.b.verts.new(v) for v in ring]; mid = [roof.b.verts.new(Vector((v.x * .955, -7 + (v.y + 7) * .965, 6.13))) for v in ring]; under = [roof.b.verts.new(v - Vector((0, 0, .28))) for v in ring]; n = len(ring)
    for a, c in ((under, low), (low, mid)): [roof.b.faces.new((a[i], a[(i + 1) % n], c[(i + 1) % n], c[i])) for i in range(n)]
    roof.b.faces.new(mid); roof.b.faces.new(under[::-1]); bmesh.ops.recalc_face_normals(roof.b, faces=roof.b.faces)
    room = Own('room', 'dark').box((-2.85, -10.25, 2.5), (2.85, -4.1, 2.62)).box((-2.85, -4.22, 2.6), (2.85, -4.1, 5.8)).box((-1.9, -10.40, 3.35), (1.9, -9.5, 3.98)).box((-2.72, -9.95, 3.3), (2.72, -9.4, 3.96)).box((-.75, -9.6, 2.6), (.75, -6.6, 3.95)).box((-2.85, -10.0, 5.68), (2.85, -4.1, 5.74)).box((1.0, -9.62, 3.8), (2.3, -9.3, 4.12)).done(round_=.05)
    seat = Own('seats', 'seat')
    for x in (1.7, -1.7): seat.box((x - .62, -8.55, 3.05), (x + .62, -7.35, 3.35)).box((x - .60, -7.45, 3.30), (x + .60, -7.18, 4.75))
    seat.box((-2.6, -5.35, 3.0), (2.6, -4.45, 3.35)).box((-2.6, -4.55, 3.3), (2.6, -4.28, 4.75))
    helm = Own('helm', 'rubber'); c, up = Vector((1.7, -8.98, 4.18)), Vector((0, .42, .90)).normalized(); turn = up.to_track_quat('Z', 'Y').to_matrix(); r = [c + turn @ Vector((.56 * math.cos(a), .56 * math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 25)]
    for a, e in zip(r, r[1:]): helm.bar(a, e, .042, n=8)
    for k in (2, 10, 18): helm.bar(c - up * .06, r[k], .035, n=6)
    helm.bar(c - up * .9, c, .06, n=8).bar(c - up * .1, c + up * .02, .13, n=12)
    wipe = Own('wipers', 'dark')
    for s in (1, -1): a, e = Vector((s * 2.2, -10.62, SCREEN[0] + .02)), Vector((s * .75, -10.52, 4.62)); wipe.bar(a, e, .026, n=6).bar(e + Vector((s * .62, -.0, -.36)), e + Vector((-s * .50, .03, .30)), .024, n=6).bar(a, a + Vector((0, .1, -.1)), .06, n=8)
    return [roof.done(), room, seat.done(round_=.07), helm.done(), wipe.done()]


def lamps():
    """What shines: headlamps, winkers, and on the roof two bars with spinning lamps under coloured domes."""
    out = []; bar = Own('bars', 'chrome'); base = Own('bar-feet', 'dark'); horn = Own('horns', 'chrome')
    for s in (1, -1):
        # Each stands a little back at its outer end, as on the real one.
        a, e = Vector((s * 1.38, -9.15, 6.30)), Vector((s * 2.72, -8.72, 6.30)); d = (e - a).normalized(); bar.bar(a - d * .1, e + d * .1, .13, n=14); [base.bar(v + Vector((0, 0, -.28)), v, .06, n=8) for v in (a.lerp(e, .3), a.lerp(e, .7))]
        for v in (a, e): bar.bar(v - Vector((0, 0, .02)), v + Vector((0, 0, .12)), .30, .28, n=24)
        # A horn next to it.
        h = Vector((s * 1.95, -9.55, 6.32)); line = ((-.05, .24), (.05, .20), (.16, .13), (.34, .085), (.62, .07), (.72, .10)); n = 20; ring = [[horn.b.verts.new(h + Vector((math.cos(t) * r, y, math.sin(t) * r))) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for y, r in line]; [horn.b.faces.new((ring[k][i], ring[k][(i + 1) % n], ring[k + 1][(i + 1) % n], ring[k + 1][i])) for k in range(len(line) - 1) for i in range(n)]; horn.b.faces.new(ring[-1]); base.bar(h + Vector((0, .4, -.26)), h + Vector((0, .4, 0)), .05, n=8)
    bmesh.ops.recalc_face_normals(horn.b, faces=horn.b.faces); out = [bar.done(), base.done(), horn.done()]
    mirror = Own('spinner', 'chrome').box((-.16, -.012, .02), (.16, .012, .34)).bar((0, 0, .0), (0, 0, .05), .10, n=12); return [*out, mirror.done()]


#: The spinning lamps: which colour, and where.
DOMES = {'blueL': (2.72, -8.72, 6.42), 'redL': (1.38, -9.15, 6.42), 'redR': (-1.38, -9.15, 6.42), 'blueR': (-2.72, -8.72, 6.42)}


def dome(at):
    def build(b):
        n = 24; line = ((0, .27), (.04, .27), (.26, .25), (.36, .21), (.42, .13), (.44, .0)); rings = [[b.verts.new(Vector(at) + Vector((math.cos(t) * r, math.sin(t) * r, z))) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for z, r in line[:-1]]; [b.faces.new((rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i])) for k in range(len(rings) - 1) for i in range(n)]; b.faces.new(rings[-1])
    return build


def wheel(source, c):
    """The upper half of one tyre, twice: below, the scan stood in the grass."""
    x, y, z = c.T; r = np.hypot(y - FRONT[0], z - FRONT[1]); half = take(source, (r < ROUND + .05) & (x < -2.15) & (x > -3.35) & (z > FRONT[1] - .4), 'wheel', 3200); crumbs(half, .4)
    b = bmesh.new(); b.from_mesh(half.data); p = Vector((0, *FRONT)); bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=p, plane_no=(0, 0, 1), clear_inner=True); other = bmesh.ops.duplicate(b, geom=[*b.verts, *b.edges, *b.faces])['geom']; bmesh.ops.rotate(b, cent=p, matrix=Matrix.Rotation(math.pi, 3, 'X'), verts=[v for v in other if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.012); b.to_mesh(half.data); b.free()
    # What touches the road, and what is behind it.
    t = Own('tyre', 'rubber'); n = 44; line = ((-2.98, 1.17), (-2.93, 1.25), (-2.84, 1.283), (-2.28, 1.283), (-2.18, 1.25), (-2.12, 1.1), (-2.12, .72), (-2.35, .70)); rings = [[t.b.verts.new((w, FRONT[0] + math.cos(a) * q * (1 - .012 * (k in (2, 3) and i % 2)), FRONT[1] + math.sin(a) * q * (1 - .012 * (k in (2, 3) and i % 2)))) for i, a in enumerate(np.linspace(0, 2 * math.pi, n, endpoint=False))] for k, (w, q) in enumerate(line)]; [t.b.faces.new((rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i])) for k in range(len(line) - 1) for i in range(n)]; t.b.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(t.b, faces=t.b.faces); return half, t.done()


def rungs(name):
    """One part of the ladder: two rails, rungs between them, and a handrail on struts at each side."""
    wide, back, tip, low, high = PARTS[name]; o = Own(name, 'alloy'); long = back - tip
    for s in (1, -1):
        x = s * wide; o.box((x - .055, tip, low - .13), (x + .055, back, low + .13)); [o.box((x - .10, tip, low + q - .02), (x + .10, back, low + q + .02)) for q in (-.12, .12)]; o.bar((x, tip + 1.5, high), (x, back - 1.6, high), .058, n=8).bar((x, tip + .1, low + .1), (x, tip + 1.5, high), .05, n=7).bar((x, back - .3, low + .1), (x, back - 1.6, high), .05, n=7); m = 11; at = np.linspace(tip + 1.5, back - 1.6, m + 1)
        for i, y in enumerate(at):
            o.bar((x, y, low + .1), (x, y, high), .040, n=6)
            if i < m: o.bar((x, y, low + .1), (x, at[i + 1], high), .034, n=6)
    for y in np.arange(tip + .35, back - .2, .76): o.bar((-wide, y, low), (wide, y, low), .044, n=7)
    if name == 'base':  # Thick plates where it is held.
        for s in (1, -1): o.plate([(12.3, 6.3), (12.3, 7.1), (11.2, 7.75), (9.4, 7.9), (5.9, 6.75), (5.9, 6.3)], s * wide - .05, s * wide + .05)
    return o.done()


def table():
    """The turntable: a ring to stand on, two brackets for the ladder, the drum with its rope, and the desk that everything is worked from."""
    y0, z0 = TABLE; ring = Own('ring', 'tread').bar((0, y0, z0), (0, y0, z0 + .26), 3.02, n=56); own = Own('brackets', 'red').box((-1.75, 9.4, z0 + .26), (1.75, 12.6, z0 + .52))
    for s in (1, -1): own.plate([(12.75, z0 + .5), (9.7, z0 + .5), (10.1, 6.25), (11.35, 7.35), (12.05, 7.35), (12.6, 6.6)], s * 1.24 - .06, s * 1.24 + .06)
    own.box((-2.42, 10.5, z0 + .26), (-1.62, 11.25, 7.85)); desk = Own('desk', 'steel').box((-2.44, 11.24, 6.95), (-1.60, 11.30, 7.7)).box((-2.46, 10.46, 7.82), (-1.58, 11.4, 7.9)); [desk.bar((x, 11.28, 7.05), (x, 11.55, 7.16), .025, n=6) for x in (-2.3, -2.1, -1.9)]
    drum = Own('drum', 'steel').bar((-1.0, 12.25, 6.55), (1.0, 12.25, 6.55), .36, n=24).bar((-1.06, 12.25, 6.55), (-.96, 12.25, 6.55), .52, n=24).bar((.96, 12.25, 6.55), (1.06, 12.25, 6.55), .52, n=24).pin(*HEEL, .11, -1.36, 1.36).pin(*RAM[0], .12, -1.62, -1.22).pin(*RAM[0], .12, 1.22, 1.62); rail = Own('rails', 'chrome')
    for a0, a1 in ((62, 118), (128, 176)):  # Handrails at its edge, for whoever rides on it.
        at = [Vector((2.86 * math.cos(math.radians(a)), y0 + 2.86 * math.sin(math.radians(a)), 0)) for a in np.linspace(a0, a1, 7)]
        for v, w in zip(at, at[1:]): [rail.bar(v + Vector((0, 0, h)), w + Vector((0, 0, h)), .035, n=6) for h in (6.9, 7.9)]
        for v in (at[0], at[3], at[6]): rail.bar(v + Vector((0, 0, z0 + .2)), v + Vector((0, 0, 7.92)), .038, n=6)
    return [ring.done(), own.done(round_=.02), desk.done(), drum.done(), rail.done()]


def rams():
    """The two rams that lift the ladder, along +z from their own pin."""
    long = math.dist(*RAM); barrel, rod = Own('lift-barrel', 'red'), Own('lift-rod', 'rod')
    for x in (-1.42, 1.42): barrel.bar((x, 0, 0), (x, 0, long * .88), .15, n=18).bar((x, 0, long * .80), (x, 0, long * .89), .18, n=18).bar((x - .17, 0, 0), (x + .17, 0, 0), .2, n=16); rod.bar((x, 0, -long * .86), (x, 0, 0), .085, n=14).bar((x - .36 * (1 if x > 0 else -1), 0, 0), (x + .12, 0, 0), .13, n=14)
    return barrel.done(), rod.done()


def cage():
    """What hangs at the tip: a floor, a low wall, a rail to hold on to, and the water gun on it."""
    y, z = TIP; w, back, front = .98, y - .32, y - 2.12; floor = Own('cage', 'tread').box((-w - .03, front - .03, z - .40), (w + .03, back, z - .32)); wall = Own('cage-wall', 'red'); lo, hi = z - .32, z + .30
    for a, b in (((-w, front, lo), (w, front + .04, hi)), ((-w, front, lo), (-w + .04, back, hi)), ((w - .04, front, lo), (w, back, hi)), ((-w, back - .04, lo), (-.5, back, hi)), ((.5, back - .04, lo), (w, back, hi))): wall.box(a, b)
    rail = Own('cage-rail', 'chrome'); top = z + .92; ring = [Vector(v) for v in ((-.52, back - .02, top), (-w + .02, back - .02, top), (-w + .02, front + .02, top), (w - .02, front + .02, top), (w - .02, back - .02, top), (.52, back - .02, top))]
    for a, b in zip(ring, ring[1:]): rail.bar(a, b, .042, n=10); rail.bar(a - Vector((0, 0, .32)), b - Vector((0, 0, .32)), .026, n=8)
    for v in ring: rail.bar(Vector((v.x, v.y, lo)), v, .036, n=10); bmesh.ops.create_icosphere(rail.b, subdivisions=2, radius=.044, matrix=Matrix.Translation(v))
    arm = Own('cage-arm', 'steel').pin(y, z - .1, .09, -.95, .95).box((-.86, back - .1, z - .36), (-.70, y + .1, z)).box((.70, back - .1, z - .36), (.86, y + .1, z)); g = GUN; foot = Own('gun-foot', 'steel').bar((g[0], g[1], top - .04), (g[0], g[1], g[2]), .045, n=12).bar((g[0], g[1], g[2] - .08), (g[0], g[1], g[2] - .02), .09, n=16)
    v = Vector(g); gun = Own('gun', 'brass').bar(v + Vector((0, .20, .05)), v + Vector((0, -.42, .05)), .052, .042, n=16).bar(v + Vector((0, -.42, .05)), v + Vector((0, -.58, .05)), .056, .066, n=16).bar(v + Vector((0, 0, -.04)), v + Vector((0, 0, .05)), .07, n=14).bar(v + Vector((-.13, .24, .08)), v + Vector((.13, .24, .08)), .022, n=8).bar(v + Vector((0, .16, .05)), v + Vector((0, .24, .08)), .022, n=8)
    sign = Own('cage-words', 'white').words('LADDER 5', (0, front - .008, z - .01), .34, .02); [sign.words('5', (a * (w + .008), (front + back) / 2, z - .01), .40, .02, Matrix.Rotation(a * math.pi / 2, 4, 'Z')) for a in (1, -1)]
    return [floor.done(), wall.done(round_=.015), rail.done(), arm.done(), foot.done(), gun.done(), sign.done()]


#: Where the water gun turns.
GUN = (0, TIP[0] - 2.10, TIP[1] + 1.08)


def legs():
    """A beam that slides out at the side, and a foot that comes down from its end. One of each; the app has four."""
    beam = Own('beam', 'steel').box((-2.4, -.20, -.20), (.0, .20, .20)).box((-.02, -.36, -.62), (.10, .36, .52)); leg = Own('leg', 'red').bar((-.30, 0, -.40), (-.30, 0, .50), .19, n=18).box((-.52, -.23, -.23), (-.02, .23, .23)); foot = Own('foot', 'rod').bar((-.30, 0, -.42), (-.30, 0, 1.3), .11, n=14); pad = Own('pad', 'steel').bar((-.30, 0, -.52), (-.30, 0, -.45), .26, n=24).bar((-.30, 0, -.45), (-.30, 0, -.36), .17, .12, n=18); return beam.done(round_=.02), leg.done(round_=.02), foot.done(), pad.done()


def outside():
    """What hangs on it: mirrors, a bell, what is under it, and what covers it on top."""
    m = Own('mirrors', 'chrome'); g = Own('mirror-glass', 'chrome')
    for s in (1, -1): m.box((s * 3.62 - .20, -9.32, 4.42), (s * 3.62 + .20, -9.20, 5.46)); m.bar((s * 2.98, -9.05, 5.52), (s * 3.62, -9.24, 5.52), .03, n=8).bar((s * 3.62, -9.24, 5.52), (s * 3.62, -9.24, 4.36), .03, n=8).bar((s * 3.62, -9.24, 4.36), (s * 3.0, -9.05, 4.30), .03, n=8); g.box((s * 3.62 - .17, -9.20, 4.46), (s * 3.62 + .17, -9.185, 5.42))
    under = Own('under', 'dark').box((-1.5, -10.2, 1.25), (1.5, 13.2, 1.75)).box((-2.3, -4.2, 1.6), (2.3, 6.9, 2.1)).pin(*FRONT, .2, -2.3, 2.3).pin(*REAR, .26, -2.2, 2.2).box((-2.0, -7.6, 1.7), (2.0, -4.4, 3.3)).box((-2.0, 6.9, 1.7), (2.0, 10.1, 3.6)).bar((0, 8.5, 1.8), (0, 8.5, 2.3), .5, n=20)
    deck = Own('deck', 'red').box((-2.85, 1.15, 5.18), (2.85, 13.35, 5.38)).box((-2.0, 7.2, 5.2), (2.0, 13.0, 5.62)); bell = Own('bell', 'brass'); n = 22; line = ((0, .02), (-.05, .10), (-.12, .13), (-.24, .15), (-.36, .20), (-.42, .27), (-.42, .24), (-.30, .16)); rings = [[bell.b.verts.new((BELL[0] + math.cos(t) * r, BELL[1] + math.sin(t) * r, BELL[2] + z)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)] for z, r in line]; [bell.b.faces.new((rings[k][i], rings[k][(i + 1) % n], rings[k + 1][(i + 1) % n], rings[k + 1][i])) for k in range(len(line) - 1) for i in range(n)]; bell.b.faces.new(rings[0][::-1]); bmesh.ops.create_icosphere(bell.b, subdivisions=2, radius=.055, matrix=Matrix.Translation((BELL[0], BELL[1], BELL[2] - .40))); bmesh.ops.recalc_face_normals(bell.b, faces=bell.b.faces)
    post = Own('bell-post', 'chrome').bar((BELL[0] - .36, BELL[1], 2.02), (BELL[0] - .36, BELL[1], BELL[2] + .02), .035, n=8).bar((BELL[0] + .36, BELL[1], 2.02), (BELL[0] + .36, BELL[1], BELL[2] + .02), .035, n=8).bar((BELL[0] - .36, BELL[1], BELL[2] + .02), (BELL[0] + .36, BELL[1], BELL[2] + .02), .035, n=8); lamp = Own('nose', 'chrome').bar((0, -10.62, 3.36), (0, -10.86, 3.36), .24, .26, n=26)
    return [m.done(round_=.03), g.done(), under.done(), deck.done(), bell.done(), post.done(), lamp.done()]


#: Its bell swings on the bumper.
BELL = (-2.05, -11.1, 2.78)


def wear(c, r, z, p, n, shade, mine):
    """It has been out in the rain: deep red, and wet. Bare metal shines, and a little of the road is on whatever is low."""
    grey = (c @ LUMA)[:, None]; sat = c.max(-1) - c.min(-1); full = np.clip(grey + (c - grey) * 1.45, .002, 1); paint = (~mine) & (c[:, 0] > 1.7 * c[:, 1]) & (c[:, 0] > .06); full[paint] *= np.array([1.02, .55, .60], np.float32); c = np.where(mine[:, None], c, full * .94); r = np.where(paint, .20 + .25 * step(grain(p, 1.1, 4, 5), .5, .8), r)
    x, y, h = p.T; old = ~mine & (y < -3.4) & (h > 3.8) & (np.minimum(c[:, 1], c[:, 2]) > c[:, 0] * 1.12); c = np.where(old[:, None], np.array([.16, .006, .006], np.float32), c); r = np.where(old, .5, r)  # What was left of its old panes goes with the frames.
    pale = ~mine & (sat < .20 * np.maximum(c.max(-1), .05) + .03) & (c.max(-1) > .14); bare = pale & (((y < -10.55) & (h < 2.12)) | ((y > -3.95) & (y < -2.35)) | (h < 2.02) | ((y > 13.2) & (h < 2.9))); z = np.where(bare, .85, z); r = np.where(bare, .30, r); c = np.where(bare[:, None], np.clip(c * 1.25 + .05, 0, .85), c)
    hub = ~mine & (np.hypot(y - FRONT[0], h - FRONT[1]) < .80) & (np.abs(x) > 2.2) & (c.max(-1) > .10); z = np.where(hub, .8, z); r = np.where(hub, .28, r); c = np.where(hub[:, None], np.clip(c * 1.5, 0, .85), c)
    low = step(h, 2.7, .8) * step(grain(p, 1.5, 5, 11), .42, .66) * .42; mud = np.array([.085, .062, .042], np.float32) * (.7 + .6 * grain(p, 12, 3, 6))[:, None]; return c * (1 - low[:, None]) + mud * low[:, None], r * (1 - low) + .75 * low, z * (1 - low)


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); s = straighten(whole('a-devine')); screen = windscreen(s); clear(s, screen); c, n = faces(s); x, y, z = c.T; side = np.abs(x); tyres = np.zeros(len(c), bool); b = bmesh.new(); b.from_mesh(s.data); tree = BVHTree.FromBMesh(b); b.free()
    for ay, az in (FRONT, REAR): tyres |= (np.hypot(y - ay, z - az) < ROUND + .09) & (z < 3.16)
    own = (z > 1.50) & ~tyres & ~((side < 1.9) & (z < 2.0) & (y > -10.4)); front = own & (y < -3.70) & (z < 6.2); shell = (side > 2.35) | (y < -9.9) | (y > -5.4); front &= shell
    back = own & (y >= -3.70) & (z < 5.60) & ((side > 1.25) | (y < .9) | (y > 12.3)) | (own & (y > 1.0) & (y < 7.35) & (z >= 5.45) & (z < 6.17) & (side > 1.75))
    tyre = wheel(s, c); parts = [tyre[0], *(take(s, k, name, most) for k, name, most in ((front, 'front', 13000), (back, 'back', 21000)))]
    for o in parts[1:]: mend(crumbs(o, .35), sides=60, most=2.2)
    glass, seal = panes(screen); lift = rams(); leg = legs(); movers = {k: rungs(k) for k in PARTS}; tab, basket, more, shine = table(), cage(), outside(), lamps(); spinner = shine.pop()
    face = tree.ray_cast(Vector((0, -14, 1.90)), Vector((0, 1, 0)), 6)[0]; sign = Own('front-words', 'red').words('POPALONG', (0, face.y - .015, 1.90), .23, .04).done()
    flat = [*lift, *leg, spinner]; [o.data.transform(Matrix.Translation((12 + i * 4, 0, 6))) for i, o in enumerate(flat)]
    everything = [*parts, tyre[1], seal, *cab(screen), *tab, *movers.values(), *basket, *more, *shine, sign, *flat]
    both = lambda lo, hi: [((min(a * 2.6, a * 3.5), lo[0], lo[1]), (max(a * 2.6, a * 3.5), hi[0], hi[1]), (0, a)) for a in (1, -1)]; ahead = lambda x0, x1, z0, z1: ((x0, -11, z0), (x1, -9.3, z1), (1, -1)); behind = lambda x0, x1, z0, z1: ((x0, 12.4, z0), (x1, 14.6, z1), (1, 1))
    names = [*both((-8.35, 5.60), (-4.5, 5.93)), *both((-6.25, 3.45), (-4.1, 3.90)), *both((-9.35, 2.70), (-8.2, 3.70)), *both((6.7, 3.42), (7.8, 3.76)), *both((12.0, 1.98), (13.75, 2.86)), ahead(-2.0, -.6, 5.72, 6.05), ahead(.8, 2.2, 5.72, 6.05), ahead(-.75, .85, 3.84, 4.02), ahead(-.75, .80, 2.95, 3.70), behind(-.80, .85, 4.80, 5.14), behind(-.2, .85, 2.1, 2.62)]
    gold, white = (.62, .40, .09), (.70, .69, .64); words = [*(w for a in (1, -1) for w in (('POPALONG', (a * 3.0, -6.4, 5.765), .23, (0, a), gold), ('LADDER 5', (a * 3.1, -5.15, 3.68), .27, (0, a), gold), ('5', (a * 3.1, -8.75, 3.2), .72, (0, a), gold), ('5', (a * 3.1, 12.9, 2.42), .62, (0, a), white))), ('LADDER 5', (0, 13.4, 4.97), .24, (1, 1), gold), ('BEEP 4', (.33, 14.0, 2.36), .22, (1, 1), (.9, .85, .3))]
    o, called = dress(s, everything, SIZE, WORK, LOOKS, names, words, wear, reach=.06); p = apart(o, called); bpy.data.objects.remove(s)
    for i, name in enumerate(called[-len(flat):]): p[name].data.transform(Matrix.Translation((-12 - i * 4, 0, -6)))
    to = Matrix.Scale(K, 4) @ Matrix.Translation((0, -MID, -FLOOR)); scale = Matrix.Scale(K, 4); at = lambda q, x_=0: (x_, *q); body = group('body-joint', (0, MID, FLOOR), [p[k] for k in ('front', 'back', 'seal', 'roof', 'room', 'seats', 'helm', 'wipers', 'mirrors', 'mirror-glass', 'under', 'deck', 'bell-post', 'nose', 'bars', 'bar-feet', 'horns', 'front-words')] + [glass], to)
    # What shines has materials of its own.
    shining = [coloured('bulb', (1, .95, .85), light(tree, .03, *[(s_ * m, 2.41, .19, .125, 6) for s_ in (1, -1) for m in (1.51, 1.94)])), coloured('amber', (1, .45, .05), light(tree, .03, *[(s_ * 1.81, 3.58, .27, .11, 4) for s_ in (1, -1)])), coloured('stop', (1, .03, .02), light(tree, .03, *[(s_ * 1.81, 3.13, .21, .21, 2) for s_ in (1, -1)], *[(s_ * .62, 2.27, .15, .15, 2) for s_ in (1, -1)])), coloured('front-lamp', (.8, .8, .76), light(tree, .03, (0, 3.36, .2, .2, 2)))]
    for q in shining: q.data.transform(to); q.parent = body
    for k, q in DOMES.items(): d = coloured(k[:-1] + '.' + k[-1], (.01, .05, .75) if 'blue' in k else (.75, .012, .01), dome(q), .42, .05); d.data.transform(to); d.parent = body; e = link(bpy.data.objects.new(f'spin-{k}', None)); e.parent = body; e.location = to @ Vector(q); g = link(p['spinner'].copy()); g.data.transform(scale) if k == 'blueL' else None; g.parent = e; g.matrix_local = Matrix.Identity(4)
    bpy.data.objects.remove(p['spinner']); group('bell-joint', BELL, [p['bell']], to, body); turn = group('table-joint', at(TABLE), [p[k] for k in ('ring', 'brackets', 'desk', 'drum', 'rails')], to, body); lad = group('ladder-joint', at(HEEL), [p['base']], to, turn); mid = group('mid-joint', at(HEEL), [p['mid']], to, lad); fly = group('fly-joint', at(HEEL), [p['fly']], to, mid); cag = group('cage-joint', at(TIP), [p[k] for k in ('cage', 'cage-wall', 'cage-rail', 'cage-arm', 'gun-foot', 'cage-words')], to, fly); group('gun-joint', GUN, [p['gun']], to, cag); roots = [body]
    for k, (ly, lz) in LEGS.items():
        for s_, w in ((1, 'L'), (-1, 'R')):
            e = link(bpy.data.objects.new(f'{k}{w}', None)); e.parent = body; e.location = to @ Vector((s_ * 3.04, ly, lz)); f = link(bpy.data.objects.new(f'{k}{w}-foot', None)); f.parent = e
            for part, on in (('beam', e), ('leg', e), ('foot', f), ('pad', f)): q = link(p[part].copy()); q.name = f'{k}{w}-{part}'; q.parent = on; q.matrix_local = Matrix.Translation((s_ * .02 * K, 0, 0)) @ scale @ Matrix.Rotation(0 if s_ > 0 else math.pi, 4, 'Z')
    for part in ('beam', 'leg', 'foot', 'pad'): bpy.data.objects.remove(p[part])
    w = Vector((-2.62, *FRONT))
    for k in ('wheel', 'tyre'): p[k].data.transform(scale @ Matrix.Translation(-w))
    for name, (ay, az), s_ in (('wheelFR', FRONT, -1), ('wheelFL', FRONT, 1), ('wheelBR', REAR, -1), ('wheelBL', REAR, 1)):
        e = link(bpy.data.objects.new(name, None)); e.location = to @ Vector((s_ * 2.62, ay, az)); roots.append(e)
        for k in ('wheel', 'tyre'): q = link(p[k].copy()); q.name = f'{name}-{k}'; q.parent = e; q.matrix_local = Matrix.Rotation(math.pi if s_ > 0 else 0, 4, 'Z')
        if name[5] == 'B': q = link(p['tyre'].copy()); q.name = f'{name}-inner'; q.parent = e; q.matrix_local = Matrix.Translation((-s_ * .93 * K, 0, 0)) @ Matrix.Rotation(math.pi if s_ > 0 else 0, 4, 'Z')
    for k in ('wheel', 'tyre'): bpy.data.objects.remove(p[k])
    roots += [group('lift-ram', (0, 0, 0), [p['lift-barrel']], scale), group('lift-rod-joint', (0, 0, 0), [p['lift-rod']], scale)]; write(roots, OUT)
    show = lambda q, x_=0: [round(v, 3) for v in to @ Vector((x_, *q))]; print('PLACES', {'front': show(FRONT, 2.62), 'rear': show(REAR, 2.62), 'round': round(ROUND * K, 3), 'table': show(TABLE), 'heel': show(HEEL), 'ram': [show(q) for q in RAM], 'tip': show(TIP), 'gun': [round(v, 3) for v in to @ Vector(GUN)], 'seat': show((-7.9, 3.35), 1.7), 'helm': show((-8.98, 4.18), 1.7), 'domes': {k: [round(v, 3) for v in to @ Vector(q)] for k, q in DOMES.items()}})


main()
