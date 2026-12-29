# Pictures: `images/<name>.jpg` (one .png). Labels in the plots are English: say in the caption what they mean. Colours in the plots and in the viewer layout `slam`: green = truth, orange = where it believes it is, red = the wheels alone, blue = the true town or water. In the layouts `nav`, `navbig`, `navride`, `costs` it is different: green = the whole plan (`/plan`, only for a free ride), orange = the piece of plan it follows right now (`/transformed_global_plan`), red dots = the scanner, thin green net = the lane graph.

| name | chapter | what is seen |
|---|---|---|
| P01-through-the-gate | 1 | Nav2 view from above: the map it drew itself (white seen, grey unknown, black wall), the tuk-tuk in front of Tha Phae Gate, the plan as a green line through the gap |
| P01-on-the-lane | 1 | the tuk-tuk from behind on the moat road, orange piece of plan ahead, moat right |
| P02-viewer-nav | 2 | the layout `nav`: left the map with the tuk-tuk, right above the ride at a red light ball (it does not stop for it), right below the error in metres, all under 0.1 |
| P02-viewer-slam | 2 | the layout `slam` after about 1.7 km: left the map with three lines, right above close up, right below the error, about 20 m |
| P02-three-lines | 2 | the map while it is drawn, crooked wheels: green truth and orange belief lie almost on each other, the red line of the wheels leaves the town |
| P03-wheels-run-away | 3 | 449 m from the square through the gate north: red ends 81 m beside green |
| P05-first-map | 5 | left what it drew, right the same with the true town in blue: the moat side of the road has no line |
| P05-off-over-the-way | 5 | metres off over metres driven: wheels to 81, SLAM to 5 |
| P05-drawing | 5 | the viewer while the first street is drawn |
| P06-three-ways-to-get-lost | 6 | three rides of 2.5 km: our settings, settings as they come, our settings among 90 vehicles |
| P07-one-street-twice | 7 | part of the map of loop-traffic: the lower street climbs and meets the moat road too far north, near the other one; streets that cross wrongly at the right |
| P07-four-runs | 7 | error over the way, four runs among 90 vehicles, three of them run away after 1,900 m |
| P08-before-and-after-the-tape | 8 | red crooked, green corrected; dotted the wheels alone |
| P09-along-and-across | 9 | AMCL on the first map: metres off along the road (2) and across it (5) at the market |
| P10-before-the-gate | 10 | the tuk-tuk on the square before the ride, the gate behind stalls and posts, the drone on the ground at the left |
| P10-costs-at-the-gate | 10 | the global costmap at the gate: cyan forbidden, red to violet dear, black free, grey unknown, green plan |
| P11-stuck-at-the-kerb | 11 | the first ride: green way, red star the goal, the way back and forth beside it |
| P12-thirteen-centimetres | 12 | two rides beside the moat: left the mask after the margin, stopped at the red cross 0.13 m from the water; right the mask before the margin |
| P12-unknown-becomes-free (png) | 12 | the costmap around the gate twice: left with our first mask, everything white; right without it, grey is unknown |
| P12-water-forbidden | 12 | the costmap on the moat road: pink the moat as forbidden ground, grey unknown bank, two cars, the orange plan |
| P14-lane-graph | 14 | the lane graph of the Route Server as thin green lines on the moat road, the tuk-tuk on it |
| P14-viewer-lanes | 14 | the layout `nav` with lane graph on the left and the ride at the right |
| P15-the-kings-are-elsewhere | 15 | map cal-cars, blue the true houses: they lie about 7 m beside the drawn ones; red star the true kerb, in the grey |
| P16-ghost | 16 | black strokes in the lane where nothing stands, red cross the refused goal, orange the way up to it |
| P17-half-the-town | 17 | the way of one ride on its own map, from the square past the market to the Three Kings |
