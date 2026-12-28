#!/bin/bash
# run.sh name... : builds the named props in parallel, prints only the useful lines
D=$(dirname "$(readlink -f "$0")"); B=$HOME/.cache/city-src/bl/bin/python
printf '%s\n' "$@" | xargs -P 6 -I{} sh -c "$B $D/build.py {} > $HOME/.cache/city-src/props/work/log_{}.txt 2>&1; grep -E '^(DONE|FAILED|NOTE)|Error|error:|line [0-9]+, in' $HOME/.cache/city-src/props/work/log_{}.txt | head -12"
