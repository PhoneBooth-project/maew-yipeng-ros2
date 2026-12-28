"""The traffic lights against golden values that the Luau code of the Roblox version gave itself (Signals.luau, run with lune 0.11.1 on 28 December 2026):
the web game, Roblox and ROS must show the same light at the same second. 0 red, 1 yellow, 2 green, and the seconds until that changes."""
import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from yipeng_city.town import GREEN, STILL, WALK, YELLOW, Town, light

# Signals.at(time, crossing, axis, both) for these eight; every line is one time. The last three are seconds since 1970, as the clock of the node counts.
ASKED = (0, 0, True), (0, 1, True), (0, 0, False), (3, 0, True), (3, 1, True), (5, 1, False), (23, 0, True), (23, 1, False)
AT = [
    (0, [(2, 13), (0, 17.2), (2, 13), (0, 12.5), (2, 8.3), (2, 0.7), (0, 4.1), (0, 1.5)]),
    (5.25, [(2, 7.75), (0, 11.95), (2, 7.75), (0, 7.25), (2, 3.05), (0, 6.65), (2, 11.85), (2, 9.25)]),
    (12.9, [(2, 0.1), (0, 4.3), (2, 0.1), (2, 12.6), (0, 16.8), (2, 12), (2, 4.2), (2, 1.6)]),
    (13.1, [(1, 2.5), (0, 4.1), (1, 2.5), (2, 12.4), (0, 16.6), (2, 11.8), (2, 4), (2, 1.4)]),
    (15.5, [(1, 0.1), (0, 1.7), (1, 0.1), (2, 10), (0, 14.2), (2, 9.4), (2, 1.6), (1, 1.6)]),
    (15.7, [(0, 18.7), (0, 1.5), (0, 8.5), (2, 9.8), (0, 14), (2, 9.2), (2, 1.4), (1, 1.4)]),
    (17.1, [(0, 17.3), (0, 0.1), (0, 7.1), (2, 8.4), (0, 12.6), (2, 7.8), (1, 2.6), (0, 8.6)]),
    (17.3, [(0, 17.1), (2, 12.9), (0, 6.9), (2, 8.2), (0, 12.4), (2, 7.6), (1, 2.4), (0, 8.4)]),
    (24.1, [(0, 10.3), (2, 6.1), (0, 0.1), (2, 1.4), (0, 5.6), (2, 0.8), (0, 14.4), (0, 1.6)]),
    (24.3, [(0, 10.1), (2, 5.9), (2, 12.9), (2, 1.2), (0, 5.4), (2, 0.6), (0, 14.2), (0, 1.4)]),
    (30.05, [(0, 4.35), (2, 0.15), (2, 7.15), (0, 16.85), (2, 12.65), (0, 6.05), (0, 8.45), (2, 8.65)]),
    (34.3, [(0, 0.1), (0, 17.3), (2, 2.9), (0, 12.6), (2, 8.4), (0, 1.8), (0, 4.2), (2, 4.4)]),
    (34.5, [(2, 12.9), (0, 17.1), (2, 2.7), (0, 12.4), (2, 8.2), (0, 1.6), (0, 4), (2, 4.2)]),
    (777.77, [(0, 13.43), (2, 9.23), (2, 9.63), (2, 4.53), (0, 8.73), (0, 8.53), (0, 17.53), (2, 11.13)]),
    (86399.5, [(0, 13.3), (2, 9.1), (2, 7.5), (2, 4.4), (0, 8.6), (0, 6.4), (0, 17.4), (2, 9)]),
    (1798470000.125, [(0, 11.875), (2, 7.675), (2, 9.275), (2, 2.975), (0, 7.175), (0, 8.175), (0, 15.975), (2, 10.775)]),
    (1798470013.375, [(2, 11.625), (0, 15.825), (0, 7.225), (0, 11.125), (2, 6.925), (2, 7.925), (0, 2.725), (1, 0.125)]),
    (1798471234.5, [(0, 15.9), (2, 11.7), (2, 9.1), (2, 7), (0, 11.2), (0, 8), (1, 1.2), (2, 10.6)]),
]
# Signals.of(data, signal, axis, time) for every one of data.lights, with data/roads.json of the Roblox version: r, y, g.
ALL = [
    (0, 'rgggrggrrrgygggygggrrrgrryrrgrrrgggrryrryryrggggrrg'),
    (7.5, 'rggrgyygrrgrygyrgrrggrrrrrrrggrgrygrrrgrrgrgrgrgggg'),
    (14, 'ryyrgrryrrrrrrrgrrrgggrrrgggygrgrrrgggggrgrggygrygr'),
    (16.4, 'rrrrgrrrrrrrrrggrrrgggrgggggryrgggrgggygryrggrgrrgr'),
    (21, 'grrryggrggrgrgggrrrrryrgggggrrgyggrgggrygrgrgrggryr'),
    (29, 'grrgrggrggrggggrrggrrrgyyrrrgggrygrrrrgrgrggygrgrrg'),
    (1798470000, 'grrgrggrggrgrggrrrrrrygggrgggggrygrggrgygrgrygrgrrg'),
    (1798470009.5, 'yrrggrrryygggrrgrggrrrgrrgrrygygrrgrrggrgrggrygrrgr'),
    (1798470020.25, 'rggrrgggrrgryggygrrgggrrryrrgrrrgggrryrgrgrrgggggrg'),
    (1798473333.75, 'grrryggrggrrrgggrrryygrgggggrrgyggrggyrgrrrrgrggryg'),
]


@pytest.mark.parametrize('time, row', AT, ids=[str(t) for t, _ in AT])
def test_light_as_luau_says(time, row):
    for ask, (state, left) in zip(ASKED, row, strict=True):
        got = light(time, *ask); assert got[0] == state and got[1] == pytest.approx(left, abs=1e-4)


def test_every_light_of_the_town_as_luau_says():
    """The data of ours, which went through make_data.py, with the clock of ours."""
    r = Town(ROOT / 'data').roads
    for time, row in ALL: assert ''.join('ryg'[light(time, c, axis, r['crossings'][c] == 1)[0]] for _, c, axis in r['lights']) == row
    for signal, crossing, _ in r['lights']: assert r['signals'][signal][2] == crossing


def test_never_both_directions_at_once():
    assert (GREEN, YELLOW, STILL, WALK) == (13, 2.6, 1.6, 7); seen = set()
    for k in range(8000):
        t = k * .05; a, b = light(t, 3, 0, True), light(t, 3, 1, True); assert 0 in (a[0], b[0]); seen |= {a[0], light(t, 5, 1, False)[0]}
        for ask in ((3, 0, True), (5, 1, False)):
            state, left = light(t, *ask); assert left > 0 and light(t + left + 1e-6, *ask)[0] == (state - 1) % 3 != light(t + left - 1e-6, *ask)[0]
    assert seen == {0, 1, 2}
