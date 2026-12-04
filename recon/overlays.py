"""overlays.py - YouTube player UI + captions + gameplay HUD overlays"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = ".cache/benchmark/fonts"
_FR = f"{FONT_DIR}/Roboto-Regular.ttf"
_FM = f"{FONT_DIR}/Roboto-Medium.ttf"
_MC = f"{FONT_DIR}/Monocraft.ttf"
_MCB = f"{FONT_DIR}/Monocraft-Bold.ttf"

# ---------------------------------------------------------------- captions
# (start, end_inclusive, line1, line2 or None)
CAPTIONS = [
    (0, 64, "For years, people have joined Minecraft", "servers claiming to be the deadliest"),
    (65, 213, "players. But what would happen if 100 of", "the real deadliest Minecraft players"),
    (214, 364, "were all invited to the same server with", "the goal to be the last player standing?"),
    (365, 475, "Where to survive, they'll have to create", "some of the best traps ever seen in"),
    (476, 620, "Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"),
    (621, 733, "legendary weapons to help prove", "themselves as the best players in the"),
    (734, 889, "world. Well, today I dropped 100 players", "into this map for the deadliest"),
    (890, 1003, "Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"),
    (1004, 1137, "turned out to be one of the craziest", "stories I have ever been a part of. But"),
    (1138, 1281, "will I be the last one standing in my", "third annual Hunger Games? Well, with"),
    (1282, 1489, "only one life, 3 years of preparation", "was about to be put to the test."),
    (1490, 1526, ">> Wait, wait, I'm running it.", ">> Let's go."),
    (1527, 1540, ">> Let's go.", None),
    (1541, 1634, ">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."),
    (1635, 1728, ">> This is what we've all been waiting for.", ">> What is this?"),
    (1729, 1758, ">> Dead spawn.", ">> Where is the chest?"),
    (1759, 1791, ">> Where is the chest?", None),
    (1792, 1806, ">> Where are the chest? Oh, they're in the", "they're in the very middle."),
]

CAP_FONT_SIZE = 47
CAP_X = 420
CAP_LINE1_Y = 952          # first-ink row of line1 in normal position
CAP_PITCH = 58
CAP_RAISED_Y = 874         # raised position (controls visible)
SLIDE_A, SLIDE_B = 68, 74  # caption slide down at start
# end: caption raises again while controls visible
END_RAISE_A, END_RAISE_B = 1752, 1758
END_LOWER_A, END_LOWER_B = 1787, 1793

# ---------------------------------------------------------------- YT UI timeline
TITLE_SPANS = [(0, 47), (1735, 1787)]
CONTROLS_SPANS = [(0, 71), (1752, 1787)]

VIDEO_DURATION_S = 2 * 3600 + 36 * 60 + 10  # 2:36:10
PLAYER_OFFSET_S = 2.0                        # player shows 0:02 at frame 0


def _font(path, size):
    return ImageFont.truetype(path, size)


def caption_at(idx):
    for s, e, l1, l2 in CAPTIONS:
        if s <= idx <= e:
            return l1, l2, s, e
    return None, None, None, None


def _caption_y(idx):
    if idx <= SLIDE_A:
        return CAP_RAISED_Y
    if idx < SLIDE_B:
        t = (idx - SLIDE_A) / (SLIDE_B - SLIDE_A)
        return CAP_RAISED_Y + (CAP_LINE1_Y - CAP_RAISED_Y) * t
    return CAP_LINE1_Y


def draw_caption(img, idx, font=None):
    l1, l2, s, e = caption_at(idx)
    if l1 is None:
        return img
    font = font or _font(_FM, CAP_FONT_SIZE)
    pil = Image.fromarray(img) if isinstance(img, np.ndarray) else img
    d = ImageDraw.Draw(pil)
    y = _caption_y(idx)
    # fade in/out at segment boundaries (quick roll feel)
    alpha = 1.0
    if idx - s < 3:
        alpha = (idx - s + 1) / 3
    if e - idx < 2:
        alpha = min(alpha, (e - idx + 1) / 2)
    def put(text, yy):
        if alpha >= 0.999:
            d.text((CAP_X, yy), text, font=font, fill=(255, 255, 255),
                   stroke_width=2, stroke_fill=(0, 0, 0), anchor="lt")
        else:
            layer = Image.new("RGBA", pil.size, (0, 0, 0, 0))
            dl = ImageDraw.Draw(layer)
            dl.text((CAP_X, yy), text, font=font, fill=(255, 255, 255, 255),
                    stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="lt")
            layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
            pil.paste(layer, (0, 0), layer)
    put(l1, y)
    if l2:
        put(l2, y + CAP_PITCH)
    return np.asarray(pil) if isinstance(img, np.ndarray) else pil


# ---------------------------------------------------------------- YT icons
def _draw_clock(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255), width=3)
    d.line([cx, cy, cx, cy - r * 0.55], fill=(255, 255, 255), width=3)
    d.line([cx, cy, cx + r * 0.45, cy], fill=(255, 255, 255), width=3)


def _draw_share(d, cx, cy, r):
    # curved arrow (YouTube share glyph approximation)
    d.arc([cx - r, cy - r * 0.6, cx + r, cy + r * 1.1], start=200, end=340,
          fill=(255, 255, 255), width=3)
    # arrow head top-right
    d.line([cx + r * 0.45, cy - r * 0.75, cx + r * 0.95, cy - r * 0.75], fill=(255, 255, 255), width=3)
    d.line([cx + r * 0.7, cy - r * 1.0, cx + r * 0.95, cy - r * 0.75], fill=(255, 255, 255), width=3)
    d.line([cx + r * 0.7, cy - r * 0.5, cx + r * 0.95, cy - r * 0.75], fill=(255, 255, 255), width=3)


def _draw_gear(d, cx, cy, r):
    for k in range(8):
        a = k * 45 * np.pi / 180
        x1 = cx + np.cos(a) * r * 0.75; y1 = cy + np.sin(a) * r * 0.75
        x2 = cx + np.cos(a) * r * 1.15; y2 = cy + np.sin(a) * r * 1.15
        d.line([x1, y1, x2, y2], fill=(255, 255, 255), width=3)
    d.ellipse([cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7],
              outline=(255, 255, 255), width=3)
    d.ellipse([cx - r * 0.25, cy - r * 0.25, cx + r * 0.25, cy + r * 0.25],
              outline=(255, 255, 255), width=2)


def _draw_cc(d, x, y, w, h):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, outline=(255, 255, 255), width=2)
    f = _font(_FM, 11)
    d.text((x + w / 2, y + h / 2 - 1), "CC", font=f, fill=(255, 255, 255), anchor="mm")


def _draw_fullscreen(d, x, y, s):
    # 4 corner brackets
    L = s * 0.35
    pts = [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]
    d.line([pts[0], (pts[0][0] + L, pts[0][1])], fill=(255, 255, 255), width=3)
    d.line([pts[0], (pts[0][0], pts[0][1] + L)], fill=(255, 255, 255), width=3)
    d.line([pts[1], (pts[1][0] - L, pts[1][1])], fill=(255, 255, 255), width=3)
    d.line([pts[1], (pts[1][0], pts[1][1] + L)], fill=(255, 255, 255), width=3)
    d.line([pts[2], (pts[2][0] - L, pts[2][1])], fill=(255, 255, 255), width=3)
    d.line([pts[2], (pts[2][0], pts[2][1] - L)], fill=(255, 255, 255), width=3)
    d.line([pts[3], (pts[3][0] + L, pts[3][1])], fill=(255, 255, 255), width=3)
    d.line([pts[3], (pts[3][0], pts[3][1] - L)], fill=(255, 255, 255), width=3)


def _title_alpha(idx):
    for s, e in TITLE_SPANS:
        if s <= idx <= e:
            a = 1.0
            if idx - s < 4:
                a = (idx - s + 1) / 4
            if e - idx < 5:
                a = min(a, (e - idx + 1) / 5)
            return a
    return 0.0


def _controls_alpha(idx):
    for s, e in CONTROLS_SPANS:
        if s <= idx <= e:
            a = 1.0
            if idx - s < 3:
                a = (idx - s + 1) / 3
            if e - idx < 3:
                a = min(a, (e - idx + 1) / 3)
            return a
    return 0.0


def draw_yt_ui(img, idx):
    pil = Image.fromarray(img) if isinstance(img, np.ndarray) else img
    # --- always: top-right clock + share
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    _draw_clock(d, 1797, 25, 10)
    _draw_share(d, 1837, 25, 10)
    pil = _blend(pil, ov)

    ta = _title_alpha(idx)
    ca = _controls_alpha(idx)
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if ta > 0:
        f = _font(_FR, 17)
        d.text((19, 14), "100 Players Simulate Minecraft's Deadliest Hunger Games!",
               font=f, fill=(255, 255, 255, int(255 * ta)), anchor="lt")

    if ca > 0:
        A = int(255 * ca)
        # bottom gradient
        for yy in range(1010, 1080):
            t = (yy - 1010) / 70
            d.line([(0, yy), (1920, yy)], fill=(0, 0, 0, int(A * min(1.0, 0.75 * t))))
        # progress track
        d.rectangle([0, 1045, 1920, 1048], fill=(255, 255, 255, int(A * 0.35)))
        tsec = PLAYER_OFFSET_S + idx / 30.0
        fillx = int(tsec / VIDEO_DURATION_S * 1920)
        d.rectangle([0, 1045, max(2, fillx), 1048], fill=(255, 0, 0, A))
        d.ellipse([max(0, fillx - 5), 1041, max(10, fillx + 5), 1051], fill=(255, 0, 0, A))
        # pause icon
        d.rectangle([25, 1043, 31, 1062], fill=(255, 255, 255, A))
        d.rectangle([34, 1043, 40, 1062], fill=(255, 255, 255, A))
        # mute icon (speaker + x)
        d.polygon([(58, 1050), (65, 1050), (73, 1043), (73, 1062), (65, 1055), (58, 1055)],
                  fill=(255, 255, 255, A))
        d.line([78, 1048, 90, 1058], fill=(255, 255, 255, A), width=3)
        d.line([90, 1048, 78, 1058], fill=(255, 255, 255, A), width=3)
        # time pill
        tsec_i = int(PLAYER_OFFSET_S + idx / 30.0)
        mm, ss = tsec_i // 60, tsec_i % 60
        label = f"{mm}:{ss:02d} / 2:36:10"
        f = _font(_FM, 16)
        tw = d.textlength(label, font=f)
        d.rounded_rectangle([120, 1041, 120 + tw + 24, 1066], radius=13,
                            fill=(0, 0, 0, int(A * 0.55)))
        d.text((132, 1045), label, font=f, fill=(255, 255, 255, A), anchor="lt")
        # right icons
        _draw_cc(d, 1773, 1045, 24, 18)
        _draw_gear(d, 1831, 1054, 7)
        _draw_fullscreen(d, 1873, 1046, 17)
    pil = _blend(pil, ov)
    out = np.asarray(pil)
    return out if isinstance(img, np.ndarray) else pil


def _blend(pil, rgba_layer):
    base = pil.convert("RGBA")
    base.alpha_composite(rgba_layer)
    return base


# ---------------------------------------------------------------- gameplay HUD (basic)
def draw_hud(img, idx, state):
    """state: dict with optional keys chat(list of str), scoreboard(list of str),
    title_sb(str), countdown(str or None), go(bool), hotbar_sel(int), held(str),
    chest(dict), difficulty(str), players_left(str)"""
    pil = Image.fromarray(img) if isinstance(img, np.ndarray) else img
    ov = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    mc = _font(_MC, 15)
    mc_s = _font(_MC, 15)
    # chat bottom-left (MC style: yellow text, red prefix, subtle shadow)
    y = 1006 - 19 * len(state.get("chat") or [])
    for line in (state.get("chat") or []):
        pre, _, rest = line.partition(" ")
        if line.startswith("["):
            wp = d.textlength(pre + " ", font=mc_s)
            d.text((5, y), pre, font=mc_s, fill=(255, 85, 85, 255),
                   stroke_width=1, stroke_fill=(0, 0, 0, 220))
            d.text((5 + wp, y), rest, font=mc_s, fill=(255, 235, 60, 255),
                   stroke_width=1, stroke_fill=(0, 0, 0, 220))
        else:
            d.text((5, y), line, font=mc_s, fill=(255, 235, 60, 255),
                   stroke_width=1, stroke_fill=(0, 0, 0, 220))
        y += 19
    # hotbar
    if state.get("hotbar", True):
        hb_w, hb_h = 182, 22
        x0 = 960 - hb_w // 2
        y0 = 1080 - 24
        d.rectangle([x0, y0, x0 + hb_w, y0 + hb_h], fill=(0, 0, 0, 130))
        for k in range(10):
            x = x0 + k * 18
            d.rectangle([x, y0, x + 17, y0 + 21], outline=(120, 120, 120, 255), width=1)
        sel = state.get("hotbar_sel", 0)
        x = x0 + sel * 18
        d.rectangle([x - 1, y0 - 1, x + 18, y0 + 22], outline=(230, 230, 230, 255), width=2)
        # hearts & hunger
        for k in range(10):
            hx = x0 + 2 + k * 8
            _draw_heart(d, hx, y0 - 16, 7)
            _draw_drumstick(d, x0 + hb_w - 9 - k * 8, y0 - 16, 7)
    # countdown / go (center)
    if state.get("countdown"):
        f = _font(_MCB, 90)
        d.text((960, 620), state["countdown"], font=f,
               fill=(250, 220, 40, 255), stroke_width=4, stroke_fill=(60, 40, 0, 255), anchor="mm")
    if state.get("go"):
        f = _font(_MCB, 64)
        d.text((960, 620), "Go", font=f,
               fill=(250, 220, 40, 255), stroke_width=4, stroke_fill=(60, 40, 0, 255), anchor="mm")
    # red players-left top-left
    if state.get("players_left"):
        f = _font(_MCB, 26)
        d.text((8, 6), state["players_left"], font=f,
               fill=(230, 30, 30, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="lt")
    # chest GUI
    if state.get("chest"):
        _draw_chest(d, idx)
    # difficulty button (measured: bar ~x614-1306, text y493-573, font ~72)
    if state.get("difficulty"):
        f = _font(_MCB, 64)
        label, val = "Difficulty: ", state["difficulty"]
        # measured: bar x614-1303, text y493-573
        x0, y0, x1, y1 = 600, 476, 1185, 596
        d.rectangle([x0, y0, x1, y1], fill=(150, 150, 150, 240))
        d.rectangle([x0, y0, x1, y1], outline=(40, 40, 40, 255), width=4)
        d.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], outline=(215, 215, 215, 255), width=3)
        d.rectangle([x0 + 4, y1 + 6, x1 - 4, y1 + 36], fill=(150, 150, 150, 240),
                    outline=(40, 40, 40, 255), width=3)
        tx = x0 + 18
        d.text((tx, y0 + 16), label, font=f, fill=(245, 245, 245, 255),
               stroke_width=3, stroke_fill=(30, 30, 30, 255))
        d.text((tx + d.textlength(label, font=f), y0 + 16), val, font=f,
               fill=(95, 235, 85, 255), stroke_width=3, stroke_fill=(20, 60, 15, 255))
        # MC cursor arrow at ~(1090,600)
        cx, cy = 1088, 596
        d.polygon([(cx, cy), (cx, cy + 46), (cx + 12, cy + 34), (cx + 20, cy + 52),
                   (cx + 28, cy + 48), (cx + 20, cy + 30), (cx + 36, cy + 28)],
                  fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    pil = _blend(pil, ov)
    return np.asarray(pil) if isinstance(img, np.ndarray) else pil


def _draw_heart(d, x, y, s):
    c = (230, 30, 40, 255)
    dk = (90, 0, 10, 255)
    d.rectangle([x + 1, y + 2, x + s - 2, y + s // 2], fill=c)
    d.rectangle([x, y + 1, x + s - 1, y + s // 2 + 1], fill=c)
    d.rectangle([x, y, x + s - 1, y + s - 2], outline=dk, width=1)


def _draw_drumstick(d, x, y, s):
    c = (190, 130, 60, 255)
    d.ellipse([x, y, x + s - 2, y + s - 3], fill=c)
    d.rectangle([x + s - 4, y + 2, x + s - 1, y + s - 4], fill=c)


def _draw_chest(d, idx):
    """MC chest GUI: panel (699,281)-(1213,791), slot pitch 54, first slot (716,323)"""
    px, py, pw, ph = 699, 281, 515, 511
    # dim background
    # panel
    d.rectangle([px, py, px + pw, py + ph], fill=(198, 198, 198, 255))
    d.rectangle([px, py, px + pw, py + ph], outline=(60, 60, 60, 255), width=3)
    d.rectangle([px + 3, py + 3, px + pw - 3, py + ph - 3], outline=(235, 235, 235, 255), width=2)
    f = _font(_MCB, 30)
    d.text((px + 14, py + 8), "Chest", font=f, fill=(60, 60, 60, 255))
    d.text((px + 14, py + 212), "Inventory", font=f, fill=(60, 60, 60, 255))
    # slots
    sx0, sy0, pitch, size = 716, 323, 54, 48
    def slot(cx, cy):
        x = sx0 + cx * pitch
        y = sy0 + cy * pitch
        d.rectangle([x, y, x + size, y + size], fill=(139, 139, 139, 255))
        d.rectangle([x + 2, y + 2, x + size - 2, y + size - 2], fill=(39, 39, 39, 255))
        d.line([x, y + size, x + size, y + size], fill=(200, 200, 200, 255), width=2)
        d.line([x + size, y, x + size, y + size], fill=(200, 200, 200, 255), width=2)
        return x, y
    # chest rows: y 0..2 ; inventory rows: y 3..5 with label gap; hotbar row 6
    for cy in range(3):
        for cx in range(9):
            slot(cx, cy)
    inv_y0 = 240  # relative: first inv row top = 323+240?
    # measured inv rows at y537,593,649 -> relative to sy0: 214,270,326 ; hotbar 376
    for ry in (214, 270, 326):
        for cx in range(9):
            x = sx0 + cx * pitch
            y = sy0 + ry
            d.rectangle([x, y, x + size, y + size], fill=(139, 139, 139, 255))
            d.rectangle([x + 2, y + 2, x + size - 2, y + size - 2], fill=(39, 39, 39, 255))
    for cx in range(9):
        x = sx0 + cx * pitch
        y = sy0 + 376
        d.rectangle([x, y, x + size, y + size], fill=(139, 139, 139, 255))
        d.rectangle([x + 2, y + 2, x + size - 2, y + size - 2], fill=(39, 39, 39, 255))
    # items (from reference): sword top-right area, leggings mid, armor top-left, red item bottom-right
    # sword at chest row1 col7 (cx=6? measured ~col6) -> draw small sword glyph
    def sword_icon(x, y, s=40):
        d.line([x + 6, y + s - 6, x + s - 8, y + 8], fill=(220, 220, 225, 255), width=6)
        d.line([x + 6, y + s - 6, x + 12, y + s - 12], fill=(120, 80, 40, 255), width=7)
        d.line([x + 4, y + s - 14, x + 16, y + s - 4], fill=(150, 150, 155, 255), width=4)
    def leggings_icon(x, y, s=40):
        d.rectangle([x + 8, y + 6, x + s - 8, y + 14], fill=(175, 175, 180, 255))
        d.rectangle([x + 8, y + 6, x + 16, y + s - 6], fill=(165, 165, 170, 255))
        d.rectangle([x + s - 16, y + 6, x + s - 8, y + s - 6], fill=(165, 165, 170, 255))
        d.rectangle([x + 8, y + 6, x + s - 8, y + s - 6], outline=(90, 90, 95, 255), width=2)
    def armor_icon(x, y, s=40):
        d.rectangle([x + 8, y + 8, x + s - 8, y + s - 8], fill=(230, 230, 235, 255))
        d.rectangle([x + 8, y + 8, x + s - 8, y + s - 8], outline=(150, 150, 155, 255), width=3)
        d.line([x + 12, y + 12, x + s - 12, y + s - 12], fill=(200, 200, 205, 255), width=3)
    def red_item(x, y, s=40):
        d.ellipse([x + 10, y + 8, x + s - 10, y + s - 10], fill=(200, 40, 50, 255))
        d.line([x + s / 2, y + 8, x + s / 2, y + 2], fill=(60, 140, 50, 255), width=4)
    # slot helpers: absolute pos
    def spos(cx, ry):
        return sx0 + cx * pitch, sy0 + ry
    if idx >= 1772:
        x, y = spos(0, 0); armor_icon(x, y)
    if idx >= 1774:
        x, y = spos(6, 0); sword_icon(x, y)
    if idx >= 1778:
        x, y = spos(6, 108); leggings_icon(x, y)
    if idx >= 1786:
        x, y = spos(8, 376); red_item(x, y)
    # tooltip "Iron Leggings" from ~1793
    if idx >= 1793:
        f = _font(_FM, 26)
        txt = "Iron Leggings"
        tw = d.textlength(txt, font=f)
        tx, ty = 1050, 360
        d.rectangle([tx - 6, ty - 6, tx + tw + 6, ty + 40], fill=(16, 0, 16, 240))
        d.rectangle([tx - 6, ty - 6, tx + tw + 6, ty + 40], outline=(90, 30, 160, 255), width=3)
        d.text((tx, ty), txt, font=f, fill=(255, 255, 255, 255))


def apply_overlays(img, idx, hud_state=None):
    img = draw_yt_ui(img, idx)
    img = draw_caption(img, idx)
    if hud_state:
        img = draw_hud(img, idx, hud_state)
    return img
