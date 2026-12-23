"""Everyone under the sea. Most of them swim, so they hang in the water instead of standing."""
from kinds import *  # noqa: F403
from workshop import toy

PINK = clay("#ffab9f")


def _swimmer(name: str, yaw: float) -> tuple[Model, Clay]:
    m = Model(name, yaw=yaw)
    m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.45, 0), "body")
    m.bone("head", (0, 0.45, 0.1), "body")
    m.traits["swims"] = 1
    return m, m.clay(k=0.05)


@toy
def whale() -> Model:
    m, c = _swimmer("whale", 40)
    blue, belly = clay("#3f86d8"), clay("#fdf3e2")
    c.ball("torso", (0, 0.4, 0.06), (0.36, 0.34, 0.42), blue)
    c.limb("torso", (0, 0.36, -0.1), (0, 0.4, -0.42), 0.26, 0.1, blue, k=0.14)
    tail = m.bone("tail1", (0, 0.4, -0.4), "body")
    tip = m.bone("tail2", (0, 0.52, -0.56), tail)
    c.tube([tail, tip], [(0, 0.4, -0.38), (0, 0.46, -0.52), (0, 0.6, -0.6)], [0.1, 0.055, 0.045], blue, 8, k=0.05)
    for s, t in LR:
        c.ball(tip, (s * 0.11, 0.655, -0.62), (0.14, 0.036, 0.075), blue, (0, s * 26, s * 20), k=0.03)
        fin = m.bone(f"arm{t}", (s * 0.3, 0.26, 0.12), "body")
        c.ball(fin, (s * 0.42, 0.2, 0.08), (0.15, 0.03, 0.08), blue, (0, s * 20, s * -30), k=0.03)
    c.patch(lambda p: p[:, 1] - 0.33 - 0.05 * p[:, 2], belly, on="torso")
    for i in range(-3, 4):  # Pleats under the chin.
        c.patch(lambda p, i=i: np.maximum(np.maximum(np.abs(p[:, 0] - i * 0.075) - 0.006, p[:, 1] - 0.29), 0.1 - p[:, 2]), clay("#e6d5bb"), on="torso")
    spout = m.bone("spout", (0, 0.73, 0.02), "body")
    m.solid("torso", clay("#2f6ab4"), ring(0.035, 0.014, 16, 8).moved((0, 0.735, 0.04), (4, 0, 0)))
    for i in range(7):
        a = i * 2 * math.pi / 7
        far = [(0, 0.72, 0.03), (math.sin(a) * 0.05, 0.92, 0.03 + math.cos(a) * 0.05), (math.sin(a) * 0.17, 1.0, 0.03 + math.cos(a) * 0.14), (math.sin(a) * 0.24, 0.9, 0.03 + math.cos(a) * 0.2)]
        m.solid(spout, WATER, rod(far, [0.03, 0.026, 0.024, 0.03], 8, 10))
    drops(m, spout, [(0.26, 0.82, 0.12), (-0.2, 0.8, 0.2), (0.05, 1.08, 0.04), (-0.25, 0.84, -0.08)], 0.026, WATER)
    m.only("b", spout)
    m.pose("b", body=dict(r=(-9, 0, 0)), tail1=(18, 0, 0), tail2=(20, 0, 0), armL=(0, 0, 24), armR=(0, 0, -24))
    return Build(m, c, (0, 0.4, 0.06)).face((0.2, 0.03, 0.036, 1.2, 24), (0.25, -0.05, 0.044, 34), (-0.06, 0.12), ("smile", "happy"), bone="torso")


@toy
def dolphin() -> Model:
    m, c = _swimmer("dolphin", 58)
    blue, belly = clay("#6fb2e4"), clay("#f4faff")
    c.ball("torso", (0, 0.42, 0.0), (0.19, 0.2, 0.36), blue)
    c.ball("head", (0, 0.46, 0.24), (0.175, 0.175, 0.19), blue, k=0.08)
    c.limb("head", (0, 0.405, 0.38), (0, 0.4, 0.52), 0.07, 0.045, blue, k=0.05)
    t1 = m.bone("tail1", (0, 0.4, -0.28), "body")
    t2 = m.bone("tail2", (0, 0.35, -0.48), t1)
    c.tube([t1, t2], [(0, 0.42, -0.22), (0, 0.38, -0.4), (0, 0.3, -0.56)], [0.13, 0.065, 0.035], blue, 8, k=0.08)
    for s, t in LR:
        c.ball(t2, (s * 0.09, 0.29, -0.6), (0.12, 0.022, 0.06), blue, (0, s * 28, s * -6), k=0.02)
        fin = m.bone(f"arm{t}", (s * 0.15, 0.32, 0.12), "body")
        c.ball(fin, (s * 0.24, 0.24, 0.06), (0.12, 0.022, 0.055), blue, (0, s * 30, s * -42), k=0.02)
    c.slab("torso", (0, 0.58, -0.06), blob([(-0.02, 0), (0.09, 0.0), (-0.06, 0.17), (-0.1, 0.18)], 24), 0.024, blue, (0, 90, 0), k=0.03)
    c.patch(lambda p: p[:, 1] - 0.36 - 0.07 * np.clip(p[:, 2], -1, 0.4), belly, on=("torso", "head"))
    splash = m.bone("splash", (0, 0.2, -0.4), "root")
    drops(m, splash, [(0.16, 0.14, -0.5), (-0.14, 0.2, -0.56), (0.02, 0.06, -0.62), (0.2, 0.05, -0.36), (-0.18, 0.04, -0.34)], 0.03, WATER)
    m.only("b", splash)
    m.pose("a", body=(4, 0, 0))
    m.pose("b", body=dict(r=(-44, 0, 0), t=(0, 0.06, 0)), tail1=(-24, 0, 0), tail2=(-22, 0, 0), head=(12, 0, 0), armL=(0, 0, 26), armR=(0, 0, -26))
    return Build(m, c, (0, 0.46, 0.24)).face((0.02, 0.03, 0.034, 1.2, 74), (0.0, -0.045, 0.036, 58), (-0.052, 0.055), ("smile", "happy"))


@toy
def fish() -> Model:
    m, c = _swimmer("fish", 58)
    orange, white, dark = clay("#ff8a2a"), clay("#fffaf0"), clay("#4a2c2a")
    c.ball("torso", (0, 0.42, 0.02), (0.2, 0.3, 0.36), orange)
    t1 = m.bone("tail1", (0, 0.42, -0.3), "body")
    fan = blob([(0.06, 0), (-0.06, 0.2), (-0.2, 0.19), (-0.16, 0), (-0.2, -0.19), (-0.06, -0.2)], 30)
    c.slab(t1, (0, 0.42, -0.36), fan * 1.05, 0.032, orange, (0, -90, 0), k=0.05)
    c.slab("torso", (0, 0.66, 0), blob([(-0.17, 0), (0.12, 0.0), (0.05, 0.12), (-0.1, 0.13)], 24), 0.026, orange, (0, -90, 0), k=0.03)
    c.slab("torso", (0, 0.17, -0.04), blob([(-0.1, 0.03), (0.08, 0.03), (-0.02, -0.1), (-0.1, -0.08)], 24), 0.024, orange, (0, -90, 0), k=0.03)
    for s, t in LR:
        fin = m.bone(f"arm{t}", (s * 0.18, 0.36, 0.08), "body")
        c.ball(fin, (s * 0.23, 0.34, 0.0), (0.028, 0.075, 0.1), orange, (0, s * -34, 0), k=0.02)
        c.patch(lambda p, s=s: 0.055 + p[:, 2] + 0.0 * s, dark, on=fin)
    for z, w in ((0.1, 0.048), (-0.17, 0.042)):
        c.patch(lambda p, z=z, w=w: np.abs(p[:, 2] - z - 0.03 * np.cos((p[:, 1] - 0.42) * 6)) - w - 0.014, dark, on="torso")
        c.patch(lambda p, z=z, w=w: np.abs(p[:, 2] - z - 0.03 * np.cos((p[:, 1] - 0.42) * 6)) - w, white, on="torso")
    c.patch(lambda p: p[:, 2] + 0.5, dark, on=t1)
    c.patch(lambda p: np.abs(p[:, 2] + 0.35) - 0.03, white, on=t1)
    splash = m.bone("splash", (0, 0.2, 0), "root")
    drops(m, splash, [(0.22, 0.12, 0.1), (-0.22, 0.14, 0.05), (0.1, 0.04, -0.2), (-0.12, 0.02, 0.2)], 0.034, WATER)
    m.only("b", splash)
    m.pose("b", body=dict(r=(-28, 0, 0)), tail1=(0, 28, 0), armL=(0, 40, 30), armR=(0, -40, -30))
    return Build(m, c, (0, 0.42, 0.02)).face((0.06, 0.06, 0.048, 1.15, 46), (0.02, -0.05, 0.044, 38), (-0.06, 0.07), ("smile", "happy"), bone="torso")


@toy
def pufferfish() -> Model:
    m, c = _swimmer("pufferfish", 34)
    gold, pale, dark = clay("#ffc93a"), clay("#fff2cc"), clay("#e39a22")
    c.ball("torso", (0, 0.4, 0.02), (0.29, 0.26, 0.28), gold)
    t1 = m.bone("tail1", (0, 0.42, -0.24), "body")
    c.limb(t1, (0, 0.42, -0.22), (0, 0.44, -0.34), 0.08, 0.05, gold, k=0.06)
    c.slab(t1, (0, 0.44, -0.38), blob([(0.04, 0), (-0.05, 0.11), (-0.13, 0.08), (-0.1, 0), (-0.13, -0.08), (-0.05, -0.11)], 26), 0.024, dark, (0, -90, 0), k=0.02)
    for s, t in LR:
        fin = m.bone(f"arm{t}", (s * 0.26, 0.38, 0.0), "body")
        c.ball(fin, (s * 0.34, 0.38, -0.03), (0.1, 0.07, 0.026), dark, (0, s * 34, 0), k=0.02)
    c.patch(lambda p: p[:, 1] - 0.31, pale, on="torso")
    for i in range(9):
        a = i * 2.4
        c.spot((math.sin(a) * 0.2, 0.6 - 0.03 * (i % 3), math.cos(a) * 0.17), 0.03, dark, on="torso")
    spikes = m.bone("spikes", (0, 0.4, 0.02), "torso")
    for i in range(46):
        y = 1 - (i + 0.5) * 2 / 46
        a = i * 2.39996
        q = math.sqrt(1 - y * y)
        d = vec((math.cos(a) * q, y, math.sin(a) * q))
        if d[2] > 0.72 and abs(d[1]) < 0.55:
            continue
        p = vec((0, 0.4, 0.02)) + d * vec((0.28, 0.25, 0.27))
        m.solid(spikes, pale if y < -0.3 else dark, cylinder(0.026, 0.045, 0.006, 8, top=0.003).moved(p + d * 0.035, facing(d) @ turn((90, 0, 0))))
    m.pose("a", spikes=dict(s=0.86))
    m.pose("b", torso=dict(s=(1.32, 1.36, 1.24)), spikes=dict(s=1.02), armL=(0, 0, 30), armR=(0, 0, -30), tail1=dict(t=(0, 0, -0.06)))
    return Build(m, c, (0, 0.4, 0.02)).face((0.12, 0.06, 0.047, 1.1, 12), (0.18, -0.03, 0.045, 24), (-0.05, 0.065), ("smile", "ooh"), bone="torso")


@toy
def turtle() -> Model:
    m, c = _swimmer("turtle", 48)
    skin, shell, rim = clay("#86cf62"), clay("#2f8f58"), clay("#e3c879")
    c.ball("head", (0, 0.52, 0.42), (0.155, 0.15, 0.15), skin)
    c.limb("head", (0, 0.4, 0.2), (0, 0.5, 0.38), 0.085, 0.08, skin, k=0.05)
    c.ball("torso", (0, 0.35, -0.02), (0.27, 0.1, 0.32), rim)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * 0.2, 0.34, 0.2), "body")
        c.ball(a, (s * 0.37, 0.29, 0.2), (0.2, 0.034, 0.082), skin, (0, s * 26, s * -14), k=0.03)
        g = m.bone(f"leg{t}", (s * 0.18, 0.33, -0.24), "body")
        c.ball(g, (s * 0.27, 0.3, -0.32), (0.12, 0.03, 0.065), skin, (0, s * 44, s * -10), k=0.03)
    dome = m.clay(k=0.012, detail=84, tris=3000)
    dome.ball("torso", (0, 0.37, -0.02), (0.285, 0.22, 0.335), shell)
    dome.cut(lambda p: p[:, 1] - 0.36, 0.01)
    for i in range(11):  # Plates of a lighter green.
        if i == 0:
            at = (0, 0.59, -0.02)
        elif i < 5:
            at = (0, 0, 0)
            a = (i - 1) * math.pi / 2
            at = (math.sin(a) * 0.135, 0.545, -0.02 + math.cos(a) * 0.17)
        else:
            a = (i - 5) * math.pi / 3 + math.pi / 6
            at = (math.sin(a) * 0.235, 0.45, -0.02 + math.cos(a) * 0.28)
        dome.ball("torso", vec(at) - vec((at[0] * 0.18, 0.02, at[2] * 0.18)), (0.075, 0.05, 0.085), clay("#4fb56e"), k=0.008)
    m.pose("b", head=(-10, 0, 8), armL=(0, 0, 46), armR=(0, 0, -46), legL=(0, 0, 24), legR=(0, 0, -24), body=(-8, 0, 0))
    return Build(m, c, (0, 0.52, 0.42)).face((0.075, 0.03, 0.033, 1.2, 14), (0.115, -0.04, 0.032, 28), (-0.052, 0.055), ("smile", "happy"))


@toy
def seahorse() -> Model:
    m, c = _swimmer("seahorse", 52)
    teal, coral, pale = clay("#3cbfae"), clay("#ff9a5c"), clay("#a9ecd8")
    c.tube(["head", "torso", "torso"], [(0, 0.76, 0.02), (0, 0.62, -0.03), (0, 0.45, 0.02), (0, 0.3, 0.0)], [0.1, 0.095, 0.14, 0.085], teal, 12)
    c.ball("head", (0, 0.8, 0.05), (0.13, 0.125, 0.135), teal, k=0.05)
    c.limb("head", (0, 0.775, 0.15), (0, 0.765, 0.27), 0.05, 0.042, teal, k=0.04)
    c.ball("head", (0, 0.765, 0.285), (0.05, 0.05, 0.028), teal, k=0.02)
    t1, t2 = m.bone("tail1", (0, 0.28, 0), "body"), m.bone("tail2", (0, 0.1, 0.03), "body")
    m.bones["tail2"].parent = "tail1"
    c.tube([t1, t2], [(0, 0.3, 0.0), (0, 0.17, -0.02), (0, 0.07, 0.04), (0, 0.06, 0.13), (0, 0.13, 0.15), (0, 0.14, 0.09)], [0.085, 0.06, 0.045, 0.036, 0.028, 0.02], teal, 20, k=0.04)
    for i in range(6):
        c.limb("head" if i < 3 else "torso", (0, 0.92 - i * 0.075, -0.03 - i * 0.012 + (0.05 if i == 0 else 0)), (0, 0.965 - i * 0.078, -0.09 - i * 0.012), 0.032, 0.012, coral, k=0.012)
    for s, t in LR:
        fin = m.bone(f"arm{t}", (s * 0.11, 0.48, -0.02), "body")
        c.ball(fin, (s * 0.155, 0.48, -0.08), (0.022, 0.08, 0.075), coral, (0, s * -30, 0), k=0.012)
    for i in range(7):
        y = 0.6 - i * 0.052
        c.patch(lambda p, y=y: np.maximum(np.abs(p[:, 1] - y) - 0.011, 0.02 - p[:, 2]), pale, on="torso")
    m.pose("b", head=(-10, 0, 0), tail1=(-16, 0, 0), tail2=(-62, 0, 0), armL=(0, 30, 0), armR=(0, -30, 0))
    return Build(m, c, (0, 0.8, 0.05)).face((0.0, 0.025, 0.036, 1.2, 62), (-0.0, -0.05, 0.034, 50), None, ("blank", "glad"))


@toy
def crab() -> Model:
    m = Model("crab", yaw=0)
    body = m.bone("body", (0, 0.35, 0))
    torso = m.bone("torso", (0, 0.35, 0), body)
    m.bone("head", (0, 0.4, 0.05), body)
    c = m.clay(k=0.045)
    red, dark = clay("#ec4a3c"), clay("#c8352c")
    c.ball(torso, (0, 0.38, 0), (0.33, 0.23, 0.22), red)
    for s, t in LR:
        stalk = m.bone(f"ear{t}", (s * 0.1, 0.56, 0.05), body)
        c.limb(stalk, (s * 0.1, 0.55, 0.05), (s * 0.12, 0.74, 0.07), 0.034, 0.03, red, k=0.03)
        c.ball(stalk, (s * 0.12, 0.77, 0.075), 0.072, red, k=0.012)
        m.solid(stalk, TEETH, sphere((0.052, 0.056, 0.03), 16).moved((s * 0.12, 0.775, 0.125)))
        m.solid(stalk, INK, sphere((0.034, 0.04, 0.02), 14).moved((s * 0.115, 0.775, 0.146)))
        m.solid(stalk, SHINE, sphere(0.011, 8).moved((s * 0.115 - 0.01, 0.79, 0.163)))
        arm = m.bone(f"arm{t}", (s * 0.28, 0.36, 0.08), body)
        claw = m.bone(f"claw{t}", (s * 0.48, 0.34, 0.16), arm)
        c.tube([arm], [(s * 0.28, 0.36, 0.08), (s * 0.42, 0.27, 0.13), (s * 0.48, 0.34, 0.16)], [0.05, 0.048], red, 8, k=0.03)
        c.ball(claw, (s * 0.49, 0.42, 0.17), (0.105, 0.12, 0.07), red, k=0.02)
        c.limb(claw, (s * 0.545, 0.47, 0.17), (s * 0.53, 0.63, 0.18), 0.055, 0.016, red, k=0.02)
        c.limb(claw, (s * 0.44, 0.48, 0.17), (s * 0.45, 0.6, 0.18), 0.045, 0.014, red, k=0.02)
        for i in range(3):
            g = m.bone(f"leg{'FMB'[i]}{t}", (s * 0.24, 0.26, 0.08 - i * 0.09), body)
            c.tube([g], [(s * 0.23, 0.27, 0.08 - i * 0.09), (s * (0.36 + i * 0.02), 0.22, 0.1 - i * 0.11), (s * (0.38 + i * 0.03), 0.03, 0.12 - i * 0.13)], [0.04, 0.036, 0.016], dark, 8, k=0.02)
    c.patch(lambda p: p[:, 1] - 0.24, clay("#ffb49a"), on=torso)
    m.pose("b", armL=(0, 0, 24), armR=(0, 0, -24), clawL=(0, 0, -8), clawR=(0, 0, 8), body=dict(t=(0, 0.03, 0)))
    f = Face(m, c, "torso", (0, 0.38, 0)).cheeks(0.19, 0.0, 0.045, 10).mouth(0.0, 0.085)
    f.eye_spec, f.made["eye"] = (0, 0, 0.01, 1, 0), []
    f.look("smile", "happy")
    m.traits["blinks"] = []
    return m


@toy
def octopus() -> Model:
    m = Model("octopus", yaw=0)
    body = m.bone("body", (0, 0.4, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.bone("head", (0, 0.42, 0), body)
    c = m.clay(k=0.06, detail=104, tris=6200)
    purple, light = clay("#9a5fd6"), clay("#d9b2f2")
    c.ball("head", (0, 0.68, 0), (0.29, 0.29, 0.26), purple)
    c.ball("head", (0, 0.44, 0.01), (0.2, 0.15, 0.19), purple, k=0.1)
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        x, z = math.sin(a), math.cos(a)
        name = m.bone(f"leg{i}", (x * 0.13, 0.33, z * 0.12), body)
        tip = m.bone(f"tip{i}", (x * 0.33, 0.12, z * 0.27), name)
        lift = 0.2 if abs(x) > 0.8 else 0.1
        c.tube([name, tip], [(x * 0.12, 0.36, z * 0.11), (x * 0.27, 0.2, z * 0.22), (x * 0.36, 0.055, z * 0.32), (x * 0.5, 0.07, z * 0.4), (x * 0.54, lift, z * 0.42)], [0.085, 0.07, 0.058, 0.042, 0.024], purple, 16, k=0.035)
        for q in range(3):
            c.spot((x * (0.3 + q * 0.07), 0.05 + q * 0.004, z * (0.27 + q * 0.055) + 0.045), 0.028, light, on=(name, tip))
        if x > 0.3:
            m.pose("b", **{name: (0, 0, 26 + 10 * z), tip: (0, 0, 24)})
        elif x < -0.3:
            m.pose("b", **{name: (0, 0, -26 - 10 * z), tip: (0, 0, -24)})
    for x, y, r in ((0.14, 0.88, 0.04), (0.2, 0.8, 0.026), (-0.17, 0.87, 0.032)):
        c.spot((x, y, 0.13), r, light, on="head")
    m.pose("b", head=(-6, 0, 6))
    return Build(m, c, (0, 0.62, 0)).face((0.11, 0.03, 0.046, 1.25, 8), (0.19, -0.045, 0.048, 18), (-0.075, 0.075), ("smile", "happy"))


@toy
def jellyfish() -> Model:
    m = Model("jellyfish", yaw=0)
    body = m.bone("body", (0, 0.6, 0))
    m.bone("torso", (0, 0.6, 0), body)
    m.bone("head", (0, 0.6, 0), body)
    m.traits["swims"] = 1
    pink, light = Mat("#ff8fb8", rough=0.25, glow=0.45, fuzz=0.6), Mat("#ffd3e4", rough=0.3, glow=0.6, fuzz=0.4)
    c = m.clay(k=0.03, detail=88)
    c.ball("torso", (0, 0.66, 0), (0.3, 0.29, 0.27), pink)
    c.cut(lambda p: p[:, 1] - 0.6, 0.05)
    for i in range(10):  # A frilly hem.
        a = i * 2 * math.pi / 10
        c.ball("torso", (math.sin(a) * 0.25, 0.6, math.cos(a) * 0.225), (0.082, 0.05, 0.075), light, (0, math.degrees(a), 0), k=0.03)
    for i in range(7):
        a = (i + 0.5) * 2 * math.pi / 7
        x, z = math.sin(a) * 0.15, math.cos(a) * 0.13
        up, low = m.bone(f"leg{i}", (x, 0.58, z), body), None
        low = m.bone(f"tip{i}", (x * 1.2, 0.3, z * 1.2), up)
        t = m.clay(k=0.01, detail=60, tris=420, joint=0.03)
        w = 0.05 * (1 if i % 2 else -1)
        t.tube([up, low], [(x, 0.6, z), (x * 1.2 + w, 0.44, z * 1.2), (x * 1.25 - w, 0.28, z * 1.25), (x * 1.3 + w * 0.7, 0.13, z * 1.3), (x * 1.3, 0.03 + 0.03 * (i % 3), z * 1.3)], [0.034, 0.03, 0.024, 0.012], light if i % 2 else pink, 16)
        m.pose("b", **{up: (z * 130, 0, x * 190), low: (0, 0, x * 260)})
    for x, y in ((0.11, 0.86), (-0.14, 0.84), (0.02, 0.9)):
        c.spot((x, y, 0.13), 0.028, light, on="torso")
    m.pose("b", body=dict(t=(0, 0.05, 0)), torso=dict(s=(1.12, 0.94, 1.12)))
    return Build(m, c, (0, 0.72, 0)).face((0.1, 0.03, 0.04, 1.25, 8), (0.175, -0.035, 0.045, 20), (-0.05, 0.065), ("smile", "happy"), bone="torso")


@toy
def starfish() -> Model:
    m = Model("starfish", yaw=0)
    body = m.bone("body", (0, 0.48, 0))
    m.bone("torso", (0, 0.48, 0), body)
    m.bone("head", (0, 0.48, 0), body)
    c = m.clay(k=0.09, detail=92)
    gold, pale = clay("#ffc23c"), clay("#ffe39a")
    c.ball("torso", (0, 0.47, 0), (0.2, 0.2, 0.13), gold)
    for i, name in enumerate(("top", "armL", "legL", "legR", "armR")):
        a = i * 2 * math.pi / 5
        x, y = math.sin(a), math.cos(a)
        b = m.bone(name, (x * 0.16, 0.47 + y * 0.16, 0), body)
        c.limb(b, (x * 0.12, 0.47 + y * 0.12, 0), (x * 0.4, 0.47 + y * 0.42, -0.01), 0.13, 0.055, gold)
        for q in (0.24, 0.33, 0.41):
            c.ball(b, (x * q, 0.47 + y * q, 0.095 - (q - 0.2) * 0.2), 0.02, pale, k=0.006)
    m.pose("b", armL=(0, 0, 24), armR=(0, 0, -24), legL=(0, 0, 12), legR=(0, 0, -12), body=dict(t=(0, 0.04, 0)))
    return Build(m, c, (0, 0.47, 0)).face((0.075, 0.035, 0.036, 1.25), (0.135, -0.025, 0.036, 6), (-0.045, 0.06), ("smile", "wink"), bone="torso")


@toy
def clam() -> Model:
    m = Model("clam", yaw=14)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.2, 0), body)
    lilac, deep, blush = clay("#b98ae0"), clay("#a274d0"), clay("#ffb3c9")

    def shell(bone: str, up: int) -> Clay:
        c = m.clay(k=0.014, detail=96, tris=3400)
        c.ball(bone, (0, 0.22, 0.02), (0.36, 0.24, 0.3), lilac)
        for i in range(9):  # Ribs fan out from the hinge.
            a = math.radians((i - 4) * 19)
            tip = (math.sin(a) * 0.38, 0.22 + up * 0.035, -0.2 + math.cos(a) * 0.52)
            middle = (math.sin(a) * 0.24, 0.22 + up * 0.215, -0.12 + math.cos(a) * 0.26)
            c.tube(bone, [(0, 0.22 + up * 0.07, -0.26), middle, tip], [0.035, 0.066, 0.05], deep if i % 2 else lilac, 12, k=0.02)
        c.cut(lambda p: up * (p[:, 1] - 0.22), 0.006)
        c.cut(lambda p: d_ball(p, (0, 0.22, 0.04), (0.31, 0.185, 0.25)), 0.02)
        c.patch(lambda p: d_ball(p, (0, 0.22, 0.04), (0.33, 0.205, 0.27)), blush)
        return c

    lid = m.bone("lid", (0, 0.22, -0.25), body)
    shell("torso", -1)
    top = shell(lid, 1)
    m.solid("torso", Mat("#fff6fb", rough=0.12, glow=0.25, fuzz=0.2), sphere(0.105, 22).moved((0, 0.24, 0.05)))
    m.pose("a", lid=(-3, 0, 0))
    m.pose("b", lid=(-58, 0, 0))
    f = Face(m, top, lid, (0, 0.33, 0.05)).eyes(0.095, 0.0, 0.036, 1.25, 4).cheeks(0.165, -0.035, 0.036, 10).mouth(-0.045, 0.05)
    f.look("smile", "smile")
    return m


@toy
def chest() -> Model:
    m = Model("chest", yaw=24)
    body = m.bone("body", (0, 0.2, 0))
    lid = m.bone("lid", (0, 0.42, -0.24), body)
    wood, dark = clay("#a9683a"), clay("#8a4f2a")
    c = m.clay(k=0.004, detail=84, tris=2400)
    c.box(body, (0, 0.215, 0), (0.42, 0.205, 0.27), 0.03, wood)
    c.cut(lambda p: d_box(p, (0, 0.4, 0), (0.37, 0.16, 0.22), 0.02), 0.004)
    for y in (0.15, 0.28):
        c.patch(lambda p, y=y: np.abs(p[:, 1] - y) - 0.006, dark)
    t = m.clay(k=0.004, detail=84, tris=2400)
    t.limb(lid, (-0.42, 0.43, 0), (0.42, 0.43, 0), 0.268, 0.268, wood)
    t.cut(lambda p: p[:, 1] - 0.425, 0.006)
    t.cut(lambda p: 0.42 - np.abs(p[:, 0]), 0.012)
    t.cut(lambda p: d_limb(p, (-0.36, 0.42, 0), (0.36, 0.42, 0), 0.2, 0.2), 0.01)
    for y in (0.52, 0.61):
        t.patch(lambda p, y=y: np.abs(p[:, 1] - y) - 0.006, dark)
    for x in (-0.31, 0.31):
        m.solid(body, GOLD, block((0.04, 0.21, 0.285), 0.012).moved((x, 0.215, 0)))
        band = [(0.29 * math.sin(a), 0.43 + 0.29 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 13)]
        m.solid(lid, GOLD, rod([(x, y, z) for z, y in band], 0.034, 8, 20))
    m.solid(body, GOLD, block((0.43, 0.028, 0.28), 0.01).moved((0, 0.03, 0)))
    m.solid(lid, GOLD, block((0.425, 0.022, 0.026), 0.008).moved((0, 0.445, 0.262)))
    m.solid(lid, GOLD, block((0.06, 0.075, 0.025), 0.02).moved((0, 0.4, 0.29)))
    m.solid(lid, INK, cylinder(0.018, 0.01, 0.003, 12, "z").moved((0, 0.405, 0.312)))
    loot = m.bone("loot", (0, 0.32, 0), body)
    pile = m.clay(k=0.01, detail=64, tris=900)
    pile.ball(loot, (0, 0.33, 0), (0.35, 0.13, 0.2), GOLD)
    for i in range(24):
        a, r = i * 2.4, 0.055 * math.sqrt(i + 0.5)
        at = (math.sin(a) * r * 1.25, 0.47 - r * r * 1.5, math.cos(a) * r * 0.75)
        m.solid(loot, GOLD, cylinder(0.05, 0.009, 0.004, 14).moved(at, ((i * 37) % 50 - 25, 0, (i * 53) % 50 - 25)))
    for (x, y, z), hexed in (((0.14, 0.47, 0.1), "#e8304a"), ((-0.12, 0.48, 0.11), "#2f9be8"), ((0.02, 0.51, -0.02), "#38c172"), ((-0.24, 0.42, 0.02), "#b45be0")):
        m.solid(loot, Mat(hexed, rough=0.06, glow=0.2, fuzz=0), sphere((0.042, 0.036, 0.042), 6).moved((x, y, z), (20, 30, 10)))
    m.pose("a", loot=dict(t=(0, -0.09, 0)))
    m.pose("b", lid=(-74, 0, 0), body=dict(t=(0, 0.02, 0)))
    m.traits["glints"] = 1
    m.bright = {"loot"}
    return m
