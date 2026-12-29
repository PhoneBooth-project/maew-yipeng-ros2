runsh 1601 lethal "grep -m1 -o 'GridBased[^}]*lethal cost..' nav/results/runs.json | tr -d '\\\\' | fold -s -w 96"
runsh 1602 ghost 'docker/ros.sh python3 /out/book/16-ghost.py'
runsh 1603 two-maps 'python3 nav/table.py maps cal-empty cal-cars'
runsh 1604 long-ride 'python3 nav/table.py rides b1 c1 c2 g2'
runsh 1605 their-tree $'T=/opt/ros/lyrical/share/nav2_bt_navigator/behavior_trees\nIMAGE=yipeng-ros2-nav docker/ros.sh sed -n \'75,79p;87p\' $T/navigate_on_route_graph_w_recovery.xml | cut -c1-96'
runsh 1606 our-tree "sed -n '70,81p' ws/src/yipeng_nav/trees/lanes.xml | cut -c1-96"
runsh 1607 tidy-code "grep -o 'K = 5\$\|speck = grey.*254;\|WIDE = 1.9 .*\|m\[track & (m < 250)\] = 254' nav/tidy.py"
runsh 1608 tidy 'docker/ros.sh python3 /out/book/16-tidy.py'
