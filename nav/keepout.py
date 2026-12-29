"""python3 /nav/keepout.py <map.yaml> <out name> [margin] [another water.json]   a mask of the size of a map: black where there is water. The scanner sees nothing on the moat, its map stays grey there.
The water comes from the open map data of the town, as somebody would draw it in who has looked at a town map.
Everywhere else the mask says "unknown" (grey, 205), never "free": the KeepoutFilter of Nav2 writes whatever the mask knows over what the map does not know, and a white mask
turned 90 % of the town from unknown into free."""
import json, sys
from pathlib import Path
import numpy as np

rings = json.loads(Path(sys.argv[4] if len(sys.argv) > 4 else '/ws/src/yipeng_city/data/water.json').read_text())['rings']
src, out = Path(sys.argv[1]), Path(sys.argv[2]); margin = float(sys.argv[3]) if len(sys.argv) > 3 else .3
info = dict(l.split(':', 1) for l in src.read_text().splitlines() if ':' in l); res = float(info['resolution']); x0, y0, _ = json.loads(info['origin'])
b = src.with_name(info['image'].strip()).read_bytes()   # only its size is wanted, png or pgm
if b[:4] == b'\x89PNG': w, h = int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')
else: w, h = map(int, [l for l in b[:200].split(b'\n') if not l.startswith(b'#')][1].split()[:2])
X = x0 + (np.arange(w) + .5) * res; wet = np.zeros((h, w), bool)
for ring in rings:
    p = np.asarray(ring, float).reshape(-1, 2); q = np.roll(p, -1, 0)
    if p[:, 0].max() < x0 or p[:, 0].min() > x0 + w * res or p[:, 1].max() < y0 or p[:, 1].min() > y0 + h * res: continue
    for j in range(h):   # row by row: how many edges lie to the left
        y = y0 + (j + .5) * res; on = (p[:, 1] > y) != (q[:, 1] > y)
        if on.any(): a, b = p[on], q[on]; wet[j] ^= (np.sort(a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1]))[:, None] < X[None]).sum(0) % 2 == 1
for _ in range(round(margin / res)): wet = wet | np.roll(wet, 1, 0) | np.roll(wet, -1, 0) | np.roll(wet, 1, 1) | np.roll(wet, -1, 1)
out.with_suffix('.pgm').write_bytes(b'P5\n%d %d\n255\n' % (w, h) + np.where(wet[::-1], 0, 205).astype(np.uint8).tobytes())
out.with_suffix('.yaml').write_text(f'image: {out.name}.pgm\nmode: trinary\nresolution: {res}\norigin: [{x0}, {y0}, 0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n')
print(f'{w} x {h} cells, {wet.mean():.1%} of them water')
