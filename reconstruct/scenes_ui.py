"""Indoor, GUI and HUD scenes (procedural Minecraft-style interfaces)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from helpers import W, H, font, text_outline, draw_char, spruce, speckle_region, radial_glow
import scenes_outdoor as so

# ---------------------------------------------------------------- HUD pieces
def draw_hotbar(d, img, selected=4, y=1002):
    slot = 88; gap = 4; n = 9
    total = n * (slot + gap)
    x0 = (W - total) // 2
    d.rectangle([x0 - 8, y - 8, x0 + total + 8, y + slot + 8], fill=(10, 10, 10, 110))
    for i in range(n):
        x = x0 + i * (slot + gap)
        sel = (i == selected)
        d.rectangle([x, y, x + slot, y + slot], fill=(20, 20, 20, 150) if not sel else (60, 60, 60, 170))
        d.rectangle([x, y, x + slot, y + slot], outline=(200, 200, 200, 230) if sel else (90, 90, 90, 160), width=3 if sel else 2)

def draw_hearts(d, cx=960, y=948, hearts=10):
    rng_x = cx - 200
    for i in range(hearts):
        x = rng_x + i * 42
        if i < hearts - 2:
            col = (222, 30, 30)
        else:
            col = (70, 20, 20)
        draw_heart(d, x, y, 30, col)

def draw_heart(d, x, y, s, col):
    d.polygon([(x + s * 0.5, y + s), (x, y + s * 0.35), (x, y + s * 0.1), (x + s * 0.18, y),
               (x + s * 0.4, y), (x + s * 0.5, y + s * 0.18),
               (x + s * 0.6, y), (x + s * 0.82, y), (x + s, y + s * 0.1),
               (x + s, y + s * 0.35)], fill=col)

def draw_blue_arm(img, swing=0.0):
    """First-person right arm: blue sleeve with pale checker, bottom-right corner."""
    d = ImageDraw.Draw(img, "RGBA")
    sw_ = math.sin(swing) * 26
    # sleeve entering from bottom-right corner, angled up-left
    p0, p1, p2, p3 = (1560 + sw_, 1080), (1920 + sw_, 1080), (1920 + sw_ * 0.5, 770), (1660 + sw_ * 0.7, 820)
    d.polygon([p0, p1, p2, p3], fill=(2, 0, 206))
    d.polygon([(1560 + sw_, 1080), (1640 + sw_ * 0.8, 1080), (1720 + sw_ * 0.6, 828), (1660 + sw_ * 0.7, 820)], fill=(1, 0, 150))
    # checkered cuff near the top of the sleeve
    for i in range(6):
        for j in range(5):
            if (i + j) % 2 == 0:
                px = 1662 + sw_ * 0.68 + i * 34 + j * 6
                py = 800 + j * 24
                d.rectangle([px, py, px + 30, py + 21], fill=(110, 130, 225))

def draw_crosshair(d):
    cx, cy = W / 2, H / 2
    d.line([(cx - 11, cy), (cx + 11, cy)], fill=(235, 235, 235), width=2)
    d.line([(cx, cy - 11), (cx, cy + 11)], fill=(235, 235, 235), width=2)

def draw_chat(d, lines):
    fnt = font(23, mono=False, bold=False)
    y = 700
    for name, msg, color in lines:
        x = 24
        nw = d.textlength(name + ": ", font=fnt)
        tf = fnt
        # shadow
        d.text((x + 1.5, y + 1.5), name + ": " + msg, font=tf, fill=(0, 0, 0))
        d.text((x, y), name + ": ", font=tf, fill=color)
        d.text((x + nw, y), msg, font=tf, fill=(255, 255, 255))
        y += 30

CHAT = [
    ("conexion", "HUGE", (255, 85, 85)),
    ("Evbo_", "let's gooo", (85, 255, 85)),
    ("Broadcast", "10 Seconds", (255, 255, 85)),
    ("InProper", "im lowkey scared", (85, 170, 255)),
]

def draw_item_name(d, text, y=935):
    if not text: return
    fnt = font(26)
    tw = d.textlength(text, font=fnt)
    text_outline(d, ((W - tw) / 2, y), text, fnt, fill=(255, 255, 255), outline=(0, 0, 0), ow=2)

# ---------------------------------------------------------------- chest GUI
def draw_chest_gui(img, tooltip=None, chest_items=None, inv_items=None, cursor=None, scale=1.0):
    """Minecraft-style double panel: 'Chest' grid above, 'Inventory' below."""
    d = ImageDraw.Draw(img, "RGBA")
    cell = int(52 * scale); pad = int(10 * scale)
    grid_w = 9 * cell
    panel_w = int(grid_w + 2 * pad + 40 * scale)
    grid_h = 3 * cell
    inv_h = 3 * cell
    hot_h = cell
    top_label = int(44 * scale); mid_label = int(40 * scale); gap = int(14 * scale)
    panel_h = int(pad * 2 + top_label + grid_h + mid_label + inv_h + gap + hot_h)
    x0 = (W - panel_w) // 2
    y0 = 470 - panel_h // 2 if panel_h > 400 else 480
    y0 = max(90, y0)
    # shadow + panel
    d.rounded_rectangle([x0 + 6, y0 + 8, x0 + panel_w + 6, y0 + panel_h + 8], radius=6, fill=(0, 0, 0, 130))
    d.rounded_rectangle([x0, y0, x0 + panel_w, y0 + panel_h], radius=4, fill=(198, 198, 198))
    d.rounded_rectangle([x0, y0, x0 + panel_w, y0 + panel_h], radius=4, outline=(55, 55, 55), width=4)
    d.rectangle([x0 + 3, y0 + 3, x0 + panel_w - 4, y0 + 6], fill=(255, 255, 255))

    def label(text, ty):
        d.text((x0 + pad + 6, ty), text, font=font(int(26 * scale)), fill=(64, 64, 64))

    def slot(sx, sy):
        d.rectangle([sx, sy, sx + cell, sy + cell], fill=(139, 139, 139))
        d.rectangle([sx, sy, sx + cell, sy + 3], fill=(55, 55, 55))
        d.rectangle([sx, sy, sx + 3, sy + cell], fill=(55, 55, 55))
        d.rectangle([sx, sy + cell - 3, sx + cell, sy + cell], fill=(255, 255, 255))
        d.rectangle([sx + cell - 3, sy, sx + cell, sy + cell], fill=(255, 255, 255))

    def icon_center(i):
        return x0 + pad + 6 + i * cell + cell // 2

    def draw_icon(kind, cx, cy, s):
        if kind == "sword":
            d.line([(cx - s * 0.32, cy + s * 0.32), (cx + s * 0.16, cy - s * 0.16)], fill=(70, 46, 26), width=int(s * 0.16))
            d.line([(cx - s * 0.22, cy + s * 0.1), (cx + s * 0.02, cy + s * 0.34)], fill=(120, 120, 120), width=int(s * 0.09))
            d.line([(cx - s * 0.02, cy + s * 0.02), (cx + s * 0.36, cy - s * 0.36)], fill=(196, 196, 210), width=int(s * 0.17))
            d.line([(cx - s * 0.02, cy + s * 0.02), (cx + s * 0.36, cy - s * 0.36)], fill=(255, 255, 255), width=int(s * 0.05))
        elif kind == "cobweb":
            for a in (0, 45, 90, 135):
                r = math.radians(a)
                d.line([(cx - math.cos(r) * s * 0.38, cy - math.sin(r) * s * 0.38),
                        (cx + math.cos(r) * s * 0.38, cy + math.sin(r) * s * 0.38)], fill=(225, 225, 225), width=3)
            d.ellipse([cx - s * 0.34, cy - s * 0.34, cx + s * 0.34, cy + s * 0.34], outline=(225, 225, 225), width=3)
        elif kind == "horseshoe":
            d.arc([cx - s * 0.3, cy - s * 0.32, cx + s * 0.3, cy + s * 0.34], start=200, end=-20, fill=(190, 190, 190), width=int(s * 0.16))
        elif kind == "berries":
            for dx, dy in [(-0.16, 0.05), (0.14, 0.1), (0.0, -0.16), (-0.02, 0.2)]:
                d.ellipse([cx + dx * s - s * 0.11, cy + dy * s - s * 0.11, cx + dx * s + s * 0.11, cy + dy * s + s * 0.11], fill=(178, 34, 34))
        elif kind == "leggings":
            d.polygon([(cx - s * 0.24, cy - s * 0.34), (cx + s * 0.24, cy - s * 0.34),
                       (cx + s * 0.26, cy + s * 0.3), (cx + s * 0.07, cy + s * 0.3),
                       (cx, cy - s * 0.02), (cx - s * 0.07, cy + s * 0.3),
                       (cx - s * 0.26, cy + s * 0.3)], fill=(205, 205, 210))
            d.line([(cx - s * 0.24, cy - s * 0.2), (cx + s * 0.24, cy - s * 0.2)], fill=(160, 160, 165), width=3)
        elif kind == "string":
            pts = [(cx + math.sin(i * 0.9) * s * 0.28, cy - s * 0.35 + i * s * 0.09) for i in range(9)]
            d.line(pts, fill=(235, 235, 235), width=3)
        elif kind == "stick":
            d.line([(cx - s * 0.3, cy + s * 0.3), (cx + s * 0.3, cy - s * 0.3)], fill=(140, 100, 50), width=int(s * 0.13))
        elif kind == "coal":
            d.ellipse([cx - s * 0.24, cy - s * 0.2, cx + s * 0.24, cy + s * 0.2], fill=(45, 45, 45))
        elif kind == "bread":
            d.rounded_rectangle([cx - s * 0.35, cy - s * 0.14, cx + s * 0.35, cy + s * 0.14], radius=10, fill=(172, 120, 62))
        elif kind == "apple":
            d.ellipse([cx - s * 0.2, cy - s * 0.15, cx + s * 0.2, cy + s * 0.22], fill=(196, 30, 30))
            d.line([(cx, cy - s * 0.15), (cx + s * 0.05, cy - s * 0.3)], fill=(80, 50, 20), width=3)

    chest_items = chest_items or {0: "cobweb", 1: "horseshoe", 2: "sword", 11: "string", 13: "berries"}
    inv_items = inv_items if inv_items is not None else {22: "coal", 26: "bread"}

    ty = y0 + pad
    label("Chest", ty)
    gy = ty + top_label
    for r in range(3):
        for i in range(9):
            sx, sy = x0 + pad + 6 + i * cell, gy + r * cell
            slot(sx, sy)
    for j, kind in chest_items.items():
        r, i = divmod(j, 9); cx = icon_center(i) + cell * 0; cy = gy + r * cell + cell // 2
        draw_icon(kind, x0 + pad + 6 + i * cell + cell // 2, cy, cell * 0.8)
    ty2 = gy + grid_h + gap
    label("Inventory", ty2)
    iy = ty2 + mid_label
    for r in range(3):
        for i in range(9):
            sx, sy = x0 + pad + 6 + i * cell, iy + r * cell
            slot(sx, sy)
    for j, kind in inv_items.items():
        r, i = divmod(j, 9)
        draw_icon(kind, x0 + pad + 6 + i * cell + cell // 2, iy + r * cell + cell // 2, cell * 0.8)
    hy = iy + inv_h + gap
    for i in range(9):
        sx, sy = x0 + pad + 6 + i * cell, hy
        slot(sx, sy)

    if tooltip:
        title, sub = tooltip
        tfont = font(int(27 * scale))
        sw = int(27 * scale)
        lines = [title] + ([sub] if sub else [])
        tw = max(d.textlength(l, font=tfont) for l in lines)
        subfont = font(int(23 * scale))
        tw2 = d.textlength(sub, font=subfont) if sub else 0
        tw = max(tw, tw2)
        bw, bh = int(tw + 44), int(30 * scale + 30 * scale * len(lines) + 26)
        tx, tty = (cursor[0] + 26 if cursor else x0 + panel_w // 2), (cursor[1] + 30 if cursor else y0 + 40)
        if tx + bw > W - 10: tx = W - bw - 10
        d.rectangle([tx, tty, tx + bw, tty + bh], fill=(16, 0, 16, 242))
        d.rectangle([tx, tty, tx + bw, tty + 2], fill=(70, 20, 110))
        d.rectangle([tx, tty + bh - 2, tx + bw, tty + bh], fill=(70, 20, 110))
        d.text((tx + 22, tty + 12), title, font=tfont, fill=(255, 255, 255))
        if sub:
            d.text((tx + 22, tty + 12 + int(38 * scale)), sub, font=subfont, fill=(170, 170, 170))

    if cursor:
        cx, cy = cursor
        pts = [(cx, cy), (cx, cy + 34), (cx + 8, cy + 26), (cx + 14, cy + 38), (cx + 19, cy + 34), (cx + 13, cy + 23), (cx + 24, cy + 23)]
        d.polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0))
    return dict(panel=(x0, y0, panel_w, panel_h))

# ---------------------------------------------------------------- scene: chest close-up (frames 200-351)
def scene_chest(frame):
    f = frame - 200
    img = Image.new("RGB", (W, H), (10, 9, 12))
    arr = np.asarray(img).astype(np.float32)
    glow = radial_glow(W, H, 960, 420, 480, (120, 96, 60), 0.55)
    arr += glow
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    # vague dark room shapes
    d.rectangle([0, 760, W, H], fill=(16, 13, 10))
    chest_items = {0: "cobweb", 1: "horseshoe", 2: "sword", 11: "string", 13: "berries"}
    tooltip = ("Iron Leggings", "+5 Armour") if f > 96 else None
    cur_x = int(700 + 220 * math.sin(f * 0.06) + f * 2.2)
    cur_y = int(430 + 140 * math.sin(f * 0.09 + 1))
    draw_chest_gui(img, tooltip=tooltip, chest_items=chest_items,
                   cursor=(cur_x, cur_y), scale=1.06)
    d = ImageDraw.Draw(img, "RGBA")
    name_tag_top = font(20)
    text_outline(d, (1830, 232), "", name_tag_top)
    return img

# ---------------------------------------------------------------- scene: map (frames 700-908)
_MAP_CACHE = {}
def map_canvas():
    if "img" in _MAP_CACHE: return _MAP_CACHE["img"]
    MW, MH = 1480, 1060
    img = Image.new("RGB", (MW, MH), (40, 26, 16))
    d = ImageDraw.Draw(img, "RGBA")
    # parchment with wobbly torn edge
    rng = np.random.default_rng(11)
    cx, cy, rx, ry = MW / 2, MH / 2, MW / 2 - 8, MH / 2 - 8
    pts = []
    for i in range(90):
        a = 2 * math.pi * i / 90
        w = 1 + (rng.random() - 0.5) * 0.045
        pts.append((cx + math.cos(a) * rx * w, cy + math.sin(a) * ry * w))
    d.polygon(pts, fill=(201, 181, 134))
    d.polygon(pts, outline=(143, 122, 82))
    inner = 64
    # terrain base
    d.rounded_rectangle([inner, inner, MW - inner, MH - inner], radius=18, fill=(56, 84, 40))
    # noise blotches
    rng = np.random.default_rng(23)
    for _ in range(2400):
        x = inner + rng.random() * (MW - 2 * inner)
        y = inner + rng.random() * (MH - 2 * inner)
        r = 4 + rng.random() * 26
        c = (40 + int(rng.random() * 38), 70 + int(rng.random() * 38), 28 + int(rng.random() * 20))
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=c)
    # snow patches (corners / top)
    for (sx, sy, sw, sh) in [(150, 120, 280, 170), (1130, 110, 240, 180), (980, 740, 360, 200), (160, 710, 240, 190)]:
        for _ in range(70):
            x = sx + rng.random() * sw; y = sy + rng.random() * sh
            r = 6 + rng.random() * 22
            a = 55 + rng.random() * 75
            d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=(206, 218, 224, int(a)))
    # rivers (light blue, jagged)
    def catmull(points, samples=16):
        pts = [points[0]] + list(points) + [points[-1]]
        out = []
        for i in range(len(pts) - 3):
            p0, p1, p2, p3 = pts[i], pts[i + 1], pts[i + 2], pts[i + 3]
            for j in range(samples):
                t = j / samples
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                out.append((x, y))
        out.append(points[-1])
        return out

    def river(points, wbase=22):
        pts = catmull(points)
        for i in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[i], pts[i + 1]
            w = wbase * (0.85 + 0.28 * math.sin(i * 0.045 + points[0][0] * 0.013))
            d.line([(xa, ya), (xb, yb)], fill=(127, 166, 213), width=max(6, int(w)))
    river([(1240, 380), (1150, 470), (1250, 570), (1120, 700), (1240, 850), (1130, 980)])
    river([(330, 980), (500, 880), (420, 760)], 16)
    river([(1290, 140), (1200, 240), (1310, 330)], 15)
    # roads (faint brown dashed ring + spokes)
    d.ellipse([MW / 2 - 300, MH / 2 - 210, MW / 2 + 300, MH / 2 + 210], outline=(98, 74, 46), width=4)
    # Cornucopia (center): circular stone ring
    ccx, ccy = MW / 2, MH / 2 - 10
    d.ellipse([ccx - 92, ccy - 78, ccx + 92, ccy + 78], fill=(96, 74, 46))
    d.ellipse([ccx - 64, ccy - 52, ccx + 64, ccy + 52], fill=(38, 28, 18))
    d.ellipse([ccx - 26, ccy - 20, ccx + 26, ccy + 20], fill=(140, 110, 60))
    for i in range(14):
        a = 2 * math.pi * i / 14
        px, py = ccx + math.cos(a) * 78, ccy + math.sin(a) * 65
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(150, 122, 78))
    # Tower (south of cornucopia)
    tx, ty = MW / 2 + 60, MH / 2 + 165
    d.rectangle([tx - 14, ty - 34, tx + 14, ty + 8], fill=(120, 120, 118))
    d.polygon([(tx - 18, ty - 34), (tx + 18, ty - 34), (tx, ty - 58)], fill=(70, 70, 70))
    # Home (northwest)
    hx, hy = MW * 0.30, MH * 0.30
    d.rectangle([hx - 16, hy - 10, hx + 16, hy + 10], fill=(150, 120, 80))
    d.polygon([(hx - 20, hy - 10), (hx + 20, hy - 10), (hx, hy - 26)], fill=(60, 45, 25))
    # Castle (northeast)
    kx, ky = MW * 0.70, MH * 0.22
    d.rectangle([kx - 16, ky - 18, kx + 16, ky + 12], fill=(122, 110, 92))
    d.polygon([(kx - 20, ky - 18), (kx + 20, ky - 18), (kx, ky - 40)], fill=(52, 48, 44))
    # labels
    def label(text, lx, ly, line_to=None):
        fnt = font(27, mono=True)
        tw = d.textlength(text, font=fnt)
        bx0, by0 = lx - tw / 2 - 8, ly - 17
        d.rectangle([bx0, by0, bx0 + tw + 16, by0 + 34], fill=(10, 10, 10))
        d.text((bx0 + 8, by0 + 1), text, font=fnt, fill=(255, 255, 255))
        if line_to:
            d.line([(lx, by0 + 34), line_to], fill=(255, 255, 255), width=3)
    label("Home", hx, hy - 66, (hx, hy - 28))
    label("Castle", kx, ky - 74, (kx, ky - 42))
    label("Cornucopia", ccx, ccy - 118, (ccx, ccy - 80))
    label("Tower", tx, ty + 46, (tx, ty + 10))
    _MAP_CACHE["img"] = img
    return img

def scene_map(frame):
    f = frame - 700
    p = max(0.0, min(1.0, f / 190.0))
    p = p ** 2.4                          # accelerating zoom toward the cornucopia
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")
    # wooden plank wall
    rng = np.random.default_rng(31)
    y = 0
    while y < H:
        ph = 116
        tone = 0.82 + rng.random() * 0.4
        base = tuple(int(v * tone) for v in (122, 88, 54))
        d.rectangle([0, y, W, y + ph], fill=base)
        # grain strokes
        for _ in range(9):
            gy = y + rng.random() * ph
            gx0 = rng.random() * W
            gl = 80 + rng.random() * 320
            dark = tuple(int(v * 0.7) for v in base)
            d.line([(gx0, gy), (gx0 + gl, gy)], fill=dark, width=2)
        if rng.random() < 0.6:
            kx_, ky_ = rng.random() * W, y + ph * (0.3 + rng.random() * 0.4)
            kr = 5 + rng.random() * 9
            d.ellipse([kx_ - kr, ky_ - kr * 0.7, kx_ + kr, ky_ + kr * 0.7], fill=tuple(int(v * 0.55) for v in base))
        d.rectangle([0, y + ph - 7, W, y + ph], fill=(56, 37, 20))
        y += ph
    # nail heads
    for ny in (52, 288, 526, 762, 1000):
        for nx in (140, 700, 1260, 1780):
            d.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=(40, 28, 16))
    # hanging map, scaled by zoom p; anchor = cornucopia center
    m = map_canvas()
    mw, mh = m.size
    scale = 0.98 + 1.32 * p
    sw, sh = int(mw * scale), int(mh * scale)
    anchor = (960, 430)
    mx = int(anchor[0] - (mw / 2) * scale)
    my = int(anchor[1] - (mh * 0.48) * scale)
    m2 = m.resize((sw, sh), Image.LANCZOS)
    img.paste(m2, (mx, my))
    # faint warm light
    arr = np.asarray(img).astype(np.float32)
    arr += radial_glow(W, H, 960, 300, 700, (60, 45, 25), 0.5)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return img

# ---------------------------------------------------------------- scene: loot body (frames 1300-1430)
def scene_loot(frame):
    f = frame - 1300
    tilt = min(1.0, f / 28.0)           # camera tilts down at start
    img = Image.new("RGB", (W, H))
    horizon = int(560 - tilt * 420)
    # small sky band
    if horizon > 0:
        arr = np.zeros((H, W, 3), np.uint8)
        sky = so.sky_base(arr, sun=False, bright=1.0)
        sky_arr = np.asarray(sky)
        img.paste(Image.fromarray(sky_arr[:horizon]), (0, 0))
    # big grass ground
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, max(0, horizon), W, H], fill=(74, 126, 48))
    arr = np.array(img)
    speckle_region(arr, 0, max(0, horizon), W, H, seed=55, amp=17)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img, "RGBA")
    # scattered dropped items (stone swords) around body
    for (ix, iy, ang) in [(700, 660, -20), (1150, 800, 15), (980, 880, -35)]:
        d.line([(ix - 17, iy + 17), (ix + 17, iy - 17)], fill=(200, 200, 210), width=6)
        d.line([(ix - 20, iy + 8), (ix - 6, iy + 22)], fill=(110, 74, 40), width=6)
    # dead player body (lying): white/grey kit
    by = 700 + tilt * 60
    body = (204, 202, 194); body2 = (160, 158, 152); headc = (222, 220, 212)
    # soft shadow under the body
    d.ellipse([770, by + 22, 1180, by + 78], fill=(34, 56, 22))
    # limbs splayed
    d.line([(838, by - 22), (738, by - 74)], fill=body2, width=34)
    d.line([(850, by + 20), (742, by + 44)], fill=body2, width=32)
    d.line([(1010, by - 20), (1104, by - 84)], fill=body2, width=32)
    d.line([(880, by + 28), (852, by + 108)], fill=body2, width=30)
    d.line([(985, by + 28), (1010, by + 110)], fill=body2, width=30)
    # torso
    d.rounded_rectangle([815, by - 26, 1078, by + 34], radius=12, fill=body, outline=(58, 56, 52), width=3)
    # head
    d.rounded_rectangle([1060, by - 42, 1156, by + 40], radius=11, fill=headc, outline=(58, 56, 52), width=3)
    draw_char  # noqa
    # XP orbs (glowing lime), rising and shimmering
    rng = np.random.default_rng(200)
    for i in range(16):
        base_x = 700 + rng.random() * 560
        speed = 1.1 + rng.random() * 1.6
        phase = rng.random() * 300
        rise = ((frame * speed + phase) % 170)
        oy = by - rise
        r = 5 + 3.5 * math.sin((frame + i * 13) * 0.35)
        glow = int(120 + 110 * math.sin((frame + i * 7) * 0.5))
        d.ellipse([base_x - r, oy - r, base_x + r, oy + r], fill=(120 + glow // 3, 235, 60))
        d.ellipse([base_x - r * 0.45, oy - r * 0.45, base_x + r * 0.45, oy + r * 0.45], fill=(225, 255, 150))
    return img

# ---------------------------------------------------------------- scene: countdown / Go (frames 1430-1520)
def scene_go(frame):
    img = _plaza_like(frame)
    d = ImageDraw.Draw(img, "RGBA")
    f = frame - 1430
    seq = [("3", 0), ("2", 26), ("1", 52), ("Go", 76)]
    cur = None
    local = f
    for text, start in seq:
        nxt = start + 26
        if start <= local < nxt:
            cur = (text, local - start)
            break
    if local >= 76:
        cur = ("Go", min(local - 76, 40))
    if cur:
        text, t2 = cur
        pop = 1.0 + 0.5 * max(0, 1 - t2 / 9.0)
        size = int(150 * pop)
        if text == "Go":
            text_outline(d, (960, 360), text, font(size), fill=(255, 255, 90), outline=(40, 30, 0), ow=8, anchor="mm")
        else:
            text_outline(d, (960, 360), text, font(size), fill=(255, 255, 255), outline=(0, 0, 0), ow=8, anchor="mm")
    return img

def _plaza_like(frame):
    import scenes_world as sw
    img = sw.scene_plaza_fp(frame, run=False)
    return img

# ---------------------------------------------------------------- scene: three runners (frames 1700-1770)
def scene_runners(frame):
    import scenes_world as sw
    img = sw.scene_plaza_fp(frame - 1110 + 1110, run=True)
    d = ImageDraw.Draw(img, "RGBA")
    f = frame - 1700
    bob = math.sin(frame * 0.45) * 8
    base_y = 720 + bob * 0.4
    sep = 130 + f * 0.35
    draw_char(d, 960 - sep * 0.6, base_y + 190, 210,
              dict(skin=(200, 165, 125), shirt=(40, 120, 160), pants=(30, 60, 80), pose="run"), frame=frame)
    draw_char(d, 960 + sep * 0.25, base_y + 165, 200,
              dict(skin=(228, 226, 220), shirt=(235, 235, 230), pants=(205, 205, 200), pose="run"), frame=frame + 4)
    draw_char(d, 960 + sep * 0.85, base_y + 195, 205,
              dict(skin=(150, 105, 190), shirt=(108, 58, 168), pants=(74, 40, 120), pose="run"), frame=frame + 9)
    # glowing trident dropped on the path
    if f > 25:
        tx, ty = 960 + 60, 900
        pulse = 0.6 + 0.4 * math.sin(frame * 0.3)
        d.line([(tx - 46, ty + 6), (tx + 46, ty - 6)], fill=(120, 225, 235), width=7)
        d.polygon([(tx + 46, ty - 6), (tx + 58, ty - 26), (tx + 54, ty - 2)], fill=(150, 240, 250))
        d.polygon([(tx - 46, ty + 6), (tx - 56, ty + 22), (tx - 50, ty + 2)], fill=(150, 240, 250))
        glow = radial_glow(W, H, tx, ty, int(120 * pulse), (90, 220, 235), 0.6)
        arr = np.asarray(img).astype(np.float32) + glow
        img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return img

# ---------------------------------------------------------------- scene: dark end room + chest GUI
def scene_end(frame):
    img = Image.new("RGB", (W, H), (8, 6, 6))
    arr = np.asarray(img).astype(np.float32)
    arr += radial_glow(W, H, 330, 120, 520, (120, 70, 30), 0.42)
    arr += radial_glow(W, H, 1620, 160, 480, (90, 55, 40), 0.30)
    arr += radial_glow(W, H, 960, 560, 720, (60, 44, 30), 0.38)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    # faint stone floor hint
    d.rectangle([0, 880, W, H], fill=(18, 14, 12))
    f = frame - 1770
    if frame <= 1780:
        chest_items = {0: "cobweb", 1: "horseshoe", 2: "sword", 22: "berries"}
    elif frame <= 1796:
        chest_items = {0: "cobweb", 1: "berries", 2: "sword", 22: "leggings" if frame >= 1790 else "berries"}
    else:
        chest_items = {0: "cobweb", 2: "sword", 20: "leggings", 22: "berries"}
    if frame in range(1793, 1801):
        tooltip = ("Stone Sword", "When in Main Hand:")
    elif frame >= 1801:
        tooltip = ("Iron Leggings", "+5 Armour") if frame <= 1804 else None
    else:
        tooltip = None
    cur_x = int(980 + 260 * math.sin(f * 0.4) + 40 * f)
    cur_y = int(520 + 90 * math.sin(f * 0.53 + 2))
    draw_chest_gui(img, tooltip=tooltip, chest_items=chest_items,
                   inv_items={}, cursor=(cur_x % W, cur_y), scale=0.92)
    d = ImageDraw.Draw(img, "RGBA")
    # X close button top center + player icons; name top right
    d.ellipse([940, 6, 986, 52], fill=(0, 0, 0, 140))
    d.line([(953, 17), (973, 37)], fill=(235, 235, 235), width=3)
    d.line([(973, 17), (953, 37)], fill=(235, 235, 235), width=3)
    text_outline(d, (1845, 218), "InProper", font(22), fill=(255, 90, 90), outline=(40, 0, 0), ow=2, anchor="rm")
    # a dark bystander silhouette right side
    draw_char(d, 1445, 1010, 300,
              dict(skin=(90, 70, 60), shirt=(28, 24, 26), pants=(20, 18, 20), pose="idle"), frame=frame)
    draw_char(d, 480, 1020, 260,
              dict(skin=(80, 64, 54), shirt=(24, 22, 24), pants=(18, 16, 18), pose="idle"), frame=frame + 2)
    return img
