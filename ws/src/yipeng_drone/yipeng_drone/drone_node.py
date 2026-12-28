"""The drone that scans the town. In: /drone/go (std_msgs/String: scan, follow, home) · /tuktuk/vehicle (whom it follows)
Out: /tf map -> drone · /drone/body (MarkerArray, kept) · /drone/points (sensor_msgs/PointCloud2, map, 10 a second) · /drone/map (PointCloud2, map, kept, every 6 seconds:
all it has seen, a point every 3.2 m) · /drone/state (String). It flies by numbers, not by propellers, and knows where it is."""
import math
import rclpy
from geometry_msgs.msg import TransformStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage
from visualization_msgs.msg import Marker, MarkerArray
from yipeng_city.marks import KEPT, heading, hexa, marker, pose
from yipeng_city.town import Town
from yipeng_msgs.msg import VehicleArray
from yipeng_tuktuk.lidar import Memory
from yipeng_tuktuk.lidar_node import cloud
from .drone import Drone


class DroneNode(Node):
    def __init__(self):
        super().__init__('drone'); self.drone = Drone(Town(self.declare_parameter('data', '').value or None)); self.drone.go(self.declare_parameter('mode', 'scan').value); self.memory, self.me, self.k, self.said = Memory(3.2, 600000), None, 0, None
        self.tf, self.points = self.create_publisher(TFMessage, '/tf', 20), self.create_publisher(PointCloud2, '/drone/points', 3); self.map, self.state, body = self.create_publisher(PointCloud2, '/drone/map', KEPT), self.create_publisher(String, '/drone/state', KEPT), self.create_publisher(MarkerArray, '/drone/body', KEPT)
        part = lambda i, kind, c, size, x=0., y=0., z=0.: marker('drone', i, kind, hexa(c), size, pose(x, y, z=z), 'drone', locked=True); arms = [(a, b) for a in (-1.1, 1.1) for b in (-1.1, 1.1)]   # three times as large as a real one, or nobody would see it
        body.publish(MarkerArray(markers=[part(0, Marker.CUBE, 0xf4ead5, (1.5, .9, .4)), part(1, Marker.SPHERE, 0x2fc0d8, (.5, .5, .5), .5, z=-.3)] + [part(2 + i, Marker.CYLINDER, 0x30343c, (1.3, 1.3, .07), x, y, .3) for i, (x, y) in enumerate(arms)] + [part(6 + i, Marker.SPHERE, 0xff3022 if x < 0 else 0x28e676, (.25, .25, .25), x, y, .1) for i, (x, y) in enumerate(arms)]))
        self.create_subscription(String, '/drone/go', self.told, 5); self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.seen, 1); self.last = self.now(); self.create_timer(.05, self.tick); self.create_timer(6., self.draw)

    def now(self): return self.get_clock().now().nanoseconds / 1e9
    def told(self, m):
        if m.data in ('scan', 'follow', 'home'): self.drone.go(m.data)
    def seen(self, m):
        if m.vehicles: p = m.vehicles[0].pose; self.me = (p.position.x, p.position.y, heading(p.orientation))

    def tick(self):
        now = self.now(); dt = min(.2, now - self.last); self.last = now
        if dt <= 0: return
        d = self.drone; d.step(dt, self.me); self.k += 1; t = TransformStamped(child_frame_id='drone'); t.header.frame_id = 'map'; t.header.stamp = self.get_clock().now().to_msg(); q = t.transform
        q.translation.x, q.translation.y, q.translation.z = map(float, d.p); q.rotation.z, q.rotation.w = math.sin(d.yaw / 2), math.cos(d.yaw / 2); self.tf.publish(TFMessage(transforms=[t]))
        if self.k % 2 == 0 and len(p := d.look()): self.points.publish(cloud(p, 'map', t.header.stamp)); self.memory.add(p)
        text = f'scanning, {100 * d.next // len(d.way)} %' if d.mode == 'scan' else dict(follow='following the tuk-tuk', home='at home or on the way there')[d.mode]
        if text != self.said: self.said = text; self.state.publish(String(data=text))

    def draw(self):
        if self.memory.merge(): self.map.publish(cloud(self.memory.points, 'map', self.get_clock().now().to_msg()))


def main():
    rclpy.init(); node = DroneNode()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
