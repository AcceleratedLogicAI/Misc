"""Render benchmark_reconstructed.mp4 from scratch (no original frames used)."""
import math
import sys
import time
import numpy as np
from PIL import Image, ImageDraw
import gfx
import overlays
import scenes

FPS = 30
DURATION = 60.23
N_FRAMES = int(round(DURATION * FPS))  # 1807

def scene_for(t):
    if t < 11.70: return scenes.s01(t), "s1"
    if t < 15.90: return scenes.s02(t), "s2"
    if t < 17.20: return scenes.s03(t), "s3"
    if t < 17.75: return scenes.s03(17.19), "s3flash"   # white flash peak handled below
    if t < 18.77: return scenes.s04(t), "s4"
    if t < 20.23: return scenes.s05(t), "s5"
    if t < 25.15: return scenes.s06(t), "s6"
    if t < 26.00: return scenes.s07(t), "planks"
    if t < 30.30: return scenes.s08(t), "map"
    if t < 33.47: return scenes.s09(t), "pedestal"
    if t < 38.00: return scenes.s10(t), "aerial"
    if t < 42.20: return scenes.s11(t), "fpfight"
    if t < 43.13: return scenes.s11(min(t, 42.19)), "diff_easy"
    if t < 44.40: return scenes.s14(min(max(t, 44.4), 44.41)) if False else scenes.s13_field(), "diff_hardcore"
    if t < 50.90: return scenes.s14(t), "field"
    if t < 51.93: return scenes.s14(t), "go"
    if t < 59.00: return scenes.s15(t) if t >= 51.93 else scenes.s14(t), "sprint"
    return scenes.s17(t), "chest"

scenes.s13_field = lambda: scenes.s14(44.4)  # blurred backdrop for Hardcore popup

def gameplay_hud(canvas, key, t):
    if key in ("fpfight",):
        overlays.draw_hearts_hunger_armor(canvas, armor=True, hearts=10, hunger=10)
        overlays.draw_hotbar(canvas, selected=8)
        overlays.draw_mic(canvas, speaking=t > 39.8)
        overlays.draw_voice_pin(canvas)
    elif key in ("field", "go"):
        overlays.draw_hearts_hunger_armor(canvas, armor=False, hearts=10, hunger=10)
        overlays.draw_hotbar(canvas, selected=8)
        overlays.draw_mic(canvas, speaking=True)
        overlays.draw_voice_pin(canvas)
        overlays.draw_crosshair(canvas)
        overlays.draw_chat(canvas, t - 44.4)
    elif key == "sprint":
        if t < 51.93:
            overlays.draw_hearts_hunger_armor(canvas, armor=False, hearts=10, hunger=10)
            overlays.draw_hotbar(canvas, selected=8)
        overlays.draw_chat(canvas, t - 44.4)
        overlays.draw_mic(canvas, speaking=True)
        overlays.draw_voice_pin(canvas)
    elif key == "diff_easy" or key == "diff_hardcore":
        pass  # blurred under popup
    elif key == "chest":
        pass

def caption_y_shift(key):
    return 715 if key == "chest" else 1014

def render_frame(t):
    canvas, key = scene_for(t)
    canvas = canvas.convert("RGBA")

    # full-white flash transition 17.1 - 17.75
    white = 0.0
    if 17.10 < t < 17.75:
        white = math.sin(math.pi * (t - 17.10) / 0.65) ** 1.4
    # bright flash into map
    if 25.95 < t < 26.30:
        white = max(white, math.sin(math.pi * (t - 25.95) / 0.35) ** 1.6 * 0.9)

    gameplay_hud(canvas, key, t)

    # Go text over field / third person
    if key == "go":
        scenes.draw_big_go(canvas, t, y=0.435, size=150)
    if key == "sprint":
        scenes.draw_big_go(canvas, t, y=0.36, size=130)

    # difficulty popups (blur whole frame incl HUD)
    if key == "diff_easy":
        overlays.draw_difficulty(canvas, "Easy", (85, 255, 85, 255), t, blur_strength=16)
    elif key == "diff_hardcore":
        overlays.draw_difficulty(canvas, "Hardcore", (255, 40, 40, 255), t, blur_strength=16)

    # chest extras
    if key == "chest":
        overlays.draw_sweet_berries_label(canvas)

    if key == "fpfight":
        if t > 40.0:
            overlays.draw_golden_apple_label(canvas)

    if white > 0:
        scenes.screen_flash(canvas, white)

    # captions (drawn crisp on top)
    if key == "chest":
        # caption higher up like reference
        _orig = overlays.draw_caption
        dr_lines = overlays.caption_for(t)
        if dr_lines:
            img_rgb = canvas
            dr = ImageDraw.Draw(img_rgb, "RGBA")
            f = gfx.font(30, False)
            x = 402
            y = 640
            for ln in dr_lines:
                bb = dr.textbbox((0, 0), ln, font=f)
                dr.rectangle([x, y, x + (bb[2] - bb[0]) + 22, y + 42], fill=(8, 8, 8, 178))
                dr.text((x + 11, y + 5), ln, font=f, fill=(255, 255, 255, 255))
                y += 47
    else:
        overlays.draw_caption(canvas, t)

    # YouTube chrome always on top
    overlays.draw_chrome(canvas, t)

    # composite overlay alpha correctly before dropping alpha
    bg = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    canvas = Image.alpha_composite(bg, canvas)
    return canvas.convert("RGB")

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Misc/work/benchmark_reconstructed.mp4"
    import imageio_ffmpeg
    ffexe = imageio_ffmpeg.get_ffmpeg_exe()
    import subprocess
    cmd = [ffexe, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{gfx.W}x{gfx.H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", out_path]
    errlog = open("/home/user/Misc/work/ffmpeg_encode.log", "wb")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errlog)
    t0 = time.time()
    for i in range(N_FRAMES):
        t = i / FPS
        frame = render_frame(t)
        proc.stdin.write(frame.tobytes())
        if i % 60 == 0:
            el = time.time() - t0
            eta = el / (i + 1) * (N_FRAMES - i)
            print(f"frame {i}/{N_FRAMES}  t={t:.2f}s  elapsed={el:.0f}s eta={eta:.0f}s", flush=True)
    proc.stdin.close()
    proc.wait()
    errlog.close()
    print("done", out_path, proc.returncode)
    sys.exit(proc.returncode)

if __name__ == "__main__":
    main()
