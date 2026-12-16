#!/bin/sh
set -eu
base=${1:-docs/trackpy-rs.mp4}
out=${2:-.film/trackpy-rs-narrated.mp4}
[ ! -e "$out" ] || { echo "Choose a new output path" >&2; exit 1; }
ffmpeg -v error -n -i "$base" -i .film/voice.wav -i .film/voice.vtt \
  -map 0:v:0 -map 1:a:0 -map 2:s:0 -c:v copy -c:a aac -b:a 160k -ar 48000 \
  -af 'loudnorm=I=-16:TP=-1.5:LRA=7,apad,atrim=duration=36' \
  -c:s mov_text -metadata:s:s:0 language=eng -metadata:s:a:0 language=eng \
  -metadata title="Trackpy-RS | Following a missing particle" -movflags +faststart "$out"
