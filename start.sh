#!/bin/bash
# ./start.sh [vehicles:=60 tour:=thaphae,somphet ...]   the town, the traffic, the tuk-tuk and the viewer; prints the link. Ends with Ctrl-C or:
# ./start.sh stop                                       -d as the first word: in the background
cd "$(dirname "$0")" || exit 1; mkdir -p out
[ -z "$YIPENG_DOCKER" ] && [ "$(uname)" = Darwin ] && export YIPENG_DOCKER=colima-ros2; D="docker ${YIPENG_DOCKER:+--context $YIPENG_DOCKER}"
stop(){ $D stop -t 5 yipeng-town yipeng-view >/dev/null 2>&1; for _ in 1 2 3 4 5 6; do $D ps --format '{{.Names}}' | grep -qE '^yipeng-(town|view)$' || break; sleep .5; done; }
if [ "$1" = stop ]; then stop; echo stopped; exit; fi
back=; if [ "$1" = -d ]; then back=1; shift; fi
if [ "$YIPENG_DOCKER" = colima-ros2 ]; then colima status ros2 >/dev/null 2>&1 || colima start ros2 --activate=false --cpu 4 --memory 6 --disk 30 --mount "$PWD:w" || exit 1; fi
$D image inspect yipeng-ros2 >/dev/null 2>&1 || $D build -t yipeng-ros2 docker || exit 1
stop; [ -f ws/install/setup.bash ] || docker/ros.sh colcon build --symlink-install || exit 1
python3 view/make_layout.py
$D run -d --rm --name yipeng-view --label yipeng=1 -p 127.0.0.1:"${YIPENG_VIEW:-8088}":8080 -v "$PWD/view:/src/layouts:ro" -v "$PWD/out:/src/recordings:ro" ghcr.io/lichtblick-suite/lichtblick:1.32.1 >/dev/null || exit 1
if view/share.sh > out/link.txt; then cat out/link.txt; else echo "no tailnet here; the viewer listens on port ${YIPENG_VIEW:-8088} of this machine only"; fi
export NAME=yipeng-town PORTS="-p 127.0.0.1:${YIPENG_DATA:-8765}:8765"
if [ -n "$back" ]; then nohup docker/ros.sh ros2 launch yipeng_bringup town.launch.py "$@" > out/town.log 2>&1 & echo "runs in the background, log in out/town.log"
else exec docker/ros.sh ros2 launch yipeng_bringup town.launch.py "$@"; fi
