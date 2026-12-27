"""Makes somebody larger: python3 studio/shots/larger.py <in.glb> <out.glb> <times>. Every place, every bone and every morph, so that nobody has to be scaled while they move."""
import json
import struct
import sys

import numpy as np

src, out, k = sys.argv[1], sys.argv[2], float(sys.argv[3]); b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); data = bytearray(b[20 + n + 8:]); done = set()


def scale(i, matrix=False):
    if i in done: return
    done.add(i); a = j['accessors'][i]; assert a['componentType'] == 5126; w = {'VEC3': 3, 'MAT4': 16}[a['type']]; places = [(a['bufferView'], a.get('byteOffset', 0), a['count'])] if 'bufferView' in a else []
    if 'sparse' in a: q = a['sparse']['values']; places.append((q['bufferView'], q.get('byteOffset', 0), a['sparse']['count']))
    for e in ('min', 'max'):
        if e in a and not matrix: a[e] = [x * k for x in a[e]]
    for view, start, count in places:
        v = j['bufferViews'][view]; assert 'byteStride' not in v; o = v.get('byteOffset', 0) + start; q = np.frombuffer(data, np.float32, count * w, o).reshape(-1, w).copy()
        if matrix: q[:, 12:15] *= k
        else: q *= k
        data[o:o + q.nbytes] = q.astype(np.float32).tobytes()


for m in j['meshes']:
    for p in m['primitives']:
        scale(p['attributes']['POSITION'])
        for t in p.get('targets', []):
            if 'POSITION' in t: scale(t['POSITION'])
for s in j.get('skins', []): scale(s['inverseBindMatrices'], True)
for d in j['nodes']:
    if 'translation' in d: d['translation'] = [x * k for x in d['translation']]
t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); data += b'\0' * (-len(data) % 4); open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(data)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(data), b'BIN\0') + bytes(data)); print('larger', len(done))
