#!/bin/bash
# look.sh <name> <kind> <columns> <folder with characters> [m:|f:]<id> ...   -> $W/shot/<name>.jpg
# kinds: face faces body backs pose acts lods lodhead zoom chest waist feet (plan.py). Needs W (work folder), PY (a Python with Pillow and numpy), PLAYWRIGHT (…/playwright/index.mjs)
h=$(cd "$(dirname "$0")" && pwd); n=$1; k=$2; c=$3; b=$4; shift 4; rm -f "$W"/shot/${n}_*.png
${PY:-python3} "$h/plan.py" "$n" "$k" "$b" "$@" && timeout 90 node "$h/see.mjs" "$W/plan/$n.json" && ${PY:-python3} "$h/join.py" "$W/shot/$n.jpg" "$c" $(ls -v "$W"/shot/${n}_*.png) && rm -f "$W"/shot/${n}_*.png
