"""2D overlay layer: captions, Minecraft HUD, chat, toasts, map item and the
YouTube player chrome that is visible in the reference recording."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FDIR = "fonts"


def font(name, size):
    return ImageFont.truetype(f"{FDIR}/{name}", size)


F_CAP = None
F_MC = None
F_MC_S = None


def load_fonts():
    global F_CAP, F_MC, F_MC_S
    F_CAP = font("roboto-500.ttf", 47)
    F_MC = font("minecraft.ttf", 26)
    F_MC_S = font("minecraft.ttf", 22)


# ----------------------------------------------------------------------------
# captions
# ----------------------------------------------------------------------------
CAP_X = 408
CAP_Y1 = 943
CAP_LINEH = 58
CAP_BOX_A = 0.63
CAP_PAD_X = 12
CAP_PAD_Y = 7


def caption_lines(lines):
    return [ln for ln in lines if ln]


def draw_caption(img, lines, alpha=1.0):
    """img: float32 HxWx3 in 0..1.  lines: list of strings."""
    if alpha <= 0.001:
        return img
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    for i, ln in enumerate(caption_lines(lines)):
        y = CAP_Y1 + i * CAP_LINEH
        bb = d.textbbox((CAP_X, y), ln, font=F_CAP)
        bx0, by0, bx1, by1 = bb
        d.rectangle([bx0 - CAP_PAD_X, by0 - CAP_PAD_Y, bx1 + CAP_PAD_X, by1 + CAP_PAD_Y],
                    fill=(0, 0, 0, int(255 * CAP_BOX_A)))
        d.text((CAP_X, y), ln, font=F_CAP, fill=(255, 255, 255, 255))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4] * alpha
    rgb = arr[..., :3]
    # straight alpha composite of the pre-multiplied overlay
    return img * (1 - a) + rgb * a


# ----------------------------------------------------------------------------
# minecraft HUD
# ----------------------------------------------------------------------------
def _slot(d, x, y, s, selected=False):
    d.rectangle([x, y, x + s, y + s], fill=(32, 32, 32, 190))
    b = (250, 250, 250, 230) if selected else (140, 140, 140, 190)
    d.rectangle([x, y, x + s, y + s], outline=b, width=3 if selected else 2)


def _heart(d, x, y, s=10, full=True):
    c = (220, 30, 40) if full else (60, 20, 20)
    d.rectangle([x + s * 0.1, y + s * 0.15, x + s * 0.45, y + s * 0.55], fill=c)
    d.rectangle([x + s * 0.55, y + s * 0.15, x + s * 0.9, y + s * 0.55], fill=c)
    d.rectangle([x + s * 0.1, y + s * 0.4, x + s * 0.9, y + s * 0.75], fill=c)
    d.rectangle([x + s * 0.25, y + s * 0.6, x + s * 0.75, y + s * 0.85], fill=c)


def _drumstick(d, x, y, s=11):
    c = (150, 100, 50)
    d.ellipse([x + s * 0.05, y + s * 0.05, x + s * 0.6, y + s * 0.6], fill=c)
    d.rectangle([x + s * 0.5, y + s * 0.45, x + s * 0.95, y + s * 0.75], fill=(230, 230, 220))


def draw_hud(img, t, show=True, hearts=20, food=20, sel=0, xp=0.0, items=None,
             hold_text=None, hotbar_dark=False):
    if not show:
        return img
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    slot = 62
    n = 9
    x0 = int(W / 2 - slot * n / 2)
    y0 = 1004
    for i in range(n):
        _slot(d, x0 + i * slot, y0, slot, selected=(i == sel))
    # hearts
    hx = x0
    for i in range(10):
        _heart(d, hx + i * 26, 942, 22, full=(i * 2 + 1 <= hearts))
    for i in range(10):
        _drumstick(d, x0 + slot * n - 26 - i * 26, 942, 22)
    # xp bar
    d.rectangle([x0, 1080 - 6, x0 + slot * n, 1080 - 2], fill=(20, 60, 20, 220))
    d.rectangle([x0, 1080 - 6, x0 + int(slot * n * xp), 1080 - 2], fill=(120, 230, 60, 230))
    # held item name
    if hold_text:
        d.text((W / 2, 970), hold_text, font=F_MC, fill=(255, 255, 255, 230), anchor="mm")
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


def draw_crosshair(img):
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    cx, cy = W // 2, H // 2
    d.rectangle([cx - 12, cy - 2, cx + 12, cy + 2], fill=(255, 255, 255, 210))
    d.rectangle([cx - 2, cy - 12, cx + 2, cy + 12], fill=(255, 255, 255, 210))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


def draw_chat(img, lines, alpha=1.0):
    """lines: list of (text) strings, drawn bottom-up from y=430."""
    if not lines:
        return img
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    y = 402
    for ln in lines:
        w = int(F_MC.getlength(ln))
        d.rectangle([6, y - 2, 6 + w + 10, y + 28],
                    fill=(0, 0, 0, int(120 * alpha)))
        d.text((11, y), ln, font=F_MC, fill=(255, 255, 255, int(250 * alpha)))
        y += 31
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


def draw_nametag(img, text, x, y, scale=1.0, color=(255, 255, 255)):
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    f = font("minecraft.ttf", int(30 * scale))
    w = f.getlength(text)
    d.rectangle([x - w / 2 - 8, y - 20 * scale, x + w / 2 + 8, y + 14 * scale],
                fill=(20, 20, 20, 120))
    d.text((x - w / 2, y - 18 * scale), text, font=f, fill=color + (235,))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


def draw_debug_text(img, lines, x=8, y=8, size=18, alpha=210):
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    f = font("minecraft.ttf", size)
    for i, (txt, col) in enumerate(lines):
        d.text((x, y + i * (size + 4)), txt, font=f, fill=col + (alpha,))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


# ----------------------------------------------------------------------------
# achievement toast (Difficulty: Hardcore)
# ----------------------------------------------------------------------------
def draw_toast(img, title, value, alpha=1.0, value_col=(200, 30, 30)):
    if alpha <= 0:
        return img
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    bx0, by0, bx1, by1 = 320, 340, 1240, 520
    # dark outline + gray panel + light inner line (classic MC toast)
    d.rectangle([bx0, by0, bx1, by1], fill=(20, 20, 20, int(235 * alpha)))
    d.rectangle([bx0 + 10, by0 + 10, bx1 - 10, by1 - 10], fill=(120, 120, 120, int(235 * alpha)))
    d.rectangle([bx0 + 14, by0 + 14, bx1 - 14, by0 + 22], fill=(200, 200, 200, int(160 * alpha)))
    d.rectangle([bx0 + 14, by1 - 22, bx1 - 14, by1 - 14], fill=(90, 90, 90, int(160 * alpha)))
    f = font("minecraft.ttf", 54)
    d.text((bx0 + 46, by0 + 78), title, font=f, fill=(250, 250, 250, int(255 * alpha)))
    d.text((bx0 + 46 + f.getlength(title), by0 + 78), value, font=f,
           fill=value_col + (int(255 * alpha),))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4]
    return img * (1 - a) + arr[..., :3] * a


# ----------------------------------------------------------------------------
# YouTube chrome
# ----------------------------------------------------------------------------
def draw_youtube_ui(img, t, show_progress=False, timecode="0:03 / 2:36:10",
                    alpha=1.0):
    if alpha <= 0:
        return img
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    a = int(230 * alpha)
    # top-left title
    f = font("inter-500.ttf", 22)
    d.text((14, 8), "100 Players Simulate Minecraft's Deadliest Hunger Games",
           font=f, fill=(255, 255, 255, a))
    # top-right: CC / settings / fullscreen glyph boxes
    ix = 1520
    d.rounded_rectangle([ix, 12, ix + 34, 40], 4, fill=(0, 0, 0, int(120 * alpha)))
    d.text((ix + 6, 14), "CC", font=font("inter-500.ttf", 17), fill=(255, 255, 255, a))
    d.ellipse([ix + 48, 18, ix + 66, 36], outline=(255, 255, 255, a), width=2)
    for k in range(3):
        d.line([ix + 54, ix + 24 + k * 3, ix + 61, ix + 24 + k * 3], fill=(255, 255, 255, a), width=2)
    d.rectangle([ix + 82, 18, ix + 100, 36], outline=(255, 255, 255, a), width=2)
    # bottom-left control pill
    px0, py0 = 12, 952
    d.rounded_rectangle([px0, py0, px0 + 300, py0 + 42], 8, fill=(0, 0, 0, int(150 * alpha)))
    # pause glyph
    d.rectangle([px0 + 14, py0 + 12, px0 + 20, py0 + 30], fill=(255, 255, 255, a))
    d.rectangle([px0 + 25, py0 + 12, px0 + 31, py0 + 30], fill=(255, 255, 255, a))
    # volume glyph
    d.polygon([(px0 + 52, py0 + 17), (px0 + 60, py0 + 17), (px0 + 68, py0 + 11),
               (px0 + 68, py0 + 31), (px0 + 60, py0 + 25), (px0 + 52, py0 + 25)],
              fill=(255, 255, 255, a))
    d.arc([px0 + 64, py0 + 13, px0 + 80, py0 + 29], -60, 60, fill=(255, 255, 255, a), width=2)
    d.text((px0 + 92, py0 + 11), timecode, font=font("inter-500.ttf", 20), fill=(255, 255, 255, a))
    # progress bar
    if show_progress:
        d.rectangle([0, H - 4, W, H], fill=(80, 80, 80, int(140 * alpha)))
        d.rectangle([0, H - 4, W * 0.007, H], fill=(220, 20, 20, int(240 * alpha)))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a2 = arr[..., 3:4]
    return img * (1 - a2) + arr[..., :3] * a2


# ----------------------------------------------------------------------------
# map item (filled map in first person)
# ----------------------------------------------------------------------------
def make_map_image(seed=5, size=(1180, 1180)):
    """Procedural 'filled map' with terrain blobs, water, and waypoint labels."""
    n = 160
    r = np.random.default_rng(seed)
    # base green field
    img = np.zeros((n, n, 3), np.float32)
    g = 0.30 + 0.10 * r.random((n, n))
    img[..., 0] = 0.36 + 0.10 * r.random((n, n))
    img[..., 1] = 0.46 + 0.14 * r.random((n, n))
    img[..., 2] = 0.24 + 0.08 * r.random((n, n))
    # smooth blobs of forest / snow / water
    def blob(cx, cy, rad, col, jitter=0.06):
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.hypot(xx - cx, yy - cy) / rad
        m = d < 1.0
        edge = np.clip(1.25 - d, 0, 1) > (0.55 + 0.35 * r.random((n, n)))
        m = m & edge
        img[m] = np.array(col, np.float32) * (0.9 + jitter * r.random((int(m.sum()), 1)))
    for _ in range(16):
        blob(r.uniform(0, n), r.uniform(0, n), r.uniform(6, 20), (0.24, 0.36, 0.18))
    for _ in range(6):
        blob(r.uniform(0, n), r.uniform(0, n), r.uniform(5, 14), (0.80, 0.82, 0.80))
    for _ in range(4):
        blob(r.uniform(0, n), r.uniform(0, n), r.uniform(4, 9), (0.28, 0.44, 0.72))
    # settlement speckles
    for _ in range(700):
        x, y = r.integers(0, n, 2)
        if r.random() < 0.5:
            img[y, x] = np.array([0.55, 0.45, 0.30])
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize(
        size, Image.NEAREST)
    d = ImageDraw.Draw(im)
    f = font("minecraft.ttf", 30)
    labels = [("Hone", 300, 210), ("Castle", 830, 230), ("Cornucopia", 560, 570),
              ("Tower", 520, 760)]
    for txt, x, y in labels:
        w = f.getlength(txt)
        d.rectangle([x - w / 2 - 6, y - 4, x + w / 2 + 6, y + 34], fill=(20, 20, 20))
        d.text((x - w / 2, y), txt, font=f, fill=(255, 255, 255))
        d.rectangle([x - 4, y + 40, x + 4, y + 52], fill=(230, 230, 230))
    return im


def draw_map_item(img, alpha=1.0, pad=0.0):
    """Parchment-framed map held in first person."""
    tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    x0, y0, x1, y1 = 150, 60, 1380, 960
    d.rectangle([x0, y0, x1, y1], fill=(206, 190, 148, 255))
    d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], fill=(214, 138, 78, 255))
    d.rectangle([x0 + 20, y0 + 20, x1 - 20, y1 - 20], fill=(150, 196, 142, 255))
    mi = make_map_image(size=(x1 - x0 - 40, y1 - y0 - 40))
    tmp.paste(mi, (x0 + 20, y0 + 20))
    arr = np.array(tmp).astype(np.float32) / 255.0
    a = arr[..., 3:4] * alpha
    return img * (1 - a) + arr[..., :3] * a


# ----------------------------------------------------------------------------
# post effects
# ----------------------------------------------------------------------------
def vignette(img, strength=0.45, power=2.2):
    ys = np.linspace(-1, 1, H)[:, None]
    xs = np.linspace(-1, 1, W)[None, :]
    r = np.sqrt((xs * 1.0) ** 2 + (ys * 0.85) ** 2) / 1.25
    v = np.clip(1.0 - strength * np.clip(r, 0, 1) ** power, 0, 1)[..., None]
    return img * v


def blur(img, sigma):
    if sigma <= 0.01:
        return img
    a = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    b = np.array(Image.fromarray(a).filter(ImageFilter.GaussianBlur(sigma))).astype(np.float32) / 255
    return b


def grade(img, gain=1.0, contrast=1.0, lift=0.0, sat=1.0):
    out = img * gain
    out = (out - 0.5) * contrast + 0.5 + lift
    if sat != 1.0:
        g = out.mean(axis=2, keepdims=True)
        out = g + (out - g) * sat
    return np.clip(out, 0, 1)
