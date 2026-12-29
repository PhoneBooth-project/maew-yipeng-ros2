#!/usr/bin/env zsh
# Runs every command the book shows, for real, in a fresh clone of the public repo on a Linux machine with docker, and keeps what it printed.
#   zsh capture.sh            all chapters        zsh capture.sh 09 12      only these
# captures.d/NN.sh holds lines like:   runsh 0901 slug "command as the reader types it" ["command that runs"]
# RUNNER: a program that reads the command from stdin and runs it in the clone (default: bash in $CLONE)
setopt pipefail
B=${0:A:h}; C=$B/captures; mkdir -p $C; export LC_ALL=en_US.UTF-8
runsh() {
  local nn=$1 slug=$2 disp=$3 cmd=${4:-$3} f=$C/$1-$2.txt t0=$(date +%s.%N)
  print -r -- "$ $disp" > $f
  if [[ -n $RUNNER ]]; then print -r -- "$cmd" | timeout ${TIMEOUT:-100} $RUNNER; else (cd $CLONE && timeout ${TIMEOUT:-100} bash -c "$cmd"); fi 2>&1 | sed -E -e 's#https?://[a-z0-9-]+\.[a-z0-9-]+\.ts\.net#https://<host>.<tailnet>.ts.net#g' -e 's#[a-z0-9-]+\.[a-z0-9-]+\.ts\.net#<host>.<tailnet>.ts.net#g' -e 's#(/home|/Users)/[a-z]+/yipeng-book2#~#g' -e 's#(/home|/Users)/[a-z]+#~#g' -e $'s/\e\\[[0-9;?]*[a-zA-Z]//g' -e 's/[[:space:]]+$//' >> $f; local rc=${pipestatus[1]}
  [[ -s $f && $(tail -c1 $f | od -An -c | tr -d ' ') != '\n' ]] && print >> $f
  printf '(exit %d · %.1f s)\n' $rc $(( $(date +%s.%N) - t0 )) >> $f
  printf '%s %-30s exit %d %4d lines, widest %d\n' $nn $slug $rc $(wc -l < $f) $(python3 -c 'import sys;print(max(len(l.rstrip("\n")) for l in open(sys.argv[1],encoding="utf-8",errors="replace")))' $f)
  if rg -q -e 'follow-' -e '/Users/' -e '/home/' -e '/opt/tmp' -e '192\.168\.' -e '100\.[0-9]+\.[0-9]+\.[0-9]+' -e '\bblack\b' $f; then echo "   !! $f shows something of our own machine: change the command"; fi
}
for n in ${@:-$(cd $B/captures.d && ls *.sh | sed 's/\.sh//')}; do echo "== chapter $n"; source $B/captures.d/$n.sh; done
