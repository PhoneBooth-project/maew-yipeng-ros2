runsh 0801 calibrate-code "sed -n '7,10p' nav/calibrate.py | cut -c1-92"
runsh 0802 hundred-metres 'docker/ros.sh python3 /nav/calibrate.py /nav/results/first.csv 100 | fold -s -w 96'
runsh 0803 by-hand "python3 -c 'import math; print(98.3/97.4-1, math.degrees(math.atan(math.radians(5)/98.3*2.08)))'"
runsh 0804 how-long $'for m in 10 30 100 400; do echo "$m m:"\n  docker/ros.sh python3 /nav/calibrate.py /nav/results/first.csv $m | tail -1\ndone'
runsh 0805 taken-off "sed -n '25,26p' ws/src/yipeng_tuktuk/yipeng_tuktuk/wheels.py | cut -c1-92"
runsh 0806 before-and-after 'python3 nav/table.py maps loop-ours cal-empty cal-cars cal-cars-strict'
runsh 0807 wheels-at-500 'docker/ros.sh python3 /out/book/08-wheels-at-500.py'
runsh 0808 the-goal 'python3 nav/table.py rides n4 f1'
runsh 0809 wheel-tests 'docker/ros.sh python3 -m pytest -q src/yipeng_tuktuk/test/test_wheels.py'
