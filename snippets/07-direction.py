import numpy as np

RUNS = ['town-ours', 'town-strict', 'town-noloop', 'loop-traffic']
print('metres off / degrees the heading is wrong, while SLAM draws among 90 vehicles')
print(f"{'driven':>7}" + ''.join(f'{n:>15}' for n in RUNS))
data = {}
for n in RUNS:
    a = np.loadtxt(f'/nav/results/{n}.csv', delimiter=',', skiprows=1)
    way = np.r_[0, np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]
    off = np.hypot(a[:, 4] - a[:, 1], a[:, 5] - a[:, 2])
    turned = np.degrees(np.angle(np.exp(1j * (a[:, 6] - a[:, 3]))))
    data[n] = way, off, turned
for m in (500, 1000, 1500, 1900, 2100, 2300, 2450):
    row = f'{m:>5} m'
    for way, off, turned in data.values():
        i = np.searchsorted(way, m)
        row += f'{off[i]:8.1f} /{turned[i]:+5.1f}'
    print(row)
