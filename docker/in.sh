#!/bin/bash
# docker/in.sh <command...>   runs it inside the town that is running (make demo), for example: docker/in.sh ros2 topic list
# TOWN=yipeng2-live docker/in.sh ...: the town of volume 2 (make nav, make slam)
[ -z "$YIPENG_DOCKER" ] && [ "$(uname)" = Darwin ] && YIPENG_DOCKER=colima-ros2; t=; [ -t 0 ] && t=-it
exec docker ${YIPENG_DOCKER:+--context "$YIPENG_DOCKER"} exec $t "${TOWN:-yipeng-town}" bash -c 'source /opt/ros/lyrical/setup.bash; source /ws/install/setup.bash; exec "$@"' -- "$@"
