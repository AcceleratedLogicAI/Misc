#!/usr/bin/env python3
"""S6: map on the wall — frames 779-1003 (25.97-33.43s). Pure numpy painting."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys

W, H = 1920, 1080

def value_noise(h, w, cells, seed, octaves=4):
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp = 1.0; tot = 0.0
    ch, cw = cells
    for o in range(octaves):
        gh, gw = max(2, ch*(2**o)), max(2, cw*(2**o))
        grid = rng.random((gh+1, gw+1), dtype=np.float32)
        ys = np.linspace(0, gh, h, endpoint=False)
        xs = np.linspace(0, gw, w, endpoint=False)
        yi = ys.astype(np.int32); xi = xs.astype(np.int32)
        yf = (ys - yi)[:, None]; xf = (xs - xi)[None, :]
        yi = np.clip(yi, 0, gh-1); xi = np.clip(xi, 0, gw-1)
        g00 = grid[yi][:, xi]; g10 = grid[yi+1][:, xi]; g01 = grid[yi][:, xi+1]; g11 = grid[yi+1][:, xi+1]
        sy = yf*yf*(3-2*yf); sx = xf*xf*(3-2*xf)
        acc += amp*((g00*(1-sx) + g01*sx)*(1-sy) + (g10*(1-sx) + g11*sx)*sy)
        tot += amp; amp *= 0.55
    return acc / tot

def make_map_art(size=1024):
    """Minecraft Hunger Games borderland-style map: forest + clearing + snow + river."""
    n = size
    noise = value_noise(n, n, (6, 6), 42, octaves=5)
    detail = value_noise(n, n, (24, 24), 43, octaves=3)
    base = np.zeros((n, n, 3), np.float32)
    dark = np.array([38, 74, 34], np.float32)
    mid  = np.array([58, 102, 44], np.float32)
    lite = np.array([86, 132, 58], np.float32)
    m = np.clip(noise*1.35 - 0.18, 0, 1)[:,:,None]
    base = dark*(1-m) + mid*(m) 
    m2 = np.clip((detail-0.5)*1.6, -1, 1)[:,:,None]
    base = base + m2*18
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    # central clearing ring (Cornucopia): big mow circle + inner ruins
    cx, cy, R = n*0.50, n*0.52, n*0.115
    r = np.sqrt((xx-cx)**2 + (yy-cy)**2)
    ring = np.clip(1 - np.abs(r - R*1.35)/(R*0.32), 0, 1)**1.5
    ring_col = np.array([104, 158, 74], np.float32)
    base = base*(1-ring[:,:,None]*0.85) + ring_col*ring[:,:,None]*0.85
    inner = r < R*0.55
    ruin_noise = (value_noise(n, n, (30, 30), 44, octaves=3) > 0.56)
    ruin_col = np.array([120, 118, 112], np.float32)
    for_col = np.array([72, 66, 60], np.float32)
    ruin_col3 = ruin_col[None,None,:]; for_col3 = for_col[None,None,:]
    rc = np.where(ruin_noise[:,:,None], ruin_col3, for_col3)
    base = np.where(inner[:,:,None], base*0.35 + rc*0.65, base)
    # snow patches (corners/edges)
    snow = np.zeros((n, n), np.float32)
    for (sx_, sy_, sr) in [(0.28, 0.13, 0.11), (0.75, 0.075, 0.075), (0.955, 0.155, 0.06),
                           (0.115, 0.47, 0.085), (0.30, 0.90, 0.10), (0.925, 0.635, 0.16), (0.075, 0.86, 0.075)]:
        d = np.sqrt((xx-sx_*n)**2 + (yy-sy_*n)**2)/(sr*n)
        blob = np.clip(1-d**1.6, 0, 1)
        wob = value_noise(n, n, (18, 18), int(sx_*100)+7, octaves=3)
        snow = np.maximum(snow, blob*(0.65+0.5*wob))
    snow = np.clip(snow, 0, 1)[:,:,None]
    snow_col = np.array([236, 241, 244], np.float32)
    base = base*(1-snow) + snow_col*snow
    # frozen ponds inside snow (light blue streaks)
    pond = (value_noise(n, n, (9, 9), 91, octaves=2) > 0.68) & (snow[:,:,0] > 0.25)
    base[pond] = np.array([140, 190, 215], np.float32)
    # river on right side
    river = np.abs(xx - (0.86*n + 30*np.sin(yy/90.0))) < 16
    river2 = np.abs(xx - (0.845*n + 25*np.sin(yy/70.0+2))) < 7
    base[river | river2] = np.array([120, 175, 205], np.float32)
    # scattered dark tree specks
    speck = value_noise(n, n, (60, 60), 55, octaves=2) > 0.78
    base[speck] *= 0.78
    mid_var = value_noise(n, n, (14, 14), 66, octaves=3)
    base *= (0.82 + 0.36*mid_var[:,:,None])
    # rocky structure left-center (gray)
    d = np.sqrt((xx-0.315*n)**2 + (yy-0.575*n)**2)/(0.055*n)
    struct = np.clip(1-d, 0, 1)
    gray = np.where(value_noise(n, n, (26,26), 77, octaves=2)[:,:,None] > 0.5, 132, 84).astype(np.float32)
    base = base*(1-struct[:,:,None]*0.9) + (gray*0.28 + np.array([70,66,60],np.float32))*struct[:,:,None]*0.9
    return np.clip(base, 0, 255).astype(np.uint8)

def plank_wall(w, h, seed=5):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    row_h = 46
    yy = np.arange(h)
    for y0 in range(0, h, row_h):
        shade = rng.uniform(0.72, 1.05)
        base = np.array([146, 105, 60], np.float32) * shade
        grain = (np.random.default_rng(y0).random((row_h, w)) * 22 - 11)[:,:,None]
        band = base + grain
        # vertical seams at random offsets
        img[y0:y0+row_h, :] = band[:row_h if y0+row_h <= h else h-y0]
        img[y0:y0+3, :] = np.array([96, 68, 38], np.float32)  # gap shadow
    # vertical plank seams
    x = 0
    rng2 = np.random.default_rng(11)
    while x < w:
        img[:, x:x+2] = np.array([110, 78, 44], np.float32)
        x += int(rng2.integers(90, 170))
    # soft lamp vignette
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt((x-w*0.5)**2 + (y-h*0.42)**2) / (w*0.62)
    img *= (1 - 0.42*np.clip(d, 0, 1)**1.6)[:,:,None]
    return np.clip(img, 0, 255).astype(np.uint8)

def draw_map(_unused, art, zoom, center, label_alpha):
    """Return RGBA layer (h,w) with parchment + map art, transparent outside."""
    h, w = _unused.shape[:2]
    n = art.shape[0]
    view = n / zoom
    cxr, cyr = center
    x0 = int(np.clip(cxr*n - view/2, 0, n-view)); y0 = int(np.clip(cyr*n - view/2, 0, n-view))
    crop = art[y0:y0+int(view), x0:x0+int(view)]
    mw = int(w*0.86); mh = int(mw*0.74)
    pm = Image.fromarray(crop).resize((mw, mh), Image.BILINEAR)
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    # drop shadow (offset dark rounded rect, blurred)
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    ox, oy = (w-mw)//2, (h-mh)//2
    sd.rounded_rectangle([ox+22, oy+26, ox+mw+22, oy+mh+26], 30, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    layer = Image.alpha_composite(layer, sh)
    # parchment: jagged polygon
    parch = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(parch)
    rng = np.random.default_rng(99)
    m2 = 46
    pw, ph = mw + m2*2, mh + m2*2
    px, py = ox - m2, oy - m2
    pts = []
    steps = 80
    for i in range(steps+1):
        x = i/steps
        pts.append((px + x*pw, py + rng.uniform(-9, 9)))
    for i in range(steps+1):
        y = i/steps
        pts.append((px + pw + rng.uniform(-9, 9), py + y*ph))
    for i in range(steps+1):
        x = i/steps
        pts.append((px + pw - x*pw, py + ph + rng.uniform(-9, 9)))
    for i in range(steps+1):
        y = i/steps
        pts.append((px + rng.uniform(-9, 9), py + ph - y*ph))
    pd.polygon(pts, fill=(207, 189, 143, 255))
    pd.line(pts + [pts[0]], fill=(158, 140, 101, 255), width=3)
    layer = Image.alpha_composite(layer, parch)
    # the map image itself
    layer.alpha_composite(pm.convert('RGBA'), (ox, oy))
    return np.asarray(layer).astype(np.float32)/255.0

def nametag(draw, x, y, text, alpha, font):
    if alpha <= 0: return
    a = int(255*alpha)
    tw = draw.textlength(text, font=font)
    pad = 12
    box_h = 34
    x0, y0 = x - tw/2 - pad, y - box_h/2
    x1, y1 = x + tw/2 + pad, y + box_h/2
    draw.rounded_rectangle([x0, y0, x1, y1], 6, fill=(16, 16, 16, int(235*alpha)))
    draw.polygon([(x-9, y1+2), (x+9, y1+2), (x, y1+16)], fill=(240, 240, 240, a))
    draw.text((x, y0 + box_h/2), text, font=font, fill=(245, 245, 245, a), anchor='mm')

def render(t, w=1920, h=1080):
    if '_ART' not in globals():
        global _ART
        _ART = make_map_art(1408)
    wall = plank_wall(w, h)
    keys = [(26.0, 2.5, 0.33, 0.29), (27.5, 1.9, 0.37, 0.34), (29.0, 1.35, 0.44, 0.43),
            (30.5, 1.12, 0.48, 0.48), (33.4, 1.0, 0.50, 0.50)]
    tt = np.clip(t, keys[0][0], keys[-1][0])
    for i in range(len(keys)-1):
        t0, z0, cx0, cy0 = keys[i]; t1, z1, cx1, cy1 = keys[i+1]
        if t0 <= tt <= t1:
            u = (tt - t0)/(t1 - t0); u = u*u*(3-2*u)
            zoom = z0 + (z1-z0)*u; center = (cx0 + (cx1-cx0)*u, cy0 + (cy1-cy0)*u)
            break
    else:
        zoom, center = keys[-1][1], (keys[-1][2], keys[-1][3])
    layer_arr = draw_map(np.zeros((h, w, 3), np.uint8), _ART, zoom, center, {})
    img = Image.fromarray((layer_arr*255).astype(np.uint8), 'RGBA')
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
    t_home = 1.0
    t_tower = 1.0
    t_castle = np.clip((t - 28.0)/0.6, 0, 1)
    t_corn = np.clip((t - 28.5)/0.6, 0, 1)
    n = _ART.shape[0]
    view = 1/zoom
    def map_to_screen(mx, my):
        cxr, cyr = center
        mw = w*0.86; mh = int(mw*0.74)
        ox = (w - mw)//2; oy = (h - mh)//2
        x0 = cxr - view/2; y0 = cyr - view/2
        return ox + (mx - x0)/view*mw, oy + (my - y0)/view*mh
    hx, hy = map_to_screen(0.285, 0.235);  nametag(d, hx, hy, 'Home', t_home, font)
    tx, ty = map_to_screen(0.475, 0.60);   nametag(d, tx, ty, 'Tower', t_tower, font)
    kx, ky = map_to_screen(0.685, 0.215);  nametag(d, kx, ky, 'Castle', t_castle, font)
    cx2, cy2 = map_to_screen(0.50, 0.435); nametag(d, cx2, cy2, 'Cornucopia', t_corn, font)
    ang = -15*(1 - np.clip((t - 26.0)/2.2, 0, 1)**1.6)
    img = img.rotate(ang, resample=Image.BICUBIC, center=(w/2, h/2))
    wall_im = Image.fromarray(wall).convert('RGBA')
    wall_im.alpha_composite(img, (0, 0))
    arr = np.asarray(wall_im.convert('RGB')).astype(np.float32)/255.0
    y, x = np.mgrid[0:h, 0:w]
    dd = np.sqrt(((x-w/2)/(w/2))**2 + ((y-h/2)/(h/2))**2)
    arr *= (1 - 0.28*np.clip((dd-0.55)/0.8, 0, 1))[:,:,None]
    rng = np.random.default_rng(int(t*100))
    arr = np.clip(arr + rng.normal(0, 0.008, (h, w, 1)), 0, 1)
    return arr

if __name__ == '__main__':
    t = float(sys.argv[1])
    out = sys.argv[2]
    arr = render(t)
    Image.fromarray((arr*255).astype(np.uint8)).save(out)
