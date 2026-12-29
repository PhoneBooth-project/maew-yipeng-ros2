import struct
head = open('/nav/maps/oldtown/map.png', 'rb').read(24)
wide, high = struct.unpack('>II', head[16:24])          # the size of a PNG, from its header
cell = 0.2                                              # metres, resolution in map.yaml
print(f'the picture of the map: {wide} x {high} cells of {cell} m')
print(f'on the ground: {wide * cell:.0f} m x {high * cell:.0f} m')
