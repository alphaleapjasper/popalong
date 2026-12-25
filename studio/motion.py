"""How real people move: python3 studio/motion.py <microsoft-rocketbox>. Reads the motions that were recorded for Microsoft's
Rocketbox (MIT), keeps the bones that our people have, and writes them to src/data/motion.json."""
from __future__ import annotations

import base64
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
#: Our bones, and the ones that were recorded.
BONES = {
    "body": "Pelvis", "torso": "Spine2", "head": "Head", "armL": "L UpperArm", "elbowL": "L Forearm", "handL": "L Hand", "armR": "R UpperArm", "elbowR": "R Forearm", "handR": "R Hand",
    "legL": "L Thigh", "kneeL": "L Calf", "footL": "L Foot", "toeL": "L Toe0", "legR": "R Thigh", "kneeR": "R Calf", "footR": "R Foot", "toeR": "R Toe0",
}
#: Which recordings, how many pictures a second are kept, and which part of them.
CLIPS: dict[str, tuple[str, int, tuple[int, int] | None]] = {
    "stroll": ("xy/m_walk_slow_01", 30, None), "walk": ("xy/m_walk_neutral", 30, None), "jog": ("xy/m_run_slow_01", 30, None), "run": ("xy/m_run_neutral", 30, None),
    "stand": ("static/m_idle_neutral_01", 6, None), "fret": ("static/m_idle_nervous_01", 6, (1, 361)),
    "wave": ("static/m_wave_01", 15, None), "cheer": ("static/m_cheer_03", 15, None), "clap": ("static/m_claphands_01", 15, (1, 151)), "shrug": ("static/m_gestic_shrug_01", 15, None),
    "laugh": ("static/m_gestic_laugh_loud", 12, (1, 181)), "tell": ("static/m_gestic_talk_excited_01", 12, (1, 181)),
}
#: How high the hips are when they just stand there, in metres.
STANDING = 0.9
FLIP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=float)


def load(path: Path):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    return bpy.context.scene, next(o for o in bpy.data.objects if o.type == "ARMATURE")


def turned(m) -> np.ndarray:
    u, _, vt = np.linalg.svd(np.array(m.to_3x3()))
    return u @ vt


def bone(rig, name: str):
    return next(b for b in rig.pose.bones if re.fullmatch(rf"Bip\d+ {name}", b.name))


def quaternion(r: np.ndarray) -> np.ndarray:
    from mathutils import Matrix

    q = Matrix(r.tolist()).to_quaternion()
    q = q if q.w >= 0 else -q
    return np.array([q.x, q.y, q.z])


def packed(a: np.ndarray) -> str:
    return base64.b64encode(np.round(np.clip(a, -1, 1) * 32767).astype("<i2").tobytes()).decode()


def read(job: tuple[str, Path]) -> tuple[str, dict]:
    name, root = job
    clip, rate, part = CLIPS[name]
    _, rig = load(root / "Assets/Avatars/Adults/Male_Adult_14/Export/Male_Adult_14.fbx")
    made = {ours: turned(rig.matrix_world @ bone(rig, theirs).bone.matrix_local) for ours, theirs in BONES.items()}
    hip, sole = (np.array((rig.matrix_world @ bone(rig, q).bone.matrix_local).translation)[2] for q in ("L Thigh", "L Foot"))
    leg = float(hip - sole)
    folder, file = clip.split("/")
    scene, rig = load(root / f"Assets/Animations/all_animations_max_motextr_{folder}/{file}.max.fbx")
    first, last = (int(round(q)) for q in rig.animation_data.action.frame_range)
    cycle = folder == "xy"
    if part:
        first, last = max(first, part[0]), min(last, part[1])
    step = 30 // rate
    frames = list(range(first, last + (0 if cycle else 1), step))
    turns, places, feet = [], [], []
    for f in [*frames, last]:
        scene.frame_set(f)
        turns.append([quaternion(FLIP @ turned(rig.matrix_world @ bone(rig, theirs).matrix) @ made[ours].T @ FLIP.T) for ours, theirs in BONES.items()])
        places.append(FLIP @ np.array((rig.matrix_world @ bone(rig, "Pelvis").matrix).translation))
        feet.append([FLIP @ np.array((rig.matrix_world @ bone(rig, f"{s} {q}").matrix).translation) for s in "LR" for q in ("Foot", "Toe0")])
    places, feet, turns = np.array(places), np.array(feet), np.array(turns)
    far = float(places[-1, 2] - places[0, 2]) if cycle else 0.0
    # A foot is down while its heel or its toes hardly move over the ground.
    speed = np.linalg.norm(np.diff(feet[..., [0, 2]], axis=0), axis=-1) * 30 / step
    high = feet[:-1, :, 1] - feet[..., 1].min(axis=0)
    still = (speed < 0.6) & (high < 0.07)
    down = "".join(str(int(l) + 2 * int(r)) for l, r in zip(still[:, :2].any(axis=1), still[:, 2:].any(axis=1)))
    count = len(frames)
    moves = places[:count] - places[0]
    moves[:, 2] -= far * np.arange(count) / count
    if cycle:
        moves -= moves.mean(axis=0) * vec(1, 0, 1)
    moves[:, 1] = places[:count, 1] - STANDING
    if cycle:  # Every round begins as the left foot comes down, so that one way of going can turn into another.
        left = [int(q) % 2 == 1 for q in down]
        start = next(i for i in range(count) if left[i] and not left[i - 1])
        order = np.roll(np.arange(count), -start)
        turns, moves, down = turns[order], moves[order], "".join(down[i] for i in order)
    return name, {"seconds": round((last - first) / 30, 3), "far": round(far / leg, 3), "count": count, "down": down if cycle else "", "turns": packed(turns[:count]), "moves": packed(moves / leg)}


def vec(*q: float) -> np.ndarray:
    return np.array(q, dtype=float)


def main() -> None:
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        clips = dict(pool.map(read, [(name, root) for name in CLIPS]))
    out = HERE.parent / "src/data/motion.json"
    out.write_text(json.dumps({"bones": list(BONES), "clips": clips}, separators=(",", ":")) + "\n")
    for name, clip in clips.items():
        print(name, clip["count"], clip["seconds"], clip["far"], clip["down"])
    print(out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
