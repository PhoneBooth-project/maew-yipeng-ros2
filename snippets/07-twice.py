import numpy as np

print('one true place passed twice: how far apart does each map draw it?')
for n in ('town-ours', 'town-strict', 'town-noloop', 'loop-traffic'):
    a = np.loadtxt(f'/nav/results/{n}.csv', delimiter=',', skiprows=1)
    way = np.r_[0, np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]
    # the second time: more than 400 m later, within 4 m of where it was before
    pairs = []
    for i in range(len(a)):
        near = np.hypot(*(a[:, 1:3] - a[i, 1:3]).T)
        before = np.where((near < 4) & (way < way[i] - 400))[0]
        if len(before):
            j = before[np.argmin(near[before])]
            pairs.append((near[j], i, j))
    _, i, j = min(pairs)
    error = a[:, 4:6] - a[:, 1:3]        # where it believes to be, minus where it is
    apart = np.hypot(*(error[i] - error[j]))
    print(f'{n:<13} at {way[j]:4.0f} m and {way[i]:4.0f} m,'
          f' near ({a[i,1]:.0f}, {a[i,2]:.0f}): drawn {apart:5.1f} m apart')
