"""Render driver: reconstructs every frame of the benchmark video and
encodes it to benchmark_reconstructed.mp4 (no audio, per request).

Usage:
  python render.py preview F1 F2 ...   # save PNGs for given frame indices
  python render.py full                # render all 1807 frames -> mp4
"""
import sys, os, subprocess, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.scenes import (BOUNDS, FPS, NF, SCENE_CACHE, PARAMS_DAY,
                           PARAMS_TEAL, get_static, frame_s1, frame_s2,
                           frame_s3, frame_s4, frame_s6)
from engine.scenes2 import get_static2, render_s5, render_s9, frame_s10, \
    frame_s11, frame_s7, frame_s8, frame_s12
from engine.scenes_base import render, cam_from_yaw_pitch, GY
from engine import overlay
from engine.pixelfont import draw_text_shadowed, text_width

SCENE_OBJ = {}
OUT = np.zeros((1080, 1920, 3), np.float32)

SUBS = [
    (0.00, 2.10, ["For years, people have joined Minecraft",
                  "servers claiming to be the deadliest"]),
    (2.20, 7.03, ["players. But what would happen if 100 of",
                  "the real deadliest Minecraft players"]),
    (7.37, 12.07, ["were all invited to the same server with",
                   "the goal to be the last player standing?"]),
    (12.40, 15.67, ["Where to survive, they'll have to create",
                    "some of the best traps ever seen in"]),
    (16.00, 20.60, ["Minecraft, build secure bases with their",
                    "trustworthy teammates, and race to craft"]),
    (20.93, 24.37, ["legendary weapons to help prove",
                    "themselves as the best players in the"]),
    (24.67, 28.53, ["world. Well, today I dropped 100 players",
                    "into this map for the deadliest"]),
    (28.87, 33.73, ["Minecraft Hunger Games of all time. This",
                    "was by far my hardest challenge yet and"]),
    (34.07, 37.83, ["turned out to be one of the craziest",
                    "stories I have ever been a part of. But"]),
    (38.13, 42.63, ["will I be the last one standing in my",
                    "third annual Hunger Games? Well, with"]),
    (42.93, 47.97, ["only one life, 3 years of preparation",
                    "was about to be put to the test."]),
    (48.13, 50.93, [">> Wait, wait. I'm ruining it.",
                    ">> Let's go."]),
    (51.27, 53.83, [">> Oh, this is what I've been waiting all",
                    "year for. stuff. Let's get stuff."]),
    (54.10, 57.53, [">> This is what we've all been waiting for.",
                    ">> What is this?"]),
    (57.60, 58.57, [">> Dead spawn.", ">> Where is the chest?"]),
    (58.60, 59.67, [">> Where is the chest?"]),
    (59.97, 60.23, [">> Where are the chest? Oh, they're in the",
                    "they're in the very middle."]),
]

SCENE_PARAMS = {
    1: PARAMS_TEAL,
    2: dict(PARAMS_DAY, sky_top=(0.42, 0.62, 0.60), sky_hor=(0.70, 0.82, 0.78)),
    3: PARAMS_DAY,
    4: dict(PARAMS_DAY, sky_top=(0.45, 0.62, 0.80), sky_hor=(0.72, 0.82, 0.90)),
    6: PARAMS_DAY,
    7: dict(PARAMS_DAY, clouds=0.8, cloud_scale=0.09),
    8: dict(PARAMS_DAY, ambient=0.80, sky_top=(0.40, 0.58, 0.78),
            sky_hor=(0.68, 0.78, 0.86)),
    10: PARAMS_DAY,
    11: PARAMS_DAY,
    12: dict(PARAMS_DAY, ambient=0.42, exposure=0.55, sky_hor=(0.2, 0.2, 0.22),
             sky_top=(0.15, 0.15, 0.18), clouds=0.0),
}

NAMETAGS = {
    6: [(96, GY + 4 + 1.95, 119, "Sword4000")],
    8: [(97.5, GY + 3.1, 118, "cohexion")],
    12: [(97, GY - 3 + 1.95, 118, "InProper")],
}


def scene_of(i):
    for idx in range(len(BOUNDS) - 1, 0, -1):
        if i >= BOUNDS[idx - 1]:
            return idx
    return 1


def get_obj(idx):
    if idx in SCENE_OBJ:
        return SCENE_OBJ[idx]
    if idx in (1, 2, 3, 4, 6):
        obj = get_static(idx)
    else:
        obj = get_static2(idx)
    SCENE_OBJ[idx] = obj
    return obj


SCRATCH = np.zeros((192, 72, 192), np.uint8)


def project(p, pos, yaw, pitch, fov):
    fwd, right, up = cam_from_yaw_pitch(yaw, pitch)
    v = np.array(p, float) - pos
    zc = float(np.dot(v, fwd))
    if zc <= 0.2:
        return None
    xc = float(np.dot(v, right))
    yc = float(np.dot(v, up))
    tf = np.tan(np.deg2rad(fov / 2))
    sx = 960 + (xc / zc) / tf / (1920 / 1080) * 960
    sy = 540 - (yc / zc) / tf * 540
    return sx, sy


def draw_held(img):
    """Blue crystalline held item, bottom-right (first-person scenes)."""
    import cv2
    pts_top = [(1560, 780), (1700, 850), (1560, 920), (1420, 850)]
    pts_left = [(1420, 850), (1560, 920), (1560, 1080), (1420, 1010)]
    pts_right = [(1700, 850), (1560, 920), (1560, 1080), (1700, 1010)]
    cv2.fillPoly(img, [np.array(pts_top)], (96, 128, 246))
    cv2.fillPoly(img, [np.array(pts_left)], (48, 70, 200))
    cv2.fillPoly(img, [np.array(pts_right)], (30, 44, 160))
    cv2.fillPoly(img, [np.array([(1560, 700), (1640, 740), (1560, 780), (1480, 740)])],
                 (140, 170, 255))


def render_frame(i):
    t = i / FPS
    idx = scene_of(i)
    if idx == 5:
        img = render_s5(t)
        cam = ((96, 40, 150), 0.0, 0.0)
        fov = 74
    elif idx == 9:
        img = render_s9(t)
        cam = ((96, 40, 150), 0.0, 0.0)
        fov = 74
    else:
        mb, w, camtrack, chars = get_obj(idx)
        camdef = camtrack.at(t)
        cam = camdef
        override = None
        if idx == 8:
            lt = t - 38.03
            override = (np.array([96 + 0.8 * np.sin(lt * 1.1),
                                  GY + 3.7 + 0.05 * np.sin(lt * 7.0),
                                  140 - 1.0 * smooth01(lt / 3.64)]),
                        np.deg2rad(180 + 5 * np.sin(lt * 0.8)),
                        np.deg2rad(-7 + 2 * np.sin(lt * 1.6)))
        elif idx == 10:
            override = frame_s10(i, t, SCRATCH, mb, camtrack, chars)
        elif idx == 11:
            override = frame_s11(i, t, SCRATCH, mb, camtrack, chars)
        if override is not None:
            cam = override
        SCRATCH[:] = w.g
        frame_fn = {1: frame_s1, 2: frame_s2, 3: frame_s3, 4: frame_s4,
                    6: frame_s6, 7: frame_s7, 8: frame_s8,
                    12: frame_s12}.get(idx)
        if frame_fn is not None:
            frame_fn(i, t, SCRATCH, mb, camtrack, chars)
        params = SCENE_PARAMS[idx]
        render(SCRATCH, SCRATCH, cam, mb.arrays(), params, OUT)
        img = (np.clip(OUT, 0, 1) * 255).astype(np.uint8)
    # ---------------- overlays
    for (t0, t1, lines) in SUBS:
        if t0 <= t < t1:
            overlay.draw_subtitles(img, lines)
            break
    if 44.43 <= t < 59.0:
        overlay.draw_chat(img, t, 44.43, 51.1)
        dim = 0.0
        overlay.draw_hotbar(img, dim=dim)
        overlay.draw_hearts(img, 1080 - 44 - 22)
        draw_held(img)
    elif t >= 59.0:
        overlay.draw_hotbar(img, dim=0.55)
        overlay.draw_hearts(img, 1080 - 44 - 22)
        overlay.draw_loot_gui(img)
    if idx in NAMETAGS:
        mb, w, camtrack, chars = get_obj(idx)
        camdef = camtrack.at(t)
        pos, yaw, pitch = camdef
        fov = SCENE_PARAMS[idx]['fov']
        for (px, py, pz, txt) in NAMETAGS[idx]:
            s = project((px, py, pz), pos, yaw, pitch, fov)
            if s:
                tw = text_width(txt, 2)
                draw_text_shadowed(img, int(s[0] - tw / 2), int(s[1] - 14), txt, 2,
                                   (235, 235, 235))
    if 41.63 <= t < 41.95:
        k = 1.0 - (t - 41.63) / 0.32
        img = overlay.white_flash(img, k)
    overlay.draw_chrome(img)
    return img


def smooth01(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


def main():
    mode = sys.argv[1]
    if mode == 'preview':
        frames = [int(a) for a in sys.argv[2:]]
        for i in frames:
            t0 = time.time()
            img = render_frame(i)
            import cv2
            cv2.imwrite(f'/home/user/Misc/bench_work/prev_{i:04d}.png',
                        img[:, :, ::-1])
            print(i, '%.2fs' % (time.time() - t0))
    elif mode == 'full':
        import cv2
        ff = '/home/user/Misc/.venv/bin/ffmpeg'
        cmd = [ff, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', '1920x1080', '-r', '30', '-i', '-',
               '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
               '-pix_fmt', 'yuv420p',
               '/home/user/Misc/benchmark_reconstructed.mp4']
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        from multiprocessing import Pool
        with Pool(2) as pool:
            for k, img in enumerate(pool.imap(render_frame, range(NF), chunksize=4)):
                proc.stdin.write(img.tobytes())
                if k % 150 == 0:
                    print(k, '%.1fs' % (time.time() - t0), flush=True)
        proc.stdin.close()
        proc.wait()
        print('done', time.time() - t0)


if __name__ == '__main__':
    main()