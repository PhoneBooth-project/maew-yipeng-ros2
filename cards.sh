#!/usr/bin/env zsh
# Colour cards of all chapters: graphics.d/NN.json -> images/GNNa-slug.png.   zsh cards.sh [NN ...]
# The full test browser hangs on this Mac (28 Dec 2026), the small headless one draws a card in half a second.
B=${0:A:h}; cd $B; mkdir -p build/cards
export CHROME=$(ls -d ~/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-mac-arm64/chrome-headless-shell | tail -1)
one() { timeout 50 uv run --quiet --with pillow python ~/.claude/skills/press-teaser/scripts/graphics.py graphics.d/$1.json images > build/cards/$1.log 2>&1 || echo "chapter $1: $(tail -1 build/cards/$1.log)"; }
all=(${@:-$(ls graphics.d/*.json | sed 's#.*/##; s/\.json//')}); all=(${=all})
for (( i=1; i<=$#all; i+=4 )); do for n in ${all[i,i+3]}; do one $n & done; wait; done
ls images/G*.png | wc -l
