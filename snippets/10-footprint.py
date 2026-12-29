import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
import math
from yipeng_tuktuk.body import LONG, WIDE, AXLE, BASE, LOCK

front, back, side = LONG / 2 + AXLE, -(LONG / 2 - AXLE), WIDE / 2
print(f'body {LONG} x {WIDE} m, rear axle {AXLE} m behind the middle')
print('footprint seen from the rear axle (x ahead, y left):')
for x, y in ((front, side), (front, -side), (back, -side), (back, side)):
    print(f'  [{x:5.2f}, {y:5.2f}]')
pad = 0.05   # footprint_padding in nav.yaml
print(f'nearest edge from the axle, with padding: {min(side, -back) + pad:.2f} m  (inscribed radius)')
print(f'farthest corner from the axle:            {math.hypot(front + pad, side + pad):.2f} m')
print(f'tightest turn: {BASE} / tan({LOCK}) = {BASE / math.tan(LOCK):.2f} m, the planner is told 3.2 m')
