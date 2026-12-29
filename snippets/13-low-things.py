import sys, math; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'tuktuk')]
from yipeng_tuktuk.lidar import UP, MAST
eye = MAST[1] + .12                      # the LiDAR above the ground, as the costmap has it
tail = MAST[0] + 1.65                    # from the LiDAR back to the tail of the tuk-tuk
print(f'LiDAR {eye:.2f} m up, {tail:.2f} m ahead of the tail; lowest ring {math.degrees(UP[0]):.0f} degrees')
print('rings (of 32) that meet a thing, and pass the filters of nav.yaml (0.35-1.9 m high, 1.9 m away)')
tops = (.5, 1.0, 1.6, 3.0)
print(f"{'behind the tail':>16}" + ''.join(f'{h:>7.1f} m' for h in tops))
for gap in (.3, .5, 1., 2., 4., 8.):
    far = tail + gap; row = []
    for top in tops:
        n = 0
        for up in UP:
            z = eye + far * math.tan(up)
            n += .35 <= z <= min(top, 1.9) and math.hypot(far, z - eye) >= 1.9
        row.append(n)
    print(f'{gap:14.1f} m' + ''.join(f'{n:>9}' for n in row))
