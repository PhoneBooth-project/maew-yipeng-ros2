# Notice

The code in this repository is under the MIT licence (see `LICENSE`). The map data and the libraries have licences of
their own, listed here.

## Map data: Open Database License 1.0

`city/city.json` and `city/buildings.bin`, and their copies in the built page, are databases derived from the sources below. They
are made available under the Open Database License (ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/

If you pass these files on, changed or not, keep this notice and the same licence. If you show a map or a picture made
from them, credit the sources, for example:

    © OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings

| What | Source | Licence of the source |
|---|---|---|
| Roads and their names, one-way streets, water, parks, trees, city gates, temple grounds | OpenStreetMap, from the Geofabrik extract of Thailand of 23 December 2026 | © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright |
| Building outlines | Overture Maps Foundation, buildings theme, release 2026-12-16.0 | ODbL 1.0, https://docs.overturemaps.org/attribution/ |
| Building heights | Google Open Buildings 2.5D Temporal, year 2023 | CC BY 4.0 or ODbL 1.0, as the user prefers; used here under ODbL 1.0, https://sites.research.google/gr/open-buildings/temporal/ |

The 117,289 outlines used from Overture Maps come from three places: Google Open Buildings (64,234, CC BY 4.0),
OpenStreetMap (30,861, © OpenStreetMap contributors, ODbL) and Global ML Building Footprints by Microsoft (22,194, ODbL).

`hill.bin` (heights of the ground, one point every 40 m) comes from the Terrain Tiles by Mapzen / Tilezen on AWS Open Data, made from NASA SRTM
and others, free to use with credit: https://github.com/tilezen/joerd/blob/master/docs/attribution.md. `coast.json` is invented.

`maplabels.json` (names, grounds of temples, schools and parks, alleys and footways, rails, small waters, for the map in the game) is derived from
OpenStreetMap as of 27 December 2026, © OpenStreetMap contributors, ODbL 1.0; the shapes of the airport in it come from `plugins/airport` of the public
repository laris-co/chiang-mai-traffic-wasm (OpenStreetMap and AIP Thailand). `tools/maplabels.py` is the full description of it.

`places.json` and `paths.json` (places one can be taken to, footpaths and lanes of the old town) are derived from OpenStreetMap as well, read through the
Overpass API on 28 December 2026, © OpenStreetMap contributors, ODbL 1.0. The sentences about the places are our own words; each names its source.

`satellite.jpg` and `satellite-west.jpg`: contains modified Copernicus Sentinel data 2026 (Sentinel-2, scene S2A_47QMA_20261211_0_L2A of 11 December 2026, bands of visible
light, cut out, brightened, as a JPEG; `satellite.json` says which square it covers). It may be used, changed and passed on by anybody, also for
money, under the [legal notice on Copernicus Sentinel data](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice). Whoever
passes it on keeps this notice and does not give the impression that the European Union or ESA endorses what is made with it. Neither of them made,
checked or endorses this project.

`airport.json` and `game/airport-site.json` are databases derived from OpenStreetMap, © OpenStreetMap contributors, ODbL 1.0 (taxiways, aprons, building
outlines, state of 27 December 2026), with building heights from Google Open Buildings 2.5D Temporal and Overture Maps. The runway, its thresholds, the
stands, widths, lights and radio aids are facts from the AIP of Thailand, VTCC AD 2, 24 December 2026. **Not for navigation.** What the buildings look
like was modelled after photographs; heights of the terminal were measured in "Chiang Mai International Airport 2025.jpg", Wikimedia Commons, CC BY-SA
4.0. No picture is in this repository. The hall behind the doors, the gates in the inner fences and the aircraft are invented. The files and the program
that draws them (`game/airport*.js`) come from our own repository https://github.com/laris-co/chiang-mai-traffic-wasm, the program under the MIT licence. The aircraft, their
colours and their timetable are made up: no airline and no real type is shown.

What was changed: everything was cut to one rectangle, turned into metres and simplified a little; outlines under 20 m² or
with a confidence below 0.7 were left out; the heights were read from Google's raster under each outline. The scripts in
`tools/` are the full description of it.

The papers behind the two Google sets:

- W. Sirko et al., Continental-scale building detection from high resolution satellite imagery, arXiv:2107.12283, 2021
- W. Sirko et al., High-Resolution Building and Road Detection from Sentinel-2, arXiv:2310.11622, 2023

None of these organisations made, checked or endorses this project.

## The old town as it is today: Open Database License 1.0

`oldtown.json`, `shops.json`, `temples.json` and `signs/signs.json` are databases derived from OpenStreetMap, © OpenStreetMap contributors, ODbL 1.0, state of
27 December 2026, 21:18 UTC, and from the outlines above. `buildings.bin` and `city.json` differ from the public ones: streets have the width that was measured between
the houses, and houses that reached into a street were cut back. `tools/README.md` says what is from the map, what was measured and what is assumed.
`roofs.bin` (the colour of every roof), `green.bin` (where it is green) and `woods.bin` (where the mountain is wooded) were read from the pictures below: contains modified
Copernicus Sentinel data 2026.

The land around that first box, up to the shore of the game, came later: 1,439 roads, 109 lakes and ponds and the names of the mountain from OpenStreetMap, state of 28 December
2026; 19,053 houses from Overture Maps, release 2026-12-16.0, with heights from Google Open Buildings 2.5D Temporal, year 2023. `region` in `city.json` says from which number on.

## Two temples: CC BY 4.0

The models in `scans/` were made from two scans on Sketchfab, each under the
[Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/). **These files are not under the MIT licence.**

| Temple | Title of the scan | Author | Source |
|---|---|---|---|
| Viharn Lai Kham, Wat Phra Singh | วิหารลายคำ วัดพระสิงห์วรมหาวิหาร | VR Siam | https://sketchfab.com/3d-models/5200de0c33dd44ccaa211c143e13c054 |
| The elephant chedi, Wat Chiang Man | เจดีย์ช้างค้ำ วัดเชียงมั่น จังหวัดเชียงใหม่ | VR Siam | https://sketchfab.com/3d-models/e89e25a77d4547d4a66a6c0ac2b52325 |

What was changed: far fewer triangles and a smaller picture, the ground around it cut away, and each was given its size, turned to the north and put in its place on the map
(`tools/make-temples.py` in laris-co/chiang-mai-traffic-wasm). If you pass these files on, changed or not, keep the title, the author, the link to the source and the link to
the licence, and say what was changed. The author did not make, check or endorse this project.

## Libraries and font

| What | Licence |
|---|---|
| three.js 0.188.0 | MIT, © 2010-2026 three.js authors |
| three-mesh-bvh 0.10.1 | MIT |
| Kanit SemiBold (font) | SIL Open Font License 1.1, © 2020 The Kanit Project Authors |
| Srisakdi Bold (font) | SIL Open Font License 1.1, © 2018 The Srisakdi Project Authors |
| AssemblyScript 0.28.21 (compiles `src/engine.ts`; not shipped with the page) | Apache 2.0 |

The licence text of both fonts is in `lib/fonts/OFL.txt`. The icons of the game are drawn in its own code (`game/mapicons.js`, `game/panels.js`).

## Stations for water and dust

Places of the kinds `flood` and `dust` in `places.json` are stations of the Climate Change Data Center (CCDC), Chiang Mai University (https://www.cmuccdc.org/).

- FloodBoy: the spots of the public list of CCDC, read on 28 December 2026, moved by up to three metres so that the pole stands on the bank. Two of the five in this area are left out: one stands in a lane where people live, the river of the game does not reach the other.
- DustBoy: stations that are listed in public under the name of a place (a gate, a faculty, a hospital). They stand here at that place on the map of OpenStreetMap or beside the nearest street, about where they are, not exactly. Whether each one is running today was not checked.
- The machines are our own drawings, half as large again as the real ones, without a logo. No measured value is copied or shown.

