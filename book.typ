// ─── BOOK VARIABLES ───
#let book-cover-art = "/images/cover-art.jpg"        // drawn by an AI, see the footer of the cover
#let book-offer   = [@PAGES@ หน้า + โค้ดเต็ม @LINES@ บรรทัด · เปิดด้วยคำสั่งเดียว]
#let book-numbers = [ROS 2 Lyrical · Nav2 1.5.4 · slam_toolbox 2.10.0 · สอบ 18 เที่ยว 10.6 กม. ท่ามกลางรถ 90 คัน ถึงครบ ไม่แตะใคร]
#let book-tagline = [ทุกคำสั่งในกรอบรันจริงกับโค้ดที่ใครก็โหลดได้ · ยกเว้นภาพปกที่ AI วาด · ธันวาคม 2026]
#let book-author  = [ยายสายสมร (ตัวละครเอไอ) กับ Nat]
#let book-credit  = [Sai Samorn Oracle · โค้ด MIT · แผนที่ © OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings (ODbL)]

// ─── DOCS LOOK (Nat 2026-12-04: "เว็บเขาสวย ทำไมเอกสารเราไม่สวยเลย?") ───────────────────────────
// Body style taken from the design tokens of superlogical.com/rex/docs (0.BZB7hKSv.css):
// paper #f5f5f4 · ink #181d16 · soft = ink at 62% · muted #737b6f · rule = ink at 12% · accent #ff8b5d
// type scale body 15px/1.5 · heading 18px/1.3 · title 28px/1.15 → a SMALL ratio, weight medium, never heavy bold.
// One sans family for everything (Sukhumvit Set: Thai + Latin), mono only for code.
// Code = real text in a dark panel with the site's dark code colours, not PNG pictures.
// Inserted by book-docs-look/apply.py between "// Page setup" and "// ─── COVER".
#let dl-paper = rgb("#f5f5f4")
#let dl-ink = rgb("#181d16")
#let dl-soft = rgb("#5c605a")      // ink 62% on paper
#let dl-muted = rgb("#5e645b")
#let dl-rule = rgb("#181d161f")
#let dl-wash = rgb("#181d160d")
#let dl-accent = rgb("#ff8b5d")
#let dl-accent-ink = rgb("#aa4003")
#let dl-panel = rgb("#ebeae6")
#let dl-panel-ink = rgb("#181d16")
#let dl-panel-muted = rgb("#4f544c")
#let dl-c-cmd = rgb("#aa4003")      // first word of a command
#let dl-c-flag = rgb("#3d4fd6")     // --flags  (code-property, dark)
#let dl-c-str = rgb("#8a3fcf")      // "strings" (code-string, dark)
#let dl-c-com = rgb("#5e645b")      // comments  (code-comment, dark)
#let dl-sans = ("Sukhumvit Set",)
#let dl-mono = ("Menlo",)

#set page(paper: "a4", fill: dl-paper,
  margin: (top: 2.4cm, bottom: 2.4cm, left: 2.8cm, right: 2.8cm),
  numbering: "1",
  footer: context align(center, text(size: 8.5pt, fill: dl-muted, counter(page).display())))
#set text(font: dl-sans, size: 11pt, lang: "th", fill: dl-soft)
#set heading(numbering: none)
#set par(leading: 0.95em, spacing: 1.45em, justify: false, first-line-indent: 0em)
#set block(spacing: 1.45em)

// H1: chapter title, regular-medium weight, no colour block; a thin accent rule above
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  v(1.2em)
  block(width: 100%, below: 1.6em, {
    box(width: 14mm, height: 1.2mm, fill: dl-accent, radius: 0.6mm)
    v(0.9em)
    text(size: 24pt, weight: "medium", fill: dl-ink, tracking: -0.2pt, it.body)
  })
}
// H2 / H3: medium weight, small step up, ink colour (the hierarchy is colour + weight, not size)
#show heading.where(level: 2): it => block(above: 2.6em, below: 1.3em, sticky: true,
  text(size: 14pt, weight: "medium", fill: dl-ink, it.body))
#show heading.where(level: 3): it => block(above: 2.2em, below: 1.1em, sticky: true,
  text(size: 11.5pt, weight: "medium", fill: dl-ink, it.body))

// Thai words whole (2026-12-13, ASR ไทย + ANE book: 108 breaks inside words -> 0). Typst's own Thai segmenter
// breaks INSIDE a word (โปร|แกรม, คำ|นวณ) even where thai-wordbreak.py keeps it whole; a U+2060 word joiner makes
// it worse. Prose comes boxed from thai-wordbreak.py (templates/, `#box[word]` per token); these rules box each Thai
// run (between ZWSP, space or Latin) in the text that skips that script: headings (PDF bookmarks keep the plain
// text), the contents, figure captions, the chapter-end recap card (layout.py, the only block filled dl-wash).
// Never a global `show th-word: box`: it would also box Thai inside raw code. ORDER: these must come AFTER the
// heading.where(level: N) rules: those return `it.body`, so a heading rule placed before them never runs (a test
// rebuild with them above the H1 rule left "โปร|แกรม" split in a heading).
#let th-word = regex("[\u{0E01}-\u{0E5B}]+")
#show heading: it => { show th-word: box; it }
#show outline.entry: it => { show th-word: box; it }
#show block.where(fill: dl-wash): it => { show th-word: box; it }

// Bold = the claim that opens a paragraph: ink colour, medium weight (site pattern "**Nothing is lost.** rest in grey")
#show strong: it => text(weight: "medium", fill: dl-ink, it.body)
#show emph: it => text(fill: dl-ink, it.body)
#show link: it => underline(stroke: 0.6pt + dl-ink.transparentize(50%), offset: 2.5pt, text(fill: dl-ink, it))

// Inline code chip: wash background, accent-ink text
#show raw.where(block: false): it => box(fill: dl-wash, inset: (x: 3pt, y: 1.6pt), outset: (y: 0.5pt), radius: 3pt,
  text(font: dl-mono, size: 9pt, fill: dl-ink, it))

// Tint one command line: first word accent, -flags blue, "strings" purple, # comment grey
#let dl-tint(t) = {
  let parts = t.split(" ")
  let out = ()
  let first = true
  let incom = false
  for w in parts {
    let c = if incom or w.starts-with("#") { incom = true; dl-c-com }
      else if first { dl-c-cmd }
      else if w.starts-with("-") { dl-c-flag }
      else if w.starts-with("\"") or w.starts-with("'") or w.ends-with("\"") or w.ends-with("'") { dl-c-str }
      else { dl-panel-ink }
    if w != "" { first = false }
    out.push(text(fill: c, w))
  }
  out.join(" ")
}
// Block code: light panel (Pigment 2026-12-10: dark panels made page-flip flicker), real text. ```term blocks = a capture: "$ cmd" lines tinted, output soft,
// "(exit N · T s)" shown as a small pill. Any other language: plain panel ink.
// Fit (Nat 2026-12-08: "fit ในบรรทัดเดียว ในรูปแบบของตาราง"): the panel's font shrinks from 8.4pt until its
// longest line fits one row (Menlo advance 0.6021 em), never below 5.6pt. An output line still too long at 5.6pt wraps:
// book-docs-look/fit-check.py finds those and trims them (full line in the appendix).
#show raw.where(block: true): it => layout(size => {
  let n = calc.max(1, ..it.lines.map(l => l.text.clusters().len()))
  let fs = calc.max(5.6pt, calc.min(8.4pt, (size.width - 27pt) / (n * 0.6021)))
  set text(font: dl-mono, size: fs)
  set par(leading: if it.lines.len() > 60 { 0.42em } else { 0.6em }, spacing: 0.6em)   // the long files of the appendix stand closer
  block(width: 100%, fill: dl-panel, radius: 7pt, inset: (x: 13pt, y: 11pt),
    stroke: 0.5pt + rgb("#181d1624"),
    // A short answer stays in one piece, a command stays with its answer and the answer with its caption.
    breakable: it.lines.len() > 13, sticky: it.lang == "term" or it.lang == "bash" or it.lang == "zsh", {
    if it.lang == "term" {
      for l in it.lines {
        let t = l.text
        if t.starts-with("$ ") {
          text(fill: dl-panel-muted, "$ "); dl-tint(t.slice(2)); linebreak()
        } else if t.match(regex("^\(exit -?\d+")) != none {
          v(0.3em)
          let ok = t.starts-with("(exit 0")
          box(fill: if ok { rgb("#3dbb5233") } else { rgb("#ff6e8133") }, inset: (x: 5pt, y: 2pt), radius: 3pt,
            text(size: 7.6pt, fill: if ok { rgb("#17602d") } else { rgb("#9e1f29") }, t.trim("(").trim(")")))
        } else {
          text(fill: dl-panel-muted, t); linebreak()
        }
      }
    } else {
      text(fill: dl-panel-ink, it)
    }
  })
})

// Quote / note: no blue box; a thin accent rule and ink text
#show quote.where(block: true): it => block(stroke: (left: 2pt + dl-accent), inset: (left: 12pt, y: 4pt),
  text(fill: dl-ink, it.body))

// Tables: hairlines only, header in muted small text
#set table(stroke: (x, y) => (bottom: 0.5pt + dl-rule, top: if y == 0 { 0.5pt + dl-rule } else { none }),
  fill: none, inset: (x: 6pt, y: 6pt))
#show table.cell: it => {
  set text(size: 9.5pt)
  set align(left)
  if it.y == 0 { text(fill: dl-muted, weight: "medium", it) } else { it }
}

// Images: full width, soft radius look comes from the cards themselves; captions xs muted
#set image(width: 100%)
#show figure: set block(breakable: false, above: 1.6em, below: 1.6em)
#show figure.caption: it => { show th-word: box; text(size: 8.5pt, fill: dl-muted, it) }

// Outline: airy, ink entries
#show outline.entry: set block(spacing: 1.0em)
#show outline.entry.where(level: 1): it => text(fill: dl-ink, it)

// ─── COVER ─────────────────────────────────────────────────────────
// DEFAULT LAYOUT "C" (Nat chose it over A/B, kvmbox-oracle 2026-10-03; reused 2026-10-05):
//   kicker "เขียนโดย AI เพื่อ AI" (18pt) → the story's command (16pt) → Codex art fading into the
//   dark → title (56pt) + promise line (36pt, the ONLY accent) → rule → subtitle → tagline → author.
// Art = images/cover-art.jpg from scripts/make-cover-art.sh. It is AI-generated, NOT a photograph:
// the tagline must say so ("ยกเว้นภาพปกที่ AI วาด"). Path starts with "/" because typst runs --root .
// from build/. Terminal palette of the book's own images (#0d1117 / #79c0ff / #e6edf3).
// book-prompt is a STRING passed to text(): no markup parsing, so -- stays --, and no
// inline-code box (raw() would pick up the body's light #f0f0f0 code style on the dark cover).
#[
  #let band = rgb("141019")
  #let sky = rgb("CEB6B0")
  #let fg = rgb("ffffff")
  #let hot = rgb("dc2626")
  #let amber = rgb("f6c84c")
  #let dim = rgb("c9c2cc")
  #set page(paper: "a4", margin: 0pt, fill: band, numbering: none)
  #set text(font: "Sukhumvit Set", lang: "th", fill: fg)
  #set par(leading: 0.6em, spacing: 0pt)
  #place(top + left, box(width: 210mm, height: 216mm, clip: true, place(top + left, dy: -41mm, image(book-cover-art, width: 210mm, height: 315mm))))
  #place(top + left, rect(width: 210mm, height: 30mm, stroke: none, fill: gradient.linear((sky.transparentize(15%), 0%), (sky.transparentize(35%), 60%), (sky.transparentize(100%), 100%), angle: 90deg)))
  #place(top + left, dy: 200mm, rect(width: 210mm, height: 16.2mm, stroke: none, fill: gradient.linear((band.transparentize(100%), 0%), (band, 100%), angle: 90deg)))
  #place(top + left, dy: 216mm, rect(width: 210mm, height: 81mm, stroke: none, fill: band))
  #place(top + center, dy: 7mm, text(size: 50pt, weight: "bold", tracking: -0.6pt)[#text(fill: rgb("c2410c"))[ตุ๊กตุ๊ก] #text(fill: rgb("3b3340"), size: 38pt)[+] #text(fill: rgb("241d29"))[ROS 2] #box(fill: rgb("241d29"), radius: 5pt, inset: (x: 9pt, y: 7pt), baseline: 3pt, text(size: 26pt, fill: white)[เล่ม 2])])
  #place(top + center, dy: 218mm, text(size: 32pt, weight: "bold")[ให้รถ #box(fill: hot, radius: 5pt, inset: (x: 9pt, y: 5pt), baseline: 0pt, text(fill: white)[วาดแผนที่เอง]) แล้วหาทางเอง])
  #place(top + center, dy: 238mm, stack(spacing: 3mm, text(size: 21pt, weight: "bold")[SLAM · หาตัวเองให้เจอ · Nav2 · ขับตามเลน], align(center, line(length: 160mm, stroke: 2.2pt + hot))))
  #place(top + center, dy: 253.5mm, text(size: 16pt, weight: "bold", fill: amber, book-offer))
  #place(top + center, dy: 262.5mm, text(size: 10.5pt, fill: dim, book-numbers))
  #place(top + left, dx: 14mm, dy: 270.5mm, block(width: 182mm, align(center, { show regex("[\u{0E01}-\u{0E5B}]+"): box
    text(size: 9.5pt, fill: dim, book-tagline) })))
  #place(top + left, dx: 14mm, dy: 278mm, text(size: 11pt, weight: "bold", fill: dim, book-author))
  #place(top + right, dx: -14mm, dy: 278mm, text(size: 11pt, fill: dim)[ภาพปกที่ AI วาด · AI-generated])
  #place(top + left, dx: 14mm, dy: 285.5mm, text(size: 7.5pt, fill: dim.transparentize(20%), book-credit))
]

#counter(page).update(1)

// Contents spacing (2026-11-30): the gap BETWEEN entries must be clearly bigger than the leading INSIDE a wrapped entry.
// Default / 0.62em was ~ the body leading (0.65em), so a two-line title and the next entry read as one block.
// Keep the whole contents on ONE page: 1.25em pushed the last entry onto its own page (433 -> 434 pages, every page number +1).
#[
  #show outline.entry: set block(spacing: 1.0em)
  #show outline.entry: set par(leading: 0.5em)
  #outline(title: "สารบัญ", depth: 1)
]
