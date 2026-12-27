"""Coco the chameleon: python3 studio/shots/chameleon.py <out.glb> [--step=.0019]
Its nose is towards -y, the branch it stands on lies along y, and its top is at 0. Its tail is grown straight: it curls up in the app (src/film/Coco.ts), and so does the choice of its colours.
Its picture says where each colour goes, not which one it is. Red: 0 is what most of it has, .5 its bands, 1 its light spots. Green: light and dark. Blue: a number of its own for every scale, and nothing where there is no skin."""
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flesh import Body, Space, noise, paint, smax, smin, smooth  # noqa: E402

OUT = Path(sys.argv[1]); WORK = OUT.parent / 'chameleon'; STEP = float(next((a[7:] for a in sys.argv if a.startswith('--step=')), .0019))
EYE = np.array([.0200, -.1760, .1440]); LOOK = np.array([.88, -.42, .14]); LOOK /= np.linalg.norm(LOOK); REACH, HOLE = .0205, .0046
TAIL = [.112, .156, .198, .238, .276, .312, .346, .378, .408, .436, .462]
def tail_at(y): return .098 - .010 * np.clip((y - .112) / .35, 0, 1)
JOINTS = {
    'hips': (0, .085, .100), 'spine': (0, .005, .112), 'chest': (0, -.070, .108), 'neck': (0, -.112, .116), 'head': (0, -.138, .126), 'jaw': (0, -.146, .1205), 'eyeL': tuple(EYE),
    'armL': (.024, -.078, .090), 'foreL': (.058, -.058, .064), 'handL': (.036, -.080, .017), 'legL': (.022, .080, .086), 'shinL': (.060, .058, .060), 'footL': (.036, .084, .017),
}
JOINTS |= {f'tail{i}': (0, y, float(tail_at(y))) for i, y in enumerate(TAIL)}
UP = {'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'jaw': 'head', 'eyeL': 'head', 'armL': 'chest', 'foreL': 'armL', 'handL': 'foreL', 'legL': 'hips', 'shinL': 'legL', 'footL': 'shinL', 'tail0': 'hips'} | {f'tail{i}': f'tail{i - 1}' for i in range(1, len(TAIL))}
#: Its mouth: a long line from the tip of its nose to a place under its eyes, where it turns up.
CORNER, NOSE, GAP = -.1500, -.2280, .0021
def line_of(y): t = np.clip((y - NOSE) / (CORNER - NOSE), 0, 1.2); return .1165 - .0030 * np.sin(np.clip(t, 0, 1) * math.pi * .9) + .0062 * t ** 3
def lips(y): t = np.clip((y - NOSE) / (CORNER - NOSE), -1, 1.2); return GAP * np.sqrt(np.clip(1 - np.clip(t, 0, 2) ** 4, 0, 1))
def ridge(y): return np.where(y < -.096, .150 + (y + .096) * -.1, .100 + .061 * np.sqrt(np.clip(1 - ((y - .002) / .128) ** 2, 0, 1)))


def spikes(s, y0, y1, pitch, high, wide, base, down=False):
    """A row of little cones, along its back or under its chin."""
    i = np.floor((s.y - y0) / pitch); mid = y0 + (i + .5) * pitch; size = .75 + .25 * np.sin(i * 2.1); size = size * smooth(y0 - .001, y0 + .030, mid) * smooth(y1 + .001, y1 - .030, mid); b = base(mid); t = ((b - s.z) if down else (s.z - b)) / np.maximum(high * size, 1e-4)
    lean = (s.y - mid) - .25 * high * np.clip(t, 0, 1); d = (np.sqrt(s.ax ** 2 + lean ** 2) - wide * size * (1 - np.clip(t, -.5, 1))) * .85; return np.maximum(np.maximum(d, np.maximum(t - 1, -.7 - t) * high), np.maximum(y0 - s.y, s.y - y1))


def mitt(s, at, r=.0068):
    """Five toes in two bundles, that hold on to a branch like a pair of tongs."""
    x, y, z = at; d = s.ball((x - .003, y, z - .009), (.0105, .0110, .0098))
    for j, o in enumerate((-.0060, .0060)): d = smin(d, smin(s.bone((x - .006, y + o, z - .008), (x - .024, y + o * 1.35, z - .0125), r, r * .86), s.bone((x - .024, y + o * 1.35, z - .0125), (x - .036, y + o * 1.3, z - .0165), r * .84, r * .58), .003), .0032)
    for j, o in enumerate((-.0085, 0, .0085)): d = smin(d, smin(s.bone((x - .001, y + o * .8, z - .012), (x - .0015, y + o * 1.15, z - .030), r * .92, r * .80), s.bone((x - .0015, y + o * 1.15, z - .030), (x - .010, y + o * 1.1, z - .044), r * .78, r * .54), .003), .0030)
    return d


def shape(P):
    s = Space(np.stack(P)); ax, y, z = s.ax, s.y, s.z; J = {k: np.array(v) for k, v in JOINTS.items()}; parts = {}
    parts['spine'] = smin(s.ball((0, .008, .103), (.0330, .088, .053)), s.ball((0, -.004, .080), (.0315, .078, .036)), .03)
    parts['chest'] = smin(s.ball((0, -.066, .100), (.0290, .050, .043)), s.ball((0, -.080, .090), (.0270, .036, .034)), .025); parts['hips'] = smin(s.ball((0, .074, .098), (.0270, .046, .040)), s.bone((0, .080, .098), (0, .116, .098), .026, .021), .022)
    parts['neck'] = smin(s.bone((0, -.090, .108), (0, -.140, .122), .0300, .0275), s.ball((0, -.140, .102), (.0190, .040, .020)), .016)
    head = smin(s.ball((0, -.162, .1330), (.0275, .044, .0265)), s.bone((0, -.176, .1290), (0, -.2130, .1215), .0220, .0135), .014); head = smin(head, s.ball((0, -.186, .1115), (.0185, .036, .0105)), .010); casque = smax(s.bone((0, -.160, .146), (0, -.108, .196), .0260, .0070), ax - (.0125 - .05 * np.clip(z - .150, 0, .05)), .008); head = smin(head, casque, .012)
    brow = s.bone((.0110, -.2080, .1310), (.0165, -.1500, .1610), .0042, .0050); head = smin(head, brow, .006); parts['head'] = head
    # A turret for each eye, and only a small window in it.
    turret = smin(s.ball(EYE, .0168), s.bone(EYE, EYE + LOOK * REACH, .0150, .0068), .004); parts['eyeL'] = turret
    line = [np.array((0, q, float(tail_at(q)))) for q in TAIL]; w = np.interp(TAIL, (TAIL[0], TAIL[2], TAIL[-1]), (.0215, .0165, .0052)); [parts.__setitem__(f'tail{i}', s.bone(line[i], line[i + 1] if i + 1 < len(TAIL) else (0, .480, .088), w[i], w[i + 1] if i + 1 < len(TAIL) else .0036)) for i in range(len(TAIL))]
    for a, b, c, w0, w1, w2 in (('armL', 'foreL', 'handL', .0165, .0128, .0098), ('legL', 'shinL', 'footL', .0180, .0132, .0098)): parts[a] = s.bone(J[a], J[b], w0, w1); parts[b] = s.bone(J[b], J[c], w1 * .97, w2); parts[c] = mitt(s, J[c])
    d = smin(smin(parts['spine'], parts['chest'], .03), parts['hips'], .028); d = smin(d, parts['neck'], .020); d = smin(d, head, .012); tail = np.minimum.reduce([parts[f'tail{i}'] for i in range(len(TAIL))]); d = smin(d, tail, .012)
    for a, b, c in (('armL', 'foreL', 'handL'), ('legL', 'shinL', 'footL')): d = smin(d, smin(smin(parts[a], parts[b], .006), parts[c], .005), .010)
    d = smin(d, spikes(s, -.094, .118, .0092, .0105, .0040, lambda q: ridge(q) - .0010), .0016); d = smin(d, spikes(s, -.212, -.090, .0088, .0085, .0032, lambda q: .1010 + .10 * np.clip(-.165 - q, 0, 1) - .013 * np.exp(-((q + .135) / .035) ** 2), True), .0014)
    d = smin(d, turret, .0035); tip = EYE + LOOK * (REACH + .0045); d = smax(d, -(np.sqrt((ax - tip[0]) ** 2 + (y - tip[1]) ** 2 + (z - tip[2]) ** 2) - HOLE * 1.25), .0012)
    d = d + .0011 * np.exp(-(((ax - .0095) / .0016) ** 2 + ((y + .2160) / .0022) ** 2 + ((z - .1290) / .0020) ** 2))
    lip = z - line_of(y); inside = np.maximum(np.abs(lip) - lips(y), y - CORNER); d = smax(d, -np.where(y < -.140, np.maximum(inside, -(d + .015)), .05), .0009); return d, parts


def skin(v, n, parts):
    x, y, z = v.T; ax = np.abs(x); warp = noise(v, .035, 31) * .8 + noise(v, .012, 32) * .45; tail = np.minimum.reduce([parts[f'tail{i}'] for i in range(len(TAIL))]); body = np.minimum.reduce([parts[k] for k in ('spine', 'chest', 'hips')]); legs = np.minimum.reduce([parts[k] for k in ('armL', 'foreL', 'handL', 'legL', 'shinL', 'footL')]); head = np.minimum(parts['head'], parts['neck']); on_head = smooth(-.120, -.135, y) * (z > .085); on_legs = smooth(.004, -.002, legs - body) * (1 - on_head); on_tail = smooth(.100, .125, y) * (1 - on_legs)
    # Wide bands that lean, a row of light spots on each side, rings on its tail and legs, and rays round its eyes.
    lean = y + .18 * (z - .10) + .0045 * warp; bands = smooth(-.15, .55, np.sin(lean * 118 + 1.2)) * (1 - on_head) * (1 - on_legs) * (1 - on_tail) * smooth(.060, .080, z); rings = smooth(-.1, .5, np.sin(y * 150 + .5 * warp)); hoops = smooth(.0, .6, np.sin(z * 330 + warp * .8)); u = y - np.round((y + .066) / .0532) * .0532 + .066 - .066; row = np.exp(-((((y + .012 + .0266) % .0532 - .0266) / .0110) ** 2 + ((z - .104 - .004 * warp) / .0085) ** 2)) * (np.abs(y) < .092) * (ax > .012)
    fleck = smooth(1.05, 1.5, noise(v, .0085, 7)) * .8; e = v * np.array([1, 1, 1]); e[:, 0] = ax; q = e - EYE; along = q @ LOOK; a = np.arctan2(q[:, 2], -q[:, 1]); near = np.linalg.norm(q, axis=1); rays = smooth(.25, .75, np.sin(a * 5 + .6)) * smooth(.052, .030, near) * on_head * smooth(.017, .020, near); turret = smooth(.0015, -.0010, parts['eyeL'] - parts['head']) * on_head; whorl = smooth(-.1, .5, np.sin(a * 9)) * turret; crest = smooth(.0, .004, z - ridge(y) + .001) * (ax < .006) * (y > -.094) * (y < .118); stripe = np.exp(-((z - line_of(y) - .0062) / .0026) ** 2) * (y < -.150) * on_head
    r = np.clip(.5 * np.maximum.reduce([bands, rings * on_tail, hoops * on_legs, rays, whorl]) + .5 * 0, 0, .5); light = np.clip(np.maximum.reduce([row * 1.1, fleck * (1 - on_head) * (1 - on_tail) * .8, crest, stripe * .9, smooth(.0675, .058, z) * (np.abs(y) < .1) * (1 - on_legs) * .55, turret * np.exp(-((near - .0150) / .0022) ** 2) * .9]), 0, 1); r = r * (1 - light) + light
    shade = np.clip(.50 + .055 * noise(v, .018, 1) + .040 * noise(v, .006, 2) + .10 * smooth(.09, .16, z) - .06 * smooth(.08, .05, z), .15, .95); window = np.linalg.norm(e - (EYE + LOOK * (REACH + .0045)), axis=1); hole = smooth(HOLE * 1.42, HOLE * 1.22, window); shade = shade * (1 - hole * .92) * (1 - .5 * np.exp(-((window - HOLE * 1.5) / .0011) ** 2)); lip = z - line_of(y); deep = smooth(.0004, -.0006, np.maximum(np.abs(lip) - lips(y), y - CORNER)) * (y < -.142); shade = shade * (1 - .75 * np.exp(-((np.abs(lip) - lips(y)) / .0008) ** 2) * (y < CORNER + .002) * (1 - deep))
    own = .30 + 0 * z; own = own * (1 - deep); shade = shade * (1 - deep) + .5 * deep; r = r * (1 - deep); return np.stack([r, shade, own], 1), .52 + 0 * z, np.concatenate([np.stack([x * 0, y * 0 + 1, z * 0], 1), 0 * z[:, None]], 1)


def scales(t, p):
    """Small round scales everywhere, and larger ones among them, each with a number of its own."""
    N = lambda k, **v: [setattr(q := t.nodes.new('ShaderNode' + k), a, b) for a, b in v.items()] and q if v else t.nodes.new('ShaderNode' + k); L = t.links.new; g = N('NewGeometry'); dye = next(l.from_socket for l in t.links if l.to_socket == p.inputs['Base Color']); small, wide = N('TexVoronoi'), N('TexVoronoi'); edge = N('TexVoronoi', feature='DISTANCE_TO_EDGE'); big = N('TexVoronoi')
    for q, k in ((small, 330), (edge, 330), (big, 95)): q.inputs['Scale'].default_value = k; L(g.outputs['Position'], q.inputs['Vector'])
    def maths(op, a, b=0.0): q = N('Math', operation=op); [L(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
    dome = maths('MINIMUM', maths('MULTIPLY', edge.outputs['Distance'], 3.4), 1.0); knob = maths('SUBTRACT', 1.0, maths('MINIMUM', maths('MULTIPLY', big.outputs['Distance'], 2.6), 1.0)); high = maths('ADD', maths('POWER', dome, .6), maths('MULTIPLY', knob, .9)); b = N('Bump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .75, .0011; L(high, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    a, r, o = N('SeparateColor'), N('SeparateColor'), N('CombineColor'); L(dye, a.inputs[0]); L(small.outputs['Color'], r.inputs[0]); skin_ = maths('GREATER_THAN', a.outputs[2], .15); L(a.outputs[0], o.inputs[0]); L(maths('MULTIPLY', a.outputs[1], maths('ADD', .62, maths('MULTIPLY', maths('POWER', dome, .5), .42))), o.inputs[1]); L(maths('MULTIPLY', skin_, maths('ADD', .22, maths('MULTIPLY', r.outputs[0], .74))), o.inputs[2]); L(o.outputs[0], p.inputs['Base Color'])


def main():
    soft = {'': .008, 'hips': .026, 'spine': .028, 'chest': .024, 'neck': .020, 'head': .012, 'eyeL': .0022, 'armL': .009, 'legL': .010, 'foreL': .006, 'shinL': .006, 'handL': .004, 'footL': .004} | {f'tail{i}': .012 for i in range(len(TAIL))}
    stiff = [('foreL', 'armL', .010), ('handL', 'foreL', .006), ('shinL', 'legL', .010), ('footL', 'shinL', .006)] + [(f'tail{i}', f'tail{i - 1}', .017 - .0006 * i) for i in range(1, len(TAIL))]
    b = Body('chameleon', WORK, JOINTS, UP, shape, skin, (-.092, -.246, -.056), (.092, .492, .214), STEP, 26000, 2048, soft, stiff, bumps=scales, cage=(.0016, .0045))
    x, y, z = b.w.T; ax = np.abs(x); zero = x * 0; lip = z - line_of(y); gap = lips(y); front = smooth(CORNER + .003, CORNER - .008, y) * smooth(.030, .018, np.abs(lip)); side = np.sign(lip); over = np.maximum(np.abs(lip) - gap, 0)
    b.key('shut', np.stack([zero, zero, np.where(np.abs(lip) < gap, -lip * .97, -side * gap * np.exp(-(over / .004) ** 2)) * front], 1))
    below = smooth(.0006, -.0006, lip) * smooth(-.030, -.014, lip) * smooth(CORNER + .012, CORNER - .012, y); a = math.radians(24); dy, dz = y - CORNER, z - .1225; b.key('open', np.stack([zero, below * (dy * math.cos(a) - dz * math.sin(a) - dy), below * (dy * math.sin(a) + dz * math.cos(a) - dz)], 1))
    cheek = np.exp(-(((y + .154) / .013) ** 2 + ((z - line_of(y)) / .009) ** 2)) * (ax > .008); b.key('smile', np.stack([np.sign(x) * cheek * .0022, cheek * .0035, cheek * .0046], 1))
    e = b.w.copy(); e[:, 0] = ax; q = e - (EYE + LOOK * (REACH + .0030)); r = np.linalg.norm(q, axis=1); k = np.exp(-(np.maximum(r - HOLE * .6, 0) / .0036) ** 2); mv = -q * k[:, None] * .93 + LOOK * (k * .0022)[:, None]; mv[:, 0] *= np.sign(x + 1e-9); b.key('blink', mv)
    puff = np.exp(-(((y + .150) / .040) ** 2 + ((z - .098) / .020) ** 2)); b.key('puff', np.stack([np.sign(x) * puff * .010, zero, -puff * .014], 1)); flat = np.exp(-(((y - .005) / .085) ** 2 + ((z - .092) / .040) ** 2)); b.key('breath', np.stack([np.sign(x) * flat * .0045, zero, zero], 1))
    for k, sx in (('L', 1), ('R', -1)):
        at = (EYE + LOOK * (REACH - .0024)) * (sx, 1, 1); m = bmesh.new(); bmesh.ops.create_uvsphere(m, u_segments=28, v_segments=18, radius=.0056); m.transform(Matrix.Translation(at)); b.add(f'ball{k}', m, paint(WORK, 'bead', (.012, .009, .006), .06), f'eye{k}')
        m = bmesh.new(); bmesh.ops.create_circle(m, segments=28, radius=.0036); ring = list(m.verts); inner = [m.verts.new(p.co * .52) for p in ring]; [m.faces.new((ring[i], ring[(i + 1) % 28], inner[(i + 1) % 28], inner[i])) for i in range(28)]; look = Vector(LOOK * (sx, 1, 1)); m.transform(Matrix.Translation(Vector(at) + look * .0046) @ look.to_track_quat('Z', 'Y').to_matrix().to_4x4()); b.add(f'gold{k}', m, paint(WORK, 'gold', (.62, .36, .05), .3), f'eye{k}')
    b.save(OUT)


if __name__ == '__main__': main()
