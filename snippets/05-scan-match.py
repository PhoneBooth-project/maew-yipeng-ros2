import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
import numpy as np
from yipeng_city.town import Town
from yipeng_tuktuk.body import Body, SCAN_X
town = Town('/ws/src/yipeng_city/data')


def seen(x, y, yaw):              # what the scanner hits, as points in the body's own frame
    body = Body(town, x, y, yaw); r = body.scan(); ok = np.isfinite(r)
    return np.stack([SCAN_X + r[ok] * np.cos(body.angles[ok]), r[ok] * np.sin(body.angles[ok])], 1)


def misfit(dx, dy, turn):         # middle distance from each new point to the nearest old one
    c, s = np.cos(turn), np.sin(turn)
    moved = new @ np.array([[c, s], [-s, c]]) + (dx, dy)
    return np.median(np.sqrt(((moved[:, None] - old[None]) ** 2).sum(2)).min(1))


old = seen(759.0, 0.0, np.pi / 2); new = seen(759.0, 1.0, np.pi / 2)   # really 1 m further on
guess = (1.40, 0.00, np.radians(2))                                  # what bad wheels might say
tries = [(x, y, t) for x in np.arange(.4, 1.65, .05) for y in np.arange(-.3, .35, .05)
         for t in np.radians(np.arange(-3, 3.5, .5))]
best = min(tries, key=lambda p: misfit(*p))
print(f'points: {len(old)} before, {len(new)} after, {len(tries)} guesses tried')
for name, p in (('wheels', guess), ('matched', best), ('truth', (1, 0, 0))):
    print(f'{name:<8} ahead {p[0]:5.2f} m  left {p[1]:5.2f} m  turn {np.degrees(p[2]):4.1f} deg'
          f'   misfit {misfit(*p):.3f} m')
