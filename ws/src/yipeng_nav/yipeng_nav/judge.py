"""The judge: knows the truth, tells nobody who could use it, and measures.
In:  /tuktuk/vehicle (the true place) · /tf map -> base_link (where the tuk-tuk believes it is) · /odom (what the wheels alone would say)
Out: /judge/error (Float32, metres) · /judge/truth, /judge/believed, /judge/wheels (nav_msgs/Path, for the viewer) · <out>.csv, and <out>.json with the sums at the end"""
import json, math
import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import Float32
from tf2_ros import Buffer, TransformException, TransformListener
from yipeng_city.marks import KEPT, heading, pose
from yipeng_msgs.msg import VehicleArray


def sums(rows):
    """rows: t, truth x y yaw, believed x y yaw, wheels x y yaw. Metres and degrees."""
    a = np.asarray(rows, float).reshape(-1, 10)
    if not len(a): return dict(samples=0)
    way = float(np.hypot(*np.diff(a[:, 1:3], axis=0).T).sum()); out = dict(samples=len(a), seconds=float(a[-1, 0] - a[0, 0]), way=way)
    for name, k in (('believed', 4), ('wheels', 7)):
        d = np.hypot(a[:, k] - a[:, 1], a[:, k + 1] - a[:, 2]); t = np.degrees(np.abs((a[:, k + 2] - a[:, 3] + np.pi) % (2 * np.pi) - np.pi))
        out[name] = dict(rms=float(np.sqrt((d ** 2).mean())), median=float(np.median(d)), p95=float(np.percentile(d, 95)), most=float(d.max()), end=float(d[-1]), turn_rms=float(np.sqrt((t ** 2).mean())), turn_most=float(t.max()))
    return out


class Judge(Node):
    def __init__(self):
        super().__init__('judge'); p = lambda n, d: self.declare_parameter(n, d).value
        self.out = p('out', '/out/judge'); self.rows, self.wait, self.wheels, self.missed = [], [], [], 0
        self.buffer = Buffer(); self.listener = TransformListener(self.buffer, self)
        self.error = self.create_publisher(Float32, '/judge/error', 10); self.lines = {n: self.create_publisher(Path, f'/judge/{n}', KEPT) for n in ('truth', 'believed', 'wheels')}
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.truth, 20); self.create_subscription(Odometry, '/odom', self.odom, 50)
        self.create_timer(.1, self.compare); self.create_timer(1., self.draw); self.file = open(self.out + '.csv', 'w'); self.file.write('t,x,y,yaw,bx,by,byaw,wx,wy,wyaw\n')

    def truth(self, m):
        t = Time.from_msg(m.header.stamp); v = m.vehicles[0].pose
        if not self.wait or (t - self.wait[-1][0]).nanoseconds > 9e7: self.wait.append((t, (v.position.x, v.position.y, heading(v.orientation))))

    def odom(self, m): self.wheels = [*self.wheels[-100:], (Time.from_msg(m.header.stamp).nanoseconds, (m.pose.pose.position.x, m.pose.pose.position.y, heading(m.pose.pose.orientation)))]

    def compare(self):
        now = self.get_clock().now()
        while self.wait and (now - self.wait[0][0]).nanoseconds > 5e8:   # half a second later everybody has spoken
            t, true = self.wait.pop(0)
            try: q = self.buffer.lookup_transform('map', 'base_link', t).transform
            except TransformException: self.missed += 1; continue
            w = min(self.wheels, key=lambda w: abs(w[0] - t.nanoseconds), default=None)
            if not w: continue
            row = (t.nanoseconds / 1e9, *true, q.translation.x, q.translation.y, heading(q.rotation), *w[1]); self.rows.append(row)
            self.file.write(','.join(f'{v:.4f}' for v in row) + '\n'); self.error.publish(Float32(data=math.hypot(row[4] - row[1], row[5] - row[2])))

    def draw(self):
        for n, k in (('truth', 1), ('believed', 4), ('wheels', 7)):
            m = Path(); m.header.frame_id = 'map'; m.header.stamp = self.get_clock().now().to_msg()
            for r in self.rows[::max(1, len(self.rows) // 1500)]: q = PoseStamped(pose=pose(r[k], r[k + 1], r[k + 2], .4)); q.header = m.header; m.poses.append(q)
            self.lines[n].publish(m)
        self.file.flush()
        with open(self.out + '.json', 'w') as f: json.dump(dict(sums(self.rows), missed=self.missed), f, indent=1)


def main():
    rclpy.init(); node = Judge()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
