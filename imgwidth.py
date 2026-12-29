#!/usr/bin/env python3
"""How wide each picture stands on the page.   python3 imgwidth.py build/body.typ      (in place, from the book dir)

The first picture of the game in a chapter fills the text width. The others are smaller, the taller the smaller, so that a page holds a picture and
the words that belong to it. Cards (G...) are a little narrower than the text. Terminal cards keep one size of letters: width = pixels / 1608."""
import re, sys, pathlib
from PIL import Image

path = pathlib.Path(sys.argv[1]); src = path.read_text(encoding="utf-8")
heads = [m.start() for m in re.finditer(r"(?m)^= ", src)]; seen = set()

def sized(m):
    rel = m.group(1); f = pathlib.Path("." + rel)
    if not f.exists() or f.stat().st_size == 0: return m.group(0)      # a path quoted inside a code block stays as written
    w, h = Image.open(f).size; name = f.name; chapter = sum(1 for p in heads if p < m.start())
    if name.startswith("P00"): pct = 100
    elif name.startswith("G"): pct = 84
    elif name.startswith("P"):
        r = w / h; first = chapter not in seen; seen.add(chapter)
        pct = 100 if first and r > 1.3 else 80 if r > 1.5 else 72 if r > 1.2 else 60 if r > .85 else 44
    else: pct = max(35, min(100, round(w / 1608 * 100)))
    return f'image("{rel}", width: {pct}%'

out, n = re.subn(r'image\("(/images/[^"]+\.(?:png|jpg))"', sized, src)
path.write_text(out, encoding="utf-8"); print(f"imgwidth: {n} images sized in {path}")
