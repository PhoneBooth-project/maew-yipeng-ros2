runsh 1001 nodes 'TOWN=yipeng2-live docker/in.sh ros2 node list --no-daemon --spin-time 5 | grep -v transform_'
runsh 1002 lifecycle 'for n in map_server amcl planner_server controller_server behavior_server bt_navigator
do echo "$n: $(TOWN=yipeng2-live docker/in.sh ros2 lifecycle get /$n)"
done'
runsh 1003 footprint 'docker/ros.sh python3 /out/book/10-footprint.py'
runsh 1004 costmap-config "sed -n '105p;107p;109,111p;119p;126,128p;129p;140p' ws/src/yipeng_nav/config/nav.yaml | cut -c1-98"
runsh 1005 costs 'docker/ros.sh python3 /out/book/10-costs.py'
runsh 1006 planner 'for p in plugin motion_model_for_search minimum_turning_radius allow_unknown
do echo "$p: $(TOWN=yipeng2-live docker/in.sh ros2 param get /planner_server GridBased.$p)"
done'
runsh 1007 pursuit "sed -n '75,77p;84,89p;98,99p' ws/src/yipeng_nav/config/nav.yaml | cut -c1-92"
runsh 1008 lifecycle-code "f=ws/src/yipeng_nav/launch/nav.launch.py
sed -n '22p' \$f | cut -c1-98; grep -o 'dict(autostart[^]]*' \$f"
runsh 1009 too-big 'IMAGE=yipeng-ros2-nav docker/ros.sh bash /out/book/10-too-big.sh'
