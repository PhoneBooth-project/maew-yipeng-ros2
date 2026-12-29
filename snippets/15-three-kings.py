import sys, csv, math; sys.path[:0] = ['/nav'] + [f'/ws/src/yipeng_{p}' for p in ('city', 'traffic')]
import numpy as np
from bend import Bend
from yipeng_city.town import Town
rows = [[float(v) for v in r] for r in list(csv.reader(open('/nav/results/exam21.csv')))[1:]]
bend = Bend(rows)                      # one ride: where it was, and where it believed to be
x, y, yaw = Town('/ws/src/yipeng_city/data').places['threekings']['kerb']
a = bend.a; d = np.hypot(a[:, 1] - x, a[:, 2] - y); k = np.argsort(d)[:6]
w = 1 / (d[k] + 1); w /= w.sum()
print(f'true kerb at the Three Kings: {x:.1f} {y:.1f}')
print(f"{'away':>6}{'weight':>8}{'believed - true, east':>25}{'north':>8}")
for i, v in zip(k, w):
    print(f'{d[i]:5.1f}m{v:8.2f}{a[i, 4] - a[i, 1]:23.2f}m{a[i, 5] - a[i, 2]:7.2f}m')
bx, by, byaw = bend(x, y, yaw)
print(f'on the map: {bx:.1f} {by:.1f}, that is {math.hypot(bx - x, by - y):.2f} m away from the true kerb')
