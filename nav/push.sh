#!/bin/bash
# nav/push.sh <user@machine>   copies the lab to another Linux machine with docker (~/yipeng-book2/lab), where the heavy work runs
cd "$(dirname "$0")/.." || exit 1
git ls-files -z --cached --others --exclude-standard . | rsync -a --from0 --files-from=- ./ "$1:yipeng-book2/lab/"
