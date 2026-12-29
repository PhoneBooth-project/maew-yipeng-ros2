#!/bin/bash
# nav/slam.sh <name> <seconds> [launch arguments ...]   one mapping ride in a container of its own; at the end it saves the map and the pose graph, and stops
# out/nav/<name>/: judge.csv judge.json map.pgm map.yaml graph.posegraph graph.data log.txt
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; shift 2; o=$here/out/nav/$name; mkdir -p "$o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
"$here/docker/ros.sh" ros2 launch yipeng_nav slam.launch.py view:=false out:=/out/nav/$name/judge "$@" > "$o/log.txt" 2>&1 & pid=$!
trap 'docker stop -t 5 $NAME >/dev/null 2>&1' EXIT
for ((i = 0; i < secs; i += 2)); do sleep 2; kill -0 $pid 2>/dev/null || { echo "$name ended early"; tail -5 "$o/log.txt"; exit 1; }; done
docker exec $NAME bash -c "source /opt/ros/lyrical/setup.bash; ros2 run nav2_map_server map_saver_cli -t /slam/map -f /out/nav/$name/map --ros-args -p save_map_timeout:=20.0; ros2 service call /slam_toolbox/serialize_map slam_toolbox/srv/SerializePoseGraph '{filename: /out/nav/$name/graph}'" >> "$o/log.txt" 2>&1
"$here/docker/ros.sh" python3 /nav/tidy.py /out/nav/$name
cat "$o/judge.json"; ls -la "$o"
