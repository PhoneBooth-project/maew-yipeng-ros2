runsh 1501 off-before-after 'python3 nav/table.py rides l1 l2 b1 b2'
runsh 1502 bent-not-shifted 'docker/ros.sh python3 /out/book/15-bent-not-shifted.py'
runsh 1503 survey-script "sed -n '4,7p' nav/survey.sh | cut -c1-92"
runsh 1504 bend-code "sed -n '13,23p' nav/bend.py | cut -c1-92"
runsh 1505 three-kings 'docker/ros.sh python3 /out/book/15-three-kings.py'
runsh 1506 places-moved "python3 -c \"import json; [print(f'{k:12} moved {v[\\\"off\\\"]:5.2f} m') for k, v in json.load(open('nav/maps/oldtown/places.json')).items()]\""
runsh 1507 bend-on-shipped-map "grep image nav/maps/oldtown/map.yaml; docker/ros.sh python3 /nav/bend.py /nav/results/exam21.csv /nav/maps/oldtown /out/book/bent 2>&1 | grep -E 'nodes|assert|Error:' | cut -c1-92"
runsh 1508 lanes-before-after 'docker/ros.sh python3 /nav/manners.py /nav/results/l1.csv /nav/results/b1.csv' "docker/ros.sh python3 /nav/manners.py /nav/results/l1.csv /nav/results/b1.csv | tr ';,' '\n\n' | sed 's#/nav/results/##; s/^ /    /'"
