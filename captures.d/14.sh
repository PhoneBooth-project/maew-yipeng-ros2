runsh 1401 manners-code "sed -n '11,18p' nav/manners.py | cut -c1-92"
runsh 1402 heading-code "sed -n '120,123p' ws/src/yipeng_guide/yipeng_guide/plan.py | sed 's/; return/\\n        return/' | cut -c1-100"
runsh 1403 three-rides 'docker/ros.sh python3 /nav/manners.py /nav/results/n5-cars.csv /nav/results/n6-lanes.csv' "docker/ros.sh python3 /nav/manners.py /nav/results/n5-cars.csv /nav/results/n6-lanes.csv | tr ';,' '\n\n' | sed 's#/nav/results/##; s/^ /    /'"
runsh 1404 graph-file 'docker/ros.sh python3 /out/book/14-graph.py'
runsh 1405 no-lane-at-gate 'docker/ros.sh python3 /out/book/14-no-lane.py'
runsh 1406 route-server 'docker/in.sh ros2 param get /route_server graph_filepath' 'TOWN=yipeng2-live docker/in.sh ros2 param get /route_server graph_filepath'
runsh 1407 nav2-tree "docker/ros.sh sed -n '37,42p' /opt/ros/lyrical/share/nav2_bt_navigator/behavior_trees/navigate_on_route_graph_w_recovery.xml | cut -c19-112" "IMAGE=yipeng-ros2-nav docker/ros.sh sed -n '37,42p' /opt/ros/lyrical/share/nav2_bt_navigator/behavior_trees/navigate_on_route_graph_w_recovery.xml | cut -c19-112"
runsh 1408 our-tree "sed -n '25,35p' ws/src/yipeng_nav/trees/lanes.xml | cut -c19-112"
runsh 1409 ride-with-lanes 'python3 nav/table.py rides n5-cars n6-lanes'
