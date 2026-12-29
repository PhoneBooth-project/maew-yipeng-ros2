runsh 0701 loop-settings "sed -n '28,33p' ws/src/yipeng_nav/config/slam.yaml"
runsh 0702 strict-and-none 'cd ws/src/yipeng_nav/config; diff slam.yaml slam_strict.yaml; diff slam.yaml slam_noloop.yaml' 'cd ws/src/yipeng_nav/config; diff slam.yaml slam_strict.yaml; diff slam.yaml slam_noloop.yaml; true'
runsh 0703 four-runs 'python3 nav/table.py maps town-ours town-strict town-noloop loop-traffic'
runsh 0704 direction 'docker/ros.sh python3 /out/book/07-direction.py'
runsh 0705 ten-degrees "python3 -c 'import math; print(500*math.sin(math.radians(10)), \"m off\")'"
runsh 0706 drawn-twice 'docker/ros.sh python3 /out/book/07-twice.py'
runsh 0707 empty-streets 'python3 nav/table.py maps loop-ours loop-default'
