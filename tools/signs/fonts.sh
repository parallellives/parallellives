#!/bin/bash
# Cuts the fonts of the shop signs down to what is written on them: fonts.sh <folder with the originals> <folder with fonttools' programs>
# Korean: the 2350 syllables of the standard KS X 1001, so that every name can be written. Indian scripts: the whole script with its joined letters.
set -e; I=$1; P=$2; O="$(dirname "$0")/../../fonts/signs"; T=$(mktemp -d); mkdir -p "$O"
python3 -I - > "$T/ks.txt" <<'PY'
print(''.join(bytes([a, b]).decode('euc-kr', 'ignore') for a in range(0xB0, 0xC9) for b in range(0xA1, 0xFF)) + '깋', end='')
PY
LAT=U+0020-007E,U+00B7,U+00D7,U+00E9,U+2013,U+2019,U+20A9,U+20B9
cut() { "$P/pyftsubset" "$1" --flavor=woff2 --output-file="$O/$2.woff2" "${@:3}"; }
one() { "$P/fonttools" varLib.instancer -q "$1" "${@:3}" -o "$2"; }
for q in "BlackHanSans-Regular black-han-sans" "DoHyeon-Regular do-hyeon" "NanumGothic-Bold nanum-gothic-700"; do set -- $q; cut "$I/$1.ttf" $2 --text-file="$T/ks.txt" --unicodes=$LAT --layout-features=kern; done
one "$I/BalooTamma2[wght].ttf" "$T/a.ttf" wght=700; cut "$T/a.ttf" baloo-tamma-2-700 --unicodes=$LAT,U+0C80-0CFF,U+200C-200D,U+25CC --layout-features='*'
one "$I/NotoSansKannada[wdth,wght].ttf" "$T/b.ttf" wght=700 wdth=100; cut "$T/b.ttf" noto-sans-kannada-700 --unicodes=$LAT,U+0C80-0CFF,U+200C-200D,U+25CC --layout-features='*'
one "$I/Baloo2[wght].ttf" "$T/c.ttf" wght=700; cut "$T/c.ttf" baloo-2-700 --unicodes=$LAT,U+0900-097F,U+200C-200D,U+25CC --layout-features='*'
rm -r "$T"; ls -l "$O"
