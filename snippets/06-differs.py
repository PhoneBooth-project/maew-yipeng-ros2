import yaml

def read(name):
    with open(f'/ws/src/yipeng_nav/config/{name}.yaml') as f:
        return yaml.safe_load(f)['slam_toolbox']['ros__parameters']

a, b = read('slam_default'), read('slam')
both = [k for k in a if k in b and a[k] != b[k]]
print(f"{'parameter':<44}{'as it comes':>12}{'ours':>8}")
for k in both:
    print(f'{k:<44}{a[k]!s:>12}{b[k]!s:>8}')
print(f'{len(both)} differ; only in the default file: {len(set(a) - set(b))}; '
      f'only in ours: {len(set(b) - set(a))}')
