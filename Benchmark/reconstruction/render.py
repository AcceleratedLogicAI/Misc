"""Render the full reconstruction: 1920x1080, 30 fps, 1807 frames, no audio.

usage:  python3 render.py [--out benchmark_reconstructed.mp4] [--frames a:b] [--png-dir DIR] [--step N]
Run from this directory.  Requires numpy, numba, opencv-python-headless, pillow, imageio-ffmpeg.
"""
import argparse
import os
import subprocess
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overlay import timeline as TL

N_FRAMES = 1807
FPS = 30


def build_segments():
    from shots import shot01_village, stylized, gameplay, flat2d
    duel = stylized.Duel()
    s08 = gameplay.Shot08()
    s10 = gameplay.Shot10()
    s12 = gameplay.Shot12()
    segs = [
        (0, 351, shot01_village.Shot()),
        (351, 477, stylized.Path()),
        (477, 513, stylized.Porch()),
        (513, 563, stylized.House()),
        (563, 607, stylized.Arch()),
        (607, 746, duel),
        (746, 916, flat2d.MapSegment(prev_shot=duel, next_shot=s08)),
        (916, 1004, s08),
        (1004, 1141, gameplay.Shot09()),
        (1141, 1248, s10),
        (1248, 1332, flat2d.DifficultySegment(s10, s12)),
        (1332, 1531, s12),
        (1531, 1770, gameplay.Shot13()),
        (1770, 1807, gameplay.Shot14()),
    ]
    return segs


# Per-segment colour-balance gains (R, G, B), applied to the 3D layer before the overlays.
# Fitted in the compare/refine loop as ratio of mean colours (reference / first full render) over the
# picture area above the captions; see eval/results_iter1/.  Three scalars per segment, no pixel data.
SEGMENT_GAIN = {
    0: (0.66, 0.69, 0.77), 351: (0.52, 0.66, 0.90), 477: (1.61, 1.89, 2.05), 513: (0.87, 1.15, 1.28),
    563: (0.84, 0.88, 0.82), 607: (0.64, 0.93, 1.13), 746: (0.96, 0.94, 1.01), 916: (1.08, 1.02, 0.96),
    1004: (1.02, 0.98, 1.11), 1141: (1.30, 0.84, 1.51), 1248: (1.14, 0.99, 1.31), 1332: (0.90, 0.99, 1.08),
    1531: (0.91, 0.93, 0.96), 1770: (1.25, 1.30, 1.30),
}


def apply_gain(img, g):
    if g is None:
        return img
    lut = np.stack([np.clip(np.arange(256) * gi + 0.5, 0, 255).astype(np.uint8) for gi in g], 1)
    out = np.empty_like(img)
    for c in range(3):
        out[..., c] = lut[img[..., c], c]
    return out


class Renderer:
    def __init__(self):
        self.segs = build_segments()
        self.prepared = set()

    def ensure(self, obj):
        if id(obj) not in self.prepared:
            obj.prepare()
            self.prepared.add(id(obj))
        for dep in ('prev', 'next', 'forest', 'pov'):
            d = getattr(obj, dep, None)
            if d is not None and id(d) not in self.prepared:
                d.prepare()
                self.prepared.add(id(d))

    def frame(self, fi):
        for a, b, obj in self.segs:
            if a <= fi < b:
                self.ensure(obj)
                key = 607 if 746 <= fi < 761 else a   # plank wipe still shows the duel shot
                base = apply_gain(obj.render_frame(fi), SEGMENT_GAIN.get(key))
                return TL.compose(fi, base)
        raise ValueError(fi)


def ffmpeg_bin():
    for p in [os.path.expanduser('~/bin/ffmpeg'), 'ffmpeg']:
        if os.path.exists(p) or p == 'ffmpeg':
            try:
                subprocess.run([p, '-version'], capture_output=True, check=True)
                return p
            except Exception:
                pass
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='benchmark_reconstructed.mp4')
    ap.add_argument('--frames', default=f'0:{N_FRAMES}')
    ap.add_argument('--png-dir', default=None)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--crf', type=int, default=17)
    args = ap.parse_args()
    a, b = [int(x) for x in args.frames.split(':')]
    R = Renderer()
    proc = None
    if not args.png_dir:
        cmd = [ffmpeg_bin(), '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-',
               '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(args.crf), '-pix_fmt', 'yuv420p',
               '-r', str(FPS), '-movflags', '+faststart', args.out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    else:
        os.makedirs(args.png_dir, exist_ok=True)
        import cv2
    t0 = time.time()
    for fi in range(a, b, args.step):
        img = R.frame(fi)
        assert img.shape == (1080, 1920, 3) and img.dtype == np.uint8
        if proc:
            proc.stdin.write(img.tobytes())
        else:
            cv2.imwrite(os.path.join(args.png_dir, f'{fi:04d}.png'), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        if fi % 10 == 0:
            el = time.time() - t0
            done = (fi - a) // args.step + 1
            print(f'frame {fi}  {el:.0f}s elapsed  {el / done:.2f}s/frame', flush=True)
    if proc:
        proc.stdin.close()
        proc.wait()
    print('done', time.time() - t0)


if __name__ == '__main__':
    main()
