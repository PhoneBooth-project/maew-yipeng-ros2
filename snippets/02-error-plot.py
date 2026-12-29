import csv, math
# the same number as the plot of the viewer, out of the judge's file of the ride
rows = [[float(v) for v in r] for r in list(csv.reader(open('/out/nav/live/nav-judge.csv')))[1:]]
start, mark = rows[0][0], 0
stopped = next(r for r in rows if r[1:3] == rows[-1][1:3])[0]   # from here it stands still
print('seconds  metres off (one # is 0.25 m)')
for r in rows:
    t = r[0] - start
    if t >= mark and r[0] < stopped + 10:
        off = math.hypot(r[4] - r[1], r[5] - r[2])
        print(f'{t:6.0f}  {off:6.2f}  {"#" * round(off / 0.25)}')
        mark += 10
print(f'stands still since {stopped - start:.0f} s')
