"""The stations without a ROS graph: the places are the right ones, the values are invented, smooth, and the same for the same seed."""
import json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from yipeng_stations.invent import KINDS, level, value

DATA = json.loads((ROOT / 'data/stations.json').read_text()); LIST = {s['id']: s for s in DATA['stations']}
NOW = 1798470000   # seconds since 1970, a night in December 2026
GOLDEN = [1.26, 1.229, 1.109], [40.2, 39.2, 32.8]   # at this second, a minute and an hour later; from another machine and another Python (3.14.8 on a Mac)


def test_nine_places_and_only_one_inside():
    assert len(LIST) == 9 and sorted(s['kind'] for s in LIST.values()) == ['dust'] * 6 + ['flood'] * 3
    assert [id for id, s in LIST.items() if s['inside']] == ['dust-oldtown']
    # numbers copied from city/places.json of the web game, x east and z SOUTH: here y is north
    for id, x, z in (('dust-oldtown', 14, 8.6), ('flood-mengrai', 1838.2, 2450.3), ('dust-nakornping', -2016, -7087)): assert LIST[id]['at'] == [x, -z]
    assert LIST['flood-maekha']['at'][1] < -1000 and LIST['dust-cmugate']['at'][0] < -1000   # Mae Kha in the south, the university in the west
    assert all((s['quantity'], s['unit']) == dict(flood=('water_level', 'm'), dust=('pm2_5', 'ug/m3'))[s['kind']] for s in LIST.values())


def test_the_file_says_what_it_is():
    assert 'OpenStreetMap contributors (ODbL)' in DATA['credit'] and 'CCDC' in DATA['about'] and DATA['values'].startswith('SIMULATED')


def test_the_same_seed_gives_the_same_numbers_on_every_machine():
    """Written down once: a machine that gives others shows another story than the one of its neighbour."""
    assert [value('flood-mengrai', 'flood', NOW + t) for t in (0, 60, 3600)] == GOLDEN[0]
    assert [value('dust-oldtown', 'dust', NOW + t, 2) for t in (0, 60, 3600)] == GOLDEN[1]
    assert len({value('dust-oldtown', 'dust', NOW, seed) for seed in range(20)}) > 15                        # another seed, another curve
    assert len({value(id, 'dust', NOW) for id, s in LIST.items() if s['kind'] == 'dust'}) == 6             # and every station its own


@pytest.mark.parametrize('id', LIST)
def test_smooth_and_within_bounds(id):
    kind = LIST[id]['kind']; k = KINDS[kind]; day = [value(id, kind, NOW + t) for t in range(0, 86400, 60)]; minutes = [value(id, kind, NOW + t) for t in range(1200)]
    top = k['mid'][1] + sum(k['swing']) + k['noise']; assert all(k['least'] <= v <= top for v in day + minutes)
    assert max(day) - min(day) > k['swing'][0]                                                              # something happens in a day
    assert max(abs(a - b) for a, b in zip(minutes, minutes[1:])) < 2 * k['noise'] + .02 * sum(k['swing'])    # and nothing jumps in a second
    assert len(set(minutes[:60])) > 5


def test_the_ball_turns_yellow_and_red():
    assert [level('dust', v) for v in (10, 37.5, 37.6, 75, 75.1)] == [0, 0, 1, 1, 2] and [level('flood', v) for v in (1, 1.7, 2.1)] == [0, 1, 2]


def test_no_way_to_the_net():
    """Nothing in this package may fetch a value: no library that could do it is there."""
    for f in (ROOT / 'yipeng_stations').glob('*.py'):
        words = [l.split()[1] for l in f.read_text().splitlines() if l.startswith(('import ', 'from '))]
        assert not {'urllib', 'requests', 'socket', 'http', 'aiohttp', 'subprocess', 'websockets'} & {w.split('.')[0].strip(',') for w in words}, f.name
