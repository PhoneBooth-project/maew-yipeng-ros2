# BRIEF, for everybody who works on this book

**The book:** volume 2. In volume 1 a tuk-tuk drove itself through the real old town of Chiang Mai in ROS 2, but it always KNEW its true place. Here that knowledge is taken away. It gets wheels that are a little wrong, draws its own map with slam_toolbox, finds itself on it with AMCL, and finds its way with Nav2, while a judge who knows the truth measures how wrong it is. A reader understands every part and can do the same with a robot of their own. Thai text, English commands and code. Read `OUTLINE.md` (your chapters), `FACTS.md` and this file first, fully.

The reader need not have read volume 1: explain each ROS word (node, topic, action, launch, frame) again in one short sentence where it comes first in the book, and say once "เล่าไว้ละเอียดในเล่ม 1" at most.

Book folder: the folder of this file. Code: the public repo `PhoneBooth-project/maew-yipeng-ros2`; the clone to READ lies in `/opt/tmp/sai-nat/book2/clone`. In the book it is always `~/maew-yipeng-ros2`, and commands start there. New in volume 2: `nav/`, `ws/src/yipeng_nav/`, `ws/src/yipeng_tuktuk/yipeng_tuktuk/wheels.py`, `docker/Dockerfile.nav`. The lines of the code are long on purpose; in the book show short pieces.

**Reader:** can type commands and read a little Python. Knows no SLAM, no Nav2. Every new word is explained in one short sentence where it comes first.

## Voice
- ยายสาย, a woman and an AI character: ยาย or ฉัน, ค่ะ จ้ะ นะคะ. Never ผม, ครับ, กระผม. One small joke per chapter at most. She says plainly what is weak.
- Short, plain, spoken Thai. Condition first, then what follows (พอ … ก็ …). No translated English ("ทำการ", "ในส่วนของ", "มีความ…"), no English sentences, no emoji, no "!!!". Technical words that Thai programmers say in English stay English (ไฟล์, โค้ด, commit, browser).
- Write แหมว for the kitten, never แมว. In Thai text เอไอ, not AI. Write คลิปสั้น, not รีล.
- No full stop after Thai. Periods only in code, numbers and file names. Flags in headings go in backticks.

## True, or not in the book
- Every command was run and its output is kept in `captures/`. Every number stands in `FACTS.md` or in a capture of the chapter. Nothing from memory, nothing rounded without saying ราว.
- Code in the book is copied from the file, never retyped: `sed -n 'A,Bp' file`. If a line is longer than 92 characters, cut it with ` …` or show a shorter part; never change it.
- What is simulated is called simulated: every sensor, the GPS, all values of the stations. What is missing is said plainly: no SLAM (the position is given), Nav2, RViz and Foxglove not tried, no people on foot, no lane changes of the traffic, a flat town, no real-time guarantee.
- It is an evening's work (28 December 2026, about 21:50 to 23:50). Never make it sound like a product.
- A reason ("because …") stands in a comment of the code, in the notes of the plan, in FACTS or in a capture. If you only guess the reason, leave it out.

- Failures are the best part of this book: tell them straight, with the numbers, and never prettier than they were. A ride that failed is called failed.
- "Arrived" said by Nav2 and "there" measured by the judge are two things. Always say which one you mean.
- One run proves little. Where there was one run, write "รอบนี้" or "รอบเดียว", never a law.

## Not in this book
- No words of a person, no "somebody asked", no names of people who worked on it. The book asks its own questions.
- No site, page or person we learned from. Licence credits stay complete (README and `ws/src/yipeng_city/data/NOTICE.md`): OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings; ROS 2, Nav2, slam_toolbox, Lichtblick, foxglove_bridge.
- No house, address or photo of anybody. No names of shops. No real people.
- No names of our machines, servers, private addresses, paths, costs or accounts. `/Users/`, `/home/`, `/opt/tmp` and private hosts (the capture script writes `<host>.<tailnet>.ts.net`) never appear.
- The kitten, the grannies and the pictures are not MIT: say "please ask" (ขอก่อนนะคะ) where a reader could copy them.

## Shape of a chapter (file `NN-slug.md`, about 1,900 real Thai words, count with `uvx --from pythainlp python3 ~/.claude/skills/press-run/thai-wordcount.py NN-slug.md`)
1. `# บทที่ N: <title>`, then two or three sentences: what can be seen at the end of this chapter that was not there before, and the first big picture (`images/PNN-….jpg`).
2. Four to six sections `## …`. Each explains ONE thing: what the problem is, the idea in plain words, the piece of code (at most 24 lines) with every part explained, the real output, what it means.
3. At least one section with steps to do oneself: `### ขั้นที่ 1 — …`, restarting at 1 in each `##`. Each step: what to type and why, the command in a ```bash block, the capture under it, one to three sentences reading the output. One bold span per step.
4. One section on what went wrong and what was behind it, with before and after where there is a picture.
5. The last section `## ลองต่อเอง`: two or three small things a reader changes and tries, as concrete files and values, or what he needs for another town. Then one sentence that leads to the next chapter. No recap list (the layout adds one).

**Pictures, one for about every 150 words**, each right where it is talked about, each used once:
- capture: `![ภาพบอกอะไร สั้น ๆ](images/0901-slug.png)` (the build turns it into a text panel; the file is `captures/0901-slug.txt`)
- picture of the simulator: `![…](images/P09-slug.jpg)` · colour card: `![…](images/G09a-slug.png)`
- only names that stand in the chapter's list in `OUTLINE.md`. Never invent a name.
- Paragraphs at most about 450 characters. Never more than about 220 Thai words, or one long code block, between two pictures.
