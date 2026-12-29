"""python3 nav/manners.py <judge.csv>   did it drive like somebody from here? Metres on a lane, metres against the traffic, and how close it came to the water. Needs numpy, no ROS."""
import csv, math, sys
from pathlib import Path
import numpy as np
src = Path(__file__).resolve().parent.parent / 'ws/src' if (Path(__file__).resolve().parent.parent / 'ws/src').is_dir() else Path('/ws/src')
for p in ('yipeng_city', 'yipeng_traffic', 'yipeng_tuktuk', 'yipeng_guide'): sys.path.insert(0, str(src / p))
from yipeng_city.town import Near, Town, into, room
from yipeng_guide.plan import Planner
town = Town(src / 'yipeng_city/data'); plan = Planner(town); shores = Near(town.shores); walls = Near(town.walls)
for f in sys.argv[1:]:
    a = np.array([[float(v) for v in r] for r in list(csv.reader(open(f)))[1:]]); right = wrong = off = 0.; wet = dry = 99.
    for p, q in zip(a, a[1:]):
        d = math.hypot(q[1] - p[1], q[2] - p[2])
        if d < .02: continue
        h = plan.heading(q[1], q[2])
        if h is None: off += d
        elif math.cos(q[3] - h) < -.25: wrong += d
        else: right += d
        wet = min(wet, room(into(shores(q[1], q[2]), *q[1:4]), 3.3, 1.5)); dry = min(dry, room(into(walls(q[1], q[2]), *q[1:4]), 3.3, 1.5))
    print(f'{f}: with the traffic {right:.0f} m, against it {wrong:.0f} m, beside the lanes {off:.0f} m; closest to the water {wet:.2f} m, to a wall {dry:.2f} m')
