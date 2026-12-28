"""How somebody goes up a ladder with the least effort: a body with weight, on a real ladder, whose hands and feet let go and take hold at the times
that were measured on people (a foot stands for about 61% of the time, every foot and every hand passes one rung, and a hand goes a little ahead of
the foot across from it). What nobody measured is worked out: how her hips rise and sway, how far she is from the ladder, how she leans, and how
hands and feet travel, so that knees, hips, shoulders and elbows have as little to do as possible.
python3 studio/shots/climb.py <out.json> [seconds for one rung]"""
import json
import math
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # So many small sums are quicker one after the other.

import numpy as np
from scipy.optimize import minimize

STEP = float(sys.argv[2]) if len(sys.argv) > 2 else .70
N, L, ANGLE, G = 48, .3002, math.radians(74), 9.81
UP, OUT = np.array([math.cos(ANGLE), math.sin(ANGLE)]), np.array([-math.sin(ANGLE), math.cos(ANGLE)])
#: Her size in metres, and what each part weighs with everything she wears, in kilograms.
THIGH, SHIN, UPPER, FORE, TRUNK = .378, .350, .290, .233, .475
MASS = {'trunk': 47., 'thigh': 8.6, 'shin': 4.4, 'foot': 2.6, 'upper': 2.7, 'fore': 2.4}
MOST = {'ankle': 140., 'knee': 190., 'hip': 230., 'shoulder': 65., 'elbow': 50., 'waist': 220.}
#: When a foot and a hand of the same pair move, in steps. A pair moves every second step.
LATE = float(sys.argv[3]) if len(sys.argv) > 3 else .5
FOOT, HAND = (0., .78), (LATE, LATE + .70)
#: How many rungs a hand is above the foot it belongs to.
HIGH = 5
U = np.arange(2 * N) / N
ramp = lambda x: np.clip(x, 0, 1)
quint = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
cross = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def waves(c, u):
    """Something that repeats with every step."""
    k = len(c) // 2; return sum(c[2 * i] * np.cos(2 * np.pi * (i + 1) * u) + c[2 * i + 1] * np.sin(2 * np.pi * (i + 1) * u) for i in range(k))


def swing(u, when):
    t = ramp((((u - when[0]) % 2)) / (when[1] - when[0])); return np.where((u - when[0]) % 2 < (when[1] - when[0]), t, 1.)


def bump(t, top): x = np.where(t < top, .5 * t / top, .5 + .5 * (t - top) / (1 - top)); return np.sin(np.pi * x) ** 2


def bend(a, b, one, two, way):
    """Where the knee or the elbow is. Too far apart: how much is missing."""
    d = b - a; far = np.linalg.norm(d, axis=-1); most = (one + two) * .9985; r = np.minimum(far, most); x = (one ** 2 - two ** 2 + r ** 2) / (2 * r); y = np.sqrt(np.maximum(one ** 2 - x ** 2, 0)); e = d / far[..., None]; n = np.stack([-e[..., 1], e[..., 0]], -1) * way; return a + e * x[..., None] + n * y[..., None], np.maximum(far - most, 0)


NAMES = [('rise', 4), ('off', 1), ('sway', 4), ('high', 1), ('lean', 1), ('nod', 4), ('foot', 5), ('hand', 4), ('heel', 4)]
#: How far each of them may go.
LIMIT = {'rise': .12, 'off': (.18, .60), 'sway': .06, 'high': (.733, .86), 'lean': (-.25, .45), 'nod': .15, 'foot': [(.06, .22), (.3, .7), (-.6, .6), (-.05, .08), (.2, .8)], 'hand': [(.04, .16), (.3, .7), (-.6, .6), (-.05, .08)], 'heel': [(-.25, .25), (0, 0), (.25, .25), (.5, .5)]}
START = {'rise': [0, 0, 0, 0], 'off': [.36], 'sway': [0] * 4, 'high': [.80], 'lean': [.05], 'nod': [0] * 4, 'foot': [.10, .45, 0, .02, .5], 'hand': [.09, .5, 0, .02], 'heel': [0, 0, .25, .5]}


def unpack(x):
    out, i = {}, 0
    for n, k in NAMES: out[n] = x[i:i + k]; i += k
    return out


def moves(p):
    """Everything about her at each moment of two steps, in the plane of the ladder: how far up it, and how far away from it."""
    at = lambda s, n: s[..., None] * UP + n[..., None] * OUT; one = np.ones(2 * N); u = U
    hip = at(L * (u + waves(p['rise'], u)) + p['high'] * one, p['off'] + waves(p['sway'], u)); lean = p['lean'] + waves(p['nod'], u); spine = np.stack([np.sin(lean), np.cos(lean)], -1); neck = hip + spine * TRUNK
    out = {'hip': hip, 'lean': lean, 'shoulder': neck, 'limbs': []}
    for pair in (0, 1):
        w = (u - pair); f = p['foot']; t = swing(w, FOOT); base = np.floor((w - FOOT[0]) / 2) * 2 + pair; q = quint(t ** math.exp(f[2])); tip = -.05 + f[4] * bump(t, .32) - .16 * bump(t, .86) + p['heel'][0] * np.where(t >= 1, 1, 0) * np.sin(np.pi * ramp(((w - FOOT[1]) % 2) / (2 - FOOT[1] + FOOT[0]))) ** 2
        # The foot turns about the rung it stands on; in the air, about the ankle.
        c, s = np.cos(tip), np.sin(tip); arm = np.stack([-.085 * c - .123 * s * -1 * 0 + .0 * s, .123 * c], -1); arm = np.stack([-.085 * c + .123 * s, .123 * c + .085 * s], -1); sole = at((base + 2 * q) * L + f[3] * bump(t, .8), f[0] * bump(t, np.clip(f[1], .25, .75))); ankle = sole + arm; toe = ankle + np.stack([.165 * c - .10 * s, -.165 * s - .10 * c], -1)
        knee, short = bend(hip, ankle, THIGH, SHIN, 1); h = p['hand']; w2 = u - pair; th = swing(w2, HAND); bh = np.floor((w2 - HAND[0]) / 2) * 2 + pair + HIGH; qh = quint(th ** math.exp(h[2])); grip = at((bh + 2 * qh) * L + h[3] * bump(th, .8), h[0] * bump(th, np.clip(h[1], .25, .75)))
        # A shoulder goes up with the arm that reaches, and forward.
        lift = .075 * bump(np.where(th < 1, th * .62, .62 + .38 * ramp(((w2 - HAND[1]) % 2) / (2 - HAND[1] + HAND[0]))), .62); shoulder = neck + spine * lift[:, None] + np.stack([np.cos(lean), -np.sin(lean)], -1) * (-.050 + .7 * lift)[:, None]
        # Her fingers lie over the rung, so her wrist is below it when it is high up, and nearly beside it when she has come up to it.
        fold = .62 - .42 * ramp((grip[:, 1] - shoulder[:, 1] + .05) / .45); c, s = np.cos(fold)[:, None], np.sin(fold)[:, None]; wrist = grip - (UP * c - OUT * s) * .078 + (UP * s + OUT * c) * .045; elbow, less = bend(shoulder, wrist, UPPER, FORE, -1)
        out['limbs'].append({'ankle': ankle, 'knee': knee, 'sole': sole, 'toe': toe, 'short': short, 'grip': grip, 'wrist': wrist, 'elbow': elbow, 'less': less, 'shoulder': shoulder, 'stands': (t >= 1) | (t <= 0), 'holds': (th >= 1) | (th <= 0), 'tf': t, 'th': th, 'tip': tip, 'since': ((w - FOOT[1]) % 2), 'held': ((w2 - HAND[1]) % 2)})
    return out


def speed(a, per):
    """Twice, how fast it changes. After two steps everything is two rungs further up."""
    gain = 2 * L * UP if a.ndim == 2 else 0; dt = STEP / N; before, after = np.concatenate([a[-1:] - (gain if per else 0), a[:-1]]), np.concatenate([a[1:], a[:1] + (gain if per else 0)]); return (after - 2 * a + before) / dt ** 2


def effort(x, full=False):
    p = unpack(x); m = moves(p); hip = m['hip']; spine = np.stack([np.sin(m['lean']), np.cos(m['lean'])], -1); parts = [('trunk', hip + spine * .33)]
    for a in m['limbs']: parts += [('thigh', hip * .57 + a['knee'] * .43), ('shin', a['knee'] * .55 + a['ankle'] * .45), ('foot', a['ankle'] * .55 + a['toe'] * .45), ('upper', a['shoulder'] * .55 + a['elbow'] * .45), ('fore', a['elbow'] * .45 + a['grip'] * .55)]
    need = {i: (c, MASS[n] * (speed(c, True) + [0, G])) for i, (n, c) in enumerate(parts)}; spin = MASS['trunk'] * .062 * speed(m['lean'], False)
    # The four places where the ladder carries her: what each has to bear so that she moves as she does.
    ends = [m['limbs'][0]['sole'], m['limbs'][1]['sole'], m['limbs'][0]['grip'], m['limbs'][1]['grip']]; on = []
    for i, (when, a, key) in enumerate(((FOOT, m['limbs'][0], 'since'), (FOOT, m['limbs'][1], 'since'), (HAND, m['limbs'][0], 'held'), (HAND, m['limbs'][1], 'held'))):
        long = 2 - (when[1] - when[0]); t = a[key]; soft = np.minimum(quint(ramp(t / .11)), quint(ramp((long - t) / .11))); on.append(np.where(a['stands' if i < 2 else 'holds'] & (t <= long), soft, 0))
    on = np.stack(on, 1); K = 2 * N; total = sum(f for _, f in need.values()); turn = sum(cross(c - hip, f) for c, f in need.values()) - spin
    # Torques of the joints are linear in those four forces.
    def torque(limb, joint): # noqa: E306
        i = limb; a = m['limbs'][i % 2]; base = 1 + 5 * (i % 2); at = {'ankle': a['ankle'], 'knee': a['knee'], 'hip': hip, 'shoulder': a['shoulder'], 'elbow': a['elbow']}[joint]; beyond = {'ankle': [2], 'knee': [2, 1], 'hip': [2, 1, 0], 'elbow': [4], 'shoulder': [4, 3]}[joint]; arm = ends[i] - at; A = np.stack([-arm[:, 1], arm[:, 0]], 1); b = -sum(cross(need[base + k][0] - at, need[base + k][1]) for k in beyond); return A / MOST[joint], b / MOST[joint]
    rows, right = np.zeros((K, 10 + 8, 8)), np.zeros((K, 18)); r = 0
    for limb, joints in ((0, ('ankle', 'knee', 'hip')), (1, ('ankle', 'knee', 'hip')), (2, ('elbow', 'shoulder')), (3, ('elbow', 'shoulder'))):
        for j in joints: A, b = torque(limb, j); rows[:, r, 2 * limb:2 * limb + 2] = A; right[:, r] = -b; r += 1
    for i in range(8): rows[:, 10 + i, i] = .00010 / np.maximum(on[:, i // 2], 1e-3)
    C = np.zeros((K, 3, 8)); c = np.zeros((K, 3))
    for i in range(4): C[:, 0, 2 * i] = 1; C[:, 1, 2 * i + 1] = 1; d = ends[i] - hip; C[:, 2, 2 * i] = -d[:, 1]; C[:, 2, 2 * i + 1] = d[:, 0]
    c[:, :2] = total; c[:, 2] = turn; H = np.einsum('kri,krj->kij', rows, rows) + 1e-9 * np.eye(8); g = np.einsum('kri,kr->ki', rows, right); KKT = np.zeros((K, 11, 11)); KKT[:, :8, :8] = H; KKT[:, 8:, :8] = C; KKT[:, :8, 8:] = C.transpose(0, 2, 1); F = np.linalg.solve(KKT, np.concatenate([g, c], 1)[..., None])[:, :8, 0]; t = np.einsum('kri,ki->kr', rows, F) - right; T = t[:, :10]
    rate = (np.roll(T, -1, 0) - T) * N / STEP; along = lambda v: v @ OUT
    a = m['limbs'][0]; knee = along(a['knee']); toe = along(a['toe']); height = a['toe'] @ UP; near = np.min(np.abs((height / L) - np.round(height / L)) * L); air = (a['tf'] > .12) & (a['tf'] < .86)
    fold = lambda q, one, two, joint: np.arccos(np.clip(np.einsum('ij,ij->i', one - joint, two - joint) / (np.linalg.norm(one - joint, axis=1) * np.linalg.norm(two - joint, axis=1)), -1, 1)); K_, E_ = math.pi - fold(0, hip, a['ankle'], a['knee']), math.pi - fold(0, a['shoulder'], a['wrist'], a['elbow'])
    jerk = lambda v: np.mean(((np.roll(v, -1) - v) * N / STEP) ** 2)
    cost = np.mean((T ** 2).sum(1)) + .0022 * np.mean((rate ** 2).sum(1)) + 4000 * np.mean(sum(q['short'] ** 2 + q['less'] ** 2 for q in m['limbs'])) + 60 * np.mean(np.maximum(.090 - knee, 0) ** 2) * 10 + 60 * np.mean(np.where(air, np.maximum(.035 - toe, 0), 0) ** 2) * 20 + 30 * np.mean(np.maximum(.26 - K_, 0) ** 2) + 20 * np.mean(np.maximum(.22 - E_, 0) ** 2) + .012 * np.mean((speed(hip, True) ** 2).sum(1)) + 1e-6 * np.mean(np.maximum(-F[:, 1], 0) ** 2) + .0006 * (jerk(K_) + jerk(E_)) + 1.5 * max(0, p['foot'][0] - .17) ** 2 * 30 + 1.0 * max(0, .06 - p['hand'][0]) ** 2 * 60
    cost += .02 * float(np.sum(np.square(p['rise'])) * 4 + np.sum(np.square(p['sway'])) * 30 + np.sum(np.square(p['nod'])) * 5) + .3 * (p['foot'][2] ** 2 + p['hand'][2] ** 2) + 20 * (p['foot'][3] ** 2 + p['hand'][3] ** 2) + .4 * (p['foot'][4] - .5) ** 2 + 2 * p['heel'][0] ** 2
    if not full: return float(cost)
    return cost, p, m, F, T, K_, E_


def main():
    x = np.concatenate([START[n] for n, _ in NAMES]).astype(float); best = None
    span = [b for n, k in NAMES for b in (LIMIT[n] if isinstance(LIMIT[n], list) else [LIMIT[n]] if isinstance(LIMIT[n], tuple) else [(-LIMIT[n], LIMIT[n])] * k)]
    if len(sys.argv) > 4: q = json.load(open(sys.argv[4])); x = np.concatenate([np.atleast_1d(q[n]) for n, _ in NAMES]).astype(float)  # Goes on from what was found before.
    for away in ((x[4],) if len(sys.argv) > 4 else (.36, .28, .46)):
        y = x.copy(); y[4] = away; r = minimize(effort, y, method='L-BFGS-B', bounds=span, options={'maxiter': 300 if len(sys.argv) > 4 else 160, 'maxfun': 16000}); print('from', away, round(effort(y), 3), '->', round(r.fun, 4), r.nit)
        if best is None or r.fun < best.fun: best = r
    cost, p, m, F, T, K_, E_ = effort(best.x, True); weight = sum((1 if n == 'trunk' else 2) * w for n, w in MASS.items()) * G; deg = np.degrees; a = m['limbs'][0]
    print({k: np.round(v, 4).tolist() for k, v in p.items()}); print('knee', deg(K_).min().round(), deg(K_).max().round(), 'elbow', deg(E_).min().round(), deg(E_).max().round(), 'lean', deg(m['lean']).min().round(1), deg(m['lean']).max().round(1), 'hips from ladder', (m['hip'] @ OUT).min().round(3), (m['hip'] @ OUT).max().round(3)); print('share of her weight: feet', (np.linalg.norm(F[:, :2], axis=1).max() / weight).round(2), 'hands', (np.linalg.norm(F[:, 4:6], axis=1).max() / weight).round(2), 'short', a['short'].max().round(4), a['less'].max().round(4)); v = np.diff(m['hip'] @ UP) * N / STEP; print('hips m/s', v.min().round(3), v.max().round(3))
    json.dump({'step': STEP, 'foot': FOOT, 'hand': HAND, 'high': HIGH, **{k: np.asarray(v).tolist() for k, v in p.items()}}, open(sys.argv[1], 'w')); return m


if __name__ == '__main__': main()
