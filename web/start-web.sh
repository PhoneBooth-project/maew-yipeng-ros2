#!/bin/bash
# web/start-web.sh        our own copy of the web game for the bridge: its page on port 8861, its network server on 8862, both on the loopback only; prints the tailnet link
# web/start-web.sh stop   ends the two, and nothing else          (web/start-web.sh copy: only makes the copy)
# The copy lies in out/web: what the page may serve and what its code is made of. YIPENG_WEB says where the game is (its folder `world`); without it the copy made before is used.
cd "$(dirname "$0")/.." || exit 1
SRC=$YIPENG_WEB; OUT=$PWD/out/web; PAGE=8861; NET=8862; TEST=8868
stop(){
  for n in page net relay; do
    p=$(cat "$OUT/$n.pid" 2>/dev/null) || continue
    ps -o command= -p "$p" 2>/dev/null | grep -qE "$OUT/|web/relay.py" && kill "$p" && echo "stopped: $n"   # the number could belong to somebody else by now
    : > "$OUT/$n.pid"
  done
}
stop
[ "$1" = stop ] && exit
for p in $PAGE $NET; do
  for _ in 1 2 3 4 5; do nc -z 127.0.0.1 $p 2>/dev/null || break; sleep .3; done
  nc -z 127.0.0.1 $p 2>/dev/null && { echo "Port $p belongs to somebody else"; exit 1; }
done
make_copy(){
[ -f "$SRC/game/serve.py" ] || { echo "No web game at $SRC"; exit 1; }
mkdir -p "$OUT/game"
{ python3 -I -c 'import os, runpy, sys; a = runpy.run_path(sys.argv[1])["ALLOWED"]; print(*(f for f in sorted(a) if os.path.exists(os.path.join(sys.argv[2], f))), sep="\n")' "$SRC/game/serve.py" "$SRC"
  cd "$SRC" && ls game/*.js game/*.json game/bun.lock game/serve.py net/*.js city/src/*.js kitten/*.js people/*/gait.json zones/doisuthep/site.json | grep -v '\.test\.js$'
  for f in $(grep -hoE "'\.\./[^']+'" game/*.js | tr -d "'" | sed 's|^\.\./||' | sort -u); do [ -f "$f" ] && echo "$f"; done   # what the code takes from other folders
} | sort -u > "$OUT/files.txt"
tar -C "$SRC" -cf - -T "$OUT/files.txt" | tar -C "$OUT" -xf - || exit 1
[ -e "$OUT/game/node_modules" ] || ln -s "$SRC/game/node_modules" "$OUT/game/node_modules"   # three.js, only read
perl -pi -e "s/8856/$NET/g; s/8858/$TEST/g" "$OUT/game/serve.py" "$OUT/game/transport.js"
# In the game only the kitten ever rides as a guest, up on the roof. ยายสาย from ROS would sit on thin air above it: in our copy she sits at the handlebar.
perl -pi -e 's/^(\s*if\(record\.vehicle\)record\.vehicle\.position\.set\(.*)$/$1;if(who&&kind===5)for(const o of record.root.children)if(o!==record.vehicle&&o!==record.shadow)o.position.set(0,-1.58,.55)/' "$OUT/game/crowd.js"
}
if [ -n "$SRC" ]; then make_copy; elif [ ! -f "$OUT/files.txt" ]; then echo "There is no copy yet: say where the web game is, YIPENG_WEB=<its folder world> $0"; exit 1; fi
[ "$1" = copy ] && exit
PORT=$NET LOCAL=1 nohup bun "$OUT/net/server.js" > "$OUT/net.log" 2>&1 & echo $! > "$OUT/net.pid"
PORT=$PAGE nohup python3 "$OUT/game/serve.py" > "$OUT/page.log" 2>&1 & echo $! > "$OUT/page.pid"
if [ "$(uname)" = Linux ] && inner=$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}' 2>/dev/null) && [ -n "$inner" ]; then
  nohup python3 web/relay.py "$inner" $NET > "$OUT/relay.log" 2>&1 & echo $! > "$OUT/relay.pid"   # so that the bridge in its container finds the network server
fi
ready(){ curl -sf "http://127.0.0.1:$PAGE/game/bundle.js" | grep -F "127.0.0.1:$NET" >/dev/null && curl -sf "http://127.0.0.1:$PAGE/game/online.json" | grep true >/dev/null; }   # the code is built, and the page sees the network
for _ in $(seq 40); do ready && break; sleep .5; done
ready || { echo "It does not run, see out/web/*.log"; stop; exit 1; }
view/share.sh game | tee out/game.txt || echo "no tailnet here; the page listens on port $PAGE of this machine only"
