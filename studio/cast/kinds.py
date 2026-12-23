"""Body plans. Most of the cast is one of these with its own colours, ears and habits.

Every plan hangs its parts on the same bones, which is how the app knows what to wag, flap or walk with:
`body` carries everything, `torso` breathes, `head` looks about, and then arms, legs, wings, ears and tail.
"""
from __future__ import annotations

from dataclasses import dataclass

from clay import *  # noqa: F403


@dataclass
class Build:
    """A model part way through being made."""

    m: Model
    c: Clay
    face_at: Vec = (0, 0.66, 0.06)
    #: Whether the tail is a separate piece, for animals whose tail rests against them.
    apart: bool = False

    def face(self, eyes: tuple | dict, cheeks: tuple | None, mouth: tuple | None, look: tuple[str, str], bone: str = "head") -> Model:
        """`eyes` is (x, y, r), `cheeks` is (x, y, r), `mouth` is (y, width). All measured from the middle of the face."""
        f = Face(self.m, self.c, bone, self.face_at)
        if isinstance(eyes, dict):
            f.eyes(**eyes)
        else:
            f.eyes(*eyes)
        if cheeks:
            f.cheeks(*cheeks)
        if mouth:
            f.mouth(mouth[0], mouth[1], **(mouth[2] if len(mouth) > 2 else {}))
        f.look(*look)
        return self.m


def pointed_ear(c: Clay, bone: str, s: int, at: Vec, w: float, h: float, mat: Mat, inner: Mat | None, tilt: float = -16, tip: Mat | None = None, thick: float = 0.028, lean: float = -8) -> None:
    outline = blob([(-w, -0.02), (-w * 0.72, h * 0.5), (0, h), (w * 0.72, h * 0.5), (w, -0.02), (0, -0.05)], 26)
    rot = (lean, s * 14, s * tilt)
    c.slab(bone, at, outline, thick, mat, rot, k=0.03)
    if inner:
        front = vec(at) + turn(rot) @ vec((0, h * 0.06, thick))
        c.patch(lambda p: d_slab(p, front, outline * 0.62, thick * 0.95, 0.004, rot), inner, on=bone)
    if tip:
        far = vec(at) + turn(rot) @ vec((0, h, 0))
        c.spot(far, h * 0.42, tip, on=bone)


def round_ear(c: Clay, bone: str, s: int, at: Vec, r: float, mat: Mat, inner: Mat | None, thick: float = 0.04) -> None:
    c.ball(bone, at, (r, r, thick), mat, rot=(0, s * 12, 0), k=0.03)
    if inner:
        c.spot(vec(at) + vec((0, 0, thick * 0.9)), (r * 0.62, r * 0.62, thick * 0.8), inner, on=bone)


def long_ear(c: Clay, bone: str, s: int, at: Vec, w: float, h: float, mat: Mat, inner: Mat | None, tilt: float = -10, lean: float = -6) -> None:
    rot = (lean, s * 10, s * tilt)
    middle = vec(at) + turn(rot) @ vec((0, h / 2, 0))
    c.ball(bone, middle, (w, h * 0.6, w * 0.52), mat, rot, k=0.03)
    if inner:
        c.spot(middle + turn(rot) @ vec((0, 0, w * 0.5)), (w * 0.55, h * 0.45, w * 0.42), inner, rot, on=bone)


def floppy_ear(c: Clay, bone: str, s: int, at: Vec, w: float, h: float, mat: Mat) -> None:
    c.ball(bone, vec(at) + vec((s * w * 0.35, -h * 0.42, 0.01)), (w * 0.62, h * 0.62, w * 0.42), mat, (0, s * 20, s * 14), k=0.035)


def add_ears(b: Build, head: str, style: str, mat: Mat, inner: Mat | None, at: Vec, size: tuple[float, float], tip: Mat | None = None, tilt: float | None = None) -> None:
    for s, t in LR:
        spot = (s * at[0], at[1], at[2])
        ear = b.m.bone(f"ear{t}", spot, head)
        if style == "pointed":
            pointed_ear(b.c, ear, s, spot, size[0], size[1], mat, inner, -16 if tilt is None else tilt, tip)
        elif style == "round":
            round_ear(b.c, ear, s, spot, size[0], mat, inner)
        elif style == "long":
            long_ear(b.c, ear, s, spot, size[0], size[1], mat, inner, -10 if tilt is None else tilt)
        elif style == "floppy":
            floppy_ear(b.c, ear, s, spot, size[0], size[1], mat)
        elif style == "side":  # Cows and sheep hold theirs straight out.
            c = vec(spot) + vec((s * size[0] * 0.75, 0, 0))
            b.c.ball(ear, c, (size[0], size[1], size[1] * 0.7), mat, (0, 0, s * -14), k=0.03)
            if inner:
                b.c.spot(c + vec((s * 0.004, -0.004, size[1] * 0.7)), (size[0] * 0.66, size[1] * 0.55, size[1] * 0.55), inner, (0, 0, s * -14), on=ear)


def add_tail(b: Build, points: list, r: list[float], mat: Mat | list[Mat], parent: str = "body", k: float = 0.03, steps: int = 16) -> list[str]:
    path = curve(points, 2)
    tail = [b.m.bone("tail1", path[0], parent)]
    tail.append(b.m.bone("tail2", path[1], tail[0]))
    clay_ = b.m.clay(k=k, detail=72, tris=1300, joint=0.04) if b.apart else b.c
    clay_.tube(tail, points, r, mat, steps, k)
    return tail


def nose(b: Build, at: Vec, r: float | Vec, mat: Mat = INK, bone: str = "head") -> None:
    p, n = b.c.hit((at[0], at[1], at[2] + 1), (0, 0, -1))
    size = radii(r)
    b.m.solid(bone, mat, sphere(size, 14).moved(p + n * size[2] * 0.25, facing(n)))
    b.m.solid(bone, SHINE, sphere(size * 0.24, 6).moved(p + n * size[2] * 1.05 + vec((-size[0] * 0.3, size[1] * 0.42, 0)), facing(n)))


def whiskers(b: Build, at: Vec, length: float, mat: Mat, bone: str = "head") -> None:
    for s, _ in LR:
        for tilt in (-8, 8):
            y = at[1] + tilt * 0.0014
            p, n = b.c.hit((s * at[0], y, at[2] + 1), (0, 0, -1))
            end = p + vec((s * length, tilt * 0.0035, -length * 0.18))
            b.m.solid(bone, mat, rod([p, (p + end) / 2 + vec((0, 0.006, 0.004)), end], [0.0045, 0.0045, 0.002], 5, 6))


def sitter(name: str, coat: Mat, belly: Mat | None = None, *, paw: Mat | None = None, head: Vec = (0.235, 0.205, 0.195), plump: float = 1.0, muzzle: Vec | None = (0.1, 0.07, 0.075), muzzle_mat: Mat | None = None, muzzle_at: Vec = (0, -0.06, 0.17), yaw: float = 24, k: float = 0.055) -> Build:
    """An animal sitting on its haunches, looking at the reader."""
    m = Model(name, yaw=yaw)
    body = m.bone("body", (0, 0.06, 0))
    torso = m.bone("torso", (0, 0.12, 0), body)
    top = m.bone("head", (0, 0.5, 0.04), body)
    c = m.clay(k=k, joint=0.016)
    c.ball(torso, (0, 0.23, -0.03), (0.2 * plump, 0.215, 0.19 * plump), coat)
    c.ball(torso, (0, 0.4, 0.02), (0.145 * plump, 0.15, 0.135), coat, k=0.08)
    c.ball(top, (0, 0.67, 0.06), head, coat, k=0.04)
    if muzzle:
        c.ball(top, vec((0, 0.67, 0.06)) + vec(muzzle_at), muzzle, muzzle_mat or belly or coat, k=0.03)
    for s, t in LR:
        arm = m.bone(f"arm{t}", (s * 0.095, 0.36, 0.09), body)
        # Front legs are separate pieces, so that a lifted paw does not pull at the tummy.
        front = m.clay(k=0.015, detail=46, tris=620, joint=0.01)
        front.limb(arm, (s * 0.095, 0.36, 0.085), (s * 0.095, 0.07, 0.17), 0.064, 0.055, coat)
        front.ball(arm, (s * 0.095, 0.045, 0.185), (0.062, 0.045, 0.075), paw or coat)
        leg = m.bone(f"leg{t}", (s * 0.17, 0.12, 0.0), body)
        c.ball(leg, (s * 0.185, 0.135, 0.03), (0.095, 0.125, 0.145), coat, k=0.035)
        c.ball(leg, (s * 0.2, 0.042, 0.165), (0.068, 0.045, 0.1), paw or coat, k=0.015)
    if belly:
        c.spot((0, 0.33, 0.15), (0.105 * plump, 0.2, 0.12), belly, on=torso)
    return Build(m, c, (0, 0.67, 0.06), apart=True)


#: Down on its tummy with its chin on its paws.
def curl(m: Model, which: str = "b", side: float = 8, drop: float = 0.345) -> None:
    m.pose(which, torso=dict(s=(1.18, 0.74, 1.22)), head=dict(t=(0, -drop, 0.17), r=(8, 0, side)))
    for s, t in LR:
        m.pose(which, **{f"arm{t}": dict(t=(s * 0.045, -0.29, 0.03), r=(-58, s * 14, 0)), f"leg{t}": dict(t=(s * 0.02, -0.01, 0.02), r=(0, s * 14, 0))})
    if "tail1" in m.bones:
        m.pose(which, tail1=(0, 62, -10), **({"tail2": (0, 54, 0)} if "tail2" in m.bones else {}))


def quad(name: str, coat: Mat, *, body: Vec = (0.21, 0.2, 0.28), high: float = 0.4, leg: tuple[float, float, float] = (0.13, 0.155, 0.08), head_at: Vec = (0, 0.7, 0.26), head: Vec = (0.21, 0.19, 0.18), foot: Mat | None = None, belly: Mat | None = None, neck: tuple[float, float] | None = None, yaw: float = 28, k: float = 0.06, toes: float = 1.0) -> Build:
    """An animal standing on four legs. `leg` is how far apart they are, sideways and lengthways, and how thick."""
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, high - 0.04, 0))
    torso = m.bone("torso", (0, high - 0.1, 0), trunk)
    top = m.bone("head", (0, (high + head_at[1]) / 2 + 0.03, head_at[2] - 0.05), trunk)
    c = m.clay(k=k)
    c.ball(torso, (0, high, 0), body, coat)
    c.ball(top, head_at, head, coat, k=0.045)
    if neck:
        c.limb(top, (0, high + body[1] * 0.35, body[2] * 0.55), vec(head_at) - vec((0, head[1] * 0.4, 0.02)), neck[0], neck[1], coat, k=0.06)
    wide, long, thick = leg
    for s, t in LR:
        for z, n in ((long, "F"), (-long, "B")):
            b = m.bone(f"leg{n}{t}", (s * wide, high - 0.1, z), trunk)
            c.limb(b, (s * wide, high - 0.1, z), (s * wide, thick * 0.9, z), thick * 1.08, thick * 0.94, coat, k=0.05)
            if foot:
                c.disc(b, (s * wide, 0.036, z), thick * 1.06, 0.036, 0.022, foot, k=0.01)
            else:
                c.ball(b, (s * wide, thick * 0.55, z + thick * 0.25 * toes), (thick * 1.05, thick * 0.56, thick * (1 + 0.25 * toes)), coat, k=0.02)
    if belly:
        c.spot((0, high - body[1] * 0.75, 0.02), (body[0] * 0.8, body[1] * 0.75, body[2] * 1.15), belly, on=torso)
    return Build(m, c, head_at)


def stander(name: str, coat: Mat, belly: Mat | None = None, *, head: Vec = (0.215, 0.19, 0.185), head_y: float = 0.68, body: Vec = (0.155, 0.19, 0.135), arm: Mat | None = None, leg: Mat | None = None, hand: Mat | None = None, foot: Mat | None = None, muzzle: Vec | None = (0.1, 0.07, 0.08), muzzle_mat: Mat | None = None, muzzle_at: Vec = (0, -0.055, 0.155), yaw: float = 22, limb: float = 0.05, shirt: Mat | None = None, k: float = 0.05) -> Build:
    """Somebody standing on two legs, with their arms by their sides."""
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), trunk)
    top = m.bone("head", (0, head_y - 0.17, 0.0), trunk)
    c = m.clay(k=k)
    c.ball(torso, (0, 0.32, 0), body, shirt or coat)
    c.ball(top, (0, head_y, 0.03), head, coat, k=0.035)
    if muzzle:
        c.ball(top, vec((0, head_y, 0.03)) + vec(muzzle_at), muzzle, muzzle_mat or belly or coat, k=0.03)
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * body[0] * 0.8, 0.43, 0.0), trunk)
        c.limb(a, (s * body[0] * 0.8, 0.43, 0.0), (s * (body[0] + 0.09), 0.29, 0.045), limb, limb * 0.92, arm or shirt or coat, k=0.025)
        c.ball(a, (s * (body[0] + 0.105), 0.268, 0.052), limb * 1.08, hand or coat, k=0.012)
        b = m.bone(f"leg{t}", (s * 0.082, 0.2, 0.0), trunk)
        c.limb(b, (s * 0.082, 0.2, 0.0), (s * 0.088, 0.07, 0.0), limb * 1.35, limb * 1.15, leg or coat, k=0.03)
        c.ball(b, (s * 0.092, 0.042, 0.035), (limb * 1.28, 0.043, limb * 1.85), foot or coat, k=0.012)
    if belly:
        c.spot((0, 0.31, body[2]), (body[0] * 0.66, body[1] * 0.8, body[2] * 0.9), belly, on=torso)
    return Build(m, c, (0, head_y, 0.03), apart=True)


def cheer(m: Model, which: str = "b", lift: float = 92) -> None:
    """Both arms in the air."""
    m.pose(which, armL=(0, 0, lift), armR=(0, 0, -lift), head=(-10, 0, 0))


def bird(name: str, coat: Mat, belly: Mat | None = None, *, body: Vec = (0.24, 0.25, 0.23), body_at: Vec = (0, 0.33, 0), head: Vec | float = 0.2, head_at: Vec = (0, 0.68, 0.05), wing: Mat | None = None, wing_size: tuple[float, float] = (0.13, 0.3), beak: Mat, beak_size: tuple[float, float, float] = (0.05, 0.035, 0.09), beak_at: Vec = (0, -0.02, 0.0), feet: Mat | None = None, legs: float = 0.09, tail: Mat | None = None, yaw: float = 32, k: float = 0.07, neck: float | None = None) -> Build:
    """A plump bird on two feet with its wings folded."""
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, body_at[1] - 0.05, 0))
    torso = m.bone("torso", (0, body_at[1] - 0.1, 0), trunk)
    top = m.bone("head", (0, (body_at[1] + head_at[1]) / 2 + 0.03, head_at[2] * 0.6), trunk)
    c = m.clay(k=k)
    c.ball(torso, body_at, body, coat)
    c.ball(top, head_at, head, coat, k=0.06)
    if neck:
        c.limb(top, vec(body_at) + vec((0, body[1] * 0.5, body[2] * 0.25)), head_at, neck * 1.25, neck, coat, k=0.06)
    r = radii(head)
    w, h = wing_size
    for s, t in LR:
        b = m.bone(f"wing{t}", (s * body[0] * 0.86, body_at[1] + body[1] * 0.42, -0.01), trunk)
        middle = (s * (body[0] * 0.98), body_at[1] - body[1] * 0.02, -body[2] * 0.12)
        c.ball(b, middle, (0.042, h * 0.56, w), wing or coat, (24, 0, s * 10), k=0.02)
        foot = m.bone(f"leg{t}", (s * body[0] * 0.42, body_at[1] - body[1] * 0.75, 0.0), trunk)
        if feet:
            x, up = s * body[0] * 0.42, body_at[1] - body[1] * 0.8
            m.solid(foot, feet, rod([(x, up, 0), (x, 0.03, 0.0)], 0.018, 8, 2))
            for toe in (-24, 0, 24):
                a = math.radians(toe)
                m.solid(foot, feet, rod([(x, 0.02, -0.005), (x + math.sin(a) * 0.05, 0.022, 0.05), (x + math.sin(a) * 0.085, 0.016, 0.085)], [0.017, 0.018, 0.012], 7, 4))
    if tail:
        t = m.bone("tail1", (0, body_at[1] + body[1] * 0.1, -body[2] * 0.85), trunk)
        c.ball(t, (0, body_at[1] + body[1] * 0.35, -body[2] * 1.2), (0.09, 0.055, 0.13), tail, (32, 0, 0), k=0.04)
    if belly:
        c.spot(vec(body_at) + vec((0, -body[1] * 0.12, body[2] * 0.75)), (body[0] * 0.74, body[1] * 0.82, body[2] * 0.6), belly, on=torso)
    if beak:
        p, _ = c.hit((beak_at[0], head_at[1] + beak_at[1], 2), (0, 0, -1))
        bw, bh, bl = beak_size
        upper = m.bone("beakU", p, top)
        lower = m.bone("beakD", p - vec((0, bh * 0.3, 0.01)), top)
        bill = m.clay(k=0.01, detail=40, tris=420, joint=0.004)
        bill.ball(upper, p + vec((0, bh * 0.12, bl * 0.28)), (bw, bh, bl), beak)
        bill.cut(lambda q: q[:, 1] - (p[1] - bh * 0.12), 0.006)
        under = m.clay(k=0.01, detail=36, tris=320, joint=0.004)
        under.ball(lower, p + vec((0, -bh * 0.08, bl * 0.2)), (bw * 0.86, bh * 0.8, bl * 0.86), beak)
        under.cut(lambda q: (p[1] - bh * 0.1) - q[:, 1], 0.004)
    return Build(m, c, head_at)


def squawk(m: Model, wings: float = 74, up: float = -16) -> None:
    """Beak open and wings out."""
    m.pose("b", head=(up, 0, 0), beakU=(-20, 0, 0), beakD=(26, 0, 0), wingL=(-10, 0, wings), wingR=(-10, 0, -wings))


def person(name: str, *, skin: str = "#f6c9a2", hair: str = "#5b3422", top: Mat, sleeve: Mat | None = None, legs: Mat, shoes: Mat, hands: Mat | None = None, yaw: float = 18, style: str = "short", long_coat: bool = False, hat: float | None = None) -> Build:
    """A little person, all head. `hat` is how high the hair may go before it meets a hat."""

    flesh = Mat(skin, rough=0.62, fuzz=0.45)
    m = Model(name, yaw=yaw)
    trunk = m.bone("body", (0, 0.2, 0))
    torso = m.bone("torso", (0, 0.2, 0), trunk)
    head = m.bone("head", (0, 0.5, 0), trunk)
    c = m.clay(k=0.04)
    c.limb(torso, (0, 0.27, 0), (0, 0.4, 0), 0.135, 0.105, top, k=0.03)
    if long_coat:
        c.disc(torso, (0, 0.215, 0), 0.155, 0.075, 0.05, top, k=0.05)
    c.ball(head, (0, 0.69, 0.02), (0.205, 0.195, 0.185), flesh, k=0.015)
    for s, t in LR:
        round_ear(c, head, s, (s * 0.2, 0.675, 0.01), 0.038, flesh, None, 0.024)
        a = m.bone(f"arm{t}", (s * 0.115, 0.415, 0), trunk)
        c.limb(a, (s * 0.115, 0.415, 0), (s * 0.215, 0.29, 0.03), 0.048, 0.05, sleeve or top, k=0.02)
        c.ball(a, (s * 0.235, 0.262, 0.036), 0.046, hands or flesh, k=0.008)
        g = m.bone(f"leg{t}", (s * 0.068, 0.2, 0), trunk)
        c.limb(g, (s * 0.068, 0.2, 0), (s * 0.072, 0.075, 0), 0.066, 0.058, legs, k=0.02)
        c.ball(g, (s * 0.074, 0.042, 0.03), (0.062, 0.043, 0.09), shoes, k=0.006)
    b = Build(m, c, (0, 0.69, 0.02))
    if style != "none":
        add_hair(b, fur(hair), style, hat)
    p, n = c.hit((0, 0.668, 2), (0, 0, -1))
    m.solid(head, Mat(mix(skin, "#e8735c", 0.22), rough=0.6), sphere((0.02, 0.018, 0.016), 10).moved(p, facing(n)))
    return b


def add_hair(b: Build, mat: Mat, style: str, hat: float | None = None) -> None:
    """Hair is a cap of clay with the face cut out of it."""
    h = b.m.clay(k=0.03, detail=64, tris=1700, joint=0.01)
    h.ball("head", (0, 0.705, 0.0), (0.222, 0.212, 0.2), mat)
    if style == "short":
        h.ball("head", (0.05, 0.86, 0.09), (0.14, 0.07, 0.11), mat, (0, 0, -12))
        h.ball("head", (-0.09, 0.85, 0.1), (0.1, 0.06, 0.09), mat, (0, 0, 16))
    elif style == "curly":
        for i in range(15):
            a, y = i * 2.4, 0.76 + 0.1 * math.sin(i * 1.9)
            h.ball("head", (math.sin(a) * 0.18, y + 0.03, math.cos(a) * 0.15), 0.066, mat, k=0.02)
        h.ball("head", (0, 0.9, 0.02), 0.1, mat)
    elif style == "bun":
        h.ball("head", (0, 0.93, -0.06), 0.09, mat, k=0.02)
        h.ball("head", (0, 0.86, 0.09), (0.17, 0.06, 0.1), mat)
    elif style == "plaits":
        h.ball("head", (0, 0.86, 0.09), (0.17, 0.06, 0.1), mat)
        for s, _ in LR:
            for i in range(4):
                h.ball("head", (s * (0.2 + i * 0.006), 0.62 - i * 0.055, 0.03), 0.042 - i * 0.003, mat, k=0.012)
    h.cut(lambda p: d_ball(p, (0, 0.655, 0.2), (0.176, 0.155, 0.2)), 0.03)
    h.cut(lambda p: p[:, 1] - (0.62 if style == "short" else 0.42), 0.02)
    if hat:
        h.cut(lambda p: hat - p[:, 1], 0.02)


def wheel(m: Model, name: str, at: Vec, r: float, wide: float, parent: str = "body", hub: Mat | None = None, tyre: Mat | None = None, axis: str = "x") -> None:
    """A fat toy tyre with a bright hub. It turns about the x axis."""
    b = m.bone(name, at, parent)
    rubber = tyre or Mat("#3a3640", rough=0.78, fuzz=0.15)
    m.solid(b, rubber, lathe([(r * 0.5, -wide), (r * 0.86, -wide), (r * 0.97, -wide * 0.7), (r, -wide * 0.3), (r, wide * 0.3), (r * 0.97, wide * 0.7), (r * 0.86, wide), (r * 0.5, wide)], 22, 60, axis).moved(at))
    cap = hub or shiny("#f4efe2")
    m.solid(b, cap, lathe([(0, -wide * 0.98), (r * 0.52, -wide * 0.9), (r * 0.56, -wide * 0.4), (r * 0.56, wide * 0.4), (r * 0.52, wide * 0.9), (r * 0.2, wide * 0.98), (0.0, wide * 1.12)], 18, 40, axis).moved(at))
    for i in range(5):
        a = i * 2 * math.pi / 5
        for s in (-1, 1):
            m.solid(b, Mat(mix(cap.hex, "#40303a", 0.45), rough=0.5), sphere((r * 0.045, r * 0.07, r * 0.07), 7).moved(vec(at) + vec((s * wide * 0.92, math.cos(a) * r * 0.36, math.sin(a) * r * 0.36))))


GLASS = Mat("#bfe6f7", rough=0.08, glow=0.08, fuzz=0.0)
RUBBER = Mat("#3a3640", rough=0.78, fuzz=0.15)
STEEL = metal("#b9bfca")
GOLD = metal("#f2b632")


def buddy(m: Model, c: Clay, limb: Mat, *, wide: float, arm_y: float, foot_y: float = 0.09, z: float = 0.02, r: float = 0.034, reach: float = 0.12, feet: float = 0.1, parent: str = "body") -> None:
    """Little arms and legs for something that does not usually have them, like a strawberry."""
    for s, t in LR:
        a = m.bone(f"arm{t}", (s * wide, arm_y, z), parent)
        c.limb(a, (s * wide * 0.92, arm_y, z), (s * (wide + reach * 0.7), arm_y - reach * 0.85, z + 0.02), r, r * 1.1, limb, k=0.02)
        c.ball(a, (s * (wide + reach * 0.78), arm_y - reach * 0.98, z + 0.025), r * 1.32, limb, k=0.012)
        g = m.bone(f"leg{t}", (s * feet, foot_y + 0.02, z), parent)
        c.limb(g, (s * feet, foot_y + 0.05, z), (s * feet, 0.045, z), r * 1.15, r * 1.1, limb, k=0.02)
        c.ball(g, (s * feet * 1.06, 0.034, z + 0.025), (r * 1.55, 0.034, r * 2.0), limb, k=0.01)


def drops(m: Model, bone: str, spots: Sequence[Vec], r: float, mat: Mat) -> None:
    """Splashes and tears."""
    for x, y, z in spots:
        m.solid(bone, mat, lathe([(0, -r), (r * 0.62, -r * 0.8), (r * 0.98, -r * 0.2), (r * 0.8, r * 0.4), (r * 0.34, r * 1.2), (0, r * 1.9)], 12, 80).moved((x, y, z)))


WATER = Mat("#5cc0f0", rough=0.08, glow=0.1, fuzz=0.0)


def mound(m: Model, mat: Mat, r: float = 0.34, high: float = 0.13, bone: str = "root", hole: float = 0) -> Clay:
    """A heap of earth."""
    c = m.clay(k=0.05, detail=64, tris=1900, joint=0.01)
    c.ball(bone, (0, 0.0, 0), (r, high, r * 0.82), mat)
    for i in range(9):
        a = i * 2.4
        c.ball(bone, (math.sin(a) * r * 0.78, 0.03, math.cos(a) * r * 0.62), r * (0.16 + 0.05 * math.sin(i * 3.1)), mat, k=0.03)
    c.cut(lambda p: p[:, 1], 0.004)
    if hole:
        c.cut(lambda p: d_ball(p, (0, high * 1.1, 0), (hole, high * 0.8, hole * 0.8)), 0.03)
    return c
