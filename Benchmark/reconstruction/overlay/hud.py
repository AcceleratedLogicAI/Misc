"""Minecraft (Java edition) HUD recreated procedurally: hotbar, hearts, hunger, chat, titles,
voice-chat mic icon, crosshair, item-name tooltips, name tags, GUI buttons and chest screen."""
import math
import numpy as np
from PIL import Image, ImageDraw
from . import mcfont as F

W, H = 1920, 1080
GS = 3  # GUI scale


def canvas():
    return np.zeros((H, W, 4), np.float32)


def to_rgba8(c):
    return (np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)


def rect(c, x0, y0, x1, y1, col, alpha=1.0):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x0 >= x1 or y0 >= y1:
        return
    reg = c[y0:y1, x0:x1]
    col = np.asarray(col, np.float32)
    a_old = reg[..., 3:4]
    reg[..., :3] = reg[..., :3] * (1 - alpha) + col[:3] * alpha
    reg[..., 3:4] = a_old + alpha * (1 - a_old)
    # premultiplied-ish handling: store straight colour with combined alpha


def blend_rect_over(c, x0, y0, x1, y1, col, alpha):
    """Proper 'over' compositing of a flat colour rect onto an RGBA float canvas."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x0 >= x1 or y0 >= y1:
        return
    reg = c[y0:y1, x0:x1]
    col = np.asarray(col, np.float32)
    ao = reg[..., 3:4]
    an = alpha + ao * (1 - alpha)
    reg[..., :3] = np.where(an > 0, (col * alpha + reg[..., :3] * ao * (1 - alpha)) / np.maximum(an, 1e-6), 0)
    reg[..., 3:4] = an


# ------------------------------------------------------------------ hotbar & stats
def hotbar(c, selected=8, items=None):
    x0 = W // 2 - 91 * GS
    y0 = H - 22 * GS
    # frame
    blend_rect_over(c, x0, y0, x0 + 182 * GS, y0 + 22 * GS, (0.05, 0.05, 0.05), 0.55)
    for k in range(9):
        sx = x0 + (1 + k * 20) * GS
        sy = y0 + 1 * GS
        blend_rect_over(c, sx, sy, sx + 20 * GS, sy + 20 * GS, (0.55, 0.55, 0.55), 0.55)
        blend_rect_over(c, sx + 1 * GS, sy + 1 * GS, sx + 19 * GS, sy + 19 * GS, (0.22, 0.22, 0.22), 0.45)
    # selected slot highlight
    sx = x0 + (selected * 20 - 1) * GS
    sy = y0 - 1 * GS
    for (a, b, cc, d) in [(0, 0, 24, 1), (0, 23, 24, 24), (0, 0, 1, 24), (23, 0, 24, 24)]:
        blend_rect_over(c, sx + a * GS, sy + b * GS, sx + cc * GS, sy + d * GS, (0.92, 0.92, 0.92), 1.0)
    for (a, b, cc, d) in [(1, 1, 23, 2), (1, 22, 23, 23), (1, 1, 2, 23), (22, 1, 23, 23)]:
        blend_rect_over(c, sx + a * GS, sy + b * GS, sx + cc * GS, sy + d * GS, (0.15, 0.15, 0.15), 1.0)
    if items:
        for k, fn in items.items():
            fn(c, x0 + (3 + k * 20) * GS, y0 + 3 * GS)


HEART = ["011011", "111111", "111111", "011110", "001100"]


def _icon(c, x, y, pattern, col, outline=(0.1, 0.0, 0.0), s=GS):
    p = np.array([[ch == '1' for ch in row] for row in pattern])
    h, w = p.shape
    big = np.zeros((h + 2, w + 2), bool)
    big[1:-1, 1:-1] = p
    out = np.zeros_like(big)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out |= np.roll(np.roll(big, dy, 0), dx, 1)
    out &= ~big
    for yy in range(h + 2):
        for xx in range(w + 2):
            if out[yy, xx]:
                blend_rect_over(c, x + (xx - 1) * s, y + (yy - 1) * s, x + xx * s, y + yy * s, outline, 1.0)
            elif big[yy, xx]:
                cc = np.asarray(col, np.float32) * (1.25 if (yy == 1 and xx in (2, 3)) else 1.0)
                blend_rect_over(c, x + (xx - 1) * s, y + (yy - 1) * s, x + xx * s, y + yy * s, np.minimum(cc, 1), 1.0)


def hearts(c, n_full=10, col=(0.85, 0.08, 0.08)):
    x0 = W // 2 - 91 * GS
    y0 = H - 39 * GS
    for k in range(10):
        _icon(c, x0 + k * 8 * GS + GS, y0 + 2 * GS, HEART, col if k < n_full else (0.25, 0.05, 0.05))


DRUM = ["000110", "001111", "011110", "111100", "110000"]


def hunger(c, n=10):
    x0 = W // 2 + 91 * GS
    y0 = H - 39 * GS
    for k in range(10):
        _icon(c, x0 - (k + 1) * 8 * GS + GS, y0 + 2 * GS, DRUM, (0.72, 0.42, 0.25), outline=(0.2, 0.08, 0.03))


def xp_bar(c, frac=0.0):
    x0 = W // 2 - 91 * GS
    y0 = H - 29 * GS
    blend_rect_over(c, x0, y0, x0 + 182 * GS, y0 + 5 * GS, (0.1, 0.1, 0.1), 0.9)
    blend_rect_over(c, x0 + GS, y0 + GS, x0 + 181 * GS, y0 + 4 * GS, (0.2, 0.25, 0.2), 0.9)
    if frac > 0:
        blend_rect_over(c, x0 + GS, y0 + GS, x0 + GS + int(180 * GS * frac), y0 + 4 * GS, (0.5, 0.95, 0.2), 1.0)


def crosshair(c, x=W // 2, y=H // 2, alpha=0.85):
    blend_rect_over(c, x - 15, y - 1, x + 15, y + 2, (0.9, 0.9, 0.9), alpha)
    blend_rect_over(c, x - 1, y - 15, x + 2, y + 15, (0.9, 0.9, 0.9), alpha)


def mic_icon(c, x=44, y=972, s=3.6, alpha=1.0):
    """Muted microphone (voice-chat mod) icon, red slash."""
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 10, 40, 38], radius=8, fill=(225, 225, 225, 255), outline=(40, 40, 40, 255), width=2)
    d.arc([18, 22, 46, 46], 0, 180, fill=(225, 225, 225, 255), width=3)
    d.line([32, 46, 32, 54], fill=(225, 225, 225, 255), width=3)
    d.line([24, 54, 40, 54], fill=(225, 225, 225, 255), width=3)
    d.line([14, 56, 50, 12], fill=(220, 30, 30, 255), width=5)
    sz = int(36 * s / 2.2)
    img = img.resize((sz, sz), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32) / 255.0
    _paste(c, a, x, y, alpha)


def _paste(c, a, x, y, alpha=1.0):
    h, w = a.shape[:2]
    x, y = int(x), int(y)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xa >= xb or ya >= yb:
        return
    src = a[ya - y:yb - y, xa - x:xb - x]
    reg = c[ya:yb, xa:xb]
    al = src[..., 3:4] * alpha
    ao = reg[..., 3:4]
    an = al + ao * (1 - al)
    reg[..., :3] = (src[..., :3] * al + reg[..., :3] * ao * (1 - al)) / np.maximum(an, 1e-6)
    reg[..., 3:4] = an


# ------------------------------------------------------------------ chat
CHAT_X = 4
CHAT_LINE = 18
CHAT_W = 666
CHAT_BOTTOM = 958
CHAT_SCALE = 2
WHITE = (1, 1, 1)
YEL = (1.0, 1.0, 0.33)
RED = (1.0, 0.33, 0.33)
DRED = (0.67, 0.0, 0.0)
GRAY = (0.67, 0.67, 0.67)


def chat(c, lines):
    """lines: list (oldest first) of (runs, alpha) where runs = [(text, colour), ...]."""
    lines = lines[-10:]
    n = len(lines)
    for k, (runs, a) in enumerate(lines):
        if a <= 0.01:
            continue
        y1 = CHAT_BOTTOM - (n - 1 - k) * CHAT_LINE
        y0 = y1 - CHAT_LINE
        blend_rect_over(c, 0, y0, CHAT_W, y1, (0, 0, 0), 0.5 * a)
        F.draw_text(c, CHAT_X + 4, y0 - 2, '', WHITE)
        x = CHAT_X + 6
        txt = ''.join(t for t, _ in runs)
        F.draw_text(c, x, y0 - 3, txt, runs, scale=CHAT_SCALE, shadow=True, alpha=a)


def title(c, text, color=(1.0, 1.0, 0.33), alpha=1.0, scale=12, cy=420):
    w = F.text_width(text, scale)
    F.draw_text(c, W // 2 - w // 2 + scale // 2, cy, text, color, scale=scale, shadow=True, alpha=alpha)


def tooltip_name(c, text, color, cx, y, scale=3, alpha=1.0):
    w = F.text_width(text, scale)
    F.draw_text(c, cx - w // 2, y, text, color, scale=scale, shadow=True, alpha=alpha)


def nametag(c, text, cx, cy, scale=3, alpha=1.0, bg=True):
    w = F.text_width(text, scale)
    if bg:
        blend_rect_over(c, cx - w // 2 - scale, cy - scale, cx + w // 2 + scale, cy + 10 * scale, (0, 0, 0), 0.25 * alpha)
    F.draw_text(c, cx - w // 2, cy - 2 * scale, text, (1, 1, 1), scale=scale, shadow=False, alpha=alpha)


# ------------------------------------------------------------------ GUI widgets
def button(c, cx, cy, text_runs, scale_px=1.0, hover=False, alpha=1.0):
    """Minecraft-style GUI button (200x20 GUI px at scale 3 -> 600x60 at scale 1.0).
    scale_px scales the whole widget about its centre."""
    s = GS * scale_px
    bw, bh = 200 * s, 20 * s
    x0, y0 = cx - bw / 2, cy - bh / 2
    blend_rect_over(c, x0, y0, x0 + bw, y0 + bh, (0.0, 0.0, 0.0), alpha)
    base = (0.52, 0.52, 0.52) if not hover else (0.55, 0.55, 0.58)
    blend_rect_over(c, x0 + s, y0 + s, x0 + bw - s, y0 + bh - s, base, alpha)
    blend_rect_over(c, x0 + s, y0 + s, x0 + bw - s, y0 + 2 * s, (0.66, 0.66, 0.66), alpha)
    blend_rect_over(c, x0 + s, y0 + s, x0 + 2 * s, y0 + bh - s, (0.66, 0.66, 0.66), alpha)
    blend_rect_over(c, x0 + s, y0 + bh - 3 * s, x0 + bw - s, y0 + bh - s, (0.36, 0.36, 0.36), alpha)
    if hover:
        for (a, b, cc, d) in [(0, 0, bw, s), (0, bh - s, bw, bh), (0, 0, s, bh), (bw - s, 0, bw, bh)]:
            blend_rect_over(c, x0 + a, y0 + b, x0 + cc, y0 + d, (1, 1, 1), alpha)
    txt = ''.join(t for t, _ in text_runs)
    sc = max(1, int(round(s * 1.27)))
    w = F.text_width(txt, sc)
    F.draw_text(c, int(cx - w / 2), int(cy - 6 * sc), txt, text_runs, scale=sc, shadow=True, alpha=alpha)


def chest_gui(c, items=None, hover_slot=None):
    """Large-ish chest screen: 176x166 GUI px panel at GUI scale 3."""
    s = GS
    pw, ph = 176 * s, 166 * s + 3 * s
    x0, y0 = W // 2 - pw // 2 + 2, 272
    # panel with bevel
    blend_rect_over(c, x0, y0, x0 + pw, y0 + ph, (0.0, 0.0, 0.0), 1.0)
    blend_rect_over(c, x0 + s, y0 + s, x0 + pw - s, y0 + ph - s, (0.78, 0.78, 0.78), 1.0)
    blend_rect_over(c, x0 + s, y0 + s, x0 + pw - 2 * s, y0 + 2 * s, (1, 1, 1), 1.0)
    blend_rect_over(c, x0 + s, y0 + s, x0 + 2 * s, y0 + ph - 2 * s, (1, 1, 1), 1.0)
    blend_rect_over(c, x0 + 2 * s, y0 + ph - 2 * s, x0 + pw - s, y0 + ph - s, (0.33, 0.33, 0.33), 1.0)
    blend_rect_over(c, x0 + pw - 2 * s, y0 + 2 * s, x0 + pw - s, y0 + ph - s, (0.33, 0.33, 0.33), 1.0)
    F.draw_text(c, x0 + 8 * s, y0 + 4 * s, 'Chest', (0.25, 0.25, 0.25), scale=s, shadow=False)
    F.draw_text(c, x0 + 8 * s, y0 + 73 * s, 'Inventory', (0.25, 0.25, 0.25), scale=s, shadow=False)

    def slot(sx, sy, idx):
        blend_rect_over(c, sx, sy, sx + 18 * s, sy + 18 * s, (0.22, 0.22, 0.22), 1.0)
        blend_rect_over(c, sx + s, sy + s, sx + 18 * s, sy + 18 * s, (1, 1, 1), 1.0)
        blend_rect_over(c, sx + s, sy + s, sx + 17 * s, sy + 17 * s, (0.545, 0.545, 0.545), 1.0)
        if hover_slot == idx:
            blend_rect_over(c, sx + s, sy + s, sx + 17 * s, sy + 17 * s, (1, 1, 1), 0.5)
        if items and idx in items:
            items[idx](c, sx + s, sy + s)

    for r in range(3):
        for k in range(9):
            slot(x0 + (7 + 18 * k) * s, y0 + (17 + 18 * r) * s, ('c', r * 9 + k))
    for r in range(3):
        for k in range(9):
            slot(x0 + (7 + 18 * k) * s, y0 + (84 + 18 * r) * s, ('i', r * 9 + k))
    for k in range(9):
        slot(x0 + (7 + 18 * k) * s, y0 + 142 * s, ('h', k))


# ------------------------------------------------------------------ simple item icons (16x16 pixel art)
def _pix_icon(rows, palette):
    a = np.zeros((16, 16, 4), np.float32)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                a[y, x, :3] = palette[ch]
                a[y, x, 3] = 1
    return a


SWORD = [
    "..............kk",
    ".............kwk",
    "............kwgk",
    "...........kwgk.",
    "..........kwgk..",
    ".........kwgk...",
    "........kwgk....",
    "...kk..kwgk.....",
    "...kgkkwgk......",
    "....kggg k......".replace(' ', 'k'),
    "....khgk........",
    "...khkkgk.......",
    "..khk..kk.......",
    ".khk............",
    "kkk.............",
    "kk..............",
]
LEGGINGS = [
    "................",
    "...kkkkkkkkkk...",
    "...kwwwwwwwwk...",
    "...kwggggggwk...",
    "...kwgkkkkgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kwgk..kgwk...",
    "...kkkk..kkkk...",
    "................",
    "................",
    "................",
]
COBWEB = [
    "w......w......w.",
    ".w.....w.....w..",
    "..w...www...w...",
    "...w.w.w.w.w....",
    "....wwwwwww.....",
    "...w.w.w.w.w....",
    "wwwwwwwwwwwwwww.",
    "...w.w.w.w.w....",
    "....wwwwwww.....",
    "...w.w.w.w.w....",
    "..w...www...w...",
    ".w.....w.....w..",
    "w......w......w.",
    "................",
    "................",
    "................",
]
BERRIES = [
    "................",
    "......gg........",
    ".....g..g.......",
    "....g....g..g...",
    "...rr...g..g....",
    "..rRrr.rrgg.....",
    "..rrrr.rRrr.....",
    "...rr..rrrr.....",
    "....g...rr..rr..",
    "...rr...g..rRrr.",
    "..rRrr..g..rrrr.",
    "..rrrr.gg...rr..",
    "...rr.g.........",
    "......g.........",
    "................",
    "................",
]


def icon_drawer(kind, count=None):
    pal = {'k': (0.15, 0.15, 0.15), 'w': (0.85, 0.85, 0.85), 'g': (0.55, 0.55, 0.55), 'h': (0.42, 0.28, 0.14),
           'r': (0.75, 0.1, 0.15), 'R': (0.95, 0.4, 0.45)}
    rows = {'sword': SWORD, 'leggings': LEGGINGS, 'cobweb': COBWEB, 'berries': BERRIES}[kind]
    if kind == 'berries':
        pal['g'] = (0.25, 0.45, 0.2)
    ic = _pix_icon(rows, pal)

    def draw(c, x, y):
        big = np.kron(ic, np.ones((GS, GS, 1), np.float32))
        _paste(c, big, x, y)
        if count:
            t = str(count)
            w = F.text_width(t, GS)
            F.draw_text(c, x + 17 * GS - w, y + 6 * GS, t, (1, 1, 1), scale=GS)
    return draw
