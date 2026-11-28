"""Blocky Minecraft-style character renderer (independently authored)."""
import math
import numpy as np
from PIL import Image, ImageDraw
import gfx

def _grad_box(w, h, color, seed=0, shade_top=1.0, shade_bot=0.72):
    c = np.array(color, np.float32)
    grad = np.linspace(shade_top, shade_bot, max(int(h), 1))[:, None, None]
    arr = c[None, None, :] * np.ones((1, int(w), 1)) * grad
    # slight horizontal falloff for roundness
    xr = np.linspace(1.0, 0.9, int(w))[None, :, None]
    arr = arr * xr
    img = np.clip(arr, 0, 255).astype(np.uint8)
    out = Image.new("RGBA", (int(w), int(h)))
    out.paste(Image.fromarray(img, "RGB"), (0, 0))
    return out

def _outline(im, color=(0, 0, 0, 90), width=2):
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, im.width - 1, im.height - 1], outline=color, width=width)

def _part(w, h, color, seed=0):
    im = _grad_box(w, h, color, seed)
    _outline(im)
    return im

def _rot(im, angle):
    return im.rotate(angle, expand=True, resample=Image.BICUBIC, center=(im.width / 2, 0))

def draw_mc(base: Image.Image, x, ground_y, h, p):
    """Draw a blocky character. p keys:
    head, face, torso, arms, legs, hat(optional color), walk (rad phase), arm_ang (rad, absolute swing),
    crouch 0..1, lie 0..1, flash 0..1 (white), red 0..1, facing 'front'/'away',
    sword 'right'|'left'|None, sword_kind str, crown bool, item 'goldenapple'|None
    """
    S = h / 32.0  # one voxel = S px
    bob = math.sin(p.get("walk_phase", 0.0) * 2) * 1.4 * S if p.get("walk_phase") is not None else 0
    crouch = p.get("crouch", 0.0)
    lie = p.get("lie", 0.0)
    flash = p.get("flash", 0.0)
    red = p.get("red", 0.0)

    leg_w, leg_h = 4 * S, 12 * S
    tor_w, tor_h = 8 * S, 12 * S
    arm_w, arm_h = 4 * S, 12 * S
    head_s = 8 * S

    squash = 1.0 - 0.18 * crouch
    hip_y = ground_y - leg_h * squash - bob * (1 - crouch * 0.5)
    if lie > 0:
        hip_y = ground_y - 6 * S

    walk = p.get("walk_phase", None)
    leg_swing = math.sin(walk) * 0.55 if walk is not None else 0.12
    arm_swing = math.sin(walk + math.pi) * 0.5 if walk is not None else -0.1
    arm_ang = p.get("arm_ang", None)          # absolute raise for right arm (radians, negative = forward/up)
    lean = p.get("lean", 0.0) + crouch * 0.35

    def blend_flash(im):
        if flash <= 0 and red <= 0:
            return im
        arr = np.array(im).astype(np.float32)
        if flash > 0:
            arr[:, :, :3] = arr[:, :, :3] * (1 - flash) + 255 * flash
        if red > 0:
            arr[:, :, :3] = arr[:, :, :3] * (1 - red) + np.array([255, 60, 60], np.float32) * red
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    parts = []  # (img, px, py) pasted later, far-to-near order

    # ---------- legs ----------
    for side, sgn in (("L", -1), ("R", 1)):
        ang = -leg_swing * sgn
        leg = _part(leg_w, leg_h, p["legs"], seed=hash((side, str(p["legs"]))) % 9999)
        leg = blend_flash(leg).rotate(math.degrees(ang), expand=True, resample=Image.BICUBIC,
                                       center=(leg_w / 2, 0))
        lx = x + sgn * 2 * S - leg.width / 2
        parts.append((leg, lx, hip_y))

    if lie > 0:
        # rotate whole draw sideways: handled by drawing into temp canvas later
        pass

    # ---------- torso ----------
    tor = _part(tor_w, tor_h, p["torso"], seed=7)
    # torso details
    dr = ImageDraw.Draw(tor)
    kind = p.get("torso_kind", "plain")
    if kind == "suit":
        dr.polygon([(tor_w*0.36, 0), (tor_w*0.64, 0), (tor_w*0.56, tor_h*0.42), (tor_w*0.5, tor_h*0.52), (tor_w*0.44, tor_h*0.42)], fill=(232, 232, 236, 255))
        dr.polygon([(tor_w*0.46, tor_h*0.06), (tor_w*0.54, tor_h*0.06), (tor_w*0.52, tor_h*0.72), (tor_w*0.48, tor_h*0.72)], fill=(164, 44, 44, 255))
        dr.polygon([(tor_w*0.5, tor_h*0.06), (tor_w*0.56, tor_h*0.12), (tor_w*0.52, tor_h*0.2), (tor_w*0.44, tor_h*0.12)], fill=(120, 26, 26, 255))
    elif kind == "robe":
        dr.rectangle([tor_w*0.42, 0, tor_w*0.58, tor_h], fill=(150, 30, 34, 255))
        dr.rectangle([tor_w*0.46, 0, tor_w*0.54, tor_h], fill=(200, 60, 60, 255))
        dr.rectangle([0, tor_h*0.75, tor_w, tor_h*0.85], fill=(200, 200, 205, 255))
    elif kind == "checker":
        cell = tor_w / 4
        for gy in range(4):
            for gx in range(4):
                if (gx + gy) % 2 == 0:
                    dr.rectangle([gx*cell, gy*cell, (gx+1)*cell, (gy+1)*cell], fill=(52, 52, 58, 255))
        dr.rectangle([0, 0, tor_w, tor_h*0.18], fill=(230, 200, 60, 255))
        for gx in range(4):
            dr.rectangle([gx*cell + cell/3, tor_h*0.02, (gx+1)*cell - cell/3, tor_h*0.16], fill=(30, 30, 34, 255) if gx % 2 == 0 else (230, 200, 60, 255))
    tor = blend_flash(tor)
    if abs(lean) > 0.01:
        tor = tor.rotate(math.degrees(lean), expand=True, resample=Image.BICUBIC, center=(tor_w / 2, tor_h))
    tor_y = hip_y - tor.height + 2 * S
    parts.append((tor, x - tor.width / 2, tor_y))
    shoulder_y = tor_y + tor.height * 0.16

    # ---------- arms ----------
    for side, sgn in (("L", -1), ("R", 1)):
        if side == "R" and arm_ang is not None:
            ang = arm_ang
        else:
            ang = arm_swing * (1 if side == "L" else -1) if walk is not None else 0.12 * sgn
        arm = _part(arm_w, arm_h, p["arms"], seed=hash((side, str(p["arms"]))) % 9999)
        # sleeve stripe for suit
        if p.get("torso_kind") == "suit" and side == "L":
            drr = ImageDraw.Draw(arm)
            drr.rectangle([0, arm_h*0.78, arm_w, arm_h], fill=(235, 235, 238, 255))
        if p.get("torso_kind") == "checker":
            drr = ImageDraw.Draw(arm)
            for yy in range(0, int(arm_h), int(arm_h/5)):
                if (yy // max(int(arm_h/5),1)) % 2 == 0:
                    drr.rectangle([0, yy, arm_w, yy + arm_h/6.2], fill=(58, 58, 66, 110))
        arm = blend_flash(arm)
        arm = arm.rotate(math.degrees(ang), expand=True, resample=Image.BICUBIC, center=(arm_w / 2, 0))
        ax = x + sgn * (tor_w / 2 + arm_w / 2 - 0.6 * S) - arm.width / 2
        parts.append((arm, ax, shoulder_y - arm.height * 0.25))

    # ---------- head ----------
    head = _part(head_s, head_s, p["head"], seed=11)
    drh = ImageDraw.Draw(head)
    face = p.get("face", "plain")
    facing = p.get("facing", "front")
    if facing == "front":
        if face == "techno":
            drh.rectangle([0, 0, head_s, head_s*0.42], fill=(52, 62, 74, 255))          # hair
            drh.rectangle([head_s*0.14, head_s*0.44, head_s*0.38, head_s*0.56], fill=(16, 18, 22, 255))
            drh.rectangle([head_s*0.62, head_s*0.44, head_s*0.86, head_s*0.56], fill=(16, 18, 22, 255))
            drh.rectangle([head_s*0.3, head_s*0.72, head_s*0.7, head_s*0.78], fill=(16, 18, 22, 255))
        elif face == "scarf":
            drh.rectangle([0, 0, head_s, head_s*0.45], fill=(178, 30, 36, 255))          # red cap
            drh.rectangle([head_s*0.14, head_s*0.5, head_s*0.34, head_s*0.62], fill=(18, 18, 22, 255))
            drh.rectangle([head_s*0.66, head_s*0.5, head_s*0.86, head_s*0.62], fill=(18, 18, 22, 255))
        elif face == "astro":
            drh.rectangle([head_s*0.13, head_s*0.3, head_s*0.87, head_s*0.74], fill=(24, 27, 34, 255))  # visor
            drh.polygon([(head_s*0.22, head_s*0.36), (head_s*0.45, head_s*0.36), (head_s*0.3, head_s*0.66), (head_s*0.18, head_s*0.66)], fill=(70, 78, 92, 255))
        elif face == "purple":
            for i in range(5):  # yellow crown spikes
                cx = head_s * (0.08 + i * 0.21)
                drh.polygon([(cx, head_s*0.16), (cx + head_s*0.07, 0), (cx + head_s*0.14, head_s*0.16)], fill=(250, 214, 64, 255))
            drh.rectangle([0, 0, head_s, head_s*0.14], fill=(250, 214, 64, 255))
            drh.polygon([(head_s*0.14, head_s*0.44), (head_s*0.36, head_s*0.38), (head_s*0.36, head_s*0.56), (head_s*0.14, head_s*0.52)], fill=(255, 226, 60, 255))
            drh.polygon([(head_s*0.64, head_s*0.38), (head_s*0.86, head_s*0.44), (head_s*0.86, head_s*0.52), (head_s*0.64, head_s*0.56)], fill=(255, 226, 60, 255))
            drh.rectangle([head_s*0.3, head_s*0.74, head_s*0.38, head_s*0.86], fill=(240, 240, 244, 255))
            drh.rectangle([head_s*0.62, head_s*0.74, head_s*0.7, head_s*0.86], fill=(240, 240, 244, 255))
        elif face == "black":
            drh.polygon([(head_s*0.13, head_s*0.42), (head_s*0.38, head_s*0.36), (head_s*0.36, head_s*0.52), (head_s*0.14, head_s*0.53)], fill=(235, 235, 240, 255))
            drh.polygon([(head_s*0.62, head_s*0.36), (head_s*0.87, head_s*0.42), (head_s*0.86, head_s*0.53), (head_s*0.64, head_s*0.52)], fill=(235, 235, 240, 255))
        elif face == "connection":
            drh.rectangle([0, 0, head_s, head_s*0.34], fill=(110, 232, 235, 255))
            drh.rectangle([head_s*0.16, head_s*0.46, head_s*0.36, head_s*0.6], fill=(30, 34, 40, 255))
            drh.rectangle([head_s*0.64, head_s*0.46, head_s*0.84, head_s*0.6], fill=(30, 34, 40, 255))
        elif face == "redman":
            drh.rectangle([0, 0, head_s, head_s*0.5], fill=(22, 16, 18, 255))
            drh.polygon([(head_s*0.14, head_s*0.5), (head_s*0.36, head_s*0.44), (head_s*0.36, head_s*0.58), (head_s*0.14, head_s*0.58)], fill=(220, 50, 55, 255))
            drh.polygon([(head_s*0.64, head_s*0.44), (head_s*0.86, head_s*0.5), (head_s*0.86, head_s*0.58), (head_s*0.64, head_s*0.58)], fill=(220, 50, 55, 255))
        elif face == "blonde":
            drh.rectangle([0, 0, head_s, head_s*0.32], fill=(226, 196, 90, 255))
            drh.rectangle([head_s*0.15, head_s*0.44, head_s*0.35, head_s*0.58], fill=(26, 26, 30, 255))
            drh.rectangle([head_s*0.65, head_s*0.44, head_s*0.85, head_s*0.58], fill=(26, 26, 30, 255))
        elif face == "harvester":
            drh.rectangle([0, 0, head_s, head_s*0.3], fill=(232, 200, 70, 255))
            drh.rectangle([head_s*0.15, head_s*0.42, head_s*0.85, head_s*0.58], fill=(26, 26, 30, 255))
        elif face == "elder":
            drh.rectangle([0, 0, head_s, head_s*0.3], fill=(234, 234, 238, 255))
            drh.rectangle([head_s*0.15, head_s*0.4, head_s*0.35, head_s*0.56], fill=(30, 30, 34, 255))
            drh.rectangle([head_s*0.65, head_s*0.4, head_s*0.85, head_s*0.56], fill=(30, 30, 34, 255))
            drh.rectangle([head_s*0.28, head_s*0.66, head_s*0.72, head_s*0.92], fill=(234, 234, 238, 255))  # beard
        elif face == "chazaa":
            drh.rectangle([0, 0, head_s, head_s*0.35], fill=(18, 18, 24, 255))
            drh.rectangle([head_s*0.16, head_s*0.45, head_s*0.36, head_s*0.57], fill=(70, 230, 240, 255))
            drh.rectangle([head_s*0.64, head_s*0.45, head_s*0.84, head_s*0.57], fill=(70, 230, 240, 255))
    else:
        if face in ("scarf", "techno"):
            drh.rectangle([0, 0, head_s, head_s*0.45], fill=(178, 30, 36, 255) if face == "scarf" else (52, 62, 74, 255))
    head = blend_flash(head)
    if abs(lean) > 0.01:
        head = head.rotate(math.degrees(lean * 1.4), expand=True, resample=Image.BICUBIC, center=(head_s / 2, head_s))
    head_y = tor_y - head.height + 1.5 * S
    parts.append((head, x - head.width / 2, head_y))

    # crown for purple after hit
    if p.get("crown"):
        dr2 = ImageDraw.Draw(base)
        cw = head_s * 0.9
        cy0 = head_y - 0.5 * S
        base_x = x - cw / 2
        dr2.rectangle([base_x, cy0 - 2.6*S, base_x + cw, cy0], fill=(245, 215, 80))
        for i in range(4):
            sx = base_x + i * (cw / 4) + cw / 16
            dr2.polygon([(sx, cy0 - 2.6*S), (sx + cw/8, cy0 - 4.6*S), (sx + cw/4, cy0 - 2.6*S)], fill=(245, 215, 80))

    # ---------- items ----------
    if p.get("sword"):
        kind = p.get("sword_kind", "iron")
        draw_sword(base, x + (tor_w/2 + arm_w/2) * 1.02, shoulder_y + arm_h*0.62, h*0.42, p.get("sword_ang", -35), kind)
    if p.get("item") == "goldenapple":
        draw_golden_apple(base, x + tor_w/2 + arm_w/2, shoulder_y + arm_h*0.55, S*2.6)

    if lie > 0:
        # compose to temp canvas then lay flat
        tw, th = int(h * 2.4), int(h * 1.5)
        tmp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        for im, px, py in parts:
            rel_x = px - x + tw * 0.42
            rel_y = py - hip_y + th * 0.35
            tmp.paste(im, (int(rel_x), int(rel_y)), im)
        tmp = tmp.rotate(90, expand=True, resample=Image.BICUBIC)
        base.paste(tmp, (int(x - tmp.width / 2), int(ground_y - tmp.height * 0.45)), tmp)
        return

    for im, px, py in parts:
        base.paste(im, (int(px), int(py)), im)


def draw_sword(base, x, y, length, angle_deg, kind="iron"):
    L = length
    im = Image.new("RGBA", (int(L*1.4), int(L*1.4)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    if kind == "iron":
        blade, hilt, grip = (205, 209, 216, 255), (120, 84, 40, 255), (60, 42, 24, 255)
        edge = (245, 247, 250, 255)
    elif kind == "gold":
        blade, hilt, grip = (245, 220, 90, 255), (196, 150, 44, 255), (90, 66, 20, 255)
        edge = (255, 244, 170, 255)
    elif kind == "legend":  # pink ornate
        blade, hilt, grip = (238, 160, 210, 255), (250, 230, 150, 255), (120, 60, 120, 255)
        edge = (255, 235, 245, 255)
    else:
        blade, hilt, grip = (190, 240, 235, 255), (90, 160, 165, 255), (40, 70, 80, 255)
        edge = (230, 255, 252, 255)
    cx, cy = im.width/2, im.height*0.72
    bw = L*0.16
    # blade
    dr.polygon([(cx-bw/2, cy), (cx-bw/2, cy-L*0.62), (cx, cy-L*0.82), (cx+bw/2, cy-L*0.62), (cx+bw/2, cy)], fill=blade)
    dr.polygon([(cx-bw*0.16, cy), (cx-bw*0.16, cy-L*0.66), (cx, cy-L*0.8)], fill=edge)
    # fuller line
    dr.line([(cx, cy-L*0.06), (cx, cy-L*0.58)], fill=tuple(int(v*0.72) for v in blade[:3]) + (255,), width=max(2, int(L*0.02)))
    # crossguard
    dr.rectangle([cx-L*0.22, cy, cx+L*0.22, cy+L*0.07], fill=hilt)
    # grip + pommel
    dr.rectangle([cx-L*0.05, cy+L*0.07, cx+L*0.05, cy+L*0.28], fill=grip)
    dr.rectangle([cx-L*0.08, cy+L*0.28, cx+L*0.08, cy+L*0.35], fill=hilt)
    im = im.rotate(angle_deg, expand=False, resample=Image.BICUBIC, center=(cx, cy))
    base.paste(im, (int(x - cx), int(y - cy)), im)


def draw_golden_apple(base, x, y, s):
    im = Image.new("RGBA", (int(s*3), int(s*3)), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx, cy = im.width/2, im.height/2 + s*0.2
    dr.ellipse([cx-s, cy-s*0.75, cx+s, cy+s], fill=(247, 208, 74, 255), outline=(150, 110, 20, 255), width=3)
    dr.ellipse([cx-s*0.55, cy-s*0.55, cx-s*0.1, cy+s*0.1], fill=(255, 246, 170, 255))
    dr.rectangle([cx-s*0.12, cy-s*1.35, cx+s*0.12, cy-s*0.7], fill=(120, 84, 40, 255))
    base.paste(im, (int(x - im.width/2), int(y - im.height/2)), im)


def draw_diamond_sword_fp(base, seed=3):
    """Big first-person diamond sword in bottom-right corner."""
    im = Image.new("RGBA", (760, 760), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # blade built from pixel blocks
    blade = [(560,180),(600,220),(600,290),(430,460),(380,510),(330,460),(200,330),(150,380),(100,330),(130,300),(450,480),(560,370),(640,290),(700,220),(660,180)]
    # simpler: draw rotated sword via polygon
    im = Image.new("RGBA", (760, 760), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.polygon([(700,90),(740,130),(470,400),(430,360)], fill=(62, 224, 226, 255))
    dr.polygon([(700,90),(740,130),(610,260)], fill=(160, 250, 250, 255))
    dr.polygon([(470,400),(560,310),(600,350),(510,440)], fill=(40, 150, 160, 255))
    dr.polygon([(360,430),(560,230),(600,270),(400,470)], fill=(40, 150, 160, 255))   # guard diag
    dr.polygon([(180,610),(430,360),(450,380),(200,630)], fill=(40, 40, 50, 255))     # grip
    dr.polygon([(120,690),(400,410),(430,440),(150,720)], fill=(62, 224, 226, 255))
    dr.polygon([(120,690),(400,410),(350,360),(150,640)], fill=(160, 250, 250, 255))
    base.paste(im, (1250, 380), im)
