import numpy as np

a = np.loadtxt('/nav/results/first.csv', delimiter=',', skiprows=1)
way = np.r_[0, np.cumsum(np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2])))]   # metres really driven
wheels = np.hypot(a[:, 7] - a[:, 1], a[:, 8] - a[:, 2])
slam = np.hypot(a[:, 4] - a[:, 1], a[:, 5] - a[:, 2])
print(f"{'metres driven':>13}{'wheels alone, off':>20}{'SLAM, off':>12}")
for far in (50, 100, 200, 300, 400, way[-1]):
    i = min(np.searchsorted(way, far), len(a) - 1)
    print(f'{way[i]:13.0f}{wheels[i]:18.1f} m{slam[i]:10.1f} m')
