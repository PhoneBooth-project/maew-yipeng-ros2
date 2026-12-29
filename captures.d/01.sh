runsh 0101 nav-image "make nav-image 2>&1 | tail -2"
runsh 0102 make-nav "make nav" "make nav 2>&1 | tail -2 | sed 's/?ds=.*/?ds=.../' | cut -c1-96"
runsh 0103 the-rides "grep '\"ride\"' out/nav/live/log.txt | tr ',' '\\n'" "for i in \$(seq 60); do [ \$(grep -c 'ride-.*\"ride\"' out/nav/live/log.txt) -ge 2 ] && break; sleep 3; done; grep '\"ride\"' out/nav/live/log.txt | sed 's/^\[ride-[0-9]*\] //' | tr ',' '\n' | cut -c1-90"
runsh 0104 nav-target "sed -n '6,8p;/^nav:/,+1p' Makefile | cut -c1-92"
runsh 0105 versions 'IMAGE=yipeng-ros2-nav docker/ros.sh dpkg-query -W ros-lyrical-navigation2 ros-lyrical-slam-toolbox'
runsh 0106 nodes 'TOWN=yipeng2-live docker/in.sh ros2 node list --no-daemon --spin-time 5 | grep -v transform'
runsh 0107 map-size 'docker/ros.sh python3 /out/book/01-map-size.py'
runsh 0108 numbers 'docker/ros.sh python3 /out/book/01-the-rides.py'
runsh 0109 stop-code "grep -n 'docker stop' nav/live.sh | cut -c1-92"
