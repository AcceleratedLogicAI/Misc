"""Reconstruction pipeline: build scene -> rasterize -> composite -> encode.

Usage:
  python3 pipeline.py build            # generate out/scene.bin
  python3 pipeline.py render [a b]     # rasterize frames a..b to out/frames/*.png
  python3 pipeline.py video [a b]      # full video (composite overlays -> mp4)
"""
import os
import sys
import subprocess
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')
FPS = 30
NFRAMES = 1807
W, H = 1920, 1080
SUPER = 2


def build_scene(path=os.path.join(OUT, 'scene.bin'), frames=None, progress=True):
    import mc
    import shots
    A = mc.Atlas(os.path.join(HERE, 'assets', 'atlas.raw'))
    S = mc.Scene(A, W, H, SUPER)
    if frames is None:
        frames = list(range(NFRAMES))
    t0 = time.time()
    for i, f in enumerate(frames):
        shots.render_frame(S, f)
        S.end()
        if progress and i % 100 == 0:
            print('  built %d/%d  (%.1fs)' % (i, len(frames), time.time() - t0), flush=True)
    S.write(path)
    print('scene written: %s  frames=%d  %.1fs' % (path, len(frames), time.time() - t0))


def run_renderer(scene, a=0, b=NFRAMES, out_prefix=None, super_=SUPER):
    exe = os.path.join(HERE, 'renderer', 'render')
    atlas = os.path.join(HERE, 'assets', 'atlas.raw')
    proc = subprocess.Popen([exe, scene, atlas, str(super_), str(a), str(b)],
                            stdout=subprocess.PIPE, bufsize=1024 * 1024)
    n = b - a
    frames = []
    from PIL import Image
    for i in range(n):
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            raise RuntimeError('short frame %d' % i)
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if out_prefix:
            Image.fromarray(img).save('%s_%05d.png' % (out_prefix, a + i))
        frames.append(img.copy())
    proc.stdout.close()
    proc.wait()
    return frames


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'build'
    if cmd == 'build':
        build_scene()
    elif cmd == 'render':
        a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        b = int(sys.argv[3]) if len(sys.argv) > 3 else NFRAMES
        frames = run_renderer(os.path.join(OUT, 'scene.bin'), a, b,
                              out_prefix=os.path.join(OUT, 'frames', 'f'))
        print('rendered', len(frames))
    elif cmd == 'video':
        video(a=int(sys.argv[2]) if len(sys.argv) > 2 else 0,
              b=int(sys.argv[3]) if len(sys.argv) > 3 else NFRAMES,
              out=sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'benchmark_reconstructed.mp4'))


def overlay_shot_hud(f):
    import shots
    return shots.hud_for(f)


def video(a=0, b=NFRAMES, out=None, scene=None, crf=17):
    import overlay
    import ffmpeg_io
    if out is None:
        out = os.path.join(HERE, 'benchmark_reconstructed.mp4')
    scene = scene or os.path.join(OUT, 'scene.bin')
    exe = os.path.join(HERE, 'renderer', 'render')
    atlas = os.path.join(HERE, 'assets', 'atlas.raw')
    proc = subprocess.Popen([exe, scene, atlas, str(SUPER), str(a), str(b)],
                            stdout=subprocess.PIPE, bufsize=1024 * 1024)
    enc = ffmpeg_io.Encoder(out, W, H, FPS)
    t0 = time.time()
    for i in range(b - a):
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            raise RuntimeError('short frame')
        img = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
        img = overlay.apply_frame(img, a + i, hud_fn=(lambda im, ff, tt: overlay_shot_hud(ff)))
        enc.write(img)
        if i % 60 == 0:
            print('  video %d/%d  %.1fs' % (i, b - a, time.time() - t0), flush=True)
    proc.stdout.close()
    proc.wait()
    enc.close()
    print('wrote', out)


if __name__ == '__main__':
    main()
