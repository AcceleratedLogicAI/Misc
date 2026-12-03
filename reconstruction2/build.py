import numpy as np, math, os, sys, time, subprocess
from PIL import Image, ImageDraw, ImageFilter
import overlays as O
from overlays import *

ASSET = '/home/user/Misc/reconstruction2/assets'
REF = '/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4'
OUT = '/home/user/Misc/reconstruction2/out/benchmark_reconstructed.mp4'
FPS = 30
N_FRAMES = 1807

_key_cache = {}
def key(name):
    if name not in _key_cache:
        p = f'{ASSET}/{name}.png'
        FALLBACK = {'key_s10a':'key_s9','key_s10b':'key_s01','key_s11':'key_s8a','key_s11b':'key_s8a','key_s12':'key_s6','key_s13bg':'key_s6'}
        if not os.path.exists(p): p = f'{ASSET}/{FALLBACK.get(name, "key_s01")}.png'
        im = Image.open(p).convert('RGB')
        # upscale to 1920x1080 with lanczos
        im = im.resize((W, H), Image.LANCZOS)
        _key_cache[name] = im
    return _key_cache[name]

def kenburns(base, t0, t1, t, z0, z1, panx=(0.0,0.0), pany=(0.0,0.0), shake=0.0):
    """crop window + resize to 1920x1080"""
    e = min(1.0, max(0.0, (t-t0)/max(1e-6, t1-t0)))
    e = e*e*(3-2*e)  # smoothstep
    z = z0 + (z1-z0)*e
    px = panx[0] + (panx[1]-panx[0])*e
    py = pany[0] + (pany[1]-pany[0])*e
    if shake:
        px += math.sin(t*11.0)*shake; py += math.cos(t*13.0)*shake
    cw, ch = W/z, H/z
    cx = W/2 + px*W; cy = H/2 + py*H
    x0 = min(max(0, cx-cw/2), W-cw); y0 = min(max(0, cy-ch/2), H-ch)
    return base.crop((int(x0), int(y0), int(x0+cw), int(y0+ch))).resize((W,H), Image.LANCZOS)

def grade(img, dark=1.0, desat=0.0, tint=None):
    a = np.asarray(img).astype(np.float32)
    if desat:
        g = a.mean(2, keepdims=True); a = a*(1-desat) + g*desat
    if tint:
        for c in range(3): a[:,:,c] *= tint[c]
    a *= dark
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))

# ---------- S7 map construction ----------
_map_tex = None
def map_texture():
    global _map_tex
    if _map_tex is not None: return _map_tex
    S = 1000
    rng = np.random.default_rng(7)
    tex = np.zeros((S,S,3), np.float32)
    # parchment base
    tex[:] = (206, 188, 138)
    # terrain: blocky cells
    cell = 10
    for yy in range(0, S, cell):
        for xx in range(0, S, cell):
            r = rng.random()
            # distance from center (town)
            d = math.hypot(xx+cell/2-S/2, yy+cell/2-S*0.55)
            if d < 70: col = (96, 84, 60) if r<0.5 else (118, 105, 78)      # town core brown/gray
            elif d < 150 and r < 0.6: col = (86, 122, 46)                     # light green clearing
            elif r < 0.055: col = (235, 240, 245)                             # snow patch
            elif r < 0.075: col = (110, 150, 215)                             # lake
            else:
                v = rng.integers(-18, 19)
                col = np.clip(np.array([34+v, 84+v*1.2, 30+v*0.8]), 0, 255)    # forest greens
            tex[yy:yy+cell, xx:xx+cell] = col
    # mountain white clusters (add blobs)
    def blob(cx, cy, r, col, jitter=0.5):
        for yy in range(0, S, cell//2):
            for xx in range(0, S, cell//2):
                d = math.hypot(xx-cx, yy-cy)
                if d < r*(1+jitter*math.sin(xx*0.13)*math.cos(yy*0.17)):
                    if rng.random() < 0.75:
                        tex[yy:yy+cell//2, xx:xx+cell//2] = col
    blob(300, 170, 62, (238,242,246)); blob(760, 300, 55, (238,242,246)); blob(420, 700, 78, (238,242,246)); blob(150, 520, 48, (238,242,246))
    blob(300, 170, 40, (200,208,214)); blob(420, 700, 52, (205,212,218))
    # central town: buildings ring
    for a in np.linspace(0, 2*np.pi, 14, endpoint=False):
        bx, by = S/2 + math.cos(a)*48, S*0.55 + math.sin(a)*40
        tex[int(by)-7:int(by)+7, int(bx)-7:int(bx)+7] = (150, 130, 105)
    tex[int(S*0.55)-16:int(S*0.55)+16, int(S/2)-16:int(S/2)+16] = (90, 90, 96)   # center gray structure
    tex[int(S*0.55)-10:int(S*0.55)+10, int(S/2)-4:int(S/2)+4] = (60, 60, 66)
    # castle top-right
    tex[190:230, 690:750] = (128, 128, 134); tex[168:192, 712:728] = (110, 110, 116)
    # tower bottom-center
    tex[795:845, 478:522] = (132, 132, 138); tex[770:797, 490:510] = (112, 112, 118)
    # home top-left
    tex[205:235, 255:285] = (140, 118, 92)
    # left tower
    tex[430:520, 95:115] = (120, 120, 126)
    # bridge left-of-center
    tex[330:350, 180:320] = (120, 112, 100)
    # parchment jagged border
    out = tex.copy()
    m = np.zeros((S,S), np.uint8)
    j = 26
    edges = []
    # top/bottom jagged
    top = np.arange(S); off = 0
    rng2 = np.random.default_rng(3)
    top_h = np.zeros(S); yy=10
    x=0
    heights=[]
    cx_=0
    h_arr = np.zeros(S); v=18
    while cx_<S:
        wseg = int(rng2.integers(14, 30)); v += rng2.integers(-14, 15); v = min(max(v, 4), 46)
        h_arr[cx_:cx_+wseg] = v; cx_ += wseg
    for x in range(S):
        m[:int(h_arr[x]), x] = 1; m[S-int(h_arr[x]):, x] = 1
    # left/right jagged
    h_arr2 = np.zeros(S); v=18; cx_=0
    while cx_<S:
        wseg = int(rng2.integers(14, 30)); v += rng2.integers(-14, 15); v = min(max(v, 4), 46)
        h_arr2[cx_:cx_+wseg] = v; cx_ += wseg
    for y in range(S):
        m[y, :int(h_arr2[y])] = 1; m[y, S-int(h_arr2[y]):] = 1
    parch = np.zeros((S,S,3), np.float32); parch[:] = (214, 198, 148)
    # slight parchment shading
    shade = 1.0 - 0.12*np.abs(np.linspace(-1,1,S))[None,:]
    parch *= shade[:,:,None]
    out = np.where(m[:,:,None]>0, parch, tex)
    _map_tex = out.astype(np.uint8)
    return _map_tex

_dirt_bg = None
def dirt_bg():
    global _dirt_bg
    if _dirt_bg is not None: return _dirt_bg
    rng = np.random.default_rng(11)
    a = np.zeros((H,W,3), np.float32)
    a[:] = (157, 118, 63)
    # horizontal plank stripes
    y = 0
    while y < H:
        hh = int(rng.integers(22, 46))
        tone = rng.integers(-26, 27)
        a[y:y+hh] += tone
        a[y:y+3] -= 52
        y += hh
    # blocky speckles
    for _ in range(9000):
        x = rng.integers(0, W-6); y = rng.integers(0, H-4); s = rng.integers(3, 9)
        a[y:y+s, x:x+s] += rng.integers(-22, 23)
    _dirt_bg = np.clip(a, 0, 255).astype(np.uint8)
    return _dirt_bg

def map_quad_pts(t):
    """return 4 dst corners (tl,tr,br,bl) of the map quad at time t in abs coords"""
    S = 1000.0
    # keyframes: (t, cx, cy, width, angle_deg)
    keys = [(26.0, 300, 430, 700, -22.0),
            (27.3, 880, 520, 1150, -4.0),
            (28.2, 910, 515, 1240, 0.5),
            (30.5, 915, 505, 1260, 0.0),
            (33.45, 915, 505, 1180, 0.0)]
    # interpolate
    def interp(t):
        if t <= keys[0][0]: return keys[0][1:]
        for i in range(len(keys)-1):
            t0, cx0, cy0, w0, a0 = keys[i]; t1, cx1, cy1, w1, a1 = keys[i+1]
            if t0 <= t <= t1:
                e = (t-t0)/(t1-t0); e = e*e*(3-2*e)
                return (cx0+(cx1-cx0)*e, cy0+(cy1-cy0)*e, w0+(w1-w0)*e, a0+(a1-a0)*e)
        return keys[-1][1:]
    cx, cy, w, ang = interp(t)
    h = w*1.0
    th = math.radians(ang)
    ca, sa = math.cos(th), math.sin(th)
    # slight x-shear for 3D feel early on
    tilt = max(0.0, (keys[0][0]+2.2-t)/2.2)  # 1 at t=26, 0 at 28.2
    pts = np.array([[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]])
    # foreshorten x for left/right asymmetric tilt
    f = 1.0 - 0.45*tilt
    pts[:,0] *= f
    R = np.array([[ca, -sa],[sa, ca]])
    pts = pts @ R.T
    pts[:,0] += cx; pts[:,1] += cy
    return pts

def draw_map_scene(img, dr, t):
    bg = Image.fromarray(dirt_bg()).convert('RGBA')
    mtex = Image.fromarray(map_texture())
    pts = map_quad_pts(t)
    src = np.array([[0,0],[1000,0],[1000,1000],[0,1000]], np.float32)
    M = cv2.getPerspectiveTransform(src, pts.astype(np.float32))
    warped = cv2.warpPerspective(np.array(mtex), M, (W,H), flags=cv2.INTER_LINEAR, borderValue=(0,0,0))
    mask = cv2.warpPerspective(np.full((1000,1000),255,np.uint8), M, (W,H), flags=cv2.INTER_LINEAR)
    bg.paste(Image.fromarray(warped), (0,0), Image.fromarray(mask))
    img.alpha_composite(bg)
    dr = ImageDraw.Draw(img)
    # labels
    la = 0.0
    if t >= 27.15: la = min(1.0, (t-27.15)/0.35)
    if t > 29.9: la = max(0.0, 1.0-(t-29.9)/0.35)
    if la > 0.01:
        labels = [("Home", 398, 322), ("Castle", 1058, 290), ("Cornucopia", 750, 515), ("Tower", 692, 762)]
        f = mc_font(30)
        for text, x, y in labels:
            tw = dr.textlength(text, font=f)
            a = int(255*la)
            # pointer line
            dr.line([x, y+40, x, y+78], fill=(255,255,255,a), width=7)
            dr.line([x, y+40, x, y+78], fill=(0,0,0,a), width=2)
            dr.rectangle([x-5, y+78, x+5, y+92], fill=(20,20,20,a))
            dr.rectangle([x-tw/2-12, y, x+tw/2+12, y+40], fill=(8,8,12,int(210*la)))
            dr.text((x, y+3), text, font=f, fill=(255,255,255,a), anchor='ma')

import cv2

# ---------- HUD ----------
def chat_lines(t):
    L = [("Evbo_: me and sharpness winning", (255,255,255,255)),
         ("Justflys: GOOD LUCK", (255,255,255,255)),
         ("Evbo_: me and sharpness winning", (255,255,255,255)),
         ("conexion: HUGE", (255,255,255,255)),
         ("Evbo_: me and sharpness winning", (255,255,255,255)),
         ("Evbo_: me and sharpness winning", (255,255,255,255))]
    if t < 45.2:
        L.insert(6, ("18 Seconds - Until the Hunger Games begin!", (255,85,85,255)))
        L += [("tentee_: \"ne\"", (255,255,255,255)), ("Giuseppecraft: no", (255,255,255,255)), ("huskss: golem in the pocket", (255,255,255,255))]
    elif t < 47.0:
        L.insert(6, ("10 Seconds - Until the Hunger Games begin!", (255,85,85,255)))
        L += [("tentee_: \"ne\"", (255,255,255,255)), ("Giuseppecraft: no", (255,255,255,255)), ("huskss: golem in the pocket", (255,255,255,255)),
              ("GSharkGaner: H000", (255,255,255,255)), ("DrDukeYT: 30 kills just from me", (255,255,255,255))]
    elif t < 48.6:
        L += [("huskss: golem in the pocket", (255,255,255,255)), ("GSharkGaner: H000", (255,255,255,255)),
              ("DrDukeYT: 30 kills just from me", (255,255,255,255)),
              ("3", (255,85,85,255)), ("2", (255,85,85,255)), ("1", (255,85,85,255))]
    elif t < 50.0:
        L += [("huskss: golem in the pocket", (255,255,255,255)), ("DrDukeYT: 30 kills just from me", (255,255,255,255)),
              ("The 3rd Annual Hunger Games have", (255,255,85,255)), ("officially begun!", (255,255,85,255)), ("PuP will be enabled in 60 seconds", (255,85,85,255))]
    else:
        L += [("huskss: golem in the pocket", (255,255,255,255)), ("GSharkGaner: H000", (255,255,255,255)), ("DrDukeYT: 30 kills just from me", (255,255,255,255)),
              ("The 3rd Annual Hunger Games have", (255,255,85,255)), ("officially begun!", (255,255,85,255)), ("PuP will be enabled in 60 seconds", (255,85,85,255))]
    return L[-10:]

# ---------- scenes ----------
SCENES = [
    (0.00, 1.10, 'S0'), (1.10, 11.70, 'S1'), (11.70, 15.90, 'S2'), (15.90, 17.10, 'S3'),
    (17.10, 18.77, 'S4'), (18.77, 20.23, 'S5'), (20.23, 26.00, 'S6'), (26.00, 30.45, 'S7'),
    (30.45, 33.47, 'S7b'), (33.47, 38.00, 'S8'), (38.00, 41.73, 'S9'), (41.73, 44.27, 'S10'),
    (44.27, 51.13, 'S11'), (51.13, 51.93, 'S11b'), (51.93, 59.00, 'S12'), (59.00, 60.234, 'S13'),
]

def scene_at(t):
    for a, b, name in SCENES:
        if a <= t < b: return name
    return 'S13'

def background(name, t):
    if name == 'S0': return kenburns(key('key_s01'), 0.0, 1.1, t, 1.0, 1.02, panx=(0.0, 0.005))
    if name == 'S1': return kenburns(key('key_s01'), 1.1, 11.7, t, 1.02, 1.06, panx=(-0.01, 0.015), pany=(0.005, -0.01))
    if name == 'S2': return kenburns(key('key_s2'), 11.7, 15.9, t, 1.0, 1.07, panx=(0.008, -0.006))
    if name == 'S3': return kenburns(key('key_s3'), 15.9, 17.1, t, 1.03, 1.14, panx=(0.02, 0.035), pany=(0.0, 0.01))
    if name == 'S4': return kenburns(key('key_s4'), 17.1, 18.8, t, 1.0, 1.025, panx=(0.004, 0.0), pany=(0.002, 0.0))
    if name == 'S5': return kenburns(key('key_s5'), 18.77, 20.23, t, 1.10, 1.02, panx=(0.012, 0.0), shake=0.004)
    if name == 'S6': return kenburns(key('key_s6'), 20.23, 26.0, t, 1.0, 1.04, panx=(-0.004, 0.006))
    if name == 'S7b': return kenburns(key('key_s8a'), 30.45, 33.47, t, 1.0, 1.015, panx=(0.0, 0.004))
    if name == 'S8': return kenburns(key('key_s8b'), 33.47, 38.0, t, 1.04, 1.0, panx=(0.0, 0.0), pany=(0.008, 0.0))
    if name == 'S9':
        im = kenburns(key('key_s9'), 38.0, 41.73, t, 1.02, 1.10, panx=(-0.008, 0.008), pany=(0.004, 0.012))
        im = grade(im, dark=0.82, desat=0.15, tint=(0.82, 0.92, 1.05))
        return im
    if name == 'S10':
        if t < 42.55:
            im = key('key_s10a'); im = grade(im, dark=0.75)
        else:
            im = key('key_s10b'); im = grade(im, dark=0.95)
        im = im.filter(ImageFilter.GaussianBlur(16))
        return im
    if name == 'S11':
        if os.path.exists(f'{ASSET}/key_s11.png'):
            return kenburns(key('key_s11'), 44.27, 51.13, t, 1.0, 1.02, panx=(0.0, 0.006), pany=(0.002, 0.0))
        return kenburns(key('key_s8a'), 44.27, 51.13, t, 1.95, 1.97, panx=(0.02, 0.03), pany=(-0.30, -0.305))
    if name == 'S11b': return kenburns(key('key_s11b'), 51.13, 51.93, t, 1.0, 1.01, panx=(0.0, 0.002))
    if name == 'S12':
        # push forward through/under the archway
        e = min(1.0, max(0.0, (t-51.93)/(59.0-51.93)))
        z = 1.0 + 0.38*(e**1.6)
        im = kenburns(key('key_s12'), 51.93, 59.0, t, z, z+0.001, panx=(0.006, -0.004), pany=(0.015, -0.02))
        return im
    if name == 'S13':
        if os.path.exists(f'{ASSET}/key_s13bg.png'):
            im = kenburns(key('key_s13bg'), 59.0, 60.234, t, 1.0, 1.0)
        else:
            im = kenburns(key('key_s12'), 59.0, 60.234, t, 1.0, 1.0)
        im = grade(im, dark=0.38, desat=0.45, tint=(0.75, 0.82, 1.0))
        return im
    raise ValueError(name)

def gameplay_hud(dr, img, t, name):
    """HUD for gameplay scenes"""
    if name in ('S9',):
        pass
    first_person = name in ('S11', 'S12')
    if name in ('S9', 'S11', 'S11b', 'S12', 'S13'):
        draw_hearts_hunger(dr, y=956)
        draw_hotbar_slots(dr, selected=8)
    if first_person:
        draw_crosshair(dr)
        draw_mute_icon(dr)
        # held blue block
        layer, pos = draw_held_lapis(dr, t)
        paste_rgba(img, layer, pos)
        dr = ImageDraw.Draw(img)
    if name in ('S11', 'S12', 'S13'):
        draw_chat(dr, chat_lines(t))
    return dr

def nametag_for(name, t):
    if name == 'S7b':
        tag = 'Sword4686' if t < 31.3 else ('Baabpuomg' if t < 31.8 else ('Sword4008' if t < 32.8 else 'Su0rd4080'))
        return (927, 352, tag, True)
    if name == 'S8':
        return None
    if name == 'S9':
        return (940, 330, 'conexion', True)
    if name == 'S11b':
        return (1390, 452, 'Chazaa', True)
    return None

# difficulty panel
def draw_difficulty(dr, t):
    hard = t >= 43.35
    txt = 'Hardcore' if hard else 'Easy'
    txt_col = (255, 85, 85, 255) if hard else (85, 255, 85, 255)
    hover = (t >= 42.55 and t < 43.35)
    x0, x1 = 350, 1235
    y0, y1 = 382, 640
    # outer border
    border = (255,255,255,255) if hover else (0,0,0,255)
    dr.rectangle([x0-6, y0-6, x1+6, y1+6], fill=border)
    panel_top = (170,170,170,255); panel_bot = (142,142,142,255)
    # vertical gradient fill
    for y in range(y0, y1):
        e = (y-y0)/(y1-y0)
        c = tuple(int(panel_top[i]+(panel_bot[i]-panel_top[i])*e) for i in range(3)) + (255,)
        dr.line([x0, y, x1, y], fill=c)
    # inner bevel
    dr.rectangle([x0, y0, x1, y0+3], fill=(228,228,228,255))
    dr.rectangle([x0, y1-3, x1, y1], fill=(86,86,86,255))
    f = mc_font(64)
    full = 'Difficulty: '
    tw1 = dr.textlength(full, font=f); tw2 = dr.textlength(txt, font=f)
    x = (x0+x1 - tw1 - tw2)//2
    draw_mc_text(dr, (x, y0+70), full, 64, (255,255,255,255))
    draw_mc_text(dr, (x+tw1, y0+70), txt, 64, txt_col)
    if hover:
        # mouse cursor arrow over "Easy"
        draw_cursor(dr, 1215, 585, scale=1.15)

def draw_cursor(dr, x, y, scale=1.0, outline=(0,0,0,255)):
    pts = [(0,0),(0,38),(9,29),(15,44),(21,41),(15,27),(27,27)]
    pts = [(x+px*scale, y+py*scale) for px,py in pts]
    dr.polygon(pts, fill=(255,255,255,255), outline=outline)
    dr.line(pts + [pts[0]], fill=outline, width=2)

# chest GUI
SLOT_X0 = 720; SLOT_PITCH = 54.5; SLOT_IN = 47
def gui_slot(dr, x, y, hot=False):
    dr.rectangle([x, y, x+SLOT_IN, y+SLOT_IN], fill=(139,139,139,255))
    dr.rectangle([x, y, x+SLOT_IN, y+3], fill=(55,55,55,255))
    dr.rectangle([x, y, x+3, y+SLOT_IN], fill=(55,55,55,255))
    dr.rectangle([x, y+SLOT_IN-3, x+SLOT_IN, y+SLOT_IN], fill=(255,255,255,255))
    dr.rectangle([x+SLOT_IN-3, y, x+SLOT_IN, y+SLOT_IN], fill=(255,255,255,255))
    if hot: dr.rectangle([x, y, x+SLOT_IN, y+SLOT_IN], fill=(159,159,159,110))

CHEST_ROWS = [329, 386, 444]; INV_ROWS = [543, 599, 657]; HOTBAR_ROW = 727
def draw_chest_gui(img, dr, t):
    # panel
    px0, py0, px1, py1 = 699, 274, 1221, 793
    # border black + white bevel
    dr.rectangle([px0-3, py0-3, px1+3, py1+3], fill=(16,16,16,255))
    dr.rectangle([px0, py0, px1, py1], fill=(198,198,198,255))
    dr.rectangle([px0, py0, px1, py0+3], fill=(255,255,255,255))
    dr.rectangle([px0, py0, px0+3, py1], fill=(255,255,255,255))
    dr.rectangle([px0, py1-3, px1, py1], fill=(85,85,85,255))
    dr.rectangle([px1-3, py0, px1, py1], fill=(85,85,85,255))
    draw_mc_text(dr, (718, 283), 'Chest', 26, (63,63,63,255), shadow=(198,198,198,255), shadow_off=2)
    # berries in slot 0,0
    for (ry) in CHEST_ROWS:
        for c in range(9):
            x = int(SLOT_X0 + c*SLOT_PITCH)
            gui_slot(dr, x, ry, hot=(ry==CHEST_ROWS[1] and c==3))
    for ri, ry in enumerate(INV_ROWS):
        for c in range(9):
            gui_slot(dr, int(SLOT_X0 + c*SLOT_PITCH), ry)
    for c in range(9):
        gui_slot(dr, int(SLOT_X0 + c*SLOT_PITCH), HOTBAR_ROW)
    draw_mc_text(dr, (718, 499), 'Inventory', 24, (63,63,63,255), shadow=(198,198,198,255), shadow_off=2)
    # berries icon in chest slot (0,0)
    draw_berries(dr, SLOT_X0+8, CHEST_ROWS[0]+6, 0.9)
    draw_mc_text(dr, (SLOT_X0+30, CHEST_ROWS[0]+16), '2', 22, (255,255,255,255))
    # dragged berries at cursor
    draw_berries(dr, 792, 396, 0.9)
    draw_cursor(dr, 796, 392, scale=1.0)
    # hotbar items: horse armor-ish (slot 6), sword (slot 7), berries+6 (slot 8)
    draw_horse_armor(dr, int(SLOT_X0 + 6*SLOT_PITCH)+10, HOTBAR_ROW+8)
    draw_iron_sword(dr, int(SLOT_X0 + 7*SLOT_PITCH)+8, HOTBAR_ROW+6)
    draw_berries(dr, int(SLOT_X0 + 8*SLOT_PITCH)+8, HOTBAR_ROW+6, 0.9)
    draw_mc_text(dr, (int(SLOT_X0 + 8*SLOT_PITCH)+30, HOTBAR_ROW+16), '6', 20, (255,255,255,255))
    # tooltip drawn later (above subtitles)

def draw_berries(dr, x, y, s=1.0):
    r = 7*s
    pts = [(x+8*s, y+4*s), (x+2*s, y+12*s), (x+16*s, y+12*s), (x+6*s, y+20*s), (x+20*s, y+20*s), (x+12*s, y+12*s)]
    cols = [(229,57,53,255),(211,47,47,255),(244,139,115,255),(183,28,28,255),(229,57,53,255)]
    for (cx, cy), c in zip(pts, cols):
        dr.ellipse([cx-r*0.55, cy-r*0.55, cx+r*0.55, cy+r*0.55], fill=c)
    dr.rectangle([x+10*s, y-2*s, x+13*s, y+6*s], fill=(62,39,35,255))

def draw_horse_armor(dr, x, y):
    dr.rounded_rectangle([x+6, y+2, x+34, y+36], radius=8, fill=(163,163,163,255), outline=(70,70,70,255), width=2)
    dr.rectangle([x+12, y+18, x+28, y+36], fill=(198,198,198,255))

def draw_iron_sword(dr, x, y):
    dr.line([x+2, y+34, x+26, y+10], fill=(208,208,208,255), width=8)
    dr.line([x+26, y+10, x+34, y+2], fill=(240,240,240,255), width=6)
    dr.line([x+2, y+22, x+14, y+34], fill=(120,84,48,255), width=6)

# red chat lines for S13
def draw_red_chat(dr):
    f = mc_font(15)
    dr.text((18, 1016), "The 3rd Annual Hunger Games have", font=f, fill=(255,85,85,255))
    dr.text((18, 1034), "officially begun! ffE will be enabled in 60 seconds", font=f, fill=(255,85,85,255))

def draw_go_title_num(dr, txt, alpha):
    if alpha <= 0: return
    f = mc_font(120)
    a = int(255*alpha)
    dr.text((960+5, 428+5), txt, font=f, fill=(0,0,0,a), anchor='ma')
    dr.text((960, 428), txt, font=f, fill=(255,255,85,a), anchor='ma')

def draw_go_title(dr, alpha):
    if alpha <= 0: return
    f = mc_font(168)
    a = int(255*alpha)
    dr.text((960+6, 428+6), 'Go', font=f, fill=(0,0,0,a), anchor='ma')
    dr.text((960, 428), 'Go', font=f, fill=(255,255,85,a), anchor='ma')

SUBTITLES = [
    (0.0, 2.4, ["For years, people have joined Minecraft", "servers claiming to be the deadliest"]),
    (2.4, 7.5, ["players. But what would happen if 100 of", "the real deadliest Minecraft players"]),
    (7.5, 12.45, ["were all invited to the same server with", "the goal to be the last player standing?"]),
    (12.45, 15.95, ["Where to survive, they'll have to create", "some of the best traps ever seen in"]),
    (15.95, 20.95, ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"]),
    (20.95, 24.5, ["legendary weapons to help prove", "themselves as the best players in the"]),
    (24.5, 25.0, ["themselves as the best players in the", "world. Well, today I dropped 100 players"]),
    (25.0, 29.0, ["world. Well, today I dropped 100 players", "into this map for the deadliest"]),
    (29.0, 33.95, ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"]),
    (33.95, 38.0, ["turned out to be one of the craziest", "stories I have ever been a part of. But"]),
    (38.0, 42.9, ["will I be the last one standing in my", "third annual Hunger Games? Well, with"]),
    (42.9, 48.45, ["only one life, 3 years of preparation", "was about to be put to the test."]),
    (48.45, 51.35, [">> Wait, wait. I'm ruining it.", ">> Let's go."]),
    (51.35, 54.0, [">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."]),
    (54.0, 58.0, [">> This is what we've all been waiting for.", ">> What is this?"]),
    (58.0, 60.0, [">> Dead spawn.", ">> Where is the chest?"]),
    (60.0, 60.234, [">> Where are the chest? Oh, they're in the", "they're in the very middle."]),
]
def subtitle_at(t):
    for a, b, lines in SUBTITLES:
        if a <= t < b: return lines
    return None


def alpha_rect(img, box, color):
    layer = Image.new('RGBA', img.size, (0,0,0,0))
    ImageDraw.Draw(layer).rectangle(box, fill=color)
    img.alpha_composite(layer)

def chrome_on(t):
    return (t < 2.65) or (56.6 <= t < 59.65)

def render_frame(t):
    name = scene_at(t)
    img = Image.new('RGBA', (W, H), (0,0,0,255))
    if name == 'S7':
        draw_map_scene(img, None, t)
    elif name == 'S10':
        bg = background(name, t).convert('RGBA')
        img.alpha_composite(bg)
    else:
        bg = background(name, t).convert('RGBA')
        img.alpha_composite(bg)
    dr = ImageDraw.Draw(img)
    # S3->S4 dissolve flash hybrid: slight bright fade at start of S4
    if name == 'S4' and t < 17.6:
        a = int(90*(1-(t-17.1)/0.5))
        if a > 0:
            alpha_rect(img, [0,0,W,H], (255,255,255,a))
            dr = ImageDraw.Draw(img)
    # in-world animated bits
    if name == 'S9':
        # elytra indicator top-right
        dr.rounded_rectangle([1812, 8, 1878, 74], radius=8, fill=(8,8,14,150))
        draw_elytra_icon(dr, 1845, 40, 22)
    nt = nametag_for(name, t)
    if nt:
        draw_nametag(dr, nt[0], nt[1], nt[2], nt[3])
    # gameplay HUD
    if name in ('S9','S11','S11b','S12','S13'):
        dr = gameplay_hud(dr, img, t, name)
    # difficulty panel
    if name == 'S10':
        draw_difficulty(dr, t)
    # countdown title numbers (47.0-49.9)
    if t >= 47.0 and t < 49.93:
        n = 3 if t < 47.97 else (2 if t < 48.97 else 1)
        a = min(1.0, (t-47.0)/0.12 if n == 3 else 1.0)
        draw_go_title_num(dr, str(n), a)
    # Go title
    if t >= 50.75 and t < 54.15:
        a = min(1.0, (t-50.75)/0.18) * (1.0 if t < 53.85 else max(0.0, 1.0-(t-53.85)/0.3))
        draw_go_title(dr, a)
    # chest GUI scene
    if name == 'S13':
        # dark overlay over the world
        alpha_rect(img, [0,0,W,H], (0,0,0,120))
        dr = ImageDraw.Draw(img)
        draw_chest_gui(img, dr, t)
        draw_red_chat(dr)
        draw_mc_text(dr, (1305, 322), 'InProper', 30, (190,190,195,255), shadow=(20,20,20,255))
        # top-center arrow + circle-X
        draw_cursor(dr, 908, 18, scale=1.0)
        dr.ellipse([940, 40, 1000, 100], fill=(16,16,20,190))
        dr.line([952, 52, 988, 88], fill=(220,220,225,255), width=4)
        dr.line([988, 52, 952, 88], fill=(220,220,225,255), width=4)
    # subtitles
    lines = subtitle_at(t)
    if lines:
        draw_subtitle(dr, lines, chrome_on(t))
    if name == 'S13':
        ty = 838 if chrome_on(t) else 919
        dr.rectangle([680, ty, 872, ty+28], fill=(16,0,16,235))
        for xx in [680, 871]: dr.rectangle([xx, ty, xx+1, ty+28], fill=(80,0,255,255))
        dr.rectangle([680, ty, 872, ty+1], fill=(80,0,255,255)); dr.rectangle([680, ty+27, 872, ty+28], fill=(80,0,255,255))
        draw_mc_text(dr, (776, ty+6), 'Sweet Berries', 17, (255,255,255,255), shadow=(16,0,16,255), shadow_off=1, anchor='ma')
    # chrome
    if chrome_on(t):
        img2 = img  # draw directly
        draw_chrome(dr, img2, t)
    else:
        draw_top_right(dr)
    if t < 2.65:
        draw_red_dot(dr)
    return img.convert('RGB')

def main():
    import imageio_ffmpeg
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [exe, '-y', '-f', 'rawvideo', '-vcodec', 'rawvideo', '-s', f'{W}x{H}', '-pix_fmt', 'rgb24',
           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    for f in range(N_FRAMES):
        t = f / FPS
        frame = render_frame(t)
        proc.stdin.write(np.asarray(frame, np.uint8).tobytes())
        if f % 60 == 0:
            print(f'frame {f}/{N_FRAMES} t={t:.1f}s elapsed={time.time()-t_start:.0f}s', flush=True)
    proc.stdin.close(); proc.wait()
    print('wrote', OUT, 'in', round(time.time()-t_start,1), 's')

if __name__ == '__main__':
    if sys.argv[1:] and sys.argv[1] == 'frame':
        for arg in sys.argv[2:]:
            t = float(arg)
            render_frame(t).save(f'/home/user/Misc/reconstruction2/out/test_{int(t*10):04d}.png')
    else:
        main()
