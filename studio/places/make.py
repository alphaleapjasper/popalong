"""Builds a real place and takes every picture of it the app needs: python3 studio/places/make.py lion-1 [--try] [--only place]

The recipes are in studio/places/recipes. `--try` makes a small, quick picture in .built/try to look at, and nothing else.
Scans and photographs are fetched the first time they are needed. A finished place goes to public/places and places.json."""
import importlib, json, math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.join(HERE, 'recipes')]
from kit import *

names = [a for a in sys.argv[1:] if not a.startswith('--')]; quick = '--try' in sys.argv; tall = '--tall' in sys.argv; SHAPE[0] = 'tall' if tall else 'wide'; only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
if only: names.remove(only)
RECIPES = {}
for f in sorted(os.listdir(os.path.join(HERE, 'recipes'))):
    if f.endswith('.py'): RECIPES |= importlib.import_module(f[:-3]).PLACES
PITCH, FAR, FRAME = (13, 11.6, dict(left=-0.26, right=0.26, bottom=-0.36, top=0.74)) if tall else (10, 12.4, dict(left=-0.66, right=0.66, bottom=-0.26, top=0.5))
PIXELS, GRID = ((976, 2065), (120, 254)) if tall else ((3072, 1768), (288, 166))

def take(name):
    t0 = time.time(); start(); at_ = Spot(name); RECIPES[name](at_)
    sc = bpy.context.scene; print(name, 'built', round(time.time() - t0), 's', flush=True)
    high = FRAME['top'] - FRAME['bottom']; middle = (FRAME['top'] + FRAME['bottom']) / 2; share = 0.28 if quick else 0.84
    kept = f'{name}-tall' if tall else name; out = os.path.join(BUILT, 'try' if quick else kept); os.makedirs(out, exist_ok=True)
    sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = at_.exposure; f = sc.render.image_settings; r = sc.render
    if not quick and not tall and only in (None, 'around'):  # The light is the same in both.
        hidden = [o for o in sc.objects if o.get('book')]
        for o in hidden: o.visible_camera = False
        c = camera(0, 30, 1, 0, 256, 128); c.location = at(0, 0.95, 0.2); c.rotation_euler = (math.pi / 2, 0, -math.pi / 2); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'
        sc.cycles.samples = 44; f.file_format = 'HDR'; r.filepath = f'{out}/around'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(c)
        for o in hidden: o.visible_camera = True
    if only in (None, 'place'):
        c = camera(PITCH, math.degrees(2 * math.atan(high / 2)), FAR, middle / high, int(PIXELS[0] * share), int(PIXELS[1] * share))
        # A real lens is only sharp at one distance, and that is where the book is.
        c.data.dof.use_dof = True; c.data.dof.focus_distance = FAR - 0.4; c.data.dof.aperture_fstop = c.data.lens * 1e-3 / (2 * at_.lens)
        sc.cycles.samples = 14 if quick else at_.samples; sc.cycles.adaptive_threshold = 0.08 if quick else 0.09
        sc.view_layers[0].use_pass_z = True; f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '16'; stem = f'{out}/{kept}' if quick else f'{out}/place'
        r.filepath = stem; bpy.ops.render.render(write_still=True)
        f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGB'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(f'{stem}.png')
    spec = {'pitch': PITCH, 'far': FAR, 'frame': FRAME, 'grid': GRID, 'book': [at_.wide, at_.deep], 'sun': {'at': [round(v, 2) for v in at_.lamp], 'colour': at_.sun_colour, 'power': round(1.27 * (at_.sun_power + at_.photo_sun) * 2 ** (at_.exposure - 0.95) * 0.5, 2)}, 'sky': round(0.85 * 2 ** (at_.exposure - 0.95) * at_.fill, 3), 'night': at_.night, 'print': 'place', 'haze': at_.haze, 'mist': at_.mist, 'thick': at_.thick, 'clear_to': at_.clear_to}
    json.dump({'name': kept, 'top': at_.top, **spec}, open(f'{out}/{kept if quick else "place"}.json', 'w'))
    print(name, 'took', round(time.time() - t0), 's', flush=True)

if len(names) == 1: take(names[0])
else:
    for n in names: subprocess.run([sys.executable, os.path.abspath(__file__), n, *[a for a in sys.argv[1:] if a.startswith('--')], *([only] if only else [])], check=False)
