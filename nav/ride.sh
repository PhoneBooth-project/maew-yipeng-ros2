#!/bin/bash
# nav/ride.sh <name> <seconds at most> <map: a folder of out/nav or of nav/maps> <rides> [launch arguments ...]   rides with Nav2 in a container of its own; results in out/nav/<name>/
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; map=$3; rides=$4; shift 4; o=$here/out/nav/$name; mkdir -p "$o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
where=/out/nav/$map; [ -d "$here/nav/maps/$map" ] && where=/nav/maps/$map   # a map that comes with the code, or one of your own
trap 'docker stop -t 5 $NAME >/dev/null 2>&1' EXIT
timeout -s INT "$secs" "$here/docker/ros.sh" ros2 launch yipeng_nav nav.launch.py view:=false map:=$where/map.yaml keepout:=$where/keepout.yaml rides:=$rides out:=/out/nav/$name/nav stop:=true "$@" > "$o/log.txt" 2>&1
cat "$o/nav-rides.json"; grep -E "WARN|ERROR|FATAL" "$o/log.txt" | sed -E 's/\[[0-9.]+\]//' | cut -c1-200 | sort | uniq -c | sort -rn | head -${LINES_:-15}
