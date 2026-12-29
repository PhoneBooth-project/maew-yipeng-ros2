import math, sys
sys.path[:0] = ['/ws/src/yipeng_tuktuk']
from yipeng_tuktuk.wheels import Wheels

print('seed   faults and chance   chance alone   (449 m, straight)')
for seed in range(1, 7):
    out = []
    for faults in (dict(), dict(size=0, fork=0)):       # as in the town, then with good wheels
        w = Wheels(0, 0, 0, seed=seed, **faults)
        for i in range(1, 4491):
            w.step(i / 10, 0, 0)
        out.append(math.hypot(w.x - 449, w.y))
    print(f'{seed:4}   {out[0]:12.1f} m   {out[1]:12.1f} m')
