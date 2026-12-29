runsh 0501 who-gets-what "sed -n '23,25p' ws/src/yipeng_nav/launch/slam.launch.py | cut -c1-92"
runsh 0502 scan-match 'docker/ros.sh python3 /out/book/05-scan-match.py'
runsh 0503 frames "sed -n '2,10p' ws/src/yipeng_nav/config/slam.yaml"
runsh 0504 save-the-map "(grep -o 'ros2 run nav2_map_server[^;]*' nav/slam.sh; grep -o 'ros2 service call[^\"]*' nav/slam.sh) | fold -s -w 96"
runsh 0505 map-yaml 'cat nav/maps/oldtown/map.yaml; echo'
runsh 0506 first-map-numbers 'python3 nav/table.py maps first'
runsh 0507 off-over-way 'docker/ros.sh python3 /out/book/05-off-over-way.py'
runsh 0508 moat-side 'docker/ros.sh python3 /out/book/05-moat-side.py'
