"""Reference vs reconstruction contact sheet (analysis artifact, not used in video)."""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw
import imageio_ffmpeg

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(HERE, '..', 'Benchmark', 'Recording 2026-11-28 072710.mp4')
MINE = os.path.join(HERE, 'benchmark_reconstructed.mp4')
FRAMES = [30, 150, 250, 420, 500, 620, 700, 900, 1050, 1150, 1250, 1450, 1600, 1790]
TW, TH = 480, 270


def grab(path, f):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run([ff, '-v', 'error', '-i', path, '-vf',
                        'select=eq(n\\,%d),scale=%d:%d' % (f, TW, TH),
                        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(TH, TW, 3)


def main():
    cols = 4
    rows = (len(FRAMES) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * TW, rows * (TH + 16)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(FRAMES):
        x, y = (i % cols) * TW, (i // cols) * (TH + 16)
        a, b = grab(REF, f), grab(MINE, f)
        pair = np.concatenate([a, b], axis=0)
        im = Image.fromarray(pair).resize((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x, y + 16))
        d.text((x + 4, y + 2), 'frame %d   (top: reference / bottom: reconstruction)' % f,
               fill=(220, 220, 220))
    out = os.path.join(HERE, 'out', 'contact_sheet.jpg')
    sheet.save(out, quality=88)
    print('wrote', out)


main()
