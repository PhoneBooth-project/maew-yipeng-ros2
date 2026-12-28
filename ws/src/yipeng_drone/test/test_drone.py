"""The drone: does it cover the town, does it measure right?"""
import time
from pathlib import Path
import numpy as np, pytest
from yipeng_city.town import Town
from yipeng_drone.drone import HIGH, Drone

@pytest.fixture(scope='module')
def drone(): return Drone(Town(Path(__file__).resolve().parents[2] / 'yipeng_city/data'))


def test_points_lie_on_the_town(drone):
    drone.p, drone.yaw = np.array([700., -200., HIGH]), 1.2; t = time.perf_counter(); p = drone.look(); took = time.perf_counter() - t
    assert len(p) > 1200 and took < .05 and np.hypot(p[:, 0] - 700, p[:, 1] + 200).max() < HIGH * 1.6 and (p[:, 2] < drone.surface(p[:, 0], p[:, 1]) + .8).all() and (p[:, 2] > 3).sum() > 200


def test_covers_the_whole_town_and_comes_home(drone):
    drone.p, drone.v, drone.next = drone.home.copy(), np.zeros(3), 0; drone.go('scan'); h, w = drone.top.shape; seen = np.zeros((h // 20 + 1, w // 20 + 1), bool); t = 0
    while drone.mode == 'scan' and t < 3000:
        for _ in range(8): drone.step(.05)
        t += .4; p = drone.look(); seen[((p[:, 1] - drone.origin[1]) // 20).astype(int), ((p[:, 0] - drone.origin[0]) // 20).astype(int)] = True
    print(f'{t / 60:.0f} minutes, {100 * seen.mean():.0f} % of the squares of 20 m'); assert drone.mode == 'home' and seen.mean() > .93
    for _ in range(4000): drone.step(.05)
    assert np.linalg.norm(drone.p - drone.home) < 2


def test_follows(drone):
    drone.go('follow')
    for _ in range(3000): drone.step(.05, (0., 0., 0.))
    assert np.hypot(drone.p[0] + 14, drone.p[1]) < 2 and abs(drone.p[2] - 32) < 2
