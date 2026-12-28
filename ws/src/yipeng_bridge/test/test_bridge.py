"""python3 -m pytest: our frames against the bytes that the web game itself has written (golden.json, made by web/golden.js), and the line through a trail."""
import json, math, random
from pathlib import Path
import pytest
from yipeng_bridge import wire
from yipeng_bridge.trail import Trail

G = json.loads((Path(__file__).parent / 'golden.json').read_text())
ros = lambda r: (r['x'], -r['z'], r['yaw'] - math.pi / 2)   # tools/make_data.py: the one place where axes change


def test_seats_are_those_of_the_game(): assert wire.ROOF == G['roof'] and wire.BACK == G['back']

@pytest.mark.parametrize('r', G['rides'], ids=lambda r: r['kind'])
def test_move(r):
    p = wire.seat(r['kind'], *ros(r), r['speed'], r['who'], r['y'] if 'y' in r else 0.); i = G['rides'].index(r)
    assert p == {k: v for k, v in r['pose'].items() if k != 'drone'}
    assert wire.move(i * 77 + 1, i * 987654321, p).hex() == r['hex']

@pytest.mark.parametrize('r', G['rides'], ids=lambda r: r['kind'])
def test_and_back(r):
    kind, x, y, z, yaw = wire.under(r['pose']); a, b, w = ros(r)
    assert kind == r['kind'] and math.hypot(x - a, y - b) < .01 and abs(z) < .006 and abs(math.remainder(yaw - w, wire.TAU)) < .0008

def test_hello_and_ping():
    for h in G['hellos']: assert wire.hello(h['name'], h['coat'], h['room']).hex() == h['hex']
    for p in G['pings']: assert wire.ping(p['ms']).hex() == p['hex']

def bare(v):   # the drone of a player is left out here
    return {k: bare(w) for k, w in v.items() if k != 'drone'} if isinstance(v, dict) else [bare(w) for w in v] if isinstance(v, list) else v

@pytest.mark.parametrize('f', G['server'], ids=lambda f: next(iter(f['says'])))
def test_server(f):
    (kind, says), = f['says'].items(); got = wire.server(bytes.fromhex(f['hex']))
    if kind == 'joined': says = dict(player=says)
    assert got == (kind, bare(says))

def test_only_who_is_wanted():
    f = next(f for f in G['server'] if len(f['says'].get('snapshot', {}).get('players', [])) == 3)
    assert [p['id'] for p in wire.server(bytes.fromhex(f['hex']), {200}.__contains__)[1]['players']] == [200]

def test_rubbish_is_no_frame():
    rng = random.Random(7)
    for f in G['server']:
        b = bytes.fromhex(f['hex'])
        for k in range(len(b)): wire.server(b[:k]), wire.server(b[:k], lambda id: True)
        for _ in range(300): c = bytearray(b); c[rng.randrange(len(c))] = rng.randrange(256); wire.server(bytes(c)), wire.server(bytes(c), lambda id: True)
    assert wire.server(b'\xff\xff') == (None, None) and wire.server('text') == (None, None)


def drive(speed, turn, late=lambda k: 0., n=40, yaw=1.):
    """Frames of somebody who drives an arc; late(k): how old the place in frame k is."""
    t = Trail()
    def at(s): r = speed / turn; h = yaw + turn * s; return r * (math.sin(h) - math.sin(yaw)), -r * (math.cos(h) - math.cos(yaw)), h
    for k in range(n): x, y, h = at(k / 15 - late(k)); t.add(k / 15, x, y, 0., math.remainder(h, wire.TAU))
    return t, at

@pytest.mark.parametrize('speed', (8., -3.))
def test_trail(speed):
    t, at = drive(speed, .4); now = 39 / 15 + .05; x, y, z, yaw, v = t.at(now); a, b, h = at(now)
    assert math.hypot(x - a, y - b) < .03 and abs(math.remainder(yaw - h, wire.TAU)) < .01 and abs(v - speed) < .05

def test_a_late_frame_changes_nothing():
    calm = drive(8., .4)[0].at(2.65)
    for bad in range(34, 40):
        v = drive(8., .4, lambda k: 1 / 15 if k == bad else 0.)[0].at(2.65)
        assert abs(v[4] - 8) < .8, bad
        if bad < 39: assert math.hypot(v[0] - calm[0], v[1] - calm[1]) < .12, bad

def test_no_news_is_standing():
    t, _ = drive(8., .4); assert t.at(39 / 15 + .3)[4] == 0.
    x, y, *_ = t.p[-1][1:]; t.add(39 / 15 + 1, x, y, 0., t.p[-1][4]); assert abs(t.at(39 / 15 + 1.05)[4]) < .01
