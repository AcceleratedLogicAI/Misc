#!/usr/bin/env python3
"""Pass 1: single streaming decode of the reference video.

Computes per-frame telemetry WITHOUT storing full-res frames:
  - downscaled (192x108) frame memmap for cut/flow analysis
  - subtitle band ink metrics (white text mask bbox/count, dark box bbox/count)
  - control-bar band metrics (white icon pixel counts left/right, luminance)
  - top band metrics (title text / icon presence)
  - progress-bar red playhead extent + buffered line metrics
  - consecutive-frame mean-abs-diff (cut detection)
Reference frames are used exclusively for offline CV analysis (permitted).
"""
import subprocess, sys, numpy as np, cv2

FF = "/home/user/Misc/.venv-recon/lib/python3.11/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
SRC = "/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4"
W, H, N = 1920, 1080, 1807
DW, DH = 192, 108

proc = subprocess.Popen([FF, "-v", "error", "-i", SRC, "-map", "0:v",
                         "-fps_mode", "passthrough", "-f", "rawvideo",
                         "-pix_fmt", "rgb24", "-"],
                        stdout=subprocess.PIPE, bufsize=1 << 26)

mm = np.memmap("/home/user/Misc/recon/analysis/down192.npy", dtype=np.uint8,
               mode="w+", shape=(N, DH, DW, 3))
stats = dict(
    sub_ink_n=np.zeros(N, np.int32), sub_ink_x0=np.zeros(N, np.int16),
    sub_ink_x1=np.zeros(N, np.int16), sub_ink_y0=np.zeros(N, np.int16),
    sub_ink_y1=np.zeros(N, np.int16),
    sub_box_n=np.zeros(N, np.int32), sub_box_x0=np.zeros(N, np.int16),
    sub_box_x1=np.zeros(N, np.int16), sub_box_y0=np.zeros(N, np.int16),
    sub_box_y1=np.zeros(N, np.int16),
    ctl_left=np.zeros(N, np.int32), ctl_right=np.zeros(N, np.int32),
    ctl_lum=np.zeros(N, np.float32),
    top_white=np.zeros(N, np.int32), top_lum=np.zeros(N, np.float32),
    prog_red_x=np.zeros(N, np.int16), prog_line_n=np.zeros(N, np.int32),
    diff=np.zeros(N, np.float32),
)
prev_down = None
frame = 0
while frame < N:
    buf = proc.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    down = cv2.resize(f, (DW, DH), interpolation=cv2.INTER_AREA)
    mm[frame] = down
    if prev_down is not None:
        stats["diff"][frame] = np.abs(down.astype(np.int16) - prev_down.astype(np.int16)).mean()
    prev_down = down.copy()

    # subtitle band: white ink + dark backing box
    band = f[850:1070]
    mn = band.min(axis=2)
    ink = mn > 200
    n = int(ink.sum())
    stats["sub_ink_n"][frame] = n
    if n > 200:
        ys, xs = np.nonzero(ink)
        stats["sub_ink_x0"][frame] = xs.min(); stats["sub_ink_x1"][frame] = xs.max()
        stats["sub_ink_y0"][frame] = ys.min() + 850; stats["sub_ink_y1"][frame] = ys.max() + 850
    dark = band.max(axis=2) < 60
    dn = int(dark.sum())
    stats["sub_box_n"][frame] = dn
    if dn > 2000:
        ys, xs = np.nonzero(dark)
        stats["sub_box_x0"][frame] = xs.min(); stats["sub_box_x1"][frame] = xs.max()
        stats["sub_box_y0"][frame] = ys.min() + 850; stats["sub_box_y1"][frame] = ys.max() + 850

    # control bar band
    cb = f[1030:1080]
    cw = cb.min(axis=2) > 170
    stats["ctl_left"][frame] = int(cw[:, :300].sum())
    stats["ctl_right"][frame] = int(cw[:, 1600:].sum())
    stats["ctl_lum"][frame] = cb.mean()

    # top band
    tb = f[0:50]
    tw = tb.min(axis=2) > 170
    stats["top_white"][frame] = int(tw.sum())
    stats["top_lum"][frame] = tb.mean()

    # progress bar region
    pb = f[1005:1030].astype(np.int16)
    red = (pb[:, :, 0] > 140) & (pb[:, :, 1] < 110) & (pb[:, :, 2] < 110)
    if red.sum() > 3:
        ys, xs = np.nonzero(red)
        stats["prog_red_x"][frame] = xs.max()
    stats["prog_line_n"][frame] = int((pb.min(axis=2) > 90).sum())
    frame += 1
    if frame % 300 == 0:
        print("frame", frame, flush=True)

proc.stdout.close(); proc.wait()
mm.flush()
np.savez("/home/user/Misc/recon/analysis/telemetry.npz", **stats)
print("decoded frames:", frame)
