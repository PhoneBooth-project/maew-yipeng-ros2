"""Does every vehicle look where it drives? The head lamps must sit in front (x > 0) and the red tail lamps behind, in the meshes themselves.
uv run --no-project --with numpy python -I tools/check_front.py"""
import json, struct, sys
from pathlib import Path
import numpy as np
SRC = Path(__file__).resolve().parent.parent / 'ws/src'; size = json.loads((SRC / 'yipeng_city/data/vehicles.json').read_text()); bad = 0

def corners(path):
    b = path.read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); blob = b[28 + n:]; v = g['bufferViews']; a = g['accessors']
    p = np.frombuffer(blob, '<f4', a[0]['count'] * 3, v[0]['byteOffset']).reshape(-1, 3); c = np.frombuffer(blob, 'u1', a[2]['count'] * 4, v[2]['byteOffset']).reshape(-1, 4)[:, :3] / 255
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1), c

for kind, s in size.items():
    p, c = corners(SRC / f'yipeng_traffic/meshes/{kind}_0.glb'); near = lambda q: np.hypot(*(p - q).T[:2]) < .28 if False else (np.abs(p - q) < (.2, .2, .2)).all(1)
    lamp = [c[near(q)] for q in s['lamps']]; tail = [c[near(q)] for q in s['tails']]; back = [c[near((-q[0], q[1], q[2]))] for q in s['lamps']]
    light = np.mean([q.sum(1).max() if len(q) else 0 for q in lamp]); red = np.mean([(q[:, 0] - q[:, 1:].max(1)).max() if len(q) else 0 for q in tail]); wrong = np.mean([(q[:, 0] - q[:, 1:].max(1)).max() if len(q) else 0 for q in [c[near((-q[0], q[1], q[2]))] for q in s['tails']]])
    good = light > 1.5 and red > .3; bad += not good
    print(f"{'ok ' if good else 'BAD'} {kind:10s} brightest corner at the head lamps {light:.2f} of 3, red at the tail lamps {red:.2f}, red at the same spots in front {wrong:.2f}")
sys.exit(bool(bad))
