"""Asks Nav2 for rides, one after the other, and writes down what came of them. It asks like any program would: action /navigate_to_pose. The numbers come from the true world.
rides: ids of places.json, or x:y:yaw; with +lanes behind it: by the tree trees/lanes.xml, along the lanes    out: a JSON file
places: where the kerbs lie on its own map (nav/bend.py). What is written down (off, turned) is always measured in the true town."""
import json, math, sys, time
from pathlib import Path
import rclpy
from ament_index_python.packages import get_package_share_directory
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from std_msgs.msg import Float32, UInt32
from yipeng_city.marks import KEPT, heading, pose
from yipeng_city.town import Town
from yipeng_msgs.msg import VehicleArray

AXLE = .88


class Ride(Node):
    def __init__(self):
        super().__init__('ride'); p = lambda n, d: self.declare_parameter(n, d).value; self.rides, self.out, self.limit = p('rides', '').split(','), p('out', '/out/rides.json'), p('limit', 400.)
        self.places = Town().places; own = p('places', ''); self.own = json.loads(Path(own).read_text()) if own else {}; self.trees = Path(get_package_share_directory('yipeng_nav')) / 'trees'; self.me, self.v, self.way, self.contacts, self.room, self.least, self.back = None, 0., 0., 0, 99., 99., 0.; self.client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.create_subscription(VehicleArray, '/tuktuk/vehicle', self.here, 20); self.create_subscription(UInt32, '/tuktuk/contacts', lambda m: setattr(self, 'contacts', m.data), KEPT); self.create_subscription(Float32, '/tuktuk/clearance', self.near, 10)

    def near(self, m): self.least = min(self.least, m.data)
    def here(self, m):
        v = m.vehicles[0]; at = (v.pose.position.x, v.pose.position.y, heading(v.pose.orientation)); d = math.hypot(at[0] - self.me[0], at[1] - self.me[1]) if self.me else 0.
        self.way += d; self.back += d if v.speed < 0 else 0.; self.me = at

    def wait(self, until, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until(): rclpy.spin_once(self, timeout_sec=.05)
        return until()

    def run(self):
        out = []; ok = self.wait(lambda: self.me, 60) and self.client.wait_for_server(timeout_sec=90.); self.wait(lambda: False, 8)   # the costmaps fill
        if not ok: print('Nav2 did not come up', flush=True); return 1
        for ride in self.rides:
            name, _, tree = ride.partition('+'); x, y, a = self.places[name]['kerb'] if name in self.places else map(float, name.split(':'))
            gx, gy, ga = self.own[name]['kerb'] if name in self.own else (x, y, a); g = NavigateToPose.Goal(behavior_tree=str(self.trees / f'{tree}.xml') if tree else ''); g.pose.header.frame_id = 'map'; g.pose.pose = pose(gx - AXLE * math.cos(ga), gy - AXLE * math.sin(ga), ga); t0, w0, b0, c0, self.least, says = time.monotonic(), self.way, self.back, self.contacts, 99., {}
            f = self.client.send_goal_async(g, feedback_callback=lambda m: says.update(recoveries=m.feedback.number_of_recoveries)); self.wait(f.done, 20); h = f.result() if f.done() else None; r = None
            if h and h.accepted:
                f = h.get_result_async(); self.wait(f.done, self.limit)
                if f.done(): r = f.result()
                else: h.cancel_goal_async(); self.wait(f.done, 10)
            off = math.hypot(self.me[0] - x, self.me[1] - y); turned = math.degrees(abs(math.remainder(self.me[2] - a, 2 * math.pi)))
            out.append(dict(ride=ride, arrived=bool(r and r.status == GoalStatus.STATUS_SUCCEEDED), says=(r.result.error_msg if r else 'refused' if not h or not h.accepted else 'too late'), off=off, turned=turned, metres=self.way - w0, backwards=self.back - b0, seconds=time.monotonic() - t0, contacts=self.contacts - c0, least_room=self.least, **says))
            print(json.dumps(out[-1]), flush=True)
            with open(self.out, 'w') as file: json.dump(out, file, indent=1)
        return int(not all(o['arrived'] and not o['contacts'] for o in out))


def main():
    rclpy.init(); node = Ride()
    try: code = node.run()
    except KeyboardInterrupt: code = 1
    node.destroy_node(); rclpy.try_shutdown(); sys.exit(code)
