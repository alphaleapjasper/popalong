"""What hangs below the balloon: python3 studio/shots/basket.py <out.glb> [size of its sheet] [--look=picture.png --sky=evening.exr]
A basket woven out of willow, with leather round its edge, four rods, and two burners on a frame. In metres; its floor is at the origin. The balloon itself is made in src/film/Balloon.ts."""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import start  # noqa: E402
from paint import Own, grain, group, loft, mixed, neat, painted, step, turned, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = next((int(a) for a in sys.argv[2:] if a.isdigit()), 1024)
#: Half as wide, how high, how high the frame with the burners is, and how thick a strand is.
HALF, HIGH, FRAME, STRAND = .72, 1.08, 2.38, .026


def square(r, soft=.16, n=80, z=0.0):
    """A square with round corners, half as wide as `r`."""
    out = []
    for t in np.linspace(0, 8, n, endpoint=False):
        side, u = int(t // 2), t % 2 - 1; p = np.array((r, u * r)); q = np.maximum(np.abs(p) - (r - soft), 0); d = np.hypot(*q); p = np.sign(p) * np.minimum(np.abs(p), r - soft) + (np.sign(p) * q / d * soft if d > 1e-9 else 0); a = side * math.pi / 2; out.append((p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a), z))
    return out


def build():
    parts = []; zs = np.linspace(0, HIGH, 12); parts.append(loft('outside', 'willow', [square(HALF * (.95 + .05 * min(1, z / .3) + .015 * math.sin(z * 2.6)), z=z) for z in zs], False)); parts.append(loft('inside', 'willow', [square(HALF * .94, z=z) for z in zs[::-1]], False)); floor = Own('floor', 'wood').box((-HALF * .93, -HALF * .93, -.03), (HALF * .93, HALF * .93, .02)); [floor.box((x - .04, -HALF * .9, -.08), (x + .04, HALF * .9, -.03)) for x in (-.45, 0, .45)]; parts.append(neat(floor))
    rim = Own('rim', 'leather'); line = np.array(square(HALF * .97, z=HIGH)); n = len(line); rings = []
    for i, p in enumerate(line): d = Vector(line[(i + 1) % n] - line[i - 1]).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); rings.append([rim.b.verts.new(Vector(p) + (s * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * .046) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
    [rim.b.faces.new((rings[i][j], rings[i][(j + 1) % 12], rings[(i + 1) % n][(j + 1) % 12], rings[(i + 1) % n][j])) for i in range(n) for j in range(12)]; parts.append(neat(rim)); skirt = Own('skirt', 'leather'); a, b = np.array(square(HALF * .965, z=.015)), np.array(square(HALF * .985, z=.13)); u, v = [skirt.b.verts.new(tuple(q * (1.012, 1.012, 1))) for q in a], [skirt.b.verts.new(tuple(q * (1.012, 1.012, 1))) for q in b]; [skirt.b.faces.new((u[i], u[(i + 1) % n], v[(i + 1) % n], v[i])) for i in range(n)]; parts.append(neat(skirt))
    pad, rope, steel, bright = Own('pads', 'leather'), Own('ropes', 'rope'), Own('frame', 'steel'), Own('burners', 'bright'); c = HALF * .90; t = .46
    for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1)): pad.bar((c * x, c * y, HIGH - .1), (t * x, t * y, FRAME), .036, n=14); [rope.bar((q[0] * c * 1.13 * 1.0, q[1] * c * 1.13, .1), (q[0] * c * 1.12, q[1] * c * 1.12, HIGH - .02), .009, n=6) for q in ((x, y * .82), (x * .82, y))]
    for a, b in (((t, t), (t, -t)), ((t, -t), (-t, -t)), ((-t, -t), (-t, t)), ((-t, t), (t, t))): steel.bar((*a, FRAME), (*b, FRAME), .022, n=12)
    steel.bar((-t, 0, FRAME), (t, 0, FRAME), .020, n=12).bar((0, -t, FRAME), (0, t, FRAME), .016, n=10)
    for x in (-.17, .17):
        turned(steel, [(0, -.20), (.05, -.19), (.055, -.05), (.12, 0), (.135, .02), (.0, .02)], (x, 0, FRAME), (0, 0, 1), 28); turned(bright, [(.13, .02), (.150, .06), (.156, .34), (.150, .40), (.144, .40), (.148, .32), (.140, .08), (.12, .05)], (x, 0, FRAME), (0, 0, 1), 32, True)
        for k in range(7): z = FRAME + .10 + k * .038; turned(bright, [(.128 + .008 * math.cos(q), .008 * math.sin(q)) for q in np.linspace(0, 6.283, 6, endpoint=False)], (x, 0, z), (0, 0, 1), 28, True)
        steel.bar((x, 0, FRAME - .18), (x * .6, 0, FRAME - .36), .012, n=8); turned(steel, [(0, -.03), (.05, -.025), (.05, .025), (0, .03)], (x * .6, .0, FRAME - .37), (0, 1, 0), 16)
    tanks = Own('tanks', 'tank'); [turned(tanks, [(0, 0), (.13, .01), (.145, .06), (.145, .55), (.12, .64), (.05, .68), (.05, .74), (0, .74)], (x * .50, y * .50, .02), (0, 0, 1), 28) for x, y in ((1, 1), (-1, 1))]; [rope.bar((.46 * x, .46 * y, FRAME + .02), (1.02 * x, 1.02 * y, 4.30), .016, n=6) for x, y in ((1, 1), (1, -1), (-1, 1), (-1, -1))]; [parts.append(neat(q)) for q in (pad, rope, steel, bright, tanks)]; return parts


def brush(names, k, p, n, a):
    x, y, z = p.T; m = len(p); c, r, metal, h = np.zeros((m, 3), np.float32), np.full(m, .6, np.float32), np.zeros(m, np.float32), np.zeros(m, np.float32); looks = {'willow': ((.34, .175, .062), .62, 0), 'leather': ((.135, .048, .018), .5, 0), 'wood': ((.20, .12, .06), .7, 0), 'rope': ((.46, .38, .26), .85, 0), 'steel': ((.34, .34, .35), .35, .9), 'bright': ((.72, .72, .73), .22, 1), 'tank': ((.50, .49, .46), .35, .7)}
    for i, q in enumerate(names): t = k == i; c[t], r[t], metal[t] = looks[LOOK[q]]
    # Woven: strands go over one stake and under the next, and every row the other way round.
    t = np.isin(k, [i for i, q in enumerate(names) if LOOK[q] == 'willow']); u = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), y, x) ; row = np.floor(z / STRAND); v = (z / STRAND - row - .5) * 2; stake = u / .085; over = np.cos(math.pi * (stake + row)); strand = np.sqrt(np.clip(1 - v * v, 0, 1)) * (.55 + .45 * over); post = np.sqrt(np.clip(1 - ((stake - np.round(stake)) / .16) ** 2, 0, 1)) * .75; top = np.maximum(strand, post * (over < .2)); h[t] = .009 * top[t]; tone = np.sin(row * 12.9898 + np.floor(stake / 9) * 4.1) * .5 + .5; c[t] *= ((.55 + .75 * tone) * (.25 + .75 * np.clip(top, 0, 1)))[t, None]; band = t & (np.abs(z - .60) < STRAND * 4); c[band] *= (1.25, .62, .42)
    big, small = grain(p, 3, 4, 2), grain(p, 30, 4, 3); dirt = np.clip(.35 * step(z, .3, 0) * step(big, .3, .7) + .5 * (1 - step(a, .1, .6)), 0, .8); c = mixed(c, (.07, .05, .03), dirt); r = np.clip(r + .12 * (small - .5) + .2 * dirt, .1, 1); w = np.isin(k, [i for i, q in enumerate(names) if LOOK[q] == 'leather']); h[w] += .0012 * small[w]; c *= ((.8 + .4 * small) * (.35 + .65 * a))[:, None]; return c.astype(np.float32), r.astype(np.float32), metal.astype(np.float32), h.astype(np.float32)


start(); PARTS = build(); LOOK = {o.name: o['look'] for o in PARTS}; done = painted(PARTS, SIZE, OUT.parent / 'basket', brush, reach=.4); group('basket-joint', (0, 0, 0), [*done.values()], Matrix.Identity(4)); write([bpy.data.objects['basket-joint']], OUT); look = next((a[7:] for a in sys.argv if a.startswith('--look=')), None)
if look:
    from kit import shoot, sunlight, view
    from lab import film, glow, negative, print_
    import airfield as A
    A.heaven(next(a[6:] for a in sys.argv if a.startswith('--sky='))); sunlight(A.SUN, A.HIGH, 9.5, (1, .60, .30)); bpy.data.objects['basket-joint'].location = (0, 5, 0); view((0, 0, 1.5), top=17, bottom=-19, width=700, height=640); shoot(look + '.exr', 40); print_(look, film(glow(negative(look + '.exr')[0]), 1, 1.12))
