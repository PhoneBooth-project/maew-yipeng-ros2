import numpy as np, rclpy
from nav_msgs.msg import OccupancyGrid
from nav2_msgs.srv import GetCostmap
from rclpy.qos import QoSProfile, DurabilityPolicy

rclpy.init(); n = rclpy.create_node('look_at_water'); got = []
kept = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
n.create_subscription(OccupancyGrid, '/nav/keepout_mask', got.append, kept)
ask = n.create_client(GetCostmap, '/global_costmap/get_costmap'); ask.wait_for_service(timeout_sec=10)
f = ask.call_async(GetCostmap.Request())
while not (f.done() and got): rclpy.spin_once(n, timeout_sec=.1)
cost = np.array(f.result().map.data, np.uint8)
mask = np.array(got[0].data, np.int8)
assert cost.size == mask.size
wet = mask == 100
print(f'water on the mask: {wet.sum() * .04:,.0f} m2; the whole grid: {cost.size * .04:,.0f} m2')
for name, k in (('254 forbidden (lethal)', cost == 254), ('255 unknown', cost == 255), ('0..253 it may look at', cost < 254)):
    print(f'  water cells {name:<24}{(wet & k).sum() * .04:8,.0f} m2')
print(f'unknown share of the whole costmap: {(cost == 255).mean():.0%}')
dry = ~wet & (cost >= 1) & (cost <= 253)
print(f'dry ground with a margin cost: {dry.sum() * .04:,.0f} m2')
rclpy.shutdown()
