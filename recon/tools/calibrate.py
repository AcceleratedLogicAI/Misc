"""Estimate per-shot colour grade (per-channel gain/offset) from the reference."""
import os, sys, json, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import mc, shots, post, overlay   # noqa
import imageio_ffmpeg

W, H, S = 1920, 1080, 2
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')
SHOT_RANGES = [(a, b) for (a, b, _) in shots.SHOTS]


def ref_frame(f):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run([ff, '-v', 'error', '-i', REF, '-vf', 'select=eq(n\\,%d)' % f,
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(H, W, 3).copy()


def render(frames):
    A = mc.Atlas('assets/atlas.raw')
    Sc = mc.Scene(A, W, H, S)
    for f in frames:
        shots.render_frame(Sc, f)
        Sc.end()
    Sc.write('out/cal.bin')
    p = subprocess.run(['renderer/render', 'out/cal.bin', 'assets/atlas.raw', str(S)],
                       capture_output=True)
    raw = np.frombuffer(p.stdout, np.uint8).reshape(len(frames), H, W, 3)
    return [post.post(raw[i].copy()) for i in range(len(frames))]


def main():
    out = {}
    for (a, b) in SHOT_RANGES:
        picks = [int(a + (b - a) * t) for t in (0.15, 0.5, 0.85)]
        mine = render(picks)
        refs = [ref_frame(f) for f in picks]
        m = np.concatenate([x.reshape(-1, 3) for x in mine]).astype(np.float32)
        r = np.concatenate([x.reshape(-1, 3) for x in refs]).astype(np.float32)
        mm, ms = m.mean(axis=0), m.std(axis=0) + 1e-6
        rm, rs = r.mean(axis=0), r.std(axis=0) + 1e-6
        gain = np.clip(rs / ms, 0.6, 1.6)
        off = rm - mm * gain
        out['%d' % a] = dict(gain=gain.tolist(), off=off.tolist(),
                             mine_mean=mm.tolist(), ref_mean=rm.tolist())
        print('shot %4d-%4d  mine=%s ref=%s gain=%s' % (a, b, mm.round(0), rm.round(0), gain.round(2)))
    json.dump(out, open('out/grade.json', 'w'), indent=1)


main()
