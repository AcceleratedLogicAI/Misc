#!/usr/bin/env python3
"""Compositor: render every frame f_0000..f_1806 -> 1920x1080 PNG."""
import sys, os, math, time
sys.path.insert(0, '/home/user/Misc/reconstruction/scripts')
import numpy as np
from PIL import Image, ImageFilter
import vox, post, overlays
import shot_village, shot_jungle, shot_doorway, shot_farm, shot_bazaar, shot_map
import shot_aerial, shot_pedestal, shot_countdown, shot_run, shot_forest, shot_chest

W, H = 1280, 720
OUT = '/home/user/Misc/reconstruction/output/frames'
TMP = '/tmp/recon'
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
RGB = TMP + '/f.rgb'

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)

def scene_img(builder, t, seed):
    s = vox.Scene()
    builder.build(t, s)
    depth_out = s.render_raw(W, H, RGB)
    return post.post_frame(RGB, depth_out, W, H, style='vanilla', seed=seed)

def to720(img):
    if img.shape[0] == H: return img
    im = Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return np.asarray(im).astype(np.float32)/255.0

def black_frame():
    return np.zeros((H, W, 3), np.float32)

def dimmed(img, factor=0.38, blue=1.0):
    out = img*factor
    out[:,:,2] = np.clip(out[:,:,2]*1.25 + 0.008, 0, 1)
    return out

def render_frame(f):
    t = f/30.0
    seed = 1000 + f*7

    # ---------- base scene ----------
    if f < 351:
        base = scene_img(shot_village, t, seed)
    elif f < 477:
        base = scene_img(shot_jungle, t, seed)
    elif f < 513:
        base = scene_img(shot_doorway, t, seed)
    elif f < 533:  # fade to black
        a = smooth(513, 533, f)
        base = scene_img(shot_doorway, t, seed)*(1-a)
    elif f < 563:
        base = black_frame()
    elif f < 575:  # fade in from black
        a = smooth(563, 575, f)
        base = scene_img(shot_farm, t, seed)*a
    elif f < 607:
        base = scene_img(shot_farm, t, seed)
    elif f < 754:
        base = scene_img(shot_bazaar, t, seed)
    elif f < 901:
        base = to720(shot_map.render(min(t, 30.0), W, H))
    elif f < 926:  # crossfade map -> pedestal
        a = smooth(901, 926, f)
        m = to720(shot_map.render(min(t, 30.8), W, H))
        p = scene_img(shot_pedestal, t, seed)
        base = m*(1-a) + p*a
    elif f < 1004:
        base = scene_img(shot_pedestal, t, seed)
    elif f < 1141:
        base = scene_img(shot_aerial, t, seed)
    elif f < 1250:
        base = scene_img(shot_forest, t, seed)
    elif f < 1348:
        # difficulty splash: blurred TP town behind
        im = scene_img(shot_countdown, t, seed)
        im = overlays.draw_shoulder(im, t)
        im = np.asarray(Image.fromarray((im*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))).astype(np.float32)/255.0
        base = dimmed(im, 0.72)
    elif f < 1527:
        base = scene_img(shot_countdown, t, seed)
    elif f < 1770:
        base = scene_img(shot_run, t, seed)
    else:
        base = scene_img(shot_chest, t, seed)
        base = dimmed(base, 0.42)

    # ---------- world holograms / in-world items (720p space) ----------
    img = base
    # upscale to 1920x1080 for crisp overlays
    im1080 = Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS)
    img = np.asarray(im1080).astype(np.float32)/255.0

    # ---------- HUD (1080p space) ----------
    img = overlays.draw_topright(img)
    if 1141 <= f < 1240:
        img = overlays.draw_fpsword(img, t)
        img = overlays.draw_nametag(img, 'connexion', 0.44, 0.305, (255,255,255), 15)
    elif 1240 <= f < 1250:
        img = overlays.draw_fpapple(img, t)
        img = overlays.draw_nametag(img, 'connexion', 0.44, 0.30, (255,255,255), 15)
    in_game = (1141 <= f < 1250) or (1348 <= f < 1770)
    if in_game:
        img = overlays.draw_crosshair(img)
        img = overlays.draw_hearts_hunger(img, hearts=10, hunger=8)
    if 1240 <= f < 1250:
        img = overlays.draw_golden_apple_label(img)
    if (1200 <= f < 1250) or (1348 <= f < 1770):
        img = overlays.draw_mic(img)
    if 1348 <= f < 1770:
        img = overlays.draw_shoulder(img, t)
        img = overlays.draw_hotbar(img, selected=8)
    if 1308 <= f < 1770:
        chat_img = overlays.draw_chat(img, f)
        if 1250 <= f < 1348:  # splash: chat barely visible through blur dim
            img = np.clip(img*0.45 + chat_img*0.55, 0, 1)
        else:
            img = chat_img
    img = overlays.draw_hologram(img, f, t)

    # ---------- captions (always, undimmed) ----------
    img = overlays.draw_caption(img, f)

    # ---------- GUI layer ----------
    if 1250 <= f < 1348:
        img = overlays.draw_difficulty(img, f)
        u = smooth(1250, 1276, f)
        cx = 0.70 + (0.488-0.70)*u
        cy = 0.67 + (0.515-0.67)*u
        scale = 1.28 if f in (1276, 1277, 1299, 1300, 1329, 1330) else 1.0
        img = overlays.draw_cursor(img, cx, cy, scale)
    if f >= 1770:
        img = overlays.draw_cobwebs(img, 0.75)
        img = overlays.draw_nametag(img, 'InProper', 0.878, 0.225, (188, 68, 44), 17)
        img = overlays.draw_chestgui(img, f)
        if f >= 1785:
            img = overlays.draw_tooltip(img)
        img = overlays.draw_chrome(img, t)
        # cursor: starts top-right, drifts to top-center by f1800
        u = smooth(1770, 1802, f)
        img = overlays.draw_cursor(img, 0.79 + (0.488-0.79)*u, 0.028 + 0.03*u, 1.0)
    elif f < 351 or f < 1141:  # non-GUI frames still get captions+topright only
        pass

    # topright icons must be over GUI? reference shows them above chest GUI too; draw again for f>=1770
    if f >= 1770:
        img = overlays.draw_topright(img)

    out = OUT + f'/f_{f:04d}.png'
    Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save(out, optimize=True)
    return out

def main():
    f0 = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    f1 = int(sys.argv[2]) if len(sys.argv) > 2 else 1806
    for f in range(f0, f1+1):
        t0 = time.time()
        render_frame(f)
        if f % 30 == 0:
            print(f'f_{f:04d} {time.time()-t0:.2f}s', flush=True)
    print('DONE', f0, f1)

if __name__ == '__main__':
    main()
