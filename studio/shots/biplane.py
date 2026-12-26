"""The plane that says goodbye: python3 studio/shots/biplane.py <out.glb> [size of its sheet] [--look=picture.png]
Two wings of cloth over wooden ribs, wires between them, and an engine with seven cylinders. It is nobody's plane but ours. In metres; its nose looks towards -y,
it lies level, its wheels touch the ground at the origin, and its tail would hang in the air. The propeller is not here: the app draws what is left of it when it turns."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from paint import Own, grain, group, loft, mixed, neat, painted, piece, step, turned, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = next((int(a) for a in sys.argv[2:] if a.isdigit()), 2048)
#: The middle of the propeller, the hinges, the wheels, the wheel at its tail, and where the pilot sits. src/film/Biplane.ts has them too.
HUB, FLAP, TILT, STEER, WHEEL, HEEL, SEAT = (0, -1.80, 1.38), (3.02, .30, 2.70), (0, 4.24, 1.52), (0, 4.36, 1.80), (.86, 0, .36), (0, 4.10, .86), (0, 1.12, 1.42)
RIB = .32
BLUE, CREAM, RED, WOOD = (np.array(c, np.float32) for c in ((.030, .185, .37), (.76, .68, .50), (.50, .030, .016), (.30, .135, .045)))
#: How the body goes: how far back, lowest, highest, half as wide, how square.
BODY = ((-1.02, .86, 1.90, .52, 2.0), (-.80, .83, 1.94, .53, 2.1), (-.30, .79, 1.985, .52, 2.5), (.30, .78, 2.00, .495, 2.8), (.80, .79, 2.00, .475, 2.9), (1.20, .81, 1.99, .455, 2.9), (1.60, .84, 2.02, .42, 2.8), (2.10, .90, 1.93, .36, 2.6), (2.80, 1.02, 1.80, .265, 2.4), (3.50, 1.15, 1.70, .165, 2.3), (4.10, 1.27, 1.63, .080, 2.2), (4.42, 1.35, 1.58, .030, 2.0))


def aerofoil(t):
    """The top and the bottom of a wing, `t` of the way from its front to its back, as shares of how deep it is."""
    thick = 5 * .115 * (.2969 * np.sqrt(t) - .126 * t - .3516 * t ** 2 + .2843 * t ** 3 - .1015 * t ** 4); bend = .16 * t * (1 - t); return bend + thick, bend - thick


def wing(name, x0, x1, nose, deep, rise_, ribs=RIB, cut=(0, 1), tip=0.0, thin=1.0, up=None, n=15):
    """Cloth over ribs, from x0 to x1: `nose(x)`, `deep(x)` and `rise_(x)` say where it begins, how far it goes back and how high it is. Between two ribs the cloth hangs a little."""
    xs = np.unique(np.round(np.concatenate([np.arange(x0, x1, ribs / 4), [x1], x1 - tip * np.array((.03, .09, .18, .3, .45, .65)) if tip else []]), 4)); xs = xs[(xs >= x0) & (xs <= x1)]; a, b = cut; t = a + (b - a) * (1 - np.cos(np.linspace(0, math.pi / 2 if b == 1 else 1.4, n))) / (1 - math.cos(math.pi / 2 if b == 1 else 1.4)); rings = []
    for x in xs:
        k = math.sqrt(max(0, 1 - ((x - (x1 - tip)) / tip) ** 2)) if tip and x > x1 - tip else 1; k = max(k, .04); c, y0 = deep(x) * k, nose(x) + deep(x) * (1 - k) * .42; hang = .022 * thin * math.sin(math.pi * (x / ribs % 1)) ** 2; hi, lo = aerofoil(t); s = 4 * (t * (1 - t)); hi, lo = hi * thin - hang * s * .5, lo * thin + hang * s * .35
        # At its back a wire holds the cloth: it is pulled in between the ribs.
        back = 1 - .012 * math.sin(math.pi * (x / ribs % 1)) * (b == 1); top = [(x, y0 + c * q * (back if q > .9 else 1), rise_(x) + c * h) for q, h in zip(t[::-1], hi[::-1])]; low = [(x, y0 + c * q * (back if q > .9 else 1), rise_(x) + c * h) for q, h in zip(t, lo)]; rings.append(top + low[1:] if a == 0 else top + low)
    return loft(name, 'cloth', rings)


def mirrored(o, name):
    m = o.data.copy(); m.transform(Matrix.Diagonal((-1, 1, 1, 1))); m.flip_normals(); q = link(bpy.data.objects.new(name, m)); q['look'] = o['look']; return q


def strut(own, a, b, long=.085, thick=.030, n=12):
    """A piece of wood that air slips past."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); f = Vector((0, 1, 0)); f = (f - d * f.dot(d)).normalized(); s = d.cross(f); ring = [(math.cos(q), math.sin(q) * (1.25 if math.cos(q) < 0 else 1)) for q in np.linspace(0, 2 * math.pi, n, endpoint=False)]; rows = []
    for t in np.linspace(0, 1, 7): k = .55 + .45 * math.sin(math.pi * min(1, max(0, t * 1.0 + .0))) ** .5 if 0 < t < 1 else .55; rows.append([own.b.verts.new(a + (b - a) * t + f * u * long / 2 * k + s * v * thick / 2 * k) for u, v in ring])
    [own.b.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i])) for p, q in zip(rows, rows[1:]) for i in range(n)]; own.b.faces.new(rows[0]); own.b.faces.new(rows[-1]); return own


def build():
    parts, both = [], []
    # Its body. The hole for the pilot is cut into the top.
    n = 56; q = np.linspace(-math.pi / 2, 1.5 * math.pi, n, endpoint=False); rows = np.array(BODY); ys = np.unique(np.concatenate([np.linspace(-1.02, 4.42, 62), [.78, 1.42]])); rings = []
    for y in ys:
        lo, hi, w, e = (np.interp(y, rows[:, 0], rows[:, k]) for k in range(1, 5)); lo, hi, w = (float(np.interp(y, *(lambda p: (p, np.interp(p, rows[:, 0], rows[:, k])))(np.linspace(y - .15, y + .15, 9)))) * 0 + float(np.mean(np.interp(np.linspace(y - .16, y + .16, 9), rows[:, 0], rows[:, k]))) for k in (1, 2, 3)); c, s = np.cos(q), np.sin(q); rings.append([(w * np.sign(a) * abs(a) ** (2 / e), y, (lo + hi) / 2 + (hi - lo) / 2 * np.sign(b) * abs(b) ** (2 / e)) for a, b in zip(c, s)])
    body = loft('body', 'body', rings); import bmesh; b = bmesh.new(); b.from_mesh(body.data); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if all(.55 < v.co.y < 1.65 and v.co.z > 1.72 for v in e.verts)], cuts=3, use_grid_fill=True); hole = lambda v: ((v.y - 1.10) / .40) ** 2 + (v.x / .335) ** 2
    bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().z > 1.72 and hole(f.calc_center_median()) < 1], context='FACES'); edge = [v for v in b.verts if any(e.is_boundary for e in v.link_edges) and v.co.z > 1.7]
    for v in edge: k = 1 / math.sqrt(hole(v.co)); v.co.x *= k; v.co.y = 1.10 + (v.co.y - 1.10) * k
    b.to_mesh(body.data); b.free(); parts.append(body); height = lambda x, y: 1.50 + (2.0 - 1.50) * (1 - min(1, abs(x) / .475) ** 2.9) ** (1 / 2.9) + (.012 if y > 1.3 else 0)
    rim = Own('rim', 'leather'); a = np.linspace(0, 2 * math.pi, 40, endpoint=False); line = [Vector((.335 * math.cos(t), 1.10 + .40 * math.sin(t), height(.335 * math.cos(t), 1.10 + .40 * math.sin(t)) - .006)) for t in a]; rs = []
    for i, p in enumerate(line): d = (line[(i + 1) % 40] - line[i - 1]).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); u = s.cross(d); rs.append([rim.b.verts.new(p + (s * math.cos(g) + u * math.sin(g)) * .026) for g in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
    [rim.b.faces.new((rs[i][j], rs[i][(j + 1) % 10], rs[(i + 1) % 40][(j + 1) % 10], rs[(i + 1) % 40][j])) for i in range(40) for j in range(10)]; parts.append(neat(rim))
    # What one sees through the hole.
    room = Own('room', 'dark').box((-.36, .60, .92), (.36, 1.56, .95)).box((-.34, 1.52, .92), (.34, 1.56, 1.92)).box((-.34, .62, .92), (.34, .64, 1.92)).box((-.39, .60, .92), (-.375, 1.60, 1.74)).box((.375, .60, .92), (.39, 1.60, 1.74)); parts.append(neat(room)); chair = Own('chair', 'leather').box((-.26, 1.02, 1.10), (.26, 1.40, 1.30)).box((-.26, 1.38, 1.2), (.26, 1.46, 1.86)); parts.append(neat(chair, round_=.03)); board = Own('board', 'wood').box((-.31, .72, 1.66), (.31, .75, 1.93)); parts.append(neat(board)); dials = Own('dials', 'dial'); [dials.bar((x, .752, z), (x, .765, z), .042, n=20) for x, z in ((-.22, 1.82), (-.11, 1.84), (0, 1.85), (.11, 1.84), (.22, 1.82), (0, 1.74))]; parts.append(neat(dials)); stick = Own('stick', 'steel').bar((0, .92, .95), (0, .96, 1.62), .014, n=10); turned(stick, [(0, -.05), (.024, -.045), (.026, .02), (.018, .05), (0, .055)], (0, .962, 1.65), (0, .06, 1), 14); parts.append(neat(stick))
    # A padded rest behind the head of the pilot, and the frame of a small window in front.
    rest = Own('rest', 'leather'); turned(rest, [(0, -.02), (.12, -.01), (.13, .03), (.09, .07), (0, .08)], (0, 1.62, 2.10), (0, -1, .25), 24); parts.append(neat(rest)); fair = loft('fair', 'body', [[(w * math.cos(t), y, 1.93 + h * math.sin(t)) for t in np.linspace(0, math.pi, 20)] + [(-w * .9, y, 1.86), (w * .9, y, 1.86)] for y, w, h in ((1.60, .17, .27), (1.8, .18, .265), (2.2, .15, .20), (2.7, .09, .08), (3.0, .03, -.02))]); parts.append(fair)
    # The engine: a ring round seven cylinders with fins, pipes to them, and the case in the middle.
    ring = Own('ring', 'bright'); line = [(.560, -.30), (.592, -.36), (.622, -.385), (.652, -.36), (.672, -.28), (.676, -.10), (.665, .12), (.640, .30), (.632, .30), (.655, .10), (.664, -.10), (.655, -.26), (.62, -.30)]; turned(ring, [(r, h) for r, h in line], (0, -1.36, 1.38), (0, 1, 0), 72, True); parts.append(neat(ring)); case = Own('case', 'cast'); turned(case, [(0, -.02), (.09, -.02), (.10, .02), (.16, .10), (.235, .16), (.25, .22), (.25, .40), (.235, .46), (.235, .62), (0, .62)], (0, -1.76, 1.38), (0, 1, 0), 40); parts.append(neat(case)); plate = Own('plate', 'bright'); turned(plate, [(0, .0), (.50, 0), (.515, .03), (0, .06)], (0, -1.08, 1.38), (0, 1, 0), 48); parts.append(neat(plate)); cyl, pipes, plugs = Own('cylinders', 'fins'), Own('pipes', 'steel'), Own('plugs', 'brass')
    for i in range(7):
        a = math.pi / 2 + i * 2 * math.pi / 7; r = Vector((math.cos(a), 0, math.sin(a))); s = Vector((-math.sin(a), 0, math.cos(a))); c = Vector((0, -1.43, 1.38)); line = [(.085, .22)]
        for k in range(13): h = .255 + k * .021; line += [(.092, h), (.128 - .0012 * k, h + .002), (.128 - .0012 * k, h + .009), (.092, h + .011)]
        turned(cyl, [*line, (.10, .54), (.105, .60), (.07, .625), (0, .625)], c, r, 24); [pipes.bar(c + r * .20 + Vector((0, -.12, 0)) + s * w, c + r * .585 + Vector((0, -.085, 0)) + s * w * 1.5, .011, n=8) for w in (-.045, .045)]; [turned(plugs, [(0, -.03), (.016, -.03), (.016, .02), (.007, .03), (.007, .06), (0, .06)], c + r * .50 + Vector((0, -.10, 0)) + s * w, (w * 6, -1, .0), 8) for w in (-.07, .07)]; pipes.bar(c + r * .57 + Vector((0, .08, 0)), c + r * .46 + Vector((0, .26, 0)), .028, n=12)
    parts += [neat(cyl), neat(pipes), neat(plugs)]; collar = Own('collar', 'burnt'); turned(collar, [(.43, -.045), (.475, -.03), (.49, .0), (.475, .03), (.43, .045), (.40, .0)], (0, -1.15, 1.38), (0, 1, 0), 56, True); [collar.bar(a, b, .048, n=16) for a, b in (((.30, -1.12, .99), (.40, -.75, .80)), ((.40, -.75, .80), (.42, -.10, .74)))]; parts.append(neat(collar)); cone = Own('cone', 'brass'); turned(cone, [(0, -.20), (.045, -.185), (.085, -.13), (.11, -.05), (.118, .02), (0, .02)], HUB, (0, 1, 0), 40); parts.append(neat(cone))
    # Wings. The upper one stands further forward, and has flaps at its back.
    y_up, y_low, c_up, c_low = -1.02, -.42, 1.32, 1.24; z_up = lambda x: 2.70 + .035 * x; z_low = lambda x: .93 + .055 * x; flap = (2.24, 3.84)
    both.append(wing('upA', 0, flap[0], lambda x: y_up, lambda x: c_up, z_up)); both.append(wing('upB', flap[0] + .001, flap[1], lambda x: y_up, lambda x: c_up, z_up, cut=(0, .765))); both.append(wing('upC', flap[1] + .001, 4.40, lambda x: y_up, lambda x: c_up, z_up, tip=.56)); both.append(wing('flap', flap[0] + .012, flap[1] - .012, lambda x: y_up, lambda x: c_up, z_up, cut=(.772, 1), n=7)); both.append(wing('low', .42, 3.86, lambda x: y_low, lambda x: c_low, z_low, tip=.52))
    # Its tail: thin frames with cloth over them.
    both.append(wing('stab', .03, 1.42, lambda x: 3.52 + .22 * (x / 1.42) ** 2, lambda x: .70 - .22 * (x / 1.42) ** 2, lambda x: 1.52, thin=.42, tip=.0, ribs=.24, n=8)); both.append(wing('lift', .07, 1.46, lambda x: 4.26, lambda x: .52 - .06 * x, lambda x: 1.52, thin=.36, tip=.40, ribs=.24, n=8))
    def upright(name, z0, z1, nose, deep, tip): o = wing(name, z0, z1, nose, deep, lambda x: 0, thin=.38, tip=tip, ribs=.24, n=8); o.data.transform(Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))); return o
    parts += [upright('fin', 1.56, 2.30, lambda z: 3.50 + .72 * ((z - 1.56) / .74) ** 1.5, lambda z: max(.05, .84 - .72 * ((z - 1.56) / .74) ** 1.5), .0), upright('rudder', 1.22, 2.52, lambda z: 4.38 - (.20 * max(0, (z - 2.18) / .34)) , lambda z: .62 - .26 * ((z - 1.72) / .72) ** 2 + .20 * max(0, (z - 2.18) / .34), .34)]
    # Struts, wires and legs.
    wood, wires = Own('struts', 'wood'), Own('wires', 'steel'); w = lambda a, b, r=.0042: wires.bar(a, b, r, n=5); front, back = lambda c: .20 * c, lambda c: .66 * c; yu, yl = (lambda t: y_up + t * c_up), (lambda t: y_low + t * c_low); x = 2.98; A, B, C, D = Vector((x, yu(.18), z_up(x) - .01)), Vector((x, yu(.66), z_up(x) - .01)), Vector((x, yl(.18), z_low(x) + .05)), Vector((x, yl(.66), z_low(x) + .05)); strut(wood, C, A); strut(wood, D, B); strut(wood, C, B, .06, .024)
    for t, yb, zb in ((.18, -.72, 1.86), (.66, -.02, 1.93)): strut(wood, (.36, yb, zb), (.62, yu(t), z_up(.62) - .01), .07, .028)
    strut(wood, (.36, -.72, 1.86), (.62, yu(.66), z_up(.62) - .01), .05, .02); fuse = lambda y, z: Vector((.47, y, z)); [w(fuse(yl(t), .86) + Vector((0, 0, .03)), (x, yu(t), z_up(x) - .02)) for t in (.18, .21, .66)]; [w(Vector((.62, yu(t), z_up(.62) - .02)), (x, yl(t), z_low(x) + .05)) for t in (.18, .66)]; [w(a, b) for a, b in (((.03, 4.02, 2.10), (1.22, 4.05, 1.54)), ((.03, 3.98, 1.30), (1.22, 4.05, 1.50)), ((.10, 3.7, 1.2), (.9, 3.8, 1.50)))]
    leg = Own('legs', 'body'); hub = Vector(WHEEL); strut(leg, (.36, -.36, .84), hub + Vector((-.10, 0, .02)), .11, .040); strut(leg, (.36, .52, .82), hub + Vector((-.10, 0, .02)), .09, .034); axle = Own('axle', 'steel').bar(hub + Vector((-.14, 0, 0)), hub + Vector((.09, 0, 0)), .030, n=14); strut(leg, hub + Vector((-.10, -.02, .04)), (0, -.02, .50), .09, .032); both += [neat(wood), neat(wires), neat(leg), neat(axle)]
    tyre, disc = Own('tyre', 'rubber'), Own('disc', 'wheel'); r, h = .36, .235; line = [(h, -.075), (h + .03, -.088), (r - .05, -.088), (r - .018, -.070), (r - .004, -.040), (r, -.014), (r, .014), (r - .004, .040), (r - .018, .070), (r - .05, .088), (h + .03, .088), (h, .075)]; turned(tyre, line, WHEEL, (1, 0, 0), 48, True); turned(disc, [(h + .004, -.074), (.12, -.115), (.045, -.125), (0, -.125)], WHEEL, (1, 0, 0), 36); turned(disc, [(h + .004, .074), (.12, .105), (.045, .125), (.03, .15), (0, .15)], WHEEL, (1, 0, 0), 36); both += [neat(tyre), neat(disc)]
    heel = Own('heel', 'rubber'); turned(heel, [(.05, -.03), (.10, -.032), (.115, -.012), (.115, .012), (.10, .032), (.05, .03)], (HEEL[0], HEEL[1], HEEL[2] + .115), (1, 0, 0), 24, True); fork = Own('fork', 'steel').bar((.0, 3.72, 1.16), (.045, 4.10, .975), .016, n=8).bar((.0, 3.72, 1.16), (-.045, 4.10, .975), .016, n=8).bar((-.05, 4.10, .975), (.05, 4.10, .975), .016, n=8).bar((0, 4.02, 1.32), (0, 4.09, 1.05), .014, n=8); parts += [neat(heel), neat(fork)]
    # Small things: a tube that feels the wind, steps, and the cap of the tank in the upper wing.
    tube = Own('tube', 'steel').bar((3.4, yl(.05), z_low(3.4) + .02), (3.4, yl(-.22), z_low(3.4) + .0), .008, n=8); cap = Own('cap', 'brass'); turned(cap, [(.05, -.02), (.052, .015), (.04, .03), (0, .034)], (.0, yu(.42), z_up(0) + .118), (0, 0, 1), 24); step_ = Own('step', 'steel').bar((.44, .98, .88), (.62, .98, .74), .012, n=8).bar((.60, .90, .74), (.60, 1.06, .74), .013, n=8); parts += [neat(tube), neat(cap), neat(step_)]
    return parts, both


def brush(names, k, p, n, a):
    """All its colours."""
    x, y, z = p.T; side = np.abs(x); m = len(p); c, r, metal, h = np.zeros((m, 3), np.float32), np.full(m, .5, np.float32), np.zeros(m, np.float32), np.zeros(m, np.float32); of = lambda *w: np.isin(k, [i for i, q in enumerate(names) if q.rstrip('RL') in w or q in w]); looks = {'leather': ((.115, .040, .016), .55, 0), 'dark': ((.055, .050, .042), .8, 0), 'dial': ((.55, .53, .46), .25, 0), 'steel': ((.42, .42, .43), .32, .9), 'bright': ((.80, .80, .81), .17, 1), 'cast': ((.13, .135, .14), .5, .6), 'fins': ((.070, .070, .072), .5, .5), 'brass': ((.74, .50, .20), .22, 1), 'burnt': ((.23, .16, .11), .42, .9), 'rubber': ((.022, .021, .020), .75, 0), 'wood': (WOOD, .22, 0), 'wheel': (CREAM, .34, 0)}
    for i, q in enumerate(names):
        look = LOOK[q]
        if look in looks: t = k == i; c[t], r[t], metal[t] = looks[look]
    big, small, fine = grain(p, 1.4, 4, 21), grain(p, 18, 4, 22), grain(p, 70, 3, 23); soft = lambda d, w=.004: np.clip(d / w + .5, 0, 1)
    # Cloth: cream, with blue rays from the middle of the upper wing, and stripes below. Every rib shows, with the tape and the stitches over it.
    cloth = of('upA', 'upB', 'upC', 'flap', 'low', 'stab', 'lift', 'fin', 'rudder'); wide = of('upA', 'upB', 'upC', 'flap', 'low'); tail = of('stab', 'lift'); fin = of('fin', 'rudder'); t = cloth; c[t] = CREAM; r[t] = .40
    top = of('upA', 'upB', 'upC', 'flap') & (n[:, 2] > 0); ray = np.arctan2(side, -(y - .95) + .0) / .1963; d = np.abs((ray % 2) - 1) - .5; q = soft(-d * np.hypot(side, y - .95) * .1963) * top * step(side, .30, .32); c = mixed(c, BLUE, q); under = wide & (n[:, 2] <= 0); q = soft(.36 - np.abs((side - .55) % 1.28 - .64)) * under * (side > .5); c = mixed(c, BLUE, q); lowtop = of('low') & (n[:, 2] > 0); q = soft(side - 3.05) * lowtop; c = mixed(c, BLUE, q); q = soft(.055 - np.abs(side - 2.93)) * lowtop; c = mixed(c, RED, q); q = soft(side - .98) * tail; c = mixed(c, BLUE, q); band = np.abs(((z - 1.30) % .30) - .15) - .075; q = soft(-band) * of('rudder'); c = mixed(c, BLUE, q); q = of('fin').astype(np.float32); c = mixed(c, BLUE, q)
    lead = np.where(of('low'), y + .42, y + 1.02); q = soft(.05 - lead) * wide * step(side, .3, .4); c = mixed(c, BLUE, q)
    pitch = np.where(tail | fin, .24, RIB); along = np.where(fin, z, side); d = (along / pitch - np.round(along / pitch)) * pitch; tape = soft(.021 - np.abs(d), .003) * cloth; s = np.where(fin, y, y); knot = np.exp(-(d / .0045) ** 2) * np.exp(-((s / .055 - np.round(s / .055)) * .055 / .008) ** 2) * cloth; h += .00055 * tape + .0011 * knot; c *= (1 + .035 * tape - .10 * knot)[:, None]; r += .06 * tape; h += .00010 * (np.sin(s * 6.283 / .0032) * np.sin(along * 6.283 / .0032)) * cloth + .0012 * (grain(p, 3.5, 2, 5) - .5) * cloth
    # The body is of sheet metal in front, and of cloth over long rods behind the pilot. A cream flash runs along it.
    body = of('body', 'fair', 'legs'); c[body] = BLUE; r[body] = .33; skin = of('body'); mid = 1.40 + .035 * (y + 1.0); wave = .165 - .032 * (y + 1.0); nose = step(y, -1.04, -.90); d = np.abs(z - mid + .10 * step(y, .9, -.6)) - np.maximum(wave, .012); q = soft(-d) * skin * (np.abs(n[:, 0]) > .3); c = mixed(c, CREAM, q); q = soft(.012 - np.abs(d - .030)) * skin * (np.abs(n[:, 0]) > .3) * (y < 3.6); c = mixed(c, RED, q); q = soft(-.84 - y) * skin; c = mixed(c, (.74, .74, .75), q); metal = np.maximum(metal, q); r = r * (1 - q) + .24 * q
    seam = np.zeros(m, np.float32)
    for e in (-.84, -.30, .32, .74, 1.62): seam = np.maximum(seam, np.exp(-((y - e) / .0032) ** 2) * skin)
    for e in (1.02, 1.74): seam = np.maximum(seam, np.exp(-((z - e) / .0032) ** 2) * skin * (y < 1.62) * (np.abs(n[:, 0]) > .5))
    dots = np.zeros(m, np.float32)
    for e in (-.84, -.30, .32, .74, 1.62): u = np.where(np.abs(n[:, 0]) > .6, z, side + 5); dots = np.maximum(dots, np.exp(-(((np.abs(y - e) - .020) / .0052) ** 2 + ((u / .042 - np.round(u / .042)) * .042 / .0052) ** 2)) * skin)
    h += -.0014 * seam + .0009 * dots; rods = np.where(skin & (y > 1.64), np.exp(-(((np.arctan2(z - 1.45, side) / .42) - np.round(np.arctan2(z - 1.45, side) / .42)) * 6) ** 2), 0); h += .004 * rods
    # Varnish on the struts, with the grain of ash below it.
    t = of('struts', 'board'); g = grain(p * np.array([26, 26, 1.6]), 1.0, 4, 41); c[t] = WOOD * (.62 + .85 * g[t, None]); r[t] = .20 + .10 * small[t]
    t = of('ring', 'plate'); h[t] += .0004 * (grain(p, 30, 3, 6)[t] - .5); t = of('disc'); q = soft(.012 - np.abs(np.hypot(y - WHEEL[1], z - WHEEL[2]) - .19)) * t; c = mixed(c, RED, q)
    # Years of evenings like this one: dust, a little oil behind the engine, and mud under the wings.
    outside = cloth | body; dirt = .30 * seam + .45 * step(y, .8, -.8) * step(z, 1.05, .82) * step(grain(p * np.array([1, .25, 1]), 7, 4, 9), .42, .75) * skin + .14 * outside * step(big, .45, .75) + .20 * under * step(side, 1.5, .3) * step(small, .45, .7) + .5 * (1 - step(a, .1, .55)) * ~of('wires'); soot = skin * step(y, -.3, .1) * step(y, 2.6, .3) * step(z, 1.05, .82) * step(x, .1, .3) * step(grain(p * np.array([1, .2, 1]), 6, 4, 8), .25, .7) * .5; dirt = np.clip(dirt, 0, .8); c = mixed(c, (.060, .048, .034), dirt); c = mixed(c, (.016, .015, .015), soot); r = np.clip(r + .30 * dirt + .4 * soot + .10 * (small - .5) + .05 * (fine - .5), .06, 1); t = of('tyre', 'heel'); q = step(grain(p, 11, 4, 42), .35, .7) * .5 * t; c = mixed(c, (.20, .165, .12), q); c *= (1 + .10 * (big - .5) + .06 * (small - .5))[:, None] * (.42 + .58 * a)[:, None]; return c.astype(np.float32), r.astype(np.float32), metal.astype(np.float32), h.astype(np.float32)


def main():
    global LOOK
    start(); parts, both = build(); twins = []
    for o in both: q = mirrored(o, f'{o.name}R'); o.name = f'{o.name}L'; twins += [o, q]
    parts += twins; LOOK = {o.name: o['look'] for o in parts}; p = painted(parts, SIZE, OUT.parent / 'biplane', brush); glass = bpy.data.materials.new('glass'); glass.use_nodes = True; q = glass.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .3
    a = np.linspace(-1.15, 1.15, 25); rows = [[(.30 * s * math.sin(t), .74 + y - .30 * s * math.cos(t) * .55 + .12, z - (.10 if z < 2 else 0) * abs(math.sin(t)) ** 3) for t in a] for y, z, s in ((-.02, 1.985, 1.0), (.06, 2.10, .96), (.13, 2.22, .88), (.16, 2.255, .80))]; f = [(i * 25 + j, i * 25 + j + 1, (i + 1) * 25 + j + 1, (i + 1) * 25 + j) for i in range(3) for j in range(24)]; shield = piece('shield', 'glass', [v for r in rows for v in r], f); shield.data.materials.append(glass); shield.data.shade_smooth()
    to = Matrix.Identity(4); moving = {'flapL', 'flapR', 'liftL', 'liftR', 'rudder', 'tyreL', 'tyreR', 'discL', 'discR', 'cone'}; root = group('plane-joint', (0, 0, 0), [q for k, q in p.items() if k not in moving] + [shield], to); mirror_ = lambda v: (-v[0], v[1], v[2])
    for name, at, own in (('flap-left', FLAP, ['flapL']), ('flap-right', mirror_(FLAP), ['flapR']), ('tilt-joint', TILT, ['liftL', 'liftR']), ('steer-joint', STEER, ['rudder']), ('wheel-left', WHEEL, ['tyreL', 'discL']), ('wheel-right', mirror_(WHEEL), ['tyreR', 'discR']), ('hub-joint', HUB, ['cone'])): group(name, at, [p[k] for k in own], to, root)
    write([root], OUT); look = next((a[7:] for a in sys.argv if a.startswith('--look=')), None)
    if look: show(look)


def show(path):
    """How it looks in the evening, from two sides."""
    from kit import sunlight, view, shoot, plane, painted as plain  # noqa: F811
    from lab import film, glow, negative, print_
    import airfield as A
    A.heaven(next(a[6:] for a in sys.argv if a.startswith('--sky='))); sunlight(A.SUN, A.HIGH, 9.5, (1, .60, .30)); plane('ground', -60, 60, -60, 90, plain('grass', (.09, .11, .03), .95), 0); root = bpy.data.objects['plane-joint']; pics = []
    for i, (at, turn, tilt) in enumerate((((.2, 12.5, 0), -40, 11.2), ((0, 13.5, 1.9), 150, 0))): root.location = at; root.rotation_euler = (math.radians(-tilt), 0, math.radians(turn)); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'CAMERA']; view((0, 0, 1.5), top=17, bottom=-8, width=1100, height=640); shoot(f'{path}-{i}.exr', 40); pics.append(film(glow(negative(f'{path}-{i}.exr')[0]), 1.0, 1.12))
    print_(path, np.concatenate(pics, 0))


main()
