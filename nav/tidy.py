"""python3 /nav/tidy.py <folder of a map> [survey judge.csv]   fills the grey specks of a map that slam_toolbox saved: spots thinner than a metre between seen ground that no beam happened to hit.
A tuk-tuk that must not drive over unknown ground is stopped by a single one of them, even in the gate it came through. With a survey: where the tuk-tuk itself has driven, the ground is free, whatever the scanner says. On a square without walls within 30 m no beam comes back, and slam_toolbox leaves
the very spot it stands on grey. Keeps the old picture as map_raw.pgm. Needs numpy, no ROS."""
import csv, json, shutil, sys
from pathlib import Path
import numpy as np

f = Path(sys.argv[1]) / 'map.pgm'; raw = f.with_name('map_raw.pgm')
if not raw.exists(): shutil.copy(f, raw)
b = raw.read_bytes(); parts, i = [], 0
while len(parts) < 4:
    j = b.index(b'\n', i); parts += [] if b[i:i + 1] == b'#' else b[i:j].split(); i = j + 1
w, h = int(parts[1]), int(parts[2]); m = np.frombuffer(b, np.uint8, w * h, i).reshape(h, w).copy(); grey = (m > 50) & (m < 250); K = 5


def every(a, k):
    """True where the k x k square that begins there is all true."""
    s = np.pad(a.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0))); return s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k] == k * k


full = every(grey, K); large = np.zeros((h + K, w + K), np.int32); large[:h - K + 1, :w - K + 1] = full   # squares of unknown ground, spread out again to all their cells
c = np.pad(large.cumsum(0).cumsum(1), ((K, 0), (K, 0))); large = (c[K:K + h, K:K + w] - c[:h, K:K + w] - c[K:K + h, :w] + c[:h, :w]) > 0
speck = grey & ~large; m[speck] = 254; track = np.zeros_like(grey)
if len(sys.argv) > 2:
    y = dict(l.split(':', 1) for l in f.with_name('map.yaml').read_text().splitlines() if ':' in l); r = float(y['resolution']); ox, oy, _ = json.loads(y['origin']); WIDE = 1.9   # metres to each side of the middle of the tuk-tuk
    a = np.array([[float(v) for v in q[4:6]] for q in list(csv.reader(open(sys.argv[2])))[1:]]); n = int(WIDE / r); keep = [0]
    for i in range(len(a)):
        if np.hypot(*(a[i] - a[keep[-1]])) > .5: keep.append(i)
    for x, z in a[keep]:
        i, j = int((x - ox) / r), h - 1 - int((z - oy) / r); track[max(0, j - n):j + n + 1, max(0, i - n):i + n + 1] = True
    track &= m > 50; m[track & (m < 250)] = 254
f.write_bytes(b'P5\n%d %d\n255\n' % (w, h) + m.tobytes()); print(f'{speck.sum() * .04:.0f} m2 of specks filled, {(track & grey & large).sum() * .04:.0f} m2 under its own wheels, {((m > 50) & (m < 250)).mean():.0%} of the picture stays unknown')
