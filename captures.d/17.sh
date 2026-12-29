runsh 1701 battery "sed -n '2,4p' nav/battery.sh | cut -c1-96"
runsh 1702 nav-test "grep -A1 '^nav-test:' Makefile | cut -c1-96"
runsh 1703 exam-table 'python3 nav/table.py rides exam21 exam22 exam23 exam24 exam25 exam26'
runsh 1704 exam-sums 'docker/ros.sh python3 /out/book/17-exam.py'
runsh 1705 manners $'R=/nav/results\ndocker/ros.sh python3 /nav/manners.py $R/exam21.csv $R/exam22.csv | sed \'s/[:;] /\\n    /g\''
runsh 1706 seeds 'docker/ros.sh python3 /out/book/17-seeds.py'
runsh 1707 arrived-code "cd ws/src/yipeng_nav; grep -o 'arrived=bool([^)]*)\\|off = math[^;]*\\|int(not all.*))' */ride.py"
