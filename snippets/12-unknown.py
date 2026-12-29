import struct, zlib
import numpy as np

def png(path):   # 8 bit grey png, without any picture library
    b, i, data = open(path, 'rb').read(), 8, b''
    while i < len(b):
        n, kind = struct.unpack('>I4s', b[i:i + 8])
        if kind == b'IHDR': w, h = struct.unpack('>II', b[i + 8:i + 16])
        if kind == b'IDAT': data += b[i + 8:i + 8 + n]
        i += n + 12
    raw, out, prev = zlib.decompress(data), np.zeros((h, w), np.uint8), bytes(w)
    for y in range(h):
        f, line = raw[y * (w + 1)], bytearray(raw[y * (w + 1) + 1:(y + 1) * (w + 1)])
        a = c = 0
        for x in range(w if f else 0):
            up = prev[x]; p = a + up - c
            guess = a if f == 1 else up if f == 2 else (a + up) // 2 if f == 3 else min((a, up, c), key=lambda v: abs(p - v))
            a = line[x] = (line[x] + guess) & 255; c = up
        prev = bytes(line); out[y] = np.frombuffer(prev, np.uint8)
    return out

m, k = png('/nav/maps/oldtown/map.png'), png('/nav/maps/oldtown/keepout.png')
unknown, water = m == 205, k == 0
for name, white in (('the map alone', None), ('grey mask (keepout.py now)', False), ('white mask (the first one)', True)):
    left = unknown if white is None else unknown & ~water & ~np.full(m.shape, white)
    print(f'{name:<28}{left.mean():5.0%} of {m.size:,} cells stay unknown')
print(f'water in the mask: {water.sum() * .04:,.0f} m2')
