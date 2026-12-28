#!/bin/bash
# ./prove.sh [n]   n runs without a window, one after the other (default 1, about a minute and a half each); 0 when all of them pass
cd "$(dirname "$0")" || exit 1; mkdir -p out; n=${1:-1}; good=0
[ -f ws/install/setup.bash ] || docker/ros.sh colcon build --symlink-install || exit 1
for i in $(seq "$n"); do
  echo "run $i of $n"; f=out/prove-$i.json; mv -f "$f" "$f.before" 2>/dev/null
  NAME=yipeng-prove docker/ros.sh ros2 launch yipeng_bringup prove.launch.py seed:="$i" out:=/out/prove-$i.json > out/prove-$i.log 2>&1
  rg '^\[prove' out/prove-$i.log 2>/dev/null | sed 's/^\[prove-[0-9]*\] //' || grep '^\[prove' out/prove-$i.log
  python3 -c "import json,sys; sys.exit(not json.load(open('$f'))['passed'])" 2>/dev/null && good=$((good+1))
done
echo "$good of $n passed"; [ "$good" = "$n" ]
