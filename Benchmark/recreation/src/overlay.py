#!/usr/bin/env python3
"""
overlay.py -- composites the 2D layer of the recreation:
YouTube player chrome, burned-in captions, Minecraft HUD (hotbar, hearts,
hunger, XP), tab list, chat log, the "Difficulty: Easy / Hardcore" card,
the Hunger Games banner and the chest GUI.

usage: overlay.py <raw_video> <out_video> <audio.wav>
"""
import subprocess, sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FPS = 30
DUR = 60.23
FF = os.environ.get("FFMPEG", "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2")
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# ---------------------------------------------------------------- captions
import timing as _timing

_W = _timing.windows()
_NARR = [
    (_W[0][0], _W[0][1], ["For years, people have joined Minecraft",
                  "servers claiming to be the deadliest"]),
    (_W[1][0], _W[1][1], ["players. But what would happen if 100 of",
                  "the real deadliest Minecraft players"]),
    (_W[2][0], _W[2][1], ["were all invited to the same server with",
                   "the goal to be the last player standing?"]),
    (_W[3][0], _W[3][1], ["Where to survive, they'll have to create",
                    "some of the best traps ever seen in"]),
    (_W[4][0], _W[4][1], ["Minecraft, build secure bases with their",
                    "trustworthy teammates, and race to craft"]),
    (_W[5][0], _W[5][1], ["legendary weapons to help prove",
                    "themselves as the best players in the"]),
    (_W[6][0], _W[6][1], ["world. Well, today I dropped 100 players",
                    "into this map for the deadliest"]),
    (_W[7][0], _W[7][1], ["Minecraft Hunger Games of all time. This",
                    "was by far my hardest challenge yet and"]),
    (_W[8][0], _W[8][1], ["turned out to be one of the craziest",
                    "stories I have ever been a part of. But"]),
    (_W[9][0], _W[9][1], ["will I be the last one standing in my",
                    "third annual Hunger Games? Well, with"]),
    (_W[10][0], _W[10][1], ["only one life, 3 years of preparation",
                    "was about to be put to the test."]),
]

# chat-style ad-lib captions that close the clip
CAPTIONS = _NARR + [
    (45.40, 48.80, [">> Wait, wait. I'm ruining it.", ">> Let's go."]),
    (48.80, 52.30, [">> Oh, this is what I've been waiting all",
                    "year for. stuff. Let's get stuff."]),
    (52.40, 56.20, [">> This is what we've all been waiting for.",
                    ">> What is this?"]),
    (56.30, 60.10, [">> Dead spawn.", ">> Where is the chest?"]),
]

PLAYER_TITLE = "100 Players Simitate Minecraft's Deadliest Hunger Games"
CHAT_LOG = [
    (45.40, ">> Wait, wait. I'm ruining it."),
    (46.30, ">> Let's go."),
    (48.90, ">> Oh, this is what I've been waiting all"),
    (49.55, "year for. stuff. Let's get stuff."),
    (52.50, ">> This is what we've all been waiting for."),
    (53.35, ">> What is this?"),
    (56.40, ">> Dead spawn."),
    (57.20, ">> Where is the chest?"),
]

GAMEPLAY0, GAMEPLAY1 = 38.0, 60.23
CHROME_START = (0.0, 2.7)
CHROME_END = (58.4, 60.23)

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


_cap_cache = {}


def caption_image(lines):
    key = tuple(lines)
    if key in _cap_cache:
        return _cap_cache[key]
    f = font(FONT_B, 46)
    # measure
    widths = [f.getbbox(t)[2] - f.getbbox(t)[0] for t in lines]
    tw = max(widths)
    lh = 56
    img = Image.new("RGBA", (tw + 80, lh * len(lines) + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = 20
    for t in lines:
        bb = f.getbbox(t)
        x = (img.width - (bb[2] - bb[0])) // 2 - bb[0]
        d.text((x, y), t, font=f, fill=(255, 255, 255, 255),
               stroke_width=6, stroke_fill=(0, 0, 0, 235))
        y += lh
    _cap_cache[key] = img
    return img


# ---------------------------------------------------------------- chrome
def build_chrome(progress_frac, time_label):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # top scrim
    for i in range(96):
        a = int(150 * (1 - i / 96.0) ** 2)
        d.rectangle([0, i, W, i + 1], fill=(0, 0, 0, a))
    # bottom scrim
    for i in range(150):
        a = int(190 * (i / 150.0) ** 1.6)
        d.rectangle([0, H - 150 + i, W, H - 150 + i + 1], fill=(0, 0, 0, a))
    # title
    ft = font(FONT_R, 27)
    d.text((20, 14), PLAYER_TITLE, font=ft, fill=(255, 255, 255, 245))
    # top right icons: share + clock
    cx, cy = W - 46, 40
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], outline=(255, 255, 255, 190), width=2)
    d.polygon([(cx - 2, cy + 7), (cx + 9, cy - 8), (cx + 2, cy - 8), (cx + 2, cy + 3)],
              fill=(255, 255, 255, 220))
    cx2 = W - 96
    d.ellipse([cx2 - 15, cy - 15, cx2 + 15, cy + 15], outline=(255, 255, 255, 160), width=2)
    d.line([cx2, cy - 7, cx2, cy], fill=(255, 255, 255, 200), width=2)
    d.line([cx2, cy, cx2 + 6, cy + 2], fill=(255, 255, 255, 200), width=2)
    # progress bar
    py = H - 6
    d.rectangle([0, py, W, H], fill=(255, 255, 255, 60))
    played = int(W * max(0.0, min(1.0, progress_frac)))
    d.rectangle([0, py, max(3, played), H], fill=(255, 0, 0, 255))
    d.ellipse([max(0, played - 7), py - 3, max(14, played + 7), py + 9], fill=(255, 0, 0, 255))
    # controls
    by = H - 52
    # play triangle (paused state look, like the reference frame)
    d.polygon([(34, by - 12), (34, by + 12), (54, by)], fill=(255, 255, 255, 240))
    # volume
    d.polygon([(90, by - 6), (98, by - 6), (106, by - 13), (106, by + 13), (98, by + 6), (90, by + 6)],
              fill=(255, 255, 255, 230))
    d.arc([104, by - 12, 122, by + 12], -60, 60, fill=(255, 255, 255, 210), width=2)
    # time
    ft2 = font(FONT_R, 24)
    d.text((140, by - 12), time_label, font=ft2, fill=(255, 255, 255, 235))
    # right icons: CC, settings, fullscreen
    fx = W - 40
    # fullscreen corners
    for (sx, sy, dx, dy) in [(-1, -1, 1, 1), (1, -1, -1, 1), (-1, 1, 1, -1), (1, 1, -1, -1)]:
        d.line([fx + sx * 12, by + sy * 11, fx + sx * 12 + dx * 8, by + sy * 11], fill=(255, 255, 255, 220), width=2)
        d.line([fx + sx * 12, by + sy * 11, fx + sx * 12, by + sy * 11 + dy * 8], fill=(255, 255, 255, 220), width=2)
    gx = W - 92
    d.ellipse([gx - 9, by - 9, gx + 9, by + 9], outline=(255, 255, 255, 200), width=3)
    for k in range(8):
        a = k * math.pi / 4
        d.line([gx + 11 * math.cos(a), by + 11 * math.sin(a), gx + 15 * math.cos(a), by + 15 * math.sin(a)],
               fill=(255, 255, 255, 200), width=3)
    ccx = W - 146
    d.rectangle([ccx - 17, by - 11, ccx + 17, by + 11], outline=(255, 255, 255, 220), width=2)
    d.text((ccx - 12, by - 12), "CC", font=font(FONT_B, 17), fill=(255, 255, 255, 225))
    return img


# ---------------------------------------------------------------- HUD
def build_hotbar():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    slot = 44
    n = 9
    total = slot * n + 4
    x0 = (W - total) // 2
    y0 = H - 74
    # xp bar
    d.rectangle([x0, y0 - 14, x0 + total, y0 - 8], fill=(20, 20, 20, 160))
    d.rectangle([x0, y0 - 12, x0 + int(total * 0.31), y0 - 10], fill=(120, 220, 60, 230))
    for i in range(n):
        x = x0 + i * slot
        d.rectangle([x, y0, x + slot - 2, y0 + slot - 2], fill=(70, 70, 70, 170))
        d.rectangle([x + 2, y0 + 2, x + slot - 4, y0 + slot - 4], fill=(28, 28, 28, 150))
    # hearts
    hx, hy = x0 + 2, y0 - 40
    for i in range(10):
        cx = hx + i * 20
        col = (235, 45, 45, 235) if i < 8 else (60, 60, 60, 180)
        d.ellipse([cx, hy, cx + 9, hy + 9], fill=col)
        d.ellipse([cx + 7, hy, cx + 16, hy + 9], fill=col)
        d.polygon([(cx, hy + 5), (cx + 16, hy + 5), (cx + 8, hy + 16)], fill=col)
    # hunger
    for i in range(10):
        cx = x0 + total - 20 - i * 20
        col = (200, 150, 70, 230) if i < 7 else (60, 60, 60, 180)
        d.ellipse([cx, hy + 2, cx + 15, hy + 15], fill=col)
        d.rectangle([cx + 6, hy - 2, cx + 9, hy + 6], fill=(120, 90, 40, 220))
    # selected slot highlight
    d.rectangle([x0, y0, x0 + slot - 2, y0 + slot - 2], outline=(245, 245, 245, 220), width=3)
    return img


def build_tablist():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x, y = 8, 128
    f = font(FONT_R, 21)
    header = "Quezteepcraft Yo:"
    rows = ["Nuggets__golem_in_the_pocket", "CoinChanger", "InProper", "Ninja",
            "Quackity", "Skeppy", "BadBoyHalo", "Technoblade"]
    w = 320
    h = 26 * (len(rows) + 1) + 10
    d.rectangle([x, y, x + w, y + h], fill=(0, 0, 0, 110))
    d.text((x + 6, y + 4), header, font=f, fill=(255, 255, 255, 235))
    for i, r in enumerate(rows):
        d.text((x + 6, y + 30 + i * 26), r, font=f, fill=(255, 255, 255, 210))
    return img


def build_chat(lines):
    """lines: list of strings currently visible (oldest first, max 6)"""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(FONT_R, 22)
    y0 = 772 - len(lines) * 26
    for i, t in enumerate(lines):
        bb = f.getbbox(t)
        w = bb[2] - bb[0]
        y = y0 + i * 26
        d.rectangle([10, y - 2, 16 + w + 8, y + 24], fill=(0, 0, 0, 105))
        d.text((16, y), t, font=f, fill=(255, 255, 255, 235))
    return img


def build_difficulty(word, color):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pw, ph = 560, 132
    x0, y0 = (W - pw) // 2, int(H * 0.42)
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(138, 138, 138, 245), outline=(66, 66, 66, 255), width=4)
    d.rectangle([x0 + 6, y0 + 6, x0 + pw - 6, y0 + ph - 6], outline=(188, 188, 188, 200), width=3)
    f = font(FONT_B, 58)
    label = "Difficulty: "
    b1 = f.getbbox(label)
    b2 = f.getbbox(word)
    tw = (b1[2] - b1[0]) + (b2[2] - b2[0])
    tx = x0 + (pw - tw) // 2
    d.text((tx - b1[0], y0 + 34), label, font=f, fill=(244, 244, 244, 255))
    d.text((tx + (b1[2] - b1[0]) - b2[0], y0 + 34), word, font=f, fill=color)
    return img


def build_banner():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(FONT_B, 31)
    lines = ["The 3rd annual Hunger Games have", "officially begun!"]
    y = int(H * 0.742)
    for i, t in enumerate(lines):
        d.text((14, y + i * 36), t, font=f, fill=(255, 230, 70, 255),
               stroke_width=4, stroke_fill=(60, 40, 0, 220))
    return img


def build_chest_gui():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pw = int(W * 0.315)
    ph = int(pw * 0.62)
    x0 = (W - pw) // 2
    y0 = (H - ph) // 2 - 62
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(198, 198, 198, 250), outline=(85, 85, 85, 255), width=4)
    d.rectangle([x0 + 5, y0 + 5, x0 + pw - 5, y0 + ph - 5], outline=(255, 255, 255, 235), width=3)
    f = font(FONT_R, 24)
    d.text((x0 + 20, y0 + 12), "Chest", font=f, fill=(64, 64, 64, 255))
    slot = int((pw - 60) / 9)
    sx0 = x0 + 30
    sy0 = y0 + 52
    for r in range(3):
        for c in range(9):
            x = sx0 + c * slot
            y = sy0 + r * slot
            d.rectangle([x, y, x + slot - 4, y + slot - 4], fill=(139, 139, 139, 255))
            d.line([x, y, x + slot - 4, y], fill=(55, 55, 55, 255), width=2)
            d.line([x, y, x, y + slot - 4], fill=(55, 55, 55, 255), width=2)
            d.line([x, y + slot - 4, x + slot - 4, y + slot - 4], fill=(255, 255, 255, 220), width=2)
            d.line([x + slot - 4, y, x + slot - 4, y + slot - 4], fill=(255, 255, 255, 220), width=2)
    inv_y = sy0 + 3 * slot + 26
    d.text((x0 + 20, inv_y - 4), "Inventory", font=f, fill=(64, 64, 64, 255))
    inv_y += 30
    for r in range(3):
        for c in range(9):
            x = sx0 + c * slot
            y = inv_y + r * slot
            d.rectangle([x, y, x + slot - 4, y + slot - 4], fill=(139, 139, 139, 255))
            d.line([x, y, x + slot - 4, y], fill=(55, 55, 55, 255), width=2)
            d.line([x, y, x, y + slot - 4], fill=(55, 55, 55, 255), width=2)
    hot_y = inv_y + 3 * slot + 14
    for c in range(9):
        x = sx0 + c * slot
        d.rectangle([x, hot_y, x + slot - 4, hot_y + slot - 4], fill=(139, 139, 139, 255))
        d.line([x, hot_y, x + slot - 4, hot_y], fill=(55, 55, 55, 255), width=2)
        d.line([x, hot_y, x, hot_y + slot - 4], fill=(55, 55, 55, 255), width=2)
    # cursor arrow
    cx, cy = x0 + pw // 2, y0 + ph // 2
    d.polygon([(cx, cy), (cx, cy + 26), (cx + 7, cy + 19), (cx + 13, cy + 31),
               (cx + 18, cy + 28), (cx + 12, cy + 17), (cx + 21, cy + 16)],
              fill=(240, 240, 240, 255), outline=(30, 30, 30, 255))
    return img


def build_crosshair():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    d.rectangle([cx - 12, cy - 1, cx + 12, cy + 1], fill=(255, 255, 255, 200))
    d.rectangle([cx - 1, cy - 12, cx + 1, cy + 12], fill=(255, 255, 255, 200))
    return img


ASSETS = {}


def assets():
    if ASSETS:
        return ASSETS
    ASSETS["hotbar"] = build_hotbar()
    ASSETS["tablist"] = build_tablist()
    ASSETS["banner"] = build_banner()
    ASSETS["chest"] = build_chest_gui()
    ASSETS["crosshair"] = build_crosshair()
    ASSETS["chrome_start"] = build_chrome(2 / 9368.0, "0:02 / 2:36:10")
    ASSETS["chrome_end"] = build_chrome(61 / 9368.0, "1:01 / 2:36:10")
    ASSETS["diff_easy"] = build_difficulty("Easy", (80, 220, 80, 255))
    ASSETS["diff_hard"] = build_difficulty("Hardcore", (225, 40, 40, 255))
    return ASSETS


MAP_T0, MAP_T1 = 26.50, 30.60
MAP_LABELS = [
    ("Home", 50.0, 92.0),
    ("Cornucopia", 70.5, 86.0),
    ("Tower", 70.0, 70.0),
    ("Castle", 74.0, 52.0),
]


def project_map_point(t, wx, wz):
    p = max(0.0, min(1.0, (t - MAP_T0) / 4.1))
    cy = 176.0 + 5.0 * p
    tan_y = math.tan(math.radians(13.0))
    tan_x = tan_y * W / H
    z = cy - 24.0
    dx = wx - 72.0
    dz = wz - 74.0
    sx = (dx / z) / tan_x * 0.5 * W + W * 0.5
    sy = (0.5 - ((-dz) / z) / tan_y * 0.5) * H
    return sx, sy


def build_map_frame():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    b = 62
    # wooden border
    d.rectangle([0, 0, W, H], fill=(126, 92, 56, 255)) if False else None
    for (x0, y0, x1, y1) in [(0, 0, W, b), (0, H - b, W, H), (0, 0, b, H), (W - b, 0, W, H)]:
        d.rectangle([x0, y0, x1, y1], fill=(132, 96, 58, 255))
    # plank seams
    for y in range(b, H - b, 74):
        d.line([0, y, b, y], fill=(96, 68, 40, 255), width=3)
        d.line([W - b, y, W, y], fill=(96, 68, 40, 255), width=3)
    for x in range(b, W - b, 96):
        d.line([x, 0, x, b], fill=(96, 68, 40, 255), width=3)
        d.line([x, H - b, x, H], fill=(96, 68, 40, 255), width=3)
    # inner bevel + paper margin
    d.rectangle([b, b, W - b, H - b], outline=(70, 48, 26, 255), width=5)
    d.rectangle([b + 5, b + 5, W - b - 5, H - b - 5], outline=(214, 200, 168, 255), width=12)
    return img


MAP_FRAME = None


def build_map_labels(t):
    global MAP_FRAME
    if MAP_FRAME is None:
        MAP_FRAME = build_map_frame()
    img = MAP_FRAME.copy()
    d = ImageDraw.Draw(img)
    f = font(FONT_B, 27)
    for (name, wx, wz) in MAP_LABELS:
        sx, sy = project_map_point(t, wx, wz)
        if not (0 <= sx <= W and 0 <= sy <= H):
            continue
        bb = f.getbbox(name)
        tw = bb[2] - bb[0]
        d.text((sx - tw / 2 - bb[0], sy - 34), name, font=f, fill=(255, 255, 255, 255),
               stroke_width=3, stroke_fill=(0, 0, 0, 220))
        # little pin
        d.rectangle([sx - 2, sy - 8, sx + 2, sy + 16], fill=(245, 245, 245, 235),
                    outline=(30, 30, 30, 220))
    return img


def chat_lines_at(t):
    out = []
    for (ts, line) in CHAT_LOG:
        if t >= ts:
            out.append(line)
    return out[-6:]


def overlay_frame(frame, t):
    a = assets()
    img = frame.convert("RGBA")

    # chrome
    if CHROME_START[0] <= t < CHROME_START[1]:
        img = Image.alpha_composite(img, a["chrome_start"])
    elif CHROME_END[0] <= t <= CHROME_END[1]:
        img = Image.alpha_composite(img, a["chrome_end"])

    # gameplay HUD
    if GAMEPLAY0 <= t <= GAMEPLAY1:
        img = Image.alpha_composite(img, a["crosshair"])
        img = Image.alpha_composite(img, a["hotbar"])

    if GAMEPLAY0 + 4.0 <= t <= GAMEPLAY1:
        img = Image.alpha_composite(img, a["tablist"])

    if GAMEPLAY0 <= t <= GAMEPLAY1:
        lines = chat_lines_at(t)
        if lines:
            img = Image.alpha_composite(img, build_chat(lines))

    if MAP_T0 <= t <= MAP_T1:
        img = Image.alpha_composite(img, build_map_labels(t))

    # difficulty card
    if 41.90 <= t < 43.40:
        img = Image.alpha_composite(img, a["diff_easy"])
    elif 43.40 <= t < 44.90:
        img = Image.alpha_composite(img, a["diff_hard"])

    # hunger games banner
    if 50.20 <= t <= 52.60:
        img = Image.alpha_composite(img, a["banner"])

    # chest gui
    if 59.05 <= t <= 60.23:
        img = Image.alpha_composite(img, a["chest"])

    # captions (always on top)
    for (t0, t1, lines) in CAPTIONS:
        if t0 <= t <= t1:
            cap = caption_image(lines)
            x = (W - cap.width) // 2
            y = int(H * 0.795) - (cap.height - 120) // 2
            img.alpha_composite(cap, (max(0, x), max(0, y)))
            break

    return img.convert("RGB")


def main():
    raw, out, audio = sys.argv[1], sys.argv[2], sys.argv[3]
    nframes = int(round(DUR * FPS))
    dec = subprocess.Popen([FF, "-hide_banner", "-loglevel", "error", "-i", raw,
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen([FF, "-hide_banner", "-y", "-loglevel", "error",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", audio,
                            "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", out], stdin=subprocess.PIPE)
    size = W * H * 3
    i = 0
    while True:
        buf = dec.stdout.read(size)
        if len(buf) < size:
            break
        t = i / FPS
        frame = Image.frombytes("RGB", (W, H), buf)
        frame = overlay_frame(frame, t)
        enc.stdin.write(frame.tobytes())
        i += 1
        if i % 150 == 0:
            print(f"  overlay {i}/{nframes}", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.wait()
    print("overlay done ->", out)


if __name__ == "__main__":
    main()
