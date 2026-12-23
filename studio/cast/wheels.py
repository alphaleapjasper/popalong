"""Things that go. Vehicles face +z, and drive that way."""
from kinds import *  # noqa: F403
from workshop import toy

WHITE = shiny("#fbf6ea")
TRIM = shiny("#4a4654")
LAMP = Mat("#ffe9a0", rough=0.15, glow=0.5, fuzz=0)


def _car(name: str, yaw: float = 52) -> tuple[Model, str]:
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.2, 0), body)
    m.bone("head", (0, 0.3, 0.3), body)
    m.traits["drives"] = 1
    return m, body


def _shell(m: Model, k: float = 0.02, detail: int = 110, tris: int = 5200) -> Clay:
    return m.clay(k=k, detail=detail, tris=tris, joint=0.004)


def _pane(m: Model, bone: str, at: Vec, half: Vec, rot: Vec | None = None, mat: Mat = GLASS) -> None:
    m.solid(bone, mat, block(half, min(half) * 0.95, 2).moved(at, rot))


def _smile(m: Model, c: Clay, at: Vec, x: float, y: float, r: float, mouth: float, w: float, look: tuple[str, str] = ("smile", "happy"), cheek: float | None = None, white: float = 1.5) -> Model:
    f = Face(m, c, "body", at).eyes(x, y, r, 1.2, 0, white=white)
    f.cheeks(cheek or x * 1.5, mouth + w * 0.35, r * 0.95).mouth(mouth, w)
    f.look(*look)
    return m


def _lamps(m: Model, x: float, y: float, z: float, r: float) -> None:
    for s in (-1, 1):
        m.solid("body", WHITE, cylinder(r * 1.25, 0.014, 0.006, 18, "z").moved((s * x, y, z)))
        m.solid("body", LAMP, sphere((r, r, r * 0.45), 16).moved((s * x, y, z + 0.012)))


@toy
def bus() -> Model:
    m, body = _car("bus", 46)
    red, dark, cream = shiny("#e23a30"), shiny("#b82a24"), shiny("#fff3d6")
    c = _shell(m, 0.01)
    c.box("torso", (0, 0.5, 0), (0.24, 0.4, 0.5), 0.07, red)
    c.patch(lambda p: np.abs(p[:, 1] - 0.545) - 0.026, cream)
    c.patch(lambda p: p[:, 1] - 0.155, dark)
    for s in (-1, 1):
        for z in (0.28, -0.28):
            c.cut(lambda p, s=s, z=z: d_disc(p, (s * 0.24, 0.12, z), 0.125, 0.09, 0.02, (0, 0, 90)), 0.01)
            wheel(m, f"wheel{'F' if z > 0 else 'B'}{'L' if s > 0 else 'R'}", (s * 0.2, 0.105, z), 0.105, 0.05)
        for y in (0.7, 0.385):
            for z in (-0.35, -0.12, 0.11, 0.34):
                if y < 0.5 and s > 0 and z == 0.34:
                    continue
                _pane(m, "torso", (s * 0.238, y, z), (0.012, 0.085, 0.092))
    _pane(m, "torso", (0, 0.72, 0.495), (0.185, 0.085, 0.012))
    m.solid("torso", cream, block((0.12, 0.034, 0.012), 0.01).moved((0, 0.852, 0.482)))
    # Passengers look out of the windows.
    for s in (-1, 1):
        for i, (z, y, hexed, ears) in enumerate(((-0.35, 0.7, "#a5714a", "round"), (-0.12, 0.7, "#fbf6ee", "long"), (0.11, 0.7, "#f0a04c", "pointed"), (-0.35, 0.385, "#6fa4e6", "round"), (-0.12, 0.385, "#ffd447", "none"))):
            coat = fur(hexed)
            m.solid("torso", coat, sphere((0.022, 0.052, 0.055), 14).moved((s * 0.242, y - 0.024, z)))
            for e in (-1, 1):
                if ears != "none":
                    m.solid("torso", coat, sphere({"round": (0.014, 0.022, 0.022), "long": (0.014, 0.042, 0.015), "pointed": (0.014, 0.028, 0.02)}[ears], 10).moved((s * 0.242, y + (0.038 if ears == "long" else 0.022), z + e * 0.034)))
                m.solid("torso", INK, sphere((0.005, 0.0095, 0.0075), 7).moved((s * 0.2635, y - 0.018, z + e * 0.02)))
            m.solid("torso", INK if ears != "none" else gloss("#ff9a2e"), sphere((0.006, 0.006, 0.0085), 7).moved((s * 0.265, y - 0.035, z)))
    _lamps(m, 0.165, 0.215, 0.498, 0.034)
    m.solid("torso", WHITE, block((0.225, 0.026, 0.03), 0.02).moved((0, 0.115, 0.495)))
    m.pose("b", body=dict(r=(-3, 0, 0), t=(0, 0.02, 0)))
    return _smile(m, c, (0, 0.37, 0.3), 0.085, 0.06, 0.036, -0.075, 0.06)


@toy
def train() -> Model:
    m, body = _car("train", 60)
    green, red, black, gold = shiny("#3f9a4a"), shiny("#e23a30"), shiny("#3a3640"), GOLD
    c = _shell(m, 0.015)
    c.limb("torso", (0, 0.42, 0.62), (0, 0.42, 0.1), 0.2, 0.2, green)
    c.disc("torso", (0, 0.42, 0.66), 0.205, 0.04, 0.03, black, rot=(90, 0, 0), k=0.004)
    c.box("torso", (0, 0.2, 0.32), (0.19, 0.05, 0.44), 0.02, red, k=0.004)
    c.box("torso", (0, 0.5, -0.1), (0.22, 0.3, 0.17), 0.04, green, k=0.004)
    c.box("torso", (0, 0.815, -0.1), (0.26, 0.03, 0.21), 0.028, red, k=0.004)
    for z in (0.5, 0.28):
        m.solid("torso", gold, ring(0.203, 0.013, 28, 8, "z").moved((0, 0.42, z)))
    m.solid("torso", black, lathe([(0.055, 0), (0.05, 0.14), (0.09, 0.22), (0.095, 0.25), (0.06, 0.25), (0.04, 0.2)], 20).moved((0, 0.59, 0.52)))
    m.solid("torso", gold, sphere((0.07, 0.075, 0.07), 16).moved((0, 0.63, 0.24)))
    for s in (-1, 1):
        _pane(m, "torso", (s * 0.22, 0.6, -0.1), (0.01, 0.09, 0.1))
        for z, r in ((0.55, 0.095), (0.3, 0.095), (-0.08, 0.13)):
            wheel(m, f"wheel{int(z * 100)}{'L' if s > 0 else 'R'}", (s * 0.2, r + 0.005, z), r, 0.028, hub=red, tyre=black)
        m.solid(body, STEEL, block((0.01, 0.016, 0.31), 0.006).moved((s * 0.238, 0.11, 0.24)))
    # A yellow carriage behind.
    car = _shell(m, 0.004, 84, 2600)
    yellow = shiny("#ffc93a")
    car.box("torso", (0, 0.44, -0.68), (0.21, 0.24, 0.32), 0.04, yellow)
    car.box("torso", (0, 0.695, -0.68), (0.235, 0.03, 0.35), 0.028, red)
    car.box("torso", (0, 0.2, -0.68), (0.19, 0.04, 0.33), 0.02, red)
    m.solid("torso", TRIM, block((0.03, 0.02, 0.08), 0.01).moved((0, 0.2, -0.33)))
    for s in (-1, 1):
        for z in (-0.84, -0.68, -0.52):
            _pane(m, "torso", (s * 0.21, 0.48, z), (0.01, 0.075, 0.058))
        for z in (-0.88, -0.5):
            wheel(m, f"wheel{int(-z * 100)}c{'L' if s > 0 else 'R'}", (s * 0.19, 0.095, z), 0.09, 0.028, hub=red, tyre=black)
    steam = m.bone("smoke", (0, 0.88, 0.5), body)
    puff = m.clay(k=0.03, detail=64, tris=1300, joint=0.01)
    for x, y, z, r in ((0, 0.93, 0.5, 0.07), (0.01, 1.03, 0.4, 0.09), (-0.02, 1.1, 0.24, 0.11), (0.03, 1.13, 0.06, 0.09)):
        puff.ball(steam, (x, y, z), r, Mat("#fffaf0", rough=0.95, fuzz=1))
    m.pose("a", smoke=dict(s=0.8))
    m.pose("b", smoke=dict(s=1.15), body=dict(t=(0, 0.015, 0)))
    face = m.clay(k=0.004, detail=40, tris=900, joint=0.01)
    face.disc("torso", (0, 0.42, 0.7), 0.168, 0.024, 0.02, clay("#d9ead0"), rot=(90, 0, 0))
    return _smile(m, face, (0, 0.42, 0.7), 0.06, 0.035, 0.026, -0.05, 0.055, cheek=0.115, white=0)


@toy
def sailboat() -> Model:
    m = Model("sailboat", yaw=66)
    body = m.bone("body", (0, 0.1, 0))
    torso = m.bone("torso", (0, 0.1, 0), body)
    m.traits["bobs"] = 1
    wood, dark = clay("#a9683a"), clay("#7f4a2a")
    c = m.clay(k=0.01, detail=96, tris=3200, joint=0.004)
    c.ball(torso, (0, 0.27, 0), (0.19, 0.22, 0.42), wood)
    c.cut(lambda p: 0.27 + 0.22 * (p[:, 2] / 0.42) ** 2 * 0.5 - p[:, 1], 0.004)
    c.cut(lambda p: d_ball(p, (0, 0.29, 0), (0.155, 0.17, 0.37)), 0.006)
    for y in (0.15, 0.21):
        c.patch(lambda p, y=y: np.abs(p[:, 1] - y - 0.09 * (p[:, 2] / 0.42) ** 2) - 0.006, dark)
    m.solid(torso, dark, rod([(0, 0.12, 0.02), (0, 1.0, 0.02)], 0.018, 10, 2))
    sail = m.clay(k=0.004, detail=96, tris=2600, joint=0.05)
    cloth = m.bone("arm1", (0, 0.4, 0), torso)
    shape = blob([(0.0, 0.36), (0.02, 0.96), (0.18, 0.72), (0.4, 0.38)], 34)
    for sgn, size in ((-1, 1.0), (1, 0.72)):
        o = shape * vec((sgn * size, 1)) - vec((-sgn * 0.02, 0))
        sail.slab(cloth, (0, 0, 0.02), o, 0.014, clay("#fff3dc"), (0, -90, 0), puff=0.06)
    for i in range(4):
        sail.patch(lambda p, i=i: np.abs(p[:, 1] - 0.45 - i * 0.14) - 0.035, clay("#ff8a3a"))
    m.solid(torso, shiny("#ff7a2e"), block((0.006, 0.035, 0.07), 0.005).moved((0, 0.97, -0.06)))
    # A duck is the captain.
    duck, bill, navy = fur("#fffaf0"), gloss("#ff9c33"), clay("#2f4f86")
    d = m.clay(k=0.03, detail=56, tris=1700, joint=0.02)
    captain = m.bone("head", (0, 0.44, 0.2), body)
    d.ball(torso, (0, 0.3, 0.2), (0.095, 0.11, 0.1), duck)
    d.ball(captain, (0, 0.47, 0.21), (0.082, 0.08, 0.08), duck)
    d.ball(captain, (0, 0.45, 0.295), (0.036, 0.015, 0.045), bill, k=0.004)
    d.disc(captain, (0, 0.545, 0.2), 0.07, 0.022, 0.014, duck, k=0.004)
    d.patch(lambda p: np.abs(p[:, 1] - 0.528) - 0.008, navy, on=captain)
    for s, t in LR:
        w = m.bone(f"arm{t}", (s * 0.085, 0.35, 0.19), torso)
        d.ball(w, (s * 0.1, 0.3, 0.18), (0.024, 0.075, 0.055), duck, (14, 0, s * 12), k=0.01)
        p, n = d.hit((s * 0.04, 0.49, 1), (0, 0, -1))
        m.solid(captain, INK, sphere((0.011, 0.014, 0.007), 9).moved(p, facing(n)))
    sea = m.clay(k=0.02, detail=80, tris=1500, joint=0.01)
    for i in range(12):
        a = i * 2 * math.pi / 12
        sea.ball("root", (math.sin(a) * 0.23, 0.05, math.cos(a) * 0.44), (0.12, 0.045, 0.13), WATER if i % 2 else Mat("#dff5ff", rough=0.3, glow=0.1))
    splash = m.bone("splash", (0, 0.1, 0))
    drops(m, splash, [(0.24, 0.24, 0.36), (-0.2, 0.28, 0.4), (0.3, 0.16, 0.1), (-0.3, 0.18, 0.12), (0.1, 0.3, 0.5)], 0.024, WATER)
    m.only("b", splash)
    m.pose("a", body=(0, 0, 0))
    m.pose("b", body=(-12, 0, 5), armL=(0, 0, 100), head=(-10, 0, 0))
    return m


def _truck(name: str, paint: Mat, dark: Mat, yaw: float = 45) -> tuple[Model, Clay]:
    """A chunky cab with a face on the bonnet, ready for something to go behind it."""
    m, body = _car(name, yaw)
    c = _shell(m, 0.012, 104, 4200)
    c.box("torso", (0, 0.44, 0.34), (0.23, 0.27, 0.17), 0.06, paint)
    c.box("torso", (0, 0.27, 0.42), (0.235, 0.13, 0.15), 0.05, paint, k=0.02)
    c.box("torso", (0, 0.165, -0.14), (0.17, 0.045, 0.5), 0.02, TRIM, k=0.004)
    _pane(m, "torso", (0, 0.56, 0.5), (0.17, 0.085, 0.014), (-6, 0, 0))
    for s in (-1, 1):
        _pane(m, "torso", (s * 0.228, 0.55, 0.36), (0.012, 0.08, 0.09))
    m.solid("torso", dark, block((0.225, 0.028, 0.03), 0.02).moved((0, 0.145, 0.565)))
    return m, c


def _wheels(m: Model, zs: Sequence[float], r: float, x: float, wide: float, hub: Mat | None = None) -> None:
    for i, z in enumerate(zs):
        for s, t in LR:
            wheel(m, f"wheel{i}{t}", (s * x, r, z), r, wide, hub=hub)


@toy
def dumptruck() -> Model:
    orange, dark = shiny("#ff932e"), shiny("#d9701e")
    m, c = _truck("dumptruck", orange, TRIM)
    _wheels(m, (0.36, -0.2, -0.48), 0.125, 0.2, 0.06, hub=shiny("#ffcf6a"))
    bed = m.bone("bed", (0, 0.24, -0.62), "body")
    t = _shell(m, 0.004, 84, 2600)
    t.box(bed, (0, 0.46, -0.27), (0.27, 0.19, 0.37), 0.03, orange)
    t.cut(lambda p: d_box(p, (0, 0.56, -0.27), (0.225, 0.22, 0.325), 0.02), 0.006)
    for s in (-1, 1):
        for z in (-0.5, -0.27, -0.04):
            m.solid(bed, dark, block((0.014, 0.17, 0.02), 0.01).moved((s * 0.272, 0.45, z)))
    load = m.bone("load", (0, 0.5, -0.27), bed)
    for i in range(17):
        r, a = 0.05 * math.sqrt(i + 0.3), i * 2.4
        hexed = ("#8f8a94", "#c98f5a", "#7d8aa0", "#a9a4ac")[i % 4]
        m.solid(load, clay(hexed), sphere(0.075 + 0.015 * (i % 3), 5).moved((math.sin(a) * r * 0.9, 0.68 - r * r * 1.6, -0.27 + math.cos(a) * r * 1.35), (i * 40, i * 70, 0)))
    fall = m.bone("fall", (0, 0.3, -0.7))
    for i, (x, y, z) in enumerate(((0.1, 0.42, -0.78), (-0.12, 0.3, -0.84), (0.02, 0.14, -0.88), (0.16, 0.07, -0.8), (-0.18, 0.07, -0.76))):
        m.solid(fall, clay(("#8f8a94", "#c98f5a", "#7d8aa0")[i % 3]), sphere(0.06, 5).moved((x, y, z), (i * 50, i * 80, 0)))
    m.only("b", fall)
    m.pose("b", bed=(-34, 0, 0), body=(-3, 0, 0))
    _lamps(m, 0.17, 0.225, 0.568, 0.03)
    return _smile(m, c, (0, 0.31, 0.4), 0.08, 0.055, 0.031, -0.045, 0.055)


@toy
def mixer() -> Model:
    teal, white = shiny("#3fc4b4"), shiny("#fbf6ea")
    m, c = _truck("mixer", teal, white)
    _wheels(m, (0.36, -0.2, -0.46), 0.115, 0.2, 0.055)
    drum = m.bone("spindrum", (0, 0.55, -0.22), "body")
    axis = vec((0, 0.34, -0.94))
    frame = facing(axis)
    # Striped like a stick of rock, so you can see it turn.
    c2 = m.clay(k=0.02, detail=84, tris=4200, joint=0.004)
    c2.limb(drum, vec((0, 0.55, -0.22)) - frame[:, 2] * 0.12, vec((0, 0.55, -0.22)) + frame[:, 2] * 0.02, 0.2, 0.235, teal)
    c2.limb(drum, vec((0, 0.55, -0.22)) + frame[:, 2] * 0.02, vec((0, 0.55, -0.22)) + frame[:, 2] * 0.3, 0.235, 0.11, teal, k=0.05)

    def swirl(p: np.ndarray) -> np.ndarray:
        q = (p - vec((0, 0.55, -0.22))) @ frame
        return (np.abs(((np.arctan2(q[:, 0], q[:, 1]) / (2 * np.pi) * 3 + q[:, 2] * 1.6) % 1) - 0.5) - 0.24) * 0.3

    c2.patch(swirl, white)
    m.traits["spindrum"] = [round(float(x), 3) for x in frame[:, 2]]
    m.solid("torso", TRIM, block((0.05, 0.12, 0.03), 0.01).moved((0, 0.28, -0.52)), block((0.05, 0.1, 0.03), 0.01).moved((0, 0.27, 0.06)))
    m.solid("torso", white, block((0.07, 0.014, 0.12), 0.01).moved((0, 0.52, -0.66), (30, 0, 0)))
    m.pose("b", body=dict(t=(0, 0.02, 0), r=(-2, 0, 0)))
    _lamps(m, 0.17, 0.225, 0.568, 0.03)
    return _smile(m, c, (0, 0.31, 0.4), 0.08, 0.055, 0.031, -0.045, 0.055)


@toy
def digger() -> Model:
    m = Model("digger", yaw=48)
    yellow, dark = shiny("#ffca2e"), shiny("#e0a51e")
    body = m.bone("body", (0, 0.2, 0))
    m.bone("head", (0, 0.4, 0), body)
    track = Mat("#45404c", rough=0.8, fuzz=0.1)
    for s in (-1, 1):
        t = m.clay(k=0.004, detail=72, tris=1700, joint=0.01)
        t.box("root", (s * 0.2, 0.115, 0), (0.065, 0.11, 0.33), 0.055, track)
        for i in range(9):
            for y in (0.01, 0.225):
                t.box("root", (s * 0.2, y, -0.28 + i * 0.07), (0.07, 0.012, 0.018), 0.008, track)
        for i, z in enumerate((-0.22, -0.075, 0.075, 0.22)):
            m.solid("root", STEEL, cylinder(0.052, 0.012, 0.006, 16, "x").moved((s * 0.265, 0.105, z)))
    c = _shell(m, 0.02, 96, 3600)
    c.box("body", (0, 0.31, -0.03), (0.22, 0.07, 0.3), 0.04, yellow)
    c.box("body", (0, 0.42, -0.2), (0.21, 0.12, 0.14), 0.05, yellow)
    c.box("body", (-0.04, 0.56, 0.08), (0.17, 0.21, 0.16), 0.05, yellow)
    _pane(m, "body", (-0.04, 0.66, 0.238), (0.125, 0.075, 0.012))
    for s in (-1, 1):
        _pane(m, "body", (-0.04 + s * 0.168, 0.65, 0.08), (0.012, 0.08, 0.1))
    m.solid("body", TRIM, cylinder(0.022, 0.07, 0.01, 12).moved((0.12, 0.6, -0.22)))
    boom = m.bone("arm1", (0.17, 0.38, 0.18), body)
    stick = m.bone("arm2", (0.17, 0.76, 0.52), boom)
    scoop = m.bone("arm3", (0.17, 0.32, 0.72), stick)
    m.solid(boom, yellow, *(block((0.04, 0.05, 0.27), 0.02).moved((0.17, y, z), (-r, 0, 0)) for y, z, r in ((0.58, 0.33, 50),)))
    m.solid(boom, dark, cylinder(0.05, 0.05, 0.01, 16, "x").moved((0.17, 0.38, 0.18)))
    m.solid(stick, yellow, block((0.036, 0.25, 0.042), 0.02).moved((0.17, 0.54, 0.62), (-24, 0, 0)))
    m.solid(stick, dark, cylinder(0.05, 0.05, 0.01, 16, "x").moved((0.17, 0.77, 0.52)))
    m.solid(boom, STEEL, rod([(0.17, 0.42, 0.33), (0.17, 0.72, 0.42)], 0.016, 8, 2))
    b = m.clay(k=0.006, detail=60, tris=1200, joint=0.01)
    b.ball(scoop, (0.17, 0.22, 0.72), (0.13, 0.13, 0.13), dark)
    b.cut(lambda p: d_ball(p, (0.17, 0.24, 0.69), (0.105, 0.115, 0.115)), 0.01)
    b.cut(lambda p: 0.27 - p[:, 1] + (p[:, 2] - 0.7) * 0.5, 0.006)
    for x in (0.08, 0.14, 0.2, 0.26):
        m.solid(scoop, STEEL, block((0.018, 0.03, 0.014), 0.008).moved((x, 0.285, 0.62)))
    earth = m.bone("earth", (0.17, 0.26, 0.7), scoop)
    m.solid(earth, Mat("#8a5a3a", rough=0.95, fuzz=0.6), *(sphere(0.062, 8).moved((0.17 + x, 0.28 + y, 0.7 + z)) for x, y, z in ((0, 0.03, 0), (0.05, 0, 0.02), (-0.05, 0, 0.01), (0.01, 0.0, -0.04))))
    m.only("b", earth)
    m.pose("a", arm1=(8, 0, 0))
    m.pose("b", arm1=(-26, 0, 0), arm2=(-22, 0, 0), arm3=(38, 0, 0), body=(0, 6, 0))
    f = Face(m, c, "body", (-0.04, 0.48, 0.1)).eyes(0.06, 0.03, 0.025, 1.2, 0, white=1.5).cheeks(0.105, -0.025, 0.026).mouth(-0.045, 0.045)
    f.look("smile", "happy")
    return m


def _fire(name: str, yaw: float = 45) -> tuple[Model, Clay, Mat]:
    red = shiny("#e6352c")
    m, c = _truck(name, red, WHITE, yaw)
    _wheels(m, (0.36, -0.36), 0.12, 0.2, 0.06)
    lights = m.bone("beacon", (0, 0.74, 0.33), "body")
    m.solid(lights, WHITE, block((0.13, 0.014, 0.045), 0.01).moved((0, 0.718, 0.33)))
    for s in (-1, 1):
        m.solid(lights, Mat("#4aa8ff", rough=0.1, glow=0.6, fuzz=0), sphere((0.05, 0.05, 0.04), 14).moved((s * 0.07, 0.745, 0.33)))
    _lamps(m, 0.17, 0.225, 0.568, 0.03)
    return m, c, red


def _ladder(m: Model, bone: str, a: Vec, b: Vec, wide: float, rungs: int, r: float = 0.014) -> None:
    a, b = vec(a), vec(b)
    for s in (-1, 1):
        m.solid(bone, STEEL, rod([a + vec((s * wide, 0, 0)), b + vec((s * wide, 0, 0))], r, 7, 2))
    for i in range(rungs):
        at = a + (b - a) * (i + 0.5) / rungs
        m.solid(bone, STEEL, cylinder(r * 0.8, wide, 0.003, 8, "x").moved(at))


@toy
def fire_engine() -> Model:
    m, c, red = _fire("fire-engine")
    c.box("torso", (0, 0.4, -0.22), (0.225, 0.2, 0.38), 0.03, red, k=0.004)
    c.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.275) - 0.022, p[:, 2] - 0.4), WHITE)
    for s in (-1, 1):
        for z in (-0.08, -0.32):
            m.solid("torso", STEEL, block((0.01, 0.075, 0.095), 0.008).moved((s * 0.226, 0.44, z)))
        m.solid("torso", GOLD, ring(0.05, 0.016, 18, 8, "x").moved((s * 0.238, 0.44, -0.08)))
        for y in (0.4, 0.44, 0.48):
            m.solid("torso", TRIM, block((0.012, 0.007, 0.075), 0.004).moved((s * 0.231, y, -0.32)))
    lad = m.bone("ladder", (0, 0.63, -0.52), "body")
    _ladder(m, lad, (0, 0.655, -0.56), (0, 0.72, 0.24), 0.07, 9)
    m.solid(lad, TRIM, block((0.06, 0.02, 0.05), 0.012).moved((0, 0.62, -0.5)))
    m.pose("b", ladder=(-22, 0, 0), body=dict(t=(0, 0.02, 0), r=(-2, 0, 0)))
    m.traits["flashes"] = 1
    return _smile(m, c, (0, 0.31, 0.4), 0.08, 0.055, 0.031, -0.045, 0.055)


@toy
def ladder_truck() -> Model:
    m, c, red = _fire("ladder-truck")
    c.box("torso", (0, 0.32, -0.22), (0.215, 0.12, 0.38), 0.03, red, k=0.004)
    c.patch(lambda p: np.maximum(np.abs(p[:, 1] - 0.3) - 0.02, p[:, 2] - 0.4), WHITE)
    turn_ = m.bone("arm1", (0, 0.5, -0.42), "body")
    m.solid("torso", STEEL, cylinder(0.12, 0.035, 0.012, 20).moved((0, 0.46, -0.42)))
    _ladder(m, turn_, (0, 0.53, -0.5), (0, 0.64, 0.3), 0.075, 8, 0.016)
    reach = m.bone("reach", (0, 0.53, -0.4), turn_)
    _ladder(m, reach, (0, 0.555, -0.42), (0, 0.67, 0.34), 0.055, 8, 0.013)
    m.solid(reach, WHITE, block((0.085, 0.05, 0.03), 0.02).moved((0, 0.7, 0.34)))
    m.pose("a", arm1=(-3, 0, 0))
    m.pose("b", arm1=(-46, 0, 0), reach=dict(t=(0, 0.09, 0.62)))
    m.traits["flashes"] = 1
    return _smile(m, c, (0, 0.31, 0.4), 0.08, 0.055, 0.031, -0.045, 0.055)


@toy
def engine_tank() -> Model:
    m, c, red = _fire("engine-tank", 58)
    m.solid("torso", red, block((0.225, 0.035, 0.38), 0.02).moved((0, 0.23, -0.22)), block((0.225, 0.025, 0.38), 0.02).moved((0, 0.63, -0.22)), block((0.215, 0.2, 0.02), 0.015).moved((0, 0.43, -0.585)), block((0.02, 0.2, 0.37), 0.015).moved((0.2, 0.43, -0.22)))
    m.solid("torso", Mat("#4ab4f0", rough=0.06, glow=0.32, fuzz=0), block((0.17, 0.12, 0.2), 0.05).moved((0.0, 0.38, -0.36)))
    m.solid("torso", Mat("#dff4ff", rough=0.05, glow=0.12, fuzz=0), block((0.17, 0.022, 0.2), 0.02).moved((0.0, 0.52, -0.36)))
    for z in (-0.5, -0.36, -0.22):
        m.solid("torso", STEEL, block((0.18, 0.165, 0.008), 0.006).moved((0, 0.415, z)))
    pump = m.bone("spinpump", (-0.17, 0.42, 0.02), "body")
    m.solid("torso", STEEL, block((0.13, 0.15, 0.085), 0.02).moved((-0.03, 0.42, 0.02)))
    m.solid(pump, GOLD, ring(0.062, 0.015, 20, 8, "x").moved((-0.185, 0.42, 0.02)), *(rod([(-0.185, 0.42, 0.02), (-0.185, 0.42 + math.cos(a) * 0.06, 0.02 + math.sin(a) * 0.06)], 0.009, 6, 2) for a in np.linspace(0, 2 * math.pi, 5)[:-1]))
    m.traits["spinpump"] = "x"
    for y, z in ((0.55, -0.02), (0.55, 0.06)):
        m.solid("torso", WHITE, cylinder(0.026, 0.01, 0.004, 14, "x").moved((-0.165, y, z)))
    m.solid("torso", GOLD, cylinder(0.03, 0.04, 0.008, 14, "x").moved((-0.2, 0.29, 0.02)))
    jet = m.bone("jet", (-0.24, 0.29, 0.02), "body")
    for i in range(5):
        a = (i - 2) * 0.05
        m.solid(jet, WATER, rod([(-0.23, 0.29, 0.02), (-0.36, 0.31 + a * 0.4, 0.03 + a), (-0.47, 0.2, 0.05 + a * 2), (-0.53, 0.03, 0.06 + a * 2.6)], [0.018, 0.02, 0.016], 7, 9))
    drops(m, jet, [(-0.5, 0.16, 0.2), (-0.56, 0.08, -0.08), (-0.46, 0.34, 0.08)], 0.02, WATER)
    m.only("b", jet)
    m.pose("b", body=(0, 0, 0))
    m.traits["flashes"] = 1
    return _smile(m, c, (0, 0.31, 0.4), 0.08, 0.055, 0.031, -0.045, 0.055)


@toy
def police_car() -> Model:
    m, body = _car("police-car", 52)
    white, blue = shiny("#fbf6ea"), shiny("#3f7fd8")
    c = _shell(m, 0.03, 100, 4200)
    c.box("torso", (0, 0.27, 0), (0.25, 0.13, 0.47), 0.09, white)
    c.box("torso", (0, 0.45, -0.06), (0.2, 0.13, 0.25), 0.09, white, k=0.05)
    c.patch(lambda p: p[:, 1] - 0.215, blue)
    c.patch(lambda p: np.maximum(np.abs(p[:, 2] + 0.05) - 0.14, p[:, 1] - 0.34), blue)
    for s in (-1, 1):
        for z in (0.28, -0.28):
            c.cut(lambda p, s=s, z=z: d_disc(p, (s * 0.25, 0.12, z), 0.125, 0.08, 0.02, (0, 0, 90)), 0.01)
        for z, w in ((0.055, 0.085), (-0.16, 0.085)):
            _pane(m, "torso", (s * 0.196, 0.465, z), (0.014, 0.062, w))
        g = m.clay(k=0.004, detail=30, tris=220, joint=0.01)
        g.slab("torso", (s * 0.252, 0.27, -0.05), star(5, 0.062, 0.028), 0.01, Mat("#ffe08a", rough=0.3), (0, 90, 0))
    _pane(m, "torso", (0, 0.465, 0.175), (0.15, 0.062, 0.016), (-34, 0, 0))
    _wheels(m, (0.28, -0.28), 0.11, 0.205, 0.05)
    bar = m.bone("beacon", (0, 0.6, -0.06), "body")
    m.solid(bar, WHITE, block((0.12, 0.014, 0.04), 0.01).moved((0, 0.588, -0.06)))
    for s, hexed in ((-1, "#ff4a4a"), (1, "#4aa8ff")):
        m.solid(bar, Mat(hexed, rough=0.1, glow=0.6, fuzz=0), block((0.05, 0.03, 0.034), 0.024).moved((s * 0.06, 0.622, -0.06)))
    _lamps(m, 0.185, 0.29, 0.468, 0.034)
    m.pose("b", body=dict(t=(0, 0.02, 0), r=(-3, 0, 0)))
    m.traits["flashes"] = 1
    return _smile(m, c, (0, 0.28, 0.2), 0.07, 0.045, 0.028, -0.045, 0.05, cheek=0.12)


@toy
def moon_buggy() -> Model:
    m, body = _car("moon-buggy", 50)
    white, orange, grey = shiny("#fbf8f2"), shiny("#ff8a3a"), clay("#8d93a4")
    c = _shell(m, 0.03, 92, 3600)
    c.box("torso", (0, 0.38, 0.02), (0.21, 0.11, 0.38), 0.07, white)
    c.box("torso", (0, 0.55, -0.06), (0.175, 0.12, 0.2), 0.08, white, k=0.04)
    c.patch(lambda p: np.abs(p[:, 1] - 0.31) - 0.016, orange)
    _pane(m, "torso", (0, 0.565, 0.13), (0.13, 0.065, 0.016), (-24, 0, 0))
    for s in (-1, 1):
        _pane(m, "torso", (s * 0.172, 0.565, -0.06), (0.014, 0.065, 0.12))
    for i, z in enumerate((0.3, -0.28)):
        for s, t in LR:
            wheel(m, f"wheel{i}{t}", (s * 0.27, 0.16, z), 0.16, 0.075, hub=orange, tyre=clay("#6a6f80"))
            m.solid(body, grey, rod([(s * 0.12, 0.33, z), (s * 0.24, 0.17, z)], 0.024, 8, 2))
    dish = m.bone("tail1", (-0.1, 0.68, -0.16), "body")
    m.solid(dish, grey, rod([(-0.1, 0.64, -0.16), (-0.1, 0.8, -0.16)], 0.012, 8, 2))
    m.solid(dish, white, lathe([(0, 0), (0.06, 0.012), (0.1, 0.045), (0.094, 0.05), (0.055, 0.02), (0, 0.01)], 20).moved((-0.1, 0.8, -0.16), (34, 0, 14)))
    m.solid(dish, Mat("#ff5a4a", rough=0.2, glow=0.5), sphere(0.02, 10).moved((-0.09, 0.86, -0.12)))
    dust = m.bone("smoke", (0, 0.05, -0.5))
    puff = m.clay(k=0.02, detail=48, tris=700, joint=0.01)
    for x, y, z, r in ((0.2, 0.07, -0.52, 0.07), (-0.2, 0.07, -0.54, 0.075), (0.1, 0.13, -0.6, 0.055), (-0.12, 0.05, -0.64, 0.05)):
        puff.ball(dust, (x, y, z), r, Mat("#dfe0ea", rough=0.95, fuzz=1))
    m.only("b", dust)
    _lamps(m, 0.15, 0.4, 0.4, 0.03)
    m.pose("b", body=dict(r=(-12, 0, 0), t=(0, 0.04, 0)))
    return _smile(m, c, (0, 0.38, 0.2), 0.062, 0.035, 0.025, -0.04, 0.045, cheek=0.105)


@toy
def bear_scooter() -> Model:
    brown, light, blue = fur("#9a5f3a"), fur("#ecc79a"), clay("#5fb0e8")
    b = stander("bear-scooter", brown, None, head=(0.2, 0.175, 0.17), head_y=0.76, body=(0.145, 0.17, 0.125), muzzle=(0.09, 0.065, 0.07), muzzle_mat=light, shirt=blue, leg=clay("#3f5f9a"), foot=clay("#5a3a2e"), limb=0.046)
    m, c = b.m, b.c
    add_ears(b, "head", "round", brown, light, (0.16, 0.84, 0.0), (0.05, 0.05))
    nose(b, (0, 0.735, 0.2), (0.032, 0.024, 0.02))
    helmet = m.clay(k=0.02, detail=60, tris=1500, joint=0.01)
    helmet.ball("head", (0, 0.815, -0.005), (0.205, 0.155, 0.195), shiny("#3f7fd8"))
    helmet.cut(lambda p: p[:, 1] - 0.835 + p[:, 2] * 0.12, 0.006)
    for x in (-0.09, 0, 0.09):
        helmet.patch(lambda p, x=x: np.maximum(np.abs(p[:, 0] - x) - 0.02, np.abs(p[:, 2]) - 0.11), shiny("#2f5fb0"))
    scarf = m.clay(k=0.02, detail=56, tris=1100, joint=0.02)
    red = fur("#e23b34")
    scarf.ring("body", (0, 0.58, 0.01), 0.1, 0.038, red, rot=(6, 0, 0))
    t = m.bone("tail2", (-0.04, 0.58, -0.09), "body")
    scarf.tube(t, [(-0.04, 0.58, -0.08), (-0.06, 0.6, -0.22), (-0.03, 0.57, -0.34)], [0.03, 0.045, 0.045], red, 8)
    yellow = shiny("#ffc93a")
    deck = m.bone("scooter", (0, 0.08, 0), "root")
    m.solid(deck, yellow, block((0.075, 0.018, 0.25), 0.014).moved((0, 0.1, 0.02)), rod([(0, 0.1, 0.25), (0, 0.17, 0.32), (0, 0.55, 0.25)], 0.021, 9, 10))
    m.solid(deck, TRIM, rod([(-0.15, 0.55, 0.245), (0.15, 0.55, 0.245)], 0.02, 9, 2))
    m.solid(deck, STEEL, sphere((0.032, 0.024, 0.032), 12).moved((0.07, 0.585, 0.25)))
    for i, z in enumerate((0.33, -0.25)):
        wheel(m, f"wheel{i}", (0, 0.078, z), 0.078, 0.026, parent=deck, hub=yellow)
    m.yaw = 54
    m.pose("a", body=dict(t=(0, 0.1, 0)), armL=(-88, 0, -34), armR=(-88, 0, 34))
    m.pose("b", body=dict(t=(0, 0.1, 0), r=(8, 0, 0)), armL=(-96, 0, -34), armR=(-96, 0, 34), legL=(52, 0, 0), head=(-10, 0, 0))
    m.traits["drives"] = 1
    return b.face((0.08, 0.025, 0.031, 1.2, 8), (0.135, -0.04, 0.034, 20), (-0.085, 0.046), ("smile", "happy"))


@toy
def bunny_traveller() -> Model:
    grey, yellow = fur("#b4b0bc"), shiny("#ffc93a")
    b = stander("bunny-traveller", grey, None, head=(0.19, 0.17, 0.165), head_y=0.66, body=(0.15, 0.17, 0.13), muzzle=(0.075, 0.055, 0.06), muzzle_mat=fur("#fff1dc"), muzzle_at=(0, -0.05, 0.145), shirt=yellow, leg=yellow, foot=yellow, limb=0.047)
    m, c = b.m, b.c
    c.disc("torso", (0, 0.215, 0), 0.165, 0.05, 0.035, yellow, k=0.04)
    add_ears(b, "head", "long", grey, clay("#ffab9f"), (0.08, 0.79, 0.0), (0.054, 0.27), tilt=-8)
    nose(b, (0, 0.632, 0.18), (0.021, 0.015, 0.012), clay("#f08a94"))
    hood = m.clay(k=0.02, detail=48, tris=800, joint=0.01)
    hood.ring("body", (0, 0.495, 0.0), 0.112, 0.045, yellow, rot=(8, 0, 0))
    for y in (0.27, 0.34, 0.41):
        p, n = c.hit((0, y, 1), (0, 0, -1))
        m.solid("torso", clay("#e0962a"), sphere((0.014, 0.014, 0.009), 8).moved(p, facing(n)))
    case = m.bone("case", (0.25, 0.26, 0.05), "armL")
    m.solid(case, clay("#8a4f2e"), block((0.045, 0.1, 0.13), 0.02).moved((0.27, 0.125, 0.06)))
    m.solid(case, GOLD, block((0.048, 0.012, 0.03), 0.006).moved((0.27, 0.17, 0.1)), block((0.048, 0.012, 0.03), 0.006).moved((0.27, 0.17, 0.02)))
    m.solid(case, clay("#6a3a22"), rod([(0.27, 0.22, 0.015), (0.262, 0.262, 0.03), (0.262, 0.262, 0.09), (0.27, 0.22, 0.105)], 0.012, 7, 10))
    m.pose("b", armR=(0, 0, -92), legL=(-26, 0, 0), legR=(20, 0, 0), head=(-8, 0, 6), body=dict(t=(0, 0.02, 0)))
    return b.face((0.08, 0.02, 0.034, 1.25, 8), (0.135, -0.045, 0.034, 22), (-0.08, 0.044), ("smile", "happy"))


@toy
def helicopter() -> Model:
    m = Model("helicopter", yaw=50)
    teal, dark = shiny("#38b8ae"), shiny("#23948c")
    body = m.bone("body", (0, 0.45, 0))
    m.bone("torso", (0, 0.45, 0), body)
    m.traits["hovers"] = 1
    c = _shell(m, 0.05, 104, 4200)
    c.ball("torso", (0, 0.42, 0.08), (0.24, 0.235, 0.28), teal)
    c.limb("torso", (0, 0.47, -0.1), (0, 0.53, -0.62), 0.1, 0.035, teal, k=0.1)
    c.slab("torso", (0, 0.53, -0.62), blob([(-0.06, -0.06), (-0.12, 0.17), (-0.03, 0.18), (0.07, 0.02), (0.05, -0.08)], 24), 0.02, dark, (0, 90, 0), k=0.02)
    c.patch(lambda p: d_ball(p, (0, 0.52, 0.27), (0.23, 0.125, 0.17)), GLASS)
    m.solid("torso", dark, cylinder(0.05, 0.05, 0.015, 16).moved((0, 0.68, 0.04)))
    blades = m.bone("spinblades", (0, 0.74, 0.04), body)
    m.traits["spinblades"] = "y"
    m.solid(blades, TRIM, cylinder(0.03, 0.03, 0.01, 14).moved((0, 0.74, 0.04)))
    for a in (0, 90):
        m.solid(blades, STEEL, block((0.58, 0.008, 0.034), 0.007).moved((0, 0.755, 0.04), (0, a, 0)))
    back = m.bone("spinback", (0.03, 0.56, -0.64), body)
    m.traits["spinback"] = "x"
    for a in (0, 90):
        m.solid(back, STEEL, block((0.005, 0.1, 0.014), 0.004).moved((0.034, 0.56, -0.64), (a, 0, 0)))
    for s in (-1, 1):
        m.solid(body, TRIM, rod([(s * 0.19, 0.09, -0.22), (s * 0.19, 0.075, 0.0), (s * 0.19, 0.075, 0.24), (s * 0.19, 0.12, 0.33)], 0.018, 8, 12))
        for z in (-0.08, 0.16):
            m.solid(body, TRIM, rod([(s * 0.12, 0.24, z), (s * 0.19, 0.08, z)], 0.014, 7, 2))
    m.pose("b", body=(14, 0, 6))
    f = Face(m, c, "body", (0, 0.42, 0.08)).eyes(0.08, 0.08, 0.034, 1.2, 6).cheeks(0.14, 0.0, 0.034, 12).mouth(-0.04, 0.055)
    f.look("smile", "happy")
    return m


@toy
def plane() -> Model:
    m = Model("plane", yaw=54)
    white, red = shiny("#fbf6ea"), shiny("#e23a30")
    body = m.bone("body", (0, 0.4, 0))
    m.bone("torso", (0, 0.4, 0), body)
    m.traits["hovers"] = 1
    c = _shell(m, 0.03, 112, 4800)
    c.limb("torso", (0, 0.42, 0.26), (0, 0.42, 0.05), 0.185, 0.18, white)
    c.limb("torso", (0, 0.42, 0.05), (0, 0.48, -0.55), 0.18, 0.05, white)
    c.box("torso", (0, 0.36, 0.08), (0.66, 0.022, 0.13), 0.02, white, k=0.05)
    c.box("torso", (0, 0.5, -0.52), (0.24, 0.017, 0.075), 0.015, red, k=0.03)
    c.slab("torso", (0, 0.5, -0.52), blob([(-0.08, -0.02), (-0.09, 0.2), (0.0, 0.2), (0.12, -0.02)], 22), 0.018, red, (0, -90, 0), k=0.03)
    c.patch(lambda p: 0.5 - np.abs(p[:, 0]), red)
    c.patch(lambda p: 0.29 - p[:, 2] , red, on="torso")
    c.ball("torso", (0, 0.59, 0.05), (0.12, 0.12, 0.17), GLASS, k=0.012)
    prop = m.bone("spinprop", (0, 0.42, 0.47), body)
    m.traits["spinprop"] = "z"
    m.solid(prop, GOLD, lathe([(0.05, -0.02), (0.045, 0.02), (0.02, 0.06), (0, 0.068)], 18, 60, "z").moved((0, 0.42, 0.47)))
    for a in (0, 90):
        m.solid(prop, TRIM, block((0.028, 0.21, 0.008), 0.007).moved((0, 0.42, 0.475), (0, 0, a)))
    for s in (-1, 1):
        m.solid(body, STEEL, rod([(s * 0.1, 0.3, 0.12), (s * 0.15, 0.13, 0.13)], 0.014, 7, 2))
        wheel(m, f"wheel{'L' if s > 0 else 'R'}", (s * 0.155, 0.09, 0.13), 0.062, 0.025, hub=red)
    puff = m.bone("smoke", (0, 0.42, -0.7), body)
    g = m.clay(k=0.02, detail=56, tris=900, joint=0.01)
    for x, y, z, r in ((0, 0.46, -0.72, 0.065), (0.03, 0.44, -0.84, 0.08), (-0.03, 0.42, -0.97, 0.07)):
        g.ball(puff, (x, y, z), r, Mat("#ffffff", rough=0.95, fuzz=1))
    m.only("b", puff)
    m.pose("b", body=(-20, 0, 12))
    for s, t in LR:
        p, _ = c.hit((s * 0.8, 0.47, 0.17), (-s, 0, 0))
        eye = m.bone(f"eye{t}", p, body)
        n = vec((s * 0.94, 0.1, 0.32))
        frame = facing(n)
        m.solid(eye, INK, sphere((0.026, 0.033, 0.013), 14).moved(p, frame))
        m.solid(eye, SHINE, sphere(0.0088, 8).moved(p + frame @ vec((-0.008, 0.012, 0.012))))
        q, _ = c.hit((s * 0.8, 0.41, 0.12), (-s, 0, 0))
        m.solid(body, CHEEK, sphere((0.028, 0.025, 0.006), 12).moved(q, frame))
        line = [c.hit((s * 0.8, 0.395 + 0.02 * (k * k), 0.21 + k * 0.034), (-s, 0, 0))[0] + vec((s * 0.004, 0, 0)) for k in (-1, -0.5, 0, 0.5, 1)]
        m.solid(body, LINE, rod(line, 0.0075, 7, 10))
    m.traits["blinks"] = ["eyeL", "eyeR"]
    return m


@toy
def balloon() -> Model:
    m = Model("balloon", yaw=0)
    body = m.bone("body", (0, 0.2, 0))
    m.bone("torso", (0, 0.65, 0), body)
    m.traits["floats"] = 1
    red, gold, blue = fur("#ef4a42"), fur("#ffc93a"), fur("#46a0ea")
    c = m.clay(k=0.05, detail=104, tris=6400, joint=0.01)
    c.ball("torso", (0, 0.72, 0), (0.29, 0.285, 0.29), red)
    c.limb("torso", (0, 0.62, 0), (0, 0.4, 0), 0.2, 0.085, red, k=0.12)
    for i in range(12):  # Plump panels.
        a = (i + 0.5) * math.pi / 6
        c.cut(lambda p, a=a: d_limb(p, (math.sin(a) * 0.325, 0.72, math.cos(a) * 0.325), (math.sin(a) * 0.33, 0.73, math.cos(a) * 0.33), 0.03, 0.03) , 0.05)
    around = lambda p: ((np.arctan2(p[:, 0], p[:, 2]) / (2 * np.pi) * 12 + 0.5) % 3)  # noqa: E731
    r = lambda p: np.maximum(np.hypot(p[:, 0], p[:, 2]), 0.02) * 0.5  # noqa: E731
    c.patch(lambda p: (np.abs(around(p) - 1.5) - 0.5) * r(p), gold)
    c.patch(lambda p: (np.abs(around(p) - 2.5) - 0.5) * r(p), blue)
    m.solid("torso", gold, ring(0.092, 0.018, 24, 8).moved((0, 0.33, 0)))
    wicker = clay("#c98f4a")
    b = m.clay(k=0.004, detail=56, tris=1300, joint=0.01)
    b.box(body, (0, 0.09, 0), (0.12, 0.085, 0.1), 0.03, wicker)
    b.cut(lambda p: d_box(p, (0, 0.14, 0), (0.09, 0.09, 0.07), 0.02), 0.004)
    m.solid(body, clay("#a5673a"), rod([(0.12, 0.18, 0.1), (0.12, 0.18, -0.1), (-0.12, 0.18, -0.1), (-0.12, 0.18, 0.1), (0.12, 0.18, 0.1)], 0.016, 7, 4, smooth=False))
    for s in (-1, 1):
        for z in (-1, 1):
            m.solid(body, clay("#fff3dc"), rod([(s * 0.11, 0.17, z * 0.09), (s * 0.085, 0.35, z * 0.045)], 0.0065, 5, 2))
    fire = m.bone("fire", (0, 0.27, 0), body)
    m.solid(fire, Mat("#ffb52e", rough=0.4, glow=0.9), sphere((0.04, 0.09, 0.04), 12).moved((0, 0.34, 0)))
    m.only("b", fire)
    # A mouse is along for the ride.
    grey = fur("#b4b0bc")
    k = m.clay(k=0.015, detail=48, tris=1100, joint=0.01)
    pal = m.bone("head", (0, 0.17, 0.03), body)
    k.ball(pal, (0, 0.215, 0.04), (0.062, 0.056, 0.056), grey)
    for s, t in LR:
        round_ear(k, pal, s, (s * 0.058, 0.262, 0.02), 0.034, grey, clay("#ffab9f"), 0.012)
        p, n = k.hit((s * 0.024, 0.224, 1), (0, 0, -1))
        m.solid(pal, INK, sphere((0.01, 0.013, 0.006), 9).moved(p, facing(n)))
        a = m.bone(f"arm{t}", (s * 0.05, 0.17, 0.07), body)
        m.solid(a, grey, rod([(s * 0.05, 0.17, 0.07), (s * 0.065, 0.19, 0.105)], 0.017, 8, 2))
    p, n = k.hit((0, 0.208, 1), (0, 0, -1))
    m.solid(pal, clay("#e8788a"), sphere((0.009, 0.007, 0.006), 8).moved(p, facing(n)))
    m.pose("b", armL=(-30, 0, 40), armR=(-30, 0, -40), head=(-8, 0, 0), torso=dict(s=(1.04, 1.04, 1.04)))
    return Build(m, c, (0, 0.7, 0)).face((0.085, 0.02, 0.036, 1.25, 6), (0.15, -0.045, 0.038, 14), (-0.06, 0.062), ("smile", "happy"), bone="torso")
