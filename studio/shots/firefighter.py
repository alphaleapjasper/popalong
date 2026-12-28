"""A firefighter, ready to go: the clothes of turnout.py, with everything that is sewn, screwed and strapped to them, a helmet with a golden visor,
and rubber boots to step into. Underneath is astronaut Pip: her head, her bones and the way she moves.
python3 studio/shots/firefighter.py <pip, unpacked .glb> <folder with turnout.npz> <out.glb> [--look]"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

PIP, MADE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); WORK = MADE / 'maps'; WORK.mkdir(parents=True, exist_ok=True); N = int(os.environ.get('SIZE', 2048))
#: What something is made of. The number is baked, so that the brush knows.
CLOTH, SOCK, PANEL, KNEE, METAL, COLLAR, PLASTIC, RUBBER, LINING, STRAP, BAND, KNIT, SIGN = range(13)
#: Where the bright bands are: how high on the body, as shares of its height, and how wide.
BANDS = {'body': ((.655, .0215), (.522, .0215)), 'leg': ((.178, .0185), (.122, .0185)), 'arm': ((.62, .10), (1.50, .10))}
ramp = lambda x: np.clip(x, 0, 1)
step = lambda x: ramp(x) ** 2 * (3 - 2 * ramp(x))


def points(o): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def tell(o, name, a):
    """Every point of a mesh knows three numbers by this name."""
    m = o.data; q = m.attributes.get(name) or m.attributes.new(name, 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.broadcast_to(np.asarray(a, np.float32), (len(m.vertices), 3)).astype(np.float32).ravel())


def ask(o, name): q = o.data.attributes[name]; a = np.empty(len(o.data.vertices) * 3, np.float32); q.data.foreach_get('vector', a); return a.reshape(-1, 3)


def made(name, v, f):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f]); m.validate(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); m.shade_smooth(); return o


def sheet(rows, cols, loop=False): return [(i * cols + j, i * cols + (j + 1) % cols, (i + 1) * cols + (j + 1) % cols, (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols if loop else cols - 1)]


class Body:
    """The clothes, as they fell. Things can be laid on them, and asked which bones they follow there."""

    def __init__(self):
        k = np.load(MADE / 'turnout.npz'); self.bones = [str(b) for b in k['bones']]; self.w, self.was, self.n = k['w'], k['was'], k['n']; d = k['d']; self.f = k['f']
        self.v = k['v'] + d
        for sx in (1, -1):  # The legs are cut wide at the bottom, so that boots fit in.
            on = (self.v[:, 0] * sx > 0) & (self.was[:, 1] > .054) & (self.v[:, 2] < .30); mid = np.median(self.v[on, :2], 0); out = self.v[on, :2] - mid; self.v[on, :2] += out / np.linalg.norm(out, axis=1, keepdims=True) * (.012 * step((.30 - self.v[on, 2]) / .15))[:, None]
        # Over her shoulders and her back the coat is stiff and lined. It has a few wide folds there, and no small ones.
        v = self.v; _, one, to = np.unique(np.round(v * 1e5).astype(int), axis=0, return_index=True, return_inverse=True); to = to.ravel(); x = v[one]; e = np.unique(np.sort(np.concatenate([np.stack([to[self.f[:, k]], to[np.roll(self.f, -1, 1)[:, k]]], 1) for k in range(self.f.shape[1])]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; many = np.maximum(np.bincount(e.ravel(), minlength=len(x)), 1)[:, None]; before = x.copy()
        calm = step((x[:, 2] - 1.12) / .10) * step((.215 - np.abs(x[:, 0])) / .05); calm = (calm * (.25 + .75 * np.maximum(step((x[:, 2] - 1.27) / .05), step(x[:, 1] / .05))))[:, None]
        for k in range(120): s = np.zeros_like(x); np.add.at(s, e[:, 0], x[e[:, 1]]); np.add.at(s, e[:, 1], x[e[:, 0]]); x = x + (s / many - x) * calm * (.60 if k % 2 == 0 else -.57)
        self.v = x[to]; print('calmed', np.abs(x - before).max().round(4))
        self.tree = BVHTree.FromPolygons([tuple(p) for p in self.v], [tuple(q) for q in self.f.tolist()])

    def near(self, v):
        """The three numbers of the nearest point, and what it follows."""
        out = np.zeros(len(v), int)
        for i, p in enumerate(v): _, _, f, _ = self.tree.find_nearest(Vector(p)); q = self.f[f]; out[i] = q[np.linalg.norm(self.v[q] - p, axis=1).argmin()]
        return out

    def follow(self, v):
        out = np.zeros((len(v), self.w.shape[1]), np.float32)
        for i, p in enumerate(v): hit, _, f, _ = self.tree.find_nearest(Vector(p)); q = self.f[f]; d = 1 / (np.linalg.norm(self.v[q] - np.array(hit), axis=1) + 1e-3); out[i] = (self.w[q] * d[:, None]).sum(0) / d.sum()
        return out


def elbow(w, bones, along, on, side):
    """Whatever there is on an arm bends in the same way at its elbow, or it would come apart there."""
    k = step((along - .72) / .62) * on; most = step((along - .50) / .22) * on; own = np.zeros_like(w); a, b = bones.index(f'{side} UpperArm'), bones.index(f'{side} Forearm'); own[:, a], own[:, b] = 1 - k, k; most = most[:, None]; return w * (1 - most) + own * most


def arm_of(body, v, goal):
    """How far along an arm something is: 0 at the shoulder, 1 at the elbow, 2 at the wrist."""
    out = np.zeros(len(v))
    for s in 'LR':
        a, b, c = (goal[f'{s} {q}'] for q in ('UpperArm', 'Forearm', 'Hand')); on = v[:, 0] * (1 if s == 'L' else -1) > 0
        t0 = ((v - a) @ (b - a)) / ((b - a) @ (b - a)); t1 = ((v - b) @ (c - b)) / ((c - b) @ (c - b)); out[on] = np.where(t1 > 0, 1 + t1, np.minimum(t0, 1))[on]
    return out


def panel(body, name, at, wide, high, deep, kind, aim=(0, 1, 0), up=(0, 0, 1), corner=.18, puff=.35, fine=.0085, stiff=.6, bend=None):
    """Something flat that was sewn on: it lies on the cloth, wherever that is, and has an edge as thick as it is."""
    aim, up = np.array(aim, float), np.array(up, float); aim /= np.linalg.norm(aim); side = np.cross(aim, up); side /= np.linalg.norm(side); up = np.cross(side, aim); a, b = max(4, int(wide / fine)), max(4, int(high / fine))
    U, W = np.meshgrid(np.r_[-1, np.linspace(-1, 1, a), 1], np.r_[-1, np.linspace(-1, 1, b), 1]); r, c = U.shape; rim = np.zeros((r, c), bool); rim[[0, -1]] = True; rim[:, [0, -1]] = True
    # Its corners are round.
    k = corner; x, y = np.abs(U), np.abs(W) ; q = min(wide, high) * k; ex, ey = np.maximum(x * wide / 2 - (wide / 2 - q), 0), np.maximum(y * high / 2 - (high / 2 - q), 0); r_ = np.hypot(ex, ey); far = np.where(r_ > 1e-9, np.minimum(1, q / np.maximum(np.maximum(ex, ey), 1e-9) * np.maximum(ex, ey) / np.maximum(r_, 1e-9)), 1)
    X, Y = np.sign(U) * (np.minimum(x * wide / 2, wide / 2 - q) + ex * far), np.sign(W) * (np.minimum(y * high / 2, high / 2 - q) + ey * far); at = np.array(at, float); depth = np.zeros((r, c)); aims = np.broadcast_to(aim, (r, c, 3)).copy(); start = at + side * X[..., None] + up * Y[..., None] - aim * .3
    if bend is not None:  # It goes round a leg or her chest: every part of it looks at the middle of that.
        middle, far = np.array([*bend[:2], at[2]]), bend[2]; turn = X / far; aims = aim * np.cos(turn)[..., None] - side * np.sin(turn)[..., None]; start = middle + up * Y[..., None] - aims * (far + .2)
    for i in range(r):
        for j in range(c):
            hit = body.tree.ray_cast(Vector(start[i, j]), Vector(aims[i, j])); depth[i, j] = hit[3] if hit[0] is not None else np.nan
    bad = np.isnan(depth) | (depth > np.nanmedian(depth) + .06); depth[bad] = np.nanmedian(depth[~bad]); depth = cv2.GaussianBlur(cv2.medianBlur(depth.astype(np.float32), 5), (0, 0), .8).astype(float); flat = depth.copy()
    for _ in range(int(30 * stiff)): g = np.pad(flat, 1, mode='edge'); flat = np.minimum(depth, .5 * flat + .125 * (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]))
    edge = np.minimum((1 - np.abs(U)) * wide / 2, (1 - np.abs(W)) * high / 2); lift = np.where(rim, -.004, deep * (.72 + .28 * np.minimum(edge / .004, 1)) + deep * puff * np.minimum(edge / .03, 1) ** .7); v = start + aims * (np.where(rim, depth + .010, flat) - np.where(rim, 0, lift))[..., None]
    o = made(name, v.reshape(-1, 3), sheet(r, c)); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if sum(f.normal.dot(Vector(aim)) * f.calc_area() for f in m.faces) > 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(o.data); m.free(); tell(o, 'what', np.stack([np.full(r * c, kind / 10), np.clip(edge.ravel() / .03, 0, 1), np.zeros(r * c)], 1)); tell(o, 'was', np.stack([X.ravel(), Y.ravel(), np.full(r * c, 9.)], 1)); return o


def block(name, at, size, kind, turn=None, bevel=.003, seg=2):
    m = bmesh.new(); bmesh.ops.create_cube(m, size=1); bmesh.ops.scale(m, vec=size, verts=m.verts); bmesh.ops.bevel(m, geom=m.edges, offset=min(bevel, min(size) * .45), segments=seg, affect='EDGES'); me = bpy.data.meshes.new(name); m.to_mesh(me); m.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.transform((turn or Matrix.Identity(4)).to_4x4()); me.transform(Matrix.Translation(at)); tell(o, 'what', (kind / 10, 1, 0)); tell(o, 'was', (0, 0, 9)); return o


def tube(name, line, r, kind, sides=8, flat=1.0):
    line = np.array(line, float); t = np.gradient(line, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; e = np.cross(t, np.where(np.abs(t[:, 2:3]) < .9, [[0, 0, 1.]], [[0, 1., 0]])); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(t, e); a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    v = line[:, None] + r * (np.cos(a)[None, :, None] * e[:, None] + flat * np.sin(a)[None, :, None] * g[:, None]); o = made(name, v.reshape(-1, 3), sheet(len(line), sides, True) + [tuple(range(sides))[::-1], tuple(len(line) * sides - sides + i for i in range(sides))]); tell(o, 'what', (kind / 10, 1, 0)); tell(o, 'was', (0, 0, 9)); return o


def surface(body, x, z, y0=-.4, aim=(0, 1, 0)): h = body.tree.ray_cast(Vector((x, y0, z)), Vector(aim)); return np.array(h[0])


def collar(body, goal):
    """It stands up round her neck, two layers with a soft edge, open at the front where the flap closes it."""
    rng = np.random.default_rng(4); A = np.linspace(math.radians(-90 + 6), math.radians(270 - 3), 74); mid = np.array([0, .034]); prof = [(0, -.004), (.3, 0), (.62, .002), (.88, .0035), (1, .0030), (1.035, .0004), (1.0, -.0024), (.86, -.0036), (.5, -.0050), (.12, -.0075)]; v, e = [], []
    wob = np.interp(np.linspace(0, 1, 74), np.linspace(0, 1, 9), rng.normal(0, .0055, 9))
    for a, w in zip(A, wob):
        back = .5 + .5 * math.sin(a); high = .084 + .012 * back + w * .8; close = np.clip(min(a - A[0], A[-1] - a) / .35, 0, 1)
        for h, out in prof:
            rx, ry = .112 - .034 * h + .017 * h * h, .098 - .026 * h + .018 * h * h * (1 - .5 * back); z = 1.352 + .024 * back + high * h * (.70 + .30 * close ** .6); v.append((mid[0] + (rx + out + w) * math.cos(a), mid[1] + (ry + out + w) * math.sin(a), z)); e.append((COLLAR / 10, np.clip(min(1.03 - h, 1) * high / .03, 0, 1), 0))
    f = sheet(len(A), len(prof), True); n = len(prof); f += [tuple(range(n)), tuple(len(A) * n - n + i for i in range(n))[::-1]]; o = made('collar', v, f); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.recalc_face_normals(m, faces=m.faces); m.to_mesh(o.data); m.free(); tell(o, 'what', e); tell(o, 'was', np.stack([np.repeat(A, n) * .11, np.tile([p[0] * .08 for p in prof], len(A)), np.full(len(v), 9.)], 1)); return o


class Limb:
    """How far the cloth is from a line through its middle, all the way round: what goes round a limb is made with this."""

    def __init__(self, body, a, b, h0, h1, rows=60, n=96, most=.30):
        a, b = np.array(a, float), np.array(b, float); self.a, self.d = a, b - a; self.long = np.linalg.norm(self.d); t = self.d / self.long; u = np.cross(t, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(t, u); self.n, self.A = n, np.linspace(0, 2 * math.pi, n, endpoint=False); self.ways = np.cos(self.A)[:, None] * u + np.sin(self.A)[:, None] * w; self.hs = np.linspace(h0, h1, rows); R = np.full((rows, n), np.nan); C = np.zeros((rows, 3))
        for i, h in enumerate(self.hs):
            c = a + self.d * h
            for _ in range(3):  # The cloth is not in the middle of the bones.
                hit = np.array([(lambda q: np.array(q[0]) if q[0] is not None else c)(body.tree.ray_cast(Vector(c), Vector(k), most)) for k in self.ways]); ok = np.linalg.norm(hit - c, axis=1) > 1e-6
                if ok.any(): m = (hit[ok].max(0) + hit[ok].min(0)) / 2 - c; c = c + m - t * (m @ t)
            C[i] = c
        for _ in range(8): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
        for i in range(rows):
            for j, k in enumerate(self.ways): q = body.tree.ray_cast(Vector(C[i]), Vector(k), most); R[i, j] = np.nan if q[0] is None else np.linalg.norm(np.array(q[0]) - C[i])
        R = np.where(np.isnan(R), np.nanmedian(R, axis=1, keepdims=True), R); self.R, self.C = R, C

    def far(self, h, calm=0):
        """The distances at a height, and how the line goes there. `calm` is how many centimetres up and down it asks for its size."""
        i = np.interp(h, self.hs, np.arange(len(self.hs))); a, k = int(i), i - int(i); b = min(a + 1, len(self.hs) - 1); return self.R[a] * (1 - k) + self.R[b] * k, self.C[a] * (1 - k) + self.C[b] * k

    def place(self, h, r): return self.far(h)[1] + self.ways * np.asarray(r)[:, None]


def most(a, k=2): return np.max([np.roll(a, i) for i in range(-k, k + 1)], 0)


def around(a, r): k = np.exp(-(np.arange(-24, 25) / max(r, .01)) ** 2); k /= k.sum(); return np.convolve(np.r_[a[-24:], a, a[:24]], k, 'same')[24:-24]


def lofted(name, rows, kind, across, round_=None, kinds=None, way=(0, 0, 1)):
    """A piece that goes all the way round something. `across` says for every row how many metres it is from its edge."""
    n = len(rows[0]); o = made(name, np.concatenate(rows), sheet(len(rows), n, True)); long = np.linalg.norm(np.diff(np.r_[rows[0], rows[0][:1]], axis=0), axis=1).sum() if round_ is None else round_; u = np.tile(np.linspace(0, long, n, endpoint=False), len(rows)); w = np.repeat(across, n); k = np.repeat(kinds, n) if kinds is not None else np.full(len(u), kind)
    m = bmesh.new(); m.from_mesh(o.data); m.normal_update(); mids = [Vector(np.mean(r, 0)) for r in rows]
    if sum(f.normal.dot(f.calc_center_median() - mids[f.index // n]) * f.calc_area() for f in m.faces if f.index // n < len(rows) * .55) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(o.data); m.free(); tell(o, 'what', np.stack([k / 10, np.clip(np.abs(w) / .03, 0, 1), np.repeat(np.clip(np.abs(across) / max(np.abs(across)), 0, 1), n) if kind == BAND else np.zeros(len(u))], 1)); tell(o, 'was', np.stack([u, w, np.full(len(u), 9.)], 1)); o['way'] = [float(q) for q in way]; return o


def band(limb, name, h, half, out=.0020):
    """A bright band, sewn round a limb. It has a thickness, and its edges are straight."""
    k = half / limb.long; rows, across = [], []
    for t, up in ((-1.0, -.004), (-1.0, .35), (-.97, 1), (-.75, 1), (-.5, 1), (-.25, 1), (0, 1), (.25, 1), (.5, 1), (.75, 1), (.97, 1), (1.0, .35), (1.0, -.004)):
        r = np.maximum.reduce([limb.far(h + k * t + q * .005 / limb.long)[0] for q in (-1.4, -.7, 0, .7, 1.4)]); r = np.maximum(around(most(r), 1.6), r); rows.append(limb.place(h + k * t, r + out * up if up > 0 else r + up)); across.append(half * t)
    return lofted(name, rows, BAND, across, way=limb.d / limb.long)


def hem(limb, name, h0, h1, out, wave, seed, least=0., grow=.4, deep=.045, kind=CLOTH, stack=0., wait=0.):
    """The end of a sleeve, a leg or a coat: it hangs free below `h0`, falls in soft waves, is folded back at its edge, and dark inside."""
    g = np.random.default_rng(seed); n = limb.n; free = sum(g.uniform(.4, 1) / k ** .5 * np.sin(limb.A * k + g.uniform(0, 6.28)) for k in (2, 3, 5, 7, 9)); free /= np.abs(free).max(); turn = sum(g.uniform(.6, 1.4) * np.sin(limb.A * k + g.uniform(0, 6.28)) for k in (1, 2, 3)); tuck = sum(g.uniform(.3, 1) * np.sin(limb.A * k + g.uniform(0, 6.28)) for k in (6, 11, 14)); tuck /= np.abs(tuck).max(); long = abs(h1 - h0) * limb.long; count = max(8, int(long / .0055)); rows, across = [], []; base = around(limb.far(h0)[0], 1.5); full = around(np.maximum.reduce([limb.far(q)[0] for q in np.linspace(h0, h1, 9)]), 4)
    def size(t):  # noqa: E306
        own, t = limb.far(h0 + (h1 - h0) * t)[0], max(t - wait, 0) / (1 - wait); s = step(t / .55); r = np.maximum(around(most(own, 1), .8), own) * (1 - s) + (full * (1 - grow) + full.mean() * grow) * s; return np.maximum(r + out * step(t / .35) + wave * s * free + wave * .30 * tuck * step(t * 2) * (1 - .6 * t) + stack * np.sin(t * 14 + turn) * step(t * 5) * step((1 - t) * 3) * (.6 + .4 * free), least * step(t / .3))
    rows.append(limb.place(h0, size(0.) - .005)); across.append(long)
    for i in range(count + 1): t = i / count; rows.append(limb.place(h0 + (h1 - h0) * t, size(t) + .0018 + .0016 * step((t - 1 + .020 / long) / (.004 / long)))); across.append(long * (1 - t) + .0001)
    end = size(1.); k = 1 / limb.long * np.sign(h1 - h0)
    kinds = [kind] * len(rows)
    for down, r in ((.0022, .0020), (.0030, -.0008), (.0020, -.0036), (-.002, -.0046), (-.016, -.0062), (-deep, -.012)): rows.append(limb.place(h1 + down * k, end + r)); across.append(-.0005); kinds.append(kind if len(kinds) < count + 6 else LINING)
    return lofted(name, rows, kind, across, kinds=kinds, way=limb.d / limb.long)


def around_her(body, goal, skin, hands):
    """Everything that goes round something: the bright bands, the hems, and the cloth at her neck."""
    M = np.array(hands.matrix_world); glove = points(hands) @ M[:3, :3].T + M[:3, 3]; out = []; z = lambda y: float(np.interp(y, *HEIGHTS)); trunk = Limb(body, (0, .03, .74), (0, .03, 1.34), 0, 1, 90, 160); at = lambda h: (h - .74) / .60
    for i, (y, half) in enumerate(BANDS['body']): out.append(band(trunk, f'band{i}', at(z(y) + (.012 if i else 0)), half * 1.30, .0055 if i else .0038))
    low = z(.492); out.append(hem(trunk, 'skirt', at(low + .054), at(low - .042), .015, .0065, 3, grow=.12, wait=.40, deep=.030))
    for s, sx in (('L', 1), ('R', -1)):
        a, b, c = goal[f'{s} UpperArm'], goal[f'{s} Forearm'], goal[f'{s} Hand']; upper = Limb(body, a, b, .35, .95, 50, 80, .13); fore = Limb(body, b, c, .10, .56, 44, 80, .12); size = np.linalg.norm(c - b)
        # The found sleeve ends where its glove began. From there on a new one goes down to her wrist, over the cuff of the glove.
        for k in ('R', 'C'): first = getattr(fore, k); last = first[-1:]; more = 24; setattr(fore, k, np.concatenate([first, np.repeat(last, more, 0)]))
        fore.hs = np.r_[fore.hs, np.linspace(.57, 1.0, 24)]; g = glove[glove[:, 0] * sx > 0]; t_ = ((g - b) @ fore.d) / fore.long ** 2; mids, wide = [], []
        for h in fore.hs: p = g[np.abs(t_ - np.clip(h, .63, .97)) < .03]; q = (p - b) @ (basis := np.stack([fore.ways[0], fore.ways[len(fore.ways) // 4]], 1)); m = (q.max(0) + q.min(0)) / 2; mids.append(b + fore.d * h + basis @ m); ang = np.arctan2(*(q - m).T[::-1]); far_ = np.hypot(*(q - m).T); wide.append([far_[np.abs(np.angle(np.exp(1j * (ang - a_)))) < .25].max(initial=.03) for a_ in fore.A])
        line = fore.C; far = np.clip((fore.hs - .24) / .36, 0, 1)[:, None]; goal_ = np.array(mids); fore.C = line * (1 - step(far)) + goal_ * step(far); cover = around(np.max([w_ for w_, h in zip(wide, fore.hs) if h > .55], 0), 3) + .0065
        near = np.clip((fore.hs - .30) / .30, 0, 1)[:, None]; fore.R = np.where(fore.hs[:, None] > .30, fore.far(.30)[0][None] * (1 - step(near)) + cover * step(near), fore.R)
        up, half = BANDS['arm'][0]; out.append(band(upper, 'band', up, half * .5 * upper.long * .72)); up, half = BANDS['arm'][1]; out.append(hem(fore, 'sleeve', .20, .88, .002, .0034, 11 + (s == 'R'), grow=.25, deep=.06, stack=.0032)); out.append(('over', fore, .60, .0185, s))
        g, f = goal[f'{s} Calf'], goal[f'{s} Foot']; leg = Limb(body, (f[0], f[1], .08), (g[0], g[1], .45), .10, .9, 70, 84, .14); at_ = lambda q, f=f: (q - .08) / .37
        for i, (y, half) in enumerate(BANDS['leg']): out.append(band(leg, 'band', at_(.335 - .085 * i), half * .95))
        lowest = leg.far(at_(.195)); on = leg.hs < at_(.195); leg.R[on] = lowest[0]; leg.C[on, :2] = lowest[1][:2]; leg.hs = np.r_[at_(.02), leg.hs[1:]]; leg.C[0] = np.r_[lowest[1][:2], .02]
        for q in np.flatnonzero(on): leg.C[q, 2] = .08 + .37 * leg.hs[q]
        out.append(hem(leg, 'cuff', at_(.235), at_(.100), .003, .0055, 21 + (s == 'R'), least=.071 + .020 * np.clip(-leg.ways[:, 1], 0, 1) ** 2, grow=.55, deep=.05, stack=.0055))
    ready = [o for o in out if not isinstance(o, tuple)]
    for o in out:
        if not isinstance(o, tuple): continue
        # The band on the lower arm lies on the new sleeve, not on the found one.
        _, limb, h, half, s = o; sleeve = [q for q in ready if q.name.startswith('sleeve')]['LR'.index(s)]; hold = body.tree; body.tree = BVHTree.FromPolygons([tuple(p) for p in points(sleeve)], [tuple(p.vertices) for p in sleeve.data.polygons]); a, b = goal[f'{s} Forearm'], goal[f'{s} Hand']; ready.append(band(Limb(body, a, b, h - .14, h + .14, 24, 80, .12), 'band', h, half)); body.tree = hold
    return ready


def tucked(o, rings):
    """What lies under a band or a hem stays under it."""
    p = points(o); moved = 0
    for q in rings:
        tree = BVHTree.FromPolygons([tuple(a) for a in points(q)], [tuple(x.vertices) for x in q.data.polygons]); way = Vector(q['way']); inside = lambda a: (lambda h: h[0] is not None and (lambda d, n: (d - n * d.dot(n)).length < .002)(a - h[0], h[1]))(tree.find_nearest(a, .03))
        for i, a in enumerate(p):
            hit, n, _, far = tree.find_nearest(Vector(a), .022)
            if hit is None: continue
            over = (Vector(a) - hit).dot(n)
            if (Vector(a) - hit - n * over).length > .002: continue
            down = .004 if inside(Vector(a) + way * .015) and inside(Vector(a) - way * .015) else -1
            if over > -down and down > 0: p[i] = a - np.array(n) * (over + down); moved += 1
    o.data.vertices.foreach_set('co', p.astype(np.float32).ravel()); o.data.update(); print('tucked', o.name, moved, 'of', len(p))


def over(body, rings):
    """The clothes with everything that goes round them, for whatever is sewn on top."""
    v, f = [tuple(p) for p in body.v], [tuple(q) for q in body.f.tolist()]
    for o in rings: k = len(v); v += [tuple(p) for p in points(o)]; f += [tuple(i + k for i in q.vertices) for q in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def gloves(o):
    """The gloves of an astronaut are real ones, and every seam of them is there. In worn leather they are those of a firefighter."""
    names = [m.material.name.split('.')[0] for m in o.material_slots]; k = names.index('gear'); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.delete(m, geom=[f for f in m.faces if f.material_index != k], context='FACES'); goal = {b.name: np.array(o.parent.matrix_world @ b.head_local) for b in o.parent.data.bones}; W = np.array(o.matrix_world); gone = []
    # Only a short cuff goes into the sleeve.
    for q in m.verts: p = W[:3, :3] @ np.array(q.co) + W[:3, 3]; s = 'L' if p[0] > 0 else 'R'; a, c = goal[f'{s} Forearm'], goal[f'{s} Hand']; (((p - a) @ (c - a)) / ((c - a) @ (c - a)) < .60) and gone.append(q)
    bmesh.ops.delete(m, geom=gone, context='VERTS'); [setattr(f, 'material_index', 0) for f in m.faces]; m.to_mesh(o.data); m.free(); mat = o.material_slots[k].material; o.data.materials.clear(); o.data.materials.append(mat); mat.name = 'glove'; o.name = o.data.name = 'gloves'; t = mat.node_tree
    for node in [n for n in t.nodes if n.type == 'TEX_IMAGE']:
        i = node.image; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3].copy(); kind = 'colour' if 'colour' in i.name else 'normal' if 'normal' in i.name else 'orm'; y, x = np.mgrid[0:h, 0:w] / h; hand = ((x < .5) & (y < .5)) | ((x > .75) & (y > .5) & (y < .75)); tips = (x > .5) & (x < .75) & (y > .5) & (y < .75)
        if kind == 'colour':
            g = a.mean(2); own = np.clip(g / np.maximum(cv2.GaussianBlur(g, (0, 0), 26), .04), .3, 1.7); c = np.where(hand[..., None], (.335, .190, .075), (.235, .150, .075)); c = np.where(tips[..., None], np.array((.215, .122, .052)) * (1 + .22 * cloud(h, 60, 81) - .30 * np.exp(-(cloud(h, 34, 82) / .25) ** 2) - .5 * np.exp(-((x - .625) / .003) ** 2))[..., None], c) * (own[..., None] ** np.where(hand, 1.15, 1.6)[..., None]); wear = np.clip(cloud(h, 34, 71) * .5 + cloud(h, 130, 72) * .45 - .25, 0, 1); ridge = np.clip((own - 1.10) * 2.2, 0, 1); hollow = np.clip((.96 - own) * 2.6, 0, 1)
            c = blend(c, (.045, .036, .030), wear * .62 + hollow * .55 * (1 - wear)); c = blend(c, (.52, .37, .20), ridge * .40 * (1 - wear * .6)); c *= (1 + .06 * cloud(h, 900, 73))[..., None]; a = np.clip(c, 0, 1) ** (1 / 2.2)
        elif kind == 'normal':  # The tips were smooth caps of rubber. Leather has creases there, and a seam.
            hill = cloud(h, 60, 81) * .55 + np.abs(cloud(h, 34, 82)) * -.9 + cloud(h, 170, 83) * .22 - 2.6 * np.exp(-((x - .625) / .0035) ** 2) + .5 * np.sin(y * h * .55) * np.exp(-((x - .625) / .008) ** 2); gx, gy = cv2.Sobel(hill.astype(np.float32), cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(hill.astype(np.float32), cv2.CV_32F, 0, 1, scale=.125); k = np.stack([-gx * 2.2, gy * 2.2, np.ones_like(gx)], -1); k /= np.linalg.norm(k, axis=2, keepdims=True); a = np.where(tips[..., None], k * .5 + .5, a)
        elif kind == 'orm': a[..., 1] = np.clip(.60 + (a[..., 1] - a[..., 1].mean()) * .5 + .07 * cloud(h, 60, 74), .38, .9); a[..., 2] = 0
        f = WORK / f'glove-{kind}.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f); new = bpy.data.images.load(str(f)); new.colorspace_settings.name = i.colorspace_settings.name; node.image = new
    print('gloves', len(o.data.polygons))


def extras(body, goal):
    """Everything that is sewn or strapped to the clothes, and which point of them each follows."""
    H = 1.74; z_ = lambda y: float(np.interp(y, *(lambda o: (o[0], o[1]))(HEIGHTS))); out = []; add = lambda *o: out.extend(o); chest = lambda x, r=.175: dict(aim=(-x / r, (1 - (x / r) ** 2) ** .5, 0), bend=(0, .03, r))
    # The flap that covers the zip, and what holds it shut.
    top, low = 1.352, z_(.492); add(panel(body, 'flap', (-.012, 0, (top + low) / 2), .078, top - low, .0055, PANEL, corner=.12, puff=.12, stiff=1))
    for y in (.735, .60, .565 - .012): z = z_(y); p = surface(body, .018, z); add(block('clasp', p + (0, -.011, 0), (.034, .006, .017), METAL), block('hook', p + (.024, -.010, 0), (.020, .004, .011), METAL), tube('ring', [p + (.0 + .011 * math.cos(a) + .010, -.0155, .0085 * math.sin(a)) for a in np.linspace(0, 6.28, 14)], .0016, METAL, 6))
    # Chest: a pocket with a radio on her left, a loop with a lamp on her right.
    add(panel(body, 'pocket', (.092, 0, z_(.722)), .096, .112, .011, PANEL, puff=.5, stiff=.3, **chest(.092)), panel(body, 'lid', (.092, 0, z_(.722) + .046), .102, .040, .015, PANEL, corner=.25, puff=.2, **chest(.092)))
    p = surface(body, .106, z_(.722) + .05); t = Matrix.Rotation(.10, 3, 'X'); add(block('radio', p + (0, -.030, .020), (.052, .026, .118), PLASTIC, t, .006, 3), block('knob', p + (-.012, -.028, .084), (.011, .011, .014), PLASTIC, t, .003), tube('aerial', [p + (.014, -.028 - .002 * i, .078 + .013 * i) for i in range(9)], .0042, PLASTIC), block('screen', p + (0, -.0435, .046), (.034, .002, .018), METAL, t, .0008, 1))
    mic = surface(body, .062, 1.302); add(block('mic', mic + (0, -.016, 0), (.044, .022, .056), PLASTIC, Matrix.Rotation(-.15, 3, 'X'), .007, 3)); line = [mic + (.004, -.018, -.03)]; q = p + (.018, -.030, .075); [line.append(mic * (1 - s) + q * s + (0.012 * math.sin(s * 3.14), -.018 * math.sin(s * 3.14) - .012, -.055 * math.sin(s * 3.14))) for s in np.linspace(.05, 1, 22)]; k = np.array(line); a = np.arange(len(k) * 6) * 1.55; k = np.stack([np.interp(np.linspace(0, len(k) - 1, len(a)), np.arange(len(k)), k[:, i]) for i in range(3)], 1); k[:, 0] += .0042 * np.cos(a); k[:, 1] += .0042 * np.sin(a); add(tube('wire', k, .0017, PLASTIC, 5))
    add(panel(body, 'loop', (-.092, 0, z_(.735)), .030, .085, .004, PANEL, corner=.1, puff=0)); p = surface(body, -.092, z_(.735)); add(tube('lamp', [p + (0, -.024, -.055), p + (0, -.024, .03), p + (0, -.024, .034), p + (0, -.024, .052)], .0125, PLASTIC, 14), tube('lampring', [p + (0, -.024, .0525), p + (0, -.024, .060)], .0150, METAL, 14))
    for x in (.098, -.105): add(panel(body, 'pocket', (x, 0, z_(.588)), .128, .100, .010, PANEL, puff=.5, stiff=.3, **chest(x)), panel(body, 'lid', (x, 0, z_(.588) + .038), .134, .040, .014, PANEL, corner=.2, puff=.2, **chest(x)))
    add(panel(body, 'sign', (0, 0, z_(.735)), .250, .074, .0016, SIGN, aim=(0, -1, 0), corner=.12, puff=.1, stiff=.8))
    # Legs: pads on the knees, and a pocket on each side.
    for s in 'LR':
        g, sx = goal[f'{s} Calf'], 1 if s == 'L' else -1; add(panel(body, 'knee', (g[0], 0, g[2] + .018), .150, .235, .007, KNEE, corner=.3, puff=.35, bend=(g[0], g[1] + .012, .085)))
        x = goal[f'{s} Thigh'][0] * .5 + g[0] * .5; leg = (x, goal[f'{s} Thigh'][1] * .5 + g[1] * .5, .10); add(panel(body, 'thigh', (x + sx * .3, .012, .655), .150, .165, .008, PANEL, aim=(-sx, .12, 0), puff=.6, stiff=.12, bend=leg), panel(body, 'thighlid', (x + sx * .3, .012, .655 + .066), .156, .046, .012, PANEL, aim=(-sx, .12, 0), corner=.2, puff=.2, stiff=.12, bend=leg))
    return out


def boots(goal, body):
    """Rubber boots, tall enough to jump into: the shoes that came with the clothes, with a shaft, a sole and a rim."""
    out = []; tall = .272
    for s, sx in (('L', 1), ('R', -1)):
        foot = goal[f'{s} Foot']; on = (body.was[:, 1] < .056) & (body.v[:, 0] * sx > 0); low = made('shoe', body.v, body.f[on[body.f].all(1)]); m = bmesh.new(); m.from_mesh(low.data); bmesh.ops.delete(m, geom=[v for v in m.verts if not v.link_faces], context='VERTS'); bmesh.ops.holes_fill(m, edges=[e for e in m.edges if e.is_boundary], sides=0)
        for v in m.verts: v.co += v.normal * .006
        # The shaft leans back a little, and gets wider towards the top.
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False); rows = []
        for z in np.linspace(.045, tall + .03, 24): up = (z - .045) / tall; leg = body.v[(np.abs(body.v[:, 2] - max(z, .15)) < .012) & (body.v[:, 0] * sx > 0)]; c = (leg[:, :2].min(0) + leg[:, :2].max(0)) / 2; room = np.percentile(np.abs(leg[:, :2] - c), 92, axis=0) - .017; k = step((z - .07) / .07); c = np.array([foot[0] + sx * .004, foot[1] + .012]) * (1 - k) + c * k; w = np.minimum((.050 + .014 * step(up) + .0022 * math.sin(z * 95) * (z < .15) * (z > .075)) * np.array([1, 1.12]), room if z > .11 else 9); rows.append([m.verts.new((c[0] + w[0] * math.cos(q), c[1] + w[1] * math.sin(q), z)) for q in a])
        for r, q in zip(rows, rows[1:]): [m.faces.new((r[i], r[(i + 1) % 40], q[(i + 1) % 40], q[i])) for i in range(40)]
        m.faces.new(rows[0][::-1]); m.faces.new(rows[-1]); m.to_mesh(low.data); m.free(); bpy.context.view_layer.objects.active = low
        for kind, set_ in (('REMESH', dict(mode='VOXEL', voxel_size=.0045)), ('SMOOTH', dict(factor=.5, iterations=9))):
            q = low.modifiers.new('m', kind); [setattr(q, k, v) for k, v in set_.items()]; bpy.ops.object.modifier_apply(modifier=q.name)
        v = points(low); edge = v[(np.abs(v[:, 2] - .022) < .006)]; mid = np.array([edge[:, 0].mean(), (edge[:, 1].min() + edge[:, 1].max()) / 2]); heel, tip = edge[:, 1].max(), edge[:, 1].min(); m = bmesh.new(); m.from_mesh(low.data); bmesh.ops.bisect_plane(m, geom=[*m.verts, *m.edges, *m.faces], plane_co=(0, 0, tall), plane_no=(0, 0, 1), clear_outer=True); bmesh.ops.bisect_plane(m, geom=[*m.verts, *m.edges, *m.faces], plane_co=(0, 0, .012), plane_no=(0, 0, -1), clear_outer=True); m.to_mesh(low.data); m.free(); tell(low, 'what', (RUBBER / 10, 1, 0)); low.data.shade_smooth(); q = low.modifiers.new('few', 'DECIMATE'); q.ratio = .32; bpy.ops.object.modifier_apply(modifier=q.name)
        # The sole goes all the way round, a little wider than the shoe, with a heel.
        n = 72; A = np.linspace(-math.pi, math.pi, n, endpoint=False); d = edge[:, :2] - mid; ang = np.arctan2(d[:, 0], d[:, 1]); far = np.hypot(*d.T); R = np.array([far[np.abs(np.angle(np.exp(1j * (ang - q)))) < .10].max() for q in A])
        for _ in range(3): R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4
        rows, what = [], []; dirs = np.stack([np.sin(A), np.cos(A)], 1)
        for z, g, tread in ((.006, -.012, 1), (.0005, -.003, 1), (.002, .0035, 1), (.0095, .0052, 1), (.0105, .0042, 1), (.0205, .0045, 1), (.0225, .003, 1), (.0235, -.004, 1)):
            p = mid + dirs * (R + g)[:, None]; t = (heel - p[:, 1]) / (heel - tip); rise = .011 * np.exp(-((t - .40) / .10) ** 2) * (z < .008) + .010 * np.clip((t - .86) / .14, 0, 1) ** 2 * (z < .02); rows.append(np.c_[p, z + rise]); what += [(RUBBER / 10, 1, .5)] * n
        sole = made('sole', np.concatenate(rows), sheet(len(rows), n, True) + [tuple(range(n))[::-1]]); tell(sole, 'what', what)
        # Its rim is thick, and inside there is cloth.
        v = points(low); ring = v[np.abs(v[:, 2] - tall) < .0015]; mid = np.array([(ring[:, 0].min() + ring[:, 0].max()) / 2, (ring[:, 1].min() + ring[:, 1].max()) / 2]); wide = np.array([np.ptp(ring[:, 0]), np.ptp(ring[:, 1])]) / 2; rows, what = [], []
        for z, g, kind in ((-.010, .0003, RUBBER), (-.009, .0030, RUBBER), (.001, .0034, RUBBER), (.0035, .0012, RUBBER), (.0035, -.0022, RUBBER), (.001, -.0045, LINING), (-.05, -.0055, LINING), (-.13, -.011, LINING), (-.20, -.022, LINING)): rows.append(np.c_[mid + np.stack([np.cos(a), np.sin(a)], 1) * (wide + g), np.full(40, tall + z)]); what += [(kind / 10, 1, .8 if kind == RUBBER else 0)] * 40
        rim = made('rim', np.concatenate(rows), sheet(len(rows), 40, True) + [tuple(len(rows) * 40 - 40 + i for i in range(40))]); tell(rim, 'what', what); parts = [low, sole, rim]
        for side in (1, -1):  # Two loops to pull it on by.
            x = mid[0] + side * (wide[0] + .001); parts.append(tube('grip', [(x + side * .004 * math.sin(q), mid[1] + .013 * math.cos(q), tall - .012 + .030 * math.sin(q)) for q in np.linspace(0, math.pi, 13)], .0052, STRAP, 8, .35))
        for o in parts:
            m = bmesh.new(); m.from_mesh(o.data)
            if o.name.startswith(('sole', 'rim', 'grip')): bmesh.ops.recalc_face_normals(m, faces=m.faces)
            m.to_mesh(o.data); m.free(); tell(o, 'was', points(o) - (foot[0], foot[1], 0))
        fix_rim(rim, mid); out.append(joined(parts, f'boot{s}'))
    return out


def fix_rim(o, mid):
    """Outside it looks out, and inside it looks in. A rim that is open below cannot know that by itself."""
    n = sum(p.normal.dot(Vector((p.center.x - mid[0], p.center.y - mid[1], 0))) * p.area for p in o.data.polygons if p.center.z > points(o)[:, 2].max() - .013 and Vector((p.center.x - mid[0], p.center.y - mid[1])).length > .06)
    if n < 0: o.data.flip_normals()


def joined(parts, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name; return o


# --- the helmet -----------------------------------------------------------------------------------


class Shell:
    """The shape of the helmet: round on top, straight down over the ears and the neck, and open in front."""
    mid, rx, front, back, rz = np.array([0, .030, 1.578]), .1150, .127, .130, .130

    def edge(self, a):
        a = np.abs(np.angle(np.exp(1j * a))); k = np.degrees(a); table = np.arange(-30, 211.); line = lambda k: np.interp(180 - np.abs(180 - np.abs(k)), (0, 40, 52, 60, 66, 74, 92, 118, 140, 180), (.052, .049, .036, .005, -.040, -.072, -.082, -.079, -.092, -.100)); w = np.exp(-(np.arange(-14, 15) / 5.5) ** 2); w /= w.sum(); return np.interp(k, table[14:-14], np.convolve(line(table), w, 'valid'))

    def at(self, a, s, out=0.0):
        """`a` is where one stands round it, 0 is in front. `s` is how far down from the top: 1 is where it is widest, more than that is straight down, in metres."""
        a, s = np.asarray(a, float), np.asarray(s, float); sa, ca = np.sin(a), np.cos(a); ry = np.where(ca > 0, self.front, self.back); deep = np.maximum(s - 1, 0); t = np.minimum(s, 1) * math.pi / 2; r = np.sin(t) ** .92 + deep * (.35 + .9 * deep * 4) * np.where(ca < 0, 1, .5); z = np.cos(t) * self.rz - deep
        # Three ridges run over it from front to back, and there is a dent on each side for the visor.
        x = r * sa * self.rx; y = -r * ca * ry; high = np.clip(z / .05, 0, 1); lift = .0085 * np.exp(-(x / .011) ** 2) * step(z / .07 + .2) + .0045 * (np.exp(-((x - .052) / .009) ** 2) + np.exp(-((x + .052) / .009) ** 2)) * step(z / .06 - .2)
        n = np.stack([x / self.rx ** 2, y / np.where(ca > 0, self.front, self.back) ** 2, z / self.rz ** 2 * high], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return self.mid + np.stack([x, y, z], -1) + n * (lift + out)[..., None]

    def down(self, z): z = np.asarray(z, float); return np.where(z >= 0, np.arccos(np.clip(z / self.rz, -1, 1)) / (math.pi / 2), 1 - z)


def helmet(hood):
    """Yellow, with a golden visor that turns on two knobs, a plate in front, bright strips, a lamp, and a cloth for the neck."""
    S = Shell(); n, rows = 160, 46; A = np.linspace(-math.pi, math.pi, n, endpoint=False); e = S.down(S.edge(A)); T = np.linspace(0, 1, rows)[:, None]; parts = []; s = .004 + (e - .004) * T; outer = S.at(np.broadcast_to(A, s.shape), s); inner = S.at(np.broadcast_to(A, s.shape), s, -.0055)
    o = made('shell', outer.reshape(-1, 3), sheet(rows, n, True) + [tuple(range(n))[::-1]]); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.recalc_face_normals(m, faces=m.faces); m.to_mesh(o.data); m.free(); tell(o, 'what', (.0, 1, 0)); parts.append(o)
    o = made('inside', inner[[*range(0, rows, 2), rows - 1]][:, ::2].reshape(-1, 3), sheet(len(range(0, rows, 2)) + 1, n // 2, True) + [tuple(range(n // 2))[::-1]]); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.recalc_face_normals(m, faces=m.faces); bmesh.ops.reverse_faces(m, faces=m.faces); m.to_mesh(o.data); m.free(); tell(o, 'what', (LINING / 10, 1, 0)); parts.append(o)
    rim = (outer[-1] + inner[-1]) / 2; k = np.concatenate([rim, rim[:1]]); parts.append(tube('trim', k, .0058, PLASTIC, 8))
    # The plate in front, with a flame on it, and the strips.
    def patch(name, a0, a1, z0, z1, out, kind, tag=0., shape=None): # noqa: E306
        U, W = np.meshgrid(np.r_[-1, np.linspace(-1, 1, 26), 1], np.r_[-1, np.linspace(-1, 1, 22), 1]); a, z = a0 + (a1 - a0) * (U + 1) / 2, z0 + (z1 - z0) * (W + 1) / 2
        if shape is not None: a, z = shape(U, W)
        edge = np.maximum(np.abs(U), np.abs(W)); lift = np.where(np.arange(U.size).reshape(U.shape) >= 0, out, 0) * np.clip((1 - edge) / .06, 0, 1) ** .5; r = np.zeros(U.shape, bool); r[[0, -1]] = True; r[:, [0, -1]] = True; lift = np.where(r, -.002, np.maximum(lift, out * .55)); p = S.at(a, S.down(z), lift); q = made(name, p.reshape(-1, 3), sheet(*U.shape)); m = bmesh.new(); m.from_mesh(q.data); bmesh.ops.recalc_face_normals(m, faces=m.faces); c = Vector(S.mid)
        if sum(f.normal.dot(f.calc_center_median() - c) for f in m.faces) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
        m.to_mesh(q.data); m.free(); tell(q, 'what', (kind / 10, 1, tag)); tell(q, 'was', np.stack([U.ravel(), W.ravel(), np.full(U.size, 9 + tag)], 1)); parts.append(q); return q
    patch('plate', 0, 0, 0, 0, .0065, METAL, 1., lambda U, W: ((.42 - .20 * np.clip(W, 0, 1) ** 1.5) * U * (1 - .12 * np.clip(-W, 0, 1)), .078 + .026 * W + .004 * np.abs(U)))
    for sx in (1, -1): patch('strip', 0, 0, 0, 0, .0012, STRAP, 2., lambda U, W, sx=sx: (sx * (1.95 + .42 * U - .10 * W), .052 + .017 * W - .012 * U)); patch('strip', 0, 0, 0, 0, .0012, STRAP, 2., lambda U, W, sx=sx: (sx * (2.86 + .22 * U), .030 + .017 * W))
    hinge = np.array([0, S.mid[1] - .006, S.mid[2] + .004]); knobs = []
    for sx in (1, -1):
        p = S.at(sx * (math.pi / 2 - .05), S.down(.004)); side = Matrix.Rotation(math.pi / 2, 3, 'Y')
        for r, a, b in ((.0275, -.004, .0085), (.0215, .0165, .0225), (.012, .0225, .026)): m = bmesh.new(); bmesh.ops.create_cone(m, cap_ends=True, segments=36, radius1=r, radius2=r * .94, depth=b - a); bmesh.ops.bevel(m, geom=[q for q in m.edges if len(q.link_faces) == 2 and q.calc_face_angle() > 1], offset=.0018, segments=2, affect='EDGES'); me = bpy.data.meshes.new('knob'); m.to_mesh(me); m.free(); q = bpy.data.objects.new('knob', me); bpy.context.scene.collection.objects.link(q); me.transform((side if sx > 0 else side.inverted()).to_4x4()); me.transform(Matrix.Translation(p + (sx * (a + b) / 2, 0, 0))); tell(q, 'what', ((PLASTIC if r != .012 else METAL) / 10, 1, 0)); parts.append(q)
    # A lamp on her left side, held by a bracket.
    p = S.at(1.02, S.down(.030), .012); w = np.array([0, -1, -.06]); parts += [tube('torch', [p + w * t for t in (-.050, .022, .026, .040)], .0125, PLASTIC, 18), tube('torchring', [p + w * t for t in (.0405, .046)], .0145, METAL, 18), block('bracket', p + (-.010, .012, 0), (.018, .024, .018), PLASTIC)]
    # The cloth that hangs over the neck, in soft waves.
    a = np.linspace(1.66, 2 * math.pi - 1.66, 72); rows_ = []
    for k in np.linspace(0, 1, 10): c = S.at(a, S.down(S.edge(a) + .008), -.004); f = np.sin(a * 13 + .6 * np.sin(a * 5)) * .0045 * k; way = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); rows_.append(c + way * (f + .004 + .016 * k ** 1.3)[:, None] - np.array([0, 0, 1]) * (.052 * k * np.clip(np.minimum(a - a[0], a[-1] - a) / .3 + .55, 0, 1))[:, None])
    v = np.concatenate(rows_); back = np.concatenate([r - np.stack([np.sin(a), -np.cos(a), 0 * a], 1) * .0022 for r in rows_[::-1]]); parts.append(made('curtain', np.concatenate([v, back]), sheet(20, 72))); tell(parts[-1], 'what', (COLLAR / 10, 1, 0)); m = bmesh.new(); m.from_mesh(parts[-1].data); bmesh.ops.recalc_face_normals(m, faces=m.faces); c = Vector(S.mid)
    if sum(f.normal.dot(f.calc_center_median() - c) for f in m.faces if f.index < 71 * 9) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(parts[-1].data); m.free()
    # The strap goes under her chin, and lies on the hood there.
    b = S.at(1.42, S.down(-.062), -.010) * [.86, 1, 1]; chin = np.array([0, -.040, 1.470]); t = np.linspace(-1, 1, 61); line = np.stack([b[0] * np.sin(t * math.pi / 2), chin[1] + (b[1] - chin[1]) * np.abs(t) ** 1.6, chin[2] + (b[2] - chin[2]) * np.abs(t) ** 2.1], 1)
    for turn in range(160):  # It is pulled tight: straight wherever nothing is in its way.
        line[1:-1] = line[1:-1] * .5 + (line[:-2] + line[2:]) * .25
        for i in range(1, 60):
            hit, n, _, far = hood.find_nearest(Vector(line[i])); d = (Vector(line[i]) - hit).dot(n)
            if d < .0032 and far < .03: line[i] = np.array(hit) + np.array(n) * .0032
    for _ in range(3): line[1:-1] = line[1:-1] * .5 + (line[:-2] + line[2:]) * .25
    parts.append(tube('strap', line, .0085, STRAP, 8, .22))
    # Pads fill what is left between the shell and her head. Without them it would sit on her like a bucket.
    a = np.radians(np.linspace(-128, 128, 110)); rows_ = []
    for k in np.linspace(0, 1, 15):
        z = S.edge(a) + .010 + .040 * k; c = S.at(a, S.down(z), -.0052); mid = np.stack([0 * a, np.full(len(a), .030), c[:, 2]], 1); way = mid - c; long = np.linalg.norm(way, axis=1, keepdims=True); way /= long; deep = []
        for p_, w_ in zip(c, way): h = hood.ray_cast(Vector(p_), Vector(w_), .12); deep.append((h[3] if h[0] is not None else .02) - .0035)
        deep = np.clip(np.convolve(np.pad(deep, 6, 'edge'), np.ones(13) / 13, 'valid'), .004, .050); full = (1 - abs(2 * k - 1) ** 3.2) ** .5 * np.clip(np.minimum(a - a[0], a[-1] - a) / .16, 0, 1) ** .5; seam = 1 - .10 * np.exp(-((np.degrees(a) % 32 - 16) / 2.2) ** 2); rows_.append(c + way * (deep * full * seam)[:, None])
    parts.append(made('pad', np.concatenate(rows_), sheet(15, len(a)))); tell(parts[-1], 'what', (LINING / 10, 1, 0)); m = bmesh.new(); m.from_mesh(parts[-1].data); bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if sum(f.normal.dot(Vector((0, .03, f.calc_center_median().z)) - f.calc_center_median()) for f in m.faces) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(parts[-1].data); m.free()
    for o in parts:
        if 'was' not in o.data.attributes or o.name.startswith(('trim', 'knob', 'torch', 'bracket', 'strap.', 'shell', 'inside', 'curtain', 'pad')) or not len(ask(o, 'was')) or abs(ask(o, 'was')).max() == 0: tell(o, 'was', points(o) - S.mid)
    # The visor turns about the knobs. It covers her eyes and her nose, and not her smile.
    U, W = np.meshgrid(np.linspace(-1, 1, 60), np.linspace(0, 1, 22)); up, low = np.interp(np.abs(U), (0, .7, 1), (19, 17, 9)), np.interp(np.abs(U), (0, .16, .42, .8, 1), (-23, -24.5, -30, -24, -9)); el = np.radians(up + (low - up) * W); az = U * (1.36 + .0 * W); R = np.array([.1295, .1385, .144]); p = np.stack([R[0] * np.sin(az) * (1 - .10 * np.abs(np.sin(el)) * 0), -R[1] * np.cos(az) ** .86 * np.cos(el) , R[2] * np.sin(el) * (np.cos(az) ** .5 * .9 + .1)], -1) + hinge
    o = made('visor', p.reshape(-1, 3), sheet(*U.shape)); m = bmesh.new(); m.from_mesh(o.data); bmesh.ops.recalc_face_normals(m, faces=m.faces)
    if sum(f.normal.dot(f.calc_center_median() - Vector(hinge)) for f in m.faces) < 0: bmesh.ops.reverse_faces(m, faces=m.faces)
    m.to_mesh(o.data); m.free(); q = o.modifiers.new('thick', 'SOLIDIFY'); q.thickness, q.offset = .0022, -1; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=q.name); o.data.shade_smooth()
    return joined(parts, 'helmet'), o, hinge


# --- pictures -------------------------------------------------------------------------------------


def unwrapped(o, label=None, smart=False):
    """Cuts it open where two sides meet, and lays it flat."""
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; [o.data.uv_layers.remove(q) for q in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap'); m = bmesh.new(); m.from_mesh(o.data)
    for e in m.edges: e.seam = bool(len(e.link_faces) == 2 and ((label is not None and label[e.link_faces[0].index] != label[e.link_faces[1].index]) or (e.calc_face_angle(0) > 1.05 and label is None)))
    m.to_mesh(o.data); m.free(); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.002) if smart else bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.001); bpy.ops.object.mode_set(mode='OBJECT')


def packed(o, share=None):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.array([q.uv[:] for q in o.data.uv_layers[0].data]); print('laid out', o.name, uv.min(0).round(3), uv.max(0).round(3), len(o.data.polygons))


def baked(o, fine, names, size):
    """What the pictures have to know about every place on it: what it is, where it was, how it slopes, and how much light gets there."""
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; mat = bpy.data.materials.new('bake'); mat.use_nodes = True; t = mat.node_tree; o.data.materials.clear(); o.data.materials.append(mat); p = t.nodes['Principled BSDF']; out = t.nodes['Material Output']; got = {}; others = [q for q in bpy.data.objects if q.type == 'MESH' and q not in (o, fine) and not q.hide_render]; [setattr(q, 'hide_render', True) for q in others]
    def run(name, kind, samples, px, **more): # noqa: E306
        img = bpy.data.images.new(name, px, px, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples; b = s.render.bake; b.margin = 12; b.use_selected_to_active = kind == 'NORMAL' and fine is not None; b.cage_extrusion, b.max_ray_distance = .006, .016; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        if b.use_selected_to_active: fine.hide_render = False; fine.select_set(True)
        elif fine: fine.hide_render = True
        bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind); a = np.empty(px * px * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(px, px, 4)[::-1].copy(); got[name] = cv2.resize(a, (size, size), interpolation=cv2.INTER_LINEAR if px != size else cv2.INTER_NEAREST); t.nodes.remove(i)
    l = t.nodes.new('ShaderNodeEmission'); k = t.nodes.new('ShaderNodeAttribute'); t.links.new(k.outputs['Vector'], l.inputs[0]); t.links.new(l.outputs[0], out.inputs[0])
    for name in names: k.attribute_name = name; run(name, 'EMIT', 1, size)
    t.links.new(p.outputs[0], out.inputs[0]); run('ao', 'AO', 36, size // 2); run('slope', 'NORMAL', 3, size)
    [setattr(q, 'hide_render', False) for q in others]; return got


def cloud(n, size, seed): g = np.random.default_rng(seed).standard_normal((size, size)).astype(np.float32); return cv2.resize(np.pad(g, 2, mode='wrap'), (n, n), interpolation=cv2.INTER_CUBIC)
def soft(a, r): return cv2.GaussianBlur(a.astype(np.float32), (0, 0), r)
def blend(a, b, k): k = np.asarray(k, np.float32); k = k[..., None] if k.ndim == 2 else k; return a * (1 - k) + np.asarray(b, np.float32) * k


def text_mask(word, wide, high, px=900):
    """Letters, as a picture that one can ask how much of a letter there is at a place in metres from its middle."""
    from PIL import ImageDraw, ImageFont
    i = Image.new('L', (px, int(px * high / wide)), 0); d = ImageDraw.Draw(i); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(i.size[1] * .98)); b = d.textbbox((0, 0), word, font=f); k = Image.new('L', (b[2] - b[0], b[3] - b[1]), 0); ImageDraw.Draw(k).text((-b[0], -b[1]), word, font=f, fill=255); a = np.asarray(k.resize(i.size, Image.LANCZOS)).astype(np.float32) / 255; h, w = a.shape
    return lambda x, z: cv2.remap(a, ((x / wide + .5) * w).astype(np.float32), ((.5 - z / high) * h).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def save(name, colour, normal, orm):
    for k, a in (('colour', colour), ('normal', normal * .5 + .5), ('orm', orm)): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f'{name}-{k}.png')


def relief(slope, h, much=1.0):
    """Adds what is too fine to be a shape: `h` is how high it is, in dots."""
    n = slope * 2 - 1; gx, gy = cv2.Sobel(h.astype(np.float32), cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(h.astype(np.float32), cv2.CV_32F, 0, 1, scale=.125); z = np.maximum(n[..., 2], .25); m = np.stack([n[..., 0] / z - gx * much, n[..., 1] / z + gy * much, np.ones(z.shape, np.float32)], -1); return m / np.linalg.norm(m, axis=2, keepdims=True)


def paint_clothes(g, tan):
    """Heavy cloth against fire: a weave with a thicker thread every few millimetres, bright bands that were sewn on, leather, rubber, and the dirt of the last fires."""
    n = N; what = np.rint(g['what'][..., 0] * 10); edge, tag = g['what'][..., 1], g['what'][..., 2]; X, Y, Z = (g['was'][..., i] for i in range(3)); arm, glove, leg = (g['more'][..., i] for i in range(3)); ao = np.clip(soft(g['ao'][..., 0], 1.5), 0, 1); y, x = np.mgrid[0:n, 0:n].astype(np.float32); is_ = lambda *k: soft(np.isin(what, k).astype(np.float32), .7)
    body = is_(CLOTH); gl = 0 * body; sock = is_(SOCK); cloth = np.clip(body + is_(PANEL, COLLAR, KNEE), 0, 1) * (1 - gl); h = np.zeros((n, n), np.float32); base = (.300, .205, .115) if tan else (.030, .036, .050)
    twill = np.sin((x + y) * 2 * np.pi / 3.6); rip = np.maximum(np.exp(-((x % 17 - 8.5) / 1.1) ** 2), np.exp(-((y % 17 - 8.5) / 1.1) ** 2)); a = np.broadcast_to(np.array(base, np.float32), (n, n, 3)).copy(); a *= (1 + .05 * cloud(n, 500, 1) + .12 * cloud(n, 20, 2) + .07 * cloud(n, 90, 4))[..., None]; rough = np.full((n, n), .82, np.float32) + .05 * cloud(n, 60, 3); metal = np.zeros((n, n), np.float32)
    a = blend(a, np.array(base) * (.55 if tan else .75), is_(KNEE)[..., None] * .8); a = blend(a, np.array(base) * (.80 if tan else 1.25), is_(COLLAR) * .35)
    # Stitches: two rows along the edge of everything that was sewn on.
    e = edge * .03; row = lambda at, w=.0007: np.exp(-((e - at) / w) ** 2); stitch = (row(.0050) + row(.0085)) * is_(PANEL, KNEE, COLLAR) * (.5 + .5 * np.sin((x + y * 1.0) * 2 * np.pi / 9) > .35); a = blend(a, np.array(base) * 2.6 + .02, np.clip(stitch, 0, 1) * .75); h += stitch * .9 - (row(.0050, .0022) + row(.0085, .0022)) * is_(PANEL, KNEE, COLLAR) * .8
    # Bands. Yellow, silver, yellow, with two rows of stitches. They are pieces of their own.
    m = is_(BAND); q = tag
    silver = step((.56 - q) / .03 + .5); cells = .5 + .5 * np.sin((X + Y) * 2 * np.pi / .011) * np.sin((X - Y) * 2 * np.pi / .011); c = blend(np.broadcast_to(np.array((.50, .66, .030), np.float32), a.shape) * (1 + .08 * cloud(n, 400, 14))[..., None], np.array((.50, .515, .53))[None, None] * (.86 + .20 * cells[..., None]), silver); worn = np.clip(cloud(n, 160, 12) * .5 + cloud(n, 30, 13) * .5 - .35, 0, 1); c = blend(c, (.10, .09, .075), worn * .50); s = np.exp(-((q - .90) / .03) ** 2) + np.exp(-((q - .60) / .03) ** 2); c = c * (1 - .30 * s[..., None]); a = blend(a, c, m); rough = rough * (1 - m) + m * (.60 - .22 * silver + .25 * worn); h = h * (1 - m) + m * (.25 * cells * silver - s * .9)
    m = is_(KNIT); rib = np.sin(X * 2 * np.pi / .0042); a = blend(a, np.array((.075, .070, .066))[None, None] * (1 + .28 * rib + .16 * cloud(n, 300, 15))[..., None], m); rough = rough * (1 - m) + .95 * m; h = h * (1 - m) + m * rib * 1.1
    # A hem is sewn with two rows of thread, and rubbed where it is folded.
    free = is_(CLOTH) * (Z > 8.5); s = (np.exp(-((Y - .018) / .0009) ** 2) + np.exp(-((Y - .022) / .0009) ** 2)) * free; a = blend(a, np.array(base) * 2.2 + .02, s * (.5 + .5 * np.sin(X * 2 * np.pi / .0042) > .3) * .6); h -= s * .9; a = blend(a, np.array(base) * 1.5 + .02, np.exp(-(Y / .0035) ** 2) * free * .35)
    # On her back it says what she is.
    on = is_(SIGN); word = text_mask('FIRE', .205, .050)(X, Y) * on; cells = .5 + .5 * np.sin((X + Y) * 2 * np.pi / .009) * np.sin((X - Y) * 2 * np.pi / .009); a = blend(a, np.array((.026, .030, .040)), on); a = blend(a, np.array((.52, .535, .55))[None, None] * (.86 + .2 * cells[..., None]), word); rough = rough * (1 - word) + .45 * word; h += soft(word, .8) * .8; s = np.exp(-((e - .0042) / .0007) ** 2) * on * (.5 + .5 * np.sin((X + Y) * 2 * np.pi / .0045) > .35); a = blend(a, np.array((.16, .16, .16)), s * .7); h -= s * .6
    a = blend(a, np.array((.17, .175, .185))[None, None] * (1 + .25 * np.sin(x * 2 * np.pi / 6)[..., None]), sock); h = h * (1 - sock) + sock * np.sin(x * 2 * np.pi / 6) * .8; rough = np.where(sock > .5, .95, rough)
    # What is hard: metal, plastic and rubber. The boots have a yellow line round the sole and at the toe.
    m = is_(METAL); a = blend(a, (.56, .57, .58), m); rough = rough * (1 - m) + m * (.30 + .08 * cloud(n, 200, 30)); metal = metal * (1 - m) + m; h *= 1 - m; m = is_(PLASTIC); a = blend(a, (.020, .021, .023), m); rough = rough * (1 - m) + m * (.50 + .05 * cloud(n, 300, 31)); h = h * (1 - m) + m * cloud(n, 700, 32) * .25
    m = is_(RUBBER); line = np.exp(-((Z - .0165) / .0035) ** 6) * (tag > .25); toe = step((-.118 - Y) / .006 + .5) * step((.062 - Z) / .004 + .5) * (tag < .2); scuff = np.clip(cloud(n, 70, 33) * .5 + cloud(n, 240, 34) * .5 - .5, 0, 1) * np.clip(1.4 - Z / .16, .15, 1); rc = blend(np.broadcast_to(np.array((.022, .022, .024), np.float32), a.shape), (.72, .50, .025), np.clip(line + toe + (tag > .7) * .9, 0, 1)); rc = blend(rc, (.16, .145, .125), scuff * .45); a = blend(a, rc, m); rough = rough * (1 - m) + m * (.40 + .35 * scuff); h = h * (1 - m) + m * (cloud(n, 600, 35) * .12 - 1.2 * np.exp(-((Z - .066) / .002) ** 2) * (tag < .2))
    m = is_(LINING); a = blend(a, (.20, .16, .10), m); rough = np.where(m > .5, .95, rough); m = is_(STRAP); a = blend(a, (.40, .30, .10) if not tan else (.05, .05, .055), m); h = h * (1 - m) + m * np.sin((x + y) * 2 * np.pi / 5) * .5
    # Dirt lies in the folds, soot on the knees, the elbows and the cuffs; edges are rubbed.
    folds = g['slope'] * 2 - 1; bend = np.hypot(folds[..., 0], folds[..., 1]); hollow = np.clip((soft(ao, 12) - ao) * 5, 0, 1); spots = np.clip(cloud(n, 70, 41) * .5 + cloud(n, 22, 42) * .6 - .5, 0, 1); low = body * np.clip((.30 - Y) / .25, 0, 1); ends = free * np.exp(-Y / .035); dirt = np.clip(hollow * .35 + spots * (.20 + .35 * low) + low * .12 + .24 * is_(KNEE) * (.5 + spots) + ends * (.16 + .35 * spots) + .10 * is_(PANEL) * spots, 0, .7) * (1 - is_(METAL, RUBBER, PLASTIC)); a = blend(a, (.085, .072, .058), dirt); a = blend(a, a * 1.5 + .012, np.clip(bend - .22, 0, 1) * .5 * cloth)
    save('tan' if tan else 'dark', np.clip(a, 0, 1) ** (1 / 2.2), relief(g['slope'][..., :3], h, .34), np.stack([np.clip(ao * 1.05, 0, 1), np.clip(rough + dirt * .15, .2, 1), metal], -1))


def paint_helmet(g):
    n = N // 2; what = np.rint(g['what'][..., 0] * 10); tag = g['what'][..., 2]; X, Y, Z = (g['was'][..., i] for i in range(3)); ao = np.clip(soft(g['ao'][..., 0], 1.2), 0, 1); y, x = np.mgrid[0:n, 0:n].astype(np.float32); is_ = lambda *k: soft(np.isin(what, k).astype(np.float32), .6); h = np.zeros((n, n), np.float32)
    chips = np.clip(cloud(n, 240, 1) * .6 + cloud(n, 60, 2) * .5 - 1.0, 0, 1) * 3; fine = np.clip(np.abs(cv2.GaussianBlur(np.random.default_rng(5).standard_normal((n, n)).astype(np.float32), (0, 0), sigmaX=16, sigmaY=.6)) * 14 - 1.1, 0, 1); soot = np.clip((Z + .02) / .12 + cloud(n, 9, 6) * .35 - .55, 0, 1) * .30
    a = np.broadcast_to(np.array((.80, .485, .018), np.float32), (n, n, 3)) * (1 + .03 * cloud(n, 30, 7))[..., None]; a = blend(a, (.16, .12, .06), np.clip(chips, 0, 1) * .55); a = blend(a, (.10, .08, .06), soot * (.4 + .6 * np.clip(cloud(n, 40, 8) * .5 + .5, 0, 1))); rough = np.clip(.26 + fine * .12 + soot * .5 + chips * .2, 0, 1); metal = np.zeros((n, n), np.float32); h -= np.clip(chips, 0, 1) * .4
    m = is_(LINING); a = blend(a, (.030, .031, .034), m); rough = rough * (1 - m) + .92 * m; m = is_(PLASTIC); a = blend(a, (.022, .023, .025), m); rough = rough * (1 - m) + .48 * m; h = h * (1 - m) + m * cloud(n, 500, 9) * .2
    m = is_(METAL); a = blend(a, (.62, .62, .62), m); rough = rough * (1 - m) + (.24 + .10 * fine) * m; metal = m.copy()
    # The plate: a flame, raised, in red.
    on = m * (np.abs(Z - 10) < .3); u, w = X, Y; r = np.hypot(u * 1.55, w * 1.0 + .20); flame = step((.52 + .20 * np.sin(np.arctan2(u * 1.55, w + .2) * 0) - r * (1 + .0)) / .05 + .5); tip = step((.30 * (1 - np.clip((w + .1) / .95, 0, 1)) ** 1.1 - np.abs(u + .07 * np.sin(w * 5))) / .03 + .5) * (w > -.1); f = np.clip(flame + tip, 0, 1) * on; a = blend(a, (.55, .020, .012), f); metal = metal * (1 - f); rough = rough * (1 - f) + .3 * f; h += soft(f, 1.5) * 3; k = step((np.maximum(np.abs(u), np.abs(w)) - .86) / .03) * on; h += k * 1.5
    m = is_(STRAP); strip = m * (Z > 10.5); cells = .5 + .5 * np.sin((x + .5 * y) * 2 * np.pi / 8) * np.sin((x - .5 * y) * 2 * np.pi / 8); a = blend(a, (.03, .03, .033), m); a = blend(a, np.array((.70, .85, .06))[None, None] * (.85 + .2 * cells[..., None]), strip); rough = rough * (1 - m) + m * (.8 - .4 * strip); h = h * (1 - m) + m * np.sin((x + y) * 2 * np.pi / 5) * .4 * (1 - strip)
    m = is_(COLLAR); a = blend(a, np.array((.030, .036, .050))[None, None] * (1 + .15 * np.sin((x + y) * 2 * np.pi / 3.6)[..., None]), m); rough = rough * (1 - m) + .86 * m
    save('helmet', np.clip(a, 0, 1) ** (1 / 2.2), relief(g['slope'][..., :3], h, .4), np.stack([ao, np.clip(rough, .12, 1), metal], -1))


def material(name, maps=None, colour=(1, 1, 1), rough=.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*colour, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if maps:
        def tex(k): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f'{maps}-{k}.png')); i.image.colorspace_settings.name = 'sRGB' if k == 'colour' else 'Non-Color'; return i
        t.links.new(tex('colour').outputs[0], p.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('orm').outputs[0], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); t.links.new(s.outputs[2], p.inputs['Metallic']); k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('normal').outputs[0], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal'])
    return m


def bound(o, rig, w, bones):
    for i, n in enumerate(bones):
        if w[:, i].max() < .004: continue
        g = o.vertex_groups.new(name=n)
        for v in np.flatnonzero(w[:, i] > .004): g.add([int(v)], float(w[v, i]), 'REPLACE')
    m = o.modifiers.new('rig', 'ARMATURE'); m.object = rig; o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted()


def sides(o, goal):
    """Which side of what each face is on. Where two of those meet, the cloth is cut open to be laid flat."""
    was, more = ask(o, 'was'), ask(o, 'more'); v = points(o); f = [tuple(p.vertices) for p in o.data.polygons]; mid = np.array([v[list(q)].mean(0) for q in f]); W = np.array([was[list(q)].mean(0) for q in f]); M = np.array([more[list(q)].mean(0) for q in f]); n = np.array([p.normal[:] for p in o.data.polygons]); left = mid[:, 0] > 0
    lab = np.where(W[:, 2] > -.012, 1, 2); leg = M[:, 2] > .5; lab = np.where(leg, 3 + 2 * left + (n[:, 1] > 0), lab); arm = M[:, 0] > .03; lab = np.where(arm, 7 + 2 * left + (n[:, 1] > 0), lab); hand = M[:, 0] > 1.86; lab = np.where(hand, 11 + 2 * left + ((n * np.where(left, 1, -1)[:, None]) @ np.array([.62, -.1, .75]) > 0), lab); shoe = W[:, 1] < .0535; lab = np.where(shoe, 15 + 2 * left + (n[:, 2] < -.6), lab); hem = (n[:, 2] < -.72) & (mid[:, 2] > .05) & ~arm; lab = np.where(hem, 20 + left, lab)
    near = [[] for _ in f]; edges = {}
    for i, q in enumerate(f):
        for a, b in zip(q, q[1:] + q[:1]): edges.setdefault((min(a, b), max(a, b)), []).append(i)
    for q in edges.values():
        if len(q) == 2: near[q[0]].append(q[1]); near[q[1]].append(q[0])
    for _ in range(14): new = lab.copy(); [new.__setitem__(i, max(set(k), key=k.count)) for i in range(len(f)) if len(k := [int(lab[j]) for j in near[i]] + [int(lab[i])]) > 2]; lab = new
    return lab


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=str(PIP)); rig = next(o for o in s.objects if o.type == 'ARMATURE'); rig.data.pose_position = 'REST'; goal = {b.name: np.array(rig.matrix_world @ b.head_local) for b in rig.data.bones}
    hands = next(o for o in s.objects if o.type == 'MESH' and any(m.material and m.material.name.split('.')[0] == 'suit' for m in o.material_slots)); gloves(hands); skin = next(o for o in s.objects if o.type == 'MESH' and any(m.material and m.material.name.split('.')[0] == 'skin' for m in o.material_slots))
    for o in list(s.objects):
        if o is not hands and o.type == 'MESH' and (o.name.startswith('Icosphere') or any(m.material and m.material.name.split('.')[0] in ('suit', 'gear', 'parts', 'patch', 'ring', 'visor', 'lining') for m in o.material_slots)): bpy.data.objects.remove(o)
    [bpy.data.objects.remove(o) for o in list(s.objects) if o.type == 'EMPTY' and o.name.startswith('helmet')]
    global HEIGHTS
    body = Body(); trunk = np.abs(body.was[:, 0]) < .07; order = np.argsort(body.was[trunk, 1]); ys, zs = body.was[trunk, 1][order], body.v[trunk, 2][order]; bins = np.linspace(.03, .79, 60); HEIGHTS = bins, np.array([np.median(zs[np.abs(ys - b) < .012]) if (np.abs(ys - b) < .012).any() else np.nan for b in bins]); ok = ~np.isnan(HEIGHTS[1]); HEIGHTS = HEIGHTS[0][ok], HEIGHTS[1][ok]
    arms = body.w[:, [i for i, b in enumerate(body.bones) if any(q in b for q in ('UpperArm', 'Forearm', 'Hand', 'Finger'))]].sum(1); legs = body.w[:, [i for i, b in enumerate(body.bones) if any(q in b for q in ('Calf', 'Foot', 'Toe', 'Thigh'))]].sum(1); hem = body.was[:, 1] < .470
    more = np.stack([np.where(arms > .45, arm_of(body, body.v, goal).clip(.031), 0), (arm_of(body, body.v, goal) > 1.46) & (arms > .5), hem & (legs > .15)], 1).astype(np.float32)
    # Her feet are in socks. They have to fit into the boots.
    shoe = body.was[:, 1] < .0535; v = body.v.copy(); v[shoe] -= body.n[shoe] * .011; own = arm_of(body, body.v, goal); keep = ~((arms > .5) & (own > 1.33)) & ~(~shoe & (v[:, 2] < .165)); low_ = float(np.interp(.492, *HEIGHTS)); on = (arms < .1) & (v[:, 2] < low_ + .028) & (v[:, 2] > low_ - .09) & ~shoe; k = step((low_ + .028 - v[on, 2]) / .02) * step((v[on, 2] - low_ + .09) / .03); mid_ = np.array([0, .03]); v[on, :2] = mid_ + (v[on, :2] - mid_) * (1 - .13 * k)[:, None]
    for sx, k in ((1, 'L'), (-1, 'R')):  # Where the found trousers end they go into the boots; her new ones hang over them.
        on = ~shoe & (v[:, 2] < .200) & (v[:, 0] * sx > 0) & (arms < .1); c = (v[on, :2].min(0) + v[on, :2].max(0)) / 2; d = v[on, :2] - c; r = np.linalg.norm(d, axis=1, keepdims=True); most = .046 + .05 * step((v[on, 2:] - .165) / .035); v[on, :2] = c + d * np.minimum(1, most / r)
    f = body.f[keep[body.f].all(1)]; used = np.unique(f); to = np.full(len(v), -1); to[used] = np.arange(len(used)); cut = to[f]; fine = made('fine', v[used], cut); fine.data.update()
    low = made('clothes', v[used], cut); q = low.modifiers.new('fewer', 'DECIMATE'); q.ratio = 24000 / (2 * len(cut)); q.use_collapse_triangulate = True; bpy.context.view_layer.objects.active = low; bpy.ops.object.modifier_apply(modifier=q.name); p = points(low); hold = body.v; body.v = v; near = body.near(p); body.v = hold; tell(low, 'was', body.was[near]); tell(low, 'more', more[near]); tell(low, 'what', np.stack([np.where(shoe[near], SOCK, CLOTH) / 10, np.ones(len(p)), np.zeros(len(p))], 1)); print('clothes', len(low.data.polygons))
    unwrapped(low, sides(low, goal)); rings = around_her(body, goal, skin, hands); under = [o for o in rings if o.name.split('.')[0] in ('skirt', 'sleeve', 'cuff')]; tucked(low, under); hold = body.tree; body.tree = over(body, rings); parts = rings + extras(body, goal) + [collar(body, goal)]; body.tree = hold; shoes = boots(goal, body); flash, tree_ = hooded(rig, skin); hat, visor, hinge = helmet(tree_)
    if '--shape' in sys.argv: return look(rig, goal, 'shape')
    soft_ = [o for o in (*parts, *shoes)]; [tell(o, 'more', (0, 0, 0)) for o in soft_]; [unwrapped(o, np.r_[np.tile(np.r_[np.zeros(4, int), np.ones(6, int)], (len(o.data.polygons) - 2) // 10), 2, 3]) if o.name.startswith('collar') else unwrapped(o, smart=True) for o in (*soft_, hat)]
    # Each part follows the cloth below it in one piece, if it is hard, and bends with it, if it is not.
    first = body.w[near].copy(); q = points(low); along = arm_of(body, q, goal)
    for side, sx in (('L', 1), ('R', -1)): first = elbow(first, body.bones, along, step((arms[near] - .30) / .5) * (q[:, 0] * sx > 0), side)
    e = np.array([k.vertices[:] for k in low.data.edges])
    for _ in range(8): n_ = first.copy(); np.add.at(n_, e[:, 0], first[e[:, 1]]); np.add.at(n_, e[:, 1], first[e[:, 0]]); first = n_ / np.maximum(n_.sum(1, keepdims=True), 1e-6)
    ground = BVHTree.FromPolygons([tuple(q) for q in points(low)], [tuple(q.vertices) for q in low.data.polygons]); of = [list(q.vertices) for q in low.data.polygons]; place = points(low)
    def follow(v):  # Whatever lies on the cloth goes where the cloth below it goes.
        out = np.zeros((len(v), first.shape[1]), np.float32)
        for i, p in enumerate(v): hit, _, f, _ = ground.find_nearest(Vector(p)); q = of[f]; d = 1 / (np.linalg.norm(place[q] - np.array(hit), axis=1) + 1e-3); out[i] = (first[q] * d[:, None]).sum(0) / d.sum()
        return out
    weights = []
    for o in parts:
        p = points(o); hard = o.name.split('.')[0] in ('clasp', 'hook', 'ring', 'radio', 'knob', 'aerial', 'screen', 'mic', 'lamp', 'lampring'); w = follow(p.mean(0)[None]).repeat(len(p), 0) if hard else follow(p)
        if o.name.startswith('collar'): w = np.zeros_like(w); up = step((p[:, 2] - 1.36) / .08) * .45; w[:, body.bones.index('Spine2')] = 1 - up; w[:, body.bones.index('Neck')] = up
        kind = o.name.split('.')[0]; at = lambda n: body.bones.index(n); side = 'L' if p[:, 0].mean() > 0 else 'R'; other = [i for i, b in enumerate(body.bones) if any(q in b for q in ('Hand', 'Finger'))]; w[:, at(f'{side} Forearm')] += w[:, other].sum(1); w[:, other] = 0
        if kind == 'cuff': k = step((.225 - p[:, 2]) / .03)[:, None]; own_ = np.zeros_like(w); own_[:, at(f'{side} Calf')] = 1; w = w * (1 - k) + own_ * k
        if kind in ('skirt', 'band0', 'band1'):  # Soft, all the way round.
            e = np.array([q.vertices[:] for q in o.data.edges])
            for _ in range(10): n_ = w.copy(); np.add.at(n_, e[:, 0], w[e[:, 1]]); np.add.at(n_, e[:, 1], w[e[:, 0]]); w = n_ / np.maximum(n_.sum(1, keepdims=True), 1e-6)
        weights.append(w / np.maximum(w.sum(1, keepdims=True), 1e-6))
    for o, side in zip(shoes, 'LR'): p = points(o); w = np.zeros((len(p), len(body.bones))); leg = step((p[:, 2] - .095) / .10); w[:, body.bones.index(f'{side} Calf')] = leg; w[:, body.bones.index(f'{side} Foot')] = 1 - leg; weights.append(w)
    weights = [first, *weights]; sizes = [len(w) for w in weights]; which = np.concatenate([np.full(n, i) for i, n in enumerate(sizes)]); all_ = [low, *soft_]
    for i, o in enumerate(all_): q = o.data.attributes.new('part', 'INT', 'POINT'); q.data.foreach_set('value', np.full(len(o.data.vertices), i, np.int32))
    copy = []
    for o in soft_: q = o.copy(); q.data = o.data.copy(); s.collection.objects.link(q); copy.append(q)
    high = fine; [bpy.data.objects.remove(q) for q in copy]; one = joined(all_, 'turnout'); packed(one); packed(hat); assert np.array_equal(np.array([q.value for q in one.data.attributes['part'].data]), which)
    [o.data.shade_smooth() for o in (one, hat, visor)]; f_ = np.empty(len(one.data.vertices) * 3); one.data.vertices.foreach_get('normal', f_); tell(one, 'facing', f_.reshape(-1, 3)); g = baked(one, high, ('was', 'what', 'more', 'facing'), N); g['slope'][..., :3] = np.where(((np.rint(g['what'][..., 0] * 10) == CLOTH) & (g['was'][..., 2] < 8.5) & (np.linalg.norm(g['slope'][..., :3] * 2 - 1, axis=2) > .8) & (np.linalg.norm(g['slope'][..., :3] * 2 - 1, axis=2) < 1.2) & (g['slope'][..., 2] > .55))[..., None], g['slope'][..., :3], np.float32((.5, .5, 1))); np.savez(WORK / 'clothes.npz', **{k: a[..., :3] for k, a in g.items()}); paint_clothes(g, False); paint_clothes(g, True); bpy.data.objects.remove(high)
    g = baked(hat, None, ('was', 'what'), N // 2); np.savez(WORK / 'helmet.npz', **{k: a[..., :3] for k, a in g.items()}); paint_helmet(g); one.data.materials.clear(); one.data.materials.append(material('turnout', 'dark')); hat.data.materials.clear(); hat.data.materials.append(material('shell', 'helmet')); visor.data.materials.append(material('visor', None, (.95, .58, .16), .08, 1.0))
    w = np.concatenate(weights).astype(np.float32); w[w < np.sort(w, 1)[:, -4:-3]] = 0; w /= w.sum(1, keepdims=True); bound(one, rig, w, body.bones)
    # The boots are things of their own: they may stand somewhere without her.
    part = which; bpy.ops.object.select_all(action='DESELECT'); one.select_set(True); bpy.context.view_layer.objects.active = one
    for side, k in zip('LR', (len(all_) - 2, len(all_) - 1)):
        [setattr(q, 'select', False) for q in one.data.polygons]; [setattr(q, 'select', False) for q in one.data.edges]; ids = {i for i, a in enumerate(one.data.attributes['part'].data) if a.value == k}; [setattr(q, 'select', q.index in ids) for q in one.data.vertices]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); new = next(o for o in bpy.context.selected_objects if o is not one); new.name = new.data.name = f'boot{side}'; bpy.ops.object.select_all(action='DESELECT'); one.select_set(True)
    root = bpy.data.objects.new('helmet', None); s.collection.objects.link(root); root.parent = rig; root.parent_type = 'BONE'; root.parent_bone = 'Head'; root.matrix_world = Matrix.Translation(Shell.mid); bpy.context.view_layer.update()
    for o in (hat, visor): o.name = {'helmet.001': 'helmet-shape', 'helmet': 'helmet-shape'}.get(o.name, o.name); o.data.transform(Matrix.Translation(-(hinge if o is visor else Shell.mid))); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.location = Vector(hinge - Shell.mid) if o is visor else (0, 0, 0)
    root.name = 'helmet'
    for o in (one, hat, visor, *[q for q in s.objects if q.name.startswith('boot')]): [o.data.attributes.remove(o.data.attributes[k]) for k in ('was', 'what', 'more', 'facing', 'part') if k in o.data.attributes]
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT.with_suffix('.blend'))); rig.data.pose_position = 'POSE'
    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_optimize_animation_size=True, export_image_format='WEBP', export_image_quality=92, export_morph_normal=True, export_def_bones=False, export_yup=True, export_tangents=True)
    print('written', OUT.stat().st_size // 1024, 'KB', {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in s.objects if o.type == 'MESH'}); rig.data.pose_position = 'REST'; look(rig, goal, 'look')


def hooded(rig, skin):
    """The hood that hood.py let fall into place, with the ways it lies when she turns her head. What it hides of her is not there any more."""
    K = np.load(MADE / 'hood.npz'); v, f, row = K['rest'], K['f'], K['row']; n = int((row == 0).sum()); mid = v[row == 0].mean(0); ways = {k: K[k] for k in ('up', 'down', 'left', 'right')}
    # Its edge round her face is folded in, and sewn.
    edge = v[row == 0]; into = v[row == 1] - edge; into /= np.linalg.norm(into, axis=1, keepdims=True); flat = mid - edge; flat -= into * (flat * into).sum(1, keepdims=True); flat /= np.linalg.norm(flat, axis=1, keepdims=True)
    more = [edge - into * a + flat * b for a, b in ((.0006, .0003), (.0010, .0014), (.0004, .0025), (-.010, .0028))]; k = len(v); v = np.concatenate([v, *more]); add = []; ids = np.flatnonzero(row == 0); face = {tuple(sorted(q)): q for q in f.tolist()}; sign = next((q for q in f.tolist() if ids[0] in q and ids[1] in q)); turn = sign[(sign.index(ids[0]) + 1) % 4] == ids[1]
    for r in range(4):
        for j in range(n): a, b = (ids[j], ids[(j + 1) % n]) if r == 0 else (k + (r - 1) * n + j, k + (r - 1) * n + (j + 1) % n); c, d = k + r * n + (j + 1) % n, k + r * n + j; add.append((b, a, d, c) if turn else (a, b, c, d))
    o = made('hood', v, [tuple(q) for q in f.tolist()] + add); same = lambda a: np.concatenate([a, *[a[row == 0]] * 4]); o.shape_key_add(name='Basis'); [o.shape_key_add(name=q).data.foreach_set('co', (v + same(d)).astype(np.float32).ravel()) for q, d in ways.items()]
    # The picture on it is knitting, and lies on it in metres: round her head, and down.
    down = np.r_[0, np.cumsum([np.linalg.norm(K['rest'][row == i + 1] - K['rest'][row == i], axis=1).mean() for i in range(row.max())])]; at = np.concatenate([down[row], *[np.full(n, -.001 * (i + 1)) for i in range(4)]]); u = o.data.uv_layers.new(name='UVMap'); j = np.concatenate([np.tile(np.arange(n), row.max() + 1), *[np.arange(n)] * 4])
    for q in o.data.polygons:
        s = [int(j[i]) for i in q.vertices]; s = [x + n if max(s) - x > n / 2 else x for x in s]
        for c, i, x in zip(q.loop_indices, q.vertices, s): u.data[c].uv = (x / n * .48, at[i])
    # How much light gets into its folds.
    tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(q.vertices) for q in o.data.polygons]); rng = np.random.default_rng(2); d = rng.normal(size=(48, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); shade = []
    for q in o.data.vertices: ray = d * np.sign(d @ np.array(q.normal))[:, None]; p = q.co + q.normal * .0012; shade.append(np.mean([tree.ray_cast(p, Vector(r), .05)[0] is None for r in ray]))
    shade = np.clip(np.array(shade) * 1.1, .15, 1); c = o.data.color_attributes.new('COLOR_0', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.stack([shade] * 3 + [np.ones(len(shade))], 1).astype(np.float32).ravel()); o.data.color_attributes.active_color = c
    m = material('hood', None, (.050, .047, .044), .92); m.node_tree.nodes.new('ShaderNodeVertexColor').layer_name = 'COLOR_0'; o.data.materials.append(m)
    bound(o, rig, np.stack([same(K[f'w_{b}']) for b in ('Head', 'Neck', 'Spine2')], 1), ['Head', 'Neck', 'Spine2']); o.data.shade_smooth()
    for q in bpy.context.scene.objects:
        if q.type != 'MESH' or q is o: continue
        names = [m.material.name.split('.')[0] if m.material else '' for m in q.material_slots]; gone = {names.index(x) for x in ('cap', 'black') if x in names}
        if not gone and q is not skin: continue
        M = np.array(q.matrix_world); at_ = points(q) @ M[:3, :3].T + M[:3, 3]; low = {i for i in np.flatnonzero(at_[:, 2] < 1.452)}; m = bmesh.new(); m.from_mesh(q.data); bmesh.ops.delete(m, geom=[x for x in m.faces if x.material_index in gone or (q is skin and any(y.index in low for y in x.verts))], context='FACES'); bmesh.ops.delete(m, geom=[y for y in m.verts if not y.link_faces], context='VERTS'); m.to_mesh(q.data); m.free()
    return o, tree


def look(rig, goal, name):
    s = bpy.context.scene; w = s.world = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .82, .92, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    for turn, power, colour in (((55, 0, -42), 4.5, (1, .92, .8)), ((60, 0, 150), 2.5, (.8, .9, 1))): l = bpy.data.lights.new('s', 'SUN'); l.energy, l.color, l.angle = power, colour, .05; o = bpy.data.objects.new('s', l); o.rotation_euler = [math.radians(q) for q in turn]; s.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); c.type = 'ORTHO'; s.collection.objects.link(o); s.camera = o; s.render.engine = 'CYCLES'; s.cycles.samples = 20; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = 720, 960; s.cycles.samples = 10; tiles = []
    for k, (a, z, wide) in enumerate(((-22, .89, 1.95), (158, .89, 1.95), (-30, 1.46, .70), (-20, .16, .5), (30, 1.10, .62), (-65, .90, .60))): a = math.radians(a); x = goal['L Foot'][0] * (k == 3); o.location = (x + 5 * math.sin(a), -5 * math.cos(a), z); o.rotation_euler = (math.pi / 2, 0, a); c.ortho_scale = wide; s.render.filepath = str(MADE / f'{name}{k}.png'); bpy.ops.render.render(write_still=True); tiles.append(Image.open(s.render.filepath).convert('RGB'))
    i = Image.new('RGB', (720 * 6, 960)); [i.paste(q, (720 * k, 0)) for k, q in enumerate(tiles)]; i.resize((3000, 667), Image.LANCZOS).save(MADE / f'{name}.png')


main()
