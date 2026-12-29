import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
import numpy as np
from yipeng_city.town import Town, into, room
from yipeng_tuktuk.body import Body, LONG, WIDE
town = Town('/ws/src/yipeng_city/data')
a = np.loadtxt('/nav/results/first.csv', delimiter=',', skiprows=1)

print('the first ride: beams that came back on each side, one look every 16 lines, after the start')
print(f"{'x':>7}{'y':>8}{'left':>6}{'right':>7}{'water within':>14}")
for t, x, y, yaw in a[16::16, :4]:
    body = Body(town, x, y, yaw); back = np.isfinite(body.scan())
    water = room(into(body.shores(x, y), x, y, yaw), LONG, WIDE)
    near = f'{water:.1f} m' if water < 100 else '-'
    print(f'{x:7.0f}{y:8.0f}{back[body.angles > 0].sum():6d}{back[body.angles < 0].sum():7d}'
          f'{near:>14}')
