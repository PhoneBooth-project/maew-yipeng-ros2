runsh 0301 wheels-code "sed -n '20,26p' ws/src/yipeng_tuktuk/yipeng_tuktuk/wheels.py | cut -c1-92"
runsh 0302 three-faults 'docker/ros.sh python3 /out/book/03-three-faults.py'
runsh 0303 first-ride 'python3 nav/table.py maps first'
runsh 0304 over-the-way 'docker/ros.sh python3 /out/book/03-over-the-way.py'
runsh 0305 chance 'docker/ros.sh python3 /out/book/03-chance.py'
runsh 0306 tests 'docker/ros.sh python3 -m pytest -q -p no:cacheprovider src/yipeng_tuktuk/test/test_wheels.py'
runsh 0307 knows "sed -n '8,9p' ws/src/yipeng_tuktuk/yipeng_tuktuk/tuktuk_node.py | fold -s -w 92"
runsh 0308 who-says-tf "TOWN=yipeng2-live docker/in.sh ros2 topic info -v /tf --no-daemon --spin-time 5 | sed '/Subscription/q' | grep -E 'count|Node name'"
runsh 0309 map-to-odom "TOWN=yipeng2-live docker/in.sh timeout 8 ros2 run tf2_ros tf2_echo map odom 2>&1 | grep -m2 -E 'Translation|degree'" "TOWN=yipeng2-live docker/in.sh timeout 8 ros2 run tf2_ros tf2_echo map odom 2>&1 | grep -m2 -E 'Translation|degree'"
