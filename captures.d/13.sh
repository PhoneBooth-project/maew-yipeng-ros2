runsh 1301 scanner-numbers "sed -n '12p;74,79p' ws/src/yipeng_tuktuk/yipeng_tuktuk/body.py | cut -c1-100"
runsh 1302 backed-into-wall 'docker/ros.sh python3 /out/book/13-backed.py'
runsh 1303 behind-two-eyes 'docker/ros.sh python3 /out/book/13-eyes-behind.py'
runsh 1304 blind-against-both "diff ws/src/yipeng_nav/config/nav_blind.yaml ws/src/yipeng_nav/config/nav.yaml | grep -E 'sources|roof' | cut -c1-92"
runsh 1305 mark-and-clear "sed -n '117,118p' ws/src/yipeng_nav/config/nav.yaml | grep -o -E '[a-z_]+: ([^,{}]+)' | paste -d' ' - - -"
runsh 1306 running-sources 'docker/in.sh ros2 param get /local_costmap/local_costmap obstacle_layer.observation_sources' 'TOWN=yipeng2-live docker/in.sh ros2 param get /local_costmap/local_costmap obstacle_layer.observation_sources'
runsh 1307 low-things 'docker/ros.sh python3 /out/book/13-low-things.py'
runsh 1308 backup-in-trees "grep -n -E '<BackUp|local_costmap_topic|behavior_plugins' ws/src/yipeng_nav/trees/tuktuk.xml ws/src/yipeng_nav/config/nav.yaml | sed 's#ws/src/yipeng_nav/##' | cut -c1-92"
runsh 1309 before-and-after 'python3 nav/table.py rides far2 far4'
