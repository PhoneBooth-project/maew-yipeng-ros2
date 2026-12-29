import numpy as np

def load(n): return np.loadtxt(f'/nav/results/{n}.csv', delimiter=',', skiprows=1)

slam, amcl = load('first'), load('n4')      # n4 rides on the map that 'first' drew
way = np.r_[0, np.cumsum(np.hypot(*np.diff(amcl[:, 1:3], axis=0).T))]
print('metres east, north: how wrong at the same true place')
print(f"{'driven':>7}{'true place':>13}{'SLAM, while drawing':>22}{'AMCL, on that map':>20}")
for m in (47, 100, 200, 250, 300, 350, 400, 450):
    a = amcl[np.searchsorted(way, m)]
    s = slam[np.argmin(np.hypot(*(slam[:, 1:3] - a[1:3]).T))]   # nearest true place
    es, ea = s[4:6] - s[1:3], a[4:6] - a[1:3]
    print(f'{m:5} m  ({a[1]:4.0f},{a[2]:4.0f}){es[0]:13.1f}, {es[1]:4.1f}'
          f'{ea[0]:14.1f}, {ea[1]:4.1f}')
