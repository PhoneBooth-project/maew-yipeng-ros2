import struct

with open('/nav/maps/oldtown/map.png', 'rb') as f:       # width and height stand at byte 16
    w, h = struct.unpack('>II', f.read(24)[16:24])
wide, high = w * .2, h * .2
print(f'our map: {w} x {h} cells of 0.2 m = {wide:.0f} x {high:.0f} m')
for res in (.2, .05):
    cells = round(wide / res) * round(high / res)
    print(f'cell {res:4.2f} m: {cells / 1e6:6.1f} million cells, a .pgm of {cells / 1e6:6.1f} MB, '
          f'the 4.2 m gate is {round(4.2 / res)} cells')
