"""The sky over the airfield, half an hour before the sun goes down: python3 studio/shots/evening.py <out.exr> [how wide] [--look=picture.png]
With --sun=<degrees to the right> --high=<degrees up> --day it is another hour, and the clouds are white. --dust= is how hazy it is.
The clear sky is worked out by Blender from what air, dust and ozone do to sunlight. The clouds are grown and lit by clouds.c. No photograph goes in."""
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import link, start  # noqa: E402
from lab import film, glow, negative  # noqa: E402

#: How far to the right of the view the sun is, and how high it stands, in degrees.
ARG = lambda k, d: float(next((a[len(k) + 3:] for a in sys.argv if a.startswith(f'--{k}=')), d))
SUN, HIGH, DAY = ARG('sun', 64), ARG('high', 6), '--day' in sys.argv


def clear(wide):
    start(); s = bpy.context.scene; w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; t = w.node_tree; n = t.nodes.new('ShaderNodeTexSky'); n.sky_type = 'MULTIPLE_SCATTERING'; n.sun_disc = False
    n.sun_elevation, n.sun_rotation, n.altitude = math.radians(HIGH), math.radians(SUN), 120
    for k, v in (('air_density', 1.0), ('aerosol_density', ARG('dust', 2.6)), ('ozone_density', 1.4)): setattr(n, k, v)
    t.links.new(n.outputs[0], t.nodes['Background'].inputs[0]); import launch as L; L.all_round((0, 0, 1), wide, wide // 2)
    from kit import shoot; f = Path(tempfile.mkdtemp()) / 'clear.exr'; s.cycles.use_denoising = False; shoot(str(f), 1); return negative(str(f))[0]


def keep(sky, out):
    import OpenImageIO as oiio
    spec = oiio.ImageSpec(sky.shape[1], sky.shape[0], 3, 'half'); f = oiio.ImageOutput.create(str(out)); f.open(str(out), spec); f.write_image(np.ascontiguousarray(sky, np.float32)); f.close()


if __name__ == '__main__':
    out = Path(sys.argv[1]); wide = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 8192; seed = next((a[7:] for a in sys.argv if a.startswith('--seed=')), '5'); sky = clear(min(wide, 2048)); print('clear', sky.min(), sky.max(), sky.shape, 'ahead', sky[sky.shape[0] // 2 - 20, sky.shape[1] // 2], 'above', sky[2, 5])
    sky = cv2.resize(sky, (wide, wide // 2), interpolation=cv2.INTER_CUBIC) * float(next((a[8:] for a in sys.argv if a.startswith('--power=')), .13)); half = wide // 4; low = np.exp(-np.maximum(90 - (np.arange(wide // 2) + .5) / (wide // 2) * 180, 0) / 10)[:, None, None]; sky *= 1 - low * np.array([-.06, .12, .32], np.float32) * (0 if DAY else 1); sky[half:] = sky[half - 4:half - 3]  # Below the horizon nobody looks.
    here = Path(tempfile.mkdtemp()); subprocess.run(['cc', '-O3', '-ffast-math', '-march=native', '-fopenmp', str(Path(__file__).with_name('clouds.c')), '-lm', '-o', str(here / 'clouds')], check=True); np.ascontiguousarray(sky, np.float32).tofile(here / 'a'); subprocess.run([str(here / 'clouds'), str(here / 'a'), str(here / 'b'), str(wide), str(wide // 2), str(SUN), str(HIGH), seed, *(['day'] if DAY else []), *(['grey'] if '--grey' in sys.argv else [])], check=True); sky = np.fromfile(here / 'b', np.float32).reshape(wide // 2, wide, 3)
    keep(sky, out); look = next((a[7:] for a in sys.argv if a.startswith('--look=')), None)
    if look: a = int(wide * (180 - 58) / 360); b = int(wide * (180 + 88) / 360); part = sky[int(wide / 4 * (1 - 46 / 90)):half + 20, a:b]; cv2.imwrite(look, (film(glow(part), 1.0, 1.12)[:, :, ::-1] * 255).astype(np.uint8))
