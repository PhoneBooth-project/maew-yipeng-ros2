#!/bin/bash
# web/check.sh   does the bridge tell the truth? Network server of the web game on 127.0.0.1:8868, bridge and invented vehicles in a container, a rider in bun;
# both sides know from the clock of the server where everybody has to be, and print how far off it is. Nothing of the town runs. Takes a minute.
cd "$(dirname "$0")/.." || exit 1
NET=8868; URL=ws://127.0.0.1:$NET; IN=/out/bridge
if [ "$(uname)" = Linux ]; then export HOSTNET=1; THERE=$URL; else THERE=ws://host.docker.internal:$NET; fi   # how the container reaches a server on the loopback
end(){ echo stop > out/bridge/state; [ -n "$server" ] && kill $server 2>/dev/null; }   # the container ends by itself when it reads that
serve(){ PORT=$NET LOCAL=1 bun out/web/net/server.js > out/bridge/net.log 2>&1 & server=$!; for _ in $(seq 30); do curl -sf http://127.0.0.1:$NET/health >/dev/null && return; sleep .1; done; echo "The server does not start"; exit 1; }
nc -z 127.0.0.1 $NET 2>/dev/null && { echo "Port $NET belongs to somebody else"; exit 1; }
[ -f out/web/net/server.js ] || web/start-web.sh copy || exit 1
mkdir -p out/bridge; echo run > out/bridge/state; echo '{"rows":0,"worst":[9,9,9]}' > out/bridge/ros.json; trap end EXIT
docker/ros.sh colcon build --packages-select yipeng_bridge --build-base $IN/build --install-base $IN/install > out/bridge/build.log 2>&1 || { tail -20 out/bridge/build.log; exit 1; }
NAME=yipeng-bridge-check docker/ros.sh bash -c "export ROS_DOMAIN_ID=41; source $IN/install/setup.bash
  ros2 run yipeng_bridge bridge_node --ros-args -p url:=$THERE -p room:=check > $IN/bridge.log 2>&1 & python3 /ws/src/yipeng_bridge/test/fake.py $THERE check $IN/state; kill %1" > out/bridge/ros.log 2>&1 & box=$!
sleep 6; echo "--- first the web side is not there; now it comes"; serve
sleep 6; bun web/rider.js $URL check 18; a=$?
echo "--- the web side goes for three seconds and comes back"; kill $server; sleep 3; serve
sleep 7; bun web/rider.js $URL check 6; b=$?
echo stop > out/bridge/state; wait $box; box=
echo; cat out/bridge/ros.log; echo "--- what the bridge said"; sed 's/^/  /' out/bridge/bridge.log
python3 -I -c 'import json, sys; r = json.load(open(sys.argv[1])); w = r["worst"]; sys.exit(not (r["rows"] > 10 and w[0] < 1 and w[1] < 5 and w[2] < 2.6))' out/bridge/ros.json; c=$?
[ "$a$b$c" = 000 ] && echo "ALL RIGHT" || { echo "NOT RIGHT: web $a, again $b, ROS $c"; exit 1; }
