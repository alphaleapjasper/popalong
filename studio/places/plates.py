"""Takes the pictures the app needs of a place: python3 studio/places/plates.py town <out-dir> place|page|around <share of full size>

`place` is everything round the book, with its depth. `page` is the ground printed on the page, from above. `around` is the whole
view from the middle of the page, for light and reflections."""
import sys
from kit import *
import time
name, out, part, q = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=f'{BUILT}/{name}.blend'); sc = bpy.context.scene; os.makedirs(out, exist_ok=True)
for o in list(sc.objects):
    if o.name.startswith('the bus'): bpy.data.objects.remove(o)
sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = 0.95
books = [o for o in sc.objects if o.get('book')]; print('book', len(books))
r = sc.render
if part == 'place':
    for o in books: o.visible_camera = False
    camera(10, math.degrees(2 * math.atan(0.38)), 12.4, 0.12 / 0.76, int(3072 * q), int(1768 * q)); sc.cycles.samples = 56
    sc.view_layers[0].use_pass_z = True
elif part == 'page':
    camera(90, 30, 1, 0, int(2048 * q), int(1195 * q)); c = sc.camera; c.location = at(0, 0.75, 0); c.rotation_euler = (0, 0, 0); c.data.type = 'ORTHO'; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = 6; c.data.clip_start = 0.01; sc.cycles.samples = 48
else:
    camera(0, 30, 1, 0, 1024, 512); c = sc.camera; c.location = at(0, 0.95, 0.2); c.rotation_euler = (math.pi / 2, 0, -math.pi / 2); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; sc.cycles.samples = 40
    for o in books: o.visible_camera = False
r.filepath = f'{out}/{part}'; f = r.image_settings
if part == 'around': f.file_format = 'HDR'
else: f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '16'
bpy.ops.render.render(write_still=True)
if part != 'around':
    f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGB'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(f'{out}/{part}.png')
print('took', round(time.time() - t0))
