import numpy as np
from yipeng_nav.judge import sums   # the judge's own sum, on the rides it wrote down

# one line: t, true x y yaw, believed x y yaw, wheels x y yaw
print(f"{'run':<14}{'samples':>8}{'rms':>7}{'median':>8}{'p95':>7}{'worst':>7}{'end':>7}")
for name in ('first', 'loop-ours', 'loop-traffic'):
    rows = np.loadtxt(f'/nav/results/{name}.csv', delimiter=',', skiprows=1)
    b = sums(rows)['believed']
    print(f"{name:<14}{len(rows):8d}{b['rms']:7.1f}{b['median']:8.1f}{b['p95']:7.1f}"
          f"{b['most']:7.1f}{b['end']:7.1f}")
