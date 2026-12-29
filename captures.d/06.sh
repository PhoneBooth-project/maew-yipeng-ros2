runsh 0601 what-differs 'docker/ros.sh python3 /out/book/06-differs.py'
runsh 0602 reasons-in-the-file "sed -n '11,15p;29p' ws/src/yipeng_nav/config/slam.yaml | fold -s -w 96"
runsh 0603 grid-size 'docker/ros.sh python3 /out/book/06-grid.py'
runsh 0604 between-scans 'docker/ros.sh python3 /out/book/06-between-scans.py'
runsh 0605 loop-search 'docker/ros.sh python3 /out/book/06-loop-search.py'
runsh 0606 change-one-thing "sed 's/resolution: 0.2 /resolution: 0.1 /' ws/src/yipeng_nav/config/slam.yaml > out/one.yaml; diff ws/src/yipeng_nav/config/slam.yaml out/one.yaml | cut -c1-92" "sed 's/resolution: 0.2 /resolution: 0.1 /' ws/src/yipeng_nav/config/slam.yaml > out/one.yaml; diff ws/src/yipeng_nav/config/slam.yaml out/one.yaml | cut -c1-92; true"
runsh 0607 default-against-ours 'python3 nav/table.py maps loop-default loop-ours'
