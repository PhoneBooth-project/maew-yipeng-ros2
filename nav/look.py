"""python3 /nav/look.py <out.npz>   keeps one picture of what Nav2 sees right now: both costmaps, the plan, the place. Run it inside a running container (docker exec)."""
import sys, time
import numpy as np, rclpy
from nav_msgs.msg import OccupancyGrid, Path
from rclpy.node import Node
from tf2_ros import Buffer, TransformListener
from yipeng_city.marks import KEPT, heading

rclpy.init(); n = Node('look'); got = {}; b = Buffer(); l = TransformListener(b, n)
def grid(name): return lambda m: got.__setitem__(name, (np.array(m.data, np.int8).reshape(m.info.height, m.info.width), [m.info.origin.position.x, m.info.origin.position.y, m.info.resolution]))
for t in ('local', 'global'): n.create_subscription(OccupancyGrid, f'/{t}_costmap/costmap', grid(t), KEPT)
n.create_subscription(Path, '/plan', lambda m: got.__setitem__('plan', np.array([(p.pose.position.x, p.pose.position.y, heading(p.pose.orientation)) for p in m.poses])), 5)
end = time.monotonic() + 12
while time.monotonic() < end and not {'local', 'global', 'plan'} <= set(got): rclpy.spin_once(n, timeout_sec=.1)
out = {}
for k, v in got.items():
    if k == 'plan': out['plan'] = v
    else: out[k], out[k + '_at'] = v
for a in ('map', 'odom'):
    while not b.can_transform(a, 'rear_axle', rclpy.time.Time()): rclpy.spin_once(n, timeout_sec=.1)
    q = b.lookup_transform(a, 'rear_axle', rclpy.time.Time()).transform; out['in_' + a] = [q.translation.x, q.translation.y, heading(q.rotation)]
np.savez_compressed(sys.argv[1], **out); print({k: np.shape(v) for k, v in out.items()})
