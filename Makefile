# Our Chiang Mai of the Yi Peng night as a ROS 2 world. Every target works on Linux with docker; on a Mac it uses a colima VM of its own.
TOUR ?= thaphae,somphet,threekings,chiangmaigate
N ?= 3
RIDES ?= thaphae,somphet+lanes
VEHICLES ?= 90
TAPE := book_size:=0.0099 book_fork:=0.1051
M := /nav/maps/oldtown
MAP := map:=$(M)/map.yaml keepout:=$(M)/keepout.yaml places:=$(M)/places.json graph:=$(M)/lanes.geojson $(TAPE)
.PHONY: demo start stop build test robots prove record link keys data nav-image nav slam nav-stop nav-test
demo:            ## the town, and ยายสาย drives her round by herself: through the gate, to the market, to the three kings
	./start.sh -d tour:=$(TOUR)
start:           ## the town; the tuk-tuk waits until somebody drives it or asks it to go somewhere
	./start.sh -d
stop:
	./start.sh stop
build:
	docker/ros.sh colcon build --symlink-install
test: build      ## unit tests, about a minute
	docker/ros.sh python3 -m pytest -q -p no:cacheprovider src/yipeng_city/test src/yipeng_traffic/test src/yipeng_tuktuk/test src/yipeng_guide/test src/yipeng_drone/test src/yipeng_stations/test src/yipeng_bridge/test src/yipeng_nav/test
robots: build    ## robots drive to 12 places through the traffic, many times faster than the clock
	docker/ros.sh python3 /tools/robots.py --trips 12 --chain
prove: build     ## the proof with ROS, N times in a row, without a window
	./prove.sh $(N)
record:          ## one minute of the running town as out/minute.mcap
	./record.sh 60
link:            ## the address of the viewer
	@cat out/link.txt
nav-image:       ## volume 2: the image with SLAM and Nav2 on top (about 5 GB)
	docker image inspect yipeng-ros2 >/dev/null 2>&1 || docker build -t yipeng-ros2 docker
	docker build -t yipeng-ros2-nav -f docker/Dockerfile.nav docker
nav: build       ## volume 2: Nav2 drives, on a map the tuk-tuk drew itself; RIDES=thaphae,somphet+lanes; RIDES=none: it waits for your click
	nav/live.sh nav rides:=$(RIDES) vehicles:=$(VEHICLES) $(MAP)
slam: build      ## volume 2: watch it draw a map; the guide drives
	nav/live.sh slam tour:=somphet,threekings vehicles:=$(VEHICLES) $(TAPE)
nav-stop:
	nav/live.sh stop
nav-test: build  ## volume 2: three rides without a window, one after the other
	nav/battery.sh oldtown 1 560 "test|thaphae,somphet+lanes,threekings+lanes|vehicles:=90 $(MAP)"
keys:            ## drive by hand with the keyboard: i , j l k
	docker exec -it yipeng-town bash -c 'source /opt/ros/lyrical/setup.bash; ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:=4.0 -p turn:=0.9'
data:            ## town, streets and vehicles out of the web game and the Roblox version (YIPENG_WEB and YIPENG_ROBLOX say where they lie)
	uv run --no-project --with shapely --with numpy --with mapbox-earcut --with pillow python -I tools/make_data.py
	uv run --no-project --with numpy python -I tools/make_meshes.py
	uv run --no-project --with numpy python -I tools/check_front.py
