"""Fetches scans and photographs for the places. Everything goes to studio/places/.found, which is not kept with the code.

python3 studio/places/fetch.py model:island_tree_02:1k texture:asphalt_02:2k hdri:golden_gate_hills:8k   # Poly Haven, CC0
python3 studio/places/fetch.py house:h-york:6ae7775d2b21417f8bb6aa3d821d294b                              # Objaverse, by its number
"""
import gzip, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.found')
def curl(url, to):
    if os.path.exists(to) and os.path.getsize(to): return
    os.makedirs(os.path.dirname(to), exist_ok=True)
    subprocess.run(['curl', '-sfL', '-m', '110', '--retry', '3', '-o', to, url], check=True)
def one(want):
    kind, name, res = want.split(':')
    if kind == 'house':
        curl('https://huggingface.co/datasets/allenai/objaverse/resolve/main/object-paths.json.gz', f'{ROOT}/object-paths.json.gz')
        path = json.load(gzip.open(f'{ROOT}/object-paths.json.gz'))[res]
        curl(f'https://huggingface.co/datasets/allenai/objaverse/resolve/main/{path}', f'{ROOT}/{name}/model.glb')
        return want
    files = json.loads(subprocess.run(['curl', '-s', '-m', '30', f'https://api.polyhaven.com/files/{name}'], capture_output=True).stdout)
    jobs = []
    if kind == 'hdri': jobs.append((files['hdri'][res]['exr']['url'], f'{ROOT}/{name}/{name}_{res}.exr'))
    elif kind == 'model':
        g = files['gltf'].get(res) or files['gltf'][sorted(files['gltf'])[0]]; g = g['gltf']
        jobs.append((g['url'], f'{ROOT}/{name}/{name}.gltf'))
        for path, f in g['include'].items(): jobs.append((f['url'], f'{ROOT}/{name}/{path}'))
    else:
        for part in ('Diffuse', 'nor_gl', 'Rough', 'AO', 'Displacement'):
            if part in files and res in files[part]: jobs.append((files[part][res]['jpg' if 'jpg' in files[part][res] else 'png']['url'], f'{ROOT}/{name}/{part}.' + ('jpg' if 'jpg' in files[part][res] else 'png')))
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: curl(*j), jobs))
    return f'{want} {sum(os.path.getsize(j[1]) for j in jobs) / 1e6:.0f} MB'
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, sys.argv[1:]): print(r, flush=True)
