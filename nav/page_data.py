"""python3 nav/page_data.py   makes docs/data.json and docs/map.png for the web page out of nav/results and nav/maps/oldtown. Needs numpy and pillow."""
import csv, json, math
from pathlib import Path
import numpy as np
from PIL import Image
here = Path(__file__).resolve().parent; docs = here.parent / 'docs'; out = {}
for key, name in (('crooked', 'loop-ours'), ('taped', 'cal-empty')):
    a = np.array([[float(v) for v in r] for r in list(csv.reader(open(here / f'results/{name}.csv')))[1:]]); way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))])
    k = [int(np.searchsorted(way, m)) for m in np.arange(0, way[-1], 6.)]; out[key] = dict(step=6, true=a[k][:, 1:3].round(1).tolist(), slam=a[k][:, 4:6].round(1).tolist(), wheels=a[k][:, 7:9].round(1).tolist())
runs = json.loads((here / 'results/runs.json').read_text())['rides']; out['exam'] = [[round(r['off'], 2) for r in runs[f'exam{n}']] for n in range(21, 27)]
info = dict(l.split(':', 1) for l in (here / 'maps/oldtown/map.yaml').read_text().splitlines() if ':' in l); r = float(info['resolution']); x0, y0, _ = json.loads(info['origin'])
m = np.array(Image.open(here / 'maps/oldtown/map.png').convert('L')); h, w = m.shape; k = 3; h, w = h // k * k, w // k * k; m = m[m.shape[0] - h:, :w].reshape(h // k, k, w // k, k); wall, seen = (m < 50).any((1, 3)), (m > 250).mean((1, 3)) > .4
g = np.full(wall.shape, 0, np.uint8); g[seen] = 1; g[wall] = 2; im = Image.fromarray(g, 'P'); im.putpalette([217, 219, 216, 255, 255, 255, 31, 36, 40] + [0] * 759); im.save(docs / 'map.png', optimize=True)
out['map'] = [x0, y0, x0 + w * r, y0 + h * r]; (docs / 'data.json').write_text(json.dumps(out, separators=(',', ':'))); print(im.size, (docs / 'data.json').stat().st_size, (docs / 'map.png').stat().st_size)
