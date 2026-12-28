"""vehicles.npz -> one .glb for every kind and paint, and the tuk-tuk in parts. glTF wants y up: ROS (x, y, z) is written as (x, z, -y), and a
viewer that keeps to glTF turns it back. uv run --no-project --with numpy python -I tools/make_meshes.py"""
import json, struct
from pathlib import Path
import numpy as np
SRC = Path(__file__).resolve().parent.parent / 'ws/src'; D = SRC / 'yipeng_city/data'
npz, kinds = np.load(D / 'vehicles.npz'), json.loads((D / 'vehicles.json').read_text())

def write(path, tri, rgb):
    v = np.stack([tri[..., 0], tri[..., 2], -tri[..., 1]], -1).reshape(-1, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    n = np.repeat(np.stack([n[:, 0], n[:, 2], -n[:, 1]], -1), 3, 0)
    c = np.repeat(np.clip(rgb, 0, 1) ** 2.2, 3, 0)   # the colours of the kit are for the screen, glTF wants linear ones
    key = np.concatenate([np.round(v * 500), np.round(n * 6), np.round(c * 255)], 1).astype(np.int32)
    _, first, idx = np.unique(key, axis=0, return_index=True, return_inverse=True); idx = idx.reshape(-1)
    v, n = v[first].astype('<f4'), n[first]; n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype('<f4')
    c = np.concatenate([np.round(c[first] * 255), np.full((len(v), 1), 255)], 1).astype('u1'); idx = idx.astype('<u2')
    parts, views = [v.tobytes(), n.tobytes(), c.tobytes(), idx.tobytes() + b'\0' * (-idx.nbytes % 4)], []; at = 0
    for i, p in enumerate(parts): views.append(dict(buffer=0, byteOffset=at, byteLength=len(p), target=34963 if i == 3 else 34962)); at += len(p)
    a = lambda i, t, k, **q: dict(bufferView=i, componentType=t, count=k, **q)
    j = dict(asset=dict(version='2.0', generator='yipeng ros2'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)], materials=[dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8), doubleSided=True)],
             meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, COLOR_0=2), indices=3, material=0)])], buffers=[dict(byteLength=at)], bufferViews=views,
             accessors=[a(0, 5126, len(v), type='VEC3', min=v.min(0).tolist(), max=v.max(0).tolist()), a(1, 5126, len(v), type='VEC3'), a(2, 5121, len(v), type='VEC4', normalized=True), a(3, 5123, len(idx), type='SCALAR')])
    j = json.dumps(j).encode(); j += b' ' * (-len(j) % 4); path.parent.mkdir(exist_ok=True)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + at) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', at, b'BIN\0') + b''.join(parts))

def part(kind, name, paint=None):
    t, c = npz[f'{kind}/{name}/tri'], npz[f'{kind}/{name}/rgb']
    return t, c * np.array(paint) / 255 if paint is not None else c

total = 0
for kind, k in kinds.items():
    rest = sorted({f.split('/')[1] for f in npz.files if f.startswith(kind + '/')} - {'Paint'})
    if kind == 'tuktuk':
        for i in (1, 2, 3): write(SRC / f'yipeng_tuktuk/meshes/wheel{i}.glb', *part(kind, f'Wheel{i}'))
        side = [(t + np.array([0, w['p'][1], 0], np.float32), c) for w in k['wheels'][1:] for t, c in [part(kind, w['n'])]]
        write(SRC / 'yipeng_traffic/meshes/tuktuk_front.glb', *part(kind, 'Wheel1')); write(SRC / 'yipeng_traffic/meshes/tuktuk_rear.glb', *map(np.concatenate, zip(*side)))
    else:
        for r in ('Front', 'Rear'): write(SRC / f'yipeng_traffic/meshes/{kind}_{r.lower()}.glb', *part(kind, r))
    for i, paint in enumerate(k['paints']):
        body = [part(kind, 'Paint', paint), part(kind, 'Trim')] + [part(kind, r) for r in rest if r == 'Rider']
        if kind == 'tuktuk' and i == 0: write(SRC / 'yipeng_tuktuk/meshes/body.glb', *map(np.concatenate, zip(*body)))
        f = SRC / f'yipeng_traffic/meshes/{kind}_{i}.glb'; write(f, *map(np.concatenate, zip(*body))); total += f.stat().st_size
print(f'{total / 1e6:.2f} MB of vehicles')
