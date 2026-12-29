"""What the wheels believe. A real tuk-tuk does not know where it is: it counts turns of the rear wheels and reads the angle of the fork, and both are a little wrong.
Numbers only, no ROS. The faults: tyres that are not as large as in the book, a fork that is not quite straight, and slip that differs from metre to metre."""
import math
import numpy as np
from .body import AXLE, BASE


class Wheels:
    def __init__(self, x, y, yaw, size=.01, fork=math.radians(.1), slip=.004, turn=.002, seed=1, book_size=0., book_fork=0.):
        """size: the way is counted this much too long; fork: radians the fork stands off; slip: metres, turn: radians of chance after one metre.
        book_size, book_fork: what somebody with a tape measure has found out about size and fork (nav/calibrate.py); it is taken off again."""
        self.size, self.fork, self.slip, self.turn, self.rng = size, fork, slip, turn, np.random.default_rng(seed)
        self.book_size, self.book_fork = book_size, book_fork; self.true = (x, y, yaw); self.x, self.y, self.yaw = x, y, yaw   # once, at the start, somebody says where it stands; so `odom` and the town agree there, and nowhere after
        self.way = 0.

    def jump(self, x, y, yaw): self.true = (x, y, yaw)   # somebody lifted it: the wheels did not turn

    def step(self, x, y, yaw):
        """The body now stands at x, y, yaw of the true world. Returns where the wheels believe it is, in `odom`."""
        x0, y0, a0 = self.true; self.true = (x, y, yaw); da = math.remainder(yaw - a0, 2 * math.pi)
        dx, dy = (x - AXLE * math.cos(yaw)) - (x0 - AXLE * math.cos(a0)), (y - AXLE * math.sin(yaw)) - (y0 - AXLE * math.sin(a0))   # the rear axle rolls, it does not slide sideways
        ds = dx * math.cos(a0 + da / 2) + dy * math.sin(a0 + da / 2)
        if ds == 0. and da == 0.: return self.x, self.y, self.yaw
        root = math.sqrt(abs(ds)); self.way += abs(ds)
        ds = ds * (1 + self.size) + self.rng.normal(0, self.slip) * root; da = da + ds * math.tan(self.fork) / BASE + self.rng.normal(0, self.turn) * root
        ds /= 1 + self.book_size; da -= ds * math.tan(self.book_fork) / BASE
        rx, ry, mid = self.x - AXLE * math.cos(self.yaw), self.y - AXLE * math.sin(self.yaw), self.yaw + da / 2; self.yaw = math.remainder(self.yaw + da, 2 * math.pi)
        self.x, self.y = rx + ds * math.cos(mid) + AXLE * math.cos(self.yaw), ry + ds * math.sin(mid) + AXLE * math.sin(self.yaw)
        return self.x, self.y, self.yaw
