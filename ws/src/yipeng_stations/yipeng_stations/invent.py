"""What the stations say. ALL OF IT IS INVENTED: three slow waves of the clock and a little noise, drawn from the seed and the name of the station.
No ROS, no net, no value of a real station. The same seed, name and second give the same number on every machine."""
import math, random

# Around which value, how far the waves swing (a day, an hour and a half, seven minutes), how much noise, never below, digits.
KINDS = dict(flood=dict(mid=(.9, 1.6), swing=(.35, .15, .05), noise=.004, least=.1, digits=3),   # water level, m
             dust=dict(mid=(24, 40), swing=(12, 6, 2.5), noise=.3, least=2, digits=1))            # PM2.5, ug/m3
WAVES = (86400, 5400, 420)
# From where on the ball turns yellow, and red. Dust: 37.5 is the Thai limit for the mean of a day, above 75 the scale shows red. Water: invented.
LIMITS = dict(flood=(1.6, 2.), dust=(37.5, 75))


def value(id, kind, t, seed=1):
    k = KINDS[kind]; r = random.Random(f'{seed} {id}')   # seeded by a text: does not depend on the machine, as hash() would
    v = r.uniform(*k['mid'])
    for wave, swing in zip(WAVES, k['swing']):
        v += swing * r.uniform(.7, 1) * math.sin(2 * math.pi * (t / (wave * r.uniform(.9, 1.1)) + r.random()))
    v += k['noise'] * random.Random(f'{seed} {id} {math.floor(t)}').uniform(-1, 1)
    return round(max(k['least'], v), k['digits'])


def level(kind, v):
    """0 calm, 1 look out, 2 too much."""
    return sum(v > limit for limit in LIMITS[kind])
