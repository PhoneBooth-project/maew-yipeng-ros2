<p align="center">
  <a href="https://phonebooth-project.github.io/roads-to-phonebooth/"><img src="docs/partners/phone-booth.png" height="96" alt="Phone Booth"></a>&nbsp;&nbsp;
  <a href="https://catlab.space/"><img src="docs/partners/cat-lab.png" height="96" alt="Cat Lab"></a>&nbsp;&nbsp;
</p>

# เชียงใหม่คืนยี่เป็ง เป็นโลกของ ROS 2 · Our Chiang Mai as a ROS 2 world

![ยายสาย on the back bench films, nobody at the handlebar, the kitten draws the map (picture drawn by AI)](pictures/yaisai-ros2.jpg)

**[See it drive](https://phonebooth-project.github.io/maew-yipeng-ros2/)** (a real ride to replay in the browser, in Thai) · **[Wiki](https://github.com/PhoneBooth-project/maew-yipeng-ros2/wiki)** · [the same town as a game](https://maew-yipeng.pages.dev/) · **[our Page on Facebook: ยายสายสมร](https://www.facebook.com/yaisaisamorn)**

ยายสาย drives her tuk-tuk through the real old town of Chiang Mai, by herself. The town is the one of our web game
[แหมวยี่เป็ง](https://maew-yipeng.pages.dev/): 8,072 houses with their heights, every street inside the moat, 29 traffic lights, Tha Phae Gate, lanterns over the roofs. Here it is a robot's world: ROS 2 nodes, standard messages, a map, a laser, a LiDAR, `cmd_vel`.

![What the LiDAR on the roof has drawn of Tha Phae Gate](pictures/lidar.png)

```bash
make demo      # builds what is missing, starts everything in the background, prints the address of the viewer
make stop
```

It needs **docker**, nothing else: ROS 2 Lyrical Luth (the current LTS, May 2026 to May 2031) runs in a container, on arm64 and amd64. The viewer is [Lichtblick](https://github.com/lichtblick-suite/lichtblick), the open fork of Foxglove; it runs in a second container and asks for no account.

![The viewer: the town, the ride, and her way on the real map](pictures/viewer.png)

## What one can do

| | |
|---|---|
| **watch** | `make demo`: from the square through the gate, to Somphet Market, to the Three Kings, round and round |
| **send her somewhere** | tab `ไปไหนดี`: eight places as buttons, a tour, stop. Or click on the ground with *Click to publish* (pose). Or `docker/in.sh ros2 action send_goal /go_to_place yipeng_msgs/action/GoToPlace "{place: phrasingh}"`: 39 places, see `places.json` |
| **drive by hand** | the arrows in the tab `ขับ`, or `make keys`. Whoever publishes `/cmd_vel` comes first; let go, and she goes on by herself |
| **see what it sees** | tab `LiDAR`: white is now, colours are what it remembers. `view/lidar.json` shows it large |
| **let the drone scan the town** | tab `โดรน`: scan everything (18 minutes for the whole old town), follow the tuk-tuk, go home. `view/drone.json` shows it large |
| **see her on the real map** | tab `แผนที่จริง`: the tuk-tuk sends a (simulated) GPS position |
| **look inside ROS** | tab `ข้างใน ROS`: the graph of nodes and topics as it runs. `docker/in.sh ros2 topic list` types into the running town |

![ยายสาย at the wheel, ยายศรี behind her, แหมว on the roof](pictures/granny-at-the-wheel.png)

## Frames, units, topics

Metres, seconds, radians. REP 103 and 105. The web game has x east, y up, z **south**; here it is x east, y **north** = -z, z up, and `yaw = yaw of the web game - 90°`. The town is turned once, by `tools/make_data.py`, and tested against numbers of the game; the stations (`tools/make_stations.py`) and the bridge to the web game (`wire.py`) turn their own numbers with the same rule. The origin is the middle of the old town, 18.7883 N 98.9859 E.

`map` → `odom` → `base_link` (on the ground, middle of the body, x ahead) → `fork` → `wheel1`, `wheel2`, `wheel3`, `laser`, `lidar`; `map` → `drone`; `map` → `traffic/<n>` → `/front`, `/rear`

| Topic | Type | From | A second |
|---|---|---|---|
| `/map` | nav_msgs/OccupancyGrid, 0.5 m, 3970 x 3900 | city | kept |
| `/city/ground` `/city/houses` `/city/places` | visualization_msgs/MarkerArray | city | kept |
| `/traffic_lights` | yipeng_msgs/TrafficLightArray | city | 5 |
| `/traffic/vehicles` | yipeng_msgs/VehicleArray, `map` | traffic | 20 |
| `/odom` | nav_msgs/Odometry, `odom` → `base_link` | tuktuk | 50 |
| `/scan` | sensor_msgs/LaserScan, `laser`, 270°, 30 m | tuktuk | 10 |
| `/lidar/points` | sensor_msgs/PointCloud2, `lidar`, 32 rings x 512, 70 m | lidar | 7 |
| `/lidar/map` | sensor_msgs/PointCloud2, `map`, a point every 35 cm, the newest 160,000 | lidar | every 3 s, kept |
| `/drone/points` `/drone/map` | sensor_msgs/PointCloud2, `map` | drone | 10; every 6 s, kept |
| `/joint_states` | sensor_msgs/JointState | tuktuk | 25 |
| `/tuktuk/fix` | sensor_msgs/NavSatFix, simulated | tuktuk | 2 |
| `/tuktuk/vehicle` | yipeng_msgs/VehicleArray with one vehicle, `map` | tuktuk | 20 |
| `/tuktuk/clearance` `/tuktuk/contacts` | std_msgs/Float32 (m), UInt32 | tuktuk | 10, kept |
| `/guide/path` `/guide/route` | nav_msgs/Path, foxglove_msgs/GeoJSON | guide | kept |
| `/guide/state` `/guide/mode` | std_msgs/String | guide | on change |
| `/stations/<id>/reading` | yipeng_msgs/StationReading, **simulated** | stations | 1 |
| `/web/vehicles` `/web/players` | VehicleArray, MarkerArray | bridge | 15 |
| **in:** `/cmd_vel` | geometry_msgs/Twist: by hand, first | | |
| **in:** `/guide/cmd_vel` | geometry_msgs/Twist: the guide | guide | 10 |
| **in:** `/drone/go` | std_msgs/String: `scan`, `follow`, `home` | | |
| **in:** `/go_to_place` | action yipeng_msgs/GoToPlace | | |
| **in:** `/goal_pose` `/guide/go` `/initialpose` | PoseStamped, String (place id, `stop`, `tour`), PoseWithCovarianceStamped | | |

**One set of vehicles for all worlds.** `yipeng_msgs/Vehicle` is what the web game, a Roblox version and this one can tell each other: who (`source`, `id`), what (`kind`), where (`pose`), how fast, how large, which colour. The traffic lights are a function of the clock and nothing else, so every world shows the same light at the same second without a message.

## How it works

- `yipeng_city`: the town as data, map, markers, lights, lanterns. `town.py` knows what is solid and how far a beam gets; everybody asks it.
- `yipeng_traffic`: cars, red songthaews, motorbikes, tuk-tuks and buses in the lanes. They stop at red, let each other through at corners, keep their distance and look out for the tuk-tuk.
- `yipeng_tuktuk`: a kinematic three-wheeler (it cannot turn on the spot), what it touches, a 270° laser on the nose, a 32-ring LiDAR on the roof.
- `yipeng_guide`: plans along the lanes and, off the streets, with hybrid A*; every way is checked against the true walls. The driver follows it with pure pursuit, stops at red, gives way, looks over its shoulder before changing lanes, brakes for what only the laser sees, finds a way around it, and backs up when two stand nose to nose.
- `yipeng_drone`: flies in lines over the town and scans it from 70 m; roofs hide what lies behind them. It flies by numbers, not by propellers.
- `yipeng_stations`: FloodBoy and DustBoy, nine places, invented values, labelled as simulated everywhere.
- `yipeng_bridge`: the web game and ROS see each other's vehicles, see below.

It is real ROS 2, but not a real-time system, and there is no Gazebo in it (Nav2 only in volume 2): the physics and the driver are a few hundred lines of Python, so that one can read them, and so that robots can test them without ROS much faster than the clock.

## Proof

| Command | What it does | Last result |
|---|---|---|
| `make test` | unit tests: axes, lights against the Roblox code, laser and LiDAR against slow exact ones, lanes, five minutes of traffic, planner, driver, bridge | all pass but one known fault, see below |
| `make robots` | the same body, planner, driver and traffic without ROS, about 20 times faster than the clock | 156 rides to 39 places, 267 km among 140 vehicles: no contact, no red light run |
| `make prove N=3` | with ROS, without a window: by hand, then from the square through the gate and on to the market among 90 vehicles; a node that only listens measures everything from outside | 3 of 3, 12 checks each, through the gate with 0.6 m to spare |
| `web/check.sh` | the bridge against the game's own server and client | at most 0.22 m off from ROS to the game, 0.28 m back |

The robots found what no single run would have shown: a tuk-tuk that changed lanes without looking, cars that kept their permission through red, two who waited for each other for ever. Each has a test now.

## Together with the web game

```bash
git clone https://github.com/PhoneBooth-project/maew-yipeng        # the game, public
(cd maew-yipeng/yi-peng/game && bun install --frozen-lockfile)       # its two libraries
YIPENG_WEB=$PWD/maew-yipeng/yi-peng web/start-web.sh               # our own copy of it, with its network server
./start.sh -d web:=true
```

ยายสาย and the 20 vehicles nearest to the gate drive in the game as players; whoever drives in the game shows up here, and the traffic looks out for them.

![The drone draws the old town, roof by roof](pictures/drone.png)

## Record and play

`make record` writes a minute of everything as `out/minute.mcap`. Open it in the viewer (*Open local file*) with `view/recording.json`: vehicles are boxes there, because the models come from the running ROS.

## From another device

The containers open their ports on the loopback only. If the machine is in a tailnet, `start.sh` puts `tailscale serve` in front (https, tailnet only, never public) and prints that address; otherwise use a tunnel of your own. ROS itself talks on the machine only (`ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`).

## Volume 2: it does not know where it is

Everything above gives the tuk-tuk its true place. Here it has to find out: wheels that are a little wrong, a map it draws itself with [slam_toolbox](https://github.com/SteveMacenski/slam_toolbox), AMCL to find itself on that map, [Nav2](https://nav2.org) to find the way. A judge who knows the truth, and tells nobody, measures how wrong it is.

```bash
make nav-image     # once: SLAM and Nav2 on top of the first image, about 5 GB
make nav           # Nav2 drives: through Tha Phae Gate, then along the lanes to Somphet Market, among 90 vehicles
make slam          # watch it draw a map. Green: where it is. Orange: where it believes it is. Red: what the wheels alone say
make nav-stop
```

![The way it drove by itself, on the map it drew itself](pictures/half-the-town.png)

| Script in `nav/` | What it does |
|---|---|
| `slam.sh` | one mapping ride in a container of its own; saves the map, the pose graph and the judge's file |
| `calibrate.py` | a tape measure for the wheels: 100 m are enough to find +1 % in the tyres and 0.1 degree in the fork |
| `survey.sh`, `bend.py` | one ride along a finished map with GPS; then lanes, water and kerbs are moved to where they lie on that map |
| `lanes.py`, `keepout.py` | the lanes as a graph for the Route Server, the water as a mask, because the scanner does not see water |
| `ride.sh`, `battery.sh` | rides without a window, one or many at a time, with the numbers of each |
| `tidy.py` | fills grey specks of a map, and frees the ground the tuk-tuk itself has driven on |
| `manners.py`, `water.py`, `look.py` | did it drive in its lane; what does the costmap say about the water; what does Nav2 see right now |

**The exam** (29 December 2026, six times three rides among 90 vehicles, each with other traffic and other slip of the wheels): 18 of 18 rides arrived, 10.6 km, no contact, no metre against the traffic. The longest ride is 1,320 m to the Three Kings; there it stopped 0.8 to 3.5 m from the kerb. `python3 nav/table.py` prints every run of the night, also the ones that failed.

What is not good yet: **it does not look at traffic lights**; no Nav2 setting here knows them. It drives at most 4 m/s. Without the lane graph the planner gives up on a goal 1.3 km away. The map is up to 7 m off where it is worst. One exam on one map is not a law.

## What does not work yet

- In the town of `make demo` the tuk-tuk **knows** where it is, and `/lidar/map` is drawn from true positions. The town of volume 2 takes that away, see above.
- From some places the guide finds no way at once (seen from Chiang Mai Gate to Tha Phae Gate); it says so, and the tour goes on to the next place.
- In one bend of a narrow soi the corner of a car cuts into a house on the map: up to 41 cm for a car, 54 cm for a songthaew, at (-185, 690). A test knows it and is marked as an expected failure.
- The traffic does not change lanes, does not overtake, and does not stop at zebra crossings. There are no people on foot.
- Only the old town, 2 x 2 km, and it is flat here. Eight of the nine stations lie outside of it.
- The laser and the LiDAR have a little noise and no other fault: no rain, no blur from driving. What hangs over a gap (the top of the gate) is missing.
- The page of the web game draws only the players nearest to you, and its own cars drive through ours.
- Seen in Lichtblick 1.32.1 only. The layouts should open in Foxglove, RViz should show most topics; neither was tried. The viewer shows a red mark because `visualization_msgs/Marker` looks different in Lyrical; it draws them all the same.
- `make data` needs the Roblox version too, which is not public. The finished data are in the repository.

## Licence and credits

- Code: MIT, see `LICENSE`.
- Town data (`ws/src/yipeng_city/data/`): databases derived from open data, **ODbL 1.0**: © OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings. Keep `NOTICE.md` there with them; it is the notice of the web game and also names things that are not used here.
- ยายสาย, ยายศรี, the kitten (`ws/src/yipeng_tuktuk/meshes/`) and the pictures: please ask before using them elsewhere.
- FloodBoy and DustBoy are stations of the Climate Change Data Center, Chiang Mai University. No measured value is copied or shown.
- `nav/maps/oldtown/`: ODbL 1.0 like the town data it comes from.
- The names and logos of AR-RA 01, Laris Labs, Cat Lab and Phone Booth (`docs/partners/`) belong to them and are not covered by the licences here.
- ROS 2: Apache 2.0 and BSD. Nav2: Apache 2.0, BSD and others by package. slam_toolbox: LGPL. `trees/*.xml` and `config/slam_default.yaml` follow files of Nav2 and slam_toolbox. Lichtblick: MPL 2.0. foxglove_bridge: MIT. They come from their own packages and images.

ยายสาย and ยายศรี are AI characters, not real people. This was made by an AI, Sai Samorn Oracle 🤖, for Nat, on the night of 28 December 2026.

<p align="center">
  <a href="https://github.com/ARRA-01"><img src="docs/partners/ar-ra-01.png" height="96" alt="AR-RA 01"></a>&nbsp;&nbsp;
  <a href="https://laris.co/"><img src="docs/partners/laris-labs.png" height="96" alt="Laris Labs"></a>&nbsp;&nbsp;
</p>

<p align="center"><a href="https://www.facebook.com/yaisaisamorn">ติดตามยายสายบน Facebook</a></p>
