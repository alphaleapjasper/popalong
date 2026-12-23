"""Mixes the sound for the film: python3 film/mix.py <out.wav> [--tall]

The score is two takes spliced on the beat, both at 120 beats a minute. The voice is ducked under, and every pop, stomp and
page has a sound of its own. What the books do not have (rips, booms, risers) is made here from scratch.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import signal

HERE = Path(__file__).resolve().parent
SOUNDS = HERE.parent / "public/audio"
RATE = 48000
LONG = 63.5
# The rocket takes one bar more than the film was cut for. Everything after it is written on the old clock, and moved here.
LATE = 2.0
# The vertical film leaves out the first two seconds, and the story starts straight away.
TALL = "--tall" in sys.argv
SKIP = 2.0 if TALL else 0.0
rng = np.random.default_rng(7)


def on(at: float) -> float:
    return at + LATE if at > 23.9 else at


def load(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def db(x: float) -> float:
    return 10 ** (x / 20)


def level(x: np.ndarray, to: float) -> np.ndarray:
    """Brings the loudest tenth of a second to `to` dB, so that sounds recorded apart sit together."""
    n = RATE // 10
    loud = max(np.sqrt(np.mean(x[i : i + n] ** 2)) for i in range(0, max(1, len(x) - n), n // 2))
    return x * db(to) / (loud + 1e-9)


def fade(x: np.ndarray, start: float = 0.004, end: float = 0.03) -> np.ndarray:
    x = x.copy()
    a, b = min(len(x), int(start * RATE)), min(len(x), int(end * RATE))
    x[:a] *= np.linspace(0, 1, a)[:, None]
    x[len(x) - b :] *= np.linspace(1, 0, b)[:, None] ** 1.5
    return x


class Track:
    def __init__(self) -> None:
        self.x = np.zeros((int(LONG * RATE), 2), np.float64)

    def put(self, sound: np.ndarray, at: float, gain: float = 0, pan: float = 0) -> None:
        i = int(at * RATE)
        if i < 0:
            sound, i = sound[-i:], 0
        n = min(len(sound), len(self.x) - i)
        if n <= 0:
            return
        side = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        self.x[i : i + n] += sound[:n] * db(gain) * side


# --- sounds made from scratch ----------------------------------------------------------------------


def seconds(n: float) -> np.ndarray:
    return np.arange(int(n * RATE)) / RATE


def stereo(x: np.ndarray, wide: float = 0.0) -> np.ndarray:
    if not wide:
        return np.stack([x, x], 1)
    d = int(wide * RATE)
    return np.stack([x, np.concatenate([np.zeros(d), x[: len(x) - d]])], 1)


def band(x: np.ndarray, low: float, high: float) -> np.ndarray:
    return signal.sosfilt(signal.butter(2, [low, high], "bandpass", fs=RATE, output="sos"), x)


def boom(long: float = 1.1, top: float = 120, low: float = 38) -> np.ndarray:
    t = seconds(long)
    pitch = low + (top - low) * np.exp(-t * 26)
    body = np.sin(2 * np.pi * np.cumsum(pitch) / RATE) * np.exp(-t * 4.6)
    click = band(rng.standard_normal(len(t)), 900, 6000) * np.exp(-t * 90) * 0.5
    return stereo(np.tanh((body * 1.5 + click) * 1.3))


def riser(long: float) -> np.ndarray:
    t = seconds(long)
    k = t / long
    noise = rng.standard_normal(len(t))
    out = np.zeros(len(t))
    for i, (low, high) in enumerate(((200, 700), (600, 1800), (1500, 5000), (4000, 11000))):
        out += band(noise, low, high) * np.exp(-(((k - 0.25 - i * 0.24) / 0.24) ** 2)) * (1 + i * 0.3)
    tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (k * 2.2)) / RATE) * 0.25
    return fade(stereo((out * 0.5 + tone) * k**2.2, 0.011), 0.05, 0.012)


def rip() -> np.ndarray:
    t = seconds(0.42)
    grains = (rng.random(len(t)) < 0.03 + 0.08 * np.exp(-t * 7)) * rng.standard_normal(len(t)) * 5
    return fade(stereo(band(grains + rng.standard_normal(len(t)) * 0.7, 1200, 9000) * np.exp(-t * 6.5) * (0.7 + 0.3 * np.sin(t * 210)), 0.004))


def scribble(long: float) -> np.ndarray:
    """A pencil, hurrying."""
    t = seconds(long)
    strokes = np.abs(np.sin(2 * np.pi * np.cumsum(5.2 + 2.6 * np.sin(t * 2.1) + 1.4 * np.sin(t * 5.3)) / RATE)) ** 0.6
    pauses = (np.sin(t * 3.1) + np.sin(t * 7.7 + 1) > -0.9).astype(float)
    pauses = signal.sosfiltfilt(signal.butter(1, 14, fs=RATE, output="sos"), pauses)
    return fade(stereo(band(rng.standard_normal(len(t)), 1800, 7000) * strokes * pauses, 0.003), 0.1, 0.25)


def swish(long: float = 0.5, low: float = 300, high: float = 5000) -> np.ndarray:
    t = seconds(long)
    k = t / long
    noise = rng.standard_normal(len(t))
    a, b, c = band(noise, low, low * 3), band(noise, low * 2.5, high * 0.6), band(noise, high * 0.5, high * 1.6)
    shape = np.sin(np.pi * k**0.7) ** 2
    x = (a * (1 - k) + b * np.sin(np.pi * k) + c * k * 0.7) * shape
    pan = np.clip(k, 0, 1)
    return np.stack([x * np.sqrt(1 - pan * 0.7), x * np.sqrt(0.3 + pan * 0.7)], 1)


def roar(long: float, passes: float) -> np.ndarray:
    """A rocket engine. It is loudest, and drops in pitch, when it `passes` overhead."""
    t = seconds(long)
    near = np.exp(-(((t - passes) / 0.34) ** 2))
    swell = np.clip(t / 0.45, 0, 1) ** 1.5 * (0.55 + 0.25 * np.clip(t / passes, 0, 1) + 0.75 * near)
    gone = np.clip((long - t) / (long - passes), 0, 1) ** 1.6
    noise = rng.standard_normal(len(t))
    deep, body, hiss = band(noise, 32, 130), band(noise, 130, 620), band(noise, 900, 5200)
    crackle = band((rng.random(len(t)) < 0.0035) * rng.standard_normal(len(t)) * 14, 300, 3200)
    fall = np.cumsum(62 * (1 - 0.32 / (1 + np.exp(-(t - passes) * 9)))) / RATE
    hum = np.sin(2 * np.pi * fall) + 0.5 * np.sin(4 * np.pi * fall + 0.7)
    x = (deep * 3.4 + body * 1.5 + hiss * (0.25 + 0.8 * near) + crackle * 0.8 + hum * 0.22) * swell * gone
    return fade(stereo(np.tanh(x * 1.4), 0.013), 0.05, 0.2)


def muffled(x: np.ndarray, start: float, full: float) -> np.ndarray:
    """As if heard from inside a cloud."""
    t = np.arange(len(x)) / RATE
    k = np.clip((t - start) / (full - start), 0, 1)[:, None]
    dull = signal.sosfilt(signal.butter(3, 420, fs=RATE, output="sos"), x, axis=0)
    return x * (1 - k) + dull * k * 0.95


def pluck(note: float, long: float = 1.1) -> np.ndarray:
    """A marimba bar with a little bell on top."""
    f = 440 * 2 ** ((note - 69) / 12)
    t = seconds(long)
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 6) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 16) + 0.16 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 34)
    x += 0.22 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 3.4)
    return fade(stereo(x, 0.0007), 0.001, 0.1)


def room(x: np.ndarray, long: float = 1.6, wet: float = 0.2) -> np.ndarray:
    n = int(long * RATE)
    t = np.arange(n) / RATE
    tail = [band(rng.standard_normal(n), 250, 7000) * np.exp(-t * 5.2 / long) for _ in range(2)]
    y = np.stack([signal.fftconvolve(x[:, i], tail[i])[: len(x)] for i in range(2)], 1)
    return x + y / (np.sqrt(np.mean(y**2)) + 1e-9) * np.sqrt(np.mean(x**2)) * wet


# --- the mix ----------------------------------------------------------------------------------------


def score() -> np.ndarray:
    one, two = load(HERE / "sound/music-1.mp3"), load(HERE / "sound/music-2.mp3")
    bed = Track()

    def cut(source: np.ndarray, start: float, end: float, at: float, gain: float, soft_in: float = 0.006, soft_out: float = 0.012) -> None:
        bed.put(fade(source[int(start * RATE) : int(end * RATE)], soft_in, soft_out), at, gain)

    cut(one, 1.9, 8.65, 0.4, -5.0, 0.2, 0.5)  # The music box, alone.
    cut(two, 9.99, 26.0, 7.99, -1.0, 0.002)  # The band.
    # The same bar once more, disappearing into the smoke.
    again = two[int(24.0 * RATE) : int(26.0 * RATE)]
    bed.put(fade(muffled(again, 0.35, 1.0), 0.006, 0.02), 24.0, -1.0)
    cut(two, 26.0, 38.0, on(24.0), -1.0, 0.003)
    cut(two, 46.0, 60.0, on(36.0), -1.0, 0.006, 1.2)  # Finger snaps, then everybody.
    cut(one, 5.95, 14.6, on(47.95), -3.0, 0.3, 1.4)  # The music box again, sleepy now.
    cut(one, 15.9, 20.0, on(57.9), -1.0, 0.01, 1.0)  # Its last note.
    return bed.x


LINES = [  # From, to (in the take), and when it is said in the film.
    (0.20, 3.95, 0.96), (4.70, 6.42, 4.88), (6.45, 7.40, 6.93), (7.97, 11.45, 8.52), (11.81, 14.10, 24.57), (14.49, 17.50, 28.27), (17.81, 20.48, 32.47),
    (28.53, 32.60, 36.12), (21.09, 22.68, 40.17), (22.69, 25.02, 42.17), (25.03, 28.12, 44.99), (33.01, 36.15, 49.17), (36.64, 38.68, 56.36),
]


if TALL:
    LINES[:3] = [(0.20, 1.92, 2.15), (1.98, 3.90, 3.68), (4.70, 6.42, 5.42), (6.45, 7.40, 6.93)]


def voice() -> np.ndarray:
    take = load(HERE / "sound/voice-2.mp3")
    take = signal.sosfilt(signal.butter(2, 85, "highpass", fs=RATE, output="sos"), take, axis=0)
    # A little closer to the microphone: clearer consonants, less boxiness.
    for low, high, gain in ((2400, 5200, 0.42), (250, 500, -0.18)):
        take = take + gain * signal.sosfilt(signal.butter(1, [low, high], "bandpass", fs=RATE, output="sos"), take, axis=0)
    talk = Track()
    for start, end, at in LINES:
        # The whispers come up to meet the shouts, though not all the way.
        piece = take[int(start * RATE) : int(end * RATE)]
        quiet = at < 8 or 48 < at
        talk.put(fade(level(piece, -17 if quiet else -13), 0.01, 0.06), on(at))
    return room(talk.x, 0.9, 0.07)


def effects() -> np.ndarray:
    fx = Track()

    def play(name: str, at: float, to: float = -20, pan: float = 0, long: float | None = None) -> None:
        x = load(SOUNDS / f"{name}.mp3")
        if long:
            x = x[: int(long * RATE)]
        fx.put(fade(level(x, to), 0.002, 0.08), on(at), 0, pan)

    def make(x: np.ndarray, at: float, to: float, pan: float = 0) -> None:
        fx.put(level(x, to), on(at), 0, pan)

    # The drawing, and whatever is underneath it.
    make(scribble(2.2), 2.05 if TALL else 0.15, -36)
    make(swish(1.5, 150, 1400), 3.9 if TALL else 2.5, -36)
    make(boom(0.5, 90, 55), 5.24, -27)
    make(boom(0.5, 90, 55), 6.14, -25)
    make(boom(0.5, 90, 55), 6.32, -28)
    make(riser(1.2), 6.76, -18)
    # Pop.
    make(boom(1.6, 170, 34), 8.0, -10.5)
    make(rip(), 7.99, -16)
    play("pop", 8.0, -11)
    play("pop-balloon", 8.02, -20)
    play("sparkle", 8.12, -26)
    make(swish(0.8, 250, 6000), 8.05, -22)
    for name, at, pan in (("sun-hello", 9.5, -0.2), ("rooster", 10.0, -0.5), ("cow", 10.5, 0.5), ("pig", 11.0, -0.2), ("sheep", 11.25, 0.1), ("duck", 11.5, 0.5)):
        play(name, at, -28, pan, 0.9)
    make(swish(0.75, 300, 6500), 11.5, -19)
    # The name, a note to every letter.
    for i, note in enumerate((72, 74, 76, 79, 81, 84, 86, 88)):
        at = 12.25 + i * 0.25
        make(pluck(note), at, -19, -0.6 + i * 0.17)
        make(boom(0.35, 150, 70), at, -23, -0.6 + i * 0.17)
        play("pop", 14.02 + (i * 3 % 8) * 0.0625, -27, -0.6 + i * 0.17)
    play("sparkle", 14.4, -27)
    make(swish(0.7, 300, 6500), 15.5, -20)
    # Four worlds, four pages.
    for i, at in enumerate((16, 18, 20, 22)):
        if i:
            play("page-turn", at - 0.52, -19)
        make(swish(0.45, 300, 5200), at - 0.42, -23)
        make(boom(0.8, 130, 42), at + 0.42, -17)
        play("pop", at + 0.02, -18)
    play("whale", 16.5, -20, 0, 1.4)
    play("trex", 18.5, -17, 0.1, 1.4)
    play("bus", 20.5, -18)
    # Five, four, three, two, one. These times are on the film's own clock.
    for i in range(5):
        fx.put(fade(level(load(SOUNDS / f"chime-{i + 1}.mp3")[: int(0.7 * RATE)], -21), 0.002, 0.2), 22.42 + i * 0.115, 0, -0.5 + i * 0.25)
    fx.put(level(roar(2.9, 1.92), -11.5), 22.68)
    fx.put(level(boom(1.4, 140, 34), -12), 23.0)
    fx.put(fade(level(load(SOUNDS / "launch.mp3")[: int(1.8 * RATE)], -18), 0.01, 0.5), 22.98)
    fx.put(level(swish(0.95, 180, 6500), -15), 24.2, 0, 0.1)
    # Inside the smoke. Then a gust takes it all away.
    fx.put(fade(level(load(SOUNDS / "breeze.mp3")[: int(1.3 * RATE)], -25), 0.3, 0.4), 24.75)
    fx.put(level(riser(0.72), -21), 25.28)
    fx.put(level(swish(1.05, 220, 7500), -12.5), 25.3)
    fx.put(level(swish(0.8, 500, 9000)[:, ::-1], -18), 25.52)
    # The tablet.
    make(boom(0.9, 120, 46), 24.02, -15)
    play("bump", 24.02, -22)
    play("tap", 24.98, -17)
    make(swish(0.6, 250, 6000), 25.18, -21)
    play("pop", 25.3, -13)
    play("sparkle", 25.35, -25)
    play("strawberry", 26.04, -22, -0.4, 0.9)
    play("pop", 26.02, -19, -0.4)
    play("chime-1", 26.05, -23, -0.2)
    play("blueberries", 27.04, -22, 0.4, 0.9)
    play("pop", 27.02, -19, 0.4)
    play("chime-3", 27.05, -23, 0.2)
    if TALL:
        play("tap", 28.55, -17, 0.5)
    make(swish(0.75, 280, 5600)[:, ::-1], 28.55, -18)
    play("page-turn", 28.6, -21)
    play("pop", 28.98, -15)
    make(boom(0.7, 120, 48), 28.98, -20)
    play("lion-laugh", 31.02, -21, -0.1, 1.2)
    make(swish(0.4, 300, 4500), 31.85, -27)
    make(swish(0.4, 300, 4500), 35.25, -29)
    make(swish(0.75, 250, 6500), 35.5, -17)
    # The advert, and what became of it.
    make(boom(0.6, 110, 52), 36.0, -18)
    make(swish(0.42, 200, 3500), 36.62, -22)
    make(boom(1.4, 150, 32), 37.02, -10.5)
    play("bump", 37.02, -15)
    make(rip(), 37.02, -23)
    play("trex", 37.12, -21, 0, 1.0)
    make(swish(0.4, 400, 6000), 38.08, -18)
    play("bounce", 38.3, -16, 0.4)
    play("whoosh", 38.32, -19, 0.6)
    for i, at in enumerate((38.97, 39.09, 39.21)):
        make(boom(0.4, 130, 62), at, -20, -0.4 + i * 0.4)
        play("pop", at, -23, -0.4 + i * 0.4)
    # Fifteen. Seventy-five. Two hundred and fifty-three.
    for start, hits in ((40.0, 2), (42.96, 2), (44.96, 3)):
        for i in range(hits):
            make(boom(1.2 if i == hits - 1 else 0.6, 150, 38), start + 0.05 + i * 0.12, -12.5 + i)
    make(swish(0.9, 250, 6500), 40.0, -20)
    make(riser(0.95), 42.02, -21)
    play("sparkle", 43.1, -27)
    for i in range(16):
        play("pop", 44.42 + i * 0.035, -30 + (i % 3), rng.uniform(-0.8, 0.8))
    play("cheer", 46.55, -21)
    play("clap", 46.6, -25)
    make(boom(1.8, 150, 34), 48.0, -14)
    # Goodnight.
    play("breeze", 48.4, -38)
    play("owl", 50.55, -31, -0.4)
    play("sun-snore", 52.1, -36, 0.2)
    play("page-turn", 53.15, -27)
    make(boom(0.5, 85, 50), 54.45, -25)
    # And one more thing.
    make(riser(0.5), 57.48, -33)
    play("pop", 58.0, -12)
    make(boom(1.0, 140, 44), 58.0, -18)
    play("sparkle", 58.05, -26)
    play("rooster", 58.22, -27, -0.4, 1.6)
    make(pluck(84, 1.6), 57.0 if TALL else 58.45, -27, 0.3)
    return room(fx.x, 1.3, 0.09)


def main() -> None:
    bed, talk, fx = score(), voice(), effects()
    # The band steps back whenever somebody speaks.
    loud = np.sqrt(signal.fftconvolve((talk**2).mean(1), np.ones(RATE // 12) / (RATE // 12), "same").clip(0))
    speaking = np.clip(loud / 0.045, 0, 1)
    smooth = signal.sosfiltfilt(signal.butter(1, 3.2, fs=RATE, output="sos"), speaking).clip(0, 1)
    bed = bed * (1 - 0.6 * smooth)[:, None]
    fx = fx * (1 - 0.22 * smooth)[:, None]
    bed, talk, fx = (x[int(SKIP * RATE) :] for x in (bed, talk, fx))
    mix = bed * db(-3.5) + talk + fx * db(-1)
    mix[: RATE // 50] *= np.linspace(0, 1, RATE // 50)[:, None]
    end = int(0.9 * RATE)
    mix[-end:] *= np.linspace(1, 0, end)[:, None]
    # Rounds off the very loudest moments, rather than clipping them.
    top = 0.86
    over = np.abs(mix) > top
    mix[over] = np.sign(mix[over]) * (top + (1 - top) * np.tanh((np.abs(mix[over]) - top) / (1 - top)))
    out = Path(sys.argv[1])

    def ffmpeg(*args: str) -> str:
        head = ["ffmpeg", "-y", "-hide_banner", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-"]
        return subprocess.run([*head, *args], input=mix.astype(np.float32).tobytes(), capture_output=True, check=True).stderr.decode()

    # One gain for the whole film. Anything cleverer would lift the whispers and flatten the pop.
    heard = float([line for line in ffmpeg("-af", "ebur128", "-f", "null", "-").splitlines() if "I:" in line][-1].split()[1])
    ffmpeg("-af", f"volume={-14 - heard:.2f}dB,alimiter=limit=0.82:attack=2:release=60:level=false", "-ar", str(RATE), str(out))
    for name, x in (("music", bed), ("voice", talk), ("effects", fx), ("mix", mix)):
        print(f"{name:8}", " ".join(f"{20 * np.log10(np.sqrt(np.mean(x[i * RATE:(i + 1) * RATE] ** 2)) + 1e-5):4.0f}" for i in range(int(63 - SKIP))))


if __name__ == "__main__":
    main()
