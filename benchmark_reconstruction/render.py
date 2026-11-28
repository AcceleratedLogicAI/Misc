#!/usr/bin/env python3
"""Deterministic silent reconstruction renderer.

All source imagery read by this script comes from newly generated images in
assets/ and from source-code rasterizers.  The reference recording is never
opened here.  For spot inspection use --still 12.5 --output /tmp/check.png.
"""
from __future__ import annotations
import argparse
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import imageio_ffmpeg

if __package__ is None or __package__=='':
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
    from benchmark_reconstruction.backgrounds import Backgrounds
    from benchmark_reconstruction.scenes import figures
    from benchmark_reconstruction.overlays import overlay
else:
    from .backgrounds import Backgrounds
    from .scenes import figures
    from .overlays import overlay

WIDTH,HEIGHT,FPS,FRAMES=1920,1080,30,1807


def make_frame(t,backgrounds):
    small=backgrounds.get(t)
    figures(small,t)
    frame=cv2.resize(small,(WIDTH,HEIGHT),interpolation=cv2.INTER_LINEAR)
    overlay(frame,t)
    return frame


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--still',type=float,default=None,help='render one frame at video time (seconds)')
    parser.add_argument('--output',type=Path,default=Path('benchmark_reconstructed.mp4'))
    parser.add_argument('--first',type=int,default=0,help='starting 0-based frame')
    parser.add_argument('--last',type=int,default=FRAMES,help='exclusive last 0-based frame')
    parser.add_argument('--crf',type=int,default=20)
    args=parser.parse_args()
    if args.still is not None:
        bg=Backgrounds()
        frame=make_frame(args.still,bg)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        if not cv2.imwrite(str(args.output),frame):raise RuntimeError('still could not be written')
        print(args.output)
        return
    first=max(0,args.first); last=min(FRAMES,args.last)
    if last<=first:parser.error('--last must be > --first')
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    cmd=[ffmpeg,'-hide_banner','-loglevel','error','-y',
         '-f','rawvideo','-pixel_format','bgr24',
         '-video_size',f'{WIDTH}x{HEIGHT}', '-framerate',str(FPS),
         '-i','pipe:0','-an','-c:v','libx264','-preset','veryfast',
         '-crf',str(args.crf),'-pix_fmt','yuv420p','-movflags','+faststart',
         '-frames:v',str(last-first),str(args.output)]
    bg=Backgrounds()
    begun=time.monotonic()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=subprocess.PIPE) as p:
        assert p.stdin is not None
        try:
            for i in range(first,last):
                t=i/FPS
                frame=make_frame(t,bg)
                p.stdin.write(frame.tobytes())
                if (i-first)%90==0:
                    elapsed=time.monotonic()-begun
                    rate=(i-first+1)/max(elapsed,.001)
                    print(f'{i:04d}/{last-1} | {elapsed:.1f}s | {rate:.1f} fps',flush=True)
            p.stdin.close()
            error=p.stderr.read().decode('utf8','replace') if p.stderr else ''
            ret=p.wait()
        except BaseException:
            p.kill();p.wait()
            raise
    if ret:raise RuntimeError(f'FFmpeg failed with code {ret}: {error[-4000:]}')
    print(f'Wrote {args.output} ({args.output.stat().st_size/1e6:.1f} MB). '
          f'{last-first} frames at {FPS} fps = {(last-first)/FPS:.3f} seconds; '
          'silent video; elapsed %.1fs.'%(time.monotonic()-begun))

if __name__=='__main__':main()
