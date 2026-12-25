"""The boots that go over the boots of a suit for walking on the moon: a thick blue sole with bars across it, woven metal above it, a strap
over the instep with a buckle. python3 studio/shots/boots.py <out folder>   writes boots.blend and maps/boots-*.png"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage.measure import marching_cubes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT / 'maps'; WORK.mkdir(parents=True, exist_ok=True)
STEP = .0012; LOW, HIGH = np.array([-.086, -.228, -.004]), np.array([.092, .128, .226])
#: Where the left boot stands in the suit, where its heel ends, and how long it is.
AT, HEEL, LONG = np.array([.139, 0, -.909]), .104, .306
#: The outline of the sole, from the heel to the toes: how far it goes outwards and inwards.
ALONG = [0, .004, .02, .05, .10, .20, .35, .50, .64, .75, .84, .91, .96, .99, 1.0]
OUTER = [0, .011, .024, .034, .0405, .0435, .0455, .0520, .0610, .0635, .0600, .0500, .0360, .0190, 0]
INNER = [0, .011, .024, .034, .0405, .0425, .0405, .0425, .0530, .0590, .0600, .0540, .0410, .0220, 0]
#: How high the upper goes above the ground.
TALL = ([0, .16, .28, .38, .47, .56, .66, .78, .90, 1.0], [.150, .165, .172, .150, .125, .107, .095, .088, .083, .078])
DYES = {'rubber': (.036, .088, .155), 'metal cloth': (.250, .235, .212), 'strap': (.36, .345, .31), 'steel': (.60, .59, .57), 'cloth': (.60, .575, .52)}
ROUGH = {'rubber': (.62, 0), 'metal cloth': (.50, .42), 'strap': (.80, 0), 'steel': (.30, 1), 'cloth': (.86, 0)}


def soft_max(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)
def soft_min(a, b, k): return -soft_max(-a, -b, k)
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def grown():
    """How far every place is from the surface of the boot, and what it is made of there."""
    rng = np.random.default_rng(4); shape = np.ceil((HIGH - LOW) / STEP).astype(int); x, y, z = (LOW[i] + np.arange(shape[i]) * STEP for i in range(3)); X, Y, Z = np.meshgrid(x, y, z, indexing='ij', sparse=True); X, Y, Z = (np.asarray(q, np.float32) for q in (X, Y, Z))
    u = HEEL - Y; s = u / LONG; wide = lambda side: np.interp(s, ALONG, side, left=-.02, right=-.02)
    flat = (X[:, :, 0] < wide(OUTER)[:, :, 0]) & (X[:, :, 0] > -wide(INNER)[:, :, 0]) & (s[:, :, 0] > 0) & (s[:, :, 0] < 1); edge = nd.gaussian_filter((nd.distance_transform_edt(~flat) - nd.distance_transform_edt(flat)) * STEP, 2.2).astype(np.float32)[:, :, None]
    noise = lambda *w: (lambda n: n / n.std())(nd.gaussian_filter(rng.standard_normal(shape).astype(np.float32), w))
    spring = .010 * np.clip((s - .72) / .28, 0, 1) ** 2  # The toes point up a little.
    high = Z - spring
    # What is inside: a foot, and the shaft of the boot underneath.
    e = np.clip(-edge / .036, 0, 1); over = np.interp(s, *TALL) * (1 - (1 - e) ** 2.3) ** .5; over = np.maximum(over, .022 + np.clip(-edge / .004, 0, 1) * .012); foot = high < over; foot &= edge < 0
    g = np.clip((Z - .08) / .13, 0, 1); shaft = ((X / (.049 + .010 * g)) ** 2 + ((Y - .034 - .004 * g) / (.059 + .008 * g)) ** 2 < 1) & (Z > .03); solid = foot | shaft
    d = (nd.distance_transform_edt(~solid) - nd.distance_transform_edt(solid)).astype(np.float32) * STEP; d = nd.gaussian_filter(d, (3.4, 3.4, 3.4)); print('inside', d.min().round(3), shape)
    # Cloth creases where a foot bends: across the toes, and round the ankle.
    ball, ankle = np.exp(-((s - .60) / .10) ** 2) * smooth((Z - .05) / .03), np.exp(-((Z - .118) / .022) ** 2) * (1 - .55 * smooth((Y - .02) / .06)); ridge = lambda n: 1 - 2 * np.minimum(np.abs(n), 1) ** .8
    crease = ridge(noise(16, 3.4, 9)) * .0011 * ball + ridge(noise(15, 13, 3.6)) * .0017 * ankle + noise(6, 6, 6) * .00045 + noise(2.6, 2.6, 5) * np.exp(-((Z - .034) / .010) ** 2) * .0004
    upper = d - .0030 - crease
    line = lambda a, w: np.exp(-(a / w) ** 2); stitch = lambda t: .5 + .5 * np.tanh(3 * np.sin(t * 2 * math.pi / .0056))
    # A second layer over the toes and round the heel, sewn down along its edge.
    toe = (s - .795 - .035 * (X / .06) ** 2) * LONG; back = np.minimum((.205 - s) * LONG + (.07 - Z) * .35, (.098 - Z) + .0); layer = np.maximum(toe, back)
    upper = upper - .0014 * smooth(layer / .0012 + .5) + (line(layer - .0034, .0009) * stitch(X + Z * .8) + line(layer - .0074, .0009) * stitch(X * .9 + Z)) * .0009
    seam = np.abs(X + .001) + (Y < .05) * 1; upper = upper + line(seam, .0008) * .0010 + line(seam - .0036, .0008) * .0006 * stitch(Z)
    # The strap goes over all of it, and disappears between the upper and the sole.
    way = u - (.128 + np.clip(Z - .02, 0, .2) * .20); strap = soft_max(np.abs(way) - .0140, d - .0078, .0016); strap = np.maximum(strap, -(d - .0005)); strap += (line(np.abs(way) - .0112, .0008) * stitch(X + Z)) * .0008 * (d > .004)
    # The buckle, on the outside.
    zc = .066; yc = HEEL - (.128 + (zc - .02) * .20); j, k = int((yc - LOW[1]) / STEP), int((zc - LOW[2]) / STEP); xc = x[np.where(d[:, j, k] < .0078)[0].max()]; lean = float((x[np.where(d[:, j, k - 8] < .0078)[0].max()] - x[np.where(d[:, j, k + 8] < .0078)[0].max()]) / (16 * STEP))
    p, q, r = (X - xc + (Z - zc) * lean) / math.hypot(1, lean), Y - yc, Z - zc; box = lambda a, b, c, w, h, t, o: np.sqrt(np.maximum(np.abs(a) - w + o, 0) ** 2 + np.maximum(np.abs(b) - h + o, 0) ** 2 + np.maximum(np.abs(c) - t + o, 0) ** 2) - o
    steel = box(q, r, p - .0012, .0195, .0125, .0030, .0014); steel = np.maximum(steel, -box(q, r, p - .004, .0150, .0034, .0040, .0006)); steel = np.minimum(steel, box(q - .0, r - .0092, p - .0040, .0080, .0022, .0022, .0010)); steel = np.minimum(steel, np.sqrt((np.abs(q) - .0160) ** 2 + (r + .0086) ** 2 + (p - .0040) ** 2) - .0019)
    # Cloth ends where the rubber begins.
    upper, strap = np.maximum(upper, .0245 - high), np.maximum(strap, .0245 - high)
    # The sole: a thick slab with a lip that holds the upper, and bars across it.
    a, b = edge - .0058, np.abs(high - .0125) - .0125; sole = np.minimum(np.maximum(a + .004, b + .004), 0) + np.sqrt(np.maximum(a + .004, 0) ** 2 + np.maximum(b + .004, 0) ** 2) - .004; lip = np.sqrt((edge - .0030) ** 2 + (high - .0265) ** 2) - .0036; sole = soft_min(sole, lip, .003)
    bars = np.abs((u + .006) % .0235 - .01175) - .0046; sole = soft_max(sole, -np.maximum(bars, high - .0085), .0016); sole = np.maximum(sole, -np.maximum(np.abs(edge + .024) - .0022, high - .006)); sole += line(high - .0185, .0010) * .0012 * (edge > -.004)
    cloth = soft_min(upper, strap, .0012); all_ = soft_min(cloth, sole, .0012); all_ = np.minimum(all_, steel)
    kind = np.full(shape, 1, np.int8); kind[np.broadcast_to(Z > .1005, shape) & (np.broadcast_to(layer, shape) < 0)] = 1; kind[np.broadcast_to(Z + .02 * smooth((.03 - Y) / .06), shape) > .134] = 4; kind[strap < upper] = 2; kind[sole < cloth] = 0; kind[steel < np.minimum(cloth, sole)] = 3
    return all_, kind


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; field, kind = grown(); v, f, _, _ = marching_cubes(nd.gaussian_filter(field, .5), 0, spacing=(STEP,) * 3); i = np.round(v / STEP).astype(int); at = kind[tuple(np.minimum(i, np.array(kind.shape) - 1).T)]; v += LOW; print('boot', len(v))
    me = bpy.data.meshes.new('fine'); me.from_pydata(v.tolist(), [], f[:, ::-1].tolist()); fine = link(bpy.data.objects.new('fine', me)); me.shade_smooth()
    if sum(p.normal.z for p in me.polygons if p.center.z < .004) > 0: me.flip_normals()
    names = list(DYES); rng = np.random.default_rng(7); lump = lambda size: nd.map_coordinates(nd.gaussian_filter(rng.standard_normal((48, 48, 48)), 1), (v / size % 48).T, order=1, mode='grid-wrap') * 3
    # They have walked here through wet dust. It stays where the bars and the seams are.
    colour = np.array([DYES[n] for n in names])[at]; dust = np.clip(smooth((.034 - v[:, 2]) / .034) * .42 + lump(.012) * .16 + lump(.0035) * .10 - .05, 0, .75)[:, None] * np.where(at == 3, .3, 1)[:, None]; colour = colour * (1 + lump(.006) * .06 + lump(.0016) * .05)[:, None]; colour = colour * (1 - dust) + np.array([.235, .195, .155]) * dust
    rough = np.array([ROUGH[n] for n in names])[at]; rough = np.stack([np.zeros(len(v)), np.clip(rough[:, 0] + dust[:, 0] * .35 + lump(.004) * .04, .2, 1), rough[:, 1] * (1 - dust[:, 0])], 1)
    for name, q in (('dye', colour), ('shine', rough)): me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([q, np.ones((len(q), 1))], 1).astype(np.float32).ravel())
    m = bpy.data.materials.new('fine'); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; c, r = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeVertexColor'); c.layer_name, r.layer_name = 'dye', 'shine'; t.links.new(c.outputs[0], p.inputs['Base Color']); t.links.new(r.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1; me.materials.append(m)
    # The weave. It is far too fine to be modelled.
    n, w, b = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeBump'); n.inputs['Scale'].default_value = 620; n.inputs['Detail'].default_value = 2; t.links.new(w.outputs['Position'], n.inputs['Vector']); b.inputs['Distance'].default_value = .00028; t.links.new(n.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], p.inputs['Normal'])
    o = link(fine.copy()); o.data = me.copy(); o.name = 'boot'; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; q = o.modifiers.new('fewer', 'DECIMATE'); q.ratio = 9500 / len(f); bpy.ops.object.modifier_apply(modifier=q.name)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(64), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT'); o.data.shade_smooth(); o.data.uv_layers[0].name = 'UVMap'
    size = 1024; k = bpy.data.materials.new('boots'); k.use_nodes = True; t = k.node_tree; o.data.materials.clear(); o.data.materials.append(k); s.render.engine = 'CYCLES'; s.cycles.use_denoising = False; e = s.render.bake; e.use_selected_to_active = True; e.cage_extrusion, e.max_ray_distance, e.margin = .003, .008, 10; got = {}
    for name, what, samples in (('colour', 'DIFFUSE', 4), ('shine', 'EMIT', 4), ('normal', 'NORMAL', 12), ('ao', 'AO', 40)):
        img = bpy.data.images.new(name, size, size, float_buffer=True); img.colorspace_settings.name = 'Non-Color'; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.nodes.active = i; s.cycles.samples = samples; bpy.ops.object.select_all(action='DESELECT'); fine.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=what, **({'pass_filter': {'COLOR'}} if what == 'DIFFUSE' else {})); a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a); got[name] = a.reshape(size, size, 4)[::-1, :, :3].copy()
    ao = nd.gaussian_filter(got['ao'][:, :, 0], .7); c = np.clip(got['colour'] * (.60 + .40 * ao[..., None]), 0, 1); c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); save = lambda n, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(WORK / f'boots-{n}.png')
    save('colour', c); save('normal', got['normal']); save('orm', np.stack([ao, got['shine'][:, :, 1], got['shine'][:, :, 2]], -1)); bpy.data.objects.remove(fine)
    v = np.array([q.co[:] for q in o.data.vertices]); right = link(o.copy()); right.data = o.data.copy(); o.data.vertices.foreach_set('co', (v + AT).astype(np.float32).ravel()); right.data.vertices.foreach_set('co', ((v + AT) * (-1, 1, 1)).astype(np.float32).ravel()); right.data.flip_normals(); o.name, right.name = 'bootL', 'bootR'; o.data.update(); right.data.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'boots.blend')); print('written', len(o.data.polygons), 'triangles')


main()
