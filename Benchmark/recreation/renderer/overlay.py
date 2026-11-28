"""
overlay.py -- 2D compositing: word-wrapped narration captions, a Minecraft-style
HUD (hearts / hunger / hotbar / xp / crosshair / bag timer), chat log, the chest
GUI, and post-processing (bloom, vignette, grade, supersampled resize).

Everything is drawn procedurally with PIL -- no external assets.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_PATHS = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
]
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
MONO_R = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'


def font(size, bold=True, mono=False):
    p = MONO if mono else FONT_PATHS[0 if bold else 1]
    return ImageFont.truetype(p, size)


# ---------------------------------------------------------------------------
#  post processing
# ---------------------------------------------------------------------------
def tonemap_gamma(img):
    return np.clip(img, 0, 1) ** (1 / 2.2)


def bloom(img, thresh=0.78, amount=0.36, radius=9):
    lum = img @ np.array([0.299, 0.587, 0.114])
    m = np.clip(lum - thresh, 0, None)
    bright = img * m[..., None]
    small = Image.fromarray((np.clip(bright, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(radius))
    b = np.asarray(small).astype(np.float32) / 255.0
    return np.clip(img + b * amount, 0, 1)


def vignette(img, strength=0.28, power=2.2):
    h, w = img.shape[:2]
    yy = np.linspace(-1, 1, h)[:, None]
    xx = np.linspace(-1, 1, w)[None, :]
    r = np.sqrt(xx * xx * 0.85 + yy * yy)
    v = np.clip(1.0 - strength * np.clip(r - 0.35, 0, None) ** power, 0, 1)
    return img * v[..., None]


def vibrance(img, sat=1.0, vib=0.0):
    """push saturation, protecting already-saturated colours (vib) unlike a flat sat mul"""
    img = img.astype(np.float32)
    lum = (img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114)
    lum = lum[..., None]
    mx = img.max(axis=2)
    mn = img.min(axis=2)
    chroma = np.clip(mx - mn, 0, 1)[..., None]
    img = lum + (img - lum) * sat
    if vib:
        # extra boost weighted towards dull pixels (and kept away from clipping)
        w = (1.0 - chroma) * vib
        l2 = (img[..., 0] * 0.299 + img[..., 1] * 0.587 + img[..., 2] * 0.114)[..., None]
        img = img + (img - l2) * w
    return np.clip(img, 0, 1)


def grade(img, tint=(1.02, 1.0, 0.98), contrast=1.06, lift=0.012,
          sat=1.55, vib=0.55, exp=0.96):
    img = np.clip(img * exp, 0, 1)
    img = vibrance(img, sat=sat, vib=vib)
    img = img * np.array(tint, dtype=np.float32)[None, None, :]
    img = (img - 0.5) * contrast + 0.5 + lift
    return np.clip(img, 0, 1)


def to_display(img_lin):
    """linear float -> uint8 display image with bloom + tonemap + grade"""
    img = tonemap_gamma(img_lin)
    img = bloom(img)
    img = grade(img)
    img = vignette(img)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------------------
#  captions (narration)
# ---------------------------------------------------------------------------
def wrap_caption(text, fnt, maxw, draw):
    words = text.split()
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=fnt) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_caption(frame_img, text, W, H, fontsize=None, y_frac=0.845):
    """frame_img: PIL RGB. Draws the narration box with wrapped text."""
    d = ImageDraw.Draw(frame_img)
    fs = fontsize or int(H * 0.052)
    fnt = font(fs, bold=True)
    maxw = W * 0.60
    lines = wrap_caption(text, fnt, maxw, d)
    line_h = int(fs * 1.30)
    pad_x, pad_y = int(fs * 0.46), int(fs * 0.28)
    tw = max(d.textlength(l, font=fnt) for l in lines)
    bw = int(tw + pad_x * 2)
    bh = int(line_h * len(lines) + pad_y * 2)
    bx = int((W - bw) / 2)
    by = int(H * y_frac)
    box = Image.new('RGBA', (bw, bh), (10, 10, 10, 224))
    frame_img.paste(Image.alpha_composite(
        frame_img.crop((bx, by, bx + bw, by + bh)).convert('RGBA'), box).convert('RGB'), (bx, by))
    for i, ln in enumerate(lines):
        # subtle shadow then white text
        tx = bx + pad_x
        ty = by + pad_y + i * line_h + fs * 0.06
        d.text((tx + 2, ty + 2), ln, font=fnt, fill=(0, 0, 0))
        d.text((tx, ty), ln, font=fnt, fill=(255, 255, 255))
    return frame_img


def draw_title(frame_img, text, W, H):
    d = ImageDraw.Draw(frame_img)
    fnt = font(int(H * 0.0195), bold=True)
    x, y = int(W * 0.008), int(H * 0.012)
    d.text((x + 1, y + 1), text, font=fnt, fill=(0, 0, 0, 160))
    d.text((x, y), text, font=fnt, fill=(236, 236, 236))
    return frame_img


# ---------------------------------------------------------------------------
#  Minecraft-ish HUD
# ---------------------------------------------------------------------------
def _heart(d, x, y, s, filled=True, half=False):
    """8-bit style heart"""
    px = s / 11.0
    shape = [
        '01100000110',
        '11110001111',
        '11111111111',
        '11111111111',
        '11111111111',
        '01111111110',
        '00111111100',
        '00011111000',
        '00001110000',
        '00000100000',
        '00000000000',
    ]
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch != '1':
                continue
            if half and i > 5:
                continue
            col = (214, 24, 24) if filled else (48, 16, 16)
            if filled and (i < 2 and j < 3):
                col = (255, 96, 96)
            d.rectangle([x + i * px, y + j * px, x + (i + 1) * px - 0.2, y + (j + 1) * px - 0.2],
                        fill=col)


def _drumstick(d, x, y, s, filled=True):
    px = s / 11.0
    shape = [
        '00000111100',
        '00001111110',
        '00011221110',
        '00112221110',
        '01122211100',
        '01111111000',
        '00111110000',
        '00011100000',
        '00001000000',
    ]
    for j, row in enumerate(shape):
        for i, ch in enumerate(row):
            if ch == '0':
                continue
            if ch == '1':
                col = (150, 102, 52) if filled else (40, 30, 18)
            else:
                col = (222, 180, 120) if filled else (44, 34, 20)
            d.rectangle([x + i * px, y + j * px, x + (i + 1) * px - 0.2, y + (j + 1) * px - 0.2],
                        fill=col)


def _icon(d, kind, x, y, s, fill=(255, 255, 255)):
    if kind == 'sword':
        d.line([x + s * 0.18, y + s * 0.82, x + s * 0.78, y + s * 0.22], fill=(120, 200, 235), width=max(2, int(s * 0.14)))
        d.line([x + s * 0.62, y + s * 0.14, x + s * 0.86, y + s * 0.38], fill=(230, 245, 255), width=max(2, int(s * 0.12)))
        d.line([x + s * 0.12, y + s * 0.88, x + s * 0.34, y + s * 0.66], fill=(110, 80, 40), width=max(2, int(s * 0.14)))
    elif kind == 'sword_big':
        d.line([x + s * 0.12, y + s * 0.88, x + s * 0.86, y + s * 0.14], fill=(150, 225, 250), width=max(3, int(s * 0.16)))
        d.line([x + s * 0.58, y + s * 0.06, x + s * 0.94, y + s * 0.42], fill=(240, 250, 255), width=max(2, int(s * 0.14)))
        d.line([x + s * 0.05, y + s * 0.95, x + s * 0.30, y + s * 0.70], fill=(120, 88, 44), width=max(3, int(s * 0.16)))
    elif kind == 'apple':
        d.ellipse([x + s * 0.16, y + s * 0.24, x + s * 0.84, y + s * 0.9], fill=(196, 42, 42))
        d.line([x + s * 0.5, y + s * 0.3, x + s * 0.58, y + s * 0.08], fill=(88, 60, 30), width=max(2, int(s * 0.08)))
    elif kind == 'block':
        d.polygon([(x + s * 0.5, y + s * 0.05), (x + s * 0.95, y + s * 0.3), (x + s * 0.5, y + s * 0.55),
                   (x + s * 0.05, y + s * 0.3)], fill=(150, 190, 90))
        d.polygon([(x + s * 0.05, y + s * 0.3), (x + s * 0.5, y + s * 0.55), (x + s * 0.5, y + s * 0.97),
                   (x + s * 0.05, y + s * 0.72)], fill=(96, 74, 44))
        d.polygon([(x + s * 0.95, y + s * 0.3), (x + s * 0.5, y + s * 0.55), (x + s * 0.5, y + s * 0.97),
                   (x + s * 0.95, y + s * 0.72)], fill=(74, 56, 32))
    elif kind == 'pickaxe':
        d.line([x + s * 0.2, y + s * 0.85, x + s * 0.72, y + s * 0.3], fill=(140, 96, 50), width=max(2, int(s * 0.12)))
        d.line([x + s * 0.42, y + s * 0.18, x + s * 0.95, y + s * 0.42], fill=(190, 200, 210), width=max(2, int(s * 0.12)))


def draw_hotbar(frame_img, W, H, selected=0, items=None, scale=3.0):
    d = ImageDraw.Draw(frame_img)
    slot = int(20 * scale * H / 1080.0 * 1.0)
    slot = int(H * 0.0465)
    gap = 0
    total = slot * 9
    x0 = (W - total) // 2
    y0 = H - slot - int(H * 0.0215)
    # container
    pad = max(1, int(slot * 0.045))
    d.rectangle([x0 - pad, y0 - pad, x0 + total + pad, y0 + slot + pad], fill=(30, 30, 30))
    for i in range(9):
        x = x0 + i * slot
        d.rectangle([x, y0, x + slot, y0 + slot], outline=(94, 94, 94), width=max(1, slot // 22))
        d.rectangle([x + 2, y0 + 2, x + slot - 2, y0 + slot - 2], fill=(62, 62, 62))
    if items:
        for i, (kind, col) in enumerate(items):
            if i >= 9:
                break
            _icon(d, kind, x0 + i * slot + slot * 0.22, y0 + slot * 0.22, slot * 0.58,
                  fill=col or (255, 255, 255))
    # selection frame
    sx = x0 + selected * slot
    d.rectangle([sx - 3, y0 - 3, sx + slot + 3, y0 + slot + 3], outline=(230, 230, 230), width=max(2, slot // 14))
    return frame_img


def draw_status(frame_img, W, H, hearts=10, hunger=10, xp=0.42, level=3):
    d = ImageDraw.Draw(frame_img)
    slot = int(H * 0.0465)
    total = slot * 9
    x0 = (W - total) // 2
    y0 = H - slot - int(H * 0.0215)
    hs = int(slot * 0.78)
    hy = y0 - hs - int(H * 0.006)
    for i in range(10):
        _heart(d, x0 + i * int(slot * 1.05), hy, hs, filled=(i < hearts))
    hy2 = hy - int(hs * 0.92)
    drawn_bg = [(210, 160, 40), (214, 76, 20), (120, 86, 40)]
    xx = x0 + total - hs - 2
    d.rectangle([xx - 2, hy2, xx + hs + 2, hy2 + hs * 0.95], outline=(40, 30, 20), width=1)
    d.rectangle([xx, hy2 + 2, xx + hs, hy2 + hs * 0.9], fill=drawn_bg[2])
    # xp bar
    xp_y = y0 + slot + int(H * 0.0042)
    if xp_y < H - 4:
        d.rectangle([x0, xp_y, x0 + total, xp_y + max(2, H * 0.0045)], fill=(20, 40, 20))
        d.rectangle([x0, xp_y, x0 + total * xp, xp_y + max(2, H * 0.0045)], fill=(110, 220, 60))
    return frame_img


def draw_crosshair(frame_img, W, H, col=(235, 235, 235), alpha=190):
    d = ImageDraw.Draw(frame_img)
    c = (W // 2, H // 2)
    s = max(3, int(H * 0.011))
    w = max(1, int(H * 0.0022))
    d.line([c[0] - s, c[1], c[0] + s, c[1]], fill=col, width=w)
    d.line([c[0], c[1] - s, c[0], c[1] + s], fill=col, width=w)
    return frame_img


def draw_timer(frame_img, W, H, secs):
    d = ImageDraw.Draw(frame_img)
    fnt = font(int(H * 0.0165), bold=True)
    mm, ss = int(secs // 60), int(secs % 60)
    txt = "%d:%02d" % (mm, ss)
    x = W // 2
    y = H * 0.017
    tw = d.textlength(txt, font=fnt)
    d.text((x - tw / 2 + 1, y + 1), txt, font=fnt, fill=(0, 0, 0))
    d.text((x - tw / 2, y), txt, font=fnt, fill=(245, 245, 245))
    return frame_img


def draw_chat(frame_img, W, H, lines, fade=1.0):
    """lines: list of (text, colour) rendered bottom-left above the hotbar"""
    if fade <= 0.02:
        return frame_img
    d = ImageDraw.Draw(frame_img)
    fs = int(H * 0.0235)
    fnt = font(fs, bold=False)
    lh = int(fs * 1.22)
    base_y = H - int(H * 0.125) - lh * len(lines)
    for i, (text, col) in enumerate(lines):
        y = base_y + i * lh
        tw = d.textlength(text, font=fnt)
        x = int(W * 0.007)
        bg = Image.new('RGBA', (int(tw + fs * 0.5), lh), (0, 0, 0, int(105 * fade)))
        frame_img.paste(Image.alpha_composite(
            frame_img.crop((x, y, x + bg.width, y + bg.height)).convert('RGBA'), bg).convert('RGB'), (x, y))
        d.text((x + fs * 0.22 + 1, y + 1), text, font=fnt,
               fill=(0, 0, 0, int(255 * fade)))
        d.text((x + fs * 0.22, y), text, font=fnt,
               fill=(int(col[0]), int(col[1]), int(col[2]), int(255 * fade)))
    return frame_img


def draw_actionbar(frame_img, W, H, text, col=(255, 255, 60)):
    d = ImageDraw.Draw(frame_img)
    fnt = font(int(H * 0.030), bold=True)
    tw = d.textlength(text, font=fnt)
    x = (W - tw) / 2
    y = H * 0.665
    d.text((x + 2, y + 2), text, font=fnt, fill=(0, 0, 0))
    d.text((x, y), text, font=fnt, fill=col)
    return frame_img


def draw_fade(frame_img, alpha):
    if alpha <= 0.002:
        return frame_img
    ov = Image.new('RGB', frame_img.size, (255, 255, 255))
    return Image.blend(frame_img, ov, min(1.0, alpha))


def draw_black(frame_img, alpha):
    if alpha <= 0.002:
        return frame_img
    ov = Image.new('RGB', frame_img.size, (0, 0, 0))
    return Image.blend(frame_img, ov, min(1.0, alpha))


# ---------------------------------------------------------------------------
#  chest GUI
# ---------------------------------------------------------------------------
def draw_chest_gui(frame_img, W, H, s=1.0):
    """grey chest panel with slots; s scales with the viewport height"""
    fnt = font(int(H * 0.0205 * s), bold=False)
    lbl = 'Chest'
    d = ImageDraw.Draw(frame_img)
    slot = int(H * 0.0405 * s)
    gap = max(1, int(slot * 0.06))
    cols = 9
    grid_w = cols * slot + (cols - 1) * gap
    pad = int(slot * 0.55)
    head = int(slot * 1.00)
    rows_chest = 3
    rows_inv = 3
    modal_w = grid_w + pad * 2
    modal_h = pad * 2 + head + rows_chest * slot + (rows_chest - 1) * gap + int(slot * 0.95) \
        + int(slot * 0.35) + rows_inv * slot + (rows_inv - 1) * gap
    x0 = (W - modal_w) // 2
    y0 = int(H * 0.108)
    panel = Image.new('RGBA', (modal_w, modal_h), (198, 198, 198, 240))
    frame_img.paste(Image.alpha_composite(
        frame_img.crop((x0, y0, x0 + modal_w, y0 + modal_h)).convert('RGBA'), panel).convert('RGB'),
        (x0, y0))
    d.rectangle([x0, y0, x0 + modal_w, y0 + modal_h], outline=(70, 70, 70), width=max(2, int(2 * s)))
    d.rectangle([x0 + 2, y0 + 2, x0 + modal_w - 2, y0 + modal_h - 2], outline=(240, 240, 240), width=1)
    d.text((x0 + pad, y0 + int(pad * 0.45)), lbl, font=fnt, fill=(64, 64, 64))
    sy = y0 + head + int(pad * 0.4)

    def slots(rows, y):
        for r in range(rows):
            for c in range(cols):
                sx = x0 + pad + c * (slot + gap)
                yy = y + r * (slot + gap)
                d.rectangle([sx, yy, sx + slot, yy + slot], fill=(139, 139, 139))
                d.rectangle([sx, yy, sx + slot, yy + slot], outline=(55, 55, 55), width=1)
                d.rectangle([sx + slot * 0.86, yy + slot * 0.86, sx + slot, yy + slot], fill=(170, 170, 170))
        return y + rows * (slot + gap)

    y_after = slots(rows_chest, sy)
    d.text((x0 + pad, y_after + int(gap * 2)), 'Inventory', font=fnt, fill=(64, 64, 64))
    sy2 = y_after + int(slot * 0.35) + int(pad * 0.4)
    slots(rows_inv, sy2)
    return frame_img


# ---------------------------------------------------------------------------
#  full-frame title cards
# ---------------------------------------------------------------------------
def draw_difficulty_card(frame_img, W, H, alpha=1.0):
    """Minecraft-style 'Difficulty: Hardcore' splash box.

    alpha: 1.0 = fully shown, 0.0 = fully hidden (it is a fade-out ramp).
    """
    if alpha <= 0.02:
        return frame_img
    op = min(1.0, alpha)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fnt = font(int(H * 0.072), bold=True)
    label, value = "Difficulty: ", "Hardcore"
    x, y = int(W * 0.5), int(H * 0.50)
    tw_full = d.textlength(label + value, font=fnt)
    half_x = int(tw_full / 2) + int(W * 0.022)      # half-width of the box
    pad_y = int(H * 0.038)                           # half-height of the box
    # soft drop shadow
    for k, a in ((12, 55), (7, 85)):
        d.rectangle((x - half_x + k, y - pad_y + k, x + half_x + k, y + pad_y + k),
                    fill=(0, 0, 0, int(a * op)))
    rr = (x - half_x, y - pad_y, x + half_x, y + pad_y)
    d.rectangle(rr, fill=(214, 214, 214, int(248 * op)))
    d.rectangle(rr, outline=(55, 55, 55, int(255 * op)), width=max(2, int(H * 0.0045)))
    d.rectangle((x - half_x, y - pad_y, x + half_x, y - pad_y + int(H * 0.007)),
                fill=(255, 255, 255, int(215 * op)))
    d.rectangle((x - half_x, y + pad_y - int(H * 0.007), x + half_x, y + pad_y),
                fill=(150, 150, 150, int(200 * op)))
    tw = d.textlength(label + value, font=fnt)
    tx, ty = int(x - tw / 2), int(y - H * 0.040)
    d.text((tx + 3, ty + 3), label, font=fnt, fill=(30, 30, 30, int(150 * op)))
    d.text((tx, ty), label, font=fnt, fill=(48, 48, 48, int(255 * op)))
    off = d.textlength(label, font=fnt)
    d.text((tx + off + 3, ty + 3), value, font=fnt, fill=(90, 0, 0, int(150 * op)))
    d.text((tx + off, ty), value, font=fnt, fill=(150, 20, 20, int(255 * op)))
    return Image.alpha_composite(frame_img.convert('RGBA'), layer).convert('RGB')


def draw_game_banner(frame_img, W, H, alpha=1.0):
    """The '[SERVER] The 3rd Annual Hunger Games have officially begun!' chat banner."""
    if alpha <= 0.02:
        return frame_img
    op = min(1.0, alpha)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fnt = font(int(H * 0.0235), bold=True)
    big = font(int(H * 0.042), bold=True)
    lines = [("The 3rd Annual Hunger Games have", (85, 255, 85)),
             ("officially begun!", (85, 255, 85))]
    x = int(W * 0.012)
    y = int(H * 0.345)
    # translucent chat backing
    lh = int(H * 0.030)
    wmax = max(d.textlength(t, font=fnt) for t, _ in lines)
    d.rectangle((x - 6, y - 8, x + wmax + 12, y + lh * len(lines) + 8),
                fill=(0, 0, 0, int(110 * op)))
    for i, (t, c) in enumerate(lines):
        d.text((x, y + i * lh), t, font=fnt, fill=c + (int(255 * op),))
    # centred headline
    title = "THE HUNGER GAMES BEGIN"
    tw = d.textlength(title, font=big)
    d.text((int(W / 2 - tw / 2) + 3, int(H * 0.70) + 3), title, font=big,
           fill=(0, 0, 0, int(170 * op)))
    d.text((int(W / 2 - tw / 2), int(H * 0.70)), title, font=big,
           fill=(255, 235, 90, int(255 * op)))
    return Image.alpha_composite(frame_img.convert('RGBA'), layer).convert('RGB')
