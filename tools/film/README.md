# Trackpy-RS narration

Run commands from the repository root. No model, environment, audio or video is included. The original render used Linux x86-64, Python 3.12.16, Kokoro-82M v1.0 (full precision), af_heart, US English, speed 1.02 and FFmpeg. The media tools require ffmpeg and ffprobe on PATH.

## Source material

- narration.txt contains the eight exact TTS inputs. Each nonempty line is a separate call. Blank lines separate four nine-second scenes. The two spellings “I D” are intentional.
- cues.json records [start seconds, end seconds, caption] from the start of the movie. trackpy-rs.vtt is the equivalent English subtitle file. Captions use “ID”. These are clip boundaries including short lead-ins and tails, not word alignments.
- The input is the original 36-second 1280 × 720 H.264 demo at 24 fps. The mux step copies its first video stream only. An already narrated copy works too. Existing audio and subtitles are ignored.

## Recreate in an isolated environment

These commands download dependencies and two assets only when run explicitly. The original PyPI install requested kokoro-onnx==0.6.1. The requirements file also pins the observed direct dependency versions. It is not a full transitive lockfile. Use Linux x86-64 for the closest match. No SoundFile package is needed.

```sh
set -e
python3.12 -m venv .venv-film
. .venv-film/bin/activate
python -m pip --isolated install --index-url https://pypi.org/simple -r tools/film/requirements.txt
python -m pip check
mkdir -p .film
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  curl -fL "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" -o ".film/$f"
done
shasum -a 256 -c tools/film/models.sha256
python tools/film/voice.py
sh tools/film/mux.sh docs/trackpy-rs.mp4 .film/trackpy-rs-narrated.mp4
python tools/film/verify.py .film/trackpy-rs-narrated.mp4
ffmpeg -hide_banner -i .film/trackpy-rs-narrated.mp4 -af ebur128=peak=true -vn -f null -
```

On Linux, sha256sum -c tools/film/models.sha256 also works. Keep .film/ and .venv-film/ ignored by Git. The mux helper refuses to overwrite an existing output.

## Timing and checks

Voice.py trims samples at amplitude 0.006 with 50 ms of leading and up to 100 ms of trailing padding. Each scene starts speech at +420 ms. The gap between calls is 320 ms. The original pairs were all under the 7.68 s compression threshold, so the secondary speed factor was 1. The waveform is 24 kHz mono PCM16 with per-clip peak 0.83. FFmpeg applies loudnorm and encodes 48 kHz AAC at a requested 160 kb/s. The original file measured −16.4 LUFS integrated and −1.5 dB true peak.

The verifier checks the exact video payload, complete decoding, caption times and text, and non-silence for each cue. For the original render each decoded cue also correlated above 0.98 with its pre-encode waveform. Different platforms can produce slightly different timings. If the generated timings differ, inspect .film/cues.json and .film/voice.vtt before updating any reference files. Listen to the final MP4, especially the gap replays at 9 and 18 seconds. Disable any browser speech overlay when using embedded audio.
