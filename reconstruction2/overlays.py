"""Overlay drawing helpers for the benchmark reconstruction. All coordinates in 1920x1080 space."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import math, os

W, H = 1920, 1080
ROBOTO = '/home/user/Misc/work/fonts/ofl/roboto/Roboto[wdth,wght].ttf'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
SANSB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_font_cache = {}
def font(path, size, variation=None):
    key = (path, size, tuple(variation) if variation else None)
    if key not in _font_cache:
        f = ImageFont.truetype(path, size)
        if variation:
            try: f.set_variation_by_axes(variation)
            except Exception: pass
        _font_cache[key] = f
    return _font_cache[key]

def np2pil(a): return Image.fromarray(a)

# ---------- subtitle ----------
SUBT_FONT = None
def subtitle_font(): return font(ROBOTO, 48, [400, 100])

def draw_subtitle(dr, lines, chrome_on):
    sf = subtitle_font()
    pad_x = 10
    line_h = 59
    y0 = 872 if chrome_on else 944
    if len(lines) == 1: lines = ['', lines[0]]
    wmax = 0
    ys = []
    for i, ln in enumerate(lines):
        bb = dr.textbbox((0, 0), ln, font=sf)
        w = bb[2] - bb[0]
        wmax = max(wmax, w)
        y = y0 + i * line_h
        dr.rectangle([409, y, 409 + w + 2 * pad_x, y + line_h], fill=(0, 0, 0, 185))
        dr.text((419, y + 5), ln, font=sf, fill=(255, 255, 255, 255))

# ---------- YouTube chrome ----------
def draw_watch_later(dr, cx, cy, r=13, color=(255,255,255,235), wdt=3):
    dr.ellipse([cx-r, cy-r, cx+r, cy+r], outline=color, width=wdt)
    dr.line([cx, cy, cx, cy-7], fill=color, width=wdt)
    dr.line([cx, cy, cx+6, cy+2], fill=color, width=wdt)

def draw_share(dr, x, y, size=22, color=(255,255,255,235), wdt=3):
    # curved arrow pointing up-right
    dr.arc([x-2, y+2, x+size-2, y+size+4], start=180, end=340, fill=color, width=wdt)
    dr.line([x+size-8, y, x+size-8, y+10], fill=color, width=wdt)
    dr.line([x+size-8, y, x+size-16, y+6], fill=color, width=wdt)

def draw_pause(dr, x, y, s=26, color=(255,255,255,255)):
    dr.rectangle([x, y, x+9, y+s], fill=color)
    dr.rectangle([x+16, y, x+25, y+s], fill=color)

def draw_muted_speaker(dr, x, y, s=24, color=(255,255,255,255)):
    # speaker body
    dr.polygon([(x, y+s*0.35), (x+s*0.32, y+s*0.35), (x+s*0.62, y+s*0.05), (x+s*0.62, y+s*0.95), (x+s*0.32, y+s*0.65), (x, y+s*0.65)], fill=color)
    # x
    x0 = x + s*0.72
    dr.line([x0, y+s*0.28, x0+s*0.28, y+s*0.72], fill=color, width=4)
    dr.line([x0, y+s*0.72, x0+s*0.28, y+s*0.28], fill=color, width=4)

def draw_cc(dr, x, y, w=44, h=28, color=(255,255,255,255)):
    dr.rounded_rectangle([x, y, x+w, y+h], radius=6, fill=(0,0,0,110))
    f = font(SANSB, 15)
    dr.text((x + w/2, y + h/2), 'CC', font=f, fill=color, anchor='mm')

def draw_gear(dr, cx, cy, r=13, color=(255,255,255,255)):
    dr.ellipse([cx-r*0.62, cy-r*0.62, cx+r*0.62, cy+r*0.62], outline=color, width=3)
    for k in range(8):
        a = k*math.pi/4
        x0, y0 = cx+math.cos(a)*r*0.75, cy+math.sin(a)*r*0.75
        x1, y1 = cx+math.cos(a)*r, cy+math.sin(a)*r
        dr.line([x0, y0, x1, y1], fill=color, width=4)

def draw_fullscreen(dr, x, y, s=24, color=(255,255,255,255), wdt=3):
    L = s*0.42
    for dx, dy, sx, sy in [(0,0,1,1),(s,0,-1,1),(0,s,1,-1),(s,s,-1,-1)]:
        dr.line([x+dx, y+dy, x+dx+sx*L, y+dy], fill=color, width=wdt)
        dr.line([x+dx, y+dy, x+dx, y+dy+sy*L], fill=color, width=wdt)

def vertical_grad(size, a_top, a_bot):
    """alpha gradient strip"""
    h, w = size
    col = np.zeros((h, w, 4), np.uint8)
    al = (np.linspace(a_top, a_bot, h)*255).astype(np.uint8)
    col[:, :, 3] = al[:, None]
    return col

def draw_chrome(dr, img, t, duration_s=9370.0, top=True, bottom=True):
    """Draw YouTube player chrome overlay (title, gradients, buttons, progress)."""
    if top:
        # top gradient
        grad = np.zeros((110, W, 4), np.uint8)
        al = (np.linspace(0.82, 0, 110)**1.25*255).astype(np.uint8)
        grad[:, :, 3] = al[:, None]
        img.alpha_composite(Image.fromarray(grad), (0, 0))
        tf = font(ROBOTO, 27, [400, 100])
        dr.text((26, 10), "100 Players Simulate Minecraft's Deadliest Hunger Games!", font=tf, fill=(255,255,255,255))
    if bottom:
        grad = np.zeros((78, W, 4), np.uint8)
        al = (np.linspace(0, 0.80, 78)**1.6*255).astype(np.uint8)
        grad[:, :, 3] = al[:, None]
        img.alpha_composite(Image.fromarray(grad), (0, H-78))
        # progress track + played
        ts = t + 2.0
        played = min(1.0, ts / duration_s)
        x0, x1 = 10, W-10
        y = 1020
        _trk = Image.new('RGBA', img.size, (0,0,0,0))
        ImageDraw.Draw(_trk).rectangle([x0, y, x1, y+4], fill=(255,255,255,60))
        img.alpha_composite(_trk)
        dr = ImageDraw.Draw(img)
        px = x0 + int(played*(x1-x0))
        if px > x0: dr.rectangle([x0, y, px, y+4], fill=(255,0,0,255))
        dr.ellipse([px-7, y-3, px+7, y+11], fill=(255,0,0,255))
        # buttons row
        draw_pause(dr, 28, 1036, 24)
        draw_muted_speaker(dr, 71, 1034, 24)
        ts_font = font(ROBOTO, 22, [400, 100])
        m = int(ts//60); s = int(ts % 60)
        dr.text((128, 1036), f"{m}:{s:02d} / 2:36:10", font=ts_font, fill=(255,255,255,255))
        draw_cc(dr, 1688, 1032, 46, 28)
        draw_gear(dr, 1811, 1047, 14)
        draw_fullscreen(dr, 1862, 1036, 26)
    # top-right persistent icons
    draw_watch_later(dr, 1722, 24, 13)
    draw_share(dr, 1771, 12, 22)

def draw_top_right(dr):
    draw_watch_later(dr, 1722, 24, 13)
    draw_share(dr, 1771, 12, 22)

def draw_red_dot(dr):
    dr.ellipse([-9, 1002, 19, 1030], fill=(230, 40, 40, 255))

# ---------- Minecraft-ish game overlays ----------
def mc_font(size):
    return font(MONO, size)

def draw_mc_text(dr, xy, text, size, fill, shadow=(0,0,0,255), shadow_off=None, anchor='la'):
    f = mc_font(size)
    if shadow_off is None: shadow_off = max(2, size//8)
    x, y = xy
    dr.text((x+shadow_off, y+shadow_off), text, font=f, fill=shadow, anchor=anchor)
    dr.text((x, y), text, font=f, fill=fill, anchor=anchor)

def draw_crosshair(dr, cx=960, cy=540):
    col=(255,255,255,240); dark=(0,0,0,180)
    for (w,h) in [(22,3),(3,22)]:
        dr.rectangle([cx-w//2-1, cy-h//2-1, cx+w//2+1, cy+h//2+1], fill=dark)
    for (w,h) in [(22,3),(3,22)]:
        dr.rectangle([cx-w//2, cy-h//2, cx+w//2, cy+h//2], fill=col)

def draw_heart(dr, x, y, s, fill=(255,43,43,255), outline=(45,5,5,255)):
    """pixel-ish heart centered at x,y with size s"""
    px = s/9.0
    rows = [".XX...XX.", "XXXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."]
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == 'X':
                dr.rectangle([x+i*px, y+j*px, x+(i+1)*px, y+(j+1)*px], fill=fill)
    # outline approximation: skip (small)

def draw_drumstick(dr, x, y, s):
    px = s/9.0
    meat = (162,88,32,255); bone=(230,230,230,255)
    dr.ellipse([x+px*0.2, y+px*0.2, x+px*6.2, y+px*6.2], fill=meat, outline=(60,25,5,255), width=2)
    dr.polygon([(x+px*5.2, y+px*5.2), (x+px*8.6, y+px*8.6), (x+px*7.0, y+px*9.0), (x+px*4.6, y+px*6.6)], fill=bone)

def draw_hearts_hunger(dr, y=956, hearts_x=698, right_x=1005, n=10, pitch=25.4, size=22):
    for i in range(n):
        draw_heart(dr, hearts_x+i*pitch, y, size)
    for i in range(n):
        draw_drumstick(dr, right_x+i*pitch, y, size)

HOTBAR_X0 = 685; HOTBAR_PITCH = 60.4; HOTBAR_SLOT = 54; HOTBAR_Y = 1032
def draw_hotbar_slots(dr, selected=8):
    for i in range(9):
        x = HOTBAR_X0 + i*HOTBAR_PITCH
        dr.rectangle([x, HOTBAR_Y, x+HOTBAR_SLOT, HOTBAR_Y+44], fill=(0,0,0,110), outline=(255,255,255,110), width=2)
    x = HOTBAR_X0 + selected*HOTBAR_PITCH
    dr.rectangle([x-2, HOTBAR_Y-2, x+HOTBAR_SLOT+2, HOTBAR_Y+46], outline=(255,255,255,255), width=3)

def draw_mute_icon(dr, x=40, y=1006, s=44):
    # white microphone with red slash
    dr.rounded_rectangle([x+s*0.32, y, x+s*0.68, y+s*0.55], radius=s*0.16, outline=(255,255,255,230), width=3)
    dr.arc([x+s*0.15, y+s*0.25, x+s*0.85, y+s*0.85], start=0, end=180, fill=(255,255,255,230), width=3)
    dr.line([x+s*0.5, y+s*0.85, x+s*0.5, y+s*1.05], fill=(255,255,255,230), width=3)
    dr.line([x+s*0.08, y+s*1.08, x+s*0.92, y+s*0.02], fill=(255,80,70,255), width=5)

def draw_nametag(dr, cx, y, text, speaker=False):
    f = mc_font(34)
    tw = dr.textlength(text, font=f)
    spk = 40 if speaker else 0
    total = tw + spk
    x0 = cx - total/2
    dr.text((x0+3, y+3), text, font=f, fill=(0,0,0,220))
    dr.text((x0, y), text, font=f, fill=(255,255,255,255))
    if speaker:
        sx = x0 + tw + 12; sy = y + 2
        # speaker glyph
        dr.polygon([(sx, sy+10), (sx+7, sy+10), (sx+13, sy+4), (sx+13, sy+22), (sx+7, sy+16), (sx, sy+16)], fill=(255,255,255,255))
        dr.arc([sx+12, sy+4, sx+26, sy+22], start=-60, end=60, fill=(255,255,255,255), width=2)

def draw_chat(dr, lines_with_colors, x=18, y_bot=812, line_h=18, size=15):
    f = mc_font(size)
    h = len(lines_with_colors)*line_h + 10
    dr.rectangle([x-6, y_bot-h, x+530, y_bot+4], fill=(0,0,0,105))
    for i, (ln, col) in enumerate(lines_with_colors):
        yy = y_bot - (len(lines_with_colors)-i)*line_h
        dr.text((x, yy), ln, font=f, fill=col)

def draw_held_lapis(dr, t):
    """Big blue faceted block held in hand, bottom-right (isometric cube)."""
    bob_y = math.sin(t*1.35)*14
    sway_x = math.sin(t*0.7)*9
    cx, cy = 1505+sway_x, 925+bob_y
    w = 128; h = 74   # half-width and face height
    layer = Image.new('RGBA', (420, 380), (0,0,0,0))
    ld = ImageDraw.Draw(layer)
    # top face (rhombus)
    ld.polygon([(210,20),(210+w,20+h),(210,20+2*h),(210-w,20+h)], fill=(63,82,248,255))
    # left face
    ld.polygon([(210-w,20+h),(210,20+2*h),(210,20+2*h+h),(210-w,20+2*h)], fill=(24,35,205,255))
    # right face
    ld.polygon([(210+w,20+h),(210,20+2*h),(210,20+2*h+h),(210+w,20+2*h)], fill=(16,24,160,255))
    # facets on top
    ld.polygon([(210,40),(262,72),(210,104),(158,72)], fill=(110,130,255,120))
    ld.polygon([(210,64),(240,84),(210,104),(180,84)], fill=(30,45,190,140))
    # left face facet
    ld.polygon([(210-w+18,20+h+26),(210-40,20+2*h+8),(210-40,20+2*h+44),(210-w+18,20+h+66)], fill=(40,56,220,90))
    ld.polygon([(210-w+52,20+h+52),(210-120,20+2*h+36),(210-120,20+2*h+64),(210-w+52,20+h+88)], fill=(10,18,120,110))
    return layer, (int(cx-210), int(cy-150))

def paste_rgba(img, layer, pos):
    img.alpha_composite(layer, pos)


def draw_lapis_block_icon(dr, x, y, s=1.0):
    w = int(19*s); h = int(10*s)
    cx, cy = x+w, y+2
    dr.polygon([(cx, cy), (cx+w, cy+h), (cx, cy+2*h), (cx-w, cy+h)], fill=(63,82,248,255))
    dr.polygon([(cx-w, cy+h), (cx, cy+2*h), (cx, cy+2*h+h), (cx-w, cy+2*h)], fill=(24,35,205,255))
    dr.polygon([(cx+w, cy+h), (cx, cy+2*h), (cx, cy+2*h+h), (cx+w, cy+2*h)], fill=(16,24,160,255))

def draw_elytra_icon(dr, cx, cy, size=26):
    # stylized wing chevron
    col=(205,205,212,235)
    dr.polygon([(cx, cy+size*0.5), (cx-size, cy-size*0.1), (cx-size*0.55, cy+size*0.1), (cx-size*0.25, cy+size*0.75)], fill=col)
    dr.polygon([(cx, cy+size*0.5), (cx+size, cy-size*0.1), (cx+size*0.55, cy+size*0.1), (cx+size*0.25, cy+size*0.75)], fill=col)

def draw_heart(dr, x, y, s, fill=(255,43,43,255), outline=(45,5,5,255)):
    px = s/9.0
    rows = [".XX...XX.", "XXXXXXXXX", "XXXXXXXXX", ".XXXXXXX.", "..XXXXX..", "...XXX...", "....X...."]
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == 'X':
                dr.rectangle([x+i*px, y+j*px, x+(i+1)*px, y+(j+1)*px], fill=fill)

def draw_drumstick(dr, x, y, s):
    px = s/9.0
    meat = (168,96,36,255); bone=(235,235,235,255)
    dr.ellipse([x+px*0.3, y+px*0.3, x+px*5.6, y+px*5.6], fill=meat, outline=(60,28,6,255), width=2)
    dr.line([x+px*4.6, y+px*4.6, x+px*8.2, y+px*8.2], fill=bone, width=int(px*1.6))
    dr.ellipse([x+px*6.8, y+px*6.8, x+px*9.2, y+px*9.2], fill=bone)
