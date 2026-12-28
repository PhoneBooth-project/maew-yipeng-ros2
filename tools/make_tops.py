"""town.json -> tops.npz: how high the town is at every square metre, seen from above (quarters of a metre), for the drone.
uv run --no-project --with numpy --with pillow python -I tools/make_tops.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
D = Path(__file__).resolve().parent.parent / 'ws/src/yipeng_city/data'; t = json.loads((D / 'town.json').read_text()); x0, y0, x1, y1 = t['box']
sheet = Image.new('L', (int(x1 - x0), int(y1 - y0)), 0); d = ImageDraw.Draw(sheet); q = lambda h: min(255, round(h * 4))
for x, y in t['trees']: d.ellipse([x - x0 - 2.2, y - y0 - 2.2, x - x0 + 2.2, y - y0 + 2.2], fill=q(7.6))
for h, ring in sorted([(h, r) for h, _, r in t['houses']] + [(s['top'], s['ring']) for s in t['solids']], key=lambda p: p[0]): d.polygon([(x - x0, y - y0) for x, y in zip(ring[::2], ring[1::2])], fill=q(h))
np.savez_compressed(D / 'tops.npz', top=np.asarray(sheet, np.uint8), origin=[x0, y0]); print(sheet.size, (D / 'tops.npz').stat().st_size // 1000, 'kB')
