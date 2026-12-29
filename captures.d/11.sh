runsh 1101 first-rides 'python3 nav/table.py rides n1 n2 | head -3'
runsh 1102 the-message 'python3 -c "
import json
q = json.load(open(\"nav/results/runs.json\"))[\"rides\"][\"n1\"][0]
print(q[\"says\"], \"| recoveries\", q[\"recoveries\"], \"| backwards\", round(q[\"backwards\"], 1), \"m\")"'
runsh 1103 at-the-goal 'docker/ros.sh python3 /out/book/11-at-the-goal.py'
runsh 1104 tolerance "grep -o '[a-z]*_goal_tolerance: [0-9.]*' ws/src/yipeng_nav/config/nav.yaml"
runsh 1105 old-tree "sed -n '7,16p' ws/src/yipeng_nav/trees/old_plan.xml | cut -c9-108"
runsh 1106 new-tree "sed -n '6,11p;20,21p' ws/src/yipeng_nav/trees/tuktuk.xml | cut -c9-108"
runsh 1107 two-trees 'docker/ros.sh python3 /out/book/11-two-trees.py'
runsh 1108 no-spin "grep -o 'behavior_plugins: .*' ws/src/yipeng_nav/config/nav.yaml
grep -c '<Spin' ws/src/yipeng_nav/trees/*.xml || true"
runsh 1109 tree-in-use 'TOWN=yipeng2-live docker/in.sh ros2 param get /bt_navigator default_nav_to_pose_bt_xml'
