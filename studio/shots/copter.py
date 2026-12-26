"""The rescue helicopter: python3 studio/shots/copter.py <out.glb> [size of its picture]
In metres, on its wheels, its nose towards -y. Its shape was measured, every quarter of a metre, on a scan of a real one by artfletch. Sheet metal is smooth and a
scan of it is not, so nothing of the scan itself is left: the hull is drawn over those numbers, its windows and doors are cut out of it, and its rivets are painted.
Both sides share a picture. Its blades are not here: they turn so quickly that the app draws only what is left of them in a photograph."""
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bpy
import bmesh  # isort: skip  (it comes with Blender, which has to be there first)
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from scan import Own, apart, bake, glow, grain, group, inside, lit, material, of_place, of_slope, spread, step, write  # noqa: E402

OUT = Path(sys.argv[1]); SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 2560; WORK = OUT.parent / 'copter'
#: The middle of both rotors, where the winch hangs, and where somebody sits, all in metres with its nose towards +x, as in the scan.
HEAD, TAIL, WINCH, SEAT, DOOR = (1.50, 0, 2.76), (-5.03, .36, 2.38), (2.42, -1.02, 2.02), (3.30, -.34, 1.30), (2.42, -.62, .98)
YELLOW, RED, WHITE, DARK = (np.array(c, np.float32) for c in ((.80, .42, .010), (.50, .014, .012), (.74, .73, .70), (.026, .027, .031)))
LOOKS = {'paint': (YELLOW, .30, 0), 'red': (RED, .30, 0), 'ink': ((.018, .020, .030), .4, 0), 'radome': ((.030, .031, .034), .42, 0), 'rubber': ((.016, .016, .017), .62, 0), 'dark': ((.020, .021, .024), .55, 0), 'hole': ((.006, .006, .007), .8, 0), 'wall': ((.095, .10, .10), .82, 0), 'seat': ((.10, .030, .020), .7, 0), 'steel': ((.36, .36, .37), .36, .9), 'cast': ((.20, .21, .22), .48, .75), 'chrome': ((.78, .78, .80), .10, 1.0), 'burnt': ((.24, .19, .15), .42, .9), 'white': (WHITE, .34, 0), 'dial': ((.55, .56, .52), .3, 0)}


# --- its skin -------------------------------------------------------------------------------------


class Skin:
    """A hull, drawn through its sections. Each is (x, lowest, highest, half as wide, how high it is widest, how square it is above and below that)."""
    def __init__(self, rows, soft=.10, n=1400, m=241):
        rows = np.array(sorted(rows), float); self.x = np.linspace(rows[0, 0], rows[-1, 0], n); k = soft / (self.x[1] - self.x[0])
        low, top, wide, mid, up, down = (gaussian_filter1d(PchipInterpolator(rows[:, 0], rows[:, j])(self.x), k, mode='nearest') for j in range(1, 7)); a = np.linspace(-math.pi / 2, math.pi / 2, m)
        s, c = np.sin(a)[None], np.cos(a)[None]; e = np.where(s > 0, up[:, None], down[:, None]); y = wide[:, None] * np.clip(c, 0, 1) ** (2 / e); z = mid[:, None] + np.where(s > 0, (top - mid)[:, None], (mid - low)[:, None]) * np.sign(s) * np.abs(s) ** (2 / e)
        # Every section again, in steps that are equally long.
        far = np.concatenate([np.zeros((n, 1)), np.cumsum(np.hypot(np.diff(y), np.diff(z)), 1)], 1); self.long = far[:, -1]; self.t = np.linspace(0, 1, m); self.y = np.stack([np.interp(self.t * f[-1], f, q) for f, q in zip(far, y)]); self.z = np.stack([np.interp(self.t * f[-1], f, q) for f, q in zip(far, z)]); self.y[:, 0] = self.y[:, -1] = 0

    def at(self, x, t):
        """The point at this x, this share of the way from its keel to its spine."""
        x, t = np.atleast_1d(x).astype(float), np.atleast_1d(t).astype(float); i = np.clip((x - self.x[0]) / (self.x[1] - self.x[0]), 0, len(self.x) - 1.001); j = np.clip(t, 0, 1) * (len(self.t) - 1); j = np.minimum(j, len(self.t) - 1.001); a, b = i.astype(int), j.astype(int); f, g = i - a, j - b
        of = lambda q: (q[a, b] * (1 - g) + q[a, b + 1] * g) * (1 - f) + (q[a + 1, b] * (1 - g) + q[a + 1, b + 1] * g) * f
        return np.c_[x, of(self.y), of(self.z)]

    def out(self, x, t):
        d = 4e-3; a = self.at(np.asarray(x) + d, t) - self.at(np.asarray(x) - d, t); u = np.clip(np.atleast_1d(t), 2e-3, 1 - 2e-3); b = self.at(x, u + 2e-3) - self.at(x, u - 2e-3); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); n *= np.where(n[:, 1:2] < -1e-4, -1, 1); return n

    def of_side(self, x, z):
        """Which share it is at this height, seen from the side."""
        i = np.clip(np.searchsorted(self.x, x), 0, len(self.x) - 1); return float(np.interp(z, self.z[i], self.t))

    def of_front(self, y, z, x0, x1):
        """Where the hull is that far from its middle at this height, seen from the front."""
        ids = np.flatnonzero((self.x > x0) & (self.x < x1)); wide = np.array([np.interp(z, self.z[i], self.y[i], right=0) for i in ids]); wide = np.minimum.accumulate(wide); i = ids[min(len(ids) - 1, int(np.searchsorted(-wide, -y)))]; return self.x[i], self.of_side(self.x[i], z)


def rounded(points, r, n=6):
    """A shape with straight sides and round corners."""
    p = np.asarray(points, float); r = np.broadcast_to(r, len(p)); out = []
    for i, c in enumerate(p):
        a, b = p[i - 1] - c, p[(i + 1) % len(p)] - c; la, lb = np.linalg.norm(a), np.linalg.norm(b); d = min(r[i], la * .48, lb * .48); a, b = c + a / la * d, c + b / lb * d; q = np.linspace(0, 1, n)[:, None]; out.append((1 - q) ** 2 * a + 2 * q * (1 - q) * c + q * q * b)
    return np.concatenate(out)


def fine(points, most):
    """The same line, with no two of its corners further apart than this."""
    out = []
    for a, b in zip(points, np.roll(points, -1, 0)): k = max(1, math.ceil(np.linalg.norm(b - a) / most)); out += [a + (b - a) * i / k for i in range(k)]
    return np.array(out)


def mesh_of(name, look, verts, faces, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces]); o = link(bpy.data.objects.new(name, me)); o['look'] = look
    if uv is not None: layer = me.uv_layers.new(name='UVMap'); layer.data.foreach_set('uv', np.asarray(uv, np.float32)[np.array([v for f in me.polygons for v in f.vertices])].ravel()); o['laid'] = 1
    return o


def sheet(skin, x0, x1, holes=(), inside_of=None, step_=(.075, .062), off=0.0):
    """One half of a skin, from x0 to x1, with holes in it. Triangles are laid out flat, along the hull and round it, so that every edge of a hole is an edge of the sheet. Gives (points, share, triangles), and what lies in each hole by itself."""
    wide = float(np.median(skin.long[(skin.x >= x0) & (skin.x <= x1)])); flat = lambda q: np.c_[q[:, 0], q[:, 1] * wide]; lines = [fine(flat(h), .035) for h in holes]; edge = fine(flat(inside_of), .035) if inside_of is not None else fine(np.array([(x0, 0), (x1, 0), (x1, wide), (x0, wide)]), min(step_))
    gx, gy = np.arange(x0 + step_[0], x1 - step_[0] * .4, step_[0]), np.arange(step_[1], wide - step_[1] * .4, step_[1]); gx, gy = np.meshgrid(gx, gy); gx[1::2] += step_[0] / 2; g = np.c_[gx.ravel(), gy.ravel()]; g = g[g[:, 0] < x1 - step_[0] * .3]
    if inside_of is not None: g = g[inside(edge, g[:, 0], g[:, 1])]
    for l in [*lines, edge]: near = np.min(np.linalg.norm(g[:, None] - l[None], axis=2), 1); g = g[near > min(step_) * .42]
    points, edges = [*g], []
    for l in [edge, *lines]: k = len(points); points += [*l]; edges += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in points], edges, [], 0, 1e-5); v = np.array([tuple(q) for q in v]); f = np.array([t for t in f if len(t) == 3]); mid = v[f].mean(1); own = np.ones(len(f), bool); cut = []
    if inside_of is not None: own &= inside(edge, mid[:, 0], mid[:, 1])
    for l in lines: h = inside(l, mid[:, 0], mid[:, 1]); cut.append(f[h]); own &= ~h
    t = v[:, 1] / wide; p = skin.at(v[:, 0], t) + skin.out(v[:, 0], t) * off; p[(t < 1e-6) | (t > 1 - 1e-6), 1] = 0; a, b, c = (p[f[own][:, k]] for k in range(3)); n = np.cross(b - a, c - a); turn = (n * skin.out(*mid[own].T * np.array([[1], [1 / wide]]))).sum(1) < 0; good = f[own]; good[turn] = good[turn][:, ::-1]
    return p, np.c_[v[:, 0], (t - .5) * np.interp(v[:, 0], skin.x, skin.long)], good, cut


def trim(p, uv, f): own, f = np.unique(f, return_inverse=True); return p[own], uv[own], f.reshape(-1, 3)


def sweep(line, r, n=6, closed=True, flat=1.0):
    """A bead along a line: rubber round a window, or a rail."""
    p = np.asarray(line, float); k = len(p); d = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); return p, d, k, n, r, flat


def bead(own, line, out, r, n=6, closed=True, flat=1.0):
    p, d, k, *_ = sweep(line, r, n, closed); out = np.asarray(out, float); side = np.cross(d, out); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9); up = np.cross(side, d); rings = []
    for q, s, u in zip(p, side, up): rings.append([own.b.verts.new(tuple(q + s * math.cos(a) * r + u * math.sin(a) * r * flat)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    for i in range(k if closed else k - 1): a, b = rings[i], rings[(i + 1) % k]; [own.b.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j])) for j in range(n)]
    if not closed: own.b.faces.new(rings[0][::-1]); own.b.faces.new(rings[-1])
    return own


def turned(own, line, at, axis, n=36, closed=False):
    """Something round: `line` is (how far out, how far along) and goes round the axis."""
    axis = Vector(axis).normalized(); m = Matrix.Translation(Vector(at)) @ axis.to_track_quat('Z', 'Y').to_matrix().to_4x4(); rings = [[own.b.verts.new(m @ Vector((r * math.cos(a), r * math.sin(a), h))) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)] if r > 1e-5 else [own.b.verts.new(m @ Vector((0, 0, h)))] for r, h in line]
    for a, b in zip(rings, rings[1:] + ([rings[0]] if closed else [])):
        if len(a) == 1 and len(b) == 1: continue
        for j in range(n):
            q = [a[j % len(a)], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j % len(b)]]; q = [v for i, v in enumerate(q) if v not in q[:i]]
            if len(q) > 2: own.b.faces.new(q)
    return own


def right_way(own): bmesh.ops.recalc_face_normals(own.b, faces=own.b.faces); return own


# --- the machine ----------------------------------------------------------------------------------

#       x     low   top   wide  mid  above below
HULL = [(-4.95, 1.62, 1.86, .030, 1.74, 2.0, 2.0), (-4.80, 1.42, 1.84, .050, 1.62, 2.0, 2.0), (-4.60, 1.27, 1.80, .080, 1.52, 2.2, 2.2), (-4.30, 1.20, 1.76, .108, 1.47, 2.3, 2.3), (-3.80, 1.195, 1.715, .135, 1.45, 2.4, 2.4), (-3.0, 1.22, 1.775, .175, 1.47, 2.4, 2.4), (-2.0, 1.255, 1.875, .222, 1.51, 2.4, 2.4), (-1.5, 1.265, 1.935, .255, 1.55, 2.5, 2.4), (-1.0, 1.19, 1.98, .335, 1.55, 2.7, 2.5), (-.5, .985, 2.02, .420, 1.50, 3.0, 2.7), (0, .790, 2.05, .505, 1.45, 3.6, 3.0), (.5, .655, 2.08, .612, 1.35, 4.4, 3.5), (1.0, .575, 2.10, .690, 1.28, 5.2, 4.0), (1.5, .565, 2.125, .735, 1.25, 5.8, 4.6), (2.0, .585, 2.145, .758, 1.25, 6.0, 5.2), (2.5, .612, 2.155, .765, 1.25, 6.0, 5.6), (3.0, .630, 2.16, .766, 1.25, 5.8, 5.4), (3.3, .642, 2.15, .760, 1.25, 5.2, 5.0), (3.52, .653, 2.10, .748, 1.25, 4.3, 4.5), (3.75, .672, 1.955, .728, 1.24, 3.4, 4.0), (4.0, .705, 1.69, .692, 1.22, 2.9, 3.5), (4.25, .738, 1.535, .635, 1.19, 2.8, 3.1), (4.5, .778, 1.465, .562, 1.165, 2.7, 2.9), (4.72, .824, 1.41, .488, 1.15, 2.6, 2.7), (4.90, .868, 1.365, .412, 1.135, 2.5, 2.6)]
COWL = [(-1.30, 1.955, 2.02, .06, 1.98, 2.2, 2.2), (-1.20, 1.90, 2.065, .30, 1.98, 2.4, 2.4), (-1.0, 1.87, 2.13, .50, 2.0, 2.8, 2.6), (-.75, 1.86, 2.22, .595, 2.02, 3.0, 2.8), (-.5, 1.86, 2.31, .630, 2.04, 3.2, 3.0), (0, 1.86, 2.43, .660, 2.06, 3.4, 3.0), (.5, 1.88, 2.51, .695, 2.08, 3.5, 3.0), (.9, 1.98, 2.55, .690, 2.10, 3.4, 3.0), (1.1, 1.90, 2.56, .620, 2.08, 3.2, 3.0), (1.32, 1.92, 2.565, .535, 2.08, 3.0, 3.0), (1.75, 1.94, 2.55, .515, 2.08, 2.8, 3.0), (2.0, 1.94, 2.505, .480, 2.08, 2.6, 3.0), (2.25, 1.96, 2.43, .385, 2.08, 2.5, 3.0), (2.5, 1.98, 2.36, .270, 2.08, 2.4, 3.0), (2.75, 2.0, 2.325, .175, 2.10, 2.4, 3.0), (3.0, 2.0, 2.305, .135, 2.10, 2.4, 3.0), (3.35, 2.0, 2.265, .115, 2.10, 2.3, 3.0), (3.55, 1.99, 2.17, .085, 2.06, 2.2, 3.0), (3.68, 1.97, 2.04, .035, 2.0, 2.0, 3.0)]


def openings(hull):
    """Doors and windows, each as a line round it in (x, share)."""
    side = lambda shape, r: np.array([(x, hull.of_side(x, z)) for x, z in fine(rounded(shape, r), .03)]); front = lambda shape, r: np.array([hull.of_front(y, z, 3.3, 4.6) for y, z in fine(rounded(shape, r), .03)])
    return dict(door=side([(1.93, .945), (3.05, .945), (3.05, 1.935), (1.93, 1.935)], .07), upper=side([(3.215, 1.60), (3.50, 1.60), (3.40, 2.0), (3.215, 2.0)], .045), lower=side([(3.215, 1.555), (3.215, 1.30), (3.60, 1.30), (3.515, 1.555)], (.03, .10, .10, .03)), chin=side([(3.80, 1.01), (4.14, 1.03), (4.11, 1.29), (3.79, 1.31)], .055), screen=front([(.042, 1.58), (.30, 1.575), (.655, 1.52), (.668, 1.66), (.602, 1.985), (.30, 2.035), (.042, 2.045)], (.04, .3, .06, .3, .06, .3, .04)))


#: Where the air goes into the engine: the middle of that hole, and the way it looks.
MOUTH, WAY = Vector((1.045, .585, 2.250)), Vector((.42, .90, .10)).normalized()


def mouth(cowl):
    """The hole for it, as a line on the cowling in (x, share)."""
    p, _, f, _ = sheet(cowl, .4, 1.8); tree = BVHTree.FromPolygons([tuple(v) for v in p], [tuple(int(i) for i in t) for t in f]); side = WAY.cross(Vector((0, 0, 1))).normalized(); up = side.cross(WAY); out = []
    for a in np.linspace(0, 2 * math.pi, 48, endpoint=False): q = MOUTH + side * .180 * math.cos(a) + up * .180 * math.sin(a); hit = tree.ray_cast(q + WAY * .4, -WAY)[0]; out.append((hit.x, cowl.of_side(hit.x, hit.z)))
    return np.array(out)


def tucked(hull, p, f, from_=.57, under=.016):
    """What lies inside the hull goes, so that nobody sees it from the cabin. The edge that is left ends right under the skin."""
    p = p.copy(); deep = np.zeros(len(p), bool)
    for k, (x, y, z) in enumerate(p):
        if x < from_: continue
        i = min(len(hull.x) - 1, int(np.searchsorted(hull.x, x))); wide, high = hull.y[i], hull.z[i]
        if z > high[-1] - under or abs(y) > np.interp(z, high, wide) - under: continue
        j = int(np.argmin((wide - y) ** 2 + (high - z) ** 2)); a, b = max(0, j - 1), min(len(wide) - 1, j + 1); d = np.array([wide[b] - wide[a], high[b] - high[a]]); d /= np.linalg.norm(d); deep[k] = True; p[k, 1:] = max(0, wide[j] - d[1] * under), high[j] + d[0] * under
    return p, f[~deep[f].all(1)]


def lips(own, skin, line, r=.011, off=.0, flat=.8): p = skin.at(line[:, 0], line[:, 1]); n = skin.out(line[:, 0], line[:, 1]); return bead(own, p + n * off, n, r, 6, True, flat)


def jamb(name, look, skin, line, deep, off=0.0):
    """The edge of a hole, as deep as the wall is thick."""
    p, n = skin.at(line[:, 0], line[:, 1]), skin.out(line[:, 0], line[:, 1]); a, b = p + n * off, p + n * (off - deep); k = len(p); o = mesh_of(name, look, np.r_[a, b], [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)]); return o


def wheel(rubber, steel, at, r, wide, hub):
    x, y, z = at; w = wide / 2; tyre = [(hub, -w * .80), (hub + (r - hub) * .30, -w * .98), (hub + (r - hub) * .62, -w), (r - .030, -w * .90), (r - .008, -w * .66)]
    for k in range(4): c = -w * .52 + k * w * .347; tyre += [(r, c - w * .10), (r, c + w * .10), (r - .007, c + w * .13), (r - .007, c + w * .22)]
    tyre = [t for t in tyre if t[1] < w * .60]; tyre += [(a, -b) for a, b in tyre[4::-1]]; turned(rubber, [*tyre], (x, y, z), (0, 1, 0), 40)
    for s in (1, -1): turned(steel, [(hub, s * w * .80), (hub * .93, s * w * .90), (hub * .84, s * w * .62), (hub * .50, s * w * .50), (hub * .42, s * w * .86), (hub * .22, s * w * .95), (0, s * w * .95)], (x, y, z), (0, 1, 0), 28); [steel.bar((x + hub * .66 * math.cos(q), y + s * w * .50, z + hub * .66 * math.sin(q)), (x + hub * .66 * math.cos(q), y + s * w * .66, z + hub * .66 * math.sin(q)), hub * .06, n=6) for q in np.arange(8) * math.pi / 4]


def wing(name, look, rows, across):
    """Something thin that air flows along: rows of (front, back, half as thick, how far along). `across` puts (along the air, thickness, how far) in its place."""
    t = 1 - np.cos(np.linspace(0, math.pi / 2, 12)) ; thick = lambda s: 2.6 * (.2969 * np.sqrt(s) - .126 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1036 * s ** 4) * 1.95; ring = [(s, thick(s)) for s in t] + [(s, -thick(s)) for s in t[-2:0:-1]]; k = len(ring); v = [across(a + (b - a) * s, w * h, d) for a, b, w, d in rows for s, h in ring]; f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(rows) - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple((len(rows) - 1) * k + j for j in range(k))]
    o = mesh_of(name, look, v, f); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 4]); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o


def build():
    """Everything: what is on both sides, what there is only one of, and its glass."""
    hull, cowl = Skin(HULL), Skin(COWL, .07); hole = openings(hull); order = ['door', 'upper', 'lower', 'chin', 'screen']; both, one, panes = [], [], []
    # The hull, in two pieces: the picture of the long tail would not fit beside the rest.
    p, uv, f, cut = sheet(hull, -1.32, 4.90, [hole[k] for k in order]); both.append(mesh_of('hull', 'paint', *(lambda a, b, c: (a, c, b))(*trim(p, uv, f)))); p2, uv2, f2, _ = sheet(hull, -4.95, -1.32, step_=(.10, .05)); both.append(mesh_of('boom', 'paint', *(lambda a, b, c: (a, c, b))(*trim(p2, uv2, f2)))); p3, uv3, f3, _ = sheet(cowl, -1.30, 3.68, [mouth(cowl)], step_=(.075, .055)); p3, f3 = tucked(hull, p3, f3); both.append(mesh_of('cowl', 'paint', *(lambda a, b, c: (a, c, b))(*trim(p3, uv3, f3))))
    panes += [(p - hull.out(uv[:, 0], uv[:, 1] / np.interp(uv[:, 0], hull.x, hull.long) + .5) * .010, q) for q in cut[1:]]
    seals = Own('seals', 'rubber'); [lips(seals, hull, hole[k], .0135 if k == 'screen' else .011) for k in order[1:]]; lips(seals, hull, hole['door'], .010, -.004)
    both.append(jamb('jamb', 'paint', hull, hole['door'], .055)); [both.append(jamb(f'jamb{i}', 'dark', hull, hole[k], .045)) for i, k in enumerate(order[1:])]
    # What one sees through the door: the wall has an inside.
    q, quv, qf, _ = sheet(hull, .56, 4.05, [hole[k] for k in order], step_=(.16, .12), off=-.055); q, quv, qf = trim(q, quv, qf); both.append(mesh_of('lining', 'wall', q, qf[:, ::-1], quv))
    # The door has been slid back, and stands a hand in front of the wall.
    shape = np.array([(x, hull.of_side(x, z)) for x, z in fine(rounded([(.66, .925), (1.86, .925), (1.86, 1.965), (.66, 1.965)], .07), .03)]); pane = np.array([(x, hull.of_side(x, z)) for x, z in fine(rounded([(.98, 1.27), (1.60, 1.27), (1.60, 1.80), (.98, 1.80)], .09), .03)]); d, duv, df, dcut = sheet(hull, .60, 1.92, [pane], shape, off=.042); both.append(mesh_of('slide', 'paint', *(lambda a, b, c: (a, c, b))(*trim(d, duv, df)))); both += [jamb('slide-edge', 'paint', hull, shape, .036, .042), jamb('slide-hole', 'dark', hull, pane, .03, .042)]; lips(seals, hull, pane, .011, .042); both.append(mesh_of('slide-dark', 'hole', *(lambda a, b, c: (a - hull.out(b[:, 0], b[:, 1] / np.interp(b[:, 0], hull.x, hull.long) + .5) * .030, c))(*trim(d, duv, dcut[0])))); panes.append((d - .004 * hull.out(duv[:, 0], duv[:, 1] / np.interp(duv[:, 0], hull.x, hull.long) + .5), dcut[0]))
    rails = Own('rails', 'steel')
    for z in (.905, 1.998): x = np.linspace(.58, 3.10, 30); t = np.array([hull.of_side(q, z) for q in x]); n = hull.out(x, t); bead(rails, hull.at(x, t) + n * .016, n, .013, 6, False)
    handle = Own('handle', 'dark'); [bead(handle, np.array([hull.at(x, hull.of_side(x, z))[0] + hull.out(x, hull.of_side(x, z))[0] * h for x, z, h in line]), np.tile((0, 1.0, .01), (len(line), 1)), .009, 6, False) for line in ([(1.74, 1.40, .04), (1.74, 1.41, .075), (1.74, 1.52, .075), (1.74, 1.53, .04)], [(3.17, 1.24, .0), (3.17, 1.25, .035), (3.17, 1.40, .035), (3.17, 1.41, .0)])]
    # Engines: where the air goes in, and where the fire comes out.
    ring, dark, fan = Own('intake', 'steel'), Own('intake-dark', 'hole'), Own('fan', 'cast'); way, at = WAY, MOUTH; turned(ring, [(.150, -.16), (.158, -.04), (.166, .030), (.178, .050), (.192, .054), (.204, .044), (.212, .020), (.220, -.10)], at, way, 44); turned(dark, [(.152, -.150), (0, -.152)], at, way, 32); side = way.cross(Vector((0, 0, 1))).normalized(); up = side.cross(way); deep = at - way * .115
    for k in range(17): a = k * 2 * math.pi / 17; r = side * math.cos(a) + up * math.sin(a); c = side * -math.sin(a) + up * math.cos(a); v = [fan.b.verts.new(deep + way * h + r * s + c * w) for s, w, h in ((.045, -.008, -.010), (.148, -.022, -.018), (.148, .020, .012), (.045, .008, .010))]; fan.b.faces.new(v)
    turned(fan, [(.050, -.02), (.048, .012), (.030, .040), (0, .050)], deep, way, 20)
    pipe, soot = Own('exhaust', 'burnt'), Own('exhaust-in', 'hole'); s = np.linspace(0, 1, 16)[:, None]; a, b, c, e = (np.array(q) for q in ((-.10, .40, 2.13), (-.55, .47, 2.12), (-.86, .58, 2.16), (-1.00, .73, 2.44))); line = (1 - s) ** 3 * a + 3 * s * (1 - s) ** 2 * b + 3 * s * s * (1 - s) * c + s ** 3 * e
    for own, out in ((pipe, 0), (soot, -.014)):
        d_ = np.gradient(line, axis=0); d_ /= np.linalg.norm(d_, axis=1, keepdims=True); rings = []
        for k, (q, w) in enumerate(zip(line, d_)): m = Vector(w).to_track_quat('Z', 'Y').to_matrix(); r = .165 + .045 * (k / 15) ** 2 + (.010 if k == 15 else 0) + out; rings.append([own.b.verts.new(Vector(q) + m @ Vector((r * math.cos(g), r * 1.05 * math.sin(g), 0))) for g in np.linspace(0, 2 * math.pi, 32, endpoint=False)])
        for i, (m, o) in enumerate(zip(rings, rings[1:])): [own.b.faces.new((m[j], m[(j + 1) % 32], o[(j + 1) % 32], o[j])) for j in range(32)]
        if out: own.b.faces.new(rings[2])
        else: last = rings[-1]; mid = Vector(line[-1]); rim = [own.b.verts.new(mid + (v.co - mid) * (1 - .018 / .25)) for v in last]; [own.b.faces.new((last[j], last[(j + 1) % 32], rim[(j + 1) % 32], rim[j])) for j in range(32)]
    # Its legs.
    leg, shine, joint, tyre, hub = Own('legs', 'white'), Own('pistons', 'chrome'), Own('joints', 'cast'), Own('tyres', 'rubber'), Own('hubs', 'white'); foot = Vector((.65, .985, .30)); high = Vector((.46, .735, 1.46)); mid = foot.lerp(high, .42)
    leg.bar(mid, high, .046, n=20); shine.bar(foot, mid, .027, n=18); joint.bar(mid - (high - foot).normalized() * .03, mid + (high - foot).normalized() * .02, .054, n=20); [leg.bar(foot, q, .030, .036, n=16) for q in ((.24, .36, .72), (1.14, .54, .62))]; [turned(joint, [(0, -.04), (.052, -.035), (.055, 0), (.052, .035), (0, .04)], q, w, 16) for q, w in ((foot, (0, 0, 1)), (high, (1, .3, 0)), ((.24, .36, .72), (1, 0, 0)), ((1.14, .54, .62), (1, 0, 0)))]
    joint.bar((.65, .93, .262), (.65, 1.10, .262), .036, n=16); wheel(tyre, hub, (.65, 1.13, .262), .262, .185, .118); joint.bar((.70, 1.0, .42), (.72, .80, .74), .008, n=6); wheel(tyre, hub, (3.10, .148, .170), .170, .105, .078)
    # Small things on both sides: a step, a wiper, and the tube that feels how fast it flies.
    steps = Own('steps', 'steel').bar((2.02, .885, .70), (2.95, .885, .70), .019, n=10); [steps.bar((x, .60, .64), (x, .885, .70), .013, n=8) for x in (2.10, 2.87)]; wiper = Own('wipers', 'dark'); hold = lambda y, z, off: (lambda q: Vector(hull.at(*q)[0] + hull.out(*q)[0] * off))(hull.of_front(y, z, 3.3, 4.6)); wiper.bar(hold(.11, 1.535, .012), hold(.30, 1.78, .030), .0065, .004, n=6); wiper.bar(hold(.215, 1.62, .016), hold(.375, 1.915, .016), .006, n=6); turned(wiper, [(.022, -.01), (.020, .018), (0, .022)], hold(.11, 1.535, .0), (.7, 0, .7), 12)
    eye = Own('lamps', 'dial'); q = hull.at(.10, hull.of_side(.10, .98))[0]; turned(eye, [(.040, -.02), (.040, .006), (.030, .034), (0, .046)], Vector(q), Vector(hull.out(.10, hull.of_side(.10, .98))[0]), 20); feel = Own('pitot', 'steel').bar((4.62, .30, 1.41), (4.68, .315, 1.50), .012, .009, n=8).bar((4.66, .315, 1.495), (4.90, .315, 1.495), .010, .007, n=8)
    both += [q.done() for q in (rails, handle, ring, right_way(dark), fan, pipe, soot, leg, shine, joint, right_way(tyre), right_way(hub), steps, wiper, right_way(eye), feel, right_way(seals))]
    # --- what there is one of ---
    tip = Own('nose', 'radome'); row = lambda x: hull.at(np.full(41, x), np.linspace(0, 1, 41)); r = row(4.896); base = np.r_[r, (r * (1, -1, 1))[-2:0:-1]]; mid = np.array([0, 0, 1.128]); n = len(base); rings = [[tip.b.verts.new((4.896 + .50 * t, q[1] * k * 1.004, mid[2] - .055 * t * t + (q[2] - mid[2]) * k * 1.004)) for q in base] for t in (0, .12, .25, .40, .55, .69, .81, .90, .96, .99) for k in (math.sqrt(1 - t * t),)]; end = tip.b.verts.new((5.396, 0, mid[2] - .055)); [tip.b.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for a, b in zip(rings, rings[1:]) for i in range(n)]; [tip.b.faces.new((rings[-1][i], rings[-1][(i + 1) % n], end)) for i in range(n)]; belt = Own('nose-ring', 'dark'); bead(belt, base + (0.002, 0, 0), base - mid - (4.896, 0, 0), .007, 6)
    fin = wing('fin', 'paint', [(-3.55, -4.72, .030, 1.52), (-3.98, -4.86, .060, 1.74), (-4.28, -4.99, .066, 1.92), (-4.50, -5.13, .066, 2.08), (-4.68, -5.25, .064, 2.24), (-4.80, -5.32, .060, 2.38)], lambda x, y, z: (x, y, z)); plane = wing('stabiliser', 'red', [(-5.02, -5.58, .034, 0), (-5.10, -5.60, .030, -.85), (-5.13, -5.60, .024, -1.06), (-5.20, -5.56, .008, -1.115)], lambda x, y, z: (x, z, 2.385 + y))
    pod = Own('gearbox', 'red'); turned(pod, [(0, -.56), (.040, -.53), (.080, -.42), (.112, -.22), (.128, 0), (.120, .17), (.090, .30), (.045, .37), (0, .39)], (-5.10, 0, 2.385), (1, 0, 0), 28); hubs = Own('tail-hub', 'steel').bar((TAIL[0], .08, TAIL[2]), (TAIL[0], .42, TAIL[2]), .042, n=18); turned(hubs, [(0, -.05), (.085, -.045), (.092, 0), (.080, .035), (.040, .06), (0, .065)], (TAIL[0], TAIL[1], TAIL[2]), (0, 1, 0), 24); [hubs.bar((TAIL[0], TAIL[1], TAIL[2]), (TAIL[0] + .24 * math.cos(a), TAIL[1], TAIL[2] + .24 * math.sin(a)), .026, .020, n=10).bar((TAIL[0] + .10 * math.cos(a + .30), TAIL[1] - .07, TAIL[2] + .10 * math.sin(a + .30)), (TAIL[0] + .19 * math.cos(a + .22), TAIL[1] - .01, TAIL[2] + .19 * math.sin(a + .22)), .008, n=6) for a in np.arange(4) * math.pi / 2]
    w = Vector(WINCH); hoist = Own('hoist', 'cast').bar((2.42, -.50, 2.17), w + Vector((0, .04, .075)), .034, .028, n=14).bar((2.62, -.55, 2.13), w + Vector((.02, .22, .06)), .015, n=8).bar((2.22, -.55, 2.13), w + Vector((-.02, .22, .06)), .015, n=8).bar(w + Vector((0, 0, -.13)), w + Vector((0, 0, -.05)), .020, .026, n=12); drum = Own('drum', 'white'); turned(drum, [(0, -.22), (.034, -.212), (.060, -.185), (.077, -.14), (.084, -.08), (.084, .05), (.074, .12), (.050, .175), (.022, .20), (0, .205)], w + Vector((.0, .02, .0)), (1, 0, 0), 32); turned(hoist, [(.0835, -.012), (.089, -.010), (.089, .010), (.0835, .012)], w + Vector((0, .02, 0)), (1, 0, 0), 32)
    nose_leg = Own('nose-leg', 'white').bar((3.10, 0, .66), (3.10, 0, .40), .044, n=20); nose_pin = Own('nose-pin', 'chrome').bar((3.10, 0, .42), (3.10, 0, .20), .027, n=18); nose_joint = Own('nose-joint', 'cast').bar((3.10, 0, .43), (3.10, 0, .39), .052, n=20).bar((3.10, -.16, .170), (3.10, .16, .170), .026, n=14).bar((3.10, 0, .24), (3.10, 0, .14), .040, n=16).bar((3.055, 0, .40), (2.965, 0, .31), .013, n=8).bar((2.965, 0, .31), (3.06, 0, .20), .013, n=8)
    lamp = Own('search', 'dark').bar((4.36, 0, .77), (4.36, 0, .66), .030, n=12); turned(lamp, [(0, -.10), (.055, -.095), (.082, -.04), (.088, .06), (.080, .065)], (4.37, 0, .615), (1, 0, -.30), 28); glassy = Own('search-glass', 'chrome'); turned(glassy, [(.080, .058), (.045, .046), (0, .040)], (4.37, 0, .615), (1, 0, -.30), 24)
    bits = Own('antennas', 'dark'); [bits.plate([(0, 0)], 0, 0) if False else bits.b.faces.new([bits.b.verts.new((x + a, s * .008 * k, z + h)) for a, h, k in shape]) for x, z, up in ((-2.45, 1.80, 1), (3.0, 2.29, 1), (1.55, .585, -1)) for s in (1, -1) for shape in ([(.10, 0, 1), (-.10, 0, 1), (-.12, up * .19, .3), (-.03, up * .19, .3)],)]; bits.bar((3.62, 0, 2.02), (3.80, 0, 2.12), .010, n=6); beacon = Own('beacon', 'red'); turned(beacon, [(.040, 0), (.040, .03), (.030, .062), (0, .072)], (-1.75, 0, 1.895), (0, 0, 1), 20)
    # Its rotor: a star of forged arms, the rods that tilt the blades, and the dampers between them.
    top, tilt, cuff = Own('head', 'cast'), Own('head-rods', 'steel'), Own('head-cuffs', 'dark'); x, _, z = HEAD; top.bar((x, 0, 2.48), (x, 0, 2.80), .075, n=24); turned(top, [(.30, -.012), (.30, .012), (.20, .030), (.09, .04), (.09, -.05), (.22, -.03)], (x, 0, 2.605), (0, 0, 1), 36, True); turned(top, [(0, -.055), (.150, -.050), (.185, 0), (.150, .050), (.085, .075), (.075, .12), (.050, .145), (0, .15)], (x, 0, z), (0, 0, 1), 32)
    for a in np.arange(4) * math.pi / 2 + math.pi / 4:
        r, s = Vector((math.cos(a), math.sin(a), .045)), Vector((-math.sin(a), math.cos(a), 0)); c = Vector((x, 0, z)); top.bar(c + r * .12, c + r * .46, .072, .050, n=16).bar(c + r * .44, c + r * .52, .078, n=20); cuff.bar(c + r * .52, c + r * .78, .056, .046, n=18)
        tilt.bar(c + r * .50 + s * .125 + Vector((0, 0, -.01)), Vector((x, 0, 2.61)) + r * .27 + s * .10, .012, n=8).bar(c + r * .50 + s * .03, c + r * .50 + s * .14 + Vector((0, 0, -.01)), .020, .014, n=8).bar(c + r * .20 + s * .11 + Vector((0, 0, .03)), c + r * .62 + s * .085 + Vector((0, 0, .03)), .021, n=10).bar(c + r * .30 + s * .10 + Vector((0, 0, .03)), c + r * .46 + s * .095 + Vector((0, 0, .03)), .031, n=12)
    one += [q.done() for q in (right_way(tip), belt, right_way(pod), right_way(hubs), hoist, right_way(drum), nose_leg, nose_pin, nose_joint, right_way(lamp), glassy, bits, right_way(beacon), right_way(top), tilt, right_way(cuff))] + [fin, plane] + cabin(hull); return hull, both, one, panes


def cabin(hull):
    """Floor, back wall and roof of the cabin, two seats in front, a bench, and what the pilot looks at."""
    room, rug = Own('room', 'wall'), Own('rug', 'dark'); wide = lambda x, z: float(np.interp(z, *(lambda i: (hull.z[i], hull.y[i]))(int(np.searchsorted(hull.x, x))))) - .035
    for own, lo, hi, z0, z1 in ((room, .60, 3.95, .86, .93), (rug, .66, 3.08, .93, .945), (room, .60, 3.35, 2.015, 2.04)):
        x = np.linspace(lo, hi, 18); line = [(q, wide(q, max(z0, .90) if z0 < 1 else 2.03)) for q in x]; line += [(a, -b) for a, b in line[::-1]]; a, b = ([own.b.verts.new((q, y, z)) for q, y in line] for z in (z0, z1)); n = len(line); own.b.faces.new(a); own.b.faces.new(b[::-1]); [own.b.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    row = hull.at(np.full(60, .60), np.linspace(0, 1, 60)); row = np.r_[row, (row * (1, -1, 1))[-2:0:-1]]; mid = np.array([.60, 0, 1.35]); room.b.faces.new([room.b.verts.new(tuple(mid + (q - mid) * .955)) for q in row]); right_way(room); right_way(rug); rug.box((3.80, -.50, .93), (3.98, .50, 1.34)).box((3.70, -.50, 1.34), (3.99, .50, 1.44)).box((3.05, -.08, .93), (3.75, .08, 1.12)); seat, belt, dial = Own('seats', 'seat'), Own('straps', 'ink'), Own('dials', 'dial')
    for y in (-.34, .34): seat.box((3.10, y - .21, 1.12), (3.52, y + .21, 1.24)).box((3.02, y - .21, 1.2), (3.12, y + .21, 1.78)).box((3.02, y - .11, 1.80), (3.10, y + .11, 1.95)); rug.box((3.16, y - .16, .93), (3.46, y + .16, 1.12)).bar((3.60, y, 1.0), (3.56, y, 1.36), .014, n=8).bar((3.56, y, 1.34), (3.56, y, 1.42), .021, n=8); [dial.bar((3.704, y + a, h), (3.694, y + a, h), .036, n=16) for a in (-.10, 0, .10) for h in (1.39,)]
    seat.box((.68, -.58, 1.16), (1.02, .58, 1.24)).box((.63, -.58, 1.2), (.70, .58, 1.72)); [belt.box((.70, y - .02, 1.24), (.71, y + .02, 1.70)).box((.72, y - .02, 1.24), (1.0, y + .02, 1.246)) for y in (-.42, -.14, .14, .42)]; return [room.done(), rug.done(round_=.02), seat.done(round_=.03), belt.done(), dial.done()]


# --- its paint ------------------------------------------------------------------------------------

#: Where one sheet of metal ends and the next begins: across the hull at these places, and along it at these heights, from here to there.
ACROSS = {'hull': (-.92, -.30, .28, .62, 3.13, 3.70, 4.28), 'boom': (-4.35, -3.70, -3.05, -2.40, -1.80), 'cowl': (-.62, .10, .78, 1.36, 2.12, 2.80), 'slide': ()}
ALONG = {'hull': ((.80, -.30, 4.28), (2.045, -.30, 3.40), (1.42, -1.32, .62)), 'boom': ((1.36, -4.6, -1.32), (1.70, -3.7, -1.32)), 'cowl': ((2.12, -.9, 2.4), (2.40, -.62, 1.36)), 'slide': ()}
#: Hatches: the middle, half as long, half as high, how round.
HATCHES = {'hull': ((-.02, 1.68, .20, .16, .03), (.10, 1.10, .075, .075, .075), (4.50, 1.10, .13, .10, .03), (-.62, 1.60, .20, .12, .03)), 'boom': ((-2.75, 1.53, .16, .08, .03), (-4.05, 1.50, .13, .09, .03)), 'cowl': ((.44, 2.27, .22, .10, .03), (-.28, 2.23, .20, .09, .03)), 'slide': ()}


def metal(part, p, n):
    """How high the metal is at every point, in metres, and how much of it is a gap, a screw, and what lies close to one."""
    x, y, z = p[:, 0], np.abs(p[:, 1]), p[:, 2]; h, gap, screw, near = (np.zeros(len(p), np.float32) for _ in range(4)); steep = np.abs(n[:, 1]) > .62; round_ = np.where(steep, z, y + 5)
    def rivets(d, s, pitch, r=.0048):
        q = np.hypot(d, (s / pitch - np.floor(s / pitch) - .5) * pitch); nonlocal h, screw; k = np.clip(1 - (q / r) ** 2, 0, 1); h = np.maximum(h, .00075 * np.sqrt(k)); screw = np.maximum(screw, step(q, r * 1.7, r * .9))
    def line(d, ok):
        nonlocal h, gap, near; k = np.exp(-(d / .0026) ** 2) * ok; h -= .0016 * k; gap = np.maximum(gap, k); near = np.maximum(near, np.exp(-np.abs(d) / .020) * ok)
    for a in ACROSS[part]:
        d = x - a; line(d, 1.0)
        for s in (-.016, .016): rivets(d - s, round_, .034)
    for a in np.arange(-4.9, 4.9, .31):
        if all(abs(a - b) > .10 for b in ACROSS[part]): rivets(x - a, round_, .050, .0040)
    for a, lo, hi in ALONG[part]:
        ok = steep & (x > lo) & (x < hi); d = np.where(ok, z - a, 9); line(d, ok)
        for s in (-.016, .016): rivets(d - s, x, .034)
    for cx, cz, w, t, r in HATCHES[part]:
        q = np.maximum(np.abs(np.c_[x - cx, z - cz]) - (w - r, t - r), 0); d = np.where(steep, np.hypot(*q.T) + np.minimum(np.maximum(np.abs(x - cx) - w, np.abs(z - cz) - t) + r, 0) - r, 9); line(d, steep); a = np.arctan2(z - cz, x - cx); s = np.where(np.abs(x - cx) / w > np.abs(z - cz) / t, z, x) if r < .07 else a * r; rivets(d + .016, s, .060, .0052)
    if part == 'slide': d = np.maximum(np.maximum(.66 - x, x - 1.86), np.maximum(.925 - z, z - 1.965)); [rivets(d + q, np.where(np.minimum(x - .66, 1.86 - x) < np.minimum(z - .925, 1.965 - z), z, x), .042, .0045) for q in (.030,)]
    # And no sheet of metal is quite flat between its rivets.
    return h + .0011 * (grain(p, 3.6, 2, 5) - .5), gap, screw, near


def painted(who, marks, place, slope, shade, known, pixel):
    """Colour, roughness, metal and height of every point of its picture. There are millions of them, so several are painted at the same time."""
    all_ = [q[known] for q in (who, place, slope, shade)]; parts = np.array_split(np.arange(len(all_[0])), max(1, len(all_[0]) // 150000))
    with ThreadPoolExecutor(4) as hands: done = list(hands.map(lambda i: some(marks, pixel, *(q[i] for q in all_)), parts))
    return [np.concatenate(q) for q in zip(*done)]


def some(marks, pixel, k, p, n, a):
    x, y, z = p.T; c, r, m, h = np.zeros((len(p), 3), np.float32), np.zeros(len(p), np.float32), np.zeros(len(p), np.float32), np.zeros(len(p), np.float32); dirt, chips = np.zeros(len(p), np.float32), np.zeros(len(p), np.float32)
    for i, (name, look) in enumerate(marks):
        own = k == i; c[own], r[own], m[own] = LOOKS[look]
        if name in ACROSS: h[own], gap, screw, near = metal(name, p[own], n[own]); q = p[own]; g = grain(q, 14, 4, 3); dirt[own] = np.maximum(.80 * gap, .42 * near * step(g, .30, .75)) + .22 * screw * step(grain(q, 5, 2, 6), .3, .6); chips[own] = screw * step(grain(q, 9, 3, 12), .66, .74)
        else: h[own] = (.00007 if look in ('white', 'chrome', 'radome', 'red', 'steel', 'burnt') else .0004) * (grain(p[own], 40, 3, i) - .5)
    paint = np.isin(k, [i for i, (_, look) in enumerate(marks) if look == 'paint']); boom = np.isin(k, [i for i, (q, _) in enumerate(marks) if q in ('boom', 'fin')]); low = np.isin(k, [i for i, (q, _) in enumerate(marks) if q in ('hull', 'jamb')])
    # Yellow, with a red band that has thin white edges, a red tail, and a belly on which one does not see the oil.
    def lay(colour, d, ok):
        """Paint up to a line, `d` metres inside it, as sharp as the picture can hold."""
        k = np.clip(d / pixel + .5, 0, 1) * ok; c[:] = c * (1 - k[:, None]) + colour * k[:, None]
    d = np.abs(z - .905 - .055 * np.clip(x - 3.0, 0, 3) - .425 * step(-x, -.30, 1.30)); side = paint & (low | boom) & (x > -3.0) & (np.abs(y) > .05); lay(WHITE, .062 - d, side); lay(RED, .048 - d, side); lay(DARK, .745 - z, low & (x > .2)); r[low & (x > .2) & (z < .745)] = .42; back = -4.10 - (z - 1.45) * .55 - x; lay(WHITE, back + .055, boom); lay(RED, back, boom); d = np.abs(x + 3.21); lay(WHITE, .230 - d, boom); lay(RED, .190 - d, boom); d = np.abs(((x * 8 + z * 8) % 1) - .5) / 8; lay(DARK, d - .031, np.isin(k, [i for i, (q, _) in enumerate(marks) if q == 'cowl']) & (np.abs(x - 1.50) < .10) & (np.abs(y) > .2) & (z > 2.2))
    # What the weather did: fine dust everywhere, streaks below everything that leaks, soot behind the engines, and scratches where people climb in.
    big, small = grain(p, 1.7, 4, 21), grain(p, 24, 4, 22); streak = grain(p * np.array([1, 1, .10]), 30, 3, 23); skin = np.isin(k, [i for i, (q, _) in enumerate(marks) if q in ACROSS or q in ('fin', 'slide-edge', 'jamb')]); tone = 1 + .10 * (big - .5) + .07 * (small - .5); c *= tone[:, None]
    wet = skin * step(streak, .56, .80) * step(z, 2.3, .9) * .30; soot = skin * step(x, -.15, -1.1) * step(x, -4.4, -1.4) * step(z, 1.45, 1.95) * step(grain(p * np.array([.25, 1, 1]), 6, 4, 8), .25, .75) * .62; oil = skin * step(z, 1.05, .70) * step(grain(p * np.array([.3, 1, 1]), 7, 4, 9), .42, .75) * .35; dust = skin * step(n[:, 2], .3, .95) * step(big, .35, .7) * .16; total = np.clip(dirt + wet + oil, 0, .85)
    c = c * (1 - total[:, None]) + np.array((.050, .042, .032), np.float32) * total[:, None]; c = c * (1 - soot[:, None]) + .018 * soot[:, None]; c = c * (1 - dust[:, None]) + np.array((.34, .30, .23), np.float32) * dust[:, None]; r = np.clip(r + .42 * total + .40 * soot + .30 * dust + .10 * (grain(p, 7, 4, 31) - .5), .06, 1)
    climb = skin * np.exp(-((z - .93) / .05) ** 2) * step(x, 1.75, 2.0) * step(x, 3.2, 2.95) + skin * .5 * np.exp(-((z - 1.02) / .10) ** 2) * step(x, 2.9, 3.2) * step(x, 3.8, 3.5); worn = np.maximum(chips, climb * step(grain(p, 75, 4, 33), .60, .65)); c = c * (1 - worn[:, None]) + np.array((.42, .42, .43), np.float32) * worn[:, None]; m = np.maximum(m, worn * .85); r = r * (1 - worn) + .38 * worn; h -= .0003 * worn
    # Everything that is ours by name: tyres are dusty, a pipe that has been hot is blue and brown, and a wall inside is quilted.
    of = lambda *names: np.isin(k, [i for i, (q, _) in enumerate(marks) if q in names]); t = of('tyres'); d = step(grain(p, 11, 4, 41), .35, .75) * .35; c[t] = c[t] * (1 - d[t, None]) + np.array((.16, .14, .115)) * d[t, None]; t = of('exhaust'); q = np.clip((x[t] + 1.05) / .75, 0, 1); hot = np.array([(.030, .028, .030), (.10, .085, .11), (.22, .17, .13), (.34, .30, .26)]); c[t] = np.stack([np.interp(q, (0, .22, .5, 1), hot[:, j]) for j in range(3)], 1) * (.75 + .5 * small[t, None]); t = of('lining', 'room'); q = .5 + .5 * np.cos((x[t] + z[t]) * 40) * np.cos((x[t] - z[t]) * 40); h[t] += .004 * q; c[t] *= (.80 + .20 * q)[:, None]
    t = of('legs', 'joints', 'hubs', 'nose-leg', 'nose-joint', 'steps', 'pistons', 'hoist', 'drum', 'head', 'head-rods', 'head-cuffs', 'tail-hub'); d = np.clip(step(1 - a, .25, .85) * .75 + step(grain(p, 16, 4, 43), .5, .8) * .35, 0, .8) * t; c = c * (1 - d[:, None]) + np.array((.040, .034, .027)) * d[:, None]; r = np.clip(r + .35 * d, 0, 1)
    c *= (.35 + .65 * a)[:, None]; return c.astype(np.float32), r, m, h


def picture(o, marks, twin):
    """Lays everything out on one sheet, and paints it."""
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; laid = np.empty(len(o.data.polygons), np.int32); o.data.attributes['laid'].data.foreach_get('value', laid)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); b = bmesh.from_edit_mesh(o.data); b.faces.ensure_lookup_table(); [f.select_set(not laid[f.index]) for f in b.faces]; bmesh.update_edit_mesh(o.data); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0006, area_weight=.2); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=.0010, margin_method='ADD', shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    who = Image.new('I', (SIZE, SIZE), -1); pen = ImageDraw.Draw(who); uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * SIZE - .5; which = np.empty(len(o.data.polygons), np.int32); o.data.attributes['part'].data.foreach_get('value', which)
    for f, k in zip(o.data.polygons, which): pen.polygon([tuple(uv[i]) for i in f.loop_indices], fill=int(k))
    who = np.array(who); known = who >= 0; place = bake(o, None, SIZE, 'EMIT', glow(of_place)); slope = bake(o, None, SIZE, 'EMIT', glow(of_slope)); lit(o); s = bpy.context.scene; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = .7; away = np.array([marks[k][0].startswith('say') for k in which]); far = np.zeros(len(o.data.vertices), bool); far[[v for f in np.flatnonzero(away) for v in o.data.polygons[f].vertices]] = True; lift = lambda by: ([setattr(o.data.vertices[v].co, 'z', o.data.vertices[v].co.z + by) for v in np.flatnonzero(far)], o.data.update()); lift(50)
    # Letters throw no shade: both sides share the picture, and there they would be the wrong way round.
    twin.hide_render = False; shade = bake(o, None, SIZE, 'AO', samples=24)[..., 0]; lift(-50)
    hit = known & (np.abs(place).sum(-1) > 1e-6); near = known & np.roll(known, 1, 1); long_ = np.linalg.norm(place - np.roll(place, 1, 1), axis=-1); pixel = float(np.median(long_[near & hit & (who == 0)])); print('used', round(float(known.mean()), 2), 'a pixel is', round(pixel * 1000, 2), 'mm'); c, r, m, h = painted(who, marks, place, slope, shade, known, pixel); colour, rough, metal_, high = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE), np.float32), np.zeros((SIZE, SIZE), np.float32), np.zeros((SIZE, SIZE), np.float32); colour[known], rough[known], metal_[known], high[known] = c, r, m, h
    # How steep it is from one point of the picture to the next. Where a piece ends, or the next point is far away, it is flat.
    def rise(ax):
        fore, back = np.roll(high, -1, ax), np.roll(high, 1, ax); ok = (np.roll(who, -1, ax) == who) & (np.roll(who, 1, ax) == who) & (np.linalg.norm(np.roll(place, -1, ax) - np.roll(place, 1, ax), axis=-1) < pixel * 4); return np.where(ok, (fore - back) / (2 * pixel), 0)
    bump = np.stack([-rise(1), -rise(0), np.ones_like(high)], -1); bump = bump / np.linalg.norm(bump, axis=-1, keepdims=True) * .5 + .5; orm = np.stack([.35 + .65 * shade, rough, metal_], -1)
    for name, a, srgb in (('colour', colour, True), ('orm', orm, False), ('normal', bump, False)): a = spread(np.clip(a, 0, 1).astype(np.float32), known.copy()); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) if srgb else a; Image.fromarray((a[::-1] * 255 + .5).astype(np.uint8)).save(WORK / f'{name}.png')
    material(o.data.materials[0], WORK)


def twin_of(o, name=None):
    """The same on the other side."""
    t = link(bpy.data.objects.new(name or o.name + '-twin', o.data.copy())); b = bmesh.new(); b.from_mesh(t.data); [setattr(v.co, 'y', -v.co.y) for v in b.verts]; bmesh.ops.reverse_faces(b, faces=b.faces); b.to_mesh(t.data); b.free(); return t


def joined(own, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in own]; bpy.context.view_layer.objects.active = own[0]
    if len(own) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; return o


def main():
    WORK.mkdir(parents=True, exist_ok=True); start(); hull, both, one, panes = build(); b = bmesh.new(); [b.from_mesh(o.data) for o in both if o.name in ('hull', 'boom', 'slide')]; right = BVHTree.FromBMesh(b); b.free(); say = []
    for text, x, z, high in (('RESCUE', -2.18, 1.590, .20), ('POPALONG', 1.26, 1.075, .115)):
        for a in (1, -1): w = Own(f'say{len(say)}', 'ink').words(text, (x, 1.4, z), high, .004, Matrix.Rotation(math.pi, 4, 'Z')).stick(right, (0, -1, 0), .0025); w = w.done(); say.append(w if a > 0 else w)
    # Letters that were pressed onto one side are written the other way round for the other.
    for w in say[1::2]:
        v = np.empty(len(w.data.vertices) * 3, np.float32); w.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); mid = (v[:, 0].min() + v[:, 0].max()) / 2; v[:, 0] = 2 * mid - v[:, 0]; b = bmesh.new(); b.from_mesh(w.data); b.verts.ensure_lookup_table()
        for q, c in zip(b.verts, v): hit = right.ray_cast(Vector((c[0], 1.6, c[2])), Vector((0, -1, 0)))[0]; q.co = (c[0], -(hit.y + (c[1] - 0) * 0 + (.0045 if q.normal.y > .3 else -.001)), c[2]) if hit else (c[0], -c[1], c[2])
        b.to_mesh(w.data); b.free()
    parts, marks = [*both, *one, *say], []; twins = {o.name for o in both}
    for k, o in enumerate(parts):
        a = o.data.attributes.new('laid', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), int(o.get('laid', 0)), np.int32)); a = o.data.attributes.new('part', 'INT', 'FACE'); a.data.foreach_set('value', np.full(len(o.data.polygons), k, np.int32)); marks.append((o.name, o['look'])); o.data.materials.clear(); o.data.shade_smooth()
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    o = joined(parts, 'all'); m = bpy.data.materials.new('machine'); m.use_nodes = True; o.data.materials.append(m); [setattr(f, 'material_index', 0) for f in o.data.polygons]; other = twin_of(o, 'shadow'); quiet = bmesh.new(); quiet.from_mesh(other.data); which = quiet.faces.layers.int['part']; bmesh.ops.delete(quiet, geom=[f for f in quiet.faces if marks[f[which]][0] not in twins], context='FACES'); quiet.to_mesh(other.data); quiet.free(); picture(o, marks, other); bpy.data.objects.remove(other); o.data.attributes.remove(o.data.attributes['laid']); p = apart(o, [q for q, _ in marks], .70)
    for name in twins: q = joined([p[name], twin_of(p[name])], name); b = bmesh.new(); b.from_mesh(q.data); bmesh.ops.remove_doubles(b, verts=[v for v in b.verts if abs(v.co.y) < 1e-5], dist=1e-5); b.to_mesh(q.data); b.free(); q.data.shade_smooth(); q.data.set_sharp_from_angle(angle=.70); p[name] = q
    glass = bpy.data.materials.new('glass'); glass.use_nodes = True; q = glass.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.03, .045, .045, 1); q['Roughness'].default_value = .04; q['Alpha'].default_value = .3; clear = []
    for v, f in panes: v, _, f = trim(v, v, f); w = mesh_of(f'pane{len(clear)}', 'glass', v, f); w.data.materials.append(glass); clear += [w, twin_of(w)]
    clear = joined(clear, 'glass'); clear.data.shade_smooth(); to = Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Translation((-1.5, 0, 0)); spin = ('head', 'head-rods', 'head-cuffs'); root = group('copter-joint', (1.5, 0, 0), [q for k, q in p.items() if k not in (*spin, 'tail-hub')] + [clear], to); group('head-joint', HEAD, [p[k] for k in spin], to, root); group('tail-joint', TAIL, [p['tail-hub']], to, root); write([root], OUT)
    show = lambda q: [round(v, 3) for v in to @ Vector(q)]; print('PLACES', {k: show(q) for k, q in dict(head=HEAD, tail=TAIL, winch=WINCH, seat=SEAT, door=DOOR, lamp=(4.46, 0, .59)).items()})


main()
