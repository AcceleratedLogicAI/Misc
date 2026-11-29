"""YouTube full-screen player UI recreated from scratch: captions, title, controls, icons, cursor."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, '..', 'assets', 'fonts')
_fonts = {}


def font(size, weight='Regular'):
    k = (size, weight)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(FONT_DIR, f'Roboto-{weight}.ttf'), size)
    return _fonts[k]


# ------------------------------------------------------------------ captions
# Caption geometry (fitted against reference frames, see analysis/fit_captions.py)
CAP = {
    'size': 48,            # px font size
    'line_h': 58,        # distance between line boxes
    'pad_x': 12,           # horizontal padding of the background box
    'left': 408,           # x of box left edge
    'bottom_hidden': 1054, # y of bottom of last line box when controls hidden
    'bottom_shown': 984,   # when controls are shown
    'box_alpha': 0.75,
    'box_rgb': (8, 8, 8),
    'text_rgb': (255, 255, 255),
    'asc': 5,              # text y offset inside box
}


def caption_layer(lines_prev, lines_cur, scroll_u, bottom_y, alpha=1.0, n_scroll=2, W=1920, H=1080):
    """Render roll-up captions.

    lines_cur: list of lines currently displayed (2 lines).  During a transition the window
    scrolls up by n_scroll lines; scroll_u in [0,1] is the scroll progress (0=only previous).
    Returns RGBA uint8 (H, W, 4)."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(CAP['size'])
    lh = CAP['line_h']
    nvis = 2
    # build the full stack of lines: prev + cur (the new ones are appended underneath)
    if scroll_u < 1.0 and lines_prev:
        stack = list(lines_prev) + list(lines_cur[-n_scroll:]) if n_scroll < len(lines_cur) else list(lines_prev) + list(lines_cur)
        offset = scroll_u * n_scroll * lh
        first = len(stack) - nvis - n_scroll
    else:
        stack = list(lines_cur)
        offset = 0.0
        first = len(stack) - nvis
    win_top = bottom_y - nvis * lh
    # clip window: the caption window shows exactly nvis lines; lines outside are clipped
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for k, text in enumerate(stack):
        y = win_top + (k - first) * lh - offset
        if y < win_top - lh or y > bottom_y:
            continue
        tw = d.textlength(text, font=f)
        x0 = CAP['left']
        x1 = x0 + tw + 2 * CAP['pad_x']
        a = int(255 * CAP['box_alpha'] * alpha)
        ld.rectangle([x0, round(y), round(x1) - 1, round(y + lh) - 1], fill=CAP['box_rgb'] + (a,))
        ld.text((x0 + CAP['pad_x'], y + CAP['asc']), text, font=f, fill=CAP['text_rgb'] + (int(255 * alpha),))
    arr = np.array(layer)
    # clip to window
    yt = int(round(win_top))
    yb = int(round(bottom_y))
    arr[:max(yt, 0)] = 0
    arr[yb:] = 0
    return arr


# ------------------------------------------------------------------ chrome
def title_layer(alpha, W=1920, H=1080, text="100 Players Simulate Minecraft's Deadliest Hunger Games!"):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if alpha <= 0:
        return np.array(img)
    # top gradient shade
    g = np.zeros((H, W, 4), np.uint8)
    hh = 150
    ramp = (np.linspace(0.42, 0, hh) ** 1.6 * 255 * alpha).astype(np.uint8)
    g[:hh, :, 3] = ramp[:, None]
    img = Image.fromarray(g)
    d = ImageDraw.Draw(img)
    f = font(18)
    d.text((16, 13), text, font=f, fill=(255, 255, 255, int(235 * alpha)))
    return np.array(img)


def icons_layer(W=1920, H=1080, alpha=1.0):
    """Top-right watch-later (clock) and share (arrow) icons."""
    s = 4
    img = Image.new('RGBA', (W * 1, H * 1), (0, 0, 0, 0))
    big = Image.new('RGBA', (160 * s, 60 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    a = int(255 * alpha)
    # clock at centre (1853, 25) -> local (1853-1780, 25)
    cx, cy, r = (1853 - 1780) * s, 25 * s, 9.5 * s
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, a))
    d.line([cx, cy - 6 * s, cx, cy + 0.5 * s], fill=(30, 30, 30, a), width=int(2.2 * s))
    d.line([cx, cy, cx + 4 * s, cy + 3 * s], fill=(30, 30, 30, a), width=int(2.2 * s))
    # share arrow at (1890, 25)
    ox, oy = (1890 - 1780) * s, 25 * s
    pts = [(-9, 7), (-8, 1), (-4, -3), (2, -4), (2, -9), (10, -1), (2, 7), (2, 2), (-3, 2), (-7, 4)]
    d.polygon([(ox + x * s, oy + y * s) for x, y in pts], fill=(255, 255, 255, a))
    small = big.resize((160, 60), Image.LANCZOS)
    img.paste(small, (1780, 0), small)
    return np.array(img)


def controls_layer(alpha, time_text='0:02 / 2:36:10', progress_px=12, W=1920, H=1080):
    """Bottom control bar (shown at the start of the recording)."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if alpha <= 0:
        return np.array(img)
    g = np.zeros((H, W, 4), np.uint8)
    hh = 200
    ramp = (np.linspace(0, 0.55, hh) ** 1.5 * 255 * alpha).astype(np.uint8)
    g[H - hh:, :, 3] = ramp[:, None]
    img = Image.fromarray(g)
    s = 4
    big = Image.new('RGBA', (W * s // 2, 90 * s), (0, 0, 0, 0))
    # we draw left and right groups separately at 4x and downsample
    def pill(dd, x0, y0, x1, y1, col):
        r = (y1 - y0) / 2
        dd.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=col)

    a = int(255 * alpha)
    L = Image.new('RGBA', (300 * s, 70 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    pill(d, 8 * s, 14 * s, 56 * s, 62 * s, (40, 40, 40, int(140 * alpha)))
    pill(d, 60 * s, 14 * s, 108 * s, 62 * s, (40, 40, 40, int(140 * alpha)))
    pill(d, 112 * s, 14 * s, 232 * s, 62 * s, (40, 40, 40, int(140 * alpha)))
    # pause bars
    d.rectangle([25 * s, 30 * s, 29 * s, 46 * s], fill=(255, 255, 255, a))
    d.rectangle([35 * s, 30 * s, 39 * s, 46 * s], fill=(255, 255, 255, a))
    # muted speaker
    d.polygon([(74 * s, 34 * s), (79 * s, 34 * s), (85 * s, 28 * s), (85 * s, 48 * s), (79 * s, 42 * s), (74 * s, 42 * s)], outline=(255, 255, 255, a), width=int(1.8 * s))
    d.line([(88 * s, 33 * s), (96 * s, 43 * s)], fill=(255, 255, 255, a), width=int(1.8 * s))
    d.line([(96 * s, 33 * s), (88 * s, 43 * s)], fill=(255, 255, 255, a), width=int(1.8 * s))
    d.text((128 * s, 29 * s), time_text, font=font(14 * s, 'Medium'), fill=(255, 255, 255, a))
    Ls = L.resize((300, 70), Image.LANCZOS)
    img.paste(Ls, (0, H - 79), Ls)
    R = Image.new('RGBA', (200 * s, 70 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(R)
    pill(d, 34 * s, 14 * s, 180 * s, 62 * s, (40, 40, 40, int(140 * alpha)))
    # CC box
    d.rounded_rectangle([52 * s, 30 * s, 72 * s, 46 * s], radius=2 * s, fill=(255, 255, 255, a))
    d.text((55 * s, 31 * s), 'CC', font=font(10 * s, 'Medium'), fill=(30, 30, 30, a))
    # gear
    gx, gy = 101 * s, 38 * s
    for k in range(8):
        ang = k * math.pi / 4
        d.line([(gx + 6 * s * math.cos(ang), gy + 6 * s * math.sin(ang)), (gx + 10 * s * math.cos(ang), gy + 10 * s * math.sin(ang))], fill=(255, 255, 255, a), width=int(3.2 * s))
    d.ellipse([gx - 7.5 * s, gy - 7.5 * s, gx + 7.5 * s, gy + 7.5 * s], outline=(255, 255, 255, a), width=int(2 * s))
    d.ellipse([gx - 3 * s, gy - 3 * s, gx + 3 * s, gy + 3 * s], outline=(255, 255, 255, a), width=int(1.8 * s))
    # exit fullscreen arrows
    ex, ey = 141 * s, 38 * s
    for sx, sy in ((-1, -1), (1, 1)):
        d.line([(ex + sx * 2 * s, ey + sy * 2 * s), (ex + sx * 8 * s, ey + sy * 8 * s)], fill=(255, 255, 255, a), width=int(1.8 * s))
        d.line([(ex + sx * 2 * s, ey + sy * 2 * s), (ex + sx * 2 * s, ey + sy * 7 * s)], fill=(255, 255, 255, a), width=int(1.8 * s))
        d.line([(ex + sx * 2 * s, ey + sy * 2 * s), (ex + sx * 7 * s, ey + sy * 2 * s)], fill=(255, 255, 255, a), width=int(1.8 * s))
    Rs = R.resize((200, 70), Image.LANCZOS)
    img.paste(Rs, (W - 200, H - 79), Rs)
    d = ImageDraw.Draw(img)
    # progress bar
    y = H - 102
    d.rectangle([12, y, W - 12, y + 2], fill=(110, 110, 110, int(170 * alpha)))
    d.rectangle([12, y, 12 + progress_px, y + 2], fill=(255, 0, 51, a))
    d.ellipse([12 + progress_px - 6, y - 5, 12 + progress_px + 6, y + 7], fill=(255, 0, 51, a))
    return np.array(img)


def cursor_layer(x, y, W=1920, H=1080, scale=1.0):
    """Standard arrow cursor (white with black outline)."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    s = 4
    pts = [(0, 0), (0, 17), (4, 13), (7, 20), (9.5, 19), (6.5, 12.5), (12, 12.5)]
    big = Image.new('RGBA', (16 * s, 24 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    P = [(1 * s + px * s * scale, 1 * s + py * s * scale) for px, py in pts]
    d.polygon(P, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=int(1.3 * s))
    sm = big.resize((16, 24), Image.LANCZOS)
    img.paste(sm, (int(x) - 1, int(y) - 1), sm)
    return np.array(img)


def exit_button_layer(alpha=1.0, W=1920, H=1080):
    """Round 'x' button shown at top centre when the mouse moves in full screen."""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    s = 4
    big = Image.new('RGBA', (60 * s, 60 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.ellipse([7 * s, 7 * s, 53 * s, 53 * s], fill=(48, 48, 52, int(230 * alpha)))
    d.line([(24 * s, 24 * s), (36 * s, 36 * s)], fill=(255, 255, 255, int(255 * alpha)), width=int(2.2 * s))
    d.line([(36 * s, 24 * s), (24 * s, 36 * s)], fill=(255, 255, 255, int(255 * alpha)), width=int(2.2 * s))
    sm = big.resize((60, 60), Image.LANCZOS)
    img.paste(sm, (960 - 30, 69 - 30), sm)
    return np.array(img)


def over(base, rgba):
    """Alpha-composite RGBA uint8 layer over RGB uint8 base (in place, returns base)."""
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    if not a.any():
        return base
    m = a[..., 0] > 0
    b = base[m].astype(np.float32)
    base[m] = (b * (1 - a[m]) + rgba[m][:, :3].astype(np.float32) * a[m] + 0.5).astype(np.uint8)
    return base
