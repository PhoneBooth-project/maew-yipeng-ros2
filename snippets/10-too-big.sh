# Gives a planner_server of its own the value of the first try and asks it to configure.
sed 's/lookup_table_size: 20.0/lookup_table_size: 40.0/' /ws/src/yipeng_nav/config/nav.yaml > /tmp/big.yaml
grep -o 'lookup_table_size: [0-9.]*' /tmp/big.yaml
ros2 run nav2_planner planner_server --ros-args --params-file /tmp/big.yaml > /tmp/log 2>&1 &
sleep 4
timeout 25 ros2 lifecycle set /planner_server configure
sleep 2
grep -o 'Exception: .*' /tmp/log | head -2
kill %1 2>/dev/null; true
