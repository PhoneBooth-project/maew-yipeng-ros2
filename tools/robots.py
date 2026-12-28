"""Robots drive the tuk-tuk through the traffic, without ROS and many times faster than the clock: the same body, planner, driver and traffic as in the nodes.
docker/ros.sh python3 /tools/robots.py [--trips 12] [--seed 1] [--cars 90] [--from square|chain] [--places a,b] [--crate]"""
import argparse, math, sys, time
for p in ('city', 'traffic', 'tuktuk', 'guide'): sys.path.insert(0, f'/ws/src/yipeng_{p}')
import numpy as np
from yipeng_city.town import Town, box_edges, light
from yipeng_guide.drive import Driver, again, unknown
from yipeng_guide.plan import NoWay, Planner
from yipeng_traffic.sim import Traffic
from yipeng_tuktuk.body import LONG, SCAN_X, WIDE, Body, touch
SQUARE = (806., -60.5, math.pi)


def trip(town, planner, start, place, seed, cars, clock=0., crate=False, limit=900, say=None):
    """One ride. Gives a dict with the numbers."""
    p = town.places[place]; t0 = time.time(); goal = p['kerb']
    try: way = planner.plan(start, goal[:2], goal[2])
    except NoWay as e: return dict(place=place, end=f'no way: {e}', t=0, way=0, contacts=0, least=9, hits=0, plan=time.time() - t0)
    traffic = Traffic(town.roads, town.vehicles, cars, seed, town.walls); traffic.time = clock; body = Body(town, *start, seed=seed); body.others = [(c.x, c.y, c.yaw, 2 * c.half, 2 * c.w) for c in traffic.cars]
    body.others = [o for o in body.others if not touch((*start, LONG, WIDE), o)]; traffic.cars = [c for c in traffic.cars if math.hypot(c.x - start[0], c.y - start[1]) > 12 or (c.track.cars.remove(c) and False)]
    driver, dt, t, cmd, least, hits, red, states, k, seen, detours = Driver(way, planner.heading), .05, 0., (0., 0.), 9., 0, 0, {}, 0, None, 0; crates = []; line = {s: False for s, _ in way.stops}; touching = set(); memory, notes = [], []
    if crate:   # something nobody knows about stands in the way
        i = int(len(way.p) * .3) if way.length < 200 else 160; x, y = way.p[i]; crates = [box_edges(x, y, .4, 1., 1.)]; body.walls.all = np.concatenate([town.walls, *crates]); body.walls = type(body.walls)(body.walls.all)
    plan = time.time() - t0
    while t < limit:
        traffic.obstacles = [(body.x, body.y, body.yaw, LONG / 2, WIDE / 2, body.v)] + ([(x, y, .4, .5, .5, 0.)] if crate else [])
        traffic.step(dt); body.others = [(c.x, c.y, c.yaw, 2 * c.half, 2 * c.w) for c in traffic.cars]
        if k % 2 == 0:
            if k % 4 == 0:
                r = body.scan(); ok = np.isfinite(r); a = body.angles[ok] + body.yaw; sx, sy = body.x + SCAN_X * math.cos(body.yaw), body.y + SCAN_X * math.sin(body.yaw); seen = np.stack([sx + r[ok] * np.cos(a), sy + r[ok] * np.sin(a)], 1); least = min(least, body.clearance())
            others = [(c.x, c.y, c.yaw, 2 * c.half, 2 * c.w, c.v) for c in traffic.cars]
            cmd = driver.step(2 * dt, (body.x, body.y, body.yaw), body.v, others, lambda c, a, b: light(traffic.time, c, a, b), seen); states[driver.state] = states.get(driver.state, 0) + 2 * dt
            if driver.state == 'arrived' and abs(body.v) < .05: break
            if driver.state == 'lost' or driver.stuck > driver.patience:
                detours += 1; extra = unknown(driver, others, seen)
                if detours > 12: break
                try: driver = again(planner, driver, (body.x, body.y, body.yaw), goal[:2], goal[2], extra)
                except NoWay as e:
                    if say: say(f'   {place}: no way around: {e}')
                    driver.stuck = 0
        before = body.contacts; body.step(dt, *cmd); t += dt; k += 1; memory.append((round(t, 2), round(body.x, 1), round(body.y, 1), round(math.degrees(body.yaw)), round(body.v, 1), driver.state, near(traffic, body))); memory[:-60] = []
        if body.contacts > before: notes += [f'   touched a {body.what} at {t:.1f} s, {body.x:.1f} {body.y:.1f}, going {memory[-2][4]} m/s, wish {cmd[0]:.1f}:'] + [f'      {m}' for m in memory[::12] + memory[-2:]]
        for s, key in driver.way.stops:   # over the line at red?
            nose = driver.s + 2.53
            if s < nose < s + 1.2 and not line.get(s) and light(traffic.time, *key)[0] == 0: red += body.v > .5; line[s] = True
            elif nose >= s + 1.2: line[s] = True
        now = {c.id for c in traffic.cars if math.hypot(c.x - body.x, c.y - body.y) < 9 and touch((body.x, body.y, body.yaw, LONG, WIDE), (c.x, c.y, c.yaw, 2 * c.half, 2 * c.w))}; new = now - touching; hits += len(new); touching = now
        if new: notes += [f'   somebody ran into it at {t:.1f} s, {body.x:.1f} {body.y:.1f}, it went {body.v:.1f} m/s:'] + [f'      {m}' for m in memory[::12] + memory[-2:]]
    off = math.hypot(body.x - goal[0], body.y - goal[1])
    return dict(place=place, end=driver.state if driver.state == 'arrived' else f'{driver.state} at {body.x:.0f} {body.y:.0f}', t=t, way=body.way, contacts=body.contacts, what=body.what, least=least, hits=hits, red=red, off=off, plan=plan, detours=detours, lost=traffic.lost, states={k: round(v) for k, v in states.items()}, pose=(body.x, body.y, body.yaw), clock=traffic.time, notes=notes)


def near(traffic, body):
    """Who is near: kind, how far ahead and to the left, turned by, speed, why he waits."""
    c, s = math.cos(body.yaw), math.sin(body.yaw); out = []
    for o in traffic.cars:
        dx, dy = o.x - body.x, o.y - body.y
        if math.hypot(dx, dy) < 14: out.append((o.kind, o.id, round(dx * c + dy * s, 1), round(dy * c - dx * s, 1), round(math.degrees(math.remainder(o.yaw - body.yaw, 2 * math.pi))), round(o.v, 1), o.why, 'turn' if o.track.turn else 'lane'))
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument('--trips', type=int, default=12); a.add_argument('--seed', type=int, default=1); a.add_argument('--cars', type=int, default=90); a.add_argument('--places', default='')
    a.add_argument('--chain', action='store_true'); a.add_argument('--crate', action='store_true'); a.add_argument('--limit', type=float, default=900); a = a.parse_args()
    town = Town('/ws/src/yipeng_city/data'); planner = Planner(town); rng = np.random.default_rng(a.seed); names = a.places.split(',') if a.places else list(rng.permutation([k for k, p in town.places.items() if 'kerb' in p]))
    start, clock, bad, km, t0 = SQUARE, 1000. * a.seed, 0, 0., time.time()
    for n, place in enumerate(names[:a.trips]):
        r = trip(town, planner, start, str(place), a.seed * 100 + n, a.cars, clock, a.crate, a.limit, print); good = r['end'] == 'arrived' and not r['contacts'] and not r['hits'] and not r.get('red'); bad += not good; km += r['way'] / 1000
        print(f"{'ok ' if good else 'BAD'} {r['place']:14s} {r['way']:5.0f} m {r['t']:4.0f} s  room {r['least']:.2f}  contacts {r['contacts']} {r.get('what', '')} hits {r['hits']} red {r.get('red')} detours {r.get('detours')} off {r.get('off', 9):.2f} m  {r['end']}  {r.get('states')}  plan {r['plan']:.1f} s", *r.get('notes', []), sep='\n', flush=True)
        if a.chain and r['end'] == 'arrived': start = r['pose']; clock = r['clock']
    print(f'{a.trips and min(a.trips, len(names))} rides, {km:.1f} km, {bad} bad, {time.time() - t0:.0f} s of work'); sys.exit(bool(bad))
if __name__ == '__main__': main()
