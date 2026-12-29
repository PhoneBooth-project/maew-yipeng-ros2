import csv, json, math

goal = (761.4, -55.8, 1.489)   # the true kerb at Tha Phae Gate (places.json of the town)
rows = [[float(v) for v in r] for r in csv.reader(open('/nav/results/n1.csv')) if r[0] != 't']
print('run n1, the true place of the tuk-tuk every 4 seconds or so')
print(f"{'seconds':>8}{'from goal':>11}{'nose off':>10}{'believed off':>14}")
last = -9
for r in rows:
    t = r[0] - rows[0][0]
    if t < 14 or t - last < 3.9: continue
    last = t
    d = math.hypot(r[1] - goal[0], r[2] - goal[1])
    nose = abs(math.degrees(math.remainder(r[3] - goal[2], 2 * math.pi)))
    wrong = math.hypot(r[4] - r[1], r[5] - r[2])
    print(f'{t:8.0f}{d:9.2f} m{nose:6.0f} deg{wrong:12.2f} m')
print(f'the goal checker allows 0.8 m and 0.35 rad = {math.degrees(.35):.0f} deg')
