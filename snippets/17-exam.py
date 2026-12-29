import json
r = json.load(open('/nav/results/runs.json'))
exam = {n: q for n, q in r['rides'].items() if n.startswith('exam')}
rides = [x for q in exam.values() for x in q]
print(f"exam: {len(exam)} runs, {len(rides)} rides, arrived {sum(x['arrived'] for x in rides)}")
print(f"driven {sum(x['metres'] for x in rides) / 1000:.1f} km, contacts {sum(x['contacts'] for x in rides)}, "
      f"recoveries {sum(x.get('recoveries', 0) for x in rides)}")
for k in range(3):
    q = [v[k] for v in exam.values()]
    print(f"{q[0]['ride']:<18} off {min(x['off'] for x in q):.1f} to {max(x['off'] for x in q):.1f} m, "
          f"{min(x['seconds'] for x in q):.0f} to {max(x['seconds'] for x in q):.0f} s")
old = [x for q in r['old_exam'].values() for x in q]
print(f"\nthe exam before (mask still wrong): {sum(x['arrived'] for x in old)} of {len(old)}")
for n, q in r['old_exam'].items():
    for x in q:
        if not x['arrived']: print(f"  {n} {x['ride']}: {x['says']}, {x['off']:.1f} m from the kerb")
all_ = [x for q in r['rides'].values() for x in q]
print(f"every ride in runs.json: {len(all_)}, arrived {sum(x['arrived'] for x in all_)}, "
      f"not arrived {sum(not x['arrived'] for x in all_)}")
