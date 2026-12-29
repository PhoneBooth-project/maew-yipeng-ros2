# FACTS (29 December 2026, public repo, volume 2)

| What | Number | From |
|---|---|---|
| ROS 2 | Lyrical Luth, LTS, May 2026 to May 2031 | docs.ros.org |
| Nav2, slam_toolbox | 1.5.4 and 2.10.0, packages of ROS 2 Lyrical | `apt-cache policy` in the image |
| image `yipeng-ros2-nav` | 5.37 GB as docker shows it | `docker images` |
| tuk-tuk | 3.3 x 1.5 m, axles 2.08 m apart, rear axle 0.88 m behind the middle, tightest turn 2.47 m (rear axle), planned 3.2 m | `body.py`, `nav.yaml` |
| scanner | 361 beams, 270 degrees, 30 m, 10 a second, `inf` where nothing is | `body.py` |
| faults put into the wheels | tyres +1 %, fork 0.1 degrees, chance 4 mm and 0.002 rad after a metre | `wheels.py` |
| Tha Phae Gate | 4.2 m between the wings of the door on the plan, 2.8 m really free at the narrowest | volume 1 |
| our map grid | 0.2 m; default of slam_toolbox 0.05 m | `slam.yaml` |
| Nav2 drives at most | 4 m/s, back 1.5 m/s | `nav.yaml` |
| lane graph | 297 nodes, 396 edges after dead ends are gone, 524 and 684 before | `bend.py` |
| water on the map | 6,298 m2 | `water.py` |
| tidy.py | 2,064 m2 of specks, 1,352 m2 under the own wheels | its output |
| unknown share of the costmap | 90 % without the bad mask, 0 % with it | `mask`, `nomask` |

## Measured (all runs in `RUNS.txt`, made by `python3 nav/table.py`; the rides as csv in `nav/results/`)
- 449 m: wheels alone 81.0 m off, SLAM 5.2 m.
- tape measure over the first 100 m: +0.99 %, 0.105 degrees.
- 2.5 km with crooked wheels 621 to 652 m off by the wheels alone; corrected 17 to 26 m.
- the exam: 6 runs of 3 rides, 90 vehicles, every run with another seed for the traffic and the wheels: 18 of 18 arrived, 10.6 km, 0 contacts, 0 m against the traffic, 1,580 to 1,598 m of each 1,775 m in the lane. Distance to the true kerb: gate 0.4 to 0.8 m, market 0.8 to 1.4 m, Three Kings 0.8 to 3.5 m. The longest ride 1,320 m in 341 to 350 s. Recoveries: 2 in one ride, none in 17.
- the exam before it (mask still wrong): 17 of 18. It does not count.
- in the lane or not: before lanes 132 m of 454 with the traffic, 322 beside the lanes; with the graph 280; with the graph bent onto the map 341.

## Say it right
- "off" = metres between the true place and the true kerb or the believed place, measured by the judge. "arrived" = Nav2 says so.
- The guide of volume 1 drives while the map is made, and it knows the true place. SLAM gets the scanner and the wheels only.
- GPS in the survey is simulated and without error: real GPS would be metres off. Say so where bend.py is explained.
- The seeds change chance, not the faults: +1 % and 0.1 degree are the same in all runs, and the correction was measured on one of them.
- Nav2 does not know red lights here.
- The mapping rides are driven by the guide at a median of about 9 m/s; the comment "at 5 m/s" in `slam.yaml` is older. Nav2 drives at most 4 m/s.
- `make nav` uses the map that comes with the code (`nav/maps/oldtown/`). It draws nothing. `make slam` draws.
- The ride of chapter 1 (captures 0102, 0103) is a run of its own, not one of the exam.
