#!/bin/bash
# encode.sh <wav dir> <music wav dir> <out dir> : loops, one-shots and music to MP3
set -e; FF=$(ls $(dirname $(dirname $(command -v $PY)))/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg* | head -1); S=$1; M=$2; O=$3; mkdir -p $O
e(){ $FF -v error -y -i "$1" -map_metadata -1 -ac $3 -ar $4 -c:a libmp3lame -b:a $5k -compression_level 0 ${6:+-joint_stereo 1} "$O/$2.mp3"; }
for k in street park sea rain; do e $S/$k.wav $k 2 44100 96 j; done; for k in crowd cafe; do e $S/$k.wav $k 2 44100 80 j; done
e $S/night.wav night 2 32000 64 j; e $S/tram_in.wav tram_in 2 32000 64 j
for k in fountain tram_run; do e $S/$k.wav $k 1 44100 64; done; e $S/arcade.wav arcade 1 44100 56; e $S/club.wav club 1 32000 48
for k in horn horn2 car_door door bell_shop tram_bell wings applause shutter coin bounce net bark coffee crunch sip whoosh thud ui blip win step_stone step_asphalt step_wood step_indoor step_grass step_sand; do e $S/$k.wav $k 1 44100 64; done
for k in say_f say_m; do e $S/$k.wav $k 1 22050 24; done
e $S/church.wav church 1 32000 40
for k in low_tide slow_ferry last_tram coast_road cinnamon open_window; do e $M/$k.wav $k 2 44100 96 j; done; e $M/busker.wav busker 1 44100 56
du -cb $O/*.mp3 | sort -n
