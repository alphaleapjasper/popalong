"""Pip's skin, eyes, lashes and brows, on the head that head.py made and under the cap that cap.py made.
python3 studio/shots/face.py <microsoft-rocketbox> <cap.blend> <out.blend>. The pictures go to a folder next to it."""
import math
import sys
from pathlib import Path

import bpy
import bmesh  # isort: skip
import cv2
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy import ndimage as nd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, mesh_of  # noqa: E402

BOX, IN, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]); WORK = OUT.parent / 'maps'; WORK.mkdir(exist_ok=True); SIZE = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
K = np.load(IN.parent / 'head.npz'); MARKS = K['marks']; EYES = K['eyes']; R = .0202
MID = np.array([0, .035, 1.59]); OPEN = [(-90, 54), (-63, 60), (-31, 70), (-5, 76), (16, 76), (45, 62), (68, 50), (90, 45.5)]


def beyond(v):
    """How far under the cap every point is, in degrees round her face."""
    d = v - MID; psi = np.degrees(np.arccos(np.clip(-d[:, 1] / np.linalg.norm(d, axis=1), -1, 1))); a, b = np.array(OPEN, float).T
    return psi - np.interp(np.degrees(np.arctan2(d[:, 2], np.abs(d[:, 0]))), a, b)


def points(o, key=None): q = (o.data.shape_keys.key_blocks[key].data if key else o.data.vertices); v = np.empty(len(q) * 3); q.foreach_get('co', v); return v.reshape(-1, 3)


def cut(head, cap):
    """Takes away what nobody can see: whatever is under the cap or inside the suit."""
    v = points(head); far = beyond(v); tree = BVHTree.FromObject(cap, bpy.context.evaluated_depsgraph_get()); hidden = np.zeros(len(v), bool)
    for i in np.flatnonzero(far > 7): hidden[i] = tree.ray_cast(Vector(v[i]) + head.data.vertices[i].normal * -.002, head.data.vertices[i].normal, .05)[0] is not None
    hidden |= v[:, 2] < 1.436
    bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); bpy.context.view_layer.objects.active = head; m = bmesh.new(); m.from_mesh(head.data); m.verts.ensure_lookup_table()
    bmesh.ops.delete(m, geom=[f for f in m.faces if all(hidden[q.index] for q in f.verts)], context='FACES'); loose = [q for q in m.verts if not q.link_faces]; bmesh.ops.delete(m, geom=loose, context='VERTS'); m.to_mesh(head.data); m.free(); print('skin', len(head.data.vertices))


def finer(head):
    """Twice as fine, with every expression."""
    bpy.context.view_layer.objects.active = head; names = [k.name for k in head.data.shape_keys.key_blocks]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-6); bpy.ops.object.mode_set(mode='OBJECT')
    m = head.modifiers.new('fine', 'SUBSURF'); m.levels = 1; m.render_levels = 1; shapes = {}; keys = head.data.shape_keys.key_blocks
    for n in names:
        for k in keys: k.value = 0
        if n != 'Basis': keys[n].value = 1
        d = bpy.context.evaluated_depsgraph_get(); d.update(); e = head.evaluated_get(d); q = e.to_mesh(); v = np.empty(len(q.vertices) * 3); q.vertices.foreach_get('co', v); shapes[n] = v.reshape(-1, 3); e.to_mesh_clear()
    for k in keys: k.value = 0
    # Nobody stares like a model on a table: her lids rest a little lower.
    ease = {s: .15 * (shapes[f'blink{s}'] - shapes['Basis']) for s in 'LR'}; whole = ease['L'] + ease['R']
    for n in names: shapes[n] = shapes[n] + (ease['R' if n[-1] == 'L' else 'L'] if n.startswith('blink') else whole)
    d = bpy.context.evaluated_depsgraph_get(); d.update(); me = bpy.data.meshes.new_from_object(head.evaluated_get(d)); o = link(bpy.data.objects.new('skin', me)); o.shape_key_clear() if me.shape_keys else None
    me.vertices.foreach_set('co', shapes['Basis'].astype(np.float32).ravel()); o.shape_key_add(name='Basis'); [o.shape_key_add(name=n).data.foreach_set('co', shapes[n].astype(np.float32).ravel()) for n in names if n != 'Basis']; me.shade_smooth(); print('finer', len(me.vertices)); bpy.data.objects.remove(head); return o


def unwrap(o):
    v = points(o); me = o.data; mids = np.array([p.center[:] for p in me.polygons]); far = beyond(mids)
    # Her face is one piece and her neck another, cut open at the back. The cut between them is under the strap of the cap.
    kind = np.where(far < 9, 0, np.where((mids[:, 0] > 0) | (mids[:, 1] < .03), 1, 2)); front = mids[:, 1] < .03; sides = {}
    for p in me.polygons:
        for k in p.edge_keys: sides.setdefault(k, []).append(p.index)
    seam = {k for k, f in sides.items() if len(f) == 2 and ((kind[f[0]] == 0) != (kind[f[1]] == 0) or (kind[f[0]] != kind[f[1]] and not front[f[0]] and not front[f[1]]))}
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in seam
    me.uv_layers.active = me.uv_layers.get('UVMap') or me.uv_layers[0]; me.uv_layers.new(name='skin'); me.uv_layers.active = me.uv_layers['skin']; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.004); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    new = me.uv_layers['skin']; uv = np.empty(len(me.loops) * 2); new.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    # Her face the right way up, as large as it can be. Her neck goes into the strip beside it, much smaller.
    lp = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lp); of = np.repeat(np.arange(len(lp)), lp); one = kind[of] == 0; f = uv[one]; fv = v[lv[one]]
    up = f[np.linalg.norm(fv - MARKS[151], axis=1).argmin()] - f[np.linalg.norm(fv - MARKS[199], axis=1).argmin()]; a = math.atan2(up[0], up[1]); c, s = math.cos(a), math.sin(a); f = f @ np.array([[c, s], [-s, c]])
    if (f[np.linalg.norm(fv - MARKS[263], axis=1).argmin()] - f[np.linalg.norm(fv - MARKS[33], axis=1).argmin()])[0] < 0: f[:, 0] *= -1; print('mirrored')
    lo, hi = f.min(0), f.max(0); f = (f - lo) / (hi - lo).max() * .82; wide = np.ptp(f, axis=0); f += (.005, .995 - wide[1]); g = uv[~one]; pa = np.linalg.svd(g - g.mean(0), full_matrices=False)[2]; g = (g - g.mean(0)) @ pa.T; g -= g.min(0); room = (.985, .99 - wide[1] - .012); g *= min(room[0] / g[:, 0].max(), room[1] / g[:, 1].max()); g += .006
    uv[one], uv[~one] = f, g; print('face', wide.round(2), 'neck', np.ptp(g, axis=0).round(2)); new.data.foreach_set('uv', uv.astype(np.float32).ravel()); me.uv_layers['skin'].active_render = True


def mark(text): print('--', text)


def baked(o, name, wire, space='Non-Color', size=SIZE, samples=1, kind='EMIT'):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = False; img = bpy.data.images.new(name, size, size, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Non-Color'; was = list(o.data.materials); m = bpy.data.materials.new('bake'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    out, e = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], out.inputs[0]); wire(t, e); i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; s.render.bake.margin = 24; s.render.bake.use_clear = True; bpy.ops.object.bake(type=kind)
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1].copy(); bpy.data.images.remove(img); o.data.materials.clear(); [o.data.materials.append(q) for q in was]; bpy.data.materials.remove(m); return a


def picture(path, layer):
    def wire(t, e): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(path)) if not hasattr(path, 'size') else path; i.image.colorspace_settings.name = 'Non-Color'; i.interpolation = 'Cubic'; u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = layer; t.links.new(u.outputs[0], i.inputs[0]); t.links.new(i.outputs[0], e.inputs[0])
    return wire


def place(t, e): g = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'], e.inputs[0])


def grains(P, cell, seed):
    """How far it is to the nearest of many scattered dots, in cells: that is where pores are."""
    q = P / cell; b = np.floor(q).astype(np.int64); best = np.full(len(P), 9.0, np.float32)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                c = b + (x, y, z); h = (c[:, 0] * 73856093) ^ (c[:, 1] * 19349663) ^ (c[:, 2] * 83492791) ^ seed; j = np.stack([((h >> k) & 1023) / 1023 for k in (0, 10, 20)], 1); j = (j * 7.13 + ((h % 9973) / 9973)[:, None]) % 1
                best = np.minimum(best, ((c + j - q) ** 2).sum(1))
    return np.sqrt(best)


def cloud(P, size, seed): n = 40; g = np.random.default_rng(seed).standard_normal((n, n, n)); return nd.map_coordinates(g, (P / size % n).T, order=1, mode='grid-wrap')


def near(P, marks, r): return np.exp(-np.nanmin([((P - MARKS[m]) ** 2).sum(1) for m in marks], axis=0) / r ** 2)


def lid(side, which):
    """One edge of a lid from the nose outwards, as it is when she looks about calmly."""
    up, low = K[f'lid{side}Up'], K[f'lid{side}Low']; q = up - (up - low) * .145 if which == 'Up' else low + (up - low) * .02
    return q if (side == 'L') == (q[0, 0] < q[-1, 0]) else q[::-1]


def edge_of_lids():
    """The edges of all four lids, as many close points."""
    return np.concatenate([lid(s, k) for s in 'LR' for k in ('Up', 'Low')])


#: The marks round the outside of her lips, and those along the line where they meet.
LIPS = [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146]
MEET = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]


def mouth_of(P):
    """How far every place is from the edge of her lips, seen from the front: below 0 it is a lip. And how far above the line between them."""
    q = MARKS[LIPS][:, [0, 2]]; q = q[~np.isnan(q).any(1)]; n = len(q); a, b, c, d = (q[(np.arange(n) + k) % n] for k in (-1, 0, 1, 2)); t = np.linspace(0, 1, 12, endpoint=False)[None, :, None]; a, b, c, d = (k[:, None] for k in (a, b, c, d))
    line = (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)).reshape(-1, 2); from scipy.spatial import cKDTree
    out = np.full(len(P), .05); m = np.flatnonzero((np.abs(P[:, [0, 2]] - line.mean(0)) < (.045, .032)).all(1) & (P[:, 1] < MARKS[[61, 291]][:, 1].max() + .02)); x, y = P[m][:, [0, 2]].T; far = cKDTree(line).query(P[m][:, [0, 2]])[0]; inside = np.zeros(len(m), bool); u, w = line, np.roll(line, -1, 0)
    for (x1, y1), (x2, y2) in zip(u, w): inside ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1)
    out[m] = np.where(inside, -far, far); k = MARKS[MEET]; k = k[~np.isnan(k).any(1)]; k = k[np.argsort(k[:, 0])]; return out, P[:, 2] - np.interp(P[:, 0], k[:, 0], k[:, 2])


def paint(o):
    folder = BOX / 'Assets/Avatars/Adults/Female_Adult_11/Textures'; new = next(i for i in bpy.data.images if i.name.startswith('Image_0'))
    was, own, at = baked(o, 'was', picture(folder / 'f011_head_color.tga', 'old'))[:, :, :3], baked(o, 'own', picture(new, 'UVMap'))[:, :, :3], baked(o, 'at', place); on = at[:, :, 3] > .5; at = at[:, :, :3]; P = at.reshape(-1, 3)[(use := np.abs(at).sum(2).ravel() > .5)]
    ao = baked(o, 'ao', lambda t, e: None, samples=96, kind='AO')[:, :, 0]; ao = nd.gaussian_filter(ao, 1.2)
    flat = lambda q: (lambda x: (x.__setitem__(use, q), x.reshape(SIZE, SIZE))[1])(np.zeros(SIZE * SIZE, np.float32))
    rand, above = mouth_of(P); lips = (lambda t: t * t * (3 - 2 * t))(np.clip((.0004 - rand) / .0016, 0, 1)); nose, cheeks, brow, chin = near(P, (1, 4, 98, 327), .016), near(P, (50, 280, 205, 425, 117, 346), .021), near(P, (151, 9, 108, 337, 69, 299), .022), near(P, (199, 200, 18), .016)
    lid = near(P, (159, 386, 145, 374, 160, 385, 158, 387, 144, 373, 153, 380), .008); print('painted', len(P))
    # Pores: small and close on the forehead, larger on the nose and the cheeks, none on her lips and hardly any on her lids.
    big, small = grains(P, .00125, 5), grains(P, .00072, 9); pore = lambda d, w: -np.exp(-(d / w) ** 2); mind = 1 - np.clip(lips * 1.3 + lid * .8, 0, 1)
    h = pore(big, .30) * (nose * .62 + cheeks * .50 + chin * .34 + .10) * mind + pore(small, .36) * (brow * .30 + .20) * mind
    # Fine lines cross between them, and lips have folds from top to bottom.
    lines = lambda q: -np.abs(q); h += (lines(cloud(P * (1, 1, 2.6), .00052, 1)) * .13 + lines(cloud(P * (2.4, 1, 1), .00060, 2)) * .10 + cloud(P, .0021, 3) * .07) * (1 - lips); h += lines(cloud(P * (1, .18, .16), .00066, 4)) * .62 * np.clip(lips * 1.4, 0, 1)
    fold = lines(cloud(P * (.16, .3, 1), .0009, 6)) * .35 * lid; h = flat((h + fold) * (1 - .85 * near(P, (61, 291), .0055))); h -= blur(h, 18)
    # What is a height in tenths of a millimetre becomes a slope. It has to know how large a dot of the picture is on her.
    du, dv = np.linalg.norm(np.gradient(at, axis=1), axis=2), np.linalg.norm(np.gradient(at, axis=0), axis=2); d = np.clip(blur((du + dv) / 2, 6), 5e-5, 6e-4); h = blur(h, .45) * .00022
    gx, gy = np.gradient(h, axis=1) / d, np.gradient(h, axis=0) / d; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); n[~on] = (0, 0, 1); cv2.imwrite(str(WORK / 'skin-normal.png'), ((n[:, :, ::-1] * .5 + .5) * 255 + .5).astype(np.uint8)); print('a dot is', np.median(d[on]) * 1000, 'mm')
    # Her colour is a photograph. The other skin adds freckles and small unevennesses.
    grey = own.mean(2); fine = np.clip(grey / np.maximum(blur(grey, 14), .05), .82, 1.14); L = flat(lips); N = flat(nose); C = flat(cheeks); c = was.copy()
    # Below the old hairline there is no skin to take. There it grows inwards from around it.
    far = flat(beyond(P)); hair = (was.mean(2) < .30) & (far > -14); soft = np.clip(blur(hair.astype(np.float32), 5) * 2.2, 0, 1)[..., None]; ok = (~hair & on & (far < 0)).astype(np.float32)[..., None]; fill = np.zeros_like(c); have = np.zeros_like(ok)
    for r in (6, 18, 50, 120, 260): w = blur(ok[..., 0], r)[..., None]; q = blur(c * ok, r) / np.maximum(w, 1e-4); take = (have == 0) & (w > .02); fill = np.where(take, q, fill); have = np.where(take, 1, have)
    shadow = np.clip(blur((far > -9).astype(np.float32) * hair, 9), 0, 1)[..., None] * .45; c = c * (1 - soft) + fill * soft * (1 - shadow)
    c *= (1 + (fine - 1) * .75 * (1 - L))[..., None]; dip = np.clip(-h / .0001, 0, 1); c *= (1 - .09 * dip * (1 - L))[..., None]
    c = c ** .92 * np.array([1.05, 1.02, 1.0]); red = np.clip(C * .55 + N * .45, 0, 1)[..., None]; c *= 1 + red * np.array([.035, -.035, -.03]);
    # Neither of the two faces has lips where this one has them. So the skin grows in from all around, and then her lips are painted along their real edge.
    clear = flat(np.clip((.0125 - rand) / .004, 0, 1))[..., None]; c = c * (1 - clear) + fill_from(c, on & (flat(rand) > .0125) & (flat(rand) < .049) & (far < 0)) * np.clip(fine, .93, 1.07)[..., None] * clear
    fold_ = flat(cloud(P * (1, .18, .16), .0011, 12)); full = flat(np.exp(-((above + .0055) / .0045) ** 2) * np.exp(-(P[:, 0] / .016) ** 2)); seam = flat(np.exp(-(above / .0016) ** 2)); upper = flat((above > 0) * 1.0)
    lip = np.array([.735, .425, .345]) * (1 + fold_ * .035 + full * .10 - seam * .16 - blur(upper, 2) * .06 + flat(cloud(P, .004, 13)) * .025)[..., None]; pale = flat(np.exp(-((rand - .0012) / .0011) ** 2))[..., None]; c = c * (1 + pale * .045); mouth = np.clip(blur(L, 1.2), 0, 1)[..., None] * .92; c = c * (1 - mouth) + np.clip(lip, 0, 1) * mouth
    # When she blinks one sees the skin inside the fold of her lids. The photograph has the edge of an eye there, so it gets the colour of what is around it.
    from scipy.spatial import cKDTree
    away = cKDTree(edge_of_lids()).query(P)[0]; fold = flat(np.exp(-(away / .0068) ** 4)); fold = np.clip(blur(fold, 2) * 1.15, 0, 1)[..., None]; line = flat(np.exp(-(away / .0011) ** 2))[..., None]; clean = fill_from(c, on & (flat(np.exp(-(away / .0105) ** 4)) < .25) & (far < 0) & (flat(np.exp(-(away / .024) ** 4)) > .3)) * np.array([.985, .935, .92]) * np.clip(fine, .92, 1.08)[..., None]; c = c * (1 - fold) + clean * fold; c *= 1 - line * .10
    # Inside the edge of a lid it is pink and wet. No light was measured there, because the eye lies against it, and that would look like paint.
    rim = flat(np.exp(-(away / .0036) ** 4)) * np.clip((.5 - ao) / .25, 0, 1); rim = np.clip(blur(rim, 1.5), 0, 1); c = c * (1 - rim[..., None] * .8) + np.array([.74, .47, .42]) * rim[..., None] * .8; ao = np.maximum(np.maximum(ao, flat(np.exp(-(away / .0044) ** 4)) * .58), .24 * (1 - N) * (1 - L) * on)
    c *= (1 + flat(cloud(P, .011, 7)) * .012 + flat(cloud(P, .0032, 8)) * .010)[..., None]; c = np.clip(c, 0, 1); cv2.imwrite(str(WORK / 'skin-colour.png'), (c[:, :, ::-1] * 255 + .5).astype(np.uint8))
    oil = np.clip(N * .8 + flat(brow) * .6 + flat(chin) * .4, 0, 1); rough = .52 - .12 * oil - .17 * L + flat(cloud(P, .004, 11)) * .02 + .06 * dip + .04 * (1 - fine) * 5 - .2 * rim; cv2.imwrite(str(WORK / 'skin-orm.png'), (np.stack([np.zeros_like(ao), np.clip(rough, .2, .75), np.clip(ao, 0, 1)], -1) * 255).astype(np.uint8))


def blur(a, r):
    """A wide blur is done on a small copy: nobody can tell, and it takes a second instead of minutes."""
    if r <= 9: return cv2.GaussianBlur(a, (0, 0), r)
    k = int(r / 5); h, w = a.shape[:2]; q = cv2.GaussianBlur(cv2.resize(a, (w // k, h // k), interpolation=cv2.INTER_AREA), (0, 0), r / k); return cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC).reshape(a.shape)


def fill_from(c, ok):
    """What a place would look like if it were like its surroundings."""
    ok = ok.astype(np.float32)[..., None]; out, have = np.zeros_like(c), np.zeros_like(ok)
    for r in (8, 24, 70, 200): w = blur(ok[..., 0], r)[..., None]; take = (have == 0) & (w > .04); out = np.where(take, blur(c * ok, r) / np.maximum(w, 1e-4), out); have = np.where(take, 1, have)
    return out


def iris():
    """An eye, seen from the front: brown, with fibres that run to the pupil, and fine veins in the white."""
    n = 1024; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r, a = np.hypot(x, y), np.arctan2(y, x); rng = np.random.default_rng(3); I, U = .315, .138  # As shares of the picture: iris and pupil.
    t = np.clip((r - U) / (I - U), 0, 1); ring = lambda m, k: np.interp((a / (2 * math.pi) % 1) * m, np.arange(m + 1), np.append(q := nd.gaussian_filter1d(rng.standard_normal(m), k, mode='wrap'), q[0])) / (k ** -.5 * .6)
    fibre = sum(ring(m, 1.0) * w for m, w in ((90, .5), (210, .6), (520, .5))); twist = np.sin(a * 46 + 5 * np.sin(a * 7) + t * 3) * .3; crypt = np.clip(ring(26, 1.2) - .3, 0, 2) * np.exp(-((t - .45) / .16) ** 2)
    v = np.clip(.52 + (fibre * 1.35 + twist * .5) * .19 * (.4 + .6 * np.sin(np.pi * np.clip(t, 0, 1))) - crypt * .16 + .12 * np.exp(-((t - .25 - .05 * ring(40, 1.0)) / .13) ** 2), .08, 1.25)[..., None]; dark, light = np.array([.016, .007, .004]), np.array([.150, .066, .027]); c = dark + (light - dark) * v; amber = np.exp(-((t - .22) / .16) ** 2)[..., None]; c = c * (1 + amber * np.array([.22, .12, .02])) * (1 - .82 * np.clip((t - .80) / .20, 0, 1) ** 1.6)[..., None]
    c = c * np.clip((r - U) / .014, 0, 1)[..., None] + .004; white = np.array([.60, .555, .515]) * (1 - .32 * np.clip((r - .55) / .45, 0, 1) ** 1.5)[..., None] * (1 - np.array([0, .10, .13]) * np.clip((np.abs(x) - .45) / .5, 0, 1)[..., None]) * (1 - np.array([.02, .20, .20]) * (lambda k: k * k * (3 - 2 * k))(np.clip((np.abs(x) - .50) / .30, 0, 1))[..., None]); veins = np.zeros((n, n), np.float32)
    for _ in range(46):
        b = rng.normal(0, .55) + (0 if rng.random() < .5 else math.pi); q = np.array([math.cos(b), math.sin(b) * .9]) * 1.0; way = -q / np.linalg.norm(q); w = rng.uniform(.6, 1.5)
        for k in range(rng.integers(60, 150)):
            q = q + way * .0042; way += rng.normal(0, .16, 2) - q * .010; way /= np.linalg.norm(way)
            if np.linalg.norm(q) < .43: break
            cv2.circle(veins, tuple(np.round((q + 1) / 2 * n).astype(int).tolist()), 1 if w > .9 else 0, float(w * (1 - k / 170)), -1)
    veins = cv2.GaussianBlur(veins, (0, 0), .9); white = white * (1 - veins[..., None] * np.array([.10, .38, .36])); e = np.clip((r - I + .012) / .034, 0, 1)[..., None]; e = e * e * (3 - 2 * e); c = c * (1 - e) + white * e; c = np.where(c < .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, 1) ** (1 / 2.4) - .055); cv2.imwrite(str(WORK / 'eye-colour.png'), (np.clip(c, 0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8))


def eyeballs():
    """Two balls that turn. The iris lies a little deeper than the white, as behind a window."""
    m = bpy.data.materials.new('eye'); m.use_nodes = True; t = m.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / 'eye-colour.png')); p = t.nodes['Principled BSDF']; t.links.new(i.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .35; out = []
    for s, c in zip('LR', EYES):
        b = bmesh.new(); r = .01945; rows, sides = [0, .05, .1, .15, .2, .25, .29, .325, .36, .42, .52, .65, .8, 1.0, 1.25], 40; top = b.verts.new(c + (0, -r + .0010, 0)); rings = []
        for a in rows[1:]: dip = .0011 * np.clip((.34 - a) / .06, 0, 1) * (1 - .5 * (a / .34) ** 2); rings.append([b.verts.new(c + (math.sin(a) * math.cos(q) * (r - dip), -math.cos(a) * (r - dip), math.sin(a) * math.sin(q) * (r - dip))) for q in np.linspace(0, 2 * math.pi, sides, endpoint=False)])
        for k in range(sides): b.faces.new((top, rings[0][(k + 1) % sides], rings[0][k]))
        for x, y in zip(rings, rings[1:]):
            for k in range(sides): b.faces.new((x[k], x[(k + 1) % sides], y[(k + 1) % sides], y[k]))
        uv = b.loops.layers.uv.new('UVMap')
        for f in b.faces:
            for l in f.loops: d = l.vert.co - Vector(c); l[uv].uv = (.5 + d.x / r * .5, .5 + d.z / r * .5)
        bmesh.ops.recalc_face_normals(b, faces=b.faces); o = mesh_of(f'eye{s}', b, m); o.data.shade_smooth()
        if o.data.polygons[0].normal.y > 0: o.data.flip_normals()
        out.append(o)
    return out


def hairs(o):
    """Every lash and every hair of her brows, each a thin curved blade. They move with the skin they grow from."""
    v = points(o); keys = [k.name for k in o.data.shape_keys.key_blocks if k.name != 'Basis']; moves = {k: points(o, k) - v for k in keys}; tree = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(p.vertices) for p in o.data.polygons]); normal = np.empty(len(v) * 3); o.data.vertices.foreach_get('normal', normal); normal = normal.reshape(-1, 3); rng = np.random.default_rng(8)
    V, F, S, T = [], [], {k: [] for k in keys}, []
    def blade(path, width, root, tilt=None, c=None):
        path = np.array(path); i = int(np.argmin(np.linalg.norm(v - root, axis=1))); face = np.array([0, -1.0, 0]); base = len(V)
        for k, p in enumerate(path):
            way = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]; side = np.cross(way, face); side /= np.linalg.norm(side) + 1e-9; w = width * (1 - (k / (len(path) - 1)) ** 1.6) * .5
            for q in ((p - side * w, p + side * w) if k < len(path) - 1 else (p,)):
                V.append(q)
                for n in keys:
                    d = moves[n][i]
                    if tilt and n in tilt:  # A lash turns with the lid.
                        a = tilt[n]; z = q - c; d = np.array([z[0], z[1] * math.cos(a) - z[2] * math.sin(a), z[1] * math.sin(a) + z[2] * math.cos(a)]) + c - q
                    S[n].append(d)
        for k in range(len(path) - 2): F.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2))
        k = len(path) - 2; F.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 2))
    for s, c in (('L', EYES[0]), ('R', EYES[1])):
        for edge, many, long, up in (('Up', 84, .0057, 1), ('Low', 40, .0034, -1)):
            m = lid(s, edge); along = np.linspace(0, 1, len(m))
            for t in np.sort(rng.uniform(.10 if up > 0 else .22, .95, many)):
                p = np.array([np.interp(t, along, m[:, k]) for k in range(3)]); p = p + (p - c) / np.linalg.norm(p - c) * .0007; out = np.array([(1 if s == 'L' else -1) * (t - .38) * 1.15 + rng.normal(0, .10), -1, .10 * up]); out /= np.linalg.norm(out); l = long * (.62 + .5 * math.sin(math.pi * min(1, t * .8 + .2))) * rng.uniform(.8, 1.1)
                bend = np.array([0, 0, 1.0]) * up; path = [p + out * l * a * (1 - .28 * a) + bend * l * (.10 * a + .62 * a * a) for a in (0, .25, .5, .75, 1)]
                blink = moves[f'blink{s}'][int(np.argmin(np.linalg.norm(v - p, axis=1)))]; angle = lambda d: math.atan2(d[2], -d[1]); turn = np.clip(angle(p + blink - c) - angle(p - c), -.62, .3) * min(1, (1 - t) * 5); blade(path, .00014 if up > 0 else .00009, p, {f'blink{s}': -turn}, c); T.append(up)
    # Brows: they start upright near the nose, lie down on the way out, and grow denser along the middle.
    for sign, line in ((1, [336, 296, 334, 293, 300]), (-1, [107, 66, 105, 63, 70])):
        m = MARKS[line]; low = MARKS[[285, 295, 282, 283, 276] if sign > 0 else [55, 65, 52, 53, 46]]; ok = ~np.isnan(m).any(1) & ~np.isnan(low).any(1); m, low = m[ok], low[ok]; along = np.linspace(0, 1, len(m))
        for _ in range(360):
            t = rng.beta(1.15, 1.25); y = np.clip(rng.normal(.5, .20), .08, .92); a, b = (np.array([np.interp(t, along, q[:, k]) for k in range(3)]) for q in (m, low)); wide = np.interp(t, [0, .12, .6, 1], [.65, 1, .8, .28]); p = b + (a - b) * (.5 + (y - .5) * wide); at, n, _, _ = tree.find_nearest(Vector(p)); p, n = np.array(at), np.array(n); w1, w2 = m[min(int(t * (len(m) - 1)) + 1, len(m) - 1)] - m[max(int(t * (len(m) - 1)) - 0, 0)], np.array([0, 0, 1.0]); w1 = w1 / (np.linalg.norm(w1) + 1e-9)
            lie = np.interp(t, [0, .15, .5, 1], [.35, .72, .95, 1.0]); way = w1 * lie + w2 * (1 - lie) * 1.4 + w2 * (.5 - y) * .55 + rng.normal(0, .10, 3); way -= n * way.dot(n); way /= np.linalg.norm(way); l = np.interp(t, [0, .3, 1], [.0060, .0078, .0055]) * rng.uniform(.75, 1.1)
            blade([p + way * l * a + n * (.0009 * math.sin(math.pi * min(a * .8 + .06, 1)) - .0002) + w2 * -.0005 * a * a for a in (0, .33, .66, 1)], .00012, p); T.append(0)
    # In the corner by the nose lies a small pink bead. An eye without it looks like one of a doll.
    first = len(F)
    for s, c in (('L', EYES[0]), ('R', EYES[1])):
        up, low = lid(s, 'Up'), lid(s, 'Low'); at = lambda t: sum(np.array([np.interp(t, np.linspace(0, 1, len(m)), m[:, k]) for k in range(3)]) for m in (up, low)) / 2; p = at(.035); long = at(.12) - at(0); long /= np.linalg.norm(long); out = (p - c) / np.linalg.norm(p - c); high = np.cross(long, out); p = p - out * .0014; i = int(np.argmin(np.linalg.norm(v - p, axis=1))); base, rows, sides = len(V), 7, 12
        for a in np.linspace(.12, math.pi - .12, rows):
            for b in np.linspace(0, 2 * math.pi, sides, endpoint=False):
                V.append(p + long * math.cos(a) * .0018 + (out * math.cos(b) * .0011 + high * math.sin(b) * .0012) * math.sin(a) * (1 + .10 * math.sin(3 * b + 2 * a))); [S[n].append(moves[n][i]) for n in keys]
        F.extend((base + r * sides + k, base + r * sides + (k + 1) % sides, base + (r + 1) * sides + (k + 1) % sides, base + (r + 1) * sides + k) for r in range(rows - 1) for k in range(sides))
    me = bpy.data.meshes.new('hairs'); me.from_pydata([tuple(p) for p in V], [], F); h = link(bpy.data.objects.new('hairs', me)); m = bpy.data.materials.new('lash'); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.042, .025, .017, 1); k['Roughness'].default_value = .45; me.materials.append(m); me.uv_layers.new(name='UVMap')
    m = bpy.data.materials.new('flesh'); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.50, .175, .135, 1); k['Roughness'].default_value = .22; me.materials.append(m)
    for f in me.polygons:
        if f.index >= first: f.material_index = 1; f.use_smooth = True
    h.shape_key_add(name='Basis'); V = np.array(V); [h.shape_key_add(name=n).data.foreach_set('co', (V + np.array(S[n])).astype(np.float32).ravel()) for n in keys]; print('hairs', len(T), 'triangles', sum(len(f) - 2 for f in F)); return h


def material(o):
    m = bpy.data.materials.new('skin'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'skin'
    def tex(f, space): i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(WORK / f), check_existing=False); i.image.colorspace_settings.name = space; t.links.new(u.outputs[0], i.inputs[0]); return i
    t.links.new(tex('skin-colour.png', 'sRGB').outputs[0], p.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex('skin-orm.png', 'Non-Color').outputs[0], s.inputs[0]); t.links.new(s.outputs[1], p.inputs['Roughness']); k = t.nodes.new('ShaderNodeNormalMap'); k.uv_map = 'skin'; t.links.new(tex('skin-normal.png', 'Non-Color').outputs[0], k.inputs[1]); t.links.new(k.outputs[0], p.inputs['Normal'])
    p.inputs['Subsurface Weight'].default_value = .55; p.inputs['Subsurface Radius'].default_value = (1, .32, .14); p.inputs['Subsurface Scale'].default_value = .0042; p.inputs['Specular IOR Level'].default_value = .42; o.data.materials.clear(); o.data.materials.append(m)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(IN)); cut(bpy.data.objects['head'], bpy.data.objects['cap-fine']); o = finer(bpy.data.objects['head']); unwrap(o)
    for q in [q for q in bpy.data.objects if q.name.startswith(('Eyeball',))]: bpy.data.objects.remove(q)
    mouth = next(i for i in bpy.data.images if i.name.startswith('Image_2')); a = np.empty(mouth.size[0] * mouth.size[1] * 4, np.float32); mouth.pixels.foreach_get(a); a = a.reshape(mouth.size[1], mouth.size[0], 4)[::-1, :, :3]; cv2.imwrite(str(WORK / 'mouth.png'), (cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA)[:, :, ::-1] * np.array([.80, .84, .88]) * 255).astype(np.uint8)); iris(); eyeballs(); paint(o); material(o); hairs(o); bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('written')


main()
