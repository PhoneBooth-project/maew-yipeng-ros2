runsh 0401 sums-code "sed -n '18,26p' ws/src/yipeng_nav/yipeng_nav/judge.py | cut -c1-92"
runsh 0402 compare-code "sed -n '39,40p;44,53p' ws/src/yipeng_nav/yipeng_nav/judge.py | cut -c1-92"
runsh 0403 who-knows-the-truth "TOWN=yipeng2-live docker/in.sh ros2 topic info -v --no-daemon --spin-time 5 /tuktuk/vehicle | grep -E 'count|Node name'"
runsh 0404 error-now 'TOWN=yipeng2-live docker/in.sh ros2 topic echo --once /judge/error'
runsh 0405 wrong-moment 'docker/ros.sh python3 /out/book/04-wrong-moment.py'
runsh 0406 three-numbers 'docker/ros.sh python3 /out/book/04-three-numbers.py'
runsh 0407 arrived-and-there 'python3 nav/table.py rides n4 f1'
runsh 0408 judge-tests 'docker/ros.sh python3 -m pytest -q -p no:cacheprovider src/yipeng_nav/test/test_judge.py'
