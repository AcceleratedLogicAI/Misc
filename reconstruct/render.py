"""Benchmark reconstruction renderer.

Renders 1807 frames (1920x1080 @ 30fps, 60.23s) fully procedurally and pipes
raw frames to ffmpeg -> benchmark_reconstructed.mp4 (no audio).
"""
import argparse, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers
from helpers import W, H, font, text_outline, draw_subtitle
import scenes_world as sw
import scenes_ui as ui

FFMPEG = "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "benchmark_reconstructed.mp4")
TOTAL = 1807

# ---------------------------------------------------------------- subtitle timeline (frame range, text)
SUBS = [
    (0,    68,   "For years, people have joined Minecraft servers claiming to be the deadliest"),
    (69,   210,  "players. But what would happen if 100 of the real deadliest Minecraft players"),
    (220,  360,  "were all invited to the same server with the goal to be the last player standing?"),
    (369,  470,  "Where to survive, they'll have to create some of the best traps ever seen in"),
    (480,  610,  "Minecraft, build secure bases with their trustworthy teammates, and race to craft"),
    (620,  730,  "weapons to help prove themselves as the best players in the legendary"),
    (740,  850,  "world. Well, today I dropped 100 players into this map for the deadliest"),
    (860,  1010, "Minecraft Hunger Games of all time. This was by far my hardest challenge yet and"),
    (1020, 1130, "turned out to be one of the craziest stories I have ever been a part of. But"),
    (1140, 1280, "will I be the last one standing in my third annual Hunger Games? Well, with"),
    (1290, 1440, "only one life, 3 years of preparation was about to be put to the test."),
    (1450, 1530, "Wait, wait. I'm ruining it. Let's go."),
    (1540, 1610, "Oh, this is what I've been waiting all year for. Let's get stuff."),
    (1620, 1720, "This is what we've all been waiting for. What is this?"),
    (1730, 1806, "Dead spawn. Where is the chest?"),
]

def subtitle_for(frame):
    for a, b, text in SUBS:
        if a <= frame <= b:
            return text
    return ""

# ---------------------------------------------------------------- timeline dispatch
def render_scene(frame):
    if frame < 100:   return sw.scene_open(frame), "open"
    if frame < 200:   return sw.scene_duel(frame), "open"
    if frame < 351:   return ui.scene_chest(frame), "chest"
    if frame < 477:   return sw.scene_treefight(frame), "treefight"
    if frame < 563:   return sw.scene_doorway(frame), "doorway"
    if frame < 655:   return sw.scene_crownfight(frame), "fight"
    if frame < 700:   return sw.scene_difficulty(frame), "diff"
    if frame < 908:   return ui.scene_map(frame), "map"
    if frame < 920:
        a = (frame - 908) / 12.0
        m = np.asarray(ui.scene_map(frame)).astype(np.float32)
        c = np.asarray(sw.scene_cornucopia(frame)).astype(np.float32)
        return Image.fromarray((m * (1 - a) + c * a).astype(np.uint8)), "blend"
    if frame < 1004:  return sw.scene_sword(frame), "sword"
    if frame < 1110:  return sw.scene_cornucopia(frame), "corn"
    if frame < 1300:  return sw.scene_plaza_fp(frame, run=False), "fp"
    if frame < 1430:  return ui.scene_loot(frame), "loot"
    if frame < 1520:  return ui.scene_go(frame), "go"
    if frame < 1700:  return sw.scene_plaza_fp(frame, run=True), "run"
    if frame < 1770:  return ui.scene_runners(frame), "runners"
    return ui.scene_end(frame), "end"

# ---------------------------------------------------------------- YouTube player chrome
def draw_chrome(img, frame):
    d = ImageDraw.Draw(img, "RGBA")
    is_end = frame >= 1770
    # top scrim
    for y in range(0, 74):
        a = int(105 * (1 - y / 74))
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    # title (top-left)
    if not is_end:
        d.text((30, 26), "100 Players Simulate Minecraft's Deadliest Hunger Games!",
               font=font(27), fill=(255, 255, 255, 235))
    # top-right icons: clock + share
    d.ellipse([1772, 18, 1802, 48], outline=(255, 255, 255, 220), width=3)
    d.line([(1787, 26), (1787, 34), (1794, 38)], fill=(255, 255, 255, 220), width=2)
    d.polygon([(1846, 34), (1870, 24), (1870, 44)], outline=(255, 255, 255, 220))
    d.line([(1852, 33), (1880, 16)], fill=(255, 255, 255, 220), width=3)
    d.line([(1858, 33), (1886, 20)], fill=(255, 255, 255, 220), width=3)
    # bottom scrim
    for y in range(H - 78, H):
        a = int(140 * ((y - (H - 78)) / 78) ** 1.6)
        d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
    # progress line + red fill
    y_line = H - 79
    total_s = 2 * 3600 + 36 * 60 + 10
    cur_s = 2 + frame / 30.0
    frac = cur_s / total_s
    knob_x = int(W * frac)
    d.rectangle([0, y_line - 2, W, y_line + 2], fill=(90, 90, 90, 200))
    if knob_x > 0:
        d.rectangle([0, y_line - 2, knob_x, y_line + 2], fill=(255, 0, 0, 255))
        d.ellipse([knob_x - 7, y_line - 7, knob_x + 7, y_line + 7], fill=(255, 0, 0))
    # bottom-left controls
    d.rectangle([26, H - 46, 34, H - 18], fill=(255, 255, 255, 235))
    d.rectangle([42, H - 46, 50, H - 18], fill=(255, 255, 255, 235))
    d.polygon([(70, H - 38), (82, H - 38), (96, H - 50), (96, H - 14), (82, H - 26), (70, H - 26)], fill=(255, 255, 255, 235))
    d.arc([100, H - 44, 122, H - 20], start=-55, end=55, fill=(255, 255, 255, 235), width=3)
    d.arc([108, H - 50, 134, H - 14], start=-55, end=55, fill=(255, 255, 255, 235), width=3)
    tsec = int(cur_s)
    time_text = f"{tsec // 60}:{tsec % 60:02d} / 2:36:10"
    d.text((140, H - 42), time_text, font=font(21, bold=False), fill=(255, 255, 255, 235))
    # bottom-right: CC, settings gear, fullscreen corners
    d.rounded_rectangle([1688, H - 44, 1732, H - 18], radius=4, outline=(255, 255, 255, 235), width=2)
    d.text((1697, H - 43), "CC", font=font(17), fill=(255, 255, 255, 235))
    gx, gy, gr = 1788, H - 31, 11
    d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], outline=(255, 255, 255, 235), width=3)
    d.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], outline=(255, 255, 255, 235), width=2)
    fx = W - 34
    for sx, sy, dx, dy in [(fx - 14, H - 46, 12, 12), (fx + 2, H - 46, -12, 12),
                            (fx - 14, H - 16, 12, -12), (fx + 2, H - 16, -12, -12)]:
        d.line([(sx, sy), (sx + dx, sy), (sx + dx, sy + dy)], fill=(255, 255, 255, 235), width=3)

# ---------------------------------------------------------------- gameplay HUD (first-person scenes)
_GAME_KINDS = {"fp", "loot", "go", "run", "runners"}

def draw_gameplay_hud(img, frame, kind):
    d = ImageDraw.Draw(img, "RGBA")
    ui.draw_hearts(d, 960, 946, hearts=10)
    # hunger drumsticks right of hearts
    for i in range(10):
        x = 1160 + i * 42
        col = (190, 130, 60) if i < 8 else (60, 45, 25)
        d.ellipse([x, 952, x + 22, 968], fill=col)
    ui.draw_hotbar(d, img, selected=4, y=1004)
    swing = frame * 0.45 if kind in ("run", "runners") else frame * 0.22
    ui.draw_blue_arm(img, swing)
    d = ImageDraw.Draw(img, "RGBA")
    ui.draw_crosshair(d)
    if kind in ("fp", "go", "run"):
        if frame >= 1430:
            lines = [("Broadcast", "PvP in 60 Seconds!", (255, 255, 85)),
                     ("conexion", "LET'S GOOO", (255, 85, 85))]
        else:
            lines = ui.CHAT
        ui.draw_chat(d, lines)
    if 1730 <= frame < 1770:
        ui.draw_item_name(d, "Sweet Berries", y=972)
    elif kind == "go" and frame >= 1500:
        ui.draw_item_name(d, "Stone Sword", y=972)

# ---------------------------------------------------------------- main render
def build_frame(frame):
    img, kind = render_scene(frame)
    arr = np.asarray(img).astype(np.float32)
    # vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d2 = np.sqrt(((xx - W / 2) / (W * 0.66)) ** 2 + ((yy - H / 2) / (H * 0.66)) ** 2)
    f = 1 - 0.30 * np.clip(d2 - 0.62, 0, None) ** 1.5
    arr *= f[..., None]
    # subtle grain
    rng = np.random.default_rng(frame * 7 + 13)
    arr += rng.normal(0, 2.0, arr.shape[:2])[..., None]
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    if kind in _GAME_KINDS:
        draw_gameplay_hud(img, frame, kind)
    draw_chrome(img, frame)
    # subtitles on top
    draw_subtitle(img, subtitle_for(frame), box_y=888, fontsize=44)
    return np.asarray(img)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=int, nargs="*", default=None, help="render given frames to /tmp/still_F.png and exit")
    ap.add_argument("--range", type=int, nargs=2, default=None, help="render only frames [a,b)")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    if args.still is not None:
        for f in args.still:
            t0 = time.time()
            arr = build_frame(f)
            Image.fromarray(arr).save(f"/tmp/still_{f:04d}.png")
            print(f"still {f}: {time.time() - t0:.2f}s")
        return

    a, b = (args.range if args.range else (0, TOTAL))
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
           "-s", f"{W}x{H}", "-r", "30", "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "17",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
           args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    try:
        for frame in range(a, b):
            arr = build_frame(frame)
            proc.stdin.write(arr.tobytes())
            if frame % 100 == 0:
                el = time.time() - t0
                print(f"frame {frame}  {el:.1f}s  ({(frame - a + 1) / max(el, 1e-6):.1f} fps)", flush=True)
        proc.stdin.close()
        proc.wait()
    except BrokenPipeError:
        print("ffmpeg died", flush=True)
        sys.exit(1)
    print(f"done in {time.time() - t0:.1f}s -> {args.out}")

if __name__ == "__main__":
    main()
