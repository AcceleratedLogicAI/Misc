"""Render specific frames, composite overlays, compare with the reference."""
import os, sys, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)

import mc, shots, overlay, post  # noqa
import imageio_ffmpeg

W, H, S = 1920, 1080, 2
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')


def ref_frame(f):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run([ff, '-v', 'error', '-i', REF, '-vf', 'select=eq(n\\,%d)' % f,
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(H, W, 3).copy()


def ssim(a, b):
    a = a.astype(np.float64); b = b.astype(np.float64)
    from scipy.ndimage import uniform_filter
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    out = []
    for c in range(3):
        x, y = a[..., c], b[..., c]
        mx = uniform_filter(x, 8); my = uniform_filter(y, 8)
        sxx = uniform_filter(x * x, 8) - mx * mx
        syy = uniform_filter(y * y, 8) - my * my
        sxy = uniform_filter(x * y, 8) - mx * my
        s = ((2 * mx * my + C1) * (2 * sxy + C2)) / ((mx ** 2 + my ** 2 + C1) * (sxx + syy + C2))
        out.append(s.mean())
    return float(np.mean(out))


def main():
    frames = [int(x) for x in sys.argv[1:]] or [0]
    A = mc.Atlas('assets/atlas.raw')
    Sc = mc.Scene(A, W, H, S)
    for f in frames:
        shots.render_frame(Sc, f)
        Sc.end()
    Sc.write('out/prev.bin')
    p = subprocess.run(['renderer/render', 'out/prev.bin', 'assets/atlas.raw', str(S)],
                       capture_output=True)
    raw = np.frombuffer(p.stdout, np.uint8).reshape(len(frames), H, W, 3)
    os.makedirs('out/prev', exist_ok=True)
    for i, f in enumerate(frames):
        img = post.post(raw[i].copy())
        img = overlay.apply_frame(img, f, hud_fn=(lambda im, ff, tt: shots.hud_for(ff)))
        r = ref_frame(f)
        Image.fromarray(img).save('out/prev/mine_%05d.png' % f)
        s = ssim(r, img)
        mse = ((r.astype(float) - img.astype(float)) ** 2).mean()
        psnr = 10 * np.log10(255 ** 2 / max(mse, 1e-9))
        print('frame %5d  ssim=%.4f  psnr=%.2f' % (f, s, psnr))
        comp = Image.new('RGB', (W, H * 2))
        comp.paste(Image.fromarray(r), (0, 0))
        comp.paste(Image.fromarray(img), (0, H))
        comp.resize((W // 2, H)).save('out/prev/pair_%05d.jpg' % f, quality=90)


main()
