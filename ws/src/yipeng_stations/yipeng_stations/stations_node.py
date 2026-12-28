"""FloodBoy (water level) and DustBoy (PM2.5) as sensors. SIMULATED: the places are real, every value is invented (invent.py), nothing comes from the net.

Out: /stations/<id>/reading (yipeng_msgs/StationReading, one a second, simulated = true), <id> as in data/stations.json with _ for -
/stations/marks (visualization_msgs/MarkerArray, kept, anew every 5 s): a pole, a ball that is green, yellow or red after the value, the name with the value.
Parameters: seed (another one, other curves), data (a folder with another stations.json)"""
import json
from pathlib import Path
import rclpy
from geometry_msgs.msg import Point
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from visualization_msgs.msg import Marker, MarkerArray
from yipeng_city.marks import KEPT, hexa, marker, pose
from yipeng_city.town import share
from yipeng_msgs.msg import StationReading
from .invent import level, value

COLOURS = 0x28e676, 0xffb228, 0xff3022


class Stations(Node):
    def __init__(self):
        super().__init__('stations')
        folder = self.declare_parameter('data', '').value or share('yipeng_stations') / 'data'; self.seed = self.declare_parameter('seed', 1).value
        self.list = json.loads((Path(folder) / 'stations.json').read_text())['stations']
        self.out = [self.create_publisher(StationReading, f"/stations/{s['id'].replace('-', '_')}/reading", 10) for s in self.list]
        self.marks = self.create_publisher(MarkerArray, '/stations/marks', KEPT)
        self.ticks = 0; self.tick(); self.create_timer(1., self.tick)
        self.get_logger().info(f"{len(self.list)} stations, {sum(s['inside'] for s in self.list)} of them in the old town; every value is SIMULATED")

    def tick(self):
        now = self.get_clock().now(); stamp, t = now.to_msg(), now.nanoseconds / 1e9; marks = []
        for i, (s, out) in enumerate(zip(self.list, self.out)):
            (x, y), high, v = map(float, s['at']), float(s['high']), value(s['id'], s['kind'], t, self.seed)
            r = StationReading(station=s['id'], name=s['en'], quantity=s['quantity'], value=v, unit=s['unit'], simulated=True, position=Point(x=x, y=y, z=high))
            r.header.frame_id = 'map'; r.header.stamp = stamp; out.publish(r)
            marks += [marker('poles', i, Marker.CYLINDER, hexa(0xd8dde6), (.3, .3, high), pose(x, y, z=high / 2)),
                      marker('balls', i, Marker.SPHERE, hexa(COLOURS[level(s['kind'], v)]), (1.5, 1.5, 1.5), pose(x, y, z=high + .6)),
                      marker('values', i, Marker.TEXT_VIEW_FACING, hexa(0xffffff), (0, 0, 2.5), pose(x, y, z=high + 6), text=f"{s['en']}\n{v} {s['unit']}\nsimulated")]
        if self.ticks % 5 == 0: self.marks.publish(MarkerArray(markers=marks))
        self.ticks += 1


def main():
    rclpy.init(); node = Stations()
    try: rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException): pass
