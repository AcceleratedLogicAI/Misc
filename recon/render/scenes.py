#!/usr/bin/env python3
"""Parametric scene models.  Each scene builds a cached oversize base plate
(static world layers) once; per-frame work = windowed translate (camera pan)
+ dynamic actors (blob-tracked rigs), particles, and stochastic sparkle.
All content is synthesized from mathematical/procedural descriptions."""
import numpy as np, json, math
from engine import (W, H, ROOT, vgradw, hash2, hash2v, value_noise, fbm, mc_text,
                    mc_text_size, ramp, lerp)

M = 560                      # canvas margin for camera pan
CW, CH = W + 2 * M, H + 2 * M
PANS = json.load(open(ROOT + "analysis/pans.json"))
try:
    FIT = json.load(open(ROOT + "fit/scene_fit.json"))
except Exception:
    FIT = {}
TRACKS = json.load(open(ROOT + "analysis/blob_tracks.json"))
SCENES = [(0, 350), (351, 445), (446, 495), (496, 562), (563, 765), (766, 778),
          (779, 900), (901, 1004), (1005, 1142), (1143, 1259), (1260, 1347),
          (1348, 1557), (1558, 1795), (1796, 1806)]

def pan_of(si, f):
    if si == 6: return 0.0, 0.0
    path = PANS[str(si)]
    a, b = path[0], path[-1]
    if f <= a[0]: x, y = a[1], a[2]
    elif f >= b[0]: x, y = b[1], b[2]
    else:
        for i in range(len(path) - 1):
            if path[i][0] <= f <= path[i + 1][0]:
                t = (f - path[i][0]) / max(1, path[i + 1][0] - path[i][0])
                x = lerp(path[i][1], path[i + 1][1], t)
                y = lerp(path[i][2], path[i + 1][2], t)
                break
    return x, y

def track_of(key, f):
    row = TRACKS[key][f]
    if row[1] is None: return None
    return row[1] + M, row[2] + M, row[3]

def new_canvas():
    return np.zeros((CH, CW, 3), np.float32)

def rect(img, x0, y0, x1, y1, c):
    img[max(0, y0):y1, max(0, x0):x1] = c

def noise_rect(img, x0, y0, x1, y1, c0, c1, scale=1.0, seed=0, oct=3):
    y1 = min(y1, img.shape[0]); x1 = min(x1, img.shape[1])
    y0 = max(0, y0); x0 = max(0, x0)
    if y0 >= y1 or x0 >= x1: return
    ys, xs = np.mgrid[y0:y1, x0:x1]
    n = fbm(xs.astype(np.float32) / (24 * scale), ys.astype(np.float32) / (24 * scale), oct, seed)
    c0 = np.array(c0, np.float32); c1 = np.array(c1, np.float32)
    img[y0:y1, x0:x1] = c0[None, None, :] * (1 - n[:, :, None]) + c1[None, None, :] * n[:, :, None]

def box3(img, x, y, w, h, ctop, cfront, cside=None, sw=0):
    """fake-3d block: front face + top sliver + side sliver"""
    rect(img, x, y, x + w, y + h, cfront)
    if sw:
        rect(img, x, y - sw, x + w, y, ctop)
        if cside is not None:
            for i in range(sw):
                img[y - sw + i:y + h, x + w + i] = cside

def tree(img, x, y, s, trunk=(150, 105, 60), leaf=(120, 165, 55), leaf2=(95, 140, 45)):
    rect(img, x - int(6 * s), y - int(60 * s), x + int(6 * s), y, trunk)
    rect(img, x - int(28 * s), y - int(120 * s), x + int(28 * s), y - int(60 * s), leaf)
    rect(img, x - int(20 * s), y - int(160 * s), x + int(20 * s), y - int(110 * s), leaf2)
    rect(img, x - int(11 * s), y - int(185 * s), x + int(11 * s), y - int(155 * s), leaf)

def spruce(img, x, y, s, c=(45, 75, 45)):
    for i in range(4):
        w = int((30 - i * 7) * s); hh = int(28 * s)
        rect(img, x - w, y - (i + 1) * hh, x + w, y - i * hh, c)
    rect(img, x - int(4 * s), y - int(15 * s), x + int(4 * s), y, (90, 60, 40))

RIG_COLORS = {
    'suit':  dict(head=(150, 160, 170), body=(30, 28, 26), arm=(35, 33, 30), leg=(40, 36, 32)),
    'check': dict(head=(220, 210, 190), body=(120, 110, 100), arm=(60, 60, 190), leg=(200, 40, 40)),
    'white': dict(head=(235, 235, 235), body=(240, 240, 240), arm=(238, 238, 238), leg=(230, 230, 230)),
    'purp':  dict(head=(190, 60, 220), body=(160, 40, 200), arm=(150, 40, 190), leg=(140, 35, 180)),
    'red':   dict(head=(220, 90, 80), body=(200, 60, 55), arm=(190, 55, 50), leg=(180, 50, 45)),
    'yell':  dict(head=(240, 210, 80), body=(235, 200, 70), arm=(230, 195, 65), leg=(225, 185, 60)),
}

def rig(img, x, y, s, kind, phase=0.0, lying=False):
    c = RIG_COLORS[kind]
    u = s
    if lying:
        rect(img, x - int(4 * u), y - int(2 * u), x + int(4 * u), y + int(2 * u), c['body'])
        rect(img, x + int(4 * u), y - int(2 * u), x + int(6 * u), y + int(1 * u), c['head'])
        return
    sw = math.sin(phase) * u * 1.2
    rect(img, x - int(2 * u), y - int(6 * u), x - int(0.2 * u), y + int(int(sw)), c['leg'])
    rect(img, x + int(0.2 * u), y - int(6 * u), x + int(2 * u), y - int(int(sw)), c['leg'])
    rect(img, x - int(2 * u), y - int(12 * u), x + int(2 * u), y - int(6 * u), c['body'])
    rect(img, x - int(3 * u), y - int(12 * u), x - int(2 * u), y - int(7 * u) + int(sw), c['arm'])
    rect(img, x + int(2 * u), y - int(12 * u), x + int(3 * u), y - int(7 * u) - int(sw), c['arm'])
    rect(img, x - int(2 * u), y - int(16 * u), x + int(2 * u), y - int(12 * u), c['head'])

def star(img, x, y, r, c=(240, 240, 230), a=1.0):
    x, y = int(x), int(y)
    for i in range(-r, r + 1):
        w = max(1, int(r * 0.18))
        if 0 <= y + i < CH and 0 <= x - w < CW:
            img[y + i, max(0, x - w):x + w] = c
        if 0 <= x + i < CW:
            img[max(0, y - w):y + w, x + i] = c

# ---------------------------------------------------------------- scene plates
_cache = {}

def plate_s1():
    img = new_canvas()
    img[:M + 430] = vgradw(M + 430, CW, (125, 195, 232), (205, 232, 238))[:]
    ys, xs = np.mgrid[0:M + 430, 0:CW]
    cl = fbm(xs.astype(np.float32) / 90, ys.astype(np.float32) / 45, 3, 5)
    m = (cl > 0.62) & (ys < 330)
    img[:M + 430][m] = (245, 248, 250)
    for (cx, cy, cw, ch) in ((M+250,60,220,60),(M+330,40,140,50),(M+700,90,260,55),(M+780,70,150,45),(M+1250,50,200,50),(M+1600,100,180,45)):
        rect(img, cx, cy, cx+cw, cy+ch, (242, 247, 250))
        rect(img, cx+30, cy-18, cx+cw-40, cy, (242, 247, 250))
    # distant castle left
    for (x, w, h) in ((M + 80, 90, 300), (M + 200, 70, 360), (M + 330, 100, 260), (M + 470, 60, 330)):
        rect(img, x, M + 430 - h, x + w, M + 430, (228, 218, 198))
        rect(img, x + w // 3, M + 430 - h - 40, x + 2 * w // 3, M + 430 - h, (215, 205, 185))
    # trees
    tree(img, M + 730, M + 470, 2.2); tree(img, M + 1010, M + 460, 1.6)
    tree(img, M + 350, M + 480, 1.3); tree(img, M + 150, M + 470, 1.0)
    # right building
    rect(img, M + 1130, M + 0, CW, M + 760, (148, 148, 150))
    noise_rect(img, M + 1130, 0, CW, M + 760, (140, 138, 140), (165, 162, 160), 1.4, 9)
    rect(img, M + 1130, M + 60, M + 1230, M + 760, (150, 100, 58))
    rect(img, M + 1400, M + 0, M + 1480, M + 760, (140, 92, 52))
    rect(img, M + 1250, M + 120, M + 1390, M + 300, (60, 42, 30))
    rect(img, M + 1500, M + 80, M + 1700, M + 260, (70, 50, 35))
    rect(img, M + 1660, M + 140, CW, M + 200, (160, 105, 60))
    rect(img, M + 1660, M + 200, CW, M + 240, (120, 75, 45))
    noise_rect(img, 0, M + 430, CW, M + 760, (100, 148, 52), (120, 168, 62), 1.2, 7)
    rect(img, 0, M + 560, CW, M + 640, (120, 90, 50))
    # hedges
    for x in range(M - 40, M + 700, 120):
        box3(img, x, M + 600, 118, 180, (130, 180, 70), (105, 155, 55), (85, 130, 45), 10)
    for x in range(M + 880, M + 1300, 130):
        box3(img, x, M + 590, 126, 190, (125, 175, 65), (100, 150, 52), (80, 125, 42), 10)
    # plaza floor: perspective checker
    y0 = M + 740
    ys = np.arange(y0, CH)[:, None].astype(np.float32)
    xs = np.arange(0, CW)[None, :].astype(np.float32)
    z = 260.0 / np.maximum(6.0, (ys - y0 + 26))
    u = (xs - CW / 2) * 1.83 / (ys - y0 + 26)
    v = 750.0 / (ys - y0 + 26)
    ti = np.floor(u).astype(np.int64); tj = np.floor(v).astype(np.int64)
    hsh = hash2v(ti, tj, 3)
    pal = np.array([(125, 190, 70), (205, 125, 45), (150, 95, 55), (95, 150, 55)], np.float32)
    idx = (hsh * 4).astype(np.int64) % 4
    col = pal[idx]
    mot = (hash2v(ti * 7, tj * 7, 4) - 0.5) * 14
    col = col + mot[:, :, None] + ((hash2v(xs.astype(np.int64) // 6, ys.astype(np.int64) // 6, 8) - 0.5) * 10)[:, :, None]
    img[y0:CH] = col
    rect(img, 0, y0 - 4, CW, y0, (110, 160, 60))
    return img

def plate_s2():
    img = new_canvas()
    img[:M + 300] = vgradw(M + 300, CW, (150, 210, 235), (215, 235, 240))[:]
    noise_rect(img, 0, M + 300, CW, M + 640, (215, 190, 130), (235, 210, 150), 1.2, 11)
    rect(img, M + 1450, 0, CW, M + 700, (70, 150, 150))
    noise_rect(img, M + 1450, 0, CW, M + 700, (60, 140, 140), (90, 170, 165), 1.0, 12)
    rect(img, M + 1450, 0, M + 1520, M + 700, (150, 100, 58))
    for x in range(M - 40, M + 500, 110):
        box3(img, x, M + 430, 108, 150, (120, 175, 60), (95, 150, 50), (75, 120, 40), 8)
    tree(img, M + 700, M + 430, 1.4); tree(img, M + 1000, M + 420, 1.1)
    ys = np.arange(M + 640, CH)[:, None].astype(np.float32)
    xs = np.arange(CW)[None, :].astype(np.float32)
    n = fbm(xs / 40, ys / 40, 3, 13)
    img[M + 640:CH] = (np.array((228, 200, 140), np.float32) * (1 - n[:, :, None]) * 1.0 +
                       np.array((205, 175, 120), np.float32) * n[:, :, None])
    return img

def plate_s3():
    img = new_canvas()
    img[:] = (72, 48, 32)
    noise_rect(img, 0, 0, CW, CH, (66, 44, 30), (88, 60, 40), 1.0, 21)
    rect(img, M + 850, M + 120, M + 1400, M + 780, (238, 220, 180))
    rect(img, M + 900, M + 170, M + 1350, M + 760, (250, 238, 205))
    rect(img, M + 800, M + 80, M + 1450, M + 120, (95, 65, 42))
    return img

def plate_s4():
    img = new_canvas()
    img[:M + 350] = vgradw(M + 350, CW, (150, 205, 235), (210, 232, 240))[:]
    noise_rect(img, 0, M + 620, CW, CH, (110, 165, 60), (85, 140, 50), 1.0, 31)
    rect(img, M + 300, M + 330, M + 1250, M + 640, (212, 182, 142))
    noise_rect(img, M + 300, M + 330, M + 1250, M + 640, (205, 175, 135), (225, 195, 155), 1.2, 32)
    for i in range(6):
        rect(img, M + 260 + i * 20, M + 330 - i * 26, M + 1290 - i * 20, M + 334 - i * 26, (95, 62, 40))
    rect(img, M + 480, M + 430, M + 620, M + 560, (70, 90, 110))
    rect(img, M + 900, M + 430, M + 1040, M + 560, (70, 90, 110))
    tree(img, M + 150, M + 640, 1.6); tree(img, M + 1450, M + 640, 1.8)
    tree(img, M + 1700, M + 660, 1.4)
    return img

def plate_s5():
    img = new_canvas()
    img[:M + 180] = vgradw(M + 180, CW, (140, 205, 235), (200, 228, 238))[:]
    # teal brick wall
    y0, y1 = M + 100, M + 700
    rect(img, 0, y0, CW, y1, (75, 152, 152))
    for ry in range(y0, y1, 42):
        off = 44 if (ry // 42) % 2 else 0
        for rx in range(-44 + off, CW, 88):
            hsh = hash2(rx // 88, ry // 42, 41)
            c = np.array((75, 152, 152), np.float32) * (0.85 + 0.3 * hsh)
            rect(img, rx + 2, ry + 2, rx + 86, ry + 40, tuple(int(v) for v in c))
        rect(img, 0, ry, CW, ry + 2, (55, 115, 115))
    tree(img, M + 250, M + 300, 1.5); tree(img, M + 620, M + 280, 1.2)
    rect(img, M + 1500, M + 0, CW, M + 700, (205, 175, 130))
    noise_rect(img, M + 1500, 0, CW, M + 700, (198, 168, 124), (220, 190, 145), 1.2, 43)
    ys = np.arange(M + 700, CH)[:, None].astype(np.float32)
    xs = np.arange(CW)[None, :].astype(np.float32)
    n = fbm(xs / 46, ys / 46, 3, 44)
    img[M + 700:CH] = (np.array((232, 208, 165), np.float32)[None, None, :] * (1 - n[:, :, None]) +
                       np.array((210, 185, 145), np.float32)[None, None, :] * n[:, :, None])
    for i in range(0, CW, 160):
        rect(img, i, M + 700, i + 3, CH, (190, 165, 130))
    return img

def plate_s6():
    img = new_canvas()
    for ry in range(0, CH, 54):
        c = (72, 132, 172) if (ry // 54) % 2 else (62, 120, 160)
        noise_rect(img, 0, ry, CW, ry + 52, tuple(int(v * 0.92) for v in c), c, 0.8, 51 + ry)
        rect(img, 0, ry + 52, CW, ry + 54, (45, 90, 115))
    return img

def plate_s7():
    img = new_canvas()
    for ry in range(0, CH, 92):
        noise_rect(img, 0, ry, CW, ry + 88, (148, 98, 54), (168, 114, 66), 1.0, 61 + ry)
        rect(img, 0, ry + 88, CW, ry + 92, (105, 66, 36))
    for rx in range(0, CW, 300):
        rect(img, rx, 0, rx + 4, CH, (120, 78, 42))
    # parchment map
    ys, xs = np.mgrid[0:CH, 0:CW]
    xf = xs.astype(np.float32); yf = ys.astype(np.float32)
    edge = (fbm(xf / 60, yf / 60, 3, 71) - 0.5) * 70
    margin = np.minimum(np.minimum(xf - (M + 210), (M + 1710) - xf),
                        np.minimum(yf - (M + 25), (M + 935) - yf))
    m2 = margin + edge
    parch = m2 > 0
    ring = (m2 <= 0) & (m2 > -26)
    g = fbm(xf / 130, yf / 130, 4, 72)
    land = np.zeros((CH, CW), np.float32)
    land[:] = g
    col = (np.array((92, 142, 62), np.float32)[None, None, :] * (1 - g[:, :, None]) +
           np.array((118, 168, 78), np.float32)[None, None, :] * g[:, :, None])
    snow = fbm(xf / 90 + 40, yf / 90, 4, 73) > 0.66
    lake = fbm(xf / 70 + 90, yf / 70 + 30, 3, 74) > 0.72
    col[snow] = (238, 240, 242)
    col[lake & ~snow] = (125, 175, 235)
    img[parch] = col[parch]
    img[ring] = (212, 192, 156)
    return img

MAP_LABELS = [("Home", 480, 271), ("Castle", 1285, 225), ("Cornucopia", 870, 442), ("Tower", 830, 668)]

def plate_s8():
    img = new_canvas()
    img[:M + 330] = vgradw(M + 330, CW, (165, 205, 225), (215, 230, 235))[:]
    rect(img, 0, M + 330, CW, M + 620, (150, 150, 152))
    for ry in range(M + 330, M + 620, 36):
        off = 40 if (ry // 36) % 2 else 0
        for rx in range(-40 + off, CW, 80):
            hsh = hash2(rx // 80, ry // 36, 81)
            c = np.array((150, 150, 152), np.float32) * (0.82 + 0.3 * hsh)
            rect(img, rx + 2, ry + 2, rx + 78, ry + 34, tuple(int(v) for v in c))
    for x in range(0, CW, 260):
        spruce(img, x + 80, M + 340, 1.5, (50, 82, 50))
    noise_rect(img, 0, M + 620, CW, CH, (108, 158, 66), (86, 136, 54), 1.0, 82)
    for i, x in enumerate(range(M + 60, M + 1900, 190)):
        box3(img, x, M + 640 + (i % 3) * 14, 60, 46, (170, 170, 172), (140, 140, 142), (110, 110, 112), 6)
    return img

def plate_s9():
    img = new_canvas()
    img[:M + 520] = vgradw(M + 520, CW, (250, 185, 148), (205, 205, 215))[:]
    rect(img, 0, M + 700, CW, M + 760, (125, 152, 168))
    noise_rect(img, 0, M + 760, CW, CH, (74, 112, 62), (58, 94, 50), 1.0, 91)
    for x in range(0, CW, 150):
        hsh = hash2(x, 7, 92)
        spruce(img, x + int(60 * hsh), M + 700 - int(40 * hsh), 1.6 + 0.7 * hsh, (42, 70, 44))
    rect(img, M + 700, M + 380, M + 1150, M + 700, (196, 168, 132))
    for i in range(5):
        rect(img, M + 660 + i * 16, M + 380 - i * 22, M + 1190 - i * 16, M + 384 - i * 22, (88, 60, 40))
    spruce(img, M + 500, M + 700, 2.2, (40, 68, 42))
    spruce(img, M + 1400, M + 700, 2.4, (40, 68, 42))
    return img

def plate_s10():
    img = new_canvas()
    ys, xs = np.mgrid[0:CH, 0:CW]
    g = fbm(xs.astype(np.float32) / 160, ys.astype(np.float32) / 160, 3, 101)
    img[:] = (np.array((96, 138, 74), np.float32)[None, None, :] * (1 - g[:, :, None]) +
              np.array((128, 168, 96), np.float32)[None, None, :] * g[:, :, None])
    rect(img, M + 1500, 0, CW, CH, (96, 64, 42))
    noise_rect(img, M + 1500, 0, CW, CH, (88, 58, 38), (110, 74, 48), 0.8, 102)
    rect(img, M + 1300, M + 100, M + 1520, M + 500, (190, 120, 60))
    for i in range(14):
        h1 = hash2(i, 3, 103); h2 = hash2(i, 5, 104)
        star(img, M + 300 + 1300 * h1, M + 150 + 700 * h2, 14 + int(10 * h1), (225, 235, 235))
    return img

def plate_s11():
    img = new_canvas()
    ys, xs = np.mgrid[0:CH, 0:CW]
    g = fbm(xs.astype(np.float32) / 220, ys.astype(np.float32) / 220, 2, 111)
    img[:] = (np.array((70, 120, 90), np.float32)[None, None, :] * (1 - g[:, :, None]) +
              np.array((120, 160, 120), np.float32)[None, None, :] * g[:, :, None])
    rect(img, M + 1400, M + 200, M + 1750, M + 800, (190, 110, 50))
    rect(img, M + 200, M + 600, M + 700, CH, (60, 110, 130))
    return img

def plate_s12():
    img = new_canvas()
    img[:M + 420] = vgradw(M + 420, CW, (252, 172, 132), (235, 200, 185))[:]
    noise_rect(img, 0, M + 380, CW, M + 640, (52, 84, 50), (66, 100, 60), 1.2, 120)
    for x in range(0, CW, 130):
        hsh = hash2(x, 9, 121)
        spruce(img, x + int(50 * hsh), M + 620 - int(50 * hsh), 1.7 + 0.8 * hsh, (38, 66, 40))
    noise_rect(img, 0, M + 620, CW, CH, (96, 152, 62), (76, 128, 50), 1.0, 122)
    return img

def plate_s13():
    img = new_canvas()
    img[:M + 300] = vgradw(M + 300, CW, (250, 175, 140), (230, 200, 185))[:]
    for x in range(0, CW, 170):
        hsh = hash2(x, 11, 131)
        spruce(img, x, M + 480 - int(30 * hsh), 1.5 + 0.6 * hsh, (40, 68, 42))
    rect(img, 0, M + 300, CW, M + 820, (152, 152, 154))
    for ry in range(M + 300, M + 820, 60):
        off = 60 if (ry // 60) % 2 else 0
        for rx in range(-60 + off, CW, 120):
            hsh = hash2(rx // 120, ry // 60, 132)
            c = np.array((152, 152, 154), np.float32) * (0.8 + 0.35 * hsh)
            rect(img, rx + 2, ry + 2, rx + 118, ry + 58, tuple(int(v) for v in c))
    noise_rect(img, 0, M + 820, CW, CH, (196, 176, 148), (176, 156, 130), 1.0, 133)
    return img

def plate_s14():
    img = new_canvas()
    img[:] = (14, 11, 10)
    noise_rect(img, 0, 0, CW, CH, (12, 9, 8), (22, 17, 15), 1.0, 141)
    x0, y0, x1, y1 = M + 1344, M + 240, M + 1494, M + 480
    rect(img, x0, y0, x1, y1, (232, 232, 232))
    for i in range(1, 4):
        rect(img, x0 + i * (x1 - x0) // 4, y0, x0 + i * (x1 - x0) // 4 + 2, y1, (170, 170, 170))
    for j in range(1, 7):
        rect(img, x0, y0 + j * (y1 - y0) // 7, x1, y0 + j * (y1 - y0) // 7 + 2, (170, 170, 170))
    rect(img, M + 1500, M + 268, M + 1560, M + 300, (190, 60, 60))
    return img

PLATES = {0: plate_s1, 1: plate_s2, 2: plate_s3, 3: plate_s4, 4: plate_s5, 5: plate_s6,
          6: plate_s7, 7: plate_s8, 8: plate_s9, 9: plate_s10, 10: plate_s11,
          11: plate_s12, 12: plate_s13, 13: plate_s14}

def get_plate(si):
    if si not in _cache:
        _cache[si] = PLATES[si]()
    return _cache[si]

# ---------------------------------------------------------------- HUD
HEART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
DRUM = ["0001110", "0011111", "0111110", "0011100", "0110110", "1100011"]

def pix(img, x, y, rows, scale, c):
    for r, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '1':
                rect(img, x + i * scale, y + r * scale, x + (i + 1) * scale, y + (r + 1) * scale, c)

def hud(img, f):
    for i in range(10):
        pix(img, 690 + i * 25, 958, HEART, 3, (205, 35, 35))
        pix(img, 990 + i * 25, 958, DRUM, 3, (185, 125, 60))
    for i in range(9):
        x = 690 + i * 60
        sel = (i == 8)
        rect(img, x, 1010, x + 56, 1066, (58, 58, 52))
        c = (235, 235, 235) if sel else (120, 120, 120)
        rect(img, x, 1010, x + 56, 1013, c); rect(img, x, 1063, x + 56, 1066, c)
        rect(img, x, 1010, x + 3, 1066, c); rect(img, x + 53, 1010, x + 56, 1066, c)
    pix(img, 62, 978, ["01110", "01110", "01110", "11111", "00100", "01110"], 4, (230, 230, 230))
    if f >= 1292:
        for i in range(8):
            rect(img, 58 + i * 4, 974 + i * 4, 62 + i * 4, 978 + i * 4, (200, 40, 40))
    rect(img, 952, 538, 968, 541, (240, 240, 240))
    rect(img, 958, 532, 961, 548, (240, 240, 240))

def chat_block(img, f):
    if 1143 <= f <= 1420:
        mc_text(img, "10 Seconds - Until the Hunger Games begin!", 130, 845, 2, (250, 250, 80), (60, 60, 0))
        for i, s in enumerate(["Tentee_: me", "Giusseppecraft no", "huskss: golem in the pocket",
                               "Giusseppecraft no", "GSharkGamer: WOOO", "DrDukeTT: 30 kills just from me"]):
            mc_text(img, s, 8, 868 + i * 18, 2, (240, 240, 240), (50, 50, 50))
    if f >= 1292:
        for r in range(4):
            mc_text(img, "The 3rd Annual HG "[:8 - r], 8, 848 + r * 16, 2, (200, 50, 50), (40, 0, 0))
        for i, d in enumerate("321"):
            mc_text(img, d, 132, 846 + i * 16, 2, (250, 250, 80), (60, 60, 0))
        mc_text(img, "The 3rd Annual Hunger Games have", 152, 894, 2, (250, 250, 80), (60, 60, 0))
        mc_text(img, "officially begun!", 8, 910, 2, (250, 250, 80), (60, 60, 0))
        if f < 1500:
            mc_text(img, "PvP will be enabled in 60 seconds", 96, 926, 2, (200, 50, 50), (40, 0, 0))

# ---------------------------------------------------------------- frame builder
def build_frame(f):
    si = 0
    for i, (a, b) in enumerate(SCENES):
        if a <= f <= b: si = i; break
    plate = get_plate(si)
    px, py = pan_of(si, f)
    fit = FIT.get(str(si), {})
    x0 = int(M - px) + int(fit.get("dx", 0)); y0 = int(M - py) + int(fit.get("dy", 0))
    x0 = min(max(x0, 0), CW - W); y0 = min(max(y0, 0), CH - H)
    img = plate[y0:y0 + H, x0:x0 + W].copy()
    out = np.zeros((CH, CW, 3), np.float32)  # dyn layer in canvas coords
    dyn = None
    t = f / 30.0
    if si == 0:
        if f < 176:
            rig(img, 780 - (x0 - M), 812 - (y0 - M), 25, 'suit', 0.3)
            rig(img, 1452 - (x0 - M), 812 - (y0 - M), 25, 'check', 1.1)
        else:
            tr = track_of('white', f)
            if tr: rig(img, tr[0] - x0, tr[1] + 120, 12, 'white', t * 6)
            tr = track_of('purple', f)
            if tr: rig(img, tr[0] - x0, tr[1] + 120, 12, 'purp', t * 6 + 2)
            rig(img, 800 - (x0 - M), 780 - (y0 - M), 16, 'suit', 0.0, lying=True)
    elif si == 1:
        tr = track_of('red', f)
        if tr: rig(img, tr[0] - x0, tr[1] + 90, 11, 'red', t * 7)
    elif si == 2:
        rig(img, 1100 - (x0 - M), 760 - (y0 - M), 8, 'red', t * 5)
    elif si == 4:
        tr = track_of('white', f)
        if tr: rig(img, tr[0] - x0, tr[1] + 110, 11, 'white', t * 8)
        tr = track_of('red', f)
        if tr: rig(img, tr[0] - x0, tr[1] + 110, 11, 'red', t * 8 + 1)
        tr = track_of('purple', f)
        if tr: rig(img, tr[0] - x0, tr[1] + 110, 11, 'purp', t * 8 + 2)
        for i in range(6):
            h1 = hash2(i, f // 3, 201); h2 = hash2(i, f // 3, 202)
            if h1 > 0.3:
                star(img, 500 + 900 * h2 - (x0 - M), 400 + 400 * h1 - (y0 - M), 10, (235, 235, 230))
    elif si == 6:
        for (s, lx, ly) in MAP_LABELS:
            w, h = mc_text_size(s, 2)
            sx, sy = lx - (x0 - M), ly - (y0 - M)
            rect(img, sx - 8, sy - 6, sx + w + 8, sy + h + 6, (10, 10, 10))
            mc_text(img, s, sx, sy, 2, (250, 250, 250))
            rect(img, sx + w // 2, sy + h + 6, sx + w // 2 + 4, sy + h + 26, (250, 250, 250))
    elif si == 7:
        for i, kind in enumerate(['white', 'red', 'purp', 'check']):
            x = 300 + i * 420
            rig(img, x - (x0 - M), 640 - (y0 - M) + (i % 3) * 14, 5, kind, i)
    elif si == 9:
        tr = track_of('yellow', f)
        if tr: rig(img, tr[0] - x0, tr[1] + 130, 13, 'yell', t * 9)
        for i in range(10):
            h1 = hash2(i, f // 2, 211); h2 = hash2(i, f // 2, 212)
            if h1 > 0.35:
                star(img, 400 + 1100 * h2, 300 + 500 * h1, 12, (235, 240, 240))
    elif si == 10:
        x0p, y0p = 1356, 672
        rect(img, x0p, y0p, x0p + 288, y0p + 42, (150, 150, 150))
        rect(img, x0p, y0p, x0p + 288, y0p + 3, (40, 40, 40))
        rect(img, x0p, y0p + 39, x0p + 288, y0p + 42, (40, 40, 40))
        rect(img, x0p, y0p, x0p + 3, y0p + 42, (40, 40, 40))
        rect(img, x0p + 285, y0p, x0p + 288, y0p + 42, (40, 40, 40))
        val = "Easy" if f < 1288 else "Hardcore"
        vc = (110, 250, 110) if f < 1288 else (100, 140, 255)
        s1 = "Difficulty: "
        w1, _ = mc_text_size(s1, 2); w2, _ = mc_text_size(val, 2)
        sx = x0p + (288 - w1 - w2) // 2
        mc_text(img, s1, sx, y0p + 10, 2, (250, 250, 250), (60, 60, 60))
        mc_text(img, val, sx + w1, y0p + 10, 2, vc, (30, 30, 60))
    if si in (9, 10, 11, 12):
        hud(img, f); chat_block(img, f)
    if si == 11:
        if 1432 <= f < 1467: mc_text(img, "2", 940, 400, 6, (90, 220, 220), (20, 60, 60))
        elif 1467 <= f < 1502: mc_text(img, "1", 940, 400, 6, (90, 220, 220), (20, 60, 60))
        elif 1520 <= f < 1565: mc_text(img, "Go", 920, 400, 6, (120, 230, 230), (20, 60, 60))
        # red first-person arm
    if si in (11, 12):
        for yy in range(760, 1080):
            xa = 1600 + int((1080 - yy) * 0.55)
            rect(img, xa, yy, xa + 190, yy + 1, (188, 48, 46))
        for yy in range(760, 1080):
            xa = 1600 + int((1080 - yy) * 0.55)
            rect(img, xa, yy, xa + 14, yy + 1, (150, 32, 32))
    if fit.get("use_affine", False):
        g = np.array(fit["gain"], np.float32); b = np.array(fit["bias"], np.float32)
        img = img * g[None, None, :] + b[None, None, :]
    return np.clip(img, 0, 255).astype(np.uint8)
