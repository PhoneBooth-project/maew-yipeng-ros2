import numpy as np

# compare where it IS now with where it WAS half a second ago: the same tuk-tuk, no fault at all
a = np.loadtxt('/nav/results/first.csv', delimiter=',', skiprows=1)
dt = np.diff(a[:, 0])
d = np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2]))
moving = d > .1
print(f'time between two lines of the file: {np.median(dt):.1f} s')
print(f'metres it moved in that time, while moving: median {np.median(d[moving]):.2f}, '
      f'most {d.max():.2f}')
print(f'fastest: {(d / dt).max():.1f} m/s')
