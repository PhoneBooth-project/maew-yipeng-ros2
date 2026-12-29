import math, yaml

p = yaml.safe_load(open('/ws/src/yipeng_nav/config/nav.yaml'))
inner = 0.75 + 0.05   # inscribed radius: half the width and the padding
print('cost of a cell by its distance from a wall (254 wall, 253 the body would touch it)')
print(f"{'metres':>7}{'global':>9}{'local':>8}")
layers = [p[n][n]['ros__parameters']['inflation_layer'] for n in ('global_costmap', 'local_costmap')]
for d in (0.0, 0.5, 0.8, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
    row = []
    for q in layers:
        if d == 0: c = 254
        elif d <= inner: c = 253
        elif d > q['inflation_radius']: c = 0
        else: c = int(252 * math.exp(-q['cost_scaling_factor'] * (d - inner)))
        row.append(c)
    print(f'{d:7.1f}{row[0]:9d}{row[1]:8d}')
for n, q in zip(('global', 'local'), layers):
    print(f"{n}: inflation_radius {q['inflation_radius']}, cost_scaling_factor {q['cost_scaling_factor']}")
