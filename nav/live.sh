#!/bin/bash
# nav/live.sh slam|nav [launch arguments ...]   the same as slam.sh and ride.sh, but to look at: with a viewer of its own beside the town of start.sh; prints the link.   nav/live.sh stop
cd "$(dirname "$0")/.." || exit 1; what=$1; shift; export YIPENG_PORT=${YIPENG_PORT:-8798} YIPENG_VIEW=${YIPENG_VIEW:-8098} YIPENG_DATA=${YIPENG_DATA:-8775}; mkdir -p out/nav/live
docker stop -t 5 yipeng2-live yipeng2-view >/dev/null 2>&1; [ "$what" = stop ] && exit; sleep 1
docker run -d --rm --name yipeng2-view --label yipeng=2 -p 127.0.0.1:$YIPENG_VIEW:8080 -v "$PWD/view:/src/layouts:ro" ghcr.io/lichtblick-suite/lichtblick:1.32.1 >/dev/null || exit 1
IMAGE=yipeng-ros2-nav NAME=yipeng2-live PORTS="-p 127.0.0.1:$YIPENG_DATA:8765" nohup docker/ros.sh ros2 launch yipeng_nav "$what.launch.py" out:=/out/nav/live/$what "$@" > out/nav/live/log.txt 2>&1 &
view/share.sh "${LAYOUT:-$what}" || echo "no tailnet here; the viewer listens on port $YIPENG_VIEW of this machine only"
