#!/bin/sh
set -eu
base=${1:-.film/picture.mp4}
out=${2:-.film/trackpy-rs-narrated.mp4}
[ ! -e "$out" ] || { echo "Choose a new output path" >&2; exit 1; }
ffmpeg -v error -n -i "$base" -i .film/voice.wav -i .film/score.wav -i .film/voice.vtt \
  -filter_complex '[1:a]pan=stereo|c0=c0|c1=c0[voice];[2:a]volume=0.21[bed];[voice][bed]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000[mix]' \
  -map 0:v:0 -map '[mix]' -map 3:s:0 -c:v copy -c:a aac -b:a 144k -ar 48000 \
  -c:s mov_text -metadata:s:s:0 language=eng -metadata:s:a:0 language=eng \
  -metadata title="Trackpy-RS | What can a bead tell us?" -movflags +faststart "$out"
