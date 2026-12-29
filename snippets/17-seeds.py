import sys, csv; sys.path[:0] = ['/nav'] + [f'/ws/src/yipeng_{p}' for p in ('city', 'nav')]
from yipeng_nav.judge import sums
print('run      metres   believed rms / most   wheels alone, most')
for n in ('exam21', 'exam22'):   # the two exam runs whose every half second is in the repo
    rows = [[float(v) for v in r] for r in list(csv.reader(open(f'/nav/results/{n}.csv')))[1:]]
    s = sums(rows)
    print(f"{n}   {s['way']:5.0f}    {s['believed']['rms']:5.2f} / {s['believed']['most']:5.2f} m"
          f"        {s['wheels']['most']:5.1f} m")
