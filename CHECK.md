# For the one who checks two chapters, and mends them on the spot

Read `BRIEF.md` and `FACTS.md`, then your two chapters. A script has already checked numbers against captures, picture names and code blocks. Your work is what a script cannot do.

**1. Is every sentence true?** For each sentence that says what the code does, what happened, why, or how much: find the proof, in this order: the capture beside it (`captures/NNxx-*.txt`), `FACTS.md`, the source in the clone (`/opt/tmp/sai-nat/book2/clone/`, read only), its README, the plan `outline.d/NN.md`, and for stories of the making `NOTES.md`.
- Proof says something else: write what the proof says.
- No proof: cut the sentence, or say it so that it claims no more than is known.
- Reasons made up, "always", "never", "every", "exactly", "all" without proof, and one measurement told as a law are the usual faults.
- Watch for what the capture really shows after the last run: the captures were run again on the newest version, a number in the text may be older. The capture wins.

**2. Do pictures and words fit?** Open the pictures of the game in your chapters (`images/P….jpg`, at most ten in all) and compare them with caption and text. A caption says what is to be seen, in plain Thai, not a file name.

**3. Does it read like a friendly granny who knows her trade?** Mend: sentences translated from English, the same phrase three times, a technical word used before it is explained, a step that a beginner cannot follow, a joke too many. ยาย/ฉัน, ค่ะ/จ้ะ, never ผม/ครับ. แหมว, never แมว, for the kitten. เอไอ in Thai text. No full stop after Thai. No words of a real person, no shop names, no address, no path of our machine.

**4. True for the whole book:** the small scripts of the captures (`/out/book/…`) are printed in "ภาคผนวก ก", the main files of the code in "ภาคผนวก ข". Robots: 156 rides, 267 km, no contact, no red light run. Proof: 3 of 3 runs with 12 checks each. Places: 39. Houses: 8,072. The code: https://github.com/PhoneBooth-project/maew-yipeng-ros2 , the game: https://maew-yipeng.pages.dev/ .

Keep the shape, the pictures, the commands and about the length. Change only your two files, with the Edit tool. No make, typst, git, browser. At most about 60 tool calls. Work in a folder of your own from `mktemp -d` if you need one.

Report, at most 8 lines: how many places changed, each severe one (something false that would have been printed) in one short line, and what you could not settle.
