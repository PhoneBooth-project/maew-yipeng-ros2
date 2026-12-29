import subprocess, numpy as np
from pathlib import Path
d = Path('/tmp/t'); d.mkdir(); m = np.full((60, 120), 254, np.uint8)   # 12 x 24 m, all seen
m[26:30, 18:22] = 205       # a speck 0.8 m wide that no beam happened to hit
m[10:50, 60:100] = 205      # an open square 8 x 8 m where no beam came back
(d / 'map.yaml').write_text('resolution: 0.2\norigin: [0, 0, 0]\n')
(d / 'drove.csv').write_text('t,x,y,yaw,bx,by\n' + ''.join(
    f'0,0,0,0,{x / 2},6.0\n' for x in range(48)))   # it drove straight through


def show(title):
    b = (d / 'map.pgm').read_bytes()
    a = np.frombuffer(b[-m.size:], np.uint8).reshape(m.shape)
    print(title)
    for row in a[4::6, 2::4]: print('   ' + ''.join('.' if v > 250 else '?' for v in row))


def tidy(*more):
    (d / 'map.pgm').write_bytes(b'P5\n120 60\n255\n' + m.tobytes())
    r = subprocess.run(['python3', '/nav/tidy.py', str(d), *more], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr)


(d / 'map.pgm').write_bytes(b'P5\n120 60\n255\n' + m.tobytes()); show('before:  . seen   ? unknown')
print('--- tidy.py on the map alone'); tidy(); show('after:')
print('--- and with the ride it drove'); tidy(str(d / 'drove.csv')); show('after:')
