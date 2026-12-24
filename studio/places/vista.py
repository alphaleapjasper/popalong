"""Photographs the landscapes behind the bookcase, one for every time of day: python3 studio/places/vista.py morning [--try]

Each is the place of one of the pages, without the book, seen from further back. The land is in the lower third, because the books
stand in front of it, and all of it is a little out of focus, because they are what matters. Goes to public/covers/vista-<name>.webp, or .built/covers with --try."""
import importlib, math, os, sys, time
from cover import HOME, Outdoors, lab
from kit import *
import numpy as np, OpenEXR
from PIL import Image

SIZE = (1680, 700)  # Its proportions are in src/scene/Wall.ts too.
#: The page whose place it is, and how much less light the camera lets in, so that an evening sky keeps its colours.
VISTAS = {
    'morning': ('hare-2', 0.15), 'noon': ('sun-5', 0), 'harvest': ('grapes-2', 0), 'blossom': ('wolf-5', 0.8),
    'sunset': ('lion-5', 1.0), 'dusk': ('sun-2', 1.3), 'night': ('wolf-4', -0.2), 'bedtime': ('night-2', -1.1),
}

def shoot_vista(name, quick):
    t0 = time.time(); page, less = VISTAS[name]; start(); recipes = {}
    for f in sorted(os.listdir(HOME / 'recipes')):
        if f.endswith('.py'): recipes |= importlib.import_module(f[:-3]).PLACES
    p = Outdoors(page, []); recipes[page](p)
    sc = bpy.context.scene; r = sc.render; f = r.image_settings; c = bpy.data.cameras.new('camera'); eye = bpy.data.objects.new('camera', c); sc.collection.objects.link(eye); sc.camera = eye
    c.sensor_fit = 'HORIZONTAL'; c.angle_x = math.radians(58); c.clip_end = 2000; c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, 3.2, 1.6; eye.location = (0, -10.5, 1.9); eye.rotation_euler = (math.radians(96.5), 0, 0)
    k = 0.3 if quick else 1.0; r.resolution_x, r.resolution_y = (int(v * k) for v in SIZE); sc.cycles.samples = 12 if quick else 16; sc.cycles.adaptive_threshold = 0.08
    sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = p.exposure - less; sc.view_layers[0].use_pass_z = True
    out = HOME / '.built/covers'; out.mkdir(parents=True, exist_ok=True); stem = str(out / f'vista-{name}')
    f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '16'; r.filepath = stem; bpy.ops.render.render(write_still=True)
    f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGB'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(stem + '.png')
    z = next(v.pixels for part in OpenEXR.File(stem + '.exr', separate_channels=True).parts for n, v in part.channels.items() if n.endswith('Depth.Z')).astype(np.float32)
    done = lab.grade(Image.open(stem + '.png').convert('RGB'), z, p.haze, p.mist, thick=p.thick, clear_to=p.clear_to)
    if quick: done.save(stem + '.jpg', quality=92)
    else:
        to = HOME.parent.parent / 'public/covers'; done.save(to / f'vista-{name}.webp', quality=78, method=6); done.resize((SIZE[0] // 2, SIZE[1] // 2), Image.LANCZOS).save(to / f'small/vista-{name}.webp', quality=78, method=6)
    print(name, 'took', round(time.time() - t0), 's', flush=True)

if __name__ == '__main__':
    for name in [a for a in sys.argv[1:] if not a.startswith('--')] or VISTAS: shoot_vista(name, '--try' in sys.argv)
