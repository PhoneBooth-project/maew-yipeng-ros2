import csv, json, math
rides = json.load(open('/out/nav/live/nav-rides.json'))
for r in rides:
    print(f"{r['ride']:<14} {r['metres']:4.0f} m in {r['seconds']:3.0f} s = {r['metres'] / r['seconds']:.1f} m/s")
    print(f"{'':<14} arrived {r['arrived']}, {r['off']:.2f} m from the true kerb, "
          f"contacts {r['contacts']}, least room {r['least_room']:.2f} m")

# the gate: 2.8 m really free at the narrowest, the tuk-tuk is 1.5 m wide
print(f'the gate leaves (2.8 - 1.5) / 2 = {(2.8 - 1.5) / 2:.2f} m on each side, if it drives in the middle')

# what the judge measured: where it is, against where it believes it is
rows = [[float(v) for v in r] for r in list(csv.reader(open('/out/nav/live/nav-judge.csv')))[1:]]
far = lambda r: math.hypot(r[4] - r[1], r[5] - r[2])
first = [far(r) for r in rows if r[0] - rows[0][0] < rides[0]['seconds'] + 8]
print(f'believed place, during the ride through the gate: at most {max(first):.2f} m off')
print(f'believed place, where it stands now:              {far(rows[-1]):.2f} m off')
