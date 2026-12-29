# For the writer of one chapter

1. Read `BRIEF.md` and `FACTS.md` fully, then your plan `outline.d/NN.md`. Then run `python3 verify.py --bundle NN-slug.md`: it prints every capture of your chapter. That is your material. Look into the source files the plan names (clone: `/opt/tmp/sai-nat/book2/clone/`, read only) where you must explain code; explain only what is really there.
2. What a picture shows stands in `PICTURES.md` or in the plan. Open a picture (`images/PNN-….jpg`) with Read only if that leaves you unsure, at most four.
3. Write the file `NN-slug.md` in this folder, about 1,900 real Thai words (1,700 to 2,400), in the shape of `BRIEF.md`. Use the pictures of the first line of your plan, each once, each where it is talked about; you may move one, and leave out at most two.
4. A bash block holds exactly the command after `$` in the capture that follows it, lines longer than 76 characters broken with ` \` at a space. The capture picture stands directly under it. Do not copy long output into the text: the capture shows it. Name the two or three lines that matter.
5. Code pieces: copied with sed from the clone, language tag python, bash, js or xml, at most 24 lines, none longer than 92 characters (cut with ` …`).
6. Then `python3 verify.py` and mend what it says about YOUR file (pictures named P… or S… "not under a code block" are fine), and `uvx --from pythainlp python3 ~/.claude/skills/press-run/thai-wordcount.py NN-slug.md`.
7. Read your text once aloud in your head: would a friendly granny say it like that to somebody at the keyboard? Cut what repeats. No full stop after Thai.

Not allowed: make, typst, git, a browser, other files. At most about 50 tool calls.
Report one line only: `NN-slug.md — <real Thai words> words, <pictures> pictures, left out: …, doubtful: …`
