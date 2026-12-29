import numpy as np

print('wheels alone, metres off after so many metres driven')
print(f"{'run':<12}{'500 m':>8}{'1000 m':>9}{'2500 m':>9}")
for n in ('loop-ours', 'cal-empty', 'cal-cars', 'cal-cars-strict'):
    a = np.loadtxt(f'/nav/results/{n}.csv', delimiter=',', skiprows=1)
    way = np.r_[0, np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]
    off = np.hypot(a[:, 7] - a[:, 1], a[:, 8] - a[:, 2])
    at = [off[min(np.searchsorted(way, m), len(off) - 1)] for m in (500, 1000, 2500)]
    print(f'{n:<12}' + ''.join(f'{v:8.1f} ' for v in at))
