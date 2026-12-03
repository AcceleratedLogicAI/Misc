"""2D overlay layer: subtitles, chat HUD, dialogs, hotbar, inventory,
YouTube player chrome and screen transitions.  All drawn procedurally with
PIL/numpy; geometry measured from the reference video's layout.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine.pixelfont import draw_text, draw_text_shadowed, text_width

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# ------------------------------------------------------------- subtitles
SUB_LEFT = 407          # left edge of subtitle boxes
SUB_LINE_H = 62         # per-line box height
SUB_BOTTOM = 1066       # bottom of the last line box
SUB_FONT_SIZE = 41      # sans-serif size
SUB_ALPHA = 0.60        # black box opacity

_font_cache = {}


def _sans(size):
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(FONT_PATH, size)
    return _font_cache[size]


def draw_subtitles(img, lines, alpha=SUB_ALPHA):
    """img: HxWx3 uint8. lines: list of str (max 2)."""
    if not lines:
        return img
    pil = Image.fromarray(img)
    overlay = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f = _sans(SUB_FONT_SIZE)
    n = len(lines)
    top = SUB_BOTTOM - n * SUB_LINE_H
    widths = [d.textlength(s, font=f) for s in lines]
    for i, s in enumerate(lines):
        y = top + i * SUB_LINE_H
        d.rectangle([SUB_LEFT, y, SUB_LEFT + widths[i] + 26, y + SUB_LINE_H - 1],
                    fill=(10, 10, 10, int(255 * alpha)))
        d.text((SUB_LEFT + 13, y + 8), s, font=f, fill=(255, 255, 255, 255))
    pil = Image.alpha_composite(pil.convert("RGBA"), overlay).convert("RGB")
    img[:] = np.asarray(pil)
    return img


# ------------------------------------------------------------- chat HUD
CHAT_LINES = [
    ("gohexon_: HU?", (255, 255, 255)),
    ("Evbo_: me and sharpness winning", (255, 255, 255)),
    ("Evbo_: me and sharpness winning", (255, 255, 255)),
    ("[Braceface] 10 Seconds - Until the Hunger Games begin!", (255, 255, 85)),
    ("tentee_: no", (255, 255, 255)),
    ("Giuseppecraft no", (255, 255, 255)),
    ("husks_: golem in the pocket", (255, 255, 255)),
]


def draw_chat(img, t, t0, t1, alpha=0.42, scale=2):
    if not (t0 <= t <= t1):
        return img
    pil = Image.fromarray(img)
    overlay = Image.new("RGBA", pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    lh = 20
    n = len(CHAT_LINES)
    # fade in
    a = min(1.0, (t - t0) / 0.4)
    maxw = 0
    for txt, col in CHAT_LINES:
        maxw = max(maxw, text_width(txt, scale))
    x0, y0 = 8, 1080 - 8 - n * lh
    d.rectangle([x0, y0, x0 + maxw + 24, 1072], fill=(0, 0, 0, int(255 * alpha * a)))
    for i, (txt, col) in enumerate(CHAT_LINES):
        fade = 1.0
        if i < n - 3:
            fade = 0.45
        c = tuple(int(v * fade) for v in col) + (int(255 * a),)
        _pix_text(d, x0 + 6, y0 + 4 + i * lh, txt, scale, c)
    pil = Image.alpha_composite(pil.convert("RGBA"), overlay).convert("RGB")
    img[:] = np.asarray(pil)
    return img


def _pix_text(d, x, y, s, scale, color):
    """Pixel font via PIL by filling rects."""
    from engine.pixelfont import G, GW, GH
    cx = x
    for ch in s:
        g = G.get(ch, G['?'])
        for ry in range(GH):
            row = g[ry]
            for rx in range(GW):
                if row[rx] == '1':
                    d.rectangle([cx + rx * scale, y + ry * scale,
                                 cx + rx * scale + scale - 1, y + ry * scale + scale - 1],
                                fill=color)
        cx += (GW + 1) * scale


# ------------------------------------------------------------- dialog
def draw_dialog(img, text, color, highlight=False, cursor=None):
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    x0, x1 = 410, 1500
    y0, y1 = 416, 628
    d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], fill=(0, 0, 0, 255))
    d.rectangle([x0, y0, x1, y1], fill=(148, 148, 148, 255))
    # subtle noise texture on panel
    rng = np.random.RandomState(7)
    noise = (rng.rand(y1 - y0, x1 - x0, 1) - 0.5) * 10
    full = np.asarray(pil).copy()
    full[y0:y1, x0:x1] = np.clip(
        full[y0:y1, x0:x1].astype(np.float32) + noise, 0, 255).astype(np.uint8)
    pil = Image.fromarray(full)
    d = ImageDraw.Draw(pil)
    # text
    s = "Difficulty: "
    tw = text_width(s, 4) + text_width(text, 4)
    tx = 960 - tw // 2
    ty = (y0 + y1) // 2 - 14
    _pix_text(d, tx, ty, s, 4, (255, 255, 255, 255))
    _pix_text(d, tx + text_width(s, 4), ty, text, 4, color + (255,))
    if highlight:
        d.rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], outline=(255, 255, 255, 255), width=3)
    if cursor is not None:
        cx, cy = cursor
        d.polygon([(cx, cy), (cx, cy + 22), (cx + 6, cy + 17), (cx + 10, cy + 26),
                   (cx + 14, cy + 24), (cx + 10, cy + 15), (cx + 17, cy + 15)],
                  fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    img[:] = np.asarray(pil)
    return img


# ------------------------------------------------------------- HUD: hotbar / hearts
def draw_hotbar(img, y_base=1080 - 44, selected=6, dim=0.0):
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    w = 9 * 40
    x0 = 960 - w // 2
    if dim > 0:
        d.rectangle([x0 - 2, y_base - 2, x0 + w + 2, y_base + 42],
                    fill=(0, 0, 0, int(255 * dim)))
    d.rectangle([x0, y_base, x0 + w, y_base + 40], fill=(60, 60, 60, 255))
    d.rectangle([x0 + 2, y_base + 2, x0 + w - 2, y_base + 38], fill=(139, 139, 139, 255))
    for i in range(9):
        d.rectangle([x0 + i * 40 + 2, y_base + 2, x0 + i * 40 + 38, y_base + 38],
                    outline=(86, 86, 86, 255))
    # selected slot highlight
    d.rectangle([x0 + selected * 40 - 1, y_base - 1, x0 + selected * 40 + 41, y_base + 41],
                outline=(255, 255, 255, 255), width=2)
    img[:] = np.asarray(pil)
    return img


def draw_hearts(img, y, count=10, x_center=960, dim=0.0):
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    w = count * 20
    x0 = x_center - w // 2 - 120
    for i in range(count):
        hx, hy = x0 + i * 20, y
        if i < 6:
            d.rectangle([hx + 4, hy + 2, hx + 8, hy + 6], fill=(255, 40, 40, 255))
            d.rectangle([hx + 10, hy + 2, hx + 14, hy + 6], fill=(255, 40, 40, 255))
            d.rectangle([hx + 2, hy + 4, hx + 16, hy + 10], fill=(255, 40, 40, 255))
            d.rectangle([hx + 4, hy + 10, hx + 14, hy + 12], fill=(200, 20, 20, 255))
            d.rectangle([hx + 6, hy + 12, hx + 12, hy + 14], fill=(160, 10, 10, 255))
        else:
            d.rectangle([hx + 4, hy + 2, hx + 8, hy + 6], fill=(60, 60, 60, 255))
            d.rectangle([hx + 10, hy + 2, hx + 14, hy + 6], fill=(60, 60, 60, 255))
            d.rectangle([hx + 2, hy + 4, hx + 16, hy + 10], fill=(60, 60, 60, 255))
            d.rectangle([hx + 4, hy + 10, hx + 14, hy + 12], fill=(45, 45, 45, 255))
    img[:] = np.asarray(pil)
    return img


# ------------------------------------------------------------- inventory GUI (final scene)
def draw_loot_gui(img, x0=1180, y0=170):
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    # chest/loot panel: 2 columns
    pw, ph = 200, 520
    d.rectangle([x0 - 6, y0 - 6, x0 + pw + 6, y0 + ph + 6], fill=(20, 20, 20, 255))
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(198, 198, 198, 255))
    d.rectangle([x0 + 4, y0 + 4, x0 + pw - 4, y0 + ph - 4], fill=(170, 170, 170, 255))
    slot = 44
    for r in range(3):
        for c in range(2):
            sx = x0 + 10 + c * slot + 8
            sy = y0 + 10 + r * slot + 8
            d.rectangle([sx, sy, sx + slot - 8, sy + slot - 8], fill=(139, 139, 139, 255))
            d.rectangle([sx - 2, sy - 2, sx + slot - 6, sy + slot - 6],
                        outline=(255, 255, 255, 255))
    for r in range(3, 6):
        for c in range(2):
            sx = x0 + 10 + c * slot + 8
            sy = y0 + 10 + r * slot + 8
            d.rectangle([sx, sy, sx + slot - 8, sy + slot - 8], fill=(139, 139, 139, 255))
            d.rectangle([sx - 2, sy - 2, sx + slot - 6, sy + slot - 6],
                        outline=(255, 255, 255, 255))
    # sword icon in slot (0,0)
    sx, sy = x0 + 18, y0 + 18
    d.line([(sx + 4, sy + 30), (sx + 24, sy + 8)], fill=(200, 200, 210, 255), width=4)
    d.line([(sx + 2, sy + 26), (sx + 10, sy + 34)], fill=(120, 90, 40, 255), width=4)
    # rose icon bottom right slot
    sx, sy = x0 + 10 + slot + 8, y0 + 10 + 5 * slot + 8
    d.rectangle([sx + 12, sy + 16, sx + 20, sy + 24], fill=(200, 30, 40, 255))
    d.rectangle([sx + 16, sy + 24, sx + 20, sy + 34], fill=(40, 140, 40, 255))
    img[:] = np.asarray(pil)
    return img


# ------------------------------------------------------------- YouTube chrome
def draw_chrome(img, show=True):
    if not show:
        return img
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    # top-right: history clock + share arrow (white)
    cx, cy = 1862, 27
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], outline=(255, 255, 255, 235), width=3)
    d.line([(cx, cy), (cx, cy - 7)], fill=(255, 255, 255, 235), width=3)
    d.line([(cx, cy), (cx + 6, cy + 3)], fill=(255, 255, 255, 235), width=3)
    sx, sy = 1906, 27
    d.polygon([(sx - 10, sy + 2), (sx + 2, sy - 8), (sx + 2, sy - 2),
               (sx + 10, sy + 2), (sx + 2, sy + 6), (sx + 2, sy + 10)],
              fill=(255, 255, 255, 235))
    # bottom-right pill: CC, gear, collapse
    d.rounded_rectangle([1742, 1032, 1888, 1068], radius=18, fill=(30, 30, 30, 160))
    d.rounded_rectangle([1752, 1041, 1780, 1059], radius=4, outline=(255, 255, 255, 235), width=2)
    d.text((1756, 1042), "cc", font=_sans(13), fill=(255, 255, 255, 235))
    gx, gy = 1810, 1050
    d.ellipse([gx - 8, gy - 8, gx + 8, gy + 8], outline=(255, 255, 255, 235), width=3)
    d.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=(30, 30, 30, 235))
    for k in range(6):
        a = k * np.pi / 3
        d.line([(gx + 7 * np.cos(a), gy + 7 * np.sin(a)),
                (gx + 11 * np.cos(a), gy + 11 * np.sin(a))],
               fill=(255, 255, 255, 235), width=3)
    mx, my = 1862, 1050
    d.line([(mx - 8, my - 8), (mx - 2, my - 2)], fill=(255, 255, 255, 235), width=3)
    d.line([(mx + 8, my - 8), (mx + 2, my - 2)], fill=(255, 255, 255, 235), width=3)
    d.line([(mx - 8, my + 8), (mx - 2, my + 2)], fill=(255, 255, 255, 235), width=3)
    d.line([(mx + 8, my + 8), (mx + 2, my + 2)], fill=(255, 255, 255, 235), width=3)
    img[:] = np.asarray(pil)
    return img


def blur_frame(img, radius=24):
    import cv2
    return cv2.GaussianBlur(img, (0, 0), radius)


def white_flash(img, k):
    if k <= 0:
        return img
    import cv2
    return cv2.addWeighted(img, 1.0 - k, np.full_like(img, 255), k, 0)