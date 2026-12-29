import numpy as np

a = np.loadtxt('/nav/results/n4.csv', delimiter=',', skiprows=1)
way = np.r_[0, np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]
c, s = np.cos(a[:, 3]), np.sin(a[:, 3])            # which way the tuk-tuk points
dx, dy = a[:, 4] - a[:, 1], a[:, 5] - a[:, 2]      # believed minus true
along, across = dx * c + dy * s, dy * c - dx * s
print(f"{'driven':>7}{'along the road':>17}{'across it':>12}   (metres off)")
for m in (47, 100, 200, 300, 400, way[-1]):
    i = min(np.searchsorted(way, m), len(a) - 1)
    print(f'{way[i]:5.0f} m{along[i]:+17.1f}{across[i]:+12.1f}')
