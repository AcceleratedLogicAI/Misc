"""2D overlays: captions, YouTube chrome, Minecraft HUD, popups, chest GUI, map."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import gfx

# Boundaries measured per-frame against the reference recording (2 fps grid).
CAPTIONS = [
    (0.0,   2.3,   ["For years, people have joined Minecraft", "servers claiming to be the deadliest"]),
    (2.3,   7.1,   ["players. But what would happen if 100 of", "the real deadliest Minecraft players"]),
    (7.1,   12.1,  ["were all invited to the same server with", "the goal to be the last player standing?"]),
    (12.1,  15.7,  ["Where to survive, they'll have to create", "some of the best traps ever seen in"]),
    (15.7,  20.6,  ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"]),
    (20.6,  24.5,  ["legendary weapons to help prove", "themselves as the best players in the"]),
    (24.5,  28.6,  ["world. Well, today I dropped 100 players", "into this map for the deadliest"]),
    (28.6,  34.0,  ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"]),
    (34.0,  38.0,  ["turned out to be one of the craziest", "stories I have ever been a part of. But"]),
    (38.0,  42.2,  ["will I be the last one standing in my", "third annual Hunger Games? Well, with"]),
    (42.2,  48.0,  ["only one life, 3 years of preparation", "was about to be put to the test."]),
    (48.0,  51.0,  [">> Wait, wait. I'm ruining it.", ">> Let's go."]),
    (51.0,  54.1,  [">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."]),
    (54.1,  57.5,  [">> This is what we've all been waiting for.", ">> What is this?"]),
    (57.5,  59.3,  [">> Dead spawn.", ">> Where is the chest?"]),
    (59.3,  61.0,  [">> Where is the chest?", ">> Where are the chest? Oh, they're in the chest."]),
]

def caption_for(t):
    for s, e, lines in CAPTIONS:
        if s <= t < e:
            return lines
    return None

def draw_caption(img: Image.Image, t):
    lines = caption_for(t)
    if not lines:
        return
    dr = ImageDraw.Draw(img, "RGBA")
    f = gfx.font(30, False)
    pad_x, pad_y, gap = 14, 7, 4
    rendered = []
    max_w = 0
    for ln in lines:
        bb = dr.textbbox((0, 0), ln, font=f)
        rendered.append((ln, bb[2] - bb[0], bb[3] - bb[1]))
        max_w = max(max_w, bb[2] - bb[0])
    line_h = 44
    block_h = line_h * len(rendered) + gap * (len(rendered) - 1)
    y2 = 1014
    y = y2 - block_h
    x0 = int((gfx.W - max_w) / 2) - pad_x
    for i, (ln, w_, h_) in enumerate(rendered):
        ly = y + i * (line_h + gap)
        dr.rectangle([x0, ly, x0 + max_w + 2 * pad_x, ly + line_h], fill=(8, 8, 8, 178))
        dr.text((x0 + pad_x, ly + 4), ln, font=f, fill=(255, 255, 255, 255))

# ---------------- YouTube chrome ----------------

def chrome_alpha(t):
    """1.0 when fully visible, fades near the edges."""
    a = 0.0
    if t < 2.6:
        a = 1.0 if t < 2.1 else max(0.0, 1.0 - (t - 2.1) / 0.5)
    if t > 58.35:
        a = max(a, min(1.0, (t - 58.35) / 0.35))
    return a

def _share_icon(dr, cx, cy, s, col):
    # YouTube-style share: bent arrow
    dr.arc([cx - s*0.42, cy - s*0.18, cx + s*0.42, cy + s*0.62], start=200, end=340, fill=col, width=int(s*0.16))
    dr.line([cx + s*0.02, cy + s*0.30, cx + s*0.30, cy - s*0.34], fill=col, width=int(s*0.16))
    dr.polygon([(cx + s*0.34, cy - s*0.52), (cx + s*0.52, cy - s*0.10), (cx + s*0.06, cy - s*0.26)], fill=col)

def _clock_icon(dr, cx, cy, s, col):
    dr.ellipse([cx - s/2, cy - s/2, cx + s/2, cy + s/2], outline=col, width=int(s*0.14))
    dr.line([cx, cy, cx, cy - s*0.3], fill=col, width=int(s*0.13))
    dr.line([cx, cy, cx + s*0.22, cy + s*0.12], fill=col, width=int(s*0.13))

def _pause_icon(dr, cx, cy, s, col):
    bw = s * 0.22
    dr.rectangle([cx - s*0.34, cy - s*0.36, cx - s*0.34 + bw, cy + s*0.36], fill=col)
    dr.rectangle([cx + s*0.34 - bw, cy - s*0.36, cx + s*0.34, cy + s*0.36], fill=col)

def _volume_mute_icon(dr, cx, cy, s, col):
    dr.polygon([(cx - s*0.42, cy - s*0.16), (cx - s*0.14, cy - s*0.16), (cx + s*0.16, cy - s*0.4),
                (cx + s*0.16, cy + s*0.4), (cx - s*0.14, cy + s*0.16), (cx - s*0.42, cy + s*0.16)], fill=col)
    dr.line([cx + s*0.3, cy - s*0.24, cx + s*0.62, cy + s*0.24], fill=col, width=int(s*0.13))
    dr.line([cx + s*0.62, cy - s*0.24, cx + s*0.3, cy + s*0.24], fill=col, width=int(s*0.13))

def _cc_icon(dr, cx, cy, s, col):
    r = s * 0.52
    dr.rounded_rectangle([cx - r, cy - r*0.78, cx + r, cy + r*0.78], radius=s*0.16, outline=col, width=int(s*0.12))
    f = gfx.font(int(s*0.62), True)
    bb = dr.textbbox((0, 0), "CC", font=f)
    dr.text((cx - (bb[2]-bb[0])/2, cy - (bb[3]-bb[1])/2 - s*0.06), "CC", font=f, fill=col)

def _gear_icon(dr, cx, cy, s, col):
    dr.ellipse([cx - s*0.2, cy - s*0.2, cx + s*0.2, cy + s*0.2], outline=col, width=int(s*0.14))
    for i in range(8):
        a = math.radians(i * 45)
        x0, y0 = cx + math.cos(a) * s*0.28, cy + math.sin(a) * s*0.28
        x1, y1 = cx + math.cos(a) * s*0.46, cy + math.sin(a) * s*0.46
        dr.line([x0, y0, x1, y1], fill=col, width=int(s*0.15))

def _fullscreen_icon(dr, cx, cy, s, col):
    L = s*0.3; g = s*0.06
    for sx, sy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        x0, y0 = cx + sx*g, cy + sy*g
        x1, y1 = cx + sx*(g + L), cy + sy*(g + L)
        dr.line([x0, y1, x0, y0, x1, y0], fill=col, width=int(s*0.13))

def draw_chrome(img: Image.Image, t):
    a = chrome_alpha(t)
    if a <= 0:
        return
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    white = (255, 255, 255, int(235 * a))
    # --- top-left title
    f_title = gfx.font(20, True)
    title = "100 Players Simulate Minecraft's Deadliest Hunger Games!"
    dr.text((22, 15), title, font=f_title, fill=(0, 0, 0, int(120 * a)))
    dr.text((21, 14), title, font=f_title, fill=white)
    # --- top-right share + watch later
    _share_icon(dr, 1812, 23, 24, white)
    _clock_icon(dr, 1862, 23, 22, white)
    # --- progress track
    track_y = 1046
    dr.rectangle([0, track_y - 2, gfx.W, track_y + 2], fill=(255, 255, 255, int(90 * a)))
    media = 2 + t
    total = 2 * 3600 + 36 * 60 + 10
    frac = max(media / total, 0.004)
    head_x = frac * gfx.W
    dr.rectangle([0, track_y - 2, head_x, track_y + 2], fill=(229, 45, 39, int(255 * a)))
    dr.ellipse([head_x - 6, track_y - 6, head_x + 6, track_y + 6], fill=(229, 45, 39, int(255 * a)))
    # --- bottom-left pill (pause / volume / time)
    pill = (12, 1010, 232, 1058)
    dr.rounded_rectangle(pill, radius=10, fill=(18, 18, 18, int(150 * a)))
    _pause_icon(dr, 47, 1034, 26, white)
    _volume_mute_icon(dr, 97, 1034, 24, white)
    f_time = gfx.font(19, False)
    cur = f"{int(media//60)}:{int(media%60):02d}"
    dr.text((126, 1021), f"{cur} / 2:36:10", font=f_time, fill=white)
    # --- bottom-right pill (CC / gear / fullscreen)
    pill2 = (1700, 1010, 1912, 1058)
    dr.rounded_rectangle(pill2, radius=10, fill=(18, 18, 18, int(150 * a)))
    _cc_icon(dr, 1736, 1034, 22, white)
    _gear_icon(dr, 1806, 1034, 21, white)
    _fullscreen_icon(dr, 1867, 1034, 22, white)
    img.alpha_composite(ov)

# ---------------- Minecraft HUD ----------------

def _heart(dr, x, y, s, filled=True):
    px = np.array([
        ".XX.XX.",
        "XXXXXXX",
        "XXXXXXX",
        ".XXXXX.",
        "..XXX..",
        "...X...",
    ])
    col = (226, 35, 45) if filled else (40, 40, 40)
    for r, row in enumerate(px):
        for c, v in enumerate(row):
            if v == "X":
                dr.rectangle([x + c*s, y + r*s, x + (c+1)*s - 1, y + (r+1)*s - 1], fill=col)

def _hunger(dr, x, y, s, filled=True):
    col = (196, 140, 76) if filled else (40, 40, 40)
    dr.rectangle([x + 3*s, y, x + 4*s - 1, y + 2*s - 1], fill=col)
    dr.ellipse([x, y + 2*s, x + 7*s - 1, y + 7*s - 1], fill=col)
    dr.ellipse([x + 2*s, y + 3*s, x + 4*s - 1, y + 5*s - 1], fill=(140, 92, 44) if filled else col)

def _armor(dr, x, y, s):
    col = (214, 214, 220)
    dr.rectangle([x + 1*s, y + 2*s, x + 6*s - 1, y + 5*s - 1], fill=col)
    dr.rectangle([x + 2*s, y, x + 5*s - 1, y + 2*s - 1], fill=col)
    dr.rectangle([x + 1*s, y + 5*s, x + 6*s - 1, y + 6*s - 1], fill=(160, 160, 168))

def draw_hearts_hunger_armor(img, armor=False, hearts=10, hunger=10):
    dr = ImageDraw.Draw(img, "RGBA")
    s = 3
    hw = 7 * s + 8
    if armor:
        x0 = gfx.W//2 - (10 * hw)//2
        for i in range(10):
            _armor(dr, x0 + i * hw, 918, s)
    x0 = gfx.W//2 - (10 * hw)//2
    for i in range(10):
        _heart(dr, x0 + i * hw, 948, s, filled=(i < hearts))
    x1 = gfx.W//2 + 20
    for i in range(10):
        _hunger(dr, x1 + i * hw, 948, s, filled=(i < hunger))

def draw_hotbar(img, selected=8):
    dr = ImageDraw.Draw(img, "RGBA")
    slot = 56
    gap = 4
    total = 9 * slot + 8 * gap
    x0 = (gfx.W - total) // 2
    y0 = 1000
    for i in range(9):
        x = x0 + i * (slot + gap)
        sel = (i == selected)
        dr.rounded_rectangle([x, y0, x + slot, y0 + slot], radius=4,
                             fill=(16, 16, 20, 150), outline=(0, 0, 0, 200), width=2)
        dr.rounded_rectangle([x + 5, y0 + 5, x + slot - 5, y0 + slot - 5], radius=2,
                             outline=(255, 255, 255, 255) if sel else (70, 70, 70, 255), width=4 if sel else 2)

def draw_mic(img, speaking=True):
    dr = ImageDraw.Draw(img, "RGBA")
    cx, cy = 52, 1041
    col = (240, 240, 240, 255)
    dr.ellipse([cx - 9, cy - 16, cx + 9, cy + 2], fill=col)
    dr.arc([cx - 15, cy - 12, cx + 15, cy + 10], start=20, end=160, fill=col, width=4)
    dr.line([cx, cy + 9, cx, cy + 17], fill=col, width=4)
    dr.line([cx - 8, cy + 17, cx + 8, cy + 17], fill=col, width=4)
    if not speaking:
        dr.line([cx - 18, cy + 16, cx + 18, cy - 20], fill=(240, 60, 60, 255), width=6)

def draw_voice_pin(img):
    dr = ImageDraw.Draw(img, "RGBA")
    x0, y0 = 1872, 12
    dr.rounded_rectangle([x0, y0, x0 + 34, y0 + 34], radius=4, fill=(20, 24, 28, 190), outline=(90, 100, 110, 255), width=2)
    # little teal heart/diamond icon
    dr.polygon([(x0+17, y0+9), (x0+26, y0+17), (x0+17, y0+26), (x0+8, y0+17)], fill=(84, 220, 215, 255))
    dr.polygon([(x0+17, y0+13), (x0+22, y0+17), (x0+17, y0+23), (x0+12, y0+17)], fill=(20, 24, 28, 255))

def draw_crosshair(img):
    dr = ImageDraw.Draw(img, "RGBA")
    cx, cy = gfx.W//2, gfx.H//2
    col = (230, 230, 230, 220)
    dr.line([cx - 10, cy, cx - 3, cy], fill=col, width=2)
    dr.line([cx + 3, cy, cx + 10, cy], fill=col, width=2)
    dr.line([cx, cy - 10, cx, cy - 3], fill=col, width=2)
    dr.line([cx, cy + 3, cx, cy + 10], fill=col, width=2)

CHAT_LINES = [
    (0.0, "Evbo_: me and sharpness winning", (235, 235, 235)),
    (0.0, "JustAlly5: GOOD LUCK", (235, 235, 235)),
    (0.5, "Evbo_: me and sharpness winning", (235, 235, 235)),
    (1.0, "conexion: HUOC", (235, 235, 235)),
    (1.5, "Evbo_: me and sharpness winning", (235, 235, 235)),
    (2.0, "Evbo_: me and sharpness winning", (235, 235, 235)),
    (2.5, "10 Seconds - Until the Hunger Games begin!", (240, 90, 80)),
    (3.0, "tentee_: \"ne", (235, 235, 235)),
    (3.5, "Giuseppecraft: no", (235, 235, 235)),
    (4.0, "husksss: golem in the pocket", (235, 235, 235)),
    (4.5, "OSharkDancer: W000", (235, 235, 235)),
    (5.0, "DrDukeYT: 30 kills just from me", (235, 235, 235)),
    (5.5, "3", (240, 90, 80)),
    (5.65, "2", (240, 90, 80)),
    (5.8, "1", (240, 90, 80)),
    (6.0, "The 3rd Annual Hunger Games have", (255, 214, 64)),
    (6.0, "officially begun!", (255, 214, 64)),
    (6.2, "PvP will be enabled in 60 seconds", (240, 90, 80)),
]

def draw_chat(img, chat_t):
    """chat_t: seconds since the chat segment started."""
    dr = ImageDraw.Draw(img, "RGBA")
    lines = [(txt, col) for at, txt, col in CHAT_LINES if chat_t >= at]
    lines = lines[-9:]
    if not lines:
        return
    f = gfx.font(19, True)
    pad = 8
    lh = 24
    h = pad * 2 + lh * len(lines)
    x0, y1 = 14, 962
    w = 470
    dr.rectangle([x0, y1 - h, x0 + w, y1], fill=(10, 16, 8, 168))
    y = y1 - h + pad
    for txt, col in lines:
        dr.text((x0 + pad, y), txt, font=f, fill=col)
        y += lh

def draw_nametag(img, x, y, name, health=0.9, icon="speaker"):
    dr = ImageDraw.Draw(img, "RGBA")
    f = gfx.font(22, True)
    bb = dr.textbbox((0, 0), name, font=f)
    tw = bb[2] - bb[0]
    w_box = tw + 64
    h_box = 30
    x0, y0 = int(x - w_box / 2), int(y - h_box / 2)
    dr.rectangle([x0, y0, x0 + w_box, y0 + h_box], fill=(24, 14, 10, 175))
    # red health bar left
    hb_w = 30
    dr.rectangle([x0 + 4, y0 + 5, x0 + 4 + hb_w, y0 + h_box - 5], fill=(60, 12, 10, 255))
    dr.rectangle([x0 + 4, y0 + 5, x0 + 4 + int(hb_w * health), y0 + h_box - 5], fill=(198, 34, 28, 255))
    dr.text((x0 + 8 + hb_w, y0 + 2), name, font=f, fill=(235, 235, 235, 255))
    # speaker icon
    sx = x0 + 8 + hb_w + tw + 6
    dr.polygon([(sx, y0 + 12), (sx + 5, y0 + 12), (sx + 10, y0 + 7), (sx + 10, y0 + 23), (sx + 5, y0 + 18), (sx, y0 + 18)], fill=(235, 235, 235, 255))
    dr.arc([sx + 10, y0 + 8, sx + 20, y0 + 24], start=-60, end=60, fill=(235, 235, 235, 255), width=2)

def draw_sweet_berries_label(img):
    dr = ImageDraw.Draw(img, "RGBA")
    txt = "Sweet Berries"
    pt = gfx.pixel_text(txt, 44, (85, 255, 252, 255), shadow=(31, 163, 158, 255))
    img.paste(pt, (int((gfx.W - pt.width) / 2), 905), pt)

def draw_golden_apple_label(img):
    dr = ImageDraw.Draw(img, "RGBA")
    txt = "Golden Apple"
    pt = gfx.pixel_text(txt, 40, (85, 255, 252, 255), shadow=(31, 163, 158, 255))
    img.paste(pt, (int((gfx.W - pt.width) / 2), 905), pt)

def draw_difficulty(img, word, word_color, t, blur_strength=18):
    ov = img.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(blur_strength))
    img.paste(ov, (0, 0))
    dr = ImageDraw.Draw(img, "RGBA")
    # world darken
    dr.rectangle([0, 0, gfx.W, gfx.H], fill=(0, 0, 0, 40))
    # panel
    w_p, h_p = 700, 150
    x0, y0 = (gfx.W - w_p)//2, 400
    dr.rectangle([x0 - 8, y0 - 8, x0 + w_p + 8, y0 + h_p + 8], fill=(255, 255, 255, 255))
    dr.rectangle([x0, y0, x0 + w_p, y0 + h_p], fill=(20, 20, 20, 255))
    dr.rectangle([x0 + 8, y0 + 8, x0 + w_p - 8, y0 + h_p - 8], fill=(139, 139, 139, 255))
    # noise on panel
    r = np.random.default_rng(5)
    noise = r.normal(0, 9, (h_p - 16, w_p - 16, 1))
    panel_np = np.clip(np.array([139, 139, 139], np.float32) + noise, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(panel_np, "RGB"), (x0 + 8, y0 + 8))
    dr = ImageDraw.Draw(img, "RGBA")
    # inner border detail
    dr.line([x0 + 8, y0 + h_p - 24, x0 + w_p - 8, y0 + h_p - 24], fill=(110, 110, 110, 255), width=3)
    # pixelated text
    full = f"Difficulty: {word}"
    pre = "Difficulty: "
    f_big = 30
    pt_pre = gfx.pixel_text(pre, f_big, (255, 255, 255, 255), shadow=(63, 63, 63, 255))
    pt_word = gfx.pixel_text(word, f_big, word_color, shadow=tuple(int(c*0.45) for c in word_color[:3]) + (255,))
    total = pt_pre.width + pt_word.width
    tx = int((gfx.W - total) / 2)
    ty = y0 + h_p//2 - pt_pre.height//2
    img.paste(pt_pre, (tx, ty), pt_pre)
    img.paste(pt_word, (tx + pt_pre.width, ty), pt_word)
    # mouse cursor bottom-right of panel
    mx, my = x0 + w_p - 40, y0 + h_p - 6
    dr.polygon([(mx, my), (mx, my - 44), (mx + 12, my - 32), (mx + 19, my - 45), (mx + 25, my - 42), (mx + 18, my - 29), (mx + 30, my - 29)],
               fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
