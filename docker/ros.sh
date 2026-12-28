#!/bin/bash
# docker/ros.sh <command...>   runs it in a fresh container of our image, the workspace sourced. Works with plain docker (Linux) and with a colima VM (Mac).
# NAME=...: its name; PORTS="-p 127.0.0.1:8765:8765": open ports, on the loopback only; YIPENG_DOCKER=<context>: another docker; HOSTNET=1: the network of the
# machine itself, for a test that has to reach a server on its loopback.
here=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$here/out"
if [ -z "$YIPENG_DOCKER" ] && [ "$(uname)" = Darwin ]; then YIPENG_DOCKER=colima-ros2; fi
exec docker ${YIPENG_DOCKER:+--context "$YIPENG_DOCKER"} run --rm --init ${NAME:+--name "$NAME"} ${PORTS} --label yipeng=1 --cpus "${CPUS:-4}" --memory 5g ${HOSTNET:+--network host} $([ "$(uname)" = Linux ] && echo --add-host host.docker.internal:host-gateway) \
  -v "$here/ws:/ws" -v "$here/out:/out" -v "$here/tools:/tools:ro" yipeng-ros2 \
  bash -c 'source /opt/ros/lyrical/setup.bash; [ -f install/setup.bash ] && source install/setup.bash; exec "$@"' -- "$@"
