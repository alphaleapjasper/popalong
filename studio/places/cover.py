"""Photographs a cover in a real place: python3 studio/places/cover.py lion [--try] [--part=left,bottom,right,top]

A cover is the place of one of the book's pages without the book, with the cast standing in it, seen from closer by. The cast
and everything they need is below. The picture goes to art/photos (or .built/try), and `npm run covers` adds the title."""
import importlib, math, os, sys, time
from pathlib import Path
HOME = Path(__file__).resolve().parent; sys.path[:0] = [str(HOME), str(HOME / 'recipes'), str(HOME.parent)]
from kit import *
import numpy as np, OpenEXR
from PIL import Image
import photo, develop as lab

SIZE, WIDE, VIEW = (840, 1416), 1190 / 1686, 23.4
#: The page whose place it is, and then: name, across, towards the camera, height, turn, pose, lift, tilt.
COVERS = {
    'lion': ('lion-1', [('lion-laugh', -0.2, 0.35, 1.52, 18, 'a'), ('mouse-plead', 0.72, 1.7, 0.42, -26, 'b')]),
    'bus': ('bus-4', [('bus', 0.02, -0.7, 1.6, 42, 'a'), ('bunny-traveller', -0.62, 1.5, 0.6, 24, 'b')]),
    'fire': ('fire-4', [('fire-engine', 0.1, -0.1, 1.3, 40, 'b'), ('firefighter-hose', -0.86, 1.2, 1.1, 24, 'a'), ('dalmatian', 0.84, 1.75, 0.5, -20, 'b')]),
    'hare': ('hare-2', [('tortoise-ready', 0.52, 1.5, 0.5, 34, 'a'), ('hare-run', -0.32, 0.0, 1.1, 54, 'a')]),
    'grapes': ('grapes-2', [('fox-jump', -0.42, 0.75, 1.34, 26, 'b', 0.06), ('grape-bunch', 0.55, 0.6, 0.7, 0, 'a', 1.3), ('vine-stand', 0.55, 0.5, 2.1, 0, 'a', 1.2)]),
    'wolf': ('wolf-1', [('shepherd-shout', -0.42, 0.75, 1.5, 18, 'a'), ('sheep', 0.66, 0.5, 0.92, -28, 'b'), ('lamb', 0.36, 1.7, 0.5, -16, 'a')]),
    'sun': ('sun-4', [('rooster', -0.42, 0.8, 1.25, 34, 'b'), ('chick', 0.5, 1.6, 0.36, -48, 'a')]),
    'seed': ('seed-4', [('sunflower', 0.3, -0.1, 1.9, -8, 'b'), ('snail', -0.42, 1.7, 0.3, 40, 'a'), ('bee', 0.92, 0.9, 0.34, -46, 'a', 1.2)]),
    'wind': ('wind-2', [('traveller-cold', 0.0, 0.9, 1.5, 16, 'b')]),
    'night': ('night-2', [('owl', -0.55, 0.5, 0.95, 18, 'a', 0.38), ('log', -0.55, 0.48, 0.5, 8, 'a'), ('fox', 0.42, 1.2, 0.62, -34, 'b'), ('mouse', -0.2, 1.8, 0.24, 26, 'b')]),
    'coco': ('coco-1', [('coco-rainbow', 0.0, 0.75, 1.24, 44, 'a', 0.36), ('log', 0.0, 0.72, 0.5, 4, 'a'), ('frog-green', -0.8, 1.75, 0.4, 30, 'a'), ('butterfly', 0.78, 1.15, 0.42, -24, 'a', 1.3)]),
    'dino': ('dino-1', [('trex', 0.15, -0.7, 1.62, 20, 'b'), ('triceratops', -0.5, 1.45, 0.7, 34, 'a')]),
    'space': ('space-4', [('astronaut-bounce', -0.42, 0.9, 1.35, 24, 'b', 0.1), ('moon-buggy', 0.62, -0.4, 0.95, -30, 'a')]),
    'sea': ('sea-2', [('whale', 0.12, -2.6, 0.66, 46, 'a', 1.08), ('turtle', -0.36, 1.2, 0.42, 40, 'a', 0.34), ('fish', 0.62, 1.5, 0.24, -56, 'a', 0.42), ('fish', 0.88, 1.0, 0.22, -48, 'a', 0.75), ('starfish', 0.3, 1.9, 0.2, 10, 'a')]),
    'feel': ('feel-5', [('elephant-happy', -0.12, -0.5, 1.5, 34, 'a'), ('tiger-angry', 0.84, 1.2, 0.8, -20, 'a'), ('penguin-sad', -0.84, 1.4, 0.66, 22, 'b'), ('bunny-scared', 0.12, 1.85, 0.42, 34, 'b')]),
}

#: Covers that let in more light than their page does.
BRIGHTER = {'night': 0.5, 'wind': 0.25}

class Outdoors(Spot):
    """The place of a page, with no book in it. What grew on the page grows on the ground."""
    def __init__(self, name, cast):
        super().__init__(name); self.top = 0.0; self.feet = [(x, z, max(0.22, tall * 0.3)) for _, x, z, tall, *more in cast if len(more) < 3 or more[2] < 0.3]
    def book(self, mat, board=None): return []
    def on_page(self, x, z): return abs(x) < 3.5 and -2.05 < z < 4.4
    def ground(self, x, z): return self.height(x, z)
    def turf(self, things, many, thin=None, **kw):
        # Nobody stands up to their knees in grass, and nothing grows into the lens.
        room = lambda x, z: min([1.0] + [max(0.0, (math.hypot(x - a, z - b) - r) * 3) for a, b, r in self.feet]) * (0 if z > 4.1 else 1)
        super().turf(things, many, thin=lambda x, z: (thin(x, z) if thin else 1.0) * room(x, z), **{**kw, 'front': 4.4})
    def strew(self, things, n, x0, x1, z0, z1, tall, clear=None, **kw):
        # Nothing tall right behind the cast either: this picture is a narrow one.
        high = tall[1] if isinstance(tall, tuple) else tall
        super().strew(things, n, x0, x1, z0, z1, tall, clear=lambda x, z: (clear and clear(x, z)) or (high > 1 and abs(x) < 2.1 and z > -7.5), **kw)

def stand_up(p, name, x, near, tall, yaw=0, pose='a', lift=0.0, tilt=0.0, thick=90000, most=150000):
    s = photo.read(name, pose); mesh = photo.mesh_of(name, s); k = tall / mesh['tall']; low = mesh['low']
    z = p.ground(x, near) + lift - (max(low, 0) * k if low > 0 or lift else 0)
    for data in (mesh, photo.coat_of(name + '-hair', s, thick, most)):
        if data is None: continue
        if isinstance(data, bpy.types.Curves):
            shade = data.attributes['shade'].data; c = np.empty(len(shade) * 4, np.float32); shade.foreach_get('color', c); c = c.reshape(-1, 4); c[:, :3] = np.minimum(c[:, :3] * 1.45, 0.85); shade.foreach_set('color', c.ravel())
            data.materials.clear(); data.materials.append(coat())
        o = bpy.data.objects.new(name, data); o.scale = (k, k, k); o.location = (x, -near, z); o.rotation_euler = (0, math.radians(tilt), math.radians(yaw)); bpy.context.scene.collection.objects.link(o)

def coat():
    """Fur in full sun: mostly its own colour, some of it shining through, and a little gloss."""
    if 'coat' in bpy.data.materials: return bpy.data.materials['coat']
    m = bpy.data.materials.new('coat'); m.use_nodes = True; t = photo.Nodes(m.node_tree); shade = photo.attribute(t, 'shade').outputs['Color']
    colour = t.mix(t.add('ShaderNodeHairInfo').outputs['Intercept'], t.mix(1.0, shade, (0.6, 0.55, 0.5, 1), 'MULTIPLY'), shade)
    soft = t.add('ShaderNodeMixShader', {0: 0.3, 1: t.add('ShaderNodeBsdfDiffuse', {'Color': colour}), 2: t.add('ShaderNodeBsdfTranslucent', {'Color': colour})})
    t.put(m.node_tree.nodes['Material Output'].inputs[0], t.add('ShaderNodeMixShader', {0: 0.12, 1: soft, 2: t.add('ShaderNodeBsdfHair', {'Color': (0.5, 0.42, 0.34, 1)})})); return m

def shoot_cover(book, quick):
    t0 = time.time(); page, cast = COVERS[book]; start(); recipes = {}
    for f in sorted(os.listdir(HOME / 'recipes')):
        if f.endswith('.py'): recipes |= importlib.import_module(f[:-3]).PLACES
    p = Outdoors(page, cast); recipes[page](p); photo.NIGHT_NOW[0] = bool(p.night)
    for who in cast: stand_up(p, *who, **(dict(thick=40000, most=60000) if quick else {}))
    for m in bpy.data.materials:  # People are the size of a doll here, and light goes only as deep into them as into a person.
        if not m.name.startswith('surface-'): continue
        skin = m.node_tree.nodes['Principled BSDF']; skin.inputs['Subsurface Scale'].default_value = 0.004
        if photo.KINDS[int(m.name.split('-')[1]) % 64]['name'] == 'tress':  # Real hair glints, it does not shine like a helmet.
            for link in list(skin.inputs['Roughness'].links): m.node_tree.links.remove(link)
            skin.inputs['Roughness'].default_value = 0.72; skin.inputs['Specular IOR Level'].default_value = 0.12
        deep = m.node_tree.nodes.new('ShaderNodeGamma'); deep.inputs['Gamma'].default_value = 1.6 if photo.KINDS[int(m.name.split('-')[1]) % 64]['name'] in ('scales', 'leather') else 1.28; paint_ = skin.inputs['Base Color'].links[0].from_socket  # Film washes colours out in full sun.
        m.node_tree.links.new(paint_, deep.inputs['Color']); m.node_tree.links.new(deep.outputs['Color'], skin.inputs['Base Color'])
        for link in list(skin.inputs['Sheen Weight'].links): m.node_tree.links.remove(link)  # The velvet of toys. Black hair turns white with it.
        skin.inputs['Sheen Weight'].default_value = 0.0
    sc = bpy.context.scene; r = sc.render; f = r.image_settings; c = bpy.data.cameras.new('camera'); eye = bpy.data.objects.new('camera', c); sc.collection.objects.link(eye); sc.camera = eye
    # `VIEW` is what a wide cover sees, from top to bottom. A tall one sees the same, and more sky above it.
    c.sensor_fit = 'VERTICAL'; c.angle_y = 2 * math.atan(math.tan(math.radians(VIEW / 2)) / WIDE); c.shift_y = (1 - WIDE) / 2; c.clip_end = 2000
    eye.location = (0, -8.2, 1.7); eye.rotation_euler = (Vector((0, 0, 1.12)) - eye.location).to_track_quat('-Z', 'Y').to_euler()
    c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, 7.6, 1.1
    k = 0.42 if quick else 1.0; r.resolution_x, r.resolution_y = (int(v * k) for v in SIZE); sc.cycles.samples = 16 if quick else 40; sc.cycles.adaptive_threshold = 0.08 if quick else 0.05
    sc.cycles_curves.shape = 'RIBBONS'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = p.exposure + BRIGHTER.get(book, 0); sc.view_layers[0].use_pass_z = True
    part = next((a[7:] for a in sys.argv if a.startswith('--part=')), None)
    if part: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in part.split(','))
    out = HOME / '.built/covers'; out.mkdir(parents=True, exist_ok=True); stem = str(out / book)
    f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '16'; r.filepath = stem; bpy.ops.render.render(write_still=True)
    f.media_type = 'IMAGE'; f.file_format = 'PNG'; f.color_mode = 'RGB'; f.color_depth = '8'; bpy.data.images['Render Result'].save_render(stem + '.png')
    z = next(v.pixels for part in OpenEXR.File(stem + '.exr', separate_channels=True).parts for n, v in part.channels.items() if n.endswith('Depth.Z')).astype(np.float32)
    # The camera stands four steps closer than it does for a page, so the haze begins closer too.
    lab.grade(Image.open(stem + '.png').convert('RGB'), z + 4, p.haze, p.mist, thick=p.thick, clear_to=p.clear_to).save(stem + '.graded.png')
    done = photo.develop(Path(stem + '.graded.png'))
    if quick or part: done.save(stem + '.jpg', quality=92)
    else: done.save(HOME.parent.parent / f'art/photos/cover-{book}.webp', quality=92, method=6)
    print(book, 'took', round(time.time() - t0), 's', flush=True)

if __name__ == '__main__':
    for name in [a for a in sys.argv[1:] if not a.startswith('--')] or COVERS: shoot_cover(name, '--try' in sys.argv)
