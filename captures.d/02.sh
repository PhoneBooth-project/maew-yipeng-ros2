runsh 0201 colours 'python3 out/book/02-colours.py'
runsh 0202 judge-draws "sed -n '55,59p' ws/src/yipeng_nav/yipeng_nav/judge.py | cut -c1-92"
runsh 0203 error-plot 'docker/ros.sh python3 /out/book/02-error-plot.py'
runsh 0204 two-maps 'python3 nav/table.py maps first loop-ours'
runsh 0205 viewer-may "sed -n '/^# What the viewer may/,/^MAY/p' ws/src/yipeng_bringup/launch/town.launch.py | cut -c1-92"
runsh 0206 who-hears-a-click "TOWN=yipeng2-live docker/in.sh ros2 topic info -v /goal_pose --no-daemon --spin-time 5 | grep -E 'count|Node name'"
runsh 0207 only-one-hears "grep -n \"guide='true'\" ws/src/yipeng_nav/launch/nav.launch.py | cut -c1-20; grep -n '^guide:' ws/src/yipeng_bringup/launch/town.launch.py | cut -c1-96"
runsh 0208 who-may-steer "grep -A4 'def wish' ws/src/yipeng_tuktuk/yipeng_tuktuk/tuktuk_node.py | cut -c1-92"
runsh 0209 who-says-cmd-vel "TOWN=yipeng2-live docker/in.sh ros2 topic info -v /cmd_vel --no-daemon --spin-time 5 | grep -E 'count|Node name'"
