#!/bin/bash
# nav/battery.sh <map folder> <runs at the same time> <seconds each> <name|rides|launch arguments> ...   many rides, a few at a time; one line each at the end
cd "$(dirname "$0")/.." || exit 1; map=$1; at=$2; secs=$3; shift 3
printf '%s\n' "$@" | xargs -P "$at" -I{} bash -c 'IFS="|" read -r n r a <<< "{}"; nav/ride.sh "$n" '"$secs"' '"$map"' "$r" $a > /dev/null 2>&1'
for x in "$@"; do n=${x%%|*}; python3 - "$n" <<P
import json,sys
n=sys.argv[1]
try: r=json.load(open(f'out/nav/{n}/nav-rides.json')); j=json.load(open(f'out/nav/{n}/nav-judge.json'))
except Exception as e: print(n,'nothing:',e); raise SystemExit
print(n,'| '.join(f"{q['ride']}: {'arrived' if q['arrived'] else 'NOT there'} {q['metres']:.0f} m {q['seconds']:.0f} s, off {q['off']:.1f} m {q['turned']:.0f} deg, contacts {q['contacts']}, room {q['least_room']:.2f}, recoveries {q.get('recoveries')}" for q in r),'| lost by rms %.2f most %.2f m'%(j['believed']['rms'],j['believed']['most']))
P
done
