#!/bin/bash
# nav/survey.sh <name> <seconds> <map folder> <tour> [launch arguments ...]   the guide drives once along the streets of a finished map while AMCL says where it believes to be; then nav/bend.py
here=$(cd "$(dirname "$0")/.." && pwd); name=$1; secs=$2; map=$3; tour=$4; shift 4; o=$here/out/nav/$name; mkdir -p "$o"; export IMAGE=yipeng-ros2-nav NAME=yipeng2-$name CPUS=${CPUS:-3}
timeout -s INT "$secs" "$here/docker/ros.sh" ros2 launch yipeng_nav nav.launch.py view:=false map:=/out/nav/$map/map.yaml tour:=$tour lidar:=false out:=/out/nav/$name/nav "$@" > "$o/log.txt" 2>&1; docker stop -t 5 $NAME >/dev/null 2>&1
"$here/docker/ros.sh" python3 /nav/tidy.py /out/nav/$map /out/nav/$name/nav-judge.csv
"$here/docker/ros.sh" python3 /nav/bend.py /out/nav/$name/nav-judge.csv /out/nav/$map /out/nav/$map-bent
