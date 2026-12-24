"""How animals are put together: bones under the skin, eyes with lids, jaws that open, and fur that lies the right way.

Every plan hangs its parts on the same bones, which is how the app knows what to wag, flap or walk with: `body` carries
everything, `torso` breathes, `head` looks about, `lidL` and `lidR` blink, and then come arms, legs, wings, ears and tail.
"""
from __future__ import annotations

from dataclasses import dataclass

from clay import *  # noqa: F403

UP = np.array([0, 1, 0], dtype=F)


# --- what animals are made of --------------------------------------------------------------------


def coat(hex: str, long: float = 0.045) -> Mat:
    return Mat(hex, rough=0.72, fuzz=0.5, stuff="fur", hair=long)


def wool(hex: str, long: float = 0.05) -> Mat:
    return Mat(hex, rough=0.95, fuzz=0.6, stuff="fleece", hair=long)


def plume(hex: str, long: float = 0.03) -> Mat:
    return Mat(hex, rough=0.6, fuzz=0.35, stuff="feather", hair=long)


def quill(hex: str) -> Mat:
    """A flight feather, too stiff to be fluffy."""
    return Mat(hex, rough=0.5, fuzz=0.1, stuff="feather")


def hide(hex: str, rough: float = 0.6, hair: float = 0.0) -> Mat:
    return Mat(hex, rough=rough, fuzz=0.15, stuff="skin", hair=hair)


def wet(hex: str, rough: float = 0.2) -> Mat:
    """The skin of frogs, dolphins and everybody else who is usually damp."""
    return Mat(hex, rough=rough, fuzz=0, stuff="skin")


def scaly(hex: str, rough: float = 0.5) -> Mat:
    return Mat(hex, rough=rough, fuzz=0.05, stuff="scales")


def horn(hex: str, rough: float = 0.38) -> Mat:
    return Mat(hex, rough=rough, fuzz=0, stuff="plain")


DARK_SKIN = Mat("#241c1a", rough=0.42, fuzz=0, stuff="leather")
NOSE = Mat("#1c1716", rough=0.26, fuzz=0, stuff="leather")
PINK_NOSE = Mat("#b87870", rough=0.36, fuzz=0, stuff="leather")
GUMS = Mat("#7c3c3c", rough=0.3, fuzz=0, stuff="skin")
TONGUE_WET = Mat("#c0646a", rough=0.24, fuzz=0, stuff="leather")
IVORY = Mat("#e6dcc4", rough=0.3, fuzz=0)
GLINT = Mat("#ffffff", rough=0.1, glow=0.7, fuzz=0)
CLAW = horn("#4a4038")
HOOF = horn("#3c322c", 0.55)


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=F)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def about(axis: Vec, degrees: float) -> np.ndarray:
    """Rotation about any line."""
    x, y, z = unit(axis)
    a = math.radians(degrees)
    c, s, t = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]], dtype=F)


def angles(m: np.ndarray) -> list[float]:
    """The degrees about x, y and z that `turn` needs to make the same rotation."""
    y = math.asin(max(-1.0, min(1.0, float(m[0, 2]))))
    return [math.degrees(math.atan2(-m[1, 2], m[2, 2])), math.degrees(y), math.degrees(math.atan2(-m[0, 1], m[0, 0]))]


@dataclass
class Build:
    """A model part way through being made."""

    m: Model
    c: Clay
    #: Middle of the skull, and how it is tilted.
    skull: np.ndarray = None  # type: ignore[assignment]
    tilt: np.ndarray = None  # type: ignore[assignment]
    #: For people: the middle of each palm, and the clay that their clothes are made of.
    palms: dict[str, np.ndarray] | None = None
    clothes: Clay | None = None

    def on_head(self, x: float, y: float, z: float) -> np.ndarray:
        """A place on the head, measured from the middle of the skull: left, up and forwards."""
        return self.skull + self.tilt @ vec((x, y, z))


# --- eyes ----------------------------------------------------------------------------------------


def _eyeball(r: float, iris: str, white: str, pupil: float, ring: float) -> Solid:
    """One ball, coloured from the middle outwards: pupil, iris, a dark ring, and then the white."""
    stops = [(0, 0), (pupil, 0), (pupil + 0.5, 1), ((pupil + ring) / 2, 2), (ring - 4, 1), (ring, 3), (ring + 4, 4), (110, 4), (180, 4)]
    eye, pale = np.array(Mat(iris).rgb), np.array(Mat(white).rgb)
    colours = [np.full(3, 0.012), eye * 0.8, np.minimum(eye * 1.3 + 0.02, 1), eye * 0.22, pale]
    seg = 28
    a = np.linspace(0, 2 * np.pi, seg + 1)
    rows, tones = [], []
    fine = []
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        for t in np.linspace(0, 1, 5 if d1 - d0 > 20 else 3)[:-1]:
            fine.append((d0 + (d1 - d0) * t, colours[c0] * (1 - t) + colours[c1] * t))
    fine.append((180, colours[4]))
    for d, colour in fine:
        q = math.radians(d)
        rows.append(np.stack([np.cos(a) * math.sin(q), np.sin(a) * math.sin(q), np.full_like(a, math.cos(q))], axis=1))
        tones.append(np.tile(colour, (seg + 1, 1)))
    n = np.concatenate(rows).astype(F)
    return Solid(n * r, n, _grid(len(fine) - 1, seg), np.concatenate(tones).astype(F))


def _lid(r: float, seg: int = 18) -> Solid:
    """Half a hollow ball, open towards -y."""
    q = np.linspace(0, np.pi / 2, 8)
    return lathe([(math.sin(a) * r, math.cos(a) * r) for a in q[::-1]], seg, 80)


def _grid(nu: int, nv: int) -> np.ndarray:
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    a = (i * (nv + 1) + j).ravel()
    return np.concatenate([np.stack([a, a + nv + 1, a + 1], 1), np.stack([a + nv + 1, a + nv + 2, a + 1], 1)])


EYEBALL = Mat("#ffffff", rough=0.045, fuzz=0)
#: How far down each expression pulls the upper lid (0 wide open, 1 shut), and how it slopes: up towards the nose, or down.
LIDS = {"open": (0.0, 0), "wide": (-0.16, 0), "soft": (0.24, 0), "half": (0.5, 0), "shut": (1.0, 0), "cross": (0.2, 20), "sad": (0.3, -17), "worry": (0.08, -20)}


def eyes(b: Build, x: float, y: float, r: float, *, side: float = 20, iris: str = "#4a2c14", white: str = "#1c120c", pupil: float = 27, ring: float = 58, lid: Mat | None = None, rim: Mat = DARK_SKIN, out: float = 0.42, look: tuple[str, str] = ("open", "open"), bone: str = "head", clay_: Clay | None = None, up: float = 0, deep: float = 3.0, one: int = 0, tag: str = "") -> None:
    """Two eyes set into the head at (±x, y) from the middle of the skull. `side` turns them outwards, in degrees."""
    m, c = b.m, clay_ or b.c
    lids: dict[str, list[float]] = m.traits.setdefault("lids", {})  # type: ignore[assignment]
    for s, t in LR:
        if one and one != s:
            continue
        a = math.radians(s * side)
        way = unit(vec((math.sin(a), math.tan(math.radians(up)), math.cos(a))))
        across = vec((math.cos(a), 0, -math.sin(a)))
        start = b.skull + b.tilt @ (across * (s * x) + vec((0, y, 0)) + way * deep)
        p, n = c.hit(start, -(b.tilt @ way))
        n = unit(n * 0.55 + b.tilt @ way * 0.45)
        at = p - n * r * (1 - out)
        frame = facing(n)
        eye = m.bone(f"eye{t}{tag}", at, bone)
        m.solid(eye, EYEBALL, _eyeball(r, iris, white, pupil, ring).moved(at, frame))
        m.solid(eye, GLINT, sphere((r * 0.13, r * 0.13, r * 0.05), 7).moved(at + frame @ vec((-0.32 * r, 0.42 * r, 0.86 * r)), frame))
        # The lids are two half shells that slide over the ball.
        skin = replace(lid or rim, hair=0.0)  # Lids are bare, or their hair would hang over the eyes.
        top = m.bone(f"lid{t}{tag}", at, bone)
        raised = 40
        shell = _lid(r * 1.1).moved(rot=(0, 0, 0))
        edge = ring_(r * 1.075, r * 0.085, 20, 6)
        tip = about((1, 0, 0), -raised)
        m.solid(top, skin, shell.moved(at, frame @ tip))
        m.solid(top, rim, edge.moved(at, frame @ tip))
        low = about((1, 0, 0), 180 + 47)
        m.solid(bone, skin, _lid(r * 1.07).moved(at, frame @ low))
        m.solid(bone, rim, ring_(r * 1.045, r * 0.075, 20, 6).moved(at, frame @ low))
        axis = frame[:, 0]
        lids[top] = [round(float(q), 4) for q in axis]
        for which, name in zip("ab", look):
            down, slope = LIDS[name]
            if down or slope:
                m.pose(which, **{top: angles(about(n, s * slope) @ about(axis, down * 82))})
        c.trim(at, r * 2.15, 0.05, r * 1.3)


def ring_(big: float, small: float, seg: int, tube: int) -> Solid:
    return ring(big, small, seg, tube)


# --- noses, mouths and ears ----------------------------------------------------------------------


def nosepad(b: Build, at: Vec, size: Vec, mat: Mat = NOSE, bone: str = "head", nostril: float = 0.4, lean: float = 0) -> None:
    """A damp nose with two nostrils, where the front of the muzzle is."""
    p, n = b.c.hit(b.on_head(at[0], at[1], at[2] + 1), -(b.tilt @ vec((0, 0, 1))))
    f = facing(unit(n * 0.5 + b.tilt @ vec((0, 0.2, 1)) * 0.6)) @ turn((lean, 0, 0))
    w, h, d = size
    c = b.m.clay(k=min(size) * 0.5, detail=44, tris=620, joint=0.004)
    mid = p + f @ vec((0, 0, -d * 0.15))
    c.ball(bone, mid, (w, h * 0.8, d), mat, angles(f))
    for s in (-1, 1):
        c.ball(bone, mid + f @ vec((s * w * 0.55, -h * 0.05, d * 0.1)), (w * 0.52, h * 0.72, d * 0.86), mat, angles(f))
    c.ball(bone, mid + f @ vec((0, -h * 0.62, -d * 0.05)), (w * 0.4, h * 0.55, d * 0.7), mat, angles(f))
    for s in (-1, 1):
        c.cut(lambda q, s=s: d_ball(q, mid + f @ vec((s * w * 0.5, -h * 0.12, d * 0.95)), (w * nostril * 0.62, h * nostril * 0.62, d * 0.62), angles(f)), w * 0.12)
    b.c.trim(p, max(size) * 1.25, 0.1, max(size) * 0.8)


def lips(b: Build, y: float, wide: float, back: float, *, mat: Mat = DARK_SKIN, thick: float = 0.0042, smile: float = 0.35, split: float = 0.0, on: str = "head") -> None:
    """The line where the mouth closes, drawn round the front of the muzzle, turning up a little at the corners."""
    to = np.linalg.inv(b.tilt)

    def near(p: np.ndarray) -> np.ndarray:
        q = (p - b.skull) @ to.T
        bend = y + smile * np.clip(np.abs(q[:, 0]) - wide * 0.25, 0, None) - smile * 0.25 * np.exp(-((q[:, 0] / (wide * 0.3)) ** 2)) * wide
        line = np.abs(q[:, 1] - bend) - thick * (0.6 + 0.6 * np.clip(1 - np.abs(q[:, 0]) / wide, 0, 1))
        line = np.maximum(line, np.abs(q[:, 0]) - wide)
        if split:
            line = np.minimum(line, np.maximum(np.abs(q[:, 0]) - thick * 0.7, np.maximum(q[:, 1] - y - split, y - q[:, 1])))
        return np.maximum(line, back - q[:, 2])

    b.c.patch(near, mat, on=on)
    b.c.mow(near, 0.05, thick * 5)


def jaw(b: Build, hinge: Vec, chin: Vec, r: tuple[float, float], mat: Mat, *, wide: float = 1.0, open_: float = 0, shut: float = 0, tongue: float = 0.6, teeth: float = 0.0, lip: Mat = DARK_SKIN) -> None:
    """The lower jaw, with a tongue in it. It hangs from its own bone, so that it can open. The angles are for the tapped and the resting pose."""
    m = b.m
    h, e = b.on_head(*hinge), b.on_head(*chin)
    bone = m.bone("jaw", h, "head")
    c = m.clay(k=0.02, detail=56, tris=1100, joint=0.006)
    long = float(np.linalg.norm(e - h))
    way = unit(e - h)
    across = b.tilt @ vec((1, 0, 0))
    above = np.cross(way, across)
    for s in (-1, 1):
        c.limb(bone, h + across * s * r[0] * 0.75 * wide, e + across * s * r[1] * 0.42 * wide, r[0] * 0.72, r[1] * 0.8, mat)
    c.ball(bone, e, (r[1] * wide, r[1] * 0.82, r[1]), mat)
    # Flat on top, with the gums showing when it is open.
    c.cut(lambda p: r[1] * 0.42 - (p - e) @ above, 0.006)
    c.patch(lambda p: r[1] * 0.36 - (p - e) @ above, GUMS)
    c.patch(lambda p: np.abs((p - e) @ above - r[1] * 0.36) - r[1] * 0.1, lip)
    if tongue:
        t = m.clay(k=0.012, detail=40, tris=420, joint=0.006)
        t.tube(bone, [tuple(h + way * long * 0.25 + above * r[1] * 0.3), tuple(h + way * long * 0.7 + above * r[1] * 0.52), tuple(e + above * r[1] * 0.42 + way * r[1] * (tongue - 0.4))], [r[1] * 0.4, r[1] * 0.46, r[1] * 0.3], TONGUE_WET, 8)
    if teeth:
        for s in (-1, 1):
            at = e + across * s * r[1] * 0.62 * wide + above * r[1] * 0.3 - way * r[1] * 0.1
            m.solid(bone, IVORY, rod([at, at + above * teeth * 0.7 + way * teeth * 0.1, at + above * teeth], [teeth * 0.24, teeth * 0.17, 0.001], 7, 4))
    ax = b.tilt @ vec((1, 0, 0))
    for which, much in (("b", open_), ("a", shut)):
        if much:
            m.pose(which, jaw=angles(about(ax, much)))
    m.comb("jaw", tuple(-way))


def fangs(b: Build, x: float, y: float, z: float, long: float, bone: str = "head") -> None:
    for s in (-1, 1):
        at = b.on_head(s * x, y, z)
        b.m.solid(bone, IVORY, rod([at, at + b.tilt @ vec((0, -long * 0.6, long * 0.04)), at + b.tilt @ vec((0, -long, -long * 0.08))], [long * 0.2, long * 0.14, 0.001], 7, 5))


def ear(b: Build, at: Vec, high: float, wide: float, mat: Mat, inner: Mat | None, *, shape: str = "pointed", tilt: float = 14, turn_: float = 20, lean: float = -6, cup: float = 0.5, tip: Mat | None = None, thick: float = 0.012, bone: str = "head", hair: float = 0.5) -> None:
    """A pair of ears: thin shells that curl round, not flat cut-outs."""
    outlines = {
        "pointed": [(-0.8, 0), (-0.94, 0.3), (-0.62, 0.7), (-0.06, 1.0), (0.5, 0.72), (0.9, 0.3), (0.72, 0)],
        "round": [(-0.7, 0), (-1.0, 0.45), (-0.72, 0.88), (0, 1.0), (0.72, 0.88), (1.0, 0.45), (0.7, 0)],
        "long": [(-0.42, 0), (-0.9, 0.42), (-0.72, 0.8), (-0.06, 1.0), (0.62, 0.8), (0.85, 0.42), (0.42, 0)],
        "leaf": [(-0.36, 0), (-0.95, 0.4), (-0.7, 0.78), (0, 1.0), (0.7, 0.74), (0.86, 0.36), (0.36, 0)],
    }
    flat = blob([(x * wide, y * high) for x, y in outlines[shape]] + [(0, -0.06 * high)], 30)
    for s, t in LR:
        root = b.on_head(s * at[0], at[1], at[2])
        name = b.m.bone(f"ear{t}", root, bone)
        way = b.tilt @ turn((lean, s * turn_, -s * tilt))
        c = b.m.clay(k=0.006, detail=64, tris=900, joint=0.004)
        mirror = vec((s, 1, 1))

        def field(p: np.ndarray, root=root, way=way, mirror=mirror) -> np.ndarray:
            q = ((p - root) @ way) * mirror
            bent = q.copy()
            bent[:, 2] = q[:, 2] - cup * (q[:, 0] ** 2) / wide - 0.12 * high * (q[:, 1] / high) ** 2
            d = np.stack([d_outline(bent[:, :2], flat) + thick * 0.8, np.abs(bent[:, 2]) - thick * 0.2], axis=1)
            return (np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(axis=1), 0) - thick * 0.8) * 0.8

        reach = max(high, wide) * 1.25
        c._add([(name, mat, field)], None, root - reach, root + reach)
        if inner:
            c.patch(lambda p, root=root, way=way, mirror=mirror: np.maximum(d_outline((((p - root) @ way) * mirror)[:, :2], flat * 0.8 + [0, 0.05 * high]), thick * 0.2 - ((((p - root) @ way) * mirror)[:, 2] - cup * (((p - root) @ way)[:, 0] ** 2) / wide - 0.12 * high * (((p - root) @ way)[:, 1] / high) ** 2)), inner)
        if tip:
            far = root + way @ vec((0, high, 0.12 * high))
            c.spot(far, high * 0.36, tip)
        c.trim(root + way @ vec((0, high * 0.5, 0)), high * 1.4, hair, 0.01)
        b.m.comb(name, lambda p, root=root, way=way: np.tile(way @ vec((0, 1, -0.25)), (len(p), 1)))


def droopy(b: Build, at: Vec, high: float, wide: float, mat: Mat, *, bone: str = "head", out: float = 0.6, fold: float = 0.3) -> None:
    """Ears that hang down beside the face."""
    for s, t in LR:
        root = b.on_head(s * at[0], at[1], at[2])
        name = b.m.bone(f"ear{t}", root, bone)
        c = b.m.clay(k=0.02, detail=60, tris=900, joint=0.006)
        path = [(0, 0, 0), (s * wide * out, high * 0.03, wide * 0.1), (s * wide * (out + 0.25), -high * 0.45, wide * fold), (s * wide * (out + 0.02), -high, wide * fold * 1.4)]
        pts = curve([tuple(root + b.tilt @ vec(q)) for q in path], 9)
        for i in range(9):
            r = wide * (0.42 + 0.3 * math.sin(min(1, i / 7) * 2.6))
            mid = (pts[i] + pts[i + 1]) / 2
            c.ball(name, mid, (wide * 0.13, max(high * 0.13, r * 0.7), r), mat, angles(b.tilt @ turn((0, 0, s * -8))))
        b.m.comb(name, (s * 0.2, -1, -0.1))


def whiskers(b: Build, at: Vec, long: float, mat: Mat | None = None, bone: str = "head", count: int = 5) -> None:
    mat = mat or Mat("#e8e2d6", rough=0.35, fuzz=0)
    r = np.random.default_rng(count)
    for s, _ in LR:
        for i in range(count):
            p, n = b.c.hit(b.on_head(s * at[0] * (0.8 + 0.1 * (i % 3)), at[1] + (i - count / 2) * 0.007, at[2] + 1), -(b.tilt @ vec((0, 0, 1))))
            way = b.tilt @ vec((s, 0.1 * (i - count / 2) + 0.06, -0.12))
            far = long * r.uniform(0.75, 1.1)
            b.m.solid(bone, mat, rod([p, p + way * far * 0.5 + vec((0, 0.012, 0.01)), p + way * far - vec((0, long * 0.12, 0))], [0.0022, 0.0018, 0.0007], 4, 6))


# --- heads ---------------------------------------------------------------------------------------


def head(b: Build, at: Vec, down: float, skull: Vec, muzzle: tuple[float, float, float, float], mat: Mat, *, snout: Mat | None = None, wide: float = 1.0, cheek: float = 0.0, brow: float = 0.0, neck: tuple[Vec, float, float] | None = None, bone: str = "head", k: float = 0.045) -> None:
    """
    A skull and a muzzle. `down` tips the nose, in degrees. `muzzle` is how far it reaches from the middle of the skull, how
    far below it the nose is, and how thick it is where it starts and where it ends.
    """
    c = b.c
    b.skull, b.tilt = vec(at), turn((down, 0, 0))
    rot = (down, 0, 0)
    if neck:
        c.limb(bone, neck[0], tuple(b.on_head(0, -skull[1] * 0.35, -skull[2] * 0.3)), neck[1], neck[2], mat, k=0.07)
    c.ball(bone, at, skull, mat, rot, k=0.05)
    long, drop, r0, r1 = muzzle
    if long:
        a, e = b.on_head(0, -drop * 0.4, skull[2] * 0.35), b.on_head(0, -drop, long - r1)
        for s in (-1, 1) if wide > 1 else (0,):
            off = b.tilt @ vec((s * r1 * (wide - 1), 0, 0))
            c.limb(bone, tuple(a + off), tuple(e + off), r0, r1, snout or mat, k=k)
    if cheek:
        for s in (-1, 1):
            c.ball(bone, tuple(b.on_head(s * skull[0] * 0.62, -skull[1] * 0.38, skull[2] * 0.12)), cheek, mat, k=0.05)
    if brow:
        for s in (-1, 1):
            c.ball(bone, tuple(b.on_head(s * skull[0] * 0.45, skull[1] * 0.52, skull[2] * 0.62)), brow, mat, k=0.03)
    nose_at = b.on_head(0, -drop, long + 0.35)
    b.m.comb(bone, lambda p: p - nose_at)
    c.trim(tuple(b.on_head(0, -drop, long)), max(long * 0.7, 0.08), 0.32, 0.1)


# --- legs and feet -------------------------------------------------------------------------------


def paw(c: Clay, bone: str, at: Vec, r: float, mat: Mat, *, claws: Mat | None = CLAW, turn_: float = 0, long: float = 1.35, model: Model | None = None) -> None:
    """Four toes in front of a pad."""
    x, y, z = at
    way = turn((0, turn_, 0))
    put = lambda q: tuple(vec(at) + way @ vec(q))  # noqa: E731
    c.ball(bone, (x, y + r * 0.52, z), (r * 0.98, r * 0.6, r * 1.1), mat, k=r * 0.5)
    for i, side in enumerate((-0.66, -0.23, 0.23, 0.66)):
        ahead = r * long * (0.98 if abs(side) < 0.5 else 0.8)
        c.ball(bone, put((side * r, r * 0.36, ahead * 0.78)), (r * 0.31, r * 0.36, r * 0.5), mat, k=r * 0.1)
        if claws and model:
            tip = put((side * r * 1.05, r * 0.24, ahead * 0.78 + r * 0.44))
            model.solid(bone, claws, rod([put((side * r, r * 0.34, ahead * 0.78 + r * 0.3)), tip, tuple(vec(tip) + way @ vec((0, -r * 0.16, r * 0.08)))], [r * 0.09, r * 0.075, r * 0.015], 5, 4))
    c.trim(put((0, r * 0.3, r * 0.5)), r * 1.5, 0.35, r * 0.8)


def hoof(m: Model, c: Clay, bone: str, at: Vec, r: float, mat: Mat = HOOF, cloven: bool = True) -> None:
    x, _, z = at
    for s in (-1, 1) if cloven else (0,):
        w = 0.56 if cloven else 1.0
        c_ = m.clay(k=0.006, detail=34, tris=260, joint=0.004)
        c_.limb(bone, (x + s * r * 0.5, 0.012, z + r * 0.34), (x + s * r * 0.4, r * 1.25, z), r * 0.98 * w, r * 0.82 * w, mat)
        c_.cut(lambda p: p[:, 1], 0.003)
    c.trim((x, r * 0.6, z), r * 1.6, 0.4, r)


def leg(b: Build, name: str, joints: Sequence[Vec], r: Sequence[float], mat: Mat, *, foot: str = "paw", size: float = 0.05, parent: str = "body", foot_mat: Mat | None = None, claws: Mat | None = CLAW, clay_: Clay | None = None, k: float = 0.045, turn_: float = 0) -> str:
    """One leg, from the hip or shoulder down to the foot, bent where the bones are."""
    c = clay_ or b.c
    bone = b.m.bone(name, joints[0], parent)
    for i in range(len(joints) - 1):
        c.limb(bone, joints[i], joints[i + 1], r[i], r[i + 1], mat, k=k if i == 0 else 0.022)
    x, y, z = joints[-1]
    if foot == "paw":
        paw(c, bone, (x, 0, z + size * 0.2), size, foot_mat or mat, claws=claws, model=b.m, turn_=turn_)
    elif foot in ("hoof", "horse"):
        hoof(b.m, c, bone, (x, 0, z), size, foot_mat or HOOF, foot == "hoof")
    elif foot == "round":
        c.disc(bone, (x, size * 0.5, z), size, size * 0.5, size * 0.3, foot_mat or mat, k=0.02)
    b.m.comb(bone, (0, -1, -0.25))
    return bone


def tail(b: Build, points: Sequence[Vec], r: Sequence[float] | float, mat: Mat | Sequence[Mat], *, parent: str = "body", steps: int = 16, apart: bool = True, k: float = 0.02, lay: float = 0.0) -> list[str]:
    """A tail on two bones. Its hair lies along it, towards the tip."""
    path = curve(points, 2)
    one = b.m.bone("tail1", path[0], parent)
    two = b.m.bone("tail2", path[1], one)
    c = b.m.clay(k=k, detail=72, tris=1500, joint=0.04) if apart else b.c
    c.tube([one, two], points, r, mat, steps, k)
    line = curve(points, 24)
    flow = unit(np.gradient(line, axis=0))

    def comb(p: np.ndarray) -> np.ndarray:
        near = np.linalg.norm(p[:, None] - line[None], axis=2).argmin(axis=1)
        return flow[near] + vec((0, -lay, 0))

    b.m.comb(one, comb)
    b.m.comb(two, comb)
    return [one, two]


# --- body plans ----------------------------------------------------------------------------------


def quad(name: str, mat: Mat, *, high: float, long: float, chest: Vec, rump: Vec, belly: float = 0.0, waist: float = 0.0, under: Mat | None = None, stance: tuple[float, float] = (0.6, 0.6), front: Sequence[float] = (0.07, 0.05, 0.036, 0.03), back: Sequence[float] = (0.085, 0.056, 0.034, 0.03), foot: str = "paw", size: float = 0.045, foot_mat: Mat | None = None, claws: Mat | None = CLAW, yaw: float = 36, neck_at: Vec | None = None, hump: float = 0.0, sag: float = 0.0, detail: int = 128, tris: int = 7200, lower: Mat | None = None) -> Build:
    """
    An animal on four legs. `high` is how high its back is, and `long` how far its shoulders and hips are from the middle.
    `chest` and `rump` are the sizes of its front and back halves.
    """
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, high * 0.8, 0))
    torso = m.bone("torso", (0, high * 0.75, 0), body)
    m.bone("head", neck_at or (0, high * 0.95, long + chest[2] * 0.4), body)
    c = m.clay(k=0.06, detail=detail, tris=tris, joint=0.022)
    b = Build(m, c)
    cy, ry = high - chest[1], high - rump[1]
    c.ball(torso, (0, cy, long * 0.72), chest, mat)
    c.ball(torso, (0, ry, -long * 0.72), rump, mat, k=0.08)
    mid = (chest[0] + rump[0]) / 2 * (1 - waist)
    c.limb(torso, (0, cy + 0.02 - sag, long * 0.6), (0, ry + 0.02 - sag, -long * 0.6), mid * 0.98, mid * 0.98, mat, k=0.08)
    if belly:
        c.ball(torso, (0, high - chest[1] * 1.1 - belly * 0.5 - sag, 0), (mid * 1.04, chest[1] * 0.72 + belly, long * 0.95), mat, k=0.08)
    if hump:
        c.ball(torso, (0, high - hump * 0.3, long * 0.62), (chest[0] * 0.42, hump, chest[2] * 0.7), mat, k=0.08)
    fx, bx = chest[0] * stance[0], rump[0] * stance[1]
    for s, t in LR:
        z = long * 0.86
        leg(b, f"legF{t}", [(s * fx * 0.95, high * 0.6, z), (s * fx, high * 0.42, z - 0.02), (s * fx, high * 0.22, z + 0.008), (s * fx, size * 0.7, z)], front, mat, foot=foot, size=size, foot_mat=foot_mat, claws=claws)
        z = -long * 0.9
        leg(b, f"legB{t}", [(s * bx * 0.92, high * 0.62, z + 0.03), (s * bx * 1.04, high * 0.44, z + 0.045), (s * bx, high * 0.25, z - 0.05), (s * bx, size * 0.7, z - 0.02)], back, mat, foot=foot, size=size * 0.95, foot_mat=foot_mat, claws=claws)
    if under:
        c.patch(lambda p: p[:, 1] - (high - max(chest[1], rump[1]) * 1.52) - 0.03 * noise(p, 7, 3), under, on=torso)
    m.comb(torso, (0, -0.45, -0.9))
    m.comb(body, (0, -0.45, -0.9))
    return b


def sitter(name: str, mat: Mat, *, under: Mat | None = None, plump: float = 1.0, high: float = 0.5, front: tuple[float, float] = (0.052, 0.036), paw_mat: Mat | None = None, size: float = 0.046, yaw: float = 26, claws: Mat | None = CLAW, chest: float = 1.0, detail: int = 124, tris: int = 6400, haunch: float = 1.0, wide: float = 1.0) -> Build:
    """An animal sitting up on its haunches, with its front legs straight. `high` is how high its shoulders are."""
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.06, -0.02))
    torso = m.bone("torso", (0, 0.12, -0.02), body)
    m.bone("head", (0, high + 0.05, 0.08), body)
    c = m.clay(k=0.06, detail=detail, tris=tris, joint=0.018)
    b = Build(m, c)
    c.ball(torso, (0, 0.155, -0.1), (0.15 * plump, 0.15, 0.16 * plump), mat)
    c.limb(torso, (0, 0.2, -0.07), (0, high * 0.86, 0.06), 0.135 * plump, 0.095 * chest, mat, k=0.08)
    c.ball(torso, (0, high * 0.74, 0.085), (0.1 * chest * wide, 0.13, 0.085 * chest), mat, k=0.06)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * 0.075 * wide, high * 0.78, 0.1), body)
        # Front legs are separate pieces, so that a lifted paw does not pull at the chest.
        f = m.clay(k=0.02, detail=64, tris=1100, joint=0.01)
        x = 0.062 * wide
        f.limb(arm, (s * 0.074 * wide, high * 0.72, 0.085), (s * x * 1.04, high * 0.36, 0.125), front[0], front[1] * 1.08, mat)
        f.limb(arm, (s * x * 1.04, high * 0.36, 0.125), (s * x, size, 0.15), front[1] * 1.08, front[1], mat)
        paw(f, arm, (s * x, 0, 0.158), size, paw_mat or mat, claws=claws, model=m)
        m.comb(arm, (0, -1, -0.15))
        leg_ = m.bone(f"leg{t}", (s * 0.12, 0.12, -0.04), body)
        c.ball(leg_, (s * 0.128 * plump * haunch, 0.135, -0.02), (0.072 * haunch, 0.12 * haunch, 0.135), mat, (-18, s * 8, 0), k=0.035)
        c.limb(leg_, (s * 0.14 * plump * haunch, 0.06, 0.05), (s * 0.15 * plump * haunch, 0.032, 0.12), 0.036, 0.032, mat, k=0.025)
        paw(c, leg_, (s * 0.152 * plump * haunch, 0, 0.13), size, paw_mat or mat, claws=claws, model=m, turn_=s * 10)
        m.comb(leg_, (s * 0.2, -0.8, -0.3))
    if under:
        c.patch(lambda p: d_ball(p, (0, high * 0.62, 0.17), (0.062 * chest * wide, high * 0.42, 0.1)) + 0.02 * noise(p, 12, 4), under, on=torso)
    m.comb(torso, (0, -1, -0.25))
    return b


def upright(name: str, mat: Mat, *, under: Mat | None = None, top: Mat | None = None, bottoms: Mat | None = None, head_y: float = 0.77, shoulders: float = 0.095, plump: float = 1.0, arm_r: tuple[float, float] = (0.034, 0.026), leg_r: tuple[float, float] = (0.052, 0.03), hand: Mat | None = None, foot: Mat | None = None, size: float = 0.034, foot_size: float = 0.038, yaw: float = 20, claws: Mat | None = CLAW, foot_long: float = 1.5, hips: float = 1.0, sleeve: Mat | None = None, shod: Mat | None = None) -> Build:
    """An animal that has stood up on its hind legs, as hares and meerkats do, and foxes in stories."""
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.3, 0))
    torso = m.bone("torso", (0, 0.32, 0), body)
    m.bone("head", (0, head_y - 0.1, 0.0), body)
    c = m.clay(k=0.045, detail=128, tris=6400, joint=0.016)
    b = Build(m, c)
    dress = top or mat
    c.ball(torso, (0, 0.36, -0.01), (0.108 * plump * hips, 0.1, 0.1 * plump), bottoms or mat)
    c.limb(torso, (0, 0.42, 0.0), (0, 0.57, 0.0), 0.102 * plump, 0.082, dress, k=0.05)
    c.ball(torso, (0, 0.58, 0.005), (shoulders * 1.06, 0.062, 0.072), dress, k=0.04)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * shoulders, 0.6, 0.0), body)
        elbow, wrist = (s * (shoulders + 0.052), 0.475, -0.012), (s * (shoulders + 0.062), 0.365, 0.035)
        a = m.clay(k=0.02, detail=60, tris=1100, joint=0.012)
        a.limb(arm, (s * shoulders, 0.6, 0.0), elbow, arm_r[0], arm_r[0] * 0.86, sleeve or mat)
        if sleeve:  # The cuff ends short of the wrist.
            cuff = vec(elbow) * 0.18 + vec(wrist) * 0.82
            a.limb(arm, elbow, tuple(cuff), arm_r[0] * 0.95, arm_r[0] * 0.88, sleeve)
            a.bumps.append(lambda p: 0.005 * noise(p * vec((1, 0.7, 1)), 18, 8, 3, True))
        a.limb(arm, elbow, wrist, arm_r[0] * (0.6 if sleeve else 0.86), arm_r[1], hand or mat)
        a.ball(arm, (s * (shoulders + 0.064), 0.342, 0.042), (size * 0.8, size * 1.0, size * 0.62), hand or mat, k=0.012)
        for i in range(4):  # Fingers, half curled.
            side = (i - 1.5) * size * 0.4
            a.limb(arm, (s * (shoulders + 0.064) + side, 0.33, 0.046), (s * (shoulders + 0.064) + side * 1.1, 0.33 - size * 0.95, 0.062), size * 0.25, size * 0.2, hand or mat, k=0.006)
        a.limb(arm, (s * (shoulders + 0.064 - size * 0.016), 0.35, 0.055), (s * (shoulders + 0.064) - s * size * 0.8, 0.325, 0.075), size * 0.25, size * 0.2, hand or mat, k=0.006)
        m.comb(arm, (s * 0.1, -1, 0.05))
        g = m.bone(f"leg{t}", (s * 0.062, 0.33, 0.0), body)
        knee, ankle = (s * 0.078, 0.19, 0.035), (s * 0.074, 0.055, -0.012)
        c.limb(g, (s * 0.062, 0.33, 0.0), knee, leg_r[0] * plump, leg_r[0] * 0.8, bottoms or mat, k=0.03)
        c.limb(g, knee, ankle, leg_r[0] * 0.8, leg_r[1], bottoms or mat, k=0.02)
        if shod:
            boot = m.clay(k=0.014, detail=64, tris=1000, joint=0.008)
            boot.limb(g, (s * 0.074, 0.13, 0.0), (s * 0.076, 0.045, -0.01), leg_r[1] * 1.3, leg_r[1] * 1.16, shod)
            boot.ball(g, (s * 0.079, 0.035, 0.038), (foot_size * 0.9, 0.034, foot_size * 1.45), shod)
            boot.cut(lambda p: p[:, 1] - 0.012, 0.003)
            m.solid(g, Mat("#2a221c", rough=0.8, fuzz=0, stuff="leather"), sphere((foot_size * 0.94, 0.014, foot_size * 1.62), 16).moved((s * 0.079, 0.0085, 0.028)))
            m.comb(g, (0, -1, -0.1))
            continue
        c.limb(g, (s * 0.074, 0.03, -0.012), (s * 0.078, 0.022, 0.03), leg_r[1] * 0.95, foot_size * 0.62, foot or mat, k=0.012)
        paw(c, g, (s * 0.078, 0, 0.028), foot_size, foot or mat, claws=claws, model=m, long=foot_long, turn_=s * 6)
        m.comb(g, (0, -1, -0.1))
    if under:
        c.patch(lambda p: d_ball(p, (0, 0.46, 0.115), (0.052 * plump, 0.17, 0.075)) + 0.014 * noise(p, 14, 4), under, on=torso)
    m.comb(torso, (0, -1, -0.1))
    return b


def feathers(m: Model, bone: str, roots: np.ndarray, ways: np.ndarray, long: np.ndarray, wide: float, mats: Sequence[Mat], face: np.ndarray, bend: float = 0.12, tone: float = 0.1, steps: int = 6, seed: int = 1) -> None:
    """Flight feathers: long, slightly curved vanes with a quill down the middle. `face` is which way their upper side looks."""
    r = np.random.default_rng(seed)
    n = len(roots)
    y = unit(ways)
    x = unit(np.cross(y, face))
    z = np.cross(x, y)
    t = np.linspace(0, 1, steps + 1)
    w = wide * np.sin(np.clip(0.16 + 0.8 * t, 0, 1) ** 0.75 * np.pi) ** 0.55
    w[-1] *= 0.25
    groups: dict[int, list[int]] = {}
    for i in range(n):
        groups.setdefault(i % len(mats), []).append(i)
    for g, who in groups.items():
        vs, ns, fs, ts = [], [], [], []
        for i in who:
            base = sum(len(q) for q in vs)
            mid = roots[i] + y[i] * (t * long[i])[:, None] - z[i] * (bend * long[i] * t**2)[:, None]
            shade = 1 + r.normal(0, tone)
            for u, lift, dark in ((-1, 0.0, 1.0), (-0.12, 0.05, 1.0), (0, 0.08, 1.5), (0.12, 0.05, 1.0), (1, 0.0, 1.0)):
                vs.append(mid + x[i] * (w * u)[:, None] + z[i] * (w * lift)[:, None])
                ns.append(np.tile(unit(z[i] + x[i] * u * 0.35), (steps + 1, 1)))
                ts.append(np.clip((shade * dark * (0.86 + 0.2 * t))[:, None] * np.ones(3), 0, 2))
            k = steps + 1
            fs += [(base + a * k + j, base + (a + 1) * k + j, base + a * k + j + 1) for a in range(4) for j in range(steps)]
            fs += [(base + a * k + j + 1, base + (a + 1) * k + j, base + (a + 1) * k + j + 1) for a in range(4) for j in range(steps)]
        m.solid(bone, mats[g], Solid(np.vstack(vs).astype(F), np.vstack(ns).astype(F), np.asarray(fs), np.vstack(ts).astype(F)))


def bird(name: str, mat: Mat, *, body: Vec = (0.15, 0.17, 0.22), body_at: Vec = (0, 0.38, 0), lean: float = 24, breast: Mat | None = None, neck: tuple[float, float] = (0.085, 0.06), head_at: Vec = (0, 0.74, 0.14), skull: float = 0.085, wing: Sequence[Mat] | None = None, wing_long: float = 0.34, legs: Mat | None = None, leg_r: float = 0.012, thigh: Mat | None = None, hood: Mat | None = None, stance: float = 0.55, toe: float = 0.075, yaw: float = 40, webbed: bool = False, cover: Mat | None = None) -> Build:
    """A bird on two feet: an egg-shaped body tipped forwards, a neck, folded wings with real flight feathers, and scaly legs."""
    m = Model(name, yaw=yaw)
    x, y, z = body_at
    trunk = m.bone("body", (0, y, 0))
    torso = m.bone("torso", (0, y - 0.05, 0), trunk)
    m.bone("head", ((0 + head_at[0]) / 2, y + body[1] * 0.75, z + body[2] * 0.55), trunk)
    c = m.clay(k=0.06, detail=116, tris=5600, joint=0.02)
    b = Build(m, c)
    way = turn((-lean, 0, 0))
    c.ball(torso, body_at, body, mat, (-lean, 0, 0))
    c.ball(torso, vec(body_at) + way @ vec((0, 0.0, body[2] * 0.52)), (body[0] * 0.92, body[1] * 0.9, body[2] * 0.62), breast or mat, k=0.08)
    c.ball(torso, vec(body_at) + way @ vec((0, body[1] * 0.12, -body[2] * 0.85)), (body[0] * 0.55, body[1] * 0.5, body[2] * 0.6), mat, k=0.08)
    root = vec(body_at) + way @ vec((0, body[1] * 0.42, body[2] * 0.62))
    b.skull, b.tilt = vec(head_at), np.eye(3, dtype=F)
    c.tube(["torso", "head"], [tuple(root), tuple((root + vec(head_at)) / 2 + vec((0, 0, -0.012))), head_at], [neck[0], (neck[0] + neck[1]) / 2, neck[1]], hood or mat, 10, k=0.05)
    c.ball("head", head_at, (skull * 0.92, skull * 0.95, skull * 1.1), hood or mat, k=0.03)
    for s, t in LR:
        w = m.bone(f"wing{t}", tuple(vec(body_at) + way @ vec((s * body[0] * 0.86, body[1] * 0.4, body[2] * 0.42))), trunk)
        # The shoulder of the wing is a smooth pad of small feathers, and the long ones fan out from under it.
        pad = m.clay(k=0.03, detail=60, tris=900, joint=0.01)
        pad.ball(w, vec(body_at) + way @ vec((s * body[0] * 0.95, body[1] * 0.16, body[2] * 0.18)), (0.026, body[1] * 0.56, body[2] * 0.56), cover or mat, (-lean, s * -5, s * 6))
        n = 11
        u = np.linspace(0, 1, n)
        starts = np.stack([vec(body_at) + way @ vec((s * body[0] * (0.99 + 0.02 * q), body[1] * (0.5 - 0.85 * q), body[2] * (0.24 - 0.12 * q))) + vec((s * 0.008 * (1 - q), 0, 0)) for q in u])
        dirs = np.stack([way @ vec((s * -0.05, -0.16 - 0.2 * q, -1)) for q in u])
        sizes = wing_long * (1.0 - 0.36 * u)
        feathers(m, w, starts, dirs, sizes, wing_long * 0.085, list(wing or [mat]), np.tile(vec((s, 0.35, 0)), (n, 1)), 0.05, seed=3)
        starts2 = np.stack([vec(body_at) + way @ vec((s * body[0] * 1.06, body[1] * (0.46 - 0.8 * q), body[2] * 0.36)) for q in u])
        feathers(m, w, starts2, dirs, sizes * 0.5, wing_long * 0.075, [quill((cover or mat).hex)], np.tile(vec((s, 0.4, 0)), (n, 1)), 0.05, seed=5)
        m.comb(w, tuple(way @ vec((0, -0.2, -1))))
        g = m.bone(f"leg{t}", (s * body[0] * stance, y - body[1] * 0.6, z + 0.01), trunk)
        lx, hock = s * body[0] * stance, max(0.09, (y - body[1]) * 0.62)
        c.limb(g, (lx, y - body[1] * 0.55, z + 0.015), (lx, hock + 0.03, z - 0.02), body[0] * 0.36, leg_r * 1.5, thigh or mat, k=0.03)
        if legs:
            shin = [(lx, hock + 0.05, z - 0.018), (lx, hock, z - 0.024), (lx, 0.02, z + 0.008)]
            m.solid(g, legs, rod(shin, [leg_r * 1.15, leg_r * 1.25, leg_r], 9, 6, smooth=False))
            toes = [(-32, 1.0), (0, 1.16), (32, 1.0), (180, 0.62)]
            tips = []
            for deg, share in toes:
                a = math.radians(deg)
                d = vec((math.sin(a), 0, math.cos(a)))
                base = vec((lx, 0.012, z + 0.008))
                tip = base + d * toe * share
                tips.append(tip)
                m.solid(g, legs, rod([base + UP * 0.006, base + d * toe * share * 0.5 + UP * 0.007, tip], [leg_r * 0.95, leg_r * 0.82, leg_r * 0.6], 7, 6))
                m.solid(g, CLAW, rod([tip, tip + d * leg_r * 1.4 - UP * 0.004], [leg_r * 0.5, 0.001], 5, 3))
            if webbed:
                base = vec((lx, 0.01, z + 0.0))
                for p, q in ((tips[0], tips[1]), (tips[1], tips[2])):
                    mid = (p + q) / 2 * 0.92 + base * 0.08
                    v = np.stack([base, p, mid, q]) + vec((0, 0.004, 0))
                    m.solid(g, legs, Solid(v.astype(F), np.tile(UP, (4, 1)).astype(F), np.array([(0, 1, 2), (0, 2, 3)])))
    m.comb(torso, tuple(way @ vec((0, -0.12, -1))))
    m.comb("body", tuple(way @ vec((0, -0.12, -1))))
    m.comb("head", lambda p: p - vec(head_at) + vec((0, 0.02, -0.12)) + (vec(head_at)[1] - p[:, 1:2]) * vec((0, -2.0, -0.6)))
    return b


def beak(b: Build, long: float, high: float, wide: float, mat: Mat, *, y: float = -0.01, hook: float = 0.3, flat: float = 0.0, open_: float = 26, clay_: Clay | None = None) -> None:
    """Two halves on two bones, so that it can open. `flat` widens the tip, for ducks."""
    m = b.m
    p, _ = b.c.hit(b.on_head(0, y, 1), (0, 0, -1))
    p = p - vec((0, 0, 0.012))
    for half, s in (("beakU", 1), ("beakD", -1)):
        bone = m.bone(half, tuple(p), "head")
        c = m.clay(k=0.006, detail=60, tris=620, joint=0.004)
        for i in range(7):
            t = i / 6
            w = wide * ((1 - t) ** 0.8 * (1 - flat) + flat * (0.62 + 0.38 * math.sin(t * 2.7)))
            h = high * (1 - t) ** 0.75 * (0.62 if s < 0 else 1) + high * 0.1 + flat * high * 0.12
            drop = -hook * high * t**3 if s > 0 else -0.08 * high * t
            reach = long * t * (0.88 if s < 0 else 1)
            c.ball(bone, tuple(p + vec((0, drop, reach))), (max(w, 0.0025), max(h, 0.0025), long / 7), mat, k=0.012)
        c.cut((lambda q: q[:, 1] - p[1] + hook * high * 0.8 * np.clip((q[:, 2] - p[2]) / long, 0, 1) ** 3) if s > 0 else (lambda q: p[1] - 0.0015 - q[:, 1] - hook * high * 0.6 * np.clip((q[:, 2] - p[2]) / long, 0, 1) ** 3), 0.002)
    inside = Mat("#7c3430", rough=0.4, fuzz=0, stuff="skin")
    m.solid("beakD", inside, sphere((wide * 0.6, high * 0.1, long * 0.52), 10).moved(p + vec((0, -0.002, long * 0.3))))
    for s in (-1, 1):
        m.solid("beakU", DARK_SKIN, sphere((wide * 0.1, high * 0.12, long * 0.06), 6).moved(p + vec((s * wide * 0.72, high * 0.42, long * 0.22))))
    b.c.trim(tuple(p), max(wide, high) * 1.6, 0.25, 0.03)
    if open_:
        m.pose("b", beakU=(-open_ * 0.4, 0, 0), beakD=(open_, 0, 0))


def crow_out(m: Model, wings: float = 70, up: float = -16) -> None:
    """Calls out with its head up and its wings spread."""
    m.pose("b", head=(up, 0, 0), wingL=(-14, 0, wings), wingR=(-14, 0, -wings))


def curl(m: Model, which: str = "b", side: float = 8, drop: float = 0.4, ahead: float = 0.15, flat: float = 0.56) -> None:
    """Down on its tummy with its chin on its paws. For anybody made with `sitter`."""
    m.pose(which, torso=dict(s=(1.16, flat, 1.22)), head=dict(t=(0, -drop, ahead), r=(12, 0, side)))
    for s, t in LR:
        m.pose(which, **{f"arm{t}": dict(t=(s * 0.03, -0.3, 0.05), r=(-76, s * 12, 0)), f"leg{t}": dict(t=(s * 0.02, -0.015, 0.02), r=(0, s * 14, 0))})
        if f"ear{t}" in m.bones:
            m.pose(which, **{f"ear{t}": (-8, 0, s * -14)})
    if "tail1" in m.bones:
        m.pose(which, tail1=(0, 58, -6), **({"tail2": (0, 50, 0)} if "tail2" in m.bones else {}))


def spines(m: Model, bone: str, c: Clay, count: int, long: float, wide: float, mats: Sequence[Mat], where, seed: int = 1, lean: float = 0.7) -> None:
    """Stiff quills, dark in the middle and pale at both ends. `where` says which places they may grow."""
    r = np.random.default_rng(seed)
    low, high = c.bounds()
    mid, half = (low + high) / 2, (high - low) / 2
    way = unit(r.normal(size=(count * 4, 3)))
    try_ = mid + way * float(half.max()) * 1.7
    at, n = [], []
    for o, d in zip(try_, -way):
        try:
            p, q = c.hit(o, d)
        except ValueError:
            continue
        if where(p):
            at.append(p)
            n.append(q)
        if len(at) >= count:
            break
    p, q = np.asarray(at), np.asarray(n)
    d = unit(q + vec((0, 0.1, -lean)) + r.normal(0, 0.16, q.shape))
    x = unit(np.cross(d, vec((0.3, 1, 0.2))))
    z = np.cross(d, x)
    size = long * r.uniform(0.75, 1.15, len(p))
    rows, tone, normals = [], [], []
    for t, w, k in ((0, 1.0, 1.3), (0.3, 1.0, 0.42), (0.78, 0.7, 0.5), (1, 0.0, 1.8)):
        for a in range(3):
            o = x * math.cos(a * 2.094) + z * math.sin(a * 2.094)
            rows.append(p + d * (size * t)[:, None] + o * wide * w)
            normals.append(unit(o + d * 0.2))
            tone.append(np.full((len(p), 3), k) * r.uniform(0.85, 1.15, (len(p), 1)))
    v, n3, k3 = (np.stack(s, axis=1).reshape(-1, 3).astype(F) for s in (rows, normals, tone))
    f = [(i * 3 + a, i * 3 + (a + 1) % 3, i * 3 + a + 3) for i in range(3) for a in range(3)] + [(i * 3 + (a + 1) % 3, i * 3 + (a + 1) % 3 + 3, i * 3 + a + 3) for i in range(3) for a in range(3)]
    m.solid(bone, mats[0], Solid(v, n3, (np.asarray(f)[None] + (np.arange(len(p)) * 12)[:, None, None]).reshape(-1, 3), k3))


# --- fins, flippers and membranes ----------------------------------------------------------------


def fin(m: Model, bone: str, base: Sequence[Vec], edge: Sequence[Vec], mat: Mat, *, rays: int = 14, ripple: float = 0.004, frill: float = 0.0, dark: float = 0.72, rim: Mat | None = None, rim_at: float = 0.88, ragged: float = 0.0, seed: int = 1, rows: int = 9) -> None:
    """A thin web of skin stretched over fine rays, from a line on the body out to a free edge."""
    n = rays * 4
    u = np.linspace(0, 1, n + 1)
    a, e = curve(base, n), curve(edge, n)
    g = np.random.default_rng(seed)
    out = e - a
    e = a + out * (1 + ragged * (np.cos(u * rays * 2 * np.pi)[:, None] * 0.5 - g.random((n + 1, 1)) * 0.3))
    t = np.linspace(0, 1, rows + 1)
    p = a[:, None] + (e - a)[:, None] * t[None, :, None]
    du, dv = np.gradient(p, axis=0), np.gradient(p, axis=1)
    normal = unit(np.cross(du, dv))
    wave = np.cos(u * rays * 2 * np.pi)[:, None]
    p = p + normal * (ripple * wave * np.clip(t * 2.5, 0, 1) + frill * np.sin(u * rays * 1.7 + 1)[:, None] * t**2)[..., None]
    normal = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
    tone = 1 - (1 - dark) * np.clip(wave * 1.6 - 0.6, 0, 1) * (1 - 0.35 * t)
    f = _grid(n, rows)
    if rim:
        share = rim_at if np.isscalar(rim_at) else np.interp(u, np.linspace(0, 1, len(rim_at)), rim_at)[:, None]  # type: ignore[arg-type]
        out_ = ((np.broadcast_to(t, tone.shape) + 0.02 * wave) > share).ravel()
        edge_ = out_[f].all(axis=1)
        m.solid(bone, rim, Solid(p.reshape(-1, 3).astype(F), normal.reshape(-1, 3).astype(F), f[edge_], (tone.ravel()[:, None] * np.ones(3)).astype(F)))
        f = f[~edge_]
    m.solid(bone, mat, Solid(p.reshape(-1, 3).astype(F), normal.reshape(-1, 3).astype(F), f, (tone.ravel()[:, None] * np.ones(3)).astype(F)))


def scutes(centres: np.ndarray, p0: np.ndarray, way: np.ndarray, size: Vec) -> Callable[[np.ndarray], tuple[np.ndarray, np.ndarray]]:
    """Which horny plate each point of a shell belongs to: how far it is from the middle of that plate, and from the seam."""
    c = unit(np.asarray(centres, dtype=F))

    def plates(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        q = unit(((p - p0) @ way) / vec(size))
        near = np.sort(np.arccos(np.clip(q @ c.T, -1, 1)), axis=1)
        return near[:, 0], near[:, 1] - near[:, 0]

    return plates


# --- horns, spikes, teeth and toes ---------------------------------------------------------------


def tusk(m: Model, bone: str, path: Sequence[Vec], r: float, mat: Mat, *, tip: float = 0.6, root: float = 1.0, seg: int = 10, steps: int = 12, rings_: float = 0.0, r1: float = 0.0012) -> None:
    """A horn, a tusk or a spike: thick where it grows from, and darker or paler towards its point."""
    s = rod([tuple(vec(p)) for p in path], [r * (1 - t) ** 0.85 + r1 for t in np.linspace(0, 1, 6)], seg, steps)
    a, z = vec(path[0]), vec(path[-1])
    t = np.clip(((s.v - a) @ (z - a)) / float((z - a) @ (z - a)), 0, 1)
    tone = root + (tip - root) * t
    if rings_:
        tone = tone * (1 - 0.3 * np.clip(np.sin(t * rings_ * 6.283), 0, 1) * (1 - t))
    m.solid(bone, mat, Solid(s.v, s.n, s.f, (tone[:, None] * np.ones(3)).astype(F)))


def row_of_teeth(b: Build, spots: Sequence[tuple[float, float, float]], long: float, *, bone: str = "head", up: int = -1, lean: float = 0.0) -> None:
    """Small teeth down both sides of a mouth. The places are measured from the middle of the skull."""
    line = curve(spots, len(spots) * 4)
    n = len(line)
    for s, _ in LR:
        for i, (x, y, z) in enumerate(line):
            h = long * (0.75 + 0.35 * math.sin(i * 2.1)) * (1 - 0.35 * i / n)
            p, q = b.on_head(s * x, y, z), b.on_head(s * (x + lean), y + up * h, z - h * 0.18)
            b.m.solid(bone, IVORY, rod([p, (p * 0.45 + q * 0.55), q], [h * 0.24, h * 0.18, 0.0006], 6, 3))


def straw(m: Model, bone: str, count: int, at: Callable[[np.random.Generator], tuple[np.ndarray, np.ndarray]], long: float, mat: Mat, seed: int = 1, thick: float = 0.0028) -> None:
    """Loose stalks. `at` gives the middle of each one and the way it points."""
    g = np.random.default_rng(seed)
    for _ in range(count):
        p, d = at(g)
        d = unit(d) * long * g.uniform(0.5, 1.0)
        bend = g.normal(0, 0.12, 3).astype(F) * long
        r = thick * g.uniform(0.7, 1.2)
        m.solid(bone, mat, rod([p - d / 2, p + bend, p + d / 2], [r, r, r * 0.6], 4, 3).toned(float(g.uniform(0.6, 1.3))))
