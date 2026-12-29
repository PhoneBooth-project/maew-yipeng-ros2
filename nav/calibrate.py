"""python3 nav/calibrate.py <judge.csv> [metres]   a tape measure and a compass: how far did it really go, how far do the wheels say, and how much did the wheels turn that nobody turned?
Uses only the first metres of a ride (default 300), the way one would do it on a car park. Prints the launch arguments."""
import csv, math, sys
import numpy as np
BASE = 2.08
a = np.array([[float(v) for v in r] for r in list(csv.reader(open(sys.argv[1])))[1:]]); far = float(sys.argv[2]) if len(sys.argv) > 2 else 300.
way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a[:, 1:3], axis=0).T))]); a = a[way <= far]; real = way[way <= far][-1]
says = np.hypot(*np.diff(a[:, 7:9], axis=0).T).sum(); size = says / real - 1
turn = np.unwrap(a[:, 9] - a[:, 3]); turn = turn[-1] - turn[0]; fork = math.degrees(math.atan(turn / says * BASE))
print(f'{real:.1f} m by tape, {says:.1f} m by the wheels: they count {size:+.2%}. The wheels also claim a turn of {math.degrees(turn):+.1f} degrees that never was: the fork stands {fork:+.3f} degrees off.')
print(f'book_size:={size:.4f} book_fork:={fork:.4f}')
