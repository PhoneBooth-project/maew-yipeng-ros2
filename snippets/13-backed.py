import sys, csv, math; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
from yipeng_city.town import Town, Near, into, room
town = Town('/ws/src/yipeng_city/data'); walls = Near(town.walls)
rows = [[float(v) for v in r] for r in list(csv.reader(open('/nav/results/far2.csv')))[1:]]
print(f"{'seconds':>8}{'m/s':>7}{'nose turns':>12}{'room to a wall':>17}")
for p, q in zip(rows[434:442], rows[435:443]):
    ahead = (q[1] - p[1]) * math.cos(q[3]) + (q[2] - p[2]) * math.sin(q[3])
    turn = math.degrees(math.remainder(q[3] - p[3], 2 * math.pi))
    near = room(into(walls(q[1], q[2]), *q[1:4]), 3.3, 1.5)
    print(f'{q[0]:8.1f}{ahead / (q[0] - p[0]):7.2f}{turn:8.1f} deg{near:15.2f} m')
