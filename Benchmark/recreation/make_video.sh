#!/usr/bin/env bash
# Full recreation pipeline: render -> overlay -> mux
set -euo pipefail
cd "$(dirname "$0")"
SRC=src
BUILD=build
OUT=$BUILD/out
mkdir -p "$BUILD" "$OUT" "$BUILD/narration"
FF=${FFMPEG:-$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())" 2>/dev/null || echo ffmpeg)}
export FFMPEG=$FF

echo "== compile renderer"
gcc -O2 -w -o "$BUILD/mc" "$SRC/mc.c" -lm

echo "== label atlas"
python3 "$SRC/make_labels.py" "$BUILD/labels.bin"

echo "== soundtrack"
python3 "$SRC/audio_build.py" "$BUILD/narration" "$BUILD/soundtrack.wav"

echo "== 3D render ($(echo 60.23*30 | bc | cut -d. -f1) frames)"
MC_LABELS="$PWD/$BUILD/labels.bin" MC_RES=1920x1080 "$BUILD/mc" stream 0 1806 2>"$BUILD/render.log" \
  | "$FF" -hide_banner -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
      -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p "$BUILD/raw.mp4"

echo "== 2D overlay + final encode"
python3 "$SRC/overlay.py" "$BUILD/raw.mp4" "$OUT/final.mp4" "$BUILD/soundtrack.wav"

echo "done -> $OUT/final.mp4"
