"""Full reconstruction render pipeline.

Usage:
  python recon/render_all.py --preview 0,120,400,900,1300,1700   # a few stills
  python recon/render_all.py --video out.mp4                     # full video
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import world as W
import render as R
import overlay as OV
import shots as S

WIDTH, HEIGHT = 1920, 1080
SCALE = float(os.environ.get('RECON_SCALE', '0.75'))


def compose(frame):
    shot = S.shot_for(frame)
    if shot.name == 'map':
        img = S.map_frame(frame, 797, 1003)
        img = np.clip(img, 0, 255).astype(np.uint8)
    else:
        sc, cam, ents, flags = shot.frame(frame)
        w = int(WIDTH * SCALE) // 2 * 2
        h = int(HEIGHT * SCALE) // 2 * 2
        arr = R.render(sc, cam, w, h, ents)
        u8 = R.to_uint8(arr)
        if (w, h) != (WIDTH, HEIGHT):
            im = Image.fromarray(u8).resize((WIDTH, HEIGHT), Image.LANCZOS)
            u8 = np.array(im)
        img = u8

    # ---- overlays ----
    img = OV.draw_chrome(img, frame)
    lines, yoff = S.caption_for(frame)
    if lines:
        img = OV.draw_caption(img, lines, yoff)

    if frame >= 1135:
        hp = 20 if frame < 1240 else 12
        flags = {'hp': hp, 'food': 18, 'sel': 0, 'banner': 1}
        img = OV.draw_hud(img, flags)
        if 1135 <= frame < 1440:
            n = min(len(S.CHAT_LINES), 4 + (frame - 1135) // 40)
            img = OV.draw_chat(img, S.CHAT_LINES[:n])
        elif 1440 <= frame < 1560:
            img = OV.draw_chat(img, S.CHAT_LINES[-3:])
        elif frame >= 1560:
            img = OV.draw_chat(img, S.CHAT_LINES[:2])
        # difficulty toasts
        if 1256 <= frame <= 1298:
            a = 1.0 if frame < 1290 else max(0.0, (1298 - frame) / 8.0)
            img = OV.draw_toast(img, "Difficulty:", "Easy", (120, 220, 90), a)
        if 1300 <= frame <= 1344:
            a = 1.0 if frame < 1336 else max(0.0, (1344 - frame) / 8.0)
            img = OV.draw_toast(img, "Difficulty:", "Hardcore", (230, 60, 60), a)
        # countdown
        for i, (f0, txt) in enumerate([(1400, "3"), (1430, "2"), (1460, "1"), (1490, "GO")]):
            if f0 <= frame < f0 + 30:
                al = 1.0 - max(0.0, (frame - f0 - 24) / 6.0)
                img = OV.draw_countdown(img, txt, al)
    if frame >= 1780:
        img = OV.draw_crafting(img) if hasattr(OV, 'draw_crafting') else img
    if frame >= 1795:
        img = OV.draw_item_name(img, "Sweet Berries")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', default=None)
    ap.add_argument('--video', default=None)
    ap.add_argument('--outdir', default='recon/analysis/preview')
    args = ap.parse_args()

    if args.preview:
        os.makedirs(args.outdir, exist_ok=True)
        for f in [int(x) for x in args.preview.split(',')]:
            t0 = time.time()
            img = compose(f)
            Image.fromarray(img).save(os.path.join(args.outdir, f'p{f:05d}.png'))
            print(f'frame {f} ({f/30:.2f}s) in {time.time()-t0:.2f}s', flush=True)
        return

    if args.video:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [ff, '-y', '-hide_banner', '-loglevel', 'error',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WIDTH}x{HEIGHT}',
               '-r', '30', '-i', '-',
               '-i', 'recon/analysis/audio/music.wav',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
               '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1',
               '-c:a', 'aac', '-b:a', '192k', '-shortest',
               '-movflags', '+faststart',
               args.video]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        for f in range(S.FRAME_COUNT):
            img = compose(f)
            p.stdin.write(img.tobytes())
            if f % 30 == 0:
                el = time.time() - t0
                print(f'frame {f}/{S.FRAME_COUNT}  {el:.0f}s elapsed  '
                      f'eta {el/(f+1)*(S.FRAME_COUNT-f-1):.0f}s', flush=True)
        p.stdin.close()
        p.wait()
        print('done', args.video)


if __name__ == '__main__':
    main()
