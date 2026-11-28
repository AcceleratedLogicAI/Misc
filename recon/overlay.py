"""2D overlay layers: YouTube player chrome, burned-in captions, Minecraft HUD.

Everything is drawn from primitives (PIL vector/text drawing + numpy masks).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080

FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

_cache = {}


def _font(path, size):
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def _squeeze(img, fx):
    """Horizontal squeeze of an RGBA layer."""
    if abs(fx - 1.0) < 1e-6:
        return img
    w, h = img.size
    return img.resize((max(1, int(round(w * fx))), h), Image.LANCZOS)


# ---------------------------------------------------------------------------
# captions (burned-in subtitles of the source video)
# ---------------------------------------------------------------------------
FONT_SIZE = 46
CAP_SQUEEZE = 0.80
CAP_X = 423
CAP_BOX_ALPHA = 0.74
CAP_BASELINES = (917, 976)
CAP_PAD_X = 16
CAP_PAD_TOP = 12
CAP_PAD_BOTTOM = 11
CAP_LINE_GAP = 59


def _caption_layer(lines, y_off=0):
    key = ('cap', tuple(lines), y_off)
    if key in _cache:
        return _cache[key]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = _font(FONT_BOLD, FONT_SIZE)
    widths = []
    for ln in lines:
        bb = f.getbbox(ln)
        widths.append(bb[2] - bb[0])
    for i, ln in enumerate(lines):
        baseline = CAP_BASELINES[i] + y_off
        cap_h = int(round(FONT_SIZE * 0.729))
        # each line gets its own box
        wpx = int(round(d.textlength(ln, font=f)))
        tw = int(round(wpx * CAP_SQUEEZE))
        x0 = CAP_X - CAP_PAD_X
        x1 = CAP_X + tw + CAP_PAD_X
        y0 = baseline - cap_h - CAP_PAD_TOP
        y1 = baseline + CAP_PAD_BOTTOM
        d.rounded_rectangle([x0, y0, x1, y1], radius=3,
                            fill=(0, 0, 0, int(255 * CAP_BOX_ALPHA)))
    for i, ln in enumerate(lines):
        baseline = CAP_BASELINES[i] + y_off
        tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((CAP_X, baseline), ln, font=f, fill=(255, 255, 255, 255), anchor='ls')
        tmp = _squeeze(tmp, CAP_SQUEEZE)
        layer.alpha_composite(tmp, (0, 0))
    _cache[key] = layer
    return layer


def draw_caption(img, lines, y_off=0):
    if not lines:
        return img
    layer = _caption_layer(lines, y_off)
    out = Image.fromarray(img).convert('RGBA')
    out = Image.alpha_composite(out, layer)
    return np.array(out.convert('RGB'))


# ---------------------------------------------------------------------------
# YouTube chrome
# ---------------------------------------------------------------------------
TITLE = "100 Players Simulate Minecraft's Deadliest Hunger Games!"


def _round_pill(d, box, radius, fill):
    d.rounded_rectangle(box, radius=radius, fill=fill)


def _chrome_layer(alpha=1.0, time_text="0:02 / 2:36:10"):
    key = ('chrome', round(alpha, 3), time_text)
    if key in _cache:
        return _cache[key]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    # --- top gradient (very subtle) ---
    grad = Image.new('RGBA', (W, 120), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(120):
        v = int(60 * (1 - y / 120.0) ** 2 * alpha)
        gd.line([(0, y), (W, y)], fill=(0, 0, 0, v))
    layer.paste(grad, (0, 0), grad)
    d = ImageDraw.Draw(layer)
    # --- title ---
    f = _font(FONT_REG, 18)
    tmp = Image.new('RGBA', (W, 80), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((20, 16), TITLE, font=f, fill=(255, 255, 255, a), anchor='la')
    tmp = _squeeze(tmp, 0.855)
    layer.alpha_composite(tmp, (0, 0))
    d = ImageDraw.Draw(layer)
    # --- top right icons: watch later (clock) + share (arrow) ---
    wc = (255, 255, 255, a)
    cx, cy = 1852, 25
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=wc, width=2)
    d.line([(cx, cy - 5), (cx, cy + 1), (cx + 4, cy + 3)], fill=wc, width=2)
    sx, sy = 1890, 25
    d.line([(sx - 8, sy + 1), (sx + 7, sy + 1)], fill=wc, width=2)
    d.polygon([(sx + 7, sy + 1), (sx + 2, sy - 3), (sx + 2, sy + 5)], fill=wc)
    d.line([(sx - 7, sy + 1), (sx - 7, sy + 7)], fill=wc, width=2)
    d.line([(sx - 7, sy + 7), (sx + 7, sy + 7)], fill=wc, width=2)
    # --- timeline ---
    tl_y = 1019
    d.line([(0, tl_y + 2), (1908, tl_y + 2)], fill=(80, 80, 80, int(200 * alpha)), width=4)
    # buffered / hover highlight
    d.ellipse([6, tl_y - 5, 20, tl_y + 9], fill=(255, 0, 0, a))
    # --- bottom left pills ---
    pill = (16, 16, 16, int(170 * alpha))
    _round_pill(d, [12, 1032, 52, 1072], 20, pill)
    _round_pill(d, [64, 1032, 104, 1072], 20, pill)
    _round_pill(d, [113, 1032, 230, 1072], 20, pill)
    # pause icon
    d.rounded_rectangle([25, 1043, 30, 1061], radius=1, fill=wc)
    d.rounded_rectangle([34, 1043, 39, 1061], radius=1, fill=wc)
    # mute icon (speaker + x)
    d.polygon([(72, 1048), (76, 1048), (81, 1043), (81, 1061), (76, 1056), (72, 1056)], fill=wc)
    d.line([(84, 1048), (90, 1056)], fill=wc, width=2)
    d.line([(90, 1048), (84, 1056)], fill=wc, width=2)
    # time text
    f2 = _font(FONT_REG, 13)
    tmp = Image.new('RGBA', (W, 60), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    td.text((120, 1043), time_text, font=f2, fill=wc, anchor='la')
    tmp = _squeeze(tmp, 0.88)
    layer.alpha_composite(tmp, (0, 0))
    d = ImageDraw.Draw(layer)
    # --- bottom right pill with CC / settings / fullscreen ---
    _round_pill(d, [1746, 1032, 1908, 1072], 20, pill)
    # CC
    d.rounded_rectangle([1760, 1039, 1786, 1060], radius=3, fill=(255, 255, 255, a))
    fc = _font(FONT_BOLD, 10)
    td = ImageDraw.Draw(layer)
    td.text((1773, 1049), "CC", font=fc, fill=(30, 30, 30, a), anchor='mm')
    # gear
    gx, gy = 1813, 1052
    for k in range(8):
        ang = k * math.pi / 4
        d.line([(gx + 6 * math.cos(ang), gy + 6 * math.sin(ang)),
                (gx + 9 * math.cos(ang), gy + 9 * math.sin(ang))], fill=wc, width=3)
    d.ellipse([gx - 6, gy - 6, gx + 6, gy + 6], outline=wc, width=2)
    d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=wc)
    # fullscreen brackets
    fx0, fy0, fx1, fy1 = 1860, 1042, 1884, 1062
    for (ax, ay, dxs, dys) in [(fx0, fy0, 1, 1), (fx1, fy0, -1, 1), (fx0, fy1, 1, -1), (fx1, fy1, -1, -1)]:
        d.line([(ax, ay), (ax + 6 * dxs, ay)], fill=wc, width=2)
        d.line([(ax, ay), (ax, ay + 6 * dys)], fill=wc, width=2)
    _cache[key] = layer
    return layer


def _cursor_layer(alpha=1.0):
    if ('cursor', alpha) in _cache:
        return _cache[('cursor', alpha)]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    x, y = 1478, 352
    pts = [(0, 0), (0, 17), (4, 13), (7, 20), (10, 19), (7, 12), (12, 12)]
    poly = [(x + px, y + py) for px, py in pts]
    d.polygon(poly, fill=(255, 255, 255, a), outline=(20, 20, 20, a))
    d.line(poly + [poly[0]], fill=(30, 30, 30, a), width=1)
    _cache[('cursor', alpha)] = layer
    return layer


def draw_chrome(img, frame, fade_from=66, fade_len=12):
    if frame >= fade_from + fade_len:
        return img
    if frame >= fade_from:
        alpha = 1.0 - (frame - fade_from) / fade_len
    else:
        alpha = 1.0
    out = Image.fromarray(img).convert('RGBA')
    out = Image.alpha_composite(out, _chrome_layer(alpha))
    out = Image.alpha_composite(out, _cursor_layer(min(1.0, alpha * 1.2)))
    return np.array(out.convert('RGB'))


# ---------------------------------------------------------------------------
# Minecraft HUD
# ---------------------------------------------------------------------------
HEART = [
    "0110110",
    "1111111",
    "1111111",
    "1111111",
    "0111110",
    "0011100",
    "0001000",
]


def _sprite(rows, colors, scale=1):
    h = len(rows); w = len(rows[0])
    arr = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                arr[y, x] = colors[ch]
    im = Image.fromarray(arr, 'RGBA')
    if scale != 1:
        im = im.resize((w * scale, h * scale), Image.NEAREST)
    return im


ITEM_ICONS = {}


def _hud_layer(flags):
    key = ('hud', tuple(sorted(flags.items())))
    if key in _cache:
        return _cache[key]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    S = 2  # Minecraft GUI scale 2 @1080p
    slot = 20 * S
    n = 9
    width = n * slot
    x0 = (W - width) // 2
    y0 = 1038
    d.rounded_rectangle([x0 - 2, y0 - 2, x0 + width + 2, y0 + slot + 2], radius=2,
                        fill=(0, 0, 0, 130), outline=(170, 170, 170, 210), width=2)
    for i in range(n):
        d.rectangle([x0 + i * slot, y0, x0 + (i + 1) * slot, y0 + slot],
                    outline=(118, 118, 118, 210), width=2)
        d.rectangle([x0 + i * slot + 2, y0 + 2, x0 + (i + 1) * slot - 2, y0 + slot - 2],
                    fill=(96, 96, 96, 80))
    sel = flags.get('sel', 0)
    d.rectangle([x0 + sel * slot - 3, y0 - 3, x0 + (sel + 1) * slot + 3, y0 + slot + 3],
                outline=(245, 245, 245, 245), width=3)
    # hearts (left) and hunger (right)
    hh = 7 * S
    hy = y0 - hh - 8
    col = {'1': (196, 20, 30, 240)}
    hp = flags.get('hp', 20)
    hxs = []
    for i in range(10):
        im = _sprite(HEART, col, scale=S)
        hxs.append(x0 + i * (7 * S + 2))
        layer.alpha_composite(im, (hxs[-1], hy))
    # hunger drumsticks mirrored on the right
    for i in range(10):
        hx = x0 + width - (i + 1) * (7 * S + 2) + 2
        filled = flags.get('food', 20) >= (10 - i) * 2
        if filled:
            d.polygon([(hx, hy + 12), (hx + 3, hy + 3), (hx + 9, hy + 1), (hx + 13, hy + 6),
                       (hx + 10, hy + 13), (hx + 4, hy + 14)], fill=(190, 124, 56, 240))
            d.polygon([(hx + 10, hy + 10), (hx + 13, hy + 13), (hx + 11, hy + 15)],
                      fill=(232, 226, 210, 240))
    # xp bar
    d.rectangle([x0, y0 - 8, x0 + width, y0 - 2], fill=(16, 16, 16, 190))
    d.rectangle([x0 + 1, y0 - 7, x0 + int(width * 0.62), y0 - 3], fill=(126, 226, 88, 220))
    # crosshair
    cx, cy = W // 2, H // 2
    d.line([(cx - 9, cy), (cx + 9, cy)], fill=(236, 236, 236, 180), width=2)
    d.line([(cx, cy - 9), (cx, cy + 9)], fill=(236, 236, 236, 180), width=2)
    # large held-item icon (bottom right): isometric blue block
    if flags.get('banner', 1):
        cx, cy = 1520, 812
        a, b, hh = 92, 54, 112
        top = [(cx, cy - b), (cx + a, cy), (cx, cy + b), (cx - a, cy)]
        left = [(cx - a, cy), (cx, cy + b), (cx, cy + b + hh), (cx - a, cy + hh)]
        right = [(cx + a, cy), (cx, cy + b), (cx, cy + b + hh), (cx + a, cy + hh)]
        d.polygon(left, fill=(38, 56, 158, 255))
        d.polygon(right, fill=(24, 36, 116, 255))
        d.polygon(top, fill=(86, 116, 232, 255))
        for poly, col in ((left, (18, 26, 84, 255)), (right, (18, 26, 84, 255)),
                          (top, (58, 82, 190, 255))):
            d.line(poly + [poly[0]], fill=col, width=3)
        # subtle sheen on the top face
        d.line([(cx - a + 16, cy), (cx, cy - b + 12)], fill=(126, 152, 250, 200), width=4)
        d.line([(cx, cy - b + 12), (cx + a - 16, cy)], fill=(112, 138, 240, 160), width=3)
    _cache[key] = layer
    return layer


def draw_hud(img, flags):
    layer = _hud_layer(flags)
    out = Image.fromarray(img).convert('RGBA')
    out = Image.alpha_composite(out, layer)
    return np.array(out.convert('RGB'))


def draw_chat(img, lines, y0=None):
    """Bottom-left Minecraft chat log."""
    if not lines:
        return img
    out = Image.fromarray(img).convert('RGBA')
    d = ImageDraw.Draw(out)
    f = _font(FONT_MONO, 15)
    if y0 is None:
        y0 = 620
    # translucent panel
    d.rectangle([4, y0 - 8, 620, y0 + len(lines) * 16 + 4], fill=(0, 0, 0, 60))
    for i, (txt, col) in enumerate(lines):
        y = y0 + i * 16
        # drop shadow then text
        d.text((11, y + 1), txt, font=f, fill=(40, 40, 40, 220))
        d.text((10, y), txt, font=f, fill=col + (240,))
    return np.array(out.convert('RGB'))


def draw_toast(img, label, value, color, alpha=1.0):
    """Minecraft advancement-style toast (Difficulty: Easy / Hardcore)."""
    out = Image.fromarray(img).convert('RGBA')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    a = int(255 * alpha)
    x0, y0, x1, y1 = 1310, 706, 1690, 790
    d.rectangle([x0, y0, x1, y1], fill=(40, 40, 40, a), outline=(210, 210, 210, a), width=2)
    d.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], fill=(30, 30, 30, a))
    f = _font(FONT_REG, 22)
    d.text((x0 + 60, y0 + 26), label, font=f, fill=(235, 235, 235, a))
    tw = d.textlength(label, font=f)
    d.text((x0 + 60 + tw + 8, y0 + 26), value, font=f, fill=color + (a,))
    # small item frame
    d.rectangle([x0 + 14, y0 + 20, x0 + 52, y0 + 58], fill=(60, 60, 60, a))
    return np.array(Image.alpha_composite(out, layer).convert('RGB'))


def draw_countdown(img, text, alpha=1.0):
    out = Image.fromarray(img).convert('RGBA')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = _font(FONT_BOLD, 64)
    d.text((W // 2, 500), text, font=f, fill=(255, 220, 60, int(255 * alpha)), anchor='mm')
    return np.array(Image.alpha_composite(out, layer).convert('RGB'))


def draw_vignette_dark(img, amount):
    out = img.astype(np.float32)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.41
    v = 1.0 - amount * (r ** 2)
    return np.clip(out * v[:, :, None], 0, 255).astype(np.uint8)


def draw_item_name(img, name):
    out = Image.fromarray(img).convert('RGBA')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = _font(FONT_REG, 20)
    d.text((W // 2, 880), name, font=f, fill=(150, 150, 150, 210), anchor='mm')
    return np.array(Image.alpha_composite(out, layer).convert('RGB'))


def draw_crafting(img):
    """Minecraft crafting-table GUI overlay (drawn as a wooden panel)."""
    out = Image.fromarray(img).convert('RGBA')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pw, ph = 600, 460
    x0, y0 = 900, 200
    d.rectangle([x0, y0, x0 + pw, y0 + ph], fill=(198, 168, 130, 255), outline=(60, 45, 30, 255), width=4)
    d.rectangle([x0 + 10, y0 + 10, x0 + pw - 10, y0 + ph - 10], fill=(176, 146, 110, 255))
    f = _font(FONT_REG, 18)
    d.text((x0 + 24, y0 + 26), "Crafting", font=f, fill=(70, 55, 40, 255))
    # 3x3 grid + result
    gs = 52
    gx, gy = x0 + 60, y0 + 90
    for i in range(3):
        for j in range(3):
            d.rectangle([gx + j * gs, gy + i * gs, gx + (j + 1) * gs, gy + (i + 1) * gs],
                        outline=(90, 75, 55, 255), width=2, fill=(150, 124, 92, 255))
    d.rectangle([gx + 3 * gs + 60, gy + gs, gx + 3 * gs + 60 + gs, gy + 2 * gs],
                outline=(90, 75, 55, 255), width=2, fill=(150, 124, 92, 255))
    # player inventory slots
    for i in range(2):
        for j in range(9):
            d.rectangle([gx + j * gs, gy + 3 * gs + 40 + i * gs,
                         gx + (j + 1) * gs, gy + 4 * gs + 40 + i * gs],
                        outline=(90, 75, 55, 255), width=2, fill=(150, 124, 92, 255))
    return np.array(Image.alpha_composite(out, layer).convert('RGB'))
