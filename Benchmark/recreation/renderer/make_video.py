"""
make_video.py -- renders the recreation.

  python3 make_video.py stills            # key stills, fast
  python3 make_video.py video [start] [end]   # full film (1920x1080 @30)

Each frame: build/select scene -> raytrace -> bloom/grade -> captions + HUD
-> PNG in out/frames, then ffmpeg muxes with the synthesized soundtrack.
"""
import os
import sys
import math
import time
import json
import subprocess
import numpy as np
from PIL import Image
import voxelcore as vc
import overlay as ov
import shots

FPS = 24
DUR = 60.0
OUTDIR = 'out/frames'

# ---------------------------------------------------------------------------
#  narration (recreated script)
# ---------------------------------------------------------------------------
CAPTIONS = [
    (0.35, 3.05, "For years, players have wandered Minecraft's deadliest servers"),
    (3.15, 5.55, "claiming the title of most feared survivor alive"),
    (5.85, 8.55, "but no one had ever gathered the hundred deadliest in one world"),
    (8.65, 11.45, "every competitor hand-picked, every alliance already fragile"),
    (11.55, 14.15, "to survive this, you have to build traps nobody sees coming"),
    (14.25, 16.55, "guard a base with teammates you would trust with your life"),
    (16.65, 19.15, "and race to craft the best gear before anyone else"),
    (19.25, 21.85, "every player here arrived convinced they were the best on the planet"),
    (21.95, 24.55, "so this time I gathered all hundred of them myself for one hunger games"),
    (24.75, 27.45, "one world, four landmarks, one cornucopia at its heart"),
    (27.55, 29.95, "and this was going to be my hardest challenge yet"),
    (30.15, 32.85, "but the story that unfolded turned into the craziest week of my life"),
    (33.05, 35.65, "so would I be the last one standing in my third annual games"),
    (35.85, 38.35, "with one life, three years of preparation and nothing left to lose"),
    (38.65, 41.25, "the third annual hunger games were officially underway"),
    (41.45, 44.15, "and the first chest I found was a dead spawn"),
    (44.35, 47.35, "still, every rush is worth it when the loot is this good"),
    (47.65, 50.55, "somewhere out there a hundred players are already hunting"),
    (50.75, 53.55, "so keep your eyes up and your sword closer"),
    (53.75, 56.15, "because in this game there is only one way out"),
    (56.35, 59.60, "and it is going to be an absolute bloodbath"),
]

CHAT = [
    (33.6, [("Rusher joined the game", (255, 255, 60)), ("<Scarlet_IX> good luck everyone", (255, 255, 255))]),
    (38.8, [("[SERVER] The 3rd Annual Hunger Games have officially begun!", (85, 255, 85))]),
    (40.2, [(">> Wait, wait. I'm ruining it.", (235, 235, 235))]),
    (41.3, [(">> Let's go.", (235, 235, 235))]),
    (43.0, [(">> Dead spawn.", (235, 235, 235)), (">> Where is the chest?", (235, 235, 235))]),
    (46.5, [(">> This is what we've all been waiting for.", (235, 235, 235))]),
    (48.0, [("<DemonKing> 12 kills. no mercy.", (255, 120, 120))]),
    (50.5, [("[SERVER] 37 players eliminated", (85, 255, 85))]),
    (53.0, [("<TheGolem> who took my chest", (255, 255, 255))]),
    (55.5, [("[SERVER] 62 players eliminated", (85, 255, 85)),
            ("<PurpleMage> come and find out", (190, 150, 255))]),
]


def caption_at(t):
    for a, b, txt in CAPTIONS:
        if a <= t <= b:
            return txt
    return None


def chat_at(t):
    """chat lines visible at time t: each block lives ~4.5s"""
    out = []
    for t0, lines in CHAT:
        if t0 <= t <= t0 + 4.6:
            frac = 1.0 if t < t0 + 3.6 else max(0.0, (t0 + 4.6 - t) / 1.0)
            out.append((lines, frac))
    return out


# ---------------------------------------------------------------------------
#  timeline: which shot at time t
# ---------------------------------------------------------------------------
SEGMENTS = [
    (0.0, 5.5, shots.shot_glade),
    (5.5, 11.5, shots.shot_arena),
    (11.5, 16.5, shots.shot_alley),
    (16.5, 21.0, shots.shot_corridor),
    (21.0, 25.0, shots.shot_close),
    (25.0, 30.0, shots.shot_map),
    (30.0, 35.5, shots.shot_castle),
    (35.5, 38.5, shots.shot_podium),
    (38.5, 46.0, shots.shot_gameplay_1),
    (46.0, 52.5, shots.shot_gameplay_2),
    (52.5, 56.5, shots.shot_gameplay_3),
    (56.5, 60.0, shots.shot_gameplay_4),
]


def segment_at(t):
    for i, (a, b, fn) in enumerate(SEGMENTS):
        if a <= t < b:
            return i, fn
    return len(SEGMENTS) - 1, SEGMENTS[-1][2]


def is_gameplay(idx):
    return idx >= 8


# ---------------------------------------------------------------------------
#  frame render
# ---------------------------------------------------------------------------
def render_frame(t, W, H, ss=1):
    idx, fn = segment_at(t)
    sc, cam = fn(t)
    w, h = W * ss, H * ss
    img = sc.render(cam['eye'], cam['target'], w, h, fov_deg=cam['fov'], want_depth=True)
    cam_ss = dict(cam)
    # camera params are resolution independent; depth buffer matches w,h
    disp = ov.to_display(img)
    pil = Image.fromarray(disp)
    if ss > 1:
        pil = pil.resize((W, H), Image.LANCZOS)
        # depth must be resampled for label compositing
        dep = getattr(sc, 'depth', None)
        if dep is not None:
            sc.depth = np.asarray(Image.fromarray(dep.astype(np.float32), mode='F').resize(
                (W, H), Image.NEAREST))
    # ---- shot specific 2D ----
    ctx = dict(scene=sc, cam=cam, seg=idx)
    if idx == 5:
        pil = shots.map_overlay(t, pil, W, H, ctx)
    # ---- game HUD ----
    if is_gameplay(idx):
        pil = ov.draw_crosshair(pil, W, H)
        sel = 0 if idx in (8, 9) else (1 if idx == 10 else 0)
        items = [('sword_big', None), ('apple', None), ('block', None), ('pickaxe', None)]
        if idx == 9:
            items = [('sword_big', None), ('apple', None), ('block', None)]
        pil = ov.draw_status(pil, W, H, hearts=7 + (idx % 3), hunger=8, xp=0.35 + 0.1 * idx % 1.0,
                             level=3)
        pil = ov.draw_hotbar(pil, W, H, selected=sel, items=items)
    for lines, frac in chat_at(t):
        pil = ov.draw_chat(pil, W, H, lines, fade=frac)
    if 38.5 <= t <= 41.4:
        if t < 39.9:
            pil = ov.draw_actionbar(pil, W, H, "Go")
        else:
            pil = ov.draw_timer(pil, W, H, max(0.0, 2 * 60 + 20 - (t - 39.9)))
    if idx == 10 and t > 53.9:
        pil = ov.draw_chest_gui(pil, W, H, s=1.0)
    # ---- narration captions ----
    cap = caption_at(t)
    if cap:
        pil = ov.draw_caption(pil, cap, W, H)
    # ---- title (only while the youtube UI is "visible") ----
    if t < 2.4 or t > 58.6:
        pil = ov.draw_title(pil, "100 Players Simulate Minecraft's Deadliest Hunger Games!", W, H)
    # ---- transitions ----
    if t < 0.45:
        pil = ov.draw_fade(pil, 1.0 - t / 0.45)
    if 16.4 < t < 16.6:
        pil = ov.draw_black(pil, 0.55 * (1 - abs(t - 16.5) / 0.1))
    if 24.95 < t < 25.05:
        pil = ov.draw_black(pil, 0.4 * (1 - abs(t - 25.0) / 0.05))
    if t > 59.1:
        pil = ov.draw_black(pil, min(1.0, (t - 59.1) / 0.6))
    return pil, idx


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'stills'
    os.makedirs(OUTDIR, exist_ok=True)
    if mode == 'stills':
        os.makedirs('stills', exist_ok=True)
        for t in [1.0, 4.0, 7.0, 10.0, 13.0, 15.0, 18.0, 20.0, 22.5, 24.0, 26.0, 29.0,
                  31.0, 34.0, 36.5, 38.0, 40.0, 44.0, 50.0, 54.8, 58.0]:
            t0 = time.time()
            pil, idx = render_frame(t, 960, 540)
            pil.save('stills/t%05.1f.jpg' % t, quality=88)
            print("still t=%.1f seg=%d %.2fs" % (t, idx, time.time() - t0), flush=True)
        return
    # video
    start = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    end = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
    W, H = 1280, 720
    SS = int(os.environ.get('SS', '1'))
    f0 = int(round(start * FPS))
    f1 = int(round(end * FPS))
    t_start = time.time()
    for fi in range(f0, f1):
        path = os.path.join(OUTDIR, 'f%05d.jpg' % fi)
        if os.path.exists(path):
            continue
        t = fi / FPS
        pil, idx = render_frame(t, W, H, ss=SS)
        pil.save(path, quality=93)
        if fi % 20 == 0:
            el = time.time() - t_start
            done = fi - f0 + 1
            eta = el / done * (f1 - fi)
            print("frame %d/%d seg=%d  %.1fs elapsed  eta %.0fs" % (fi, f1, idx, el, eta),
                  flush=True)
    print("frames done in %.0fs" % (time.time() - t_start))


if __name__ == '__main__':
    main()
