#!/bin/bash
# mux rendered frames + synthesized audio into the final mp4
set -e
FF=$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")
cd "$(dirname "$0")"
$FF -hide_banner -loglevel warning -y \
  -framerate 24 -i out/frames/f%05d.jpg \
  -i ../audio/out/audio.wav \
  -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -vf "scale=1280:720:flags=lanczos" \
  -af "volume=6dB,alimiter=limit=0.72:level=disabled" -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart -shortest \
  out/recreation.mp4
ls -la out/recreation.mp4
