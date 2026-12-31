#!/bin/sh
# Rigenera i video. uso: sh genera.sh [pano wide vert]
# Servono: python3 con numpy e opencv, Blender 5.x (BLENDER=percorso), ffmpeg.
cd "$(dirname "$0")" || exit 1
B="${BLENDER:-blender}"
PY="${PYTHON:-python3}"
[ $# -gt 0 ] || set -- vert wide pano
for f in suoni/*.mp3; do [ -e "${f%.mp3}.wav" ] || ffmpeg -loglevel error -i "$f" -ar 48000 -ac 2 -c:a pcm_s16le "${f%.mp3}.wav" || exit 1; done
mkdir -p vert uscita
$PY fondale.py || exit 1
for F in "$@"; do
  mkdir -p v4/$F/scritte
  CAPO_FMT=$F $PY v4/motore.py fondale || exit 1
  "$B" -b --factory-startup -P v4/scritte4.py -- $F "$PWD/v4/$F/scritte" > v4/$F/scritte.log 2>&1 || exit 1
  CAPO_FMT=$F $PY v4/motore.py audio || exit 1
  CAPO_FMT=$F $PY v4/motore.py rendi v4/$F/fotogrammi || exit 1
  ffmpeg -loglevel error -y -framerate 30 -i v4/$F/fotogrammi/f%05d.jpg -i v4/$F/audio.wav \
    -vf scale=out_range=tv,format=yuv420p -c:v libx264 -preset medium -crf 20 -c:a aac -b:a 192k \
    -movflags +faststart -shortest uscita/$F.mp4 || exit 1
done
