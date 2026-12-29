import csv, math
# the first ride of the night: true place, and what the wheels alone say
rows = [[float(v) for v in r] for r in list(csv.reader(open('/nav/results/first.csv')))[1:]]
way, mark = 0.0, 50
print('driven   wheels off   heading off')
for a, b in zip(rows, rows[1:]):
    way += math.hypot(b[1] - a[1], b[2] - a[2])
    if way >= mark or b is rows[-1]:
        off = math.hypot(b[7] - b[1], b[8] - b[2])
        turn = math.degrees(math.remainder(b[9] - b[3], 2 * math.pi))
        print(f'{way:4.0f} m   {off:6.1f} m     {turn:+6.1f} degrees')
        mark += 50
