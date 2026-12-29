import sys, math; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
import numpy as np
from yipeng_city.town import Town
from yipeng_tuktuk.body import Body, SCAN_X
from yipeng_tuktuk.lidar import Lidar, MAST
town = Town('/ws/src/yipeng_city/data')
x, y, yaw = 756.663, 327.102, 2.892          # far2: standing, a second before it backed into a wall
body, c, s = Body(town, x, y, yaw), math.cos(yaw), math.sin(yaw)
w = np.asarray(town.walls)                   # every wall of the town: x1 y1 x2 y2
t = np.linspace(0, 1, 400)[None, :, None]
p = (w[:, None, :2] + (w[:, None, 2:] - w[:, None, :2]) * t).reshape(-1, 2) - (x, y)
wall = np.stack([p @ (c, s), p @ (-s, c)], 1)   # seen from the tuk-tuk: x ahead, y left
r = body.scan(); a = body.angles; ok = np.isfinite(r)
scan = np.stack([SCAN_X + r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok])], 1)
q = Lidar(town).look(x, y, yaw)[0]           # x y z brightness, from the LiDAR
z, d = q[:, 2] + 2.12 + .12, np.linalg.norm(q[:, :3], axis=1)   # height as the costmap has it
q = q[(z > .35) & (z < 1.9) & (d > 1.9) & (d < 14)]             # the filters of nav.yaml
lidar = q[:, :2] + (MAST[0], 0)
def draw(seen):
    g = np.full((20, 20), '.')
    for pts, mark in ((wall, '-'), (seen, '#')):
        i, j = np.floor((3 - pts[:, 0]) / .5).astype(int), np.floor((5 - pts[:, 1]) / .5).astype(int)
        k = (i >= 0) & (i < 20) & (j >= 0) & (j < 20); g[i[k], j[k]] = mark
    for i in range(20):
        for j in range(20):
            if -1.65 < 2.75 - i * .5 < 1.65 and -.75 < 4.75 - j * .5 < .75: g[i, j] = 'T'
    return [' '.join(row) for row in g]
print(f"{'SCANNER on the nose':39}    LiDAR on the roof      (up = ahead, 1 step = 0.5 m)")
for l, m in zip(draw(scan), draw(lidar)): print(l, '     ', m)
print('T tuk-tuk   # a wall this eye sees   - a wall that is there, this eye does not see it')
behind = lambda pts: int(((pts[:, 0] < -1.65) & (np.abs(pts[:, 1]) < 3)).sum())
print(f'points behind the tail, 3 m to each side: scanner {behind(scan)}, LiDAR {behind(lidar)}')
print(f'beams that point further back than 135 degrees: {(np.abs(a) > math.radians(135.01)).sum()} of {len(a)}')
