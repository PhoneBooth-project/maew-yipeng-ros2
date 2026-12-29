"""python3 nav/water.py <look.npz> [keepout.yaml]   what does the map of Nav2 say about the water: free, unknown or forbidden? look.npz comes from nav/look.py. Needs numpy and pillow."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
d = np.load(sys.argv[1]); f = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent / 'maps/oldtown/keepout.yaml'); info = dict(l.split(':', 1) for l in f.read_text().splitlines() if ':' in l)
wet = np.array(Image.open(f.with_name(info['image'].strip())).convert('L'))[::-1] < 100; cost = d['global']; assert wet.shape == cost.shape, (wet.shape, cost.shape); a = .04
for name, k in (('free, it would drive there', (cost >= 0) & (cost < 99)), ('unknown, it would not', cost < 0), ('forbidden or too close', cost >= 99)): print(f'{(wet & k).sum() * a:7.0f} m2 of water: {name}')
