import math
import pytest
from yipeng_nav.judge import sums


def test_the_sums_of_a_ride_one_knows():
    rows = [(t, t, 0, 0, t, 3, math.pi - .01, t + 4, 3, -.1) for t in range(11)]; s = sums(rows)
    assert s['way'] == pytest.approx(10) and s['seconds'] == 10 and s['samples'] == 11
    assert s['believed']['rms'] == pytest.approx(3) and s['wheels']['most'] == pytest.approx(5) and s['wheels']['turn_rms'] == pytest.approx(math.degrees(.1))


def test_angles_go_the_short_way_round(): assert sums([(0, 0, 0, math.pi - .01, 0, 0, -math.pi + .01, 0, 0, 0)])['believed']['turn_most'] == pytest.approx(math.degrees(.02))
def test_nothing_measured_says_so(): assert sums([]) == dict(samples=0)


def test_a_bend_that_is_only_a_shift_and_a_turn_is_found():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 'nav'), '/nav']
    from bend import Bend
    a = .1; c, s = math.cos(a), math.sin(a); on = lambda x, y: (5 + c * x - s * y, -3 + s * x + c * y)
    b = Bend([(t, 2. * t, 0., 0., *on(2. * t, 0.), a, 0, 0, 0) for t in range(50)]); x, y, yaw = b(40., 7., .5)
    assert (x, y) == pytest.approx(on(40., 7.), abs=1e-6) and yaw == pytest.approx(.6)


def test_the_lanes_become_a_graph_that_only_goes_with_the_traffic():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 'nav'), '/nav']
    import lanes; from yipeng_city.town import Town
    nodes, edges = lanes.graph(Town(lanes.src / 'yipeng_city/data'), (480, -260, 960, 420)); assert len(nodes) > 300
    assert all(0 <= a < len(nodes) and 0 <= b < len(nodes) and math.hypot(nodes[a][0] - nodes[b][0], nodes[a][1] - nodes[b][1]) < 40 for a, b, _ in edges)


def test_dead_ends_leave_the_graph():
    import sys; from pathlib import Path; sys.path[:0] = [str(Path(__file__).resolve().parents[4] / 'nav'), '/nav']
    import lanes
    nodes, edges = lanes.alive([(i, 0) for i in range(6)], [(0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 1, 5), (2, 4, 5), (4, 5, 5)])   # 0 leads in, 1 2 3 go round, 4 5 end nowhere
    assert nodes == [(0, 0), (1, 0), (2, 0), (3, 0)] and [e[:2] for e in edges] == [(0, 1), (1, 2), (2, 3), (3, 1)]
