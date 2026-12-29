# EVIDENCE, the step before the writing (for the agents that prepare chapters)

You prepare chapters so that a writer who knows nothing of it can write them truthfully. You run things and choose; you write no chapter.
Read `BRIEF.md`, `OUTLINE.md`, `FACTS.md`, and in `PICTURES.md` the rows of your chapters. Then read the source files of each chapter in the clone fully enough to explain them to a beginner.

**Volume 2, read this first.** The clone has a live town of volume 2: container `yipeng2-live`, Nav2 up, the tuk-tuk has done three rides and stands at the Three Kings. `TOWN=yipeng2-live docker/in.sh ros2 …` types into it (`ros2 topic list --no-daemon --spin-time 5`, `ros2 topic echo --once /amcl_pose`, `ros2 param get /planner_server GridBased.minimum_turning_radius`, `ros2 lifecycle get /amcl`, `ros2 node list`…). ONLY LOOK: no goals, no parameters set, no lifecycle changes, no stopping. If it is not there, say so in your report, do not start it.
Everything the night produced can be computed again in seconds: `python3 nav/table.py maps|rides [names]`, the rides as csv in `nav/results/` (columns: t, true x y yaw, believed x y yaw, wheels x y yaw), the map in `nav/maps/oldtown/`. Scripts that need numpy run as `docker/ros.sh python3 /nav/…` (for example `docker/ros.sh python3 /nav/calibrate.py /nav/results/first.csv 100`, `docker/ros.sh python3 /nav/manners.py /nav/results/n4.csv`). Snippets import with `sys.path[:0] = ['/nav'] + [f'/ws/src/yipeng_{p}' for p in ('city', 'traffic', 'tuktuk', 'guide', 'nav')]`. The image has no pillow, so png files cannot be read there. Long runs (`nav/slam.sh`, `nav/ride.sh`, `nav/battery.sh`, `nav/survey.sh`, `make nav`, `make slam`, `make nav-image`) are FORBIDDEN for you: the lead has run them, their results are what `table.py` prints; captures of `make nav` for chapter 1 are made by the lead (0101 to 0103).
The book is about failures and their causes: `NOTES.md` has them all, with the run names. Show the failing configuration beside the good one with `diff` or `sed` (`config/nav_edge.yaml`, `config/nav_blind.yaml`, `trees/old_plan.xml`, `config/slam_default.yaml`).

For each of your chapters NN make three files in this folder.

**1. `captures.d/NN.sh`** — 6 to 9 lines `runsh NNxx slug "command as the reader types it" ["command that really runs, only if it must differ"]`, numbered NN01, NN02, … in the order of the chapter. They run in the root of a clone on a Linux machine with docker.
- What a reader can type in a fresh clone and what PROVES a sentence of the chapter: `sed -n '40,62p' ws/src/…/town.py` (code to explain, at most 24 lines, and because lines are long rather `sed -n '40,52p' … | cut -c1-92`), `docker/ros.sh python3 -m pytest -q src/yipeng_tuktuk/test/test_body.py` (run a test file, not the whole suite), `docker/ros.sh python3 /out/book/NN-slug.py`, `docker/in.sh ros2 topic echo --once /odom` (see above), `wc`, `python3 -c`. At least two per chapter must calculate or measure something, not only show code.
- Scripts longer than about 5 lines go into `snippets/NN-slug.py` here (at most 40 lines, readable, they are printed in the book) and are shown and run as `docker/ros.sh python3 /out/book/NN-slug.py`; the runner copies them there. They begin with `import sys; sys.path[:0] = [f'/ws/src/yipeng_{p}' for p in ('city', 'traffic', 'tuktuk', 'guide', 'drone')]` when they import our modules; `Town('/ws/src/yipeng_city/data')` loads the town. The world without ROS runs in them: Traffic, Body, Planner, Driver, Lidar, Drone.
- Every one under 60 seconds, output at most 40 lines and at most 100 characters wide.
- FORBIDDEN, because the running town would die or others are disturbed: `make demo`, `make stop`, `start.sh`, `prove.sh`, `web/*.sh`, `view/share.sh`, `docker stop`, `git` commands that write, anything with `sudo`. The lead makes those captures (see above). In the running town only look.
- Run with `RUNNER=/opt/tmp/sai-nat/book2/run.sh zsh capture.sh NN`, read every result, mend until it exits 0 (or shows the failure you want to show) and shows what you claim. A result that surprises you is good material: say so in the plan. Numbers already used by the lead stay; go on after them.

**2. `graphics.d/NN.json`** — 2 to 4 colour cards in the format of `~/.claude/skills/press-teaser/scripts/graphics.py` (read its head): `proof` (2 to 4 big numbers), `flow` (3 to 5 steps), `compare` (two sides, at most 4 short lines each). ids `GNNa-slug`, `GNNb-slug`. Short Thai, technical words in English, numbers only from your captures or FACTS (`"src": "capture NN03"`). One idea per card. A number box holds at most 10 characters.

**3. `outline.d/NN.md`** — the plan for the writer, first line exactly in this form, all pictures in the order in which they come:
`### บทที่ N: <Thai title>  (images: PNN-slug, NN01-slug, GNNa-slug, NN02-slug, …)`
then
- `you can:` what the reader can do or see at the end
- `sections:` 4 to 6 lines, each: Thai heading · what it explains in one or two sentences · which pictures belong there · the reason as the code comment, the test or NOTES.md gives it (name the file and line)
- `traps:` what went wrong once and how it was found, with file and line, or NOTES.md
- `other town:` which files and values somebody changes for another place
- `words:` every technical word that needs a plain Thai explanation, with your one-line explanation
- `careful:` what a writer could easily get wrong or overstate here
- `proof:` captures NN01-NNxx and FACTS lines used

The story of the making, with every failure and its cause, stands in `NOTES.md`; use what belongs to your chapter. 

Rules: at most 3 heavy processes at once; no run longer than a minute; do not run git in the book's repo; touch only your own files. Report in at most 10 lines per agent: chapters done, captures that exit 0, cards, the most interesting thing you found, contradictions between FACTS/OUTLINE and what you measured.
