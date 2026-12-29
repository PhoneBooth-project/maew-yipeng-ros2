import numpy as np

a = np.loadtxt('/nav/results/first.csv', delimiter=',', skiprows=1)
v = np.hypot(np.diff(a[:, 1]), np.diff(a[:, 2])) / np.diff(a[:, 0])
v = np.median(v[v > 1])
print(f'the usual speed of the first ride: {v:.1f} m/s')
for name, every, far in (('as it comes', .5, .5), ('ours', .1, 1.0)):
    print(f'{name:<12} minimum_time_interval {every} s = {v * every:.1f} m of road; '
          f'minimum_travel_distance {far} m')
