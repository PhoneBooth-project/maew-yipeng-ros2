import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
import numpy as np
from yipeng_city.town import Town, into, scan

town = Town('/ws/src/yipeng_city/data')
walls = np.asarray(town.walls, float).reshape(-1, 4)
beams = np.radians(np.linspace(-135, 135, 121))

def score(x, y, yaw, dist):
    """Likelihood field: every beam's end, put at this pose: is a wall there?"""
    near = into(walls, x, y, yaw)
    hit = np.isfinite(dist)                                  # beams that met a wall
    p = np.stack([np.cos(beams[hit]), np.sin(beams[hit])], 1) * dist[hit, None]
    a, d = near[:, :2], near[:, 2:] - near[:, :2]
    k = np.clip(((p[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    off = np.linalg.norm(p[:, None] - a - k[..., None] * d, axis=2).min(1)
    return np.exp(-off ** 2 / (2 * .3 ** 2)).mean()          # sigma_hit: 0.3

run = np.loadtxt('/nav/results/n4.csv', delimiter=',', skiprows=1)
way = np.r_[0, np.cumsum(np.hypot(*np.diff(run[:, 1:3], axis=0).T))]
print('score of a wrong guess (1.00 = every beam ends on a wall)')
print(f"{'driven':>8}{'right':>7}{'1 m ahead':>11}{'1 m to the side':>17}")
for m in (40, 100, 200, 300, 400):
    _, x, y, yaw = run[np.searchsorted(way, m), :4]
    c, s = np.cos(yaw), np.sin(yaw)
    seen = scan(into(walls, x, y, yaw), beams, 30.)
    print(f'{m:6} m{score(x, y, yaw, seen):7.2f}{score(x + c, y + s, yaw, seen):11.2f}'
          f'{score(x - s, y + c, yaw, seen):17.2f}')
