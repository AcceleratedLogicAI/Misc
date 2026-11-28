#!/usr/bin/env python3
"""Reference-only evaluation; never feeds reference pixels into the renderer.

Read both videos frame-by-frame for quality control.  No source frame or frame
fragment is exported for the final render.  Full-video metrics are measured at
480x270 to make 1,807-frame evaluation practical on a 2-core CPU.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

SHOTS=[
    ('village action',0,11.7),
    ('forest path',11.7,15.9),
    ('house entry',15.9,17.17),
    ('house exterior',17.17,18.78),
    ('turquoise gate',18.78,20.27),
    ('plaza combat',20.27,26.1),
    ('illustrated map',26.1,30.14),
    ('standing player',30.14,33.5),
    ('town panorama',33.5,37.93),
    ('forest PvP',37.93,42.27),
    ('difficulty menu',42.27,44.7),
    ('first-person spawn',44.7,51.97),
    ('first-person town',51.97,59),
    ('inventory',59,60.24),
]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference',type=Path,
                    default=Path('Benchmark/Recording 2026-11-28 072710.mp4'))
    ap.add_argument('--candidate',type=Path,default=Path('benchmark_reconstructed.mp4'))
    ap.add_argument('--output',type=Path,default=Path('benchmark_reconstruction/evaluation.json'))
    ap.add_argument('--step',type=int,default=1,help='evaluate every nth frame; 1 means all frames')
    args=ap.parse_args()
    r=cv2.VideoCapture(str(args.reference));c=cv2.VideoCapture(str(args.candidate))
    if not r.isOpened():raise RuntimeError(f'cannot read reference {args.reference}')
    if not c.isOpened():raise RuntimeError(f'cannot read candidate {args.candidate}')
    rmeta={'width':int(r.get(cv2.CAP_PROP_FRAME_WIDTH)),
           'height':int(r.get(cv2.CAP_PROP_FRAME_HEIGHT)),
           'fps':float(r.get(cv2.CAP_PROP_FPS)),
           'frames':int(r.get(cv2.CAP_PROP_FRAME_COUNT))}
    cmeta={'width':int(c.get(cv2.CAP_PROP_FRAME_WIDTH)),
           'height':int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)),
           'fps':float(c.get(cv2.CAP_PROP_FPS)),
           'frames':int(c.get(cv2.CAP_PROP_FRAME_COUNT))}
    if rmeta!=cmeta:raise RuntimeError(f'metadata mismatch: reference {rmeta}, candidate {cmeta}')
    stats=[]
    prev_r=prev_c=None
    for idx in range(rmeta['frames']):
        rr,rf=r.read();cr,cf=c.read()
        if not rr or not cr:raise RuntimeError(f'video failed reading frame {idx}')
        if idx%args.step:continue
        rf=cv2.resize(rf,(480,270),interpolation=cv2.INTER_AREA)
        cf=cv2.resize(cf,(480,270),interpolation=cv2.INTER_AREA)
        diff=(rf.astype(np.float32)-cf.astype(np.float32))
        mse=float(np.mean(diff*diff));mae=float(np.mean(np.abs(diff)))
        ss=float(ssim(rf,cf,channel_axis=2,data_range=255))
        e1=cv2.Canny(cv2.cvtColor(rf,cv2.COLOR_BGR2GRAY),60,140)
        e2=cv2.Canny(cv2.cvtColor(cf,cv2.COLOR_BGR2GRAY),60,140)
        dilation=cv2.dilate(e1,np.ones((3,3),np.uint8))
        dilation2=cv2.dilate(e2,np.ones((3,3),np.uint8))
        precision=float(np.sum((e2>0)&(dilation>0)) / max(1,np.sum(e2>0)))
        recall=float(np.sum((e1>0)&(dilation2>0)) / max(1,np.sum(e1>0)))
        edge_f1=2*precision*recall/(precision+recall+1e-12)
        move_r=move_c=None
        if prev_r is not None:
            move_r=float(np.mean(np.abs(rf.astype(np.float32)-prev_r)))
            move_c=float(np.mean(np.abs(cf.astype(np.float32)-prev_c)))
        stats.append({'frame':idx,'second':idx/30,'ssim':ss,'mse':mse,'mae':mae,
                      'edge_f1':edge_f1,'motion_reference':move_r,
                      'motion_reconstructed':move_c})
        prev_r=rf;prev_c=cf
        if idx%150==0:print(f'frame {idx}/{rmeta["frames"]}: SSIM {ss:.3f}',flush=True)
    rr=np.array([s['motion_reference'] for s in stats[1:]],float)
    cc=np.array([s['motion_reconstructed'] for s in stats[1:]],float)
    corr=float(np.corrcoef(rr,cc)[0,1]) if len(rr)>2 else None
    overall={
        'frame_count_evaluated':len(stats),
        'mean_ssim':float(np.mean([s['ssim'] for s in stats])),
        'mean_psnr_db':float(np.mean([10*math.log10(255**2/max(s['mse'],1e-9)) for s in stats])),
        'global_psnr_db':float(10*math.log10(255**2/np.mean([s['mse'] for s in stats]))),
        'mean_mse':float(np.mean([s['mse'] for s in stats])),
        'mean_absolute_error':float(np.mean([s['mae'] for s in stats])),
        'edge_f1_tol_1px_at_480p':float(np.mean([s['edge_f1'] for s in stats])),
        'temporal_motion_energy_pearson_r':corr,
    }
    shots=[]
    for name,a,b in SHOTS:
        sel=[s for s in stats if a<=s['second']<b]
        shots.append({'name':name,'from_second':a,'to_second':b,'frames':len(sel),
                      'mean_ssim':float(np.mean([s['ssim'] for s in sel])) if sel else None,
                      'mean_psnr_db':float(np.mean([10*math.log10(255**2/max(s['mse'],1e-9)) for s in sel])) if sel else None})
    result={'description': 'Full-video, frame-aligned 480x270 analysis only. No video frames are exported.',
            'reference':rmeta,'candidate':cmeta,'evaluated_every_nth_frame':args.step,
            'metrics':overall,'segments':shots}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(overall,indent=2))
    print(f'Wrote {args.output}')

if __name__=='__main__':main()
