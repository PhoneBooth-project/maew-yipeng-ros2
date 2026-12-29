#!/usr/bin/env python3
"""The two code appendices, word for word: 90-scripts.md (the small scripts of the book) and 91-code.md (the main files).
    python3 code-appendix.py [clone]        Lines longer than FOLD go on in the next line after "    | "."""
import pathlib, re, subprocess, sys

B = pathlib.Path(__file__).resolve().parent; CLONE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "clone"); FOLD = 100
FILES = [
    ('docker/Dockerfile.nav', 'กล่องที่มี SLAM กับ Nav2 (บทที่ 1)'),
    ('nav/live.sh', 'เปิดเมืองพร้อมจอดู (บทที่ 1, 2)'),
    ('ws/src/yipeng_tuktuk/yipeng_tuktuk/wheels.py', 'ล้อที่โกหกทีละนิด (บทที่ 3, 8)'),
    ('ws/src/yipeng_nav/yipeng_nav/judge.py', 'กรรมการ (บทที่ 4)'),
    ('ws/src/yipeng_nav/launch/slam.launch.py', 'เปิดงานวาดแผนที่ (บทที่ 5)'),
    ('ws/src/yipeng_nav/config/slam.yaml', 'ค่าตั้งของ slam_toolbox สำหรับถนน (บทที่ 6)'),
    ('nav/slam.sh', 'ขับวาดแผนที่หนึ่งรอบ (บทที่ 5, 7)'),
    ('nav/calibrate.py', 'ตลับเมตร (บทที่ 8)'),
    ('ws/src/yipeng_nav/launch/nav.launch.py', 'เปิดครอบครัว Nav2 (บทที่ 9, 10)'),
    ('ws/src/yipeng_nav/config/nav.yaml', 'ค่าตั้งทั้งหมดของ Nav2 (บทที่ 9 ถึง 14)'),
    ('ws/src/yipeng_nav/trees/tuktuk.xml', 'ต้นไม้ของการขับอิสระ (บทที่ 11)'),
    ('ws/src/yipeng_nav/trees/old_plan.xml', 'ต้นไม้ที่ยึดแผนเก่า เก็บไว้เป็นบทเรียน (บทที่ 11)'),
    ('ws/src/yipeng_nav/trees/lanes.xml', 'ต้นไม้ของการขับตามเลน (บทที่ 14, 16)'),
    ('nav/keepout.py', 'เขตห้ามเข้าบนน้ำ (บทที่ 12)'),
    ('nav/water.py', 'ถาม costmap เรื่องน้ำ (บทที่ 12)'),
    ('nav/look.py', 'เก็บภาพที่ Nav2 เห็นตอนนี้ (บทที่ 12)'),
    ('nav/lanes.py', 'เลนเป็นกราฟ (บทที่ 14)'),
    ('nav/manners.py', 'วัดมารยาทขับรถ (บทที่ 14)'),
    ('nav/bend.py', 'ดัดเมืองให้ตรงกับแผนที่ (บทที่ 15)'),
    ('nav/survey.sh', 'ขับสำรวจหนึ่งรอบ (บทที่ 15)'),
    ('nav/tidy.py', 'เก็บจุดเทา (บทที่ 16)'),
    ('ws/src/yipeng_nav/yipeng_nav/ride.py', 'ขอเที่ยวขับจาก Nav2 (บทที่ 1, 17)'),
    ('nav/ride.sh', 'ขับหนึ่งรอบไม่เปิดจอ (บทที่ 17)'),
    ('nav/battery.sh', 'สนามสอบ (บทที่ 17)'),
    ('nav/table.py', 'ตารางผลทุกเที่ยว (บทที่ 17)'),
    ('ws/src/yipeng_nav/test/test_judge.py', 'เทสต์ (บทที่ 4, 14, 15)'),
    ('ws/src/yipeng_tuktuk/test/test_wheels.py', 'เทสต์ของล้อ (บทที่ 3)'),
]
LANG = {".sh": "bash", ".py": "python", ".xml": "xml", ".yaml": "yaml", ".txt": ""}
def folded(text):
    out = []
    for l in text.rstrip("\n").split("\n"):
        out.append(l[:FOLD]); l = l[FOLD:]
        while l: out.append("    | " + l[:FOLD - 6]); l = l[FOLD - 6:]
    return "\n".join(out)
def block(path, name, what):
    text = path.read_text(encoding="utf-8"); n = text.rstrip("\n").count("\n") + 1; f = "````" if "```" in text else "```"
    return n, [f"## `{name}`", "", f"{what} · {n:,} บรรทัด" if what else f"{n} บรรทัด", "", f + LANG.get(path.suffix, ""), folded(text), f, ""]
FOLDNOTE = f"บรรทัดที่ยาวเกิน {FOLD} ตัวอักษรพับลงมาบรรทัดใหม่ ขึ้นต้นด้วย `|` ถ้าพิมพ์ตามให้ต่อกลับเป็นบรรทัดเดียว"
out = ["# ภาคผนวก ก: สคริปต์เล็กของเล่มนี้", "", "สคริปต์พวกนี้ไม่ได้อยู่ใน repo ยายเขียนไว้ถามโค้ดให้ตอบเป็นตัวเลข เก็บไว้ในโฟลเดอร์ `~/maew-yipeng-ros2/out/book` (สร้างเองได้ `mkdir -p out/book`) "
       "แล้วรันจาก `~/maew-yipeng-ros2` เช่น `docker/ros.sh python3 /out/book/<ชื่อไฟล์>` ชื่อไฟล์ขึ้นต้นด้วยเลขบท", "", FOLDNOTE, ""]
small = total = 0; used = "\n".join(p.read_text(encoding="utf-8") for p in sorted(B.glob("captures/*.txt")))
for p in sorted((B / "snippets").iterdir()):
    if p.name not in used: print("not used in any capture, printed all the same:", p.name)
    n, l = block(p, p.name, f"บทที่ {int(p.name[:2]) if p.name[:2].isdigit() else 18}"); small += n; out += l
(B / "90-scripts.md").write_text("\n".join(out), encoding="utf-8")
commit = subprocess.run(["git", "-C", str(CLONE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
out = ["# ภาคผนวก ข: โค้ดเต็มของไฟล์หลัก", "", f"พิมพ์ตามไฟล์จริงทุกบรรทัดจาก repo `PhoneBooth-project/maew-yipeng-ros2` ที่ commit `{commit}` (29 ธันวาคม 2026) โค้ดเป็นใบอนุญาต MIT เอาไปใช้ได้ บรรทัดในไฟล์จริงยาวกว่านี้ "
       "ไฟล์อื่นอยู่ใน repo เดียวกัน", "", FOLDNOTE, ""]
for rel, what in FILES:
    n, l = block(CLONE / rel, rel, what); total += n; out += l
(B / "91-code.md").write_text("\n".join(out), encoding="utf-8")
print(f"90-scripts.md {small} lines · 91-code.md: {len(FILES)} files, {total:,} lines, commit {commit}")
