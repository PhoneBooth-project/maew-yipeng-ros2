#!/bin/bash
# ./record.sh [seconds] [name]   records the running town as out/<name>.mcap (default 60 seconds, "minute")
cd "$(dirname "$0")" || exit 1; [ -z "$YIPENG_DOCKER" ] && [ "$(uname)" = Darwin ] && YIPENG_DOCKER=colima-ros2; D="docker ${YIPENG_DOCKER:+--context $YIPENG_DOCKER}"
s=${1:-60} n=${2:-minute}; [ -e "out/$n.mcap" ] && mv "out/$n.mcap" "out/$n.before.mcap"
# everything but what a viewer can do without: the raw map is in the repository, /tf carries the vehicles
$D exec yipeng-town bash -c "source /opt/ros/lyrical/setup.bash; source /ws/install/setup.bash; cd /tmp && timeout -s INT $((s + 3)) ros2 bag record -s mcap --storage-preset-profile zstd_small -a -o rec-\$\$ >/tmp/rec.log 2>&1; f=\$(ls -t /tmp/rec-*/*.mcap | head -1); ros2 bag info \$(dirname \$f) | head -60; cat \$f > /out/$n.mcap" | tee "out/$n.txt"
ls -la "out/$n.mcap"
