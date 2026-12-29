import csv, math
rows = [[float(v) for v in r] for r in list(csv.reader(open('/nav/results/exam21.csv')))[1:]]
way, next_at, last = 0.0, 0.0, rows[0]
print(f"{'driven':>7}{'true place':>18}{'believed - true: east':>25}{'north':>8}{'metres':>8}")
for r in rows:
    way += math.hypot(r[1] - last[1], r[2] - last[2]); last = r
    if way >= next_at:
        e, n = r[4] - r[1], r[5] - r[2]; next_at += 150
        print(f'{way:6.0f}m{r[1]:10.0f}{r[2]:8.0f}{e:23.2f}m{n:7.2f}m{math.hypot(e, n):7.2f}m')
