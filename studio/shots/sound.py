"""Makes the sounds of a film out of nothing but numbers: python3 studio/shots/sound.py <out folder>"""
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 44100
rng = np.random.default_rng(5)


def noise(n, low, high, tilt=0.0):
    """Noise between two pitches. With a tilt below 0, the low ones are louder."""
    f = np.fft.rfftfreq(n, 1 / RATE); s = np.fft.rfft(rng.standard_normal(n))
    gain = 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4) * np.maximum(f, 20) ** tilt
    x = np.fft.irfft(s * gain, n); return x / x.std()


def slow(n, pitch):
    x = noise(n, .05, pitch); return x / np.abs(x).max()


def bend(t, *points):
    return np.interp(t, *zip(*points))


def darker(x, cut):
    """Takes away what is above a pitch that changes with time. Air does that to thunder from far away."""
    y, out, k = 0.0, np.empty_like(x), 1 - np.exp(-2 * np.pi * cut / RATE)
    for i in range(len(x)): y += k[i] * (x[i] - y); out[i] = y
    return out


def save(name, x, loud, rate='96k'):
    """`loud` is how loud it is on the whole, in decibels: the readers are small, and so are their ears."""
    x = x / np.sqrt((x ** 2).mean()) * 10 ** (loud / 20); x = np.tanh(x / .8) * .8
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-b:a', rate, str(Path(sys.argv[1]) / f'{name}.mp3')], input=x.astype(np.float32).tobytes(), check=True)


def liftoff():
    """Engines at 0 s, boosters at 2.1 s, and then ever further away."""
    n = int(16.5 * RATE); t = np.arange(n) / RATE
    # The crackle of a rocket: shock waves that rise at once and die away slower, thousands of them, some much louder than others.
    hits = np.zeros(n); many = rng.uniform(0, n, 5200).astype(int); np.add.at(hits, many, rng.pareto(2.6, many.size) + .25)
    d = np.arange(int(.02 * RATE)) / RATE; shock = np.exp(-d / .0022) - .42 * np.exp(-d / .0062)
    crackle = np.convolve(hits, shock)[:n]; crackle -= crackle.mean(); crackle /= crackle.std()
    rumble, roar, hiss = noise(n, 32, 130, -.6), noise(n, 110, 900, -.55), noise(n, 900, 6500, -.2)
    engines = bend(t, (0, 0), (.12, .5), (.9, 1), (2.1, 1), (5, .8), (16.5, .5)); sides = bend(t, (0, 0), (2.08, 0), (2.16, 1.25), (2.8, 1), (16.5, .9))
    far = bend(t, (0, 1), (6.5, 1), (9, .62), (12, .28), (16.5, 0)) ** 1.15
    flutter = 1 + .28 * slow(n, 9) + .2 * slow(n, 2.5)
    x = engines * (.35 * roar + .30 * hiss + .15 * rumble) + sides * flutter * (1.0 * rumble + .85 * roar + .62 * crackle * (1 + .5 * slow(n, 5)) + .10 * hiss)
    # The boosters light with a thump.
    s = np.maximum(t - 2.1, 0); x += (t > 2.1) * 3.2 * np.sin(2 * np.pi * (30 * s + 5.5 * (1 - np.exp(-s * 9)))) * np.exp(-s * 4.5)
    x = darker(x, bend(t, (0, 7000), (6, 7000), (9, 2600), (13, 900), (16.5, 420)))
    # It comes back from the trees and the buildings.
    for wait, share in ((.19, .22), (.43, .16), (.81, .11)): k = int(wait * RATE); x[k:] += share * x[:-k]
    save('liftoff', x * far, -17.5)


def whirr():
    """The motor in the wheel of the robot, for as long as it takes to go round once."""
    n = int(5.6 * RATE); t = np.arange(n) / RATE; speed = bend(t, (0, .08), (.7, .9), (1.2, 1), (3.6, 1), (4.7, .35), (5.4, .06), (5.6, 0)) + .025 * slow(n, 6)
    a = 2 * np.pi * np.cumsum(70 + 235 * speed) / RATE; x = sum(np.sin(a * k + .3 * np.sin(a * .5)) / k ** 1.25 for k in (1, 2, 3, 5, 8)) * .5
    tyre = noise(n, 180, 1500, -.4) * speed * .30; x = darker((x * (.25 + .75 * speed) + tyre) * np.minimum(1, speed * 3), np.full(n, 3400.0))
    save('whirr', x * np.minimum(1, t / .08) * np.minimum(1, (5.6 - t) / .2) , -25, '64k')


liftoff(); whirr()
