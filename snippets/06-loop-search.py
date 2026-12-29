import numpy as np

# how far from the truth was the believed place, and after how many metres of driving
print(f"{'run':<14}{'more than 3 m off':>20}{'more than 25 m off':>21}")
for name in ('loop-default', 'loop-ours'):
    a = np.loadtxt(f'/nav/results/{name}.csv', delimiter=',', skiprows=1)
    way = np.r_[0, np.cumsum(np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2])))]
    off = np.hypot(a[:, 4] - a[:, 1], a[:, 5] - a[:, 2])
    first = [f'after {way[off > m][0]:.0f} m' if (off > m).any() else 'never' for m in (3, 25)]
    print(f'{name:<14}{first[0]:>20}{first[1]:>21}')
