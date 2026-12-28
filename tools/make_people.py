"""ยายสาย at the handlebar, ยายศรี on the bench behind her, the kitten แหมว: one still pose each, out of the skinned bodies of the Roblox version.
Plain meshes without bones, each with its painted picture inside, already where they sit in base_link of the tuk-tuk (x ahead, y left, z up, metres,
origin on the ground in the middle of the vehicle): add each with an identity pose. As in make_meshes.py, ROS (x, y, z) is written as (x, z, -y).

  uv run --no-project --with numpy --with pillow python -I tools/make_people.py

A body looks to +z with y up and x to its left, in studs. A clip says for each bone how far it is from its rest (Moves.luau); `sit` is taken from there.
Made here: hands that close around the grips, a head that looks along the street, feet as high as the floor of the vehicle, the phone on the handlebar."""
import os, sys, base64, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image
ROBLOX, OUT = Path(os.environ.get('YIPENG_ROBLOX') or sys.exit('YIPENG_ROBLOX is not set: the folder of the Roblox version')), Path(__file__).resolve().parent.parent / 'ws/src/yipeng_tuktuk/meshes'
STUD = .28
V = lambda *v: np.array(v, float)
unit = lambda v: v / np.linalg.norm(v)

def spin(axis, a):
    """Turn about an axis, 3 x 3."""
    x, y, z = unit(np.array(axis, float)); k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k
def mat(turn, at):
    m = np.eye(4); m[:3, 3] = at
    if len(turn) == 4:
        x, y, z, w = turn; turn = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, :3] = turn; return m

class Body:
    def __init__(self, who):
        b = (ROBLOX / f'build/kit/{who}.glb').read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; g = json.loads(b[20:20 + n]); blob = b[28 + n:]; joints = g['skins'][0]['joints']; prim = g['meshes'][0]['primitives'][0]
        def get(i):
            a = g['accessors'][i]; k = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]
            return np.frombuffer(blob, {5121: 'u1', 5123: '<u2', 5126: '<f4'}[a['componentType']], a['count'] * k, g['bufferViews'][a['bufferView']].get('byteOffset', 0)).reshape(-1, k)
        above = {c: i for i, nd in enumerate(g['nodes']) for c in nd.get('children', [])}; nodes = [g['nodes'][j] for j in joints]
        self.who, self.names, self.up = who, [nd['name'] for nd in nodes], [joints.index(above[j]) if above[j] in joints else -1 for j in joints]
        self.rest = [mat(nd.get('rotation', [0, 0, 0, 1]), nd['translation']) for nd in nodes]; self.pose, self.fixed = {}, {}
        p, n, self.uv, j, w = (get(prim['attributes'][k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')); self.p, self.n, self.j, self.w, self.tri = p.astype(float), n.astype(float), j.astype(int), w.astype(float), get(prim['indices']).reshape(-1, 3).astype(int)
        self.bind = [self.world(i) for i in range(len(joints))]
    def at(self, name): return self.names.index(name)
    def world(self, i):
        if i in self.fixed: return self.fixed[i]
        m = self.rest[i] @ self.pose.get(i, np.eye(4)); return m if self.up[i] < 0 else self.world(self.up[i]) @ m
    def play(self, name, phase):
        """One picture of a clip: whole numbers of 16 bits, x y z of a turn and perhaps a shift, bone after bone."""
        m = next(m[name] for f in sorted((ROBLOX / 'data').glob(f'moves_{self.who}_*.json')) if name in (m := json.loads(f.read_text())['moves']))
        raw, at, f = np.frombuffer(base64.b64decode(m['data']), '<i2'), 0, round(phase * m['frames'])
        for bone, moved in m['bones']:
            k = 6 if moved else 3; r = raw[at + f * k:at + f * k + k]; at += (m['frames'] + 1) * k; q = r[:3] / 32767
            self.pose[bone] = mat([*q, np.sqrt(max(0, 1 - q @ q))], r[3:] / 8000 if moved else [0, 0, 0])
    def turn(self, name, r):
        """The bone looks this way in the whole body, wherever its parent has brought it."""
        i = self.at(name); self.fixed[i] = mat(r @ self.bind[i][:3, :3], self.world(i)[:3, 3])
    def reach(self, side, hand, pole):
        """Shoulder, elbow, wrist: the hand goes where it is told, the elbow points to `pole` (Dance.reach of the Roblox version)."""
        a, b, c = (self.at(n + side) for n in ('upper_arm.', 'forearm.', 'hand.')); A, B, C = (self.bind[i][:3, 3] for i in (a, b, c)); one, two = np.linalg.norm(B - A), np.linalg.norm(C - B)
        start, goal = self.world(a)[:3, 3], hand[:3, 3]; far = np.linalg.norm(goal - start); way = (goal - start) / far
        if far > one + two: raise ValueError(f'{self.who}: the {side} arm is {(far - one - two) * STUD:.3f} m too short')
        out = unit(pole - way * (pole @ way)); k = (one ** 2 - two ** 2 + far ** 2) / (2 * far); elbow = start + way * k + out * np.sqrt(max(0, one ** 2 - k * k))
        for i, p, d in ((a, start, unit(elbow - start)), (b, elbow, unit(goal - elbow))):   # the bones hang down at rest; their front stays on the side away from the elbow
            front = unit(-out + d * (out @ d)); self.fixed[i] = mat(np.stack([np.cross(-d, front), -d, front], 1) @ self.bind[i][:3, :3], p)
        self.fixed[c] = hand @ mat(self.bind[c][:3, :3], [0, 0, 0])
    def share(self, *names):
        """How much of every corner hangs on bones whose names begin like this."""
        own = np.array([n.startswith(names) for n in self.names]); return (self.w * own[self.j]).sum(1)
    def skin(self):
        """Corners and normals in the pose: x left, y up, z ahead, in metres now."""
        m = np.array([self.world(i) @ np.linalg.inv(b) for i, b in enumerate(self.bind)]); m = (m[self.j] * self.w[..., None, None]).sum(1); p, n = (np.einsum('nij,nj->ni', m[:, :3, :3], q) for q in (self.p, self.n))
        return (p + m[:, :3, 3]) * STUD, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

def raise_feet(body, p, n, lift, back=0., knee=.33, under=.42):
    """The clips sit on a bench of 0.45 m; the floor of the tuk-tuk is nearer to the seat. Legs, shoes and skirt go up together: nothing at the hip, all of
    it from the knees on, so that no leg comes through the cloth. `back`: the feet come nearer by that much."""
    legs = body.share('thigh', 'shin', 'foot', 'toe', 'hem', 'drape'); t = np.clip(np.maximum(p[:, 2] / knee, (under - p[:, 1]) / .1), 0, 1); slope = (p[:, 2] > 0) & (p[:, 2] < knee) & (p[:, 1] > under)
    n = n.copy(); n[:, 2] -= legs * slope * lift / knee * n[:, 1]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return p + np.stack([0 * t, legs * t * lift, -legs * back * np.clip((under - p[:, 1]) / under, 0, 1)], 1), n

def write(body, p, n, picture, seat):
    """p, n: x left, y up, z ahead. seat: where the ground between the feet is in base_link."""
    tri = body.tri; used = np.unique(tri); new = np.zeros(len(p), int); x, y, z = p.T; v = np.stack([z, x, y], 1) + seat; m = np.stack([n[:, 2], n[:, 0], n[:, 1]], 1); at, uv = 0, body.uv
    key = np.concatenate([np.round(v * 5000), np.round(m * 20), np.round(uv * 4096)], 1).astype(np.int32)[used]; _, first, same = np.unique(key, axis=0, return_index=True, return_inverse=True); new[used] = same.reshape(-1); keep = used[first]; tri = new[tri]
    turn = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1).astype('<f4'); v, m = turn(v[keep]), turn(m[keep])
    blobs = [v.tobytes(), m.tobytes(), uv[keep].astype('<f4').tobytes(), tri.astype('<u2').tobytes(), picture]; views = []
    for i, b in enumerate(blobs): views.append(dict(buffer=0, byteOffset=at, byteLength=len(b), **(dict(target=34963 if i == 3 else 34962) if i < 4 else {}))); blobs[i] = b + b'\0' * (-len(b) % 4); at += len(blobs[i])
    a = lambda i, t, k, **q: dict(bufferView=i, componentType=t, count=k, **q); png = picture[:4] == b'\x89PNG'
    j = dict(asset=dict(version='2.0', generator='yipeng ros2'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=body.who, mesh=0)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)],
             images=[dict(bufferView=4, mimeType='image/png' if png else 'image/jpeg')], textures=[dict(sampler=0, source=0)], materials=[dict(name=body.who, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.8), doubleSided=True)],
             meshes=[dict(name=body.who, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])], buffers=[dict(byteLength=at)], bufferViews=views,
             accessors=[a(0, 5126, len(v), type='VEC3', min=v.min(0).tolist(), max=v.max(0).tolist()), a(1, 5126, len(v), type='VEC3'), a(2, 5126, len(v), type='VEC2'), a(3, 5123, tri.size, type='SCALAR')])
    j = json.dumps(j).encode(); j += b' ' * (-len(j) % 4); f = OUT / f'{body.who}.glb'; OUT.mkdir(parents=True, exist_ok=True)
    f.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + at) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', at, b'BIN\0') + b''.join(blobs))
    lo, hi = np.array([v[:, 0], -v[:, 2], v[:, 1]]).min(1), np.array([v[:, 0], -v[:, 2], v[:, 1]]).max(1); print(f'{f.name}: {f.stat().st_size / 1000:.0f} kB, {len(tri)} triangles, {len(v)} corners, x {lo[0]:.2f}..{hi[0]:.2f}  y {lo[1]:.2f}..{hi[1]:.2f}  z {lo[2]:.2f}..{hi[2]:.2f}')
def picture(who, size=1024, jpeg=None):
    im = Image.open(ROBLOX / f'textures/{who}.png').convert('RGB'); im = im.resize((size, size), Image.LANCZOS) if im.width > size else im; b = io.BytesIO()
    im.save(b, 'JPEG', quality=jpeg, optimize=True) if jpeg else im.save(b, 'PNG', optimize=True); return b.getvalue()

# The tuk-tuk (game/bodies.js of the web game), in base_link: the driver sits over x 0.18 on a cushion 0.74 high, the floor is at 0.385 and ends at a wall at
# x 0.62; the grips at x 0.455, y +-0.325, z 1.08; the bench behind is 0.7525 high, its back begins at x -0.87, before it the body is 0.59 high; the roof is
# 1.71 high inside and 1.89 on top. In the clip `sit` the underside of the skirts is 0.455 above the soles; they sink 1 cm into the cushion.
UNDER = .465

def driver():
    b = Body('yaisai'); b.play('sit', .15); seat = V(.175, 0, .74 - UNDER)
    inside = lambda x, y, z: (V(y, z, x) - V(seat[1], seat[2], seat[0])) / STUD   # base_link -> studs of the body
    # She looks along the street, chin a little up, a touch towards the pavement.
    look = spin([0, 1, 0], .10) @ spin([1, 0, 0], -.03); b.turn('neck', spin([0, 1, 0], .05) @ spin([1, 0, 0], .05)); b.turn('head', look)
    # Her left hand is shaped around the phone. For the handlebar she gets her right one mirrored.
    main = b.j[np.arange(len(b.p)), b.w.argmax(1)]; right, left = b.at('hand.R'), b.at('hand.L'); own = b.tri[(main[b.tri] == right).all(1)]; first = len(b.p); flip = V(-1, 1, 1)
    corners = np.unique(own); new = np.zeros(first, int); new[corners] = np.arange(len(corners)) + first
    b.tri = np.concatenate([b.tri[~(main[b.tri] == left).any(1)], new[own][:, ::-1]]); b.p, b.n, b.uv = np.concatenate([b.p, b.p[corners] * flip]), np.concatenate([b.n, b.n[corners] * flip]), np.concatenate([b.uv, b.uv[corners]])
    b.j, b.w = np.concatenate([b.j, np.tile([left, 0, 0, 0], (len(corners), 1))]), np.concatenate([b.w, np.tile([1., 0, 0, 0], (len(corners), 1))])
    # The fingers bend around a bar: what lies beyond the roots of the fingers goes round its middle. In the bones of the hand: fingers +y, palm +z.
    root, bar = .20, .150
    for i, k, s in ((right, np.flatnonzero(main == right), 1), (left, np.arange(first, len(b.p)), -1)):
        q, m = b.p[k] - b.bind[i][:3, 3], b.n[k]; a = np.clip((q[:, 1] - root) / bar, 0, 2.6) * (q[:, 0] * s <= .105)   # the thumb stays as it is
        r, bent, sin, cos = bar - q[:, 2], a > 0, np.sin(a), np.cos(a); q[:, 1], q[:, 2] = np.where(bent, root + r * sin, q[:, 1]), np.where(bent, bar - r * cos, q[:, 2])
        b.p[k], b.n[k] = q + b.bind[i][:3, 3], np.stack([m[:, 0], m[:, 1] * cos - m[:, 2] * sin, m[:, 1] * sin + m[:, 2] * cos], 1)
    for side, s in (('R', -1), ('L', 1)):
        fingers = unit(V(-s * .12, -.10, 1)); palm = V(0, -1, -.1); palm = unit(palm - fingers * (palm @ fingers)); turn = np.stack([np.cross(fingers, palm), fingers, palm], 1)
        b.reach(side, mat(turn, inside(.455, s * .325, 1.08) - turn @ V(0, root, bar)), V(s * .75, -1, -.35))
    b.fixed[b.at('phone')] = mat(spin([1, 0, 0], .35), inside(.505, 0, 1.183) - spin([1, 0, 0], .35) @ (V(.507, 2.424, .088) - b.bind[b.at('phone')][:3, 3]))
    p, n = b.skin(); p, n = raise_feet(b, p, n, .385 - seat[2] - .004, back=.04); write(b, p, n, picture('yaisai'), seat)

def friend():
    b = Body('yaisri'); b.play('sit', .3); seat = V(-.60, .29, .7525 - UNDER)
    p, n = b.skin(); p, n = raise_feet(b, p, n, .17)
    p[:, 1] += b.share('foot') * (.588 - seat[2] - .17)   # the floor is so near that her shoes come up under the skirt, further than the legs
    write(b, p, n, picture('yaisri'), seat)

def kitten():
    b = Body('kitten'); b.play('sit', 0); p, n = b.skin(); write(b, p, n, picture('kitten', jpeg=80), V(-.35, 0, 1.885))

if __name__ == '__main__': driver(); friend(); kitten()
