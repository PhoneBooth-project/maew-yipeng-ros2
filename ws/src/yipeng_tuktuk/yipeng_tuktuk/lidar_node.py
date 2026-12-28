"""The LiDAR on the roof of the tuk-tuk, simulated. In: /tuktuk/vehicle (where it is), /traffic/vehicles, /web/vehicles.
Out: /lidar/points (sensor_msgs/PointCloud2, frame lidar, 8 a second: x y z intensity) · /lidar/map (PointCloud2, frame map, kept, every 3 seconds: all it has seen
of things that stand still, thinned out to a point every 35 cm). The places come from the true position: this is mapping without the hard part, no SLAM."""
import math
import numpy as np, rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
from yipeng_city.marks import KEPT, heading
from yipeng_city.town import Town
from yipeng_msgs.msg import VehicleArray
from .lidar import MAST, Lidar, Memory

FIELDS = [PointField(name=n, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, n in enumerate(('x', 'y', 'z', 'intensity'))]


def cloud(points, frame, stamp):
    m = PointCloud2(height=1, width=len(points), fields=FIELDS, is_bigendian=False, point_step=16, row_step=16 * len(points), is_dense=True); m.header.frame_id = frame; m.header.stamp = stamp
    m.data = np.ascontiguousarray(points, '<f4').tobytes(); return m


class LidarNode(Node):
    def __init__(self):
        super().__init__('lidar'); town = Town(self.declare_parameter('data', '').value or None); self.every = 1 / self.declare_parameter('rate', 8.).value
        self.lidar, self.memory, self.cars, self.last, self.stamp = Lidar(town), Memory(), {}, 0., None
        self.points, self.map = self.create_publisher(PointCloud2, '/lidar/points', 3), self.create_publisher(PointCloud2, '/lidar/map', KEPT)
        for t in ('/traffic/vehicles', '/web/vehicles'): self.create_subscription(VehicleArray, t, lambda m, t=t: self.cars.__setitem__(t, (self.now(), [(v.pose.position.x, v.pose.position.y, heading(v.pose.orientation), v.size.x, v.size.y, v.size.z) for v in m.vehicles])), 3)
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.turn, 1); self.create_timer(3., self.draw)

    def now(self): return self.get_clock().now().nanoseconds / 1e9

    def turn(self, m):
        now = self.now()
        if not m.vehicles or now - self.last < self.every - .02: return
        self.last = now; q = m.vehicles[0].pose; x, y, yaw = q.position.x, q.position.y, heading(q.orientation); self.stamp = m.header.stamp
        p, still = self.lidar.look(x, y, yaw, [o for t, l in self.cars.values() if now - t < 1 for o in l]); self.points.publish(cloud(p, 'lidar', self.stamp))
        p = p[still & (np.hypot(p[:, 0], p[:, 1]) < 45)]; c, s = math.cos(yaw), math.sin(yaw); w = p.copy()
        w[:, 0], w[:, 1], w[:, 2] = x + (p[:, 0] + MAST[0]) * c - p[:, 1] * s, y + (p[:, 0] + MAST[0]) * s + p[:, 1] * c, p[:, 2] + MAST[1] + .12; self.memory.add(w)

    def draw(self):
        if self.memory.merge(): self.map.publish(cloud(self.memory.points, 'map', self.stamp))


def main():
    rclpy.init(); node = LidarNode()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
