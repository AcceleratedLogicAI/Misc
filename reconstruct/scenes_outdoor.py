"""Outdoor voxel-world scenes, drawn procedurally (no reference pixels used)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from helpers import (W, H, vgrad, radial_glow, cloud_blob, spruce, oak, draw_char,
                     name_tag, speckle_region, font, text_outline)

SUN_POS = (178, 130)

def sky_base(arr, sun=True, bright=1.0):
    top = np.array((52, 110, 200), np.float32) * bright
    hor = np.array((168, 205, 232), np.float32) * bright
    t = np.linspace(0, 1, 560, dtype=np.float32)[:, None, None]
    top3 = top[None, None, :]; hor3 = hor[None, None, :]
    band = (top3 * (1 - t) + hor3 * t).astype(np.uint8)
    band = np.repeat(band, W, axis=1)
    arr[:560] = band
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img, "RGBA")
    if sun:
        d.rectangle([SUN_POS[0] - 34, SUN_POS[1] - 34, SUN_POS[0] + 34, SUN_POS[1] + 34], fill=(255, 252, 225, 255))
        d.rectangle([SUN_POS[0] - 44, SUN_POS[1] - 44, SUN_POS[0] + 44, SUN_POS[1] + 44], outline=(255, 255, 230, 90), width=10)
    return img

def clouds(img, frame, brightness=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    col = (255, 255, 255, int(230 * brightness))
    specs = [(240, 90, 1.05, 0.16), (700, 150, 0.8, 0.22), (1150, 80, 1.2, 0.13),
             (1550, 190, 0.75, 0.19), (480, 260, 0.6, 0.26), (1350, 300, 0.55, 0.28)]
    for i, (x, y, s, spd) in enumerate(specs):
        off = (frame * spd * 2.2) % (W + 500) - 250
        xx = (x + off) % (W + 400) - 200
        cloud_blob(d, xx, y, s, col)

def ground(img, top_y=560, base=(69, 119, 46), far=(46, 84, 38)):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, top_y, W, H], fill=base)
    # distant tree-line silhouette at horizon
    rng = np.random.default_rng(5)
    x = -20
    while x < W + 20:
        tw = rng.integers(28, 70)
        th = rng.integers(24, 78)
        d.polygon([(x, top_y + 4), (x + tw, top_y + 4), (x + tw * 0.75, top_y - th), (x + tw * 0.25, top_y - th)], fill=far)
        x += tw * 0.72
    arr = np.array(img)
    speckle_region(arr, 0, top_y + 60, W, H, seed=42, amp=13)
    img.paste(Image.fromarray(arr), (0, 0))
    # dirt patches: clusters of overlapping organic ellipses
    d = ImageDraw.Draw(img, "RGBA")
    dirt_sets = [(300, 985, 190, (104, 72, 42)), (1680, 950, 180, (104, 72, 42)),
                 (1000, 1035, 210, (108, 76, 44)), (450, 720, 90, (100, 68, 40))]
    rng = np.random.default_rng(9)
    for (px, py, pr, col) in dirt_sets:
        for _ in range(9):
            ex = px + (rng.random() - 0.5) * pr * 1.7
            ey = py + (rng.random() - 0.5) * pr * 0.55
            ew = pr * (0.35 + rng.random() * 0.45)
            eh = ew * 0.38
            shade = 0.85 + rng.random() * 0.35
            d.ellipse([ex - ew, ey - eh, ex + ew, ey + eh],
                      fill=(int(col[0] * shade), int(col[1] * shade), int(col[2] * shade), 210))

def castle(draw, cx, base_y, s=1.0, bright=1.0):
    """Big cornucopia-style castle: central dark spire + timbered halls."""
    def c(col): return tuple(int(np.clip(v * bright, 0, 255)) for v in col)
    tan, dark, roof, wood = c((148, 122, 84)), c((58, 50, 44)), c((38, 36, 34)), c((96, 74, 46))
    # central spire tower
    tw = 150 * s
    draw.rectangle([cx - tw / 2, base_y - 560 * s, cx + tw / 2, base_y], fill=c((122, 102, 76)))
    draw.rectangle([cx - tw / 2, base_y - 560 * s, cx - tw / 5, base_y], fill=c((102, 84, 62)))
    # spire roof (dark cone)
    draw.polygon([(cx - tw * 0.72, base_y - 560 * s), (cx + tw * 0.72, base_y - 560 * s), (cx, base_y - 800 * s)], fill=roof)
    draw.polygon([(cx, base_y - 800 * s), (cx + tw * 0.18, base_y - 560 * s), (cx + tw * 0.72, base_y - 560 * s)], fill=c((28, 26, 26)))
    # spire finial
    draw.rectangle([cx - 3 * s, base_y - 860 * s, cx + 3 * s, base_y - 800 * s], fill=roof)
    # tower windows
    for wy in [-480, -380, -280]:
        draw.rectangle([cx - 16 * s, base_y + wy * s, cx + 16 * s, base_y + (wy + 40) * s], fill=c((30, 28, 26)))
        draw.rectangle([cx - 10 * s, base_y + (wy + 6) * s, cx + 10 * s, base_y + (wy + 34) * s], fill=c((255, 214, 120)))
    # side towers
    for side in (-1, 1):
        sx = cx + side * 260 * s
        sw = 95 * s
        draw.rectangle([sx - sw / 2, base_y - 330 * s, sx + sw / 2, base_y], fill=c((136, 114, 82)))
        draw.polygon([(sx - sw * 0.68, base_y - 330 * s), (sx + sw * 0.68, base_y - 330 * s), (sx, base_y - 500 * s)], fill=roof)
        draw.rectangle([sx - 10 * s, base_y - 260 * s, sx + 10 * s, base_y - 215 * s], fill=c((30, 28, 26)))
    # timbered hall wings
    for side in (-1, 1):
        hx = cx + side * 470 * s
        hw, hh = 300 * s, 230 * s
        draw.rectangle([hx - hw / 2, base_y - hh, hx + hw / 2, base_y], fill=tan)
        draw.polygon([(hx - hw * 0.62, base_y - hh), (hx + hw * 0.62, base_y - hh), (hx, base_y - hh - 150 * s)], fill=roof)
        # timber frame
        draw.line([(hx - hw / 2, base_y - hh * 0.52), (hx + hw / 2, base_y - hh * 0.52)], fill=wood, width=int(10 * s))
        for k in range(4):
            px = hx - hw / 2 + (k + 0.5) * hw / 4
            draw.line([(px, base_y - hh), (px, base_y)], fill=wood, width=int(8 * s))
        # glowing windows
        for k in range(3):
            px = hx - hw / 2 + (k + 0.5) * hw / 3
            draw.rectangle([px - 15 * s, base_y - hh * 0.72, px + 15 * s, base_y - hh * 0.42], fill=c((255, 208, 118)))

def house(draw, x, base_y, w, h, bright=1.0, roof=(40, 38, 36)):
    def c(col): return tuple(int(np.clip(v * bright, 0, 255)) for v in col)
    draw.rectangle([x - w / 2, base_y - h, x + w / 2, base_y], fill=c((150, 128, 96)))
    # stone base
    draw.rectangle([x - w / 2, base_y - h * 0.22, x + w / 2, base_y], fill=c((118, 116, 112)))
    # roof (steep dark gable)
    draw.polygon([(x - w * 0.6, base_y - h), (x + w * 0.6, base_y - h), (x, base_y - h * 1.62)], fill=c(roof))
    draw.polygon([(x, base_y - h * 1.62), (x + w * 0.18, base_y - h), (x + w * 0.6, base_y - h)], fill=c((26, 25, 25)))
    # gable trim
    draw.line([(x - w * 0.6, base_y - h), (x, base_y - h * 1.62)], fill=c((120, 96, 56)), width=6)
    draw.line([(x + w * 0.6, base_y - h), (x, base_y - h * 1.62)], fill=c((120, 96, 56)), width=6)
    # door
    draw.rectangle([x - w * 0.09, base_y - h * 0.34, x + w * 0.09, base_y], fill=c((60, 42, 26)))
    # windows
    for side in (-1, 1):
        draw.rectangle([x + side * w * 0.26 - w * 0.075, base_y - h * 0.62, x + side * w * 0.26 + w * 0.075, base_y - h * 0.38], fill=c((40, 36, 30)))
        draw.rectangle([x + side * w * 0.26 - w * 0.055, base_y - h * 0.58, x + side * w * 0.26 + w * 0.055, base_y - h * 0.42], fill=c((255, 214, 130)))

def colonnade(draw, x, base_y, w, h, bright=1.0):
    """Stone arch colonnade segment."""
    def c(col): return tuple(int(np.clip(v * bright, 0, 255)) for v in col)
    draw.rectangle([x, base_y - h, x + w, base_y], fill=c((126, 126, 124)))
    draw.rectangle([x, base_y - h, x + w, base_y - h + 14], fill=c((150, 150, 148)))
    n = 5
    aw = w / n
    for i in range(n):
        ax = x + i * aw + aw * 0.22
        draw.rectangle([ax, base_y - h * 0.72, ax + aw * 0.56, base_y], fill=c((70, 70, 70)))
        draw.ellipse([ax, base_y - h * 0.86, ax + aw * 0.56, base_y - h * 0.58], fill=c((70, 70, 70)))

def cobble_path(img, y_top, y_bot, width_top, width_bot, cx=960, bright=1.0):
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(cx - width_top / 2, y_top), (cx + width_top / 2, y_top),
               (cx + width_bot / 2, y_bot), (cx - width_bot / 2, y_bot)],
              fill=tuple(int(np.clip(v * bright, 0, 255)) for v in (124, 124, 122)))
    arr = np.array(img)
    speckle_region(arr, int(cx - width_bot / 2), y_top, int(cx + width_bot / 2), y_bot, seed=77, amp=22)
    img.paste(Image.fromarray(arr), (0, 0))

def pedestal(draw, cx, base_y, s=1.0):
    draw.rectangle([cx - 95 * s, base_y - 18 * s, cx + 95 * s, base_y], fill=(96, 96, 96))
    draw.rectangle([cx - 70 * s, base_y - 76 * s, cx + 70 * s, base_y - 18 * s], fill=(112, 112, 112))
    draw.rectangle([cx - 70 * s, base_y - 76 * s, cx + 70 * s, base_y - 64 * s], fill=(140, 140, 140))
    draw.ellipse([cx - 58 * s, base_y - 92 * s, cx + 58 * s, base_y - 76 * s], fill=(128, 128, 128))
    draw.ellipse([cx - 40 * s, base_y - 88 * s, cx + 40 * s, base_y - 80 * s], fill=(88, 88, 88))
