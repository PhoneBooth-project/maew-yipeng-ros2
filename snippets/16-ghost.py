import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'traffic', 'tuktuk')]
import math, numpy as np
from yipeng_city.town import Town, into, scan
from yipeng_traffic.sim import Traffic
from yipeng_tuktuk.body import Body, SCAN_X, SCAN_FAR
town = Town('/ws/src/yipeng_city/data'); x, y, a = 786.5, 347., math.pi / 2   # before the market
body = Body(town, x, y, a); cars = Traffic(town.roads, town.vehicles, 90, 1, town.walls)
cars.obstacles = [(x, y, a, 1.65, .75, 0.)]
sx, sy = x + SCAN_X * math.cos(a), y + SCAN_X * math.sin(a)
empty = scan(into(body.walls(sx, sy), sx, sy, a), body.angles, SCAN_FAR)
cell = lambda r, b: (int((sx + r * math.cos(a + b)) / .6), int((sy + r * math.sin(a + b)) / .6))
wall = {cell(r, b) for r, b in zip(empty, body.angles) if np.isfinite(r)}; ghost = set()
for i in range(1200):   # two minutes of traffic, one look every half second
    cars.step(.1)
    if i % 5: continue
    body.others = [(c.x, c.y, c.yaw, 2 * c.half, 2 * c.w) for c in cars.cars]
    for r, b, e in zip(body.scan(), body.angles, empty):
        if np.isfinite(r) and r < e - .5: ghost.add(cell(r, b))
print(f'240 looks. cells with a wall: {len(wall)}, cells where only a vehicle was: {len(ghost - wall)}')
for j in range(int(372 / .6), int(345 / .6), -2):   # top is north; one letter is 0.6 x 1.2 m
    row = ''
    for i in range(int(774 / .6), int(800 / .6)):
        here = {(i, j), (i, j - 1)}
        row += '#' if here & wall else '@' if here & ghost else '.'
    print(row)
print('# wall or house   @ a vehicle drove here, nothing stands   . neither')
