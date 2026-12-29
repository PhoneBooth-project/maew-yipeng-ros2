import sys; sys.path[:0] = ['/ws/src/yipeng_city', '/ws/src/yipeng_tuktuk']
import csv
from yipeng_city.town import Town, Near, into, room
from yipeng_tuktuk.body import LONG, WIDE

shores = Town('/ws/src/yipeng_city/data').shores
for run, what in (('n2', 'mask after the inflation'), ('n4', 'mask before the inflation')):
    near = Near(shores); best = (99., 0., 0.)
    for r in csv.reader(open(f'/nav/results/{run}.csv')):
        if r[0] == 't': continue
        t, x, y, yaw = (float(v) for v in r[:4])
        d = room(into(near(x, y), x, y, yaw), LONG, WIDE)
        if d < best[0]: best = (d, x, y)
    print(f'{run} ({what}): body {best[0]:.2f} m from the water at x {best[1]:.0f}, y {best[2]:.0f}')
