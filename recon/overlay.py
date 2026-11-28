import os
"""2D overlay compositing: burned-in captions, YouTube player chrome, HUD.

All elements are drawn programmatically with PIL (shapes + Roboto/Minecraft
fonts).  Geometry constants were measured from the reference recording.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'assets', 'fonts')
W, H = 1920, 1080

_font_cache = {}


def font(name, size):
    key = (name, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(os.path.join(FONTS, name), size)
    return _font_cache[key]


def roboto(size, weight='Regular'):
    return font('Roboto-%s.ttf' % weight, size)


def mc_font(size):
    return font('Minecraft.otf', size)


def to_rgba(img):
    if img.mode != 'RGBA':
        return img.convert('RGBA')
    return img


def composite(base_np, layer):
    """Composite RGBA PIL layer over HxWx3 uint8 numpy image."""
    if isinstance(layer, np.ndarray):
        lay = layer
    else:
        lay = np.asarray(layer)
    a = lay[..., 3:4].astype(np.float32) / 255.0
    out = base_np.astype(np.float32) * (1 - a) + lay[..., :3].astype(np.float32) * a
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ captions
CAP_X = 420            # text left edge
CAP_L1 = 952           # first line ascender y
CAP_LINE = 58          # line spacing
CAP_SIZE = 48          # font size
CAP_PLATE_L = 406      # plate left
CAP_PLATE_R_PAD = 14
CAP_PLATE_B = 1057     # plate bottom


def caption_layer(lines, dy=0, x=CAP_X, line1=CAP_L1, size=CAP_SIZE, spacing=CAP_LINE,
                  plate_l=CAP_PLATE_L, plate_b=CAP_PLATE_B, alpha=178,
                  color=(255, 255, 255)):
    """Return RGBA layer with the caption plate + text."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = roboto(size, 'Bold')
    # vertical placement: put glyph top (ascender) at line1+dy
    asc, desc = f.getmetrics()
    tops = [line1 + dy + i * spacing for i in range(len(lines))]
    # measure
    widths = [d.textlength(t, font=f) for t in lines]
    x1 = x + max(widths)
    plate_top = tops[0] - 7
    plate_bot = plate_b + dy
    d.rectangle([plate_l, plate_top, x1 + CAP_PLATE_R_PAD, plate_bot],
                fill=(0, 0, 0, alpha))
    for i, t in enumerate(lines):
        d.text((x, tops[i] - 6), t, font=f, fill=color + (255,))
    return lay


def caption_np(lines, dy=0, **kw):
    return np.asarray(caption_layer(lines, dy=dy, **kw))


# --------------------------------------------------------------- youtube UI
def _round_rect(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


def youtube_chrome(img, t_abs, progress=None, show_top=True, cursor=None):
    """Draw the YouTube player chrome (as seen while the mouse hovers)."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # ---- top gradient scrim
    if show_top:
        grad = np.zeros((120, 1, 4), np.uint8)
        for y in range(120):
            a = int(120 * max(0.0, 1.0 - y / 120.0) ** 1.6)
            grad[y, 0] = (0, 0, 0, a)
        g = Image.fromarray(np.repeat(grad, W, axis=1)).resize((W, 120))
        lay.alpha_composite(g, (0, 0))
        # title
        f = roboto(20, 'Regular')
        d.text((27, 10), "100 Players Simulate Minecraft's Deadliest Hunger Games!",
               font=f, fill=(255, 255, 255, 235))
        # top right icons: watch later (clock) + share
        cx, cy, r = 1853, 26, 10
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 235), width=2)
        d.line([cx, cy - 5, cx, cy + 1], fill=(255, 255, 255, 235), width=2)
        d.line([cx, cy + 1, cx + 4, cy + 3], fill=(255, 255, 255, 235), width=2)
        # share arrow
        d.line([1886, 32, 1896, 22], fill=(255, 255, 255, 235), width=3)
        d.polygon([(1898, 20), (1890, 21), (1897, 28)], fill=(255, 255, 255, 235))
    # ---- bottom gradient scrim
    grad = np.zeros((150, 1, 4), np.uint8)
    for y in range(150):
        a = int(165 * (y / 149.0) ** 1.5)
        grad[y, 0] = (0, 0, 0, a)
    g = Image.fromarray(np.repeat(grad, W, axis=1))
    lay.alpha_composite(g, (0, H - 150))
    # progress bar
    py = 1023
    d.line([12, py, W - 12, py], fill=(255, 255, 255, 60), width=3)
    if progress is None:
        progress = 0.0066
    px = 12 + progress * (W - 24)
    d.line([12, py, px, py], fill=(255, 0, 0, 230), width=3)
    d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(255, 0, 0, 255))
    # buttons row
    # pause
    d.rectangle([25, 1043, 29, 1060], fill=(255, 255, 255, 255))
    d.rectangle([34, 1043, 38, 1060], fill=(255, 255, 255, 255))
    # volume
    d.polygon([(76, 1047), (80, 1047), (85, 1042), (85, 1062), (80, 1057), (76, 1057)],
              fill=(255, 255, 255, 255))
    d.arc([83, 1044, 95, 1060], -60, 60, fill=(255, 255, 255, 255), width=2)
    d.line([86, 1050, 94, 1056], fill=(255, 255, 255, 255), width=2)
    d.line([94, 1050, 86, 1056], fill=(255, 255, 255, 255), width=2)
    # time pill
    tsec = t_abs
    cur = int(2 + tsec)
    ts = '%d:%02d' % (cur // 60, cur % 60)
    label = '%s / 2:36:10' % ts
    f = roboto(15, 'Medium')
    tw = d.textlength(label, font=f)
    x0 = 112
    _round_rect(d, [x0 - 12, 1036, x0 + tw + 12, 1072], 18, (0, 0, 0, 130))
    d.text((x0, 1041), label, font=f, fill=(255, 255, 255, 245))
    # right buttons
    _round_rect(d, [1758, 1036, 1902, 1072], 18, (0, 0, 0, 130))
    # CC
    d.rounded_rectangle([1773, 1043, 1794, 1062], radius=3, fill=(255, 255, 255, 255))
    d.text((1776, 1045), 'cc', font=roboto(12, 'Bold'), fill=(0, 0, 0, 255))
    # gear
    gcx, gcy = 1831, 1052
    d.ellipse([gcx - 6, gcy - 6, gcx + 6, gcy + 6], outline=(255, 255, 255, 255), width=3)
    for k in range(8):
        ang = k * np.pi / 4
        d.line([gcx + 7 * np.cos(ang), gcy + 7 * np.sin(ang),
                gcx + 10 * np.cos(ang), gcy + 10 * np.sin(ang)],
               fill=(255, 255, 255, 255), width=3)
    # fullscreen
    fx, fy = 1866, 1052
    for (sx, sy) in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        d.line([fx + sx * 7, fy + sy * 7, fx + sx * 7, fy + sy * 2],
               fill=(255, 255, 255, 255), width=3)
        d.line([fx + sx * 7, fy + sy * 7, fx + sx * 2, fy + sy * 7],
               fill=(255, 255, 255, 255), width=3)
    if cursor:
        draw_cursor(d, *cursor)
    return lay


def draw_cursor(d, x, y, scale=1.0):
    pts = [(0, 0), (0, 26), (6, 20), (10, 29), (14, 27), (10, 18), (17, 18)]
    s = scale
    p = [(x + px * s, y + py * s) for (px, py) in pts]
    d.polygon(p, fill=(255, 255, 255, 255), outline=(30, 30, 30, 255))


# --------------------------------------------------------------- minecraft
def mc_text(d, xy, text, size=16, fill=(255, 255, 255), shadow=(60, 60, 60)):
    f = mc_font(size)
    x, y = xy
    d.text((x + 1, y + 1), text, font=f, fill=shadow + (255,))
    d.text((x, y), text, font=f, fill=fill + (255,))


def mc_hud(img, sel_slot=0, hearts=10, hunger=10, xp=0.0, hotbar_items=None,
           hotbar_xy=(687, 1012), scale=3.0, chat=None, crosshair=None, hand_item=None,
           show=True):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if not show:
        return lay
    s = scale
    hx, hy = hotbar_xy
    slot = 20 * s
    # hotbar frame
    frame_w = 182 * s
    frame_h = 22 * s
    d.rectangle([hx - 1, hy + 1, hx + frame_w, hy + frame_h], fill=(0, 0, 0, 90))
    x = hx
    for i in range(9):
        sel = (i == sel_slot)
        d.rectangle([x, hy + 2, x + slot - 2, hy + 2 + slot - 3], fill=(40, 40, 40, 150))
        d.rectangle([x, hy + 2, x + slot - 2, hy + 2 + slot - 3],
                    outline=(190, 190, 190, 200) if not sel else (255, 255, 255, 255), width=2)
        if sel:
            d.rectangle([x - 2, hy, x + slot, hy + slot + 1], outline=(255, 255, 255, 255), width=3)
        x += slot
    if hotbar_items:
        for i, nm in enumerate(hotbar_items):
            if nm:
                icon = _item_icon(nm, int(slot * 0.7))
                if icon is not None:
                    lay.alpha_composite(icon, (hx + i * slot + int(slot * 0.15),
                                               hy + int(slot * 0.12)))
    # hearts + hunger + xp
    base_y = hy - 6 * s
    for i in range(hearts):
        cx = hx + i * 8 * s
        _heart(d, cx, base_y, s, full=True)
    for i in range(hunger):
        cx = hx + frame_w - 9 * s - i * 8 * s
        _drumstick(d, cx, base_y, s)
    # xp bar
    d.rectangle([hx, base_y + 10 * s + 2, hx + frame_w, base_y + 10 * s + 5],
                fill=(20, 40, 20, 160))
    d.rectangle([hx, base_y + 10 * s + 2, hx + frame_w * xp, base_y + 10 * s + 5],
                fill=(120, 240, 60, 220))
    if chat:
        y = 600
        for line in chat:
            tw = d.textlength(line, font=roboto(15))
            d.rectangle([2, y - 2, tw + 8, y + 18], fill=(0, 0, 0, 90))
            d.text((5, y), line, font=roboto(15), fill=(235, 235, 235, 235))
            y += 21
    if crosshair:
        cx, cy = crosshair
        d.line([cx - 9, cy, cx + 9, cy], fill=(240, 240, 240, 160), width=2)
        d.line([cx, cy - 9, cx, cy + 9], fill=(240, 240, 240, 160), width=2)
    return lay


def _heart(d, x, y, s, full=True):
    c = (230, 30, 30, 255) if full else (60, 60, 60, 255)
    pts = [(x + 4 * s, y + 1 * s), (x + 1 * s, y + 4 * s), (x + 1 * s, y + 7 * s),
           (x + 5 * s, y + 10 * s), (x + 9 * s, y + 7 * s), (x + 9 * s, y + 4 * s)]
    d.polygon(pts, fill=c)


def _drumstick(d, x, y, s):
    d.ellipse([x + 1 * s, y + 1 * s, x + 8 * s, y + 8 * s], fill=(196, 148, 96, 255))
    d.line([x + 6 * s, y + 7 * s, x + 10 * s, y + 10 * s], fill=(230, 230, 220, 255), width=int(2 * s))


def _item_icon(name, size):
    """Small item icons rendered from the atlas."""
    import atlas
    rect = atlas.A_RECTS.get(name) if hasattr(atlas, 'A_RECTS') else None
    return None


def nametag(img, text, xy, size=16, bg=True):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = mc_font(size)
    tw = d.textlength(text, font=f)
    x, y = xy
    if bg:
        d.rectangle([x - 3, y - 2, x + tw + 3, y + size + 3], fill=(0, 0, 0, 110))
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255))
    return lay


def difficulty_card(img, level='Easy', cx=960, cy=560, w=560, h=132, scale=1.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0 = cx - w / 2, cy - h / 2
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(120, 120, 120, 255))
    d.rectangle([x0 + 3, y0 + 3, x0 + w - 3, y0 + h - 3], fill=(178, 178, 178, 255))
    d.rectangle([x0 + 8, y0 + 8, x0 + w - 8, y0 + h - 8], outline=(90, 90, 90, 255), width=2)
    f = mc_font(44)
    d.text((x0 + 40, y0 + 40), 'Difficulty: ', font=f, fill=(255, 255, 255, 255))
    off = d.textlength('Difficulty: ', font=f)
    col = (80, 230, 80) if level == 'Easy' else (230, 60, 60)
    d.text((x0 + 40 + off, y0 + 40), level, font=f, fill=col + (255,))
    return lay


def big_text(img, text, xy, size=64, color=(250, 250, 60), outline=(40, 40, 20), font_name='Minecraft.otf'):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font(font_name, size)
    x, y = xy
    for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (-2, -2), (2, -2), (-2, 2)]:
        d.text((x + ox, y + oy), text, font=f, fill=outline + (255,))
    d.text((x, y), text, font=f, fill=color + (255,))
    return lay


# ------------------------------------------------------------ colour grade
_GRADE = None


def load_grade(path=None):
    global _GRADE
    import json
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'grade.json')
    try:
        _GRADE = json.load(open(path))
    except Exception:
        _GRADE = {}
    return _GRADE


def grade(img, f):
    """Per-shot affine colour match (gain/offset per channel) from calibration."""
    if _GRADE is None:
        load_grade()
    if not _GRADE:
        return img
    import shots
    key = None
    for (a, b, fn) in shots.SHOTS:
        if a <= f < b:
            key = str(a)
            break
    g = _GRADE.get(key)
    if not g:
        return img
    gain = np.asarray(g['gain'], np.float32)
    off = np.asarray(g['off'], np.float32)
    damp = float(os.environ.get('GRADE_DAMP', '0'))
    if damp <= 0.0:
        return img
    gain = 1.0 + (gain - 1.0) * damp
    off = off * damp
    out = img.astype(np.float32) * gain + off
    return np.clip(out, 0, 255).astype(np.uint8)


# --------------------------------------------------------------- frame hook
def apply_frame(img, f, hud_fn=None):
    """Composite all overlays for global frame f onto an RGB numpy image."""
    import captions
    t = f / 30.0
    img = grade(img, f)
    # per-shot HUD first (captions sit above it, as in the reference)
    if hud_fn is not None:
        lay0 = hud_fn(img, f, t)
        if lay0 is not None:
            img = composite(img, lay0)
    # captions
    dy = 0
    for (a, b, lines, cdy) in captions.CAPTIONS:
        if a <= f < b:
            dy = cdy
            # chrome visible -> captions sit 70px higher
            chrome = any(x <= f < y for (x, y) in captions.CHROME_RANGES)
            if chrome:
                dy -= 70
            lay = caption_np(lines, dy=dy)
            img = composite(img, lay)
            break
    # youtube chrome
    for (a, b) in captions.CHROME_RANGES:
        if a <= f < b:
            progress = 0.0066 + (f / 30.0) / 9370.0
            lay = youtube_chrome(img, t, progress=progress)
            img = composite(img, lay)
            break
    return img
