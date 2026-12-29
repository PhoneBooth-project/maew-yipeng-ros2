runsh 1201 why-a-mask "sed -n '1,4p' nav/keepout.py | cut -c1-98"
runsh 1202 order-diff "d=ws/src/yipeng_nav/config; p='^ +(plugins|filters):'
diff <(grep -E \"\$p\" \$d/nav_edge.yaml) <(grep -E \"\$p\" \$d/nav.yaml) | cut -c1-92"
runsh 1203 to-the-water 'docker/ros.sh python3 /out/book/12-to-the-water.py'
runsh 1204 order 'docker/ros.sh python3 /out/book/12-order.py'
runsh 1205 grey-mask "sed -n '23,25p' nav/keepout.py | cut -c1-98"
runsh 1206 unknown 'docker/ros.sh python3 /out/book/12-unknown.py'
runsh 1207 water-now 'TOWN=yipeng2-live docker/in.sh python3 /out/book/12-water-now.py'
runsh 1208 no-mask "diff ws/src/yipeng_nav/config/nav.yaml ws/src/yipeng_nav/config/nav_nowater.yaml | cut -c1-92"
