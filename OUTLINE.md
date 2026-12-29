---
title: "ตุ๊กตุ๊ก + ROS 2 เล่ม 2"
subtitle: "วาดแผนที่เอง หาทางเอง ด้วย SLAM และ Nav2"
language: ไทย · คำสั่งและโค้ดเป็นอังกฤษ
target: 200-260 หน้า · 18 บท · ราว 35,000 คำ (thai-wordcount.py)
reader: คนที่พิมพ์คำสั่งเป็น อ่าน Python ได้บ้าง ไม่ต้องอ่านเล่ม 1 มาก่อน (แต่ละคำอธิบายใหม่สั้น ๆ)
came_for: อยากให้หุ่นยนต์รู้เองว่าอยู่ไหน และขับไปเอง โดยไม่มีใครป้อนคำตอบ
first_win: บทที่ 1 เปิดเมือง แล้ว Nav2 พาลอดประตูท่าแพบนแผนที่ที่รถวาดเอง
engine: ในเล่ม 1 ตุ๊กตุ๊กรู้ตำแหน่งจริงเสมอ เล่มนี้ยายเอาคำตอบคืน แต่ละบทให้มันหาเองได้ทีละเรื่อง และมีกรรมการวัดทุกครั้งว่าพลาดกี่เมตร
order: ลำดับของคนอ่าน ลำดับที่ทำจริงอยู่บทสุดท้าย
---
## ภาค 1 · ใช้ได้เลย
### บทที่ 1: ลอดประตูท่าแพ บนแผนที่ที่รถวาดเอง
file: `01-first-ride.md` · about: build the image, `make nav`, one ride with Nav2 through the gate, the numbers of the ride, stop
### บทที่ 2: สามเส้นบนจอ: ของจริง ที่เชื่อ และที่ล้อบอก
file: `02-three-lines.md` · about: the viewer, green truth, orange believed, red wheels, the plot of the error, the costmap picture, click a goal
## ภาค 2 · ไม่รู้ว่าอยู่ไหน
### บทที่ 3: ล้อที่โกหกทีละนิด
file: `03-crooked-wheels.md` · about: odometry, tyre 1 %, fork 0.1 degree, chance, 81 m off after 449 m; wheels.py; frames map odom base_link; who may say map -> odom
### บทที่ 4: กรรมการที่รู้คำตอบแต่ไม่บอกใคร
file: `04-the-judge.md` · about: judge.py, stamps and waiting half a second, rms median p95, why arrived is not the same as there
### บทที่ 5: วาดแผนที่ไป หาตัวเองไป
file: `05-first-map.md` · about: SLAM idea, scan matching, pose graph, slam_toolbox, map saver, first map 449 m: 81 m against 5 m; the moat side has no line
### บทที่ 6: ค่าตั้งจากห้องนั่งเล่น กับถนนจริง
file: `06-settings.md` · about: default settings against ours, resolution 0.05 against 0.2 (169 MB against 12 MB), speed and minimum_time_interval, loop search distance, how to change one thing and measure
### บทที่ 7: รถเก้าสิบคันกับถนนที่กลายเป็นสองเส้น
file: `07-wrong-loop.md` · about: loop closure, traffic, one street drawn twice, strict and without loops; runs differ, one run proves little
### บทที่ 8: ตลับเมตรหนึ่งอันดีกว่าปรับค่าทั้งคืน
file: `08-tape-measure.md` · about: calibrate.py, 100 m, +0.99 % and 0.105 degree, wheels 90 -> 9 m at 500 m, goal 5.8 -> 1.6 m off
## ภาค 3 · รู้แล้วว่าอยู่ไหน จะไปยังไง
### บทที่ 9: หาตัวเองบนแผนที่เก่า
file: `09-amcl.md` · about: AMCL, particles, likelihood field, rear axle as base, 6 cm at the gate and metres along the moat: a straight wall says nothing about how far along it one is
### บทที่ 10: ครอบครัว Nav2 และรถที่เลี้ยวอยู่กับที่ไม่ได้
file: `10-nav2-family.md` · about: servers, lifecycle, footprint, costmaps, Hybrid-A*, pure pursuit, settings that fit three wheels, lookup_table_size
### บทที่ 11: ต้นไม้ที่ยึดแผนเก่า
file: `11-old-plan.md` · about: behaviour tree, "Resulting plan has 0 poses in it", old_plan.xml against tuktuk.xml, no spin
### บทที่ 12: น้ำที่เลเซอร์มองไม่เห็น
file: `12-water.md` · about: free space on the moat, keepout mask, before or after the inflation, 13 cm from the water, what happens without a mask
### บทที่ 13: ตาหลัง
file: `13-eye-at-the-back.md` · about: 270 degrees, BackUp into the wall, LiDAR as second source, marking and clearing
## ภาค 4 · ขับให้เหมือนคนแถวนี้
### บทที่ 14: ไม่ชน ไม่ได้แปลว่าขับถูก
file: `14-lanes.md` · about: manners.py, 322 of 454 m beside the lanes, lanes.py, Route Server, GeoJSON, the tree that failed when it was near enough
### บทที่ 15: แผนที่เบี้ยว จะบอกทางตรงได้ยังไง
file: `15-bend.md` · about: Three Kings 7.5 m off on its own map, survey ride with GPS, bend.py, lanes water and kerbs moved, 153 -> 341 m in the lane
### บทที่ 16: ผีรถ
file: `16-ghosts.md` · about: a passing car painted into the map as a wall, the goal in lethal cost, map of the empty street, the long ride
## ภาค 5 · พิสูจน์ และเมื่อมันพัง
### บทที่ 17: สนามสอบ
file: `17-proof.md` · about: battery.sh, seeds, table of all rides good and bad, what is proven and what not
### บทที่ 18: สิบสองอาการ และเรามาถึงตรงนี้ได้ยังไง
file: `18-symptoms.md` · about: table symptom, cause, cure with the exact message; the order of the night; what is still open
