"""A ladder of aluminium, as firefighters carry one: two rails with lips, and fluted rungs that were pressed into them and welded. It is a piece
of four rungs, 1.2 metres long, that is put on top of itself as often as a ladder needs it. It has been used for years.
python3 studio/shots/ladder.py <work> <out.glb>"""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

WORK, OUT = Path(sys.argv[1]), Path(sys.argv[2]); WORK.mkdir(parents=True, exist_ok=True); N, APART, HALF, R = 2048, .3002, .205, .0172; LONG = 4 * APART
RAIL, RUNG, WELD = 1, 2, 3
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; parts = []
step = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


WIDE = 1.225


def made(name, rows, kind, along, corner):
    """A piece that goes round something, row after row. Laid flat it lies in the picture at `corner`, both in metres."""
    n, k = len(rows[0]), len(rows); v = np.concatenate(rows); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]; round_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[rows[k // 2], rows[k // 2][:1]], axis=0), axis=1))]
    uv = np.array([((along[a] + corner[0]) / WIDE, (round_[b] + corner[1]) / WIDE) for i in range(k - 1) for j in range(n) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], np.float32)
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in q) for q in f]); m.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel()); o = bpy.data.objects.new(name, m); s.collection.objects.link(o); b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free(); q = m.attributes.new('kind', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.full(len(m.vertices), kind / 10, np.float32)); parts.append(o); return o


def rounded(path, r=.0022, n=4):
    """A closed line with round corners."""
    out = []; path = np.array(path, float)
    for i, p in enumerate(path):
        a, b = path[i - 1] - p, path[(i + 1) % len(path)] - p; la, lb = np.linalg.norm(a), np.linalg.norm(b); k = min(r, la * .45, lb * .45); p0, p1 = p + a / la * k, p + b / lb * k
        for t in np.linspace(0, 1, n): out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p + t * t * p1)
    return np.array(out)


# The rail, seen from its end: x is away from the rungs, y is towards whoever climbs. It is hollow, with a lip on each side.
line = rounded([(0, -.030), (.006, -.034), (.006, -.044), (.030, -.044), (.030, -.040), (.0255, -.036), (.0255, .036), (.030, .040), (.030, .044), (.006, .044), (.006, .034), (0, .030)], .0024); ends = np.linspace(0, LONG, 25)
for r, sx in enumerate((1, -1)): made('rail', [np.c_[sx * (HALF + line[:, 0]), line[:, 1], np.full(len(line), z)] for z in ends], RAIL, ends, (.01, .01 + r * .335))
# Rungs: fluted, so that no wet boot slips.
A = np.linspace(0, 2 * math.pi, 96, endpoint=False); flute = R + .00085 * np.clip(np.cos(A * 16) * 1.6, -1, 1)
for k in range(4):
    z = (k + .5) * APART; xs = np.r_[-HALF - .002, np.linspace(-HALF + .012, HALF - .012, 14), HALF + .002]; made('rung', [np.c_[np.full(96, x), flute * np.cos(A), z + flute * np.sin(A)] for x in xs], RUNG, xs + HALF + .002, (.01 + (k % 2) * .43, .69 + (k // 2) * .125))
    for sx in (1, -1):  # Where it was pressed into the rail there is a collar, and a seam that somebody welded.
        rows = []; g = np.random.default_rng(k * 2 + (sx > 0)); bump = np.interp(np.linspace(0, 48, 48), np.arange(49), g.normal(0, .00035, 49)); a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
        for x, r in ((-.0005, .0272), (.0022, .0268), (.0036, .0245), (.0050, .0225), (.0085, .0205), (.0105, .0186), (.0110, .0165)): rr = r + (bump + .0004 * np.sin(a * 22)) * (.2 < (x / .011) < .9); rows.append(np.c_[np.full(48, sx * (HALF - x)), rr * np.cos(a), z + rr * np.sin(a)])
        made('weld', rows, WELD, np.r_[0, np.cumsum([np.linalg.norm(b[0] - a[0]) for a, b in zip(rows, rows[1:])])], (.90 + (k * 2 + (sx > 0)) * .036, .69))
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = parts[0]; o.name = o.data.name = 'ladder'; m = o.data; m.shade_smooth()
q = o.modifiers.new('sharp', 'EDGE_SPLIT'); q.split_angle = math.radians(42); bpy.ops.object.modifier_apply(modifier=q.name)
# More of itself above and below, so that the light at its ends is right.
for dz in (-LONG, LONG): c = o.copy(); c.location.z = dz; s.collection.objects.link(c)

s.render.engine = 'CYCLES'; mat = bpy.data.materials.new('ladder'); mat.use_nodes = True; t = mat.node_tree; m.materials.clear(); m.materials.append(mat); p = t.nodes['Principled BSDF']; end = t.nodes['Material Output']; e = t.nodes.new('ShaderNodeEmission')


def baked(what, kind='EMIT', samples=1, size=N):
    if kind == 'EMIT': t.links.new(what, e.inputs[0]); t.links.new(e.outputs[0], end.inputs[0])
    else: t.links.new(p.outputs[0], end.inputs[0])
    img = bpy.data.images.new('b', size, size, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples; s.render.bake.margin = 10; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=kind); a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); t.nodes.remove(i); return cv2.resize(a.reshape(size, size, 4)[::-1, :, :3].copy(), (N, N))


co = t.nodes.new('ShaderNodeTexCoord'); at = baked(co.outputs['Object']); k = t.nodes.new('ShaderNodeAttribute'); k.attribute_name = 'kind'; kind = np.rint(baked(k.outputs['Color'])[..., 0] * 10); s.world = bpy.data.worlds.new('w'); s.world.light_settings.distance = .06; ao = baked(None, 'AO', 48, N // 2)[..., 0]
# --- paint -----------------------------------------------------------------------------------------
x, y, z = (at[..., i] for i in range(3)); g = np.random.default_rng(3)


def noise(px, py, pz, cell, seed, tall=None):
    """Noise in space, that knows nothing of how the picture is laid out. Going up it starts again after one piece."""
    rng = np.random.default_rng(seed); n = max(2, round(LONG / (tall or cell))); a = rng.standard_normal((64, 64, n)).astype(np.float32); cz = LONG / n; q = [np.asarray(px / cell), np.asarray(py / cell), np.asarray(pz / cz)]; i = [np.floor(w).astype(int) for w in q]; f = [step(w - j) for w, j in zip(q, i)]; out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): out = out + a[(i[0] + dx) % 64, (i[1] + dy) % 64, (i[2] + dz) % n] * (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
    return out


rail, rung, weld = kind == RAIL, kind == RUNG, kind == WELD; along = np.where(rail, z, x); inner = np.abs(x)
# Drawn metal has fine lines the way it was drawn.
lines = np.where(rail, noise(x, y, z, .0011, 1, .06) + .6 * noise(x, y, z, .0026, 2, .05), noise(x * .02, y, z, .0011, 4) + .6 * noise(x * .05, y, z, .0026, 5)); spots = noise(x, y, z, .035, 6) * .6 + noise(x, y, z, .011, 7) * .4; fine = noise(x, y, z, .0035, 8); a = np.full((N, N, 3), (.33, .335, .345), np.float32) * (1 + .035 * lines + .05 * spots)[..., None]; rough = .40 + .045 * lines + .06 * spots; metal = np.ones((N, N), np.float32); high = lines * .25
# It went dull, and is bright again where boots and hands rub it.
dull = np.clip(.55 + .35 * spots, 0, 1) * np.where(rung, step((inner - .10) / .09), 1) * np.where(rail, 1 - .6 * step((np.abs(y) - .038) / .004), 1); a *= (1 - .30 * dull)[..., None]; rough += .16 * dull; rubbed = rung * (1 - step((inner - .09) / .08)) * step((np.hypot(y, z % APART - APART / 2) - R) / .0006 + .3); a = a * (1 + .22 * rubbed)[..., None]; rough -= .12 * rubbed
# Scratches across the lips and along the rails.
scratch = np.zeros((N, N), np.float32)
for i in range(420):
    c0 = np.array([g.choice([-1, 1]) * g.uniform(HALF, HALF + .032), g.choice([-1, 1]) * g.uniform(.030, .044) if g.random() < .7 else g.uniform(-.04, .04), g.uniform(0, LONG)]); d = np.array([g.normal(0, .3), g.normal(0, .5), g.normal(0, 1)]) ; d /= np.linalg.norm(d); half = g.uniform(.004, .035); near = (np.abs(z - c0[2]) < half) & (np.abs(y - c0[1]) < half) & (np.abs(x - c0[0]) < half)
    if near.sum() < 5: continue
    q = at[near] - c0; l = q @ d; far = np.linalg.norm(q - l[:, None] * d, axis=1); scratch[near] = np.maximum(scratch[near], np.exp(-(far / .00045) ** 2) * (np.abs(l) < half) * g.uniform(.3, 1))
a = a * (1 + .5 * scratch)[..., None]; rough = rough - .10 * scratch; high -= scratch * 1.6
# Dirt lies where nobody wipes: round the welds, in the flutes, inside the lips.
hollow = np.clip((.94 - cv2.GaussianBlur(ao, (0, 0), 1.2)) * 2.1, 0, 1); dirt = np.clip(hollow * (.75 + .5 * spots) + .22 * np.clip(spots - .5, 0, 1) + weld * .18, 0, .92); a = a * (1 - dirt)[..., None] + np.array((.060, .052, .044)) * dirt[..., None]; metal = 1 - dirt * .95; rough = rough * (1 - dirt) + .86 * dirt
runs = np.clip(noise(x, y, z, .006, 9, .10) * .8 - .75, 0, 1) * rail * .5; a = a * (1 - runs * .5)[..., None]; rough += runs * .15; high += weld * fine * 1.6
gx, gy = cv2.Sobel(high.astype(np.float32), cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(high.astype(np.float32), cv2.CV_32F, 0, 1, scale=.125); nrm = np.stack([-gx * .30, gy * .30, np.ones((N, N), np.float32)], -1); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
for name, q in (('colour', np.clip(a, 0, 1) ** (1 / 2.2)), ('normal', nrm * .5 + .5), ('orm', np.stack([ao, np.clip(rough, .16, 1), metal], -1))): Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f'ladder-{name}.png')
[t.nodes.remove(i) for i in list(t.nodes) if i not in (p, end)]; t.links.new(p.outputs[0], end.inputs[0])


def tex(name): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f'ladder-{name}.png')); i.image.colorspace_settings.name = 'sRGB' if name == 'colour' else 'Non-Color'; return i


t.links.new(tex('colour').outputs[0], p.inputs['Base Color']); c = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('orm').outputs[0], c.inputs[0]); t.links.new(c.outputs[1], p.inputs['Roughness']); t.links.new(c.outputs[2], p.inputs['Metallic']); k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex('normal').outputs[0], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal'])
[bpy.data.objects.remove(q) for q in list(s.objects) if q is not o]; m.attributes.remove(m.attributes['kind'])
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', export_image_format='WEBP', export_image_quality=90, export_yup=True, export_tangents=False); print('ladder', len(m.polygons), OUT.stat().st_size // 1024, 'KB')
