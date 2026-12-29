import math, sys
sys.path[:0] = ['/ws/src/yipeng_tuktuk']
from yipeng_tuktuk.wheels import Wheels
from yipeng_tuktuk.body import AXLE

def drive(metres=449, **faults):                        # one straight road, heading east
    f = dict(size=0, fork=0, slip=0, turn=0); f.update(faults)
    w = Wheels(0, 0, 0, **f)
    for i in range(1, metres * 10 + 1):
        w.step(i / 10, 0, 0)                            # the truth: 10 cm further, straight
    return math.hypot(w.x - metres, w.y), math.degrees(w.yaw)

fork = math.radians(.1)
for name, faults in (('tyres 1 % alone', dict(size=.01)), ('fork 0.1 degree alone', dict(fork=fork)),
                     ('chance alone', dict(slip=.004, turn=.002)),
                     ('all three', dict(size=.01, fork=fork, slip=.004, turn=.002))):
    off, yaw = drive(**faults)
    print(f'{name:<24} after 449 m: {off:6.1f} m off, heading {yaw:+6.1f} degrees')
