import math

water = range(8, 12)   # a strip of cells, 0.2 m each; cells 8..11 are moat, the map sees nothing there

def inflate(row):
    walls = [i for i, c in enumerate(row) if c == 254]
    out = list(row)
    for i in range(len(row)):
        for w in walls:
            d = abs(i - w) * 0.2
            c = 254 if d == 0 else 253 if d <= 0.8 else int(252 * math.exp(-1.5 * (d - 0.8))) if d <= 3 else 0
            out[i] = max(out[i], c)
    return out

def mask(row): return [254 if i in water else c for i, c in enumerate(row)]

empty = [0] * 12
for name, row in (('inflate, then mask (nav_edge)', mask(inflate(empty))), ('mask, then inflate (nav)', inflate(mask(empty)))):
    print(name)
    print('  metres before the water', ' '.join(f'{(8 - i) * 0.2:4.1f}' for i in range(8)), '| water')
    print('  cost                   ', ' '.join(f'{c:4d}' for c in row[:8]), '|', row[8])
