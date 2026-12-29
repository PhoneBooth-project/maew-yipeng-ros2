import json, re
r = json.load(open('/nav/results/runs.json'))
found = {}
for n, q in r['rides'].items():
    for x in q:
        if x['arrived']: continue
        m = re.search(r'"([^"]+)"$', x['says'] or '')   # the planner puts its reason in quotes
        found.setdefault(m.group(1) if m else x['says'] or '(nothing)', []).append(n)
for says, runs in found.items():
    print(says)
    print('    ' + ' '.join(runs))
