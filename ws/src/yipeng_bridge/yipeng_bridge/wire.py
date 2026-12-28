"""The frames of the web game without ROS: one protobuf message each (net/yipeng.proto, net/wire.js there), written and read by hand.
In a frame a place is in centimetres, yaw is 0..4095 for a full turn (0 looks to +z, south, and grows towards +x, east), a speed is in cm/s.
Outside of this file everything is in the frame `map`: x east, y north = -z, z up = y, metres, radians, yaw 0 looks east and grows towards north."""
import math

TAU = 2 * math.pi
RIDES = ('', 'songthaew', 'car', 'truck', 'bus', 'tuktuk', 'boat', 'scooter', 'plane')   # the number is the place in the list
CAT, YAI_SAI, YAI_SRI = 0, 1, 2
SIT = 4
# Who rides sits on the roof, a little behind the middle. That point is what a player sends; the page draws the vehicle so far below and ahead of it.
ROOF = dict(car=1.595, truck=2.725, bus=2.88, songthaew=2.27, scooter=.845, tuktuk=1.87, boat=2.96, plane=2.23)
BACK = dict(songthaew=1.1, scooter=.68, tuktuk=.35, boat=.5)
LIFT = .035   # the wheels stand so far above the ground of the page


# ---------- a vehicle here <-> the player on its roof there
def whole(v): return math.floor(v + .5)   # as Math.round does it
def seat(kind, x, y, yaw, speed=0., who=CAT, z=0.):
    b = BACK.get(kind, 0)
    return dict(x=whole(100 * (x - b * math.cos(yaw))), y=whole(100 * (z + LIFT + ROOF[kind])), z=whole(-100 * (y - b * math.sin(yaw))),
                yaw=whole((yaw + math.pi / 2) * 4096 / TAU) & 4095, speed=whole(100 * abs(speed)), clip=SIT, who=who, ride=RIDES.index(kind))
def under(p):
    """(kind, x, y, z, yaw): the middle of the vehicle on the ground, or with kind '' the feet of who walks."""
    kind = RIDES[p['ride']] if p['ride'] < len(RIDES) else ''; yaw = math.remainder(p['yaw'] * TAU / 4096 - math.pi / 2, TAU); b = BACK.get(kind, 0)
    return kind, p['x'] / 100 + b * math.cos(yaw), -p['z'] / 100 + b * math.sin(yaw), p['y'] / 100 - (ROOF[kind] + LIFT if kind else 0), yaw


# ---------- writing: what a client says
def varint(n):
    out = b''
    while n > 127: out += bytes((n & 127 | 128,)); n >>= 7
    return out + bytes((n,))
def uint(field, n): return varint(field << 3) + varint(n) if n else b''
def sint(field, n): return uint(field, n << 1 if n >= 0 else ~n << 1 | 1)
def part(field, b): return varint(field << 3 | 2) + varint(len(b)) + b
def text(field, s): return part(field, s.encode()) if s else b''

def hello(name, coat=0, room=''): return part(1, uint(1, 1) + text(2, name) + uint(3, coat) + text(4, room))
def move(seq, ms, p):
    pose = sint(1, p['x']) + sint(2, p['y']) + sint(3, p['z']) + b''.join(uint(i, p[k]) for i, k in enumerate(('yaw', 'speed', 'clip', 'who', 'ride'), 4))
    return part(2, uint(1, seq) + uint(2, ms) + part(3, pose))
def ping(ms): return part(4, uint(1, ms))


# ---------- reading: what the server says
def signed(n): return n >> 1 ^ -(n & 1)
POSE = {1: ('x', signed), 2: ('y', signed), 3: ('z', signed), 4: ('yaw', int), 5: ('speed', int), 6: ('clip', int), 7: ('who', int), 8: ('ride', int)}   # the drone (9) is left out
PLAYER = {1: ('id', int), 2: ('name', str), 3: ('coat', int), 4: ('pose', POSE)}
SERVER = {1: ('welcome', {1: ('id', int), 2: ('rate', int), 3: ('players', [PLAYER])}), 2: ('joined', {1: ('player', PLAYER)}), 3: ('left', {1: ('id', int)}),
          4: ('snapshot', {1: ('ms', int), 2: ('players', [{1: ('id', int), 2: ('pose', POSE)}])}), 5: ('spots', {1: ('players', [{1: ('id', int), 2: ('x', signed), 3: ('z', signed)}])}),
          6: ('said', {1: ('id', int), 2: ('kind', int)}), 7: ('pong', {1: ('ms', int), 2: ('serverMs', int)}), 8: ('refused', {1: ('reason', int)})}

def number(b, i, end):
    v = s = 0
    while i < end and s < 70:
        c = b[i]; i += 1; v |= (c & 127) << s; s += 7
        if c < 128: return v, i
    raise ValueError('cut')

def fields(b, i, end):
    """(field, value) one after the other; of text and of messages the value is (from, to)."""
    while i < end:
        key, i = number(b, i, end); kind = key & 7
        if kind == 0: v, i = number(b, i, end); yield key >> 3, v; continue
        n, i = number(b, i, end) if kind == 2 else ({1: 8, 5: 4}.get(kind, end), i)
        if i + n > end: raise ValueError('cut')
        if kind == 2: yield key >> 3, (i, i + n)
        i += n

def read(b, i, end, shape):
    out = {name: [] if type(how) is list else '' if how is str else 0 for name, how in shape.values() if type(how) is not dict}
    for n, v in fields(b, i, end):
        if n not in shape: continue
        name, how = shape[n]
        if how is str: out[name] = str(b[v[0]:v[1]], 'utf-8')
        elif type(how) is list: out[name].append(read(b, *v, how[0]))
        else: out[name] = read(b, *v, how) if type(how) is dict else how(v)
    return out

def server(b, wanted=None):
    """(kind, content) of a frame, (None, None) for what is none. wanted(id): whose place in a snapshot is worth reading, the others cost next to nothing."""
    try:
        for n, v in fields(b, 0, len(b)):
            if n not in SERVER: continue
            kind, shape = SERVER[n]
            if kind != 'snapshot' or not wanted: return kind, read(b, *v, shape)
            out = dict(ms=0, players=[])
            for k, w in fields(b, *v):
                if k == 1: out['ms'] = w
                elif k == 2 and wanted(next(fields(b, *w))[1]): out['players'].append(read(b, *w, shape[2][1][0]))
            return kind, out
    except (ValueError, TypeError, StopIteration): pass
    return None, None
