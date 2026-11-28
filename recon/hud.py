"""Minecraft HUD overlay (hotbar, hearts, hunger, xp, chat, mic badge, titles)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import overlay

W, H = 1920, 1080

HOTBAR_X = 695
HOTBAR_Y = 992
SLOT = 60

CHAT_LINES = [
    ("husksss: golem in the pocket", (200, 200, 200)),
    ("O3hark0amer: H000", (200, 200, 200)),
    ("DrDukeYT: 30 kills just from me", (200, 200, 200)),
    ("[Broadcast] 3", (255, 85, 85)),
    ("[Broadcast] 2", (255, 85, 85)),
    ("[Broadcast] 1", (255, 85, 85)),
    ("[Broadcast] The 3rd Annual Hunger Games have", (255, 255, 85)),
    ("officially begun!", (255, 255, 85)),
    ("[Broadcast] PvP will be enabled in 68 seconds", (255, 85, 85)),
]


def _heart(d, x, y, s, fill=(210, 30, 30), dark=(60, 8, 8)):
    """8x8 minecraft-ish heart at scale s."""
    px = [(1, 2), (2, 1), (3, 1), (4, 2), (5, 1), (6, 1), (7, 2),
          (0, 3), (0, 4), (0, 5), (1, 6), (2, 7), (3, 7), (4, 8), (5, 8),
          (6, 7), (7, 6), (8, 5), (8, 4), (8, 3)]
    for (a, b) in px:
        d.rectangle([x + a * s, y + b * s, x + (a + 1) * s - 1, y + (b + 1) * s - 1], fill=fill)
    d.rectangle([x + 1 * s, y + 2 * s, x + 3 * s, y + 3 * s], fill=(255, 120, 120))
    d.rectangle([x + 2 * s, y + 6 * s, x + 5 * s, y + 7 * s], fill=dark)


def _drumstick(d, x, y, s):
    d.rectangle([x + 1 * s, y + 2 * s, x + 6 * s, y + 7 * s], fill=(150, 96, 60))
    d.rectangle([x + 2 * s, y + 3 * s, x + 5 * s, y + 6 * s], fill=(196, 140, 92))
    d.rectangle([x + 5 * s, y + 6 * s, x + 8 * s, y + 8 * s], fill=(235, 235, 225))


def _slot(d, x, y, s, sel=False, fill=(58, 58, 58)):
    d.rectangle([x, y, x + 20 * s, y + 20 * s], fill=fill)
    d.rectangle([x, y, x + 20 * s, y + 2 * s], fill=(140, 140, 140))
    if sel:
        d.rectangle([x - 2, y - 2, x + 20 * s + 1, y + 20 * s + 1], outline=(250, 250, 250), width=4)


def hud_layer(f, t, hearts=10, hunger=10, xp=0.35, sel=8, chat=True, mic=True,
              crosshair=True, nametag=None, nametag_xy=None, go_text=False,
              tooltip=None, hotbar_y=HOTBAR_Y, hotbar_x=HOTBAR_X):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    s = 3
    # ---- chat
    if chat:
        y = 706
        fnt = overlay.mc_font(17)
        for (txt, col) in CHAT_LINES:
            tw = d.textlength(txt, font=fnt)
            d.rectangle([2, y - 1, tw + 10, y + 17], fill=(0, 0, 0, 110))
            d.text((5, y), txt, font=fnt, fill=col + (235,))
            y += 19
    # ---- hearts/hunger
    hy = hotbar_y - 26
    for i in range(10):
        full = i < hearts
        _heart(d, hotbar_x + i * 24, hy, 3, fill=(190, 28, 28) if full else (40, 20, 20),
               dark=(40, 6, 6))
    for i in range(10):
        _drumstick(d, hotbar_x + 546 - 24 - i * 24, hy, 3)
    # ---- xp bar
    d.rectangle([hotbar_x, hotbar_y - 8, hotbar_x + 546, hotbar_y - 2], fill=(10, 18, 10, 200))
    d.rectangle([hotbar_x, hotbar_y - 8, hotbar_x + int(546 * xp), hotbar_y - 2],
                fill=(120, 240, 70, 220))
    # ---- hotbar
    for i in range(9):
        _slot(d, hotbar_x + i * SLOT, hotbar_y, 3, sel=(i == sel))
    # ---- mic badge (recording indicator)
    if mic:
        bx, by = 22, 1026
        d.ellipse([bx, by, bx + 34, by + 40], fill=(20, 20, 20, 170))
        d.rounded_rectangle([bx + 11, by + 6, bx + 22, by + 22], radius=6, fill=(240, 240, 240))
        d.arc([bx + 6, by + 12, bx + 27, by + 30], 0, 180, fill=(240, 240, 240), width=2)
        d.line([bx + 16, by + 30, bx + 16, by + 34], fill=(240, 240, 240), width=2)
        d.line([bx + 3, by + 3, bx + 31, by + 39], fill=(220, 30, 30), width=4)
    if crosshair:
        d.line([W // 2 - 10, H // 2, W // 2 + 10, H // 2], fill=(235, 235, 235, 190), width=2)
        d.line([W // 2, H // 2 - 10, W // 2, H // 2 + 10], fill=(235, 235, 235, 190), width=2)
    if nametag and nametag_xy:
        fnt = overlay.mc_font(22)
        tw = d.textlength(nametag, font=fnt)
        x, y = nametag_xy
        d.rectangle([x - 4, y - 2, x + tw + 4, y + 26], fill=(0, 0, 0, 90))
        d.text((x, y), nametag, font=fnt, fill=(250, 250, 250))
    if go_text:
        fnt = overlay.mc_font(64)
        x, y = 700, 352
        tw = d.textlength('Go', font=fnt)
        for ox, oy in [(-3, 0), (3, 0), (0, -3), (0, 3), (2, 2), (-2, -2), (2, -2), (-2, 2)]:
            d.text((x + ox, y + oy), 'Go', font=fnt, fill=(40, 36, 10))
        d.text((x, y), 'Go', font=fnt, fill=(248, 240, 60))
    if tooltip:
        x, y = tooltip
        fnt = overlay.mc_font(16)
        tw = d.textlength('Golden Apple', font=fnt)
        d.rectangle([x - 6, y - 4, x + tw + 6, y + 20], fill=(20, 10, 60, 200))
        d.rectangle([x - 6, y - 4, x + tw + 6, y + 20], outline=(90, 60, 180, 220), width=2)
        d.text((x, y), 'Golden Apple', font=fnt, fill=(255, 255, 220))
    return lay


def held_item_layer(kind='blue', x0=1740, y0=940, scale=1.0):
    """Large first-person held item at bottom-right (blocky sword like the ref)."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if kind == 'blue':
        pts = [(x0 + 30, y0 + 130), (x0 + 95, y0 + 25), (x0 + 175, y0 + 40), (x0 + 120, y0 + 160)]
        d.polygon(pts, fill=(40, 40, 220, 255))
        d.polygon([(x0 + 95, y0 + 25), (x0 + 175, y0 + 40), (x0 + 150, y0 + 95), (x0 + 85, y0 + 70)],
                  fill=(70, 70, 245, 255))
    return lay


def chest_gui_layer():
    """Chest + inventory GUI (dark cave shot)."""
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0, w, h = 1310, 350, 480, 450
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(198, 198, 198, 255))
    d.rectangle([x0 + 4, y0 + 4, x0 + w - 4, y0 + h - 4], outline=(85, 85, 85, 255), width=3)
    d.text((x0 + 14, y0 + 12), 'Chest', font=overlay.mc_font(20), fill=(64, 64, 64))
    for i in range(9):
        for j in range(3):
            sx, sy = x0 + 16 + i * 48, y0 + 46 + j * 48
            d.rectangle([sx, sy, sx + 40, sy + 40], fill=(139, 139, 139))
            d.rectangle([sx, sy, sx + 40, sy + 40], outline=(55, 55, 55), width=2)
    d.text((x0 + 14, y0 + 200), 'Inventory', font=overlay.mc_font(20), fill=(64, 64, 64))
    for j in range(3):
        for i in range(9):
            sx, sy = x0 + 16 + i * 48, y0 + 232 + j * 48
            d.rectangle([sx, sy, sx + 40, sy + 40], fill=(139, 139, 139))
            d.rectangle([sx, sy, sx + 40, sy + 40], outline=(55, 55, 55), width=2)
    for i in range(9):
        sx, sy = x0 + 16 + i * 48, y0 + 380
        d.rectangle([sx, sy, sx + 40, sy + 40], fill=(139, 139, 139))
        d.rectangle([sx, sy, sx + 40, sy + 40], outline=(55, 55, 55), width=2)
    return lay
