runsh 0901 amcl-settings "sed -n '/^amcl:/,/update_min_a/p' ws/src/yipeng_nav/config/nav.yaml | sed -n '3,4p;8,23p'"
runsh 0902 who-is-the-base "sed -n '20p;26p' ws/src/yipeng_nav/launch/nav.launch.py | cut -c1-100"
runsh 0903 map-to-odom "docker/in.sh ros2 run tf2_ros tf2_echo map odom" "TOWN=yipeng2-live docker/in.sh timeout 9 ros2 run tf2_ros tf2_echo map odom 2>/dev/null | grep -m3 -E 'At time|Translation|degree'"
runsh 0904 how-sure 'docker/ros.sh python3 /out/book/09-how-sure.py' 'TOWN=yipeng2-live docker/in.sh ros2 topic echo --once --field pose.covariance /amcl_pose > out/book/09-cov.txt && docker/ros.sh python3 /out/book/09-how-sure.py'
runsh 0905 slide 'docker/ros.sh python3 /out/book/09-slide.py'
runsh 0906 along-across 'docker/ros.sh python3 /out/book/09-along-across.py'
runsh 0907 same-error 'docker/ros.sh python3 /out/book/09-same-error.py'
runsh 0908 arrived 'python3 nav/table.py rides n4'
