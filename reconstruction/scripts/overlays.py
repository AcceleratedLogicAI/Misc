#!/usr/bin/env python3
"""2D overlay layer: CC captions, YouTube chrome, in-game HUD, GUI panels, cursor.
All drawing is programmatic (PIL). Layout scales with image height (H/720)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEJAVU = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
DEJAVU_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
DEJAVU_MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
DEJAVU_MONO_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

def font(path, size):
    size = max(8, int(size))
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def _begin(img):
    base = load(img)
    layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
    return base, layer, ImageDraw.Draw(layer, 'RGBA')

def _end(base, layer):
    base.alpha_composite(layer)
    return save(base)

def load(img):
    return Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).convert('RGBA')

def save(im):
    return np.asarray(im.convert('RGB')).astype(np.float32)/255.0

# ================= captions =================
CAPTIONS = [
    (0,   63,  "For years, people have joined Minecraft\nservers claiming to be the deadliest"),
    (63,  212, "players. But what would happen if 100 of\nthe real deadliest Minecraft players"),
    (212, 376, "were all invited to the same server with\nthe goal to be the last player standing?"),
    (376, 477, "Where to survive, they'll have to create\nsome of the best traps ever seen in"),
    (477, 607, "Minecraft, build secure bases with their\ntrustworthy teammates, and race to craft"),
    (607, 779, "legendary weapons to help prove\nthemselves as the best players in the"),
    (779, 856, "world. Well, today I dropped 100 players\ninto this map for the deadliest"),
    (856, 1004,"Minecraft Hunger Games of all time. This\nwas by far my hardest challenge yet and"),
    (1004,1136,"turned out to be one of the craziest\nstories I have ever been a part of. But"),
    (1136,1321,"will I be the last one standing in my\nthird annual Hunger Games? Well, with"),
    (1321,1445,"only one life, 3 years of preparation\nwas about to be put to the test."),
    (1445,1528,">> Wait, wait. I'm ruining it.\n>> Let's go."),
    (1528,1558,">> Let's go.\n>> Oh, this is what I've been waiting all"),
    (1558,1616,">> Oh, this is what I've been waiting all\nyear for. stuff. Let's get stuff."),
    (1616,1770,">> This is what we've all been waiting for.\n>> What is this?"),
    (1770,1785,">> Dead spawn.\n>> Where is the chest?"),
    (1785,1807,">> Where are the chest? Oh, they're in the\nthey're in the very middle."),
]

def draw_caption(img, frame_idx):
    text = None
    for a, b, s in CAPTIONS:
        if a <= frame_idx < b:
            text = s; break
    if text is None:
        return img
    im, layer, d = _begin(img)
    H = im.height; W = im.width; sc = H/720.0
    f = font(DEJAVU, 37*sc)
    lines = text.split('\n')
    line_h = 42*sc
    widths = [d.textlength(l, font=f) for l in lines]
    box_w = max(widths) + 34*sc
    box_h = line_h*len(lines) + 16*sc
    x0 = (W - box_w)//2
    y0 = H - box_h - 10*sc
    d.rectangle([x0, y0, x0+box_w, y0+box_h], fill=(0, 0, 0, 198))
    y = y0 + 8*sc
    for l in lines:
        d.text((W/2, y), l, font=f, fill=(255, 255, 255, 255), anchor='ma')
        y += line_h
    return _end(im, layer)

# ================= YouTube chrome =================
def draw_topright(img):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    ix = W - 72*sc; iy = 22*sc; r = 10*sc
    d.ellipse([ix-r, iy-r, ix+r, iy+r], outline=(255,255,255,232), width=max(2,int(2*sc)))
    d.line([(ix, iy-4*sc), (ix, iy+2*sc)], fill=(255,255,255,232), width=max(2,int(2*sc)))
    d.line([(ix, iy+2*sc), (ix+5*sc, iy+4*sc)], fill=(255,255,255,232), width=max(2,int(2*sc)))
    sx = W - 26*sc
    d.line([(sx-9*sc, iy+6*sc), (sx+5*sc, iy-6*sc)], fill=(255,255,255,232), width=max(2,int(2*sc)))
    d.line([(sx-10*sc, iy-7*sc), (sx+7*sc, iy-7*sc)], fill=(255,255,255,232), width=max(2,int(2*sc)))
    d.line([(sx+7*sc, iy-7*sc), (sx+7*sc, iy+7*sc)], fill=(255,255,255,232), width=max(2,int(2*sc)))
    return _end(im, layer)

def draw_chrome(img, t_sec):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    hband = int(105*sc)
    # bottom dark gradient band
    grad = Image.new('L', (1, hband), 0)
    for y in range(hband):
        grad.putpixel((0, y), int(200*(y/hband)**1.7))
    band = Image.new('RGBA', (W, hband), (8, 8, 8, 255))
    im.paste(band, (0, H-hband), grad.resize((W, hband)))
    d = ImageDraw.Draw(im, 'RGBA')
    # progress bar
    bar_y = H - hband - max(2, int(3*sc))
    d.rectangle([0, bar_y, W, bar_y + max(3, int(3*sc))], fill=(255, 255, 255, 68))
    total = 2*3600 + 36*60 + 10
    cur = 2 + t_sec
    fw = int(W * (cur/total))
    d.rectangle([0, bar_y, fw, bar_y + max(3, int(3*sc))], fill=(255, 0, 0, 255))
    rr = 6*sc
    d.ellipse([fw-rr, bar_y-rr*0.8, fw+rr, bar_y+rr*0.8+max(3,int(3*sc))], fill=(255, 0, 0, 255))
    # controls row
    fy = H - 56*sc
    f_small = font(DEJAVU, 22*sc)
    # pause icon
    d.rounded_rectangle([26*sc, fy-14*sc, 34*sc, fy+14*sc], max(1,int(2*sc)), fill=(255,255,255,235))
    d.rounded_rectangle([44*sc, fy-14*sc, 52*sc, fy+14*sc], max(1,int(2*sc)), fill=(255,255,255,235))
    # volume + x
    d.polygon([(74*sc, fy-6*sc), (88*sc, fy-6*sc), (102*sc, fy-15*sc), (102*sc, fy+15*sc),
               (88*sc, fy+6*sc), (74*sc, fy+6*sc)], fill=(255,255,255,235))
    d.line([(110*sc, fy-10*sc), (126*sc, fy+10*sc)], fill=(255,255,255,235), width=max(2,int(3*sc)))
    d.line([(110*sc, fy+10*sc), (126*sc, fy-10*sc)], fill=(255,255,255,235), width=max(2,int(3*sc)))
    # timestamp
    ts_text = f"{int(cur//60)}:{int(cur%60):02d} / 2:36:10"
    d.text((138*sc, fy), ts_text, font=f_small, fill=(255,255,255,240), anchor='lm')
    # CC badge
    ccx = W - 148*sc
    d.rounded_rectangle([ccx, fy-11*sc, ccx+38*sc, fy+11*sc], 4*sc, outline=(255,255,255,235), width=max(2,int(2*sc)))
    d.text((ccx+19*sc, fy+sc), 'CC', font=font(DEJAVU_BOLD, 15*sc), fill=(255,255,255,235), anchor='mm')
    # gear
    gx = W - 82*sc
    d.ellipse([gx-10*sc, fy-10*sc, gx+10*sc, fy+10*sc], outline=(255,255,255,235), width=max(2,int(3*sc)))
    for ang in range(0, 360, 45):
        a = np.radians(ang)
        d.line([(gx+np.cos(a)*12*sc, fy+np.sin(a)*12*sc), (gx+np.cos(a)*16*sc, fy+np.sin(a)*16*sc)],
               fill=(255,255,255,235), width=max(2,int(3*sc)))
    d.ellipse([gx-3.5*sc, fy-3.5*sc, gx+3.5*sc, fy+3.5*sc], fill=(255,255,255,235))
    # fullscreen corners
    fx_ = W - 34*sc
    for dx, dy in [(-1,-1), (1,-1), (-1,1), (1,1)]:
        d.line([(fx_+dx*16*sc, fy+dy*16*sc), (fx_+dx*6*sc, fy+dy*16*sc)], fill=(255,255,255,235), width=max(2,int(2*sc)))
        d.line([(fx_+dx*16*sc, fy+dy*16*sc), (fx_+dx*16*sc, fy+dy*6*sc)], fill=(255,255,255,235), width=max(2,int(2*sc)))
    # top-left title
    d.text((14*sc, 20*sc), "100 Players Simulate Minecraft's Deadliest Hunger Games!",
           font=font(DEJAVU, 20*sc), fill=(255,255,255,238), anchor='lm',
           stroke_width=max(1,int(sc)), stroke_fill=(0,0,0,150))
    return _end(im, layer)

# ================= in-game HUD =================
def draw_crosshair(img):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    cx, cy = W//2, H//2
    a = 235
    d.line([(cx-6*sc, cy), (cx-2*sc, cy)], fill=(255,255,255,a), width=max(1,int(2*sc)))
    d.line([(cx+2*sc, cy), (cx+6*sc, cy)], fill=(255,255,255,a), width=max(1,int(2*sc)))
    d.line([(cx, cy-6*sc), (cx, cy-2*sc)], fill=(255,255,255,a), width=max(1,int(2*sc)))
    d.line([(cx, cy+2*sc), (cx, cy+6*sc)], fill=(255,255,255,a), width=max(1,int(2*sc)))
    return _end(im, layer)

def _heart(d, x, y, s, full=True):
    # pixel heart via polygon, s = pixel unit
    pts = [(0,2),(1,0),(3,0),(4,1),(5,0),(7,0),(8,2),(8,4),(4,8),(0,4)]
    p = [(x+px*s, y+py*s) for px, py in pts]
    if full:
        d.polygon(p, fill=(214, 36, 36, 255), outline=(60, 8, 8, 255))
        d.rectangle([x+2*s, y+2*s, x+3*s, y+3*s], fill=(255, 150, 150, 255))
    else:
        d.polygon(p, fill=(32, 22, 22, 200), outline=(120, 120, 120, 220))

def _drumstick(d, x, y, s, full=True):
    if full:
        d.ellipse([x, y, x+4*s, y+5*s], fill=(176, 116, 54, 255), outline=(70, 40, 12, 255))
        d.line([(x+4.2*s, y+4.6*s), (x+6.4*s, y+6.4*s)], fill=(232, 232, 226, 255), width=max(1,int(1.4*s)))
    else:
        d.ellipse([x, y, x+4*s, y+5*s], fill=(34, 28, 20, 200), outline=(120, 120, 120, 220))
        d.line([(x+4.2*s, y+4.6*s), (x+6.4*s, y+6.4*s)], fill=(110, 110, 105, 220), width=max(1,int(1.4*s)))

def draw_hearts_hunger(img, hearts=10, hunger=10):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    s = 1.5*sc
    spacing = 19*sc
    gap = 30*sc
    y = H - 136*sc
    cx = W/2
    total = 10*spacing
    x_h = cx - gap - total
    x_f = cx + gap
    for i in range(10):
        _heart(d, x_h + i*spacing, y, s, full=(i < hearts))
    for i in range(10):
        _drumstick(d, x_f + i*spacing, y, s, full=(i < hunger))
    return _end(im, layer)

def draw_hotbar(img, selected=8, items=None):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    slot = 44*sc; gap = 4*sc; n = 9
    total = n*slot + (n-1)*gap
    x0 = (W - total)/2
    y0 = H - 64*sc
    for i in range(n):
        x = x0 + i*(slot+gap)
        d.rectangle([x, y0, x+slot, y0+slot], fill=(12, 12, 12, 165),
                    outline=(88, 88, 88, 255), width=max(1,int(2*sc)))
        d.rectangle([x+2*sc, y0+2*sc, x+slot-2*sc, y0+slot-2*sc],
                    outline=(0, 0, 0, 200), width=max(1,int(1.6*sc)))
        if items and i in items:
            _item_icon(d, x, y0, slot, items[i], sc)
    sx = x0 + selected*(slot+gap)
    d.rectangle([sx-1.6*sc, y0-1.6*sc, sx+slot+1.6*sc, y0+slot+1.6*sc],
                outline=(255, 255, 255, 235), width=max(2,int(2.6*sc)))
    return _end(im, layer)

def _item_icon(d, x, y, slot, kind, sc):
    cx, cy = x+slot/2, y+slot/2
    u = slot/16.0
    if kind == 'sword':
        d.line([(cx-4*u, cy+4*u), (cx+4*u, cy-4*u)], fill=(200, 220, 235, 255), width=max(2,int(2.6*u)))
        d.line([(cx+3*u, cy-5*u), (cx+5*u, cy-3*u)], fill=(240, 245, 250, 255), width=max(1,int(1.5*u)))
        d.line([(cx-5*u, cy+3*u), (cx-3*u, cy+5*u)], fill=(90, 60, 30, 255), width=max(2,int(2*u)))
    elif kind == 'apple':
        d.ellipse([cx-4.2*u, cy-3.4*u, cx+4.2*u, cy+4.6*u], fill=(122, 74, 30, 255), outline=(60, 34, 8, 255))
        d.line([(cx, cy-4.4*u), (cx, cy-6*u)], fill=(70, 45, 20, 255), width=max(1,int(1.4*u)))
        for dx, dy in [(-2,-1),(1.5,-2),(0.5,1.5),(-2.5,2),(2.5,1)]:
            d.ellipse([cx+dx*u-0.9*u, cy+dy*u-0.9*u, cx+dx*u+0.9*u, cy+dy*u+0.9*u], fill=(216, 168, 60, 255))

def draw_mic(img):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    x, y = 30*sc, H - 116*sc
    d.rounded_rectangle([x, y, x+9*sc, y+14*sc], 4*sc, fill=(240, 240, 240, 235))
    d.arc([x-4*sc, y+2*sc, x+13*sc, y+18*sc], start=0, end=180, fill=(240,240,240,235), width=max(2,int(2*sc)))
    d.line([(x+4.5*sc, y+18*sc), (x+4.5*sc, y+23*sc)], fill=(240,240,240,235), width=max(2,int(2*sc)))
    d.line([(x-2*sc, y+23*sc), (x+11*sc, y+23*sc)], fill=(240,240,240,235), width=max(2,int(2*sc)))
    d.line([(x-4*sc, y+22*sc), (x+13*sc, y-2*sc)], fill=(226, 40, 40, 235), width=max(2,int(2.4*sc)))
    return _end(im, layer)

# ================= chat =================
def _chat_lines(f):
    lines = [
        ("Euso_ me and sharpness winning", 'white'),
        ("connexion: MUDE", 'white'),
        ("Euso_ me and sharpness winning", 'white'),
        ("Euso_ me and sharpness winning", 'white'),
    ]
    if f >= 1308:
        lines.append(("[Chronicles] 10 Seconds - Until the Hunger Games begin!", 'chrono'))
    lines += [
        ("tentee_: \"ne\"", 'white'),
        ("Giuseppecraft no", 'white'),
        ("huskks: golem in the pocket", 'white'),
        ("OSharxGamer: MUDE", 'white'),
        ("DrDukeIT: 30 kills just from me", 'white'),
    ]
    if f >= 1405: lines.append(("[Chronicles] 3", 'chrono'))
    if f >= 1426: lines.append(("[Chronicles] 2", 'chrono'))
    if f >= 1456: lines.append(("[Chronicles] 1", 'chrono'))
    if f >= 1486:
        lines.append(("The 3rd Annual Hunger Games have officially begun!", 'yellow'))
        lines.append(("PvP will be enabled in 60 sec", 'red'))
    return lines[-11:]

def draw_chat(img, frame_idx):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    f = font(DEJAVU_MONO_BOLD, int(12.5*sc))
    lines = _chat_lines(frame_idx)
    line_h = int(14.5*sc)
    maxw = max(d.textlength(t, font=f) for t, _ in lines)
    box_w = maxw + 14*sc
    box_h = line_h*len(lines) + 10*sc
    x0, y0 = 4*sc, H - box_h - 96*sc
    d.rectangle([x0, y0, x0+box_w, y0+box_h], fill=(6, 10, 6, 168))
    def col(tag):
        return {'white': (237,237,237,255), 'chrono': (216,64,64,255),
                'yellow': (240,220,96,255), 'red': (216,64,64,255)}[tag]
    y = y0 + 5*sc
    for t, tag in lines:
        # color the [Chronicles] prefix red, rest white for chrono lines
        if tag == 'chrono' and t.startswith('[Chronicles]'):
            px = x0 + 7*sc
            d.text((px, y), '[Chronicles]', font=f, fill=(216,64,64,255))
            px += d.textlength('[Chronicles]', font=f)
            d.text((px, y), t[len('[Chronicles]'):], font=f, fill=(237,237,237,255))
        else:
            d.text((x0 + 7*sc, y), t, font=f, fill=col(tag))
        y += line_h
    return _end(im, layer)

# ================= world-anchored holograms (3 / 2 / 1 / Go) =================
def draw_hologram(img, frame_idx, t):
    if frame_idx < 1405 or frame_idx > 1630:
        return img
    if 1405 <= frame_idx < 1426:   txt = '3'
    elif 1426 <= frame_idx < 1456: txt = '2'
    elif 1456 <= frame_idx < 1486: txt = '1'
    else:                          txt = 'Go'
    im = load(img)
    W, H = im.size; sc = H/720.0
    # blocky text: render small then upscale nearest
    big = 40 if txt == 'Go' else 47
    tmp = Image.new('RGBA', (big*2, big+8), (0,0,0,0))
    dt = ImageDraw.Draw(tmp)
    f = font(DEJAVU_MONO_BOLD, big)
    dt.text((big, 2), txt, font=f, fill=(232, 232, 60, 255), anchor='ma',
            stroke_width=2, stroke_fill=(40, 40, 8, 255))
    scale = max(2, int(3.05*sc)) if txt != 'Go' else max(2, int(3.35*sc))
    tmp = tmp.resize((tmp.width*scale, tmp.height*scale), Image.NEAREST)
    bob = int(np.sin(t*1.9)*5*sc)
    pulse = 1.0 + 0.045*np.sin(t*3.1)
    nw, nh = int(tmp.width*pulse), int(tmp.height*pulse)
    tmp = tmp.resize((nw, nh), Image.NEAREST)
    x = (W - nw)//2
    y = int(H*0.335) + bob
    im.alpha_composite(tmp, (x, y))
    return save(im)

def draw_nametag(img, text, x_frac, y_frac, color=(255,255,255), size=15):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    f = font(DEJAVU_MONO_BOLD, int(size*sc))
    x, y = int(W*x_frac), int(H*y_frac)
    d.text((x+1.6*sc, y+1.6*sc), text, font=f, fill=(20,20,20,220), anchor='ma')
    d.text((x, y), text, font=f, fill=color+(255,), anchor='ma')
    return _end(im, layer)

# ================= third-person shoulder =================
def draw_shoulder(img, t):
    im = load(img).convert('RGBA')
    W, H = im.size; sc = H/720.0
    bob = np.sin(t*10.5)*6*sc
    layer = Image.new('RGBA', (int(420*sc), int(360*sc)), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    s = sc
    # sleeve: rotated rectangle approximated by polygon (forearm from bottom-right corner)
    d.polygon([(250*s, 60*s), (330*s, 120*s), (420*s, 360*s), (240*s, 360*s), (150*s, 170*s)],
              fill=(46, 46, 190, 255))
    # checker shading
    d.polygon([(250*s, 60*s), (268*s, 72*s), (172*s, 178*s), (158*s, 168*s)], fill=(70, 70, 215, 255))
    for gy in range(int(120*s), int(360*s), int(24*s)):
        for gx in range(int(230*s), int(430*s), int(24*s)):
            if (gx//int(24*s) + gy//int(24*s)) % 2 == 0:
                d.rectangle([gx, gy, gx+int(11*s), gy+int(11*s)], fill=(38, 38, 158, 255))
    layer = layer.rotate(16, resample=Image.BICUBIC, center=(330*s, 200*s))
    im.alpha_composite(layer, (int(W - 300*sc), int(H - 240*sc + bob)))
    return save(im)

# ================= first-person items =================
def draw_fpsword(img, t):
    """Diamond sword held bottom-right, diagonal, slight swing."""
    im = load(img).convert('RGBA')
    W, H = im.size; sc = H/720.0
    dtb = t - 39.7
    swing = 26*np.exp(-(dtb**2)/0.006) * np.sign(dtb + 0.001)
    idle = np.sin(t*1.7)*3.0
    layer = Image.new('RGBA', (int(620*sc), int(760*sc)), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    s = 1.02*sc
    cx = 240*s
    # blade: tip at top, body down to guard
    d.polygon([(cx, 18*s), (cx-30*s, 150*s), (cx-30*s, 330*s), (cx+30*s, 330*s), (cx+30*s, 150*s)],
              fill=(63, 205, 205, 255))                         # body
    d.polygon([(cx, 18*s), (cx-30*s, 150*s), (cx-13*s, 150*s), (cx-13*s, 330*s), (cx, 330*s)],
              fill=(140, 242, 242, 255))                        # light left edge
    d.polygon([(cx, 18*s), (cx+30*s, 150*s), (cx+13*s, 150*s), (cx+13*s, 330*s), (cx, 330*s)],
              fill=(38, 148, 148, 255))                         # dark right edge
    d.line([(cx, 60*s), (cx, 300*s)], fill=(210, 255, 255, 255), width=max(2,int(6*s)))  # ridge
    # guard
    d.rounded_rectangle([cx-74*s, 330*s, cx+74*s, 368*s], 6*s, fill=(31, 96, 96, 255))
    d.rounded_rectangle([cx-74*s, 330*s, cx+74*s, 344*s], 6*s, fill=(52, 128, 128, 255))
    # handle
    d.rounded_rectangle([cx-17*s, 368*s, cx+17*s, 500*s], 5*s, fill=(74, 47, 26, 255))
    d.line([(cx-17*s, 390*s), (cx+17*s, 390*s)], fill=(46, 29, 16, 255), width=max(1,int(3*s)))
    d.line([(cx-17*s, 425*s), (cx+17*s, 425*s)], fill=(46, 29, 16, 255), width=max(1,int(3*s)))
    d.line([(cx-17*s, 460*s), (cx+17*s, 460*s)], fill=(46, 29, 16, 255), width=max(1,int(3*s)))
    # pommel
    d.ellipse([cx-20*s, 492*s, cx+20*s, 540*s], fill=(31, 96, 96, 255))
    ang = 40 + swing + idle
    layer = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(layer, (int(W - layer.width + 310*sc), int(H - layer.height + 360*sc)))
    return save(im)

def draw_fpapple(img, t):
    im = load(img).convert('RGBA')
    W, H = im.size; sc = H/720.0
    bob = np.sin(t*2.1)*4*sc
    layer = Image.new('RGBA', (int(300*sc), int(300*sc)), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    s = sc
    cx, cy, r = 150*s, 175*s, 88*s
    # apple body
    d.ellipse([cx-r, cy-r*0.82, cx+r, cy+r*0.95], fill=(112, 66, 22, 255), outline=(56, 32, 8, 255), width=max(2,int(4*s)))
    d.ellipse([cx-r*0.62, cy-r*0.45, cx-r*0.05, cy+r*0.25], fill=(140, 88, 30, 255))
    # golden speckles
    rng = np.random.default_rng(7)
    for _ in range(26):
        a = rng.uniform(0, 2*np.pi); rr = rng.uniform(0.15, 0.72)*r
        px, py = cx + np.cos(a)*rr, cy + np.sin(a)*rr*0.85
        rad = rng.uniform(3.5, 8.5)*s
        d.ellipse([px-rad, py-rad, px+rad, py+rad], fill=(219, 172, 62, 255))
    # stem + leaf
    d.line([(cx, cy-r*0.8), (cx+8*s, cy-r*1.18)], fill=(66, 42, 16, 255), width=max(2,int(6*s)))
    d.polygon([(cx+8*s, cy-r*1.08), (cx+34*s, cy-r*1.22), (cx+16*s, cy-r*0.92)], fill=(84, 130, 44, 255))
    im.alpha_composite(layer, (int(W*0.335), int(H - 355*sc + bob)))
    return save(im)

def draw_golden_apple_label(img):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    f = font(DEJAVU_MONO_BOLD, int(13*sc))
    d.text((W/2, H - 128*sc), 'Golden Apple', font=f, fill=(255, 255, 85, 255),
           anchor='ma', stroke_width=max(1,int(sc)), stroke_fill=(40,40,8,255))
    return _end(im, layer)

# ================= difficulty splash =================
def draw_difficulty(img, frame_idx):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    # observed sequence: HC(1251-1276) -> Easy(1277-1299) -> HC(1300-1329) -> Easy(1330-1348)
    hardcore = (frame_idx < 1277) or (1300 <= frame_idx < 1330)
    shx = 0
    if frame_idx in (1276, 1299, 1329): shx = 4*sc
    elif frame_idx in (1277, 1300, 1330): shx = -4*sc
    pw, ph = int(W*0.485), int(H*0.165)
    x0, y0 = (W - pw)//2 + shx, int(H*0.415)
    # outer black border
    d.rectangle([x0, y0, x0+pw, y0+ph], fill=(12, 12, 12, 255))
    # inner beveled gray
    ix0, iy0, ix1, iy1 = x0+4*sc, y0+4*sc, x0+pw-4*sc, y0+ph-4*sc
    d.rectangle([ix0, iy0, ix1, iy1], fill=(158, 158, 158, 255))
    d.line([(ix0, iy0), (ix1, iy0)], fill=(205, 205, 205, 255), width=max(2,int(2.5*sc)))
    d.line([(ix0, iy0), (ix0, iy1)], fill=(205, 205, 205, 255), width=max(2,int(2.5*sc)))
    d.line([(ix0, iy1), (ix1, iy1)], fill=(88, 88, 88, 255), width=max(2,int(2.5*sc)))
    d.line([(ix1, iy0), (ix1, iy1)], fill=(88, 88, 88, 255), width=max(2,int(2.5*sc)))
    # inner subtle gradient
    for i in range(int(ph*0.35)):
        a = int(26*(1 - i/(ph*0.35)))
        c = int(158 + (255-158)*(a/255.0))
        d.line([(ix0+2, iy0+i), (ix1-2, iy0+i)], fill=(c, c, c, 255))
    label = 'Difficulty: '
    val = 'Hardcore' if hardcore else 'Easy'
    vcol = (224, 42, 42, 255) if hardcore else (46, 208, 46, 255)
    f = font(DEJAVU_MONO_BOLD, int(30*sc))
    w1 = d.textlength(label, font=f); w2 = d.textlength(val, font=f)
    sx = W/2 + shx - (w1+w2)/2
    y = (iy0+iy1)/2
    d.text((sx+1.8*sc, y+1.8*sc), label+val, font=f, fill=(0,0,0,160), anchor='lm')
    d.text((sx, y), label, font=f, fill=(245, 245, 245, 255), anchor='lm')
    d.text((sx+w1, y), val, font=f, fill=vcol, anchor='lm')
    return _end(im, layer)

# ================= chest GUI =================
def _chest_items():
    # (row, col, kind) row 0-2 = chest grid, inventory rows 3-5 + hotbar row 6
    return [(0, 0, 'cobweb'), (1, 0, 'cobweb'), (2, 3, 'berries'), (1, 6, 'leggings'), (0, 7, 'stone_sword')]

def _draw_item(d, cx, cy, u, kind):
    if kind == 'cobweb':
        d.line([(cx-6*u, cy-6*u), (cx+6*u, cy+6*u)], fill=(232,232,232,255), width=max(1,int(1.6*u)))
        d.line([(cx-6*u, cy+6*u), (cx+6*u, cy-6*u)], fill=(232,232,232,255), width=max(1,int(1.6*u)))
        d.arc([cx-7*u, cy-7*u, cx+7*u, cy+7*u], 0, 360, fill=(210,210,210,255), width=max(1,int(1.4*u)))
        d.ellipse([cx-2.2*u, cy-2.2*u, cx+2.2*u, cy+2.2*u], outline=(240,240,240,255), width=max(1,int(1.2*u)))
    elif kind == 'berries':
        for dx, dy in [(-2.4,-1),(2.4,-1.4),(0,2.2),(-1.2,0.6),(3.4,1.8)]:
            d.ellipse([cx+(dx-1.6)*u, cy+(dy-1.6)*u, cx+(dx+1.6)*u, cy+(dy+1.6)*u],
                      fill=(216, 30, 40, 255), outline=(90, 8, 10, 255))
        d.line([(cx, cy-4*u), (cx+1.5*u, cy-6*u)], fill=(64, 120, 40, 255), width=max(1,int(1.3*u)))
    elif kind == 'leggings':
        d.polygon([(cx-5*u, cy-5*u), (cx+5*u, cy-5*u), (cx+5*u, cy-1.5*u), (cx+2.6*u, cy-1.5*u),
                   (cx+2.6*u, cy+5.5*u), (cx+0.6*u, cy+5.5*u), (cx+0.6*u, cy-0.5*u), (cx-0.6*u, cy-0.5*u),
                   (cx-0.6*u, cy+5.5*u), (cx-2.6*u, cy+5.5*u), (cx-2.6*u, cy-1.5*u), (cx-5*u, cy-1.5*u)],
                  fill=(196, 196, 200, 255), outline=(96, 96, 100, 255))
    elif kind == 'stone_sword':
        d.line([(cx-4.6*u, cy+4.6*u), (cx+3.2*u, cy-3.2*u)], fill=(150, 150, 152, 255), width=max(2,int(3.0*u)))
        d.line([(cx+2.2*u, cy-4.6*u), (cx+4.6*u, cy-2.2*u)], fill=(208, 208, 210, 255), width=max(1,int(1.6*u)))
        d.line([(cx-5.4*u, cy+3.2*u), (cx-3.2*u, cy+5.4*u)], fill=(92, 64, 30, 255), width=max(2,int(2.2*u)))

def draw_chestgui(img, frame_idx):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    cell0 = int(33*(H/720.0)); gap0 = int(3*(H/720.0))
    content_h = int(34*(H/720.0)) + 3*(cell0+gap0) + int(17*(H/720.0)) + 3*(cell0+gap0) + int(4*(H/720.0)) + cell0 + int(12*(H/720.0))
    pw, ph = int(W*0.435), content_h
    x0, y0 = (W - pw)//2, int((H - ph)*0.42)
    # shadow + panel
    d.rectangle([x0+4*sc, y0+5*sc, x0+pw+4*sc, y0+ph+5*sc], fill=(0, 0, 0, 120))
    d.rectangle([x0, y0, x0+pw, y0+ph], fill=(198, 198, 198, 255))
    # bevel: light top/left, dark bottom/right
    d.rectangle([x0, y0, x0+pw, y0+2.6*sc], fill=(255, 255, 255, 255))
    d.rectangle([x0, y0, x0+2.6*sc, y0+ph], fill=(255, 255, 255, 255))
    d.rectangle([x0, y0+ph-2.6*sc, x0+pw, y0+ph], fill=(84, 84, 84, 255))
    d.rectangle([x0+pw-2.6*sc, y0, x0+pw, y0+ph], fill=(84, 84, 84, 255))
    d.rectangle([x0+2.6*sc, y0+2.6*sc, x0+pw-2.6*sc, y0+ph-2.6*sc], outline=(60, 60, 60, 255), width=max(1,int(1.6*sc)))
    f_title = font(DEJAVU_MONO_BOLD, int(14.5*sc))
    d.text((x0+12*sc, y0+12*sc), 'Chest', font=f_title, fill=(60, 60, 60, 255))
    # grids
    cell = int(33*sc); gap = int(3*sc)
    gx = x0 + (pw - (9*cell + 8*gap))//2
    gy = y0 + int(34*sc)
    def cell_at(r, c, yy):
        x = gx + c*(cell+gap); y = yy
        d.rectangle([x, y, x+cell, y+cell], fill=(139, 139, 139, 255), outline=(55, 55, 55, 255), width=max(1,int(sc)))
        d.rectangle([x, y, x+cell, y+2*sc], fill=(96, 96, 96, 255))
        d.rectangle([x, y, x+2*sc, y+cell], fill=(96, 96, 96, 255))
        d.rectangle([x, y+cell-2*sc, x+cell, y+cell], fill=(200, 200, 200, 255))
        d.rectangle([x+cell-2*sc, y, x+cell, y+cell], fill=(200, 200, 200, 255))
        return x, y
    chest_y = gy
    for r in range(3):
        for c in range(9):
            cell_at(r, c, chest_y + r*(cell+gap))
    inv_y = gy + 3*(cell+gap) + int(17*sc)
    d.text((x0+12*sc, inv_y - int(15*sc)), 'Inventory', font=f_title, fill=(60, 60, 60, 255))
    for r in range(3):
        for c in range(9):
            cell_at(r, c, inv_y + r*(cell+gap))
    hot_y = inv_y + 3*(cell+gap) + int(4*sc)
    for c in range(9):
        x, y = cell_at(6, c, hot_y)
        if c == 8:
            d.rectangle([x-1.4*sc, y-1.4*sc, x+cell+1.4*sc, y+cell+1.4*sc],
                        outline=(255,255,255,255), width=max(2,int(2.2*sc)))
    # items
    u = cell/16.0
    for r, c, kind in _chest_items():
        if r <= 2:
            x, y = gx + c*(cell+gap), chest_y + r*(cell+gap)
        elif r <= 5:
            x, y = gx + c*(cell+gap), inv_y + (r-3)*(cell+gap)
        else:
            x, y = gx + c*(cell+gap), hot_y
        _draw_item(d, x+cell/2, y+cell/2, u, kind)
    return _end(im, layer)

def draw_tooltip(img):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    lines = [("Stone Sword", (255, 255, 255)),
             ("When in Main Hand:", (168, 168, 168)),
             ("5 Attack Damage", (85, 255, 85)),
             ("1.6 Attack Speed", (85, 255, 85))]
    f = font(DEJAVU_MONO_BOLD, int(12.5*sc))
    line_h = int(15.5*sc)
    wmax = max(d.textlength(t, font=f) for t, _ in lines)
    bw, bh = int(wmax + 16*sc), line_h*len(lines) + 12*sc
    x0, y0 = int(W*0.545), int(H*0.27)
    d.rectangle([x0, y0, x0+bw, y0+bh], fill=(16, 0, 16, 242))
    d.rectangle([x0, y0, x0+bw, y0+2*sc], fill=(80, 0, 160, 255))
    d.rectangle([x0, y0+bh-2*sc, x0+bw, y0+bh], fill=(80, 0, 160, 255))
    d.rectangle([x0, y0, x0+2*sc, y0+bh], fill=(80, 0, 160, 255))
    d.rectangle([x0+bw-2*sc, y0, x0+bw, y0+bh], fill=(80, 0, 160, 255))
    y = y0 + 6*sc
    for t, c in lines:
        d.text((x0+8*sc, y), t, font=f, fill=c+(255,))
        y += line_h
    return _end(im, layer)

def draw_cursor(img, x_frac, y_frac, scale=1.0):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0*scale
    x, y = W*x_frac, H*y_frac
    pts = [(0, 0), (0, 21*sc), (5.4*sc, 16*sc), (8.4*sc, 24*sc), (12.4*sc, 22*sc),
           (9.4*sc, 14.4*sc), (16*sc, 14.4*sc)]
    p = [(x+px, y+py) for px, py in pts]
    d.polygon(p, fill=(255, 255, 255, 255), outline=(18, 18, 18, 255))
    return _end(im, layer)

def draw_cobwebs(img, strength=0.8):
    im, layer, d = _begin(img)
    W, H = im.size; sc = H/720.0
    a = int(150*strength)
    def web(cx, cy, rmax, flip_x=1, flip_y=1):
        for r in (0.35, 0.62, 0.9):
            d.arc([cx-rmax*r, cy-rmax*r, cx+rmax*r, cy+rmax*r],
                  start=(0 if flip_x*flip_y > 0 else 90),
                  end=(90 if flip_x*flip_y > 0 else 180),
                  fill=(235, 235, 235, a), width=max(1,int(1.6*sc)))
        for ang in range(0, 91, 22):
            ar = np.radians(ang)
            d.line([(cx, cy), (cx + flip_x*np.cos(ar)*rmax, cy + flip_y*np.sin(ar)*rmax)],
                   fill=(235, 235, 235, a), width=max(1,int(1.3*sc)))
    web(0, 0, 120*sc, 1, 1)
    web(W, 40*sc, 90*sc, -1, 1)
    return _end(im, layer)
