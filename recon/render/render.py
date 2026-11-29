#!/usr/bin/env python3
"""Render driver: synthesizes all 1807 frames and encodes a silent MP4."""
import sys, subprocess, numpy as np, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes
from engine import W, H, FPS, N, draw_ui

FF = "/home/user/Misc/.venv-recon/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Misc/benchmark_reconstructed.mp4"
SAMPLE = int(sys.argv[2]) if len(sys.argv) > 2 else 0

if SAMPLE:
    import cv2
    for f in [int(x) for x in sys.argv[3:]]:
        img = scenes.build_frame(f)
        img = draw_ui(img, f)
        cv2.imwrite(f"/home/user/Misc/recon/analysis/render_{f:04d}.png", img[:, :, ::-1])
        print("sample", f)
    sys.exit(0)

proc = subprocess.Popen(
    [FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
     "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
     "-crf", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
    stdin=subprocess.PIPE)
for f in range(N):
    img = scenes.build_frame(f)
    img = draw_ui(img, f)
    proc.stdin.write(img.tobytes())
    if f % 300 == 0:
        print("frame", f, flush=True)
proc.stdin.close()
proc.wait()
print("encoded", OUT, os.path.getsize(OUT))
