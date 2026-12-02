"""Final colour-regrade + night-splice pass.

Takes the rendered master (out/v2.mp4), applies the per-shot per-channel gains
fitted by evaluate.py / regrade.json, replaces the last shot with a freshly
rendered night shot, and re-encodes to the deliverable file.
"""
import json
import subprocess

import numpy as np
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1920, 1080, 30
NIGHT_START = 1770

SEGMENTS = [("art", 0.0, 12.1), ("art", 12.1, 15.9), ("art", 15.9, 18.77),
            ("art", 18.77, 20.23), ("game", 20.23, 24.6), ("map", 24.6, 28.57),
            ("game", 28.57, 33.47), ("soft", 33.47, 37.87),
            ("blur", 37.87, 42.87), ("blur", 42.87, 48.0),
            ("soft", 48.0, 51.0), ("game", 51.0, 59.0), ("night", 59.0, 60.3)]


def seg_of(i):
    t = i / FPS
    for k, a, b in SEGMENTS:
        if a <= t < b:
            return k
    return SEGMENTS[-1][0]


def main():
    gains = {k: np.array(v["gain"], np.float32) for k, v in
             json.load(open("out/regrade.json")).items()}
    night = np.frombuffer(subprocess.run(
        [FF, "-v", "error", "-i", "out/night2.mp4", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8)
    night = night[: (night.size // (W * H * 3)) * W * H * 3].reshape(-1, H, W, 3)
    print("night frames", len(night))

    dec = subprocess.Popen([FF, "-v", "error", "-i", "out/v2.mp4", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen([FF, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                            "out/benchmark_reconstructed.mp4"],
                           stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    fsz = W * H * 3
    i = 0
    while i < NIGHT_START:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        img *= gains[seg_of(i)]
        enc.stdin.write(np.clip(img, 0, 255).astype(np.uint8).tobytes())
        i += 1
    for j in range(len(night)):
        img = night[j].astype(np.float32) * gains["night"]
        enc.stdin.write(np.clip(img, 0, 255).astype(np.uint8).tobytes())
        i += 1
    enc.stdin.close()
    dec.kill()
    enc.wait()
    print("frames written", i)


if __name__ == "__main__":
    main()
