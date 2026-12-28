uint8 RED=0
uint8 YELLOW=1
uint8 GREEN=2
uint16 id                  # index in signals of roads.json
uint16 crossing            # lights with one number share a clock
uint8 axis                 # 0: for whoever drives east or west, 1: north or south
uint8 state
float32 remaining          # seconds until it changes
geometry_msgs/Point position
