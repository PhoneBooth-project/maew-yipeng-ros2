runsh 1801 says 'docker/ros.sh python3 /out/book/18-says.py'
runsh 1802 old-plan "sed -n '1,2p' ws/src/yipeng_nav/trees/old_plan.xml | fold -s -w 96"
runsh 1803 filter-order "grep -ho 'plugins: \[static_layer[^]]*\]' ws/src/yipeng_nav/config/nav{_edge,}.yaml"
runsh 1804 eye-at-back "(cd ws/src/yipeng_nav/config; grep -c 'sources: scan roof' nav_blind.yaml nav.yaml)"
runsh 1805 mask-grey "grep -o 'np.where(wet[^)]*)' nav/keepout.py"
runsh 1806 dead-ends 'docker/ros.sh python3 /out/book/18-dead-ends.py'
runsh 1807 lost 'python3 nav/table.py maps first loop-traffic town-ours cal-empty'
runsh 1808 table-size "grep -n 'lookup_table_size' ws/src/yipeng_nav/config/nav.yaml"
runsh 1809 waits "grep -o '<Wait[^>]*>\|<BackUp[^>]*>' ws/src/yipeng_nav/trees/lanes.xml"
