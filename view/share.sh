#!/bin/bash
# view/share.sh [layout]   gives the viewer and its data a tailnet link (https, MagicDNS name, never Funnel) and prints it; layout: a file of view/, default yipeng
# view/share.sh game       the same for our copy of the web game (web/start-web.sh); its players meet at wss://<the same address>/ws
# view/share.sh off        takes both back
# YIPENG_PORT, YIPENG_GAME_PORT: the ports of the two links (8088, 8089); YIPENG_VIEW, YIPENG_DATA: the loopback ports behind the first (8088, 8765)
ts=$(command -v tailscale) || { echo "no tailscale here" >&2; exit 1; }
name=$($ts status --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))') || exit 1
do_it(){ $ts "$@" >/dev/null 2>&1 || sudo -n "$ts" "$@" >/dev/null 2>&1; }   # on some machines only root may
who(){ $ts serve status --json | python3 -c '
import json,sys
port,page=sys.argv[1:]; web=json.load(sys.stdin).get("Web") or {}
h=[v.get("Handlers",{}) for k,v in web.items() if k.endswith(":"+port)]; to={p:q.get("Proxy","") for x in h for p,q in x.items()}
print("free" if not h else "ours" if to.get("/","").endswith(":"+page) and set(to)<={"/","/ws"} else "taken")' "$1" "$2"; }
share(){   # port of the link, loopback port of the page, loopback port of its web socket
  case $(who "$1" "$2") in
    taken) echo "port $1 serves something else: choose a free one, see the first lines of $0" >&2; return 1;;
    free) do_it serve --bg --https="$1" "http://127.0.0.1:$2" && do_it serve --bg --https="$1" --set-path=/ws "http://127.0.0.1:$3" || { echo "tailscale serve is not allowed for this user" >&2; return 1; };;
  esac; }
port=${YIPENG_PORT:-8088} game=${YIPENG_GAME_PORT:-8089} view=${YIPENG_VIEW:-8088} data=${YIPENG_DATA:-8765}
case $1 in
  off) [ "$(who "$port" "$view")" = ours ] && do_it serve --https="$port" off; [ "$(who "$game" 8861)" = ours ] && do_it serve --https="$game" off; echo "no longer shared";;
  game) share "$game" 8861 8862 && echo "https://$name:$game/";;
  *) share "$port" "$view" "$data" && python3 - "$name" "$port" "${1:-yipeng}" <<'P'
import sys; from urllib.parse import quote as q
n, p, layout = sys.argv[1:]
print(f"https://{n}:{p}/?ds=foxglove-websocket&ds.url={q(f'wss://{n}:{p}/ws', '')}&layoutUrl={q(f'https://{n}:{p}/layouts/{layout}.json', '')}")
P
esac
