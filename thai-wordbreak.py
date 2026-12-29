#!/usr/bin/env python3
"""Insert ZWSP at Thai word boundaries so typst can break lines correctly.

Thai has no spaces between words, so a typesetter with no Thai dictionary
breaks lines wherever it likes -- mid-word. Inserting U+200B at the real word
boundaries gives it legal break points without changing what the text looks
like. Inline code is left alone: a ZWSP inside `foo_bar` would make the code
uncopyable, which is worse than a bad line break.
"""
import re
import sys

from pythainlp.tokenize import word_tokenize

ZWSP = "​"
THAI = r"฀-๿"
# Typst's own Thai segmenter (ICU4X LSTM) still breaks INSIDE a ZWSP token (โปร|แกรม, คำ|นวณ), and a U+2060 word
# joiner does not stop it (tested: 220 breaks inside tokens with WJ between clusters vs 81 without). So every token of
# 2+ grapheme clusters goes into an unbreakable typst box via a pandoc raw inline: lines then break only between
# tokens. Headings and image lines stay unboxed here (layout.py copies heading text into the recap card as plain
# strings; pandoc drops raw inlines from image alt text): book.typ boxes those tokens with a regex show rule instead.
# THAI_BOX=0 turns it off.
import os
BOX = os.environ.get("THAI_BOX", "1") != "0"
ATTACH = {chr(c) for c in [0x0E31, 0x0E33, *range(0x0E34, 0x0E3B), *range(0x0E47, 0x0E4F)]}


def clusters(tok):
    return sum(1 for ch in tok if ch not in ATTACH)


def boxed(joined):
    return ZWSP.join(f"`#box[{t}];`{{=typst}}" if clusters(t) > 1 else t for t in joined.split(ZWSP))


def cuts(seg, engine):
    pos, out = 0, set()
    for t in word_tokenize(seg, engine=engine)[:-1]:
        pos += len(t); out.add(pos)
    return out


def safe_join(seg):
    """Break only where newmm AND longest agree: newmm (pythainlp 5.4.0) splits
    'แล้วหา' as 'แล้|วหา', which typst then breaks mid-word on the page."""
    ok = cuts(seg, "newmm") & cuts(seg, "longest")
    for m in re.finditer("แหมว", seg):          # the kitten's own spelling, in no dictionary
        ok = {c for c in ok if not m.start() < c < m.end()} | {c for c in m.span() if 0 < c < len(seg) and seg[c] not in ATTACH}
    ok = sorted(ok)
    parts, last = [], 0
    for c in ok:
        parts.append(seg[last:c]); last = c
    parts.append(seg[last:])
    return ZWSP.join(parts)


def has_thai(text):
    return bool(re.search(f"[{THAI}]", text))


def insert_zwsp(text, box=False):
    if not has_thai(text):
        return text
    out = []
    # keep inline code spans verbatim
    for part in re.split(r"(`[^`]+`)", text):
        if part.startswith("`") or not has_thai(part):
            out.append(part)
            continue
        for seg in re.split(f"([{THAI}]+)", part):
            if has_thai(seg):
                out.append(boxed(safe_join(seg)) if box else safe_join(seg))
            else:
                out.append(seg)
    return "".join(out)


# inline-captures.py writes each capture caption as a raw typst block; give its Thai the same token boxes, in typst
# markup directly (adjacent boxes may break between them, so no ZWSP: `make check` keeps fences ZWSP-free)
CAPTION = re.compile(r'^(#block\(above: 0\.5em, below: 1\.4em, text\(size: 8\.5pt, fill: rgb\("#[0-9a-f]{6}"\)\)\[)(.*)(\]\)\s*)$')


def box_typst(text):
    return re.sub(f"[{THAI}]+", lambda m: "".join(f"#box[{t}];" for t in safe_join(m.group(0)).split(ZWSP)), text)


def main(paths):
    fence = None
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                stripped = line.lstrip()
                if stripped.startswith("```"):
                    fence = None if fence is not None else stripped[3:].strip()
                    sys.stdout.write(line)
                    continue
                if fence is not None:
                    # never touch fenced code -- ZWSP would break copy-paste; only caption blocks get boxes
                    m = CAPTION.match(line) if BOX and fence == "{=typst}" else None
                    sys.stdout.write(m.group(1) + box_typst(m.group(2)) + m.group(3) if m else line)
                    continue
                box = BOX and not stripped.startswith("#") and "![" not in line
                sys.stdout.write(insert_zwsp(line, box))
        sys.stdout.write("\n\n")


if __name__ == "__main__":
    main(sys.argv[1:])
