"""Shared procedural-drawing helpers for the Benchmark video reconstruction.

Everything here is generated from scratch with numpy/PIL - no reference pixels.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(size, mono=False, bold=True):
    if mono: return ImageFont.truetype(FONT_MONO, size)
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)

def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(top, np.float32)[None, None, :]
    bot = np.array(bottom, np.float32)[None, None, :]
    arr = top + (bot - top) * t
    arr = np.repeat(arr, w, axis=1)
    return arr.astype(np.uint8)

def radial_glow(w, h, cx, cy, radius, color, peak=1.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    fall = np.clip(1 - d, 0, 1) ** 2 * peak
    out = np.zeros((h, w, 3), np.float32)
    out[:] = np.array(color, np.float32) * fall[..., None]
    return out

_noise_cache = {}
def noise_tile(seed, size=256, amp=18, base=0):
    key = (seed, size, amp, base)
    if key in _noise_cache: return _noise_cache[key]
    rng = np.random.default_rng(seed)
    t = (base + rng.normal(0, amp, (size, size))).astype(np.int16)
    _noise_cache[key] = t
    return t

def speckle_region(img, x0, y0, x1, y1, seed, amp=16):
    """Add deterministic luminance speckle to a rectangular region of an RGB uint8 image."""
    x0, y0, x1, y1 = int(max(0, x0)), int(max(0, y0)), int(min(W, x1)), int(min(H, y1))
    if x1 <= x0 or y1 <= y0: return
    t = noise_tile(seed, 256, amp)
    rep_y = (y1 - y0) // 256 + 1
    rep_x = (x1 - x0) // 256 + 1
    full = np.tile(t, (rep_y, rep_x))[: y1 - y0, : x1 - x0].astype(np.int16)
    region = img[y0:y1, x0:x1].astype(np.int16)
    img[y0:y1, x0:x1] = np.clip(region + full[..., None], 0, 255).astype(np.uint8)

def text_outline(draw, xy, text, fnt, fill=(255, 255, 255), outline=(0, 0, 0), ow=3, anchor=None):
    x, y = xy
    for dx in range(-ow, ow + 1, max(1, ow // 2)):
        for dy in range(-ow, ow + 1, max(1, ow // 2)):
            if dx or dy:
                draw.text((x + dx, y + dy), text, font=fnt, fill=outline, anchor=anchor)
    draw.text((x, y), text, font=fnt, fill=fill, anchor=anchor)

def wrap_text(draw, text, fnt, max_width):
    words = text.split()
    lines, cur = [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if draw.textlength(trial, font=fnt) <= max_width:
            cur = trial
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    return lines

def draw_subtitle(img_pil, text, max_width=1500, box_y=884, fontsize=46, pad_x=26, line_gap=6):
    if not text: return
    d = ImageDraw.Draw(img_pil, "RGBA")
    fnt = font(fontsize)
    lines = wrap_text(d, text, fnt, max_width)
    asc, desc = fnt.getmetrics()
    lh = asc + desc + line_gap
    text_w = max(d.textlength(l, font=fnt) for l in lines)
    box_w = int(text_w) + 2 * pad_x
    box_h = lh * len(lines) + 2 * 14
    x0 = (W - box_w) // 2
    d.rectangle([x0, box_y, x0 + box_w, box_y + box_h], fill=(0, 0, 0, 165))
    ty = box_y + 14
    for l in lines:
        tw = d.textlength(l, font=fnt)
        d.text(((W - tw) / 2, ty), l, font=fnt, fill=(255, 255, 255))
        ty += lh

def vignette(arr, strength=0.32):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2, H / 2
    d = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
    f = 1 - strength * np.clip(d - 0.55, 0, None) ** 1.6
    return (arr.astype(np.float32) * f[..., None]).clip(0, 255).astype(np.uint8)

def add_grain(arr, seed, amp=3):
    rng = np.random.default_rng(seed)
    g = rng.normal(0, amp, arr.shape[:2]).astype(np.int16)[..., None]
    return np.clip(arr.astype(np.int16) + g, 0, 255).astype(np.uint8)

def cloud_blob(draw, x, y, s, color=(255, 255, 255, 235)):
    """Blocky Minecraft-ish cloud: flat-bottomed cluster of rounded boxes."""
    draw.rounded_rectangle([x, y, x + 180 * s, y + 34 * s], radius=10 * s, fill=color)
    draw.rounded_rectangle([x + 34 * s, y - 22 * s, x + 120 * s, y + 8 * s], radius=9 * s, fill=color)
    draw.rounded_rectangle([x + 118 * s, y - 8 * s, x + 170 * s, y + 8 * s], radius=8 * s, fill=color)

def spruce(draw, x, base_y, h, tint=(36, 74, 44)):
    """Layered blocky spruce. x = center, base_y = trunk bottom."""
    trunk_h = h * 0.30
    tw = max(4, int(h * 0.075))
    draw.rectangle([x - tw / 2, base_y - trunk_h, x + tw / 2, base_y], fill=(74, 52, 32))
    layers = 5
    for i in range(layers):
        f = i / (layers - 1)
        lw = h * (0.46 - 0.36 * f)
        ly = base_y - trunk_h - h * 0.10 - f * (h - trunk_h - h * 0.06)
        lh = h * 0.16
        shade = 1 - 0.35 * f
        col = tuple(int(c * shade) for c in tint)
        draw.polygon([(x - lw / 2, ly), (x + lw / 2, ly), (x + lw * 0.28, ly - lh), (x - lw * 0.28, ly - lh)], fill=col)

def oak(draw, x, base_y, h):
    trunk_h = h * 0.38
    tw = max(4, int(h * 0.10))
    draw.rectangle([x - tw / 2, base_y - trunk_h, x + tw / 2, base_y], fill=(80, 58, 34))
    r = h * 0.34
    for dx, dy, rr in [(0, 0, r), (-r * 0.55, r * 0.28, r * 0.7), (r * 0.55, r * 0.28, r * 0.7)]:
        draw.rounded_rectangle([x + dx - rr, base_y - trunk_h - r * 0.6 + dy - rr,
                                x + dx + rr, base_y - trunk_h - r * 0.6 + dy + rr],
                               radius=rr * 0.45, fill=(52, 96, 40))

def draw_char(draw, cx, bottom_y, h, cfg, frame=0, phase=None):
    """Blocky humanoid. cfg keys: skin, shirt, pants, cap, hair, crown, shirt_checker, pants_checker,
    arm_swing (rad), pose ('idle'|'walk'|'run'|'swing'|'fall'|'stand'), flip (bool)."""
    pose = cfg.get("pose", "idle")
    flip = cfg.get("flip", False)
    if phase is None:
        phase = frame * (0.28 if pose == "run" else 0.14 if pose == "walk" else 0.0)
    head_h, torso_h, leg_h = h * 0.26, h * 0.345, h * 0.395
    head_w, torso_w = h * 0.255, h * 0.30
    leg_w, arm_w = h * 0.115, h * 0.095
    depth = h * 0.055

    skin = cfg.get("skin", (188, 148, 106))
    shirt = cfg.get("shirt", (60, 80, 160))
    pants = cfg.get("pants", (70, 60, 50))
    cap = cfg.get("cap")          # color or None
    hair = cfg.get("hair")
    crown = cfg.get("crown", False)

    def shade(col, f): return tuple(int(np.clip(c * f, 0, 255)) for c in col)

    leg_swing = math.sin(phase) * (0.5 if pose in ("walk", "run") else 0.0)
    if pose == "fall":
        leg_swing = 0.45
    if pose == "swing":
        arm_swing = -1.6 + math.sin(frame * 0.35) * 0.45
    else:
        arm_swing = cfg.get("arm_swing", math.sin(phase) * 0.4)

    hip_y = bottom_y - leg_h
    torso_y = hip_y - torso_h
    head_y = torso_y - head_h

    # legs (two, with walk swing as vertical offset + inward tilt)
    for side in (-1, 1):
        lx = cx + side * torso_w * 0.26
        lift = max(0, math.sin(phase + (0 if side == 1 else math.pi))) * (leg_h * 0.28 if pose in ("walk", "run") else 0)
        shade_f = 0.88 if side == 1 else 1.0
        col = shade(pants, shade_f)
        y1 = bottom_y - lift
        draw.rectangle([lx - leg_w / 2, hip_y, lx + leg_w / 2, y1], fill=col)
        draw.polygon([(lx + leg_w / 2, hip_y), (lx + leg_w / 2 + depth * 0.7, hip_y - depth * 0.5),
                      (lx + leg_w / 2 + depth * 0.7, y1 - depth * 0.5), (lx + leg_w / 2, y1)],
                     fill=shade(pants, 0.55 * shade_f))
        # checkered pattern
        if cfg.get("pants_checker"):
            rng = np.random.default_rng(11)
            for i in range(6):
                for j in range(6):
                    if (i + j) % 2 == 0:
                        py = hip_y + i * (leg_h / 6)
                        px = lx - leg_w / 2 + j * (leg_w / 6)
                        draw.rectangle([px, py, px + leg_w / 6, min(py + leg_h / 6, y1)], fill=shade((120, 20, 20), shade_f))

    # arms
    for side in (-1, 1):
        ax = cx + side * (torso_w / 2 + arm_w / 2 - 1)
        swing = arm_swing * side
        ay_top = torso_y + h * 0.02
        ay_bot = ay_top + torso_h * 0.92
        dx = math.sin(swing) * h * 0.10 * side
        col = shade(shirt, 0.85 if side == 1 else 1.0) if False else shade(shirt, 0.9 if side == 1 else 1.0)
        draw.polygon([(ax - arm_w / 2, ay_top), (ax + arm_w / 2, ay_top),
                      (ax + arm_w / 2 + dx, ay_bot), (ax - arm_w / 2 + dx, ay_bot)], fill=col)
        # hand
        draw.rectangle([ax - arm_w / 2 + dx - 1, ay_bot, ax + arm_w / 2 + dx + 1, ay_bot + h * 0.075], fill=shade(skin, 0.95 if side == 1 else 1.1))

    # torso
    draw.rectangle([cx - torso_w / 2, torso_y, cx + torso_w / 2, hip_y], fill=shirt)
    draw.polygon([(cx + torso_w / 2, torso_y), (cx + torso_w / 2 + depth, torso_y - depth * 0.6),
                  (cx + torso_w / 2 + depth, hip_y - depth * 0.6), (cx + torso_w / 2, hip_y)],
                 fill=shade(shirt, 0.6))
    draw.polygon([(cx - torso_w / 2, torso_y), (cx + torso_w / 2, torso_y),
                  (cx + torso_w / 2 + depth, torso_y - depth * 0.6), (cx - torso_w / 2 + depth, torso_y - depth * 0.6)],
                 fill=shade(shirt, 1.18))
    if cfg.get("shirt_checker"):
        n = 7
        for i in range(n):
            for j in range(n):
                if (i + j) % 2 == 0:
                    px = cx - torso_w / 2 + j * (torso_w / n)
                    py = torso_y + i * (torso_h / n)
                    draw.rectangle([px, py, px + torso_w / n, py + torso_h / n], fill=shade((120, 24, 24), 1.0))

    # head
    skin_lite, skin_dark = shade(skin, 1.15), shade(skin, 0.75)
    draw.rectangle([cx - head_w / 2, head_y, cx + head_w / 2, head_y + head_h], fill=skin)
    draw.polygon([(cx + head_w / 2, head_y), (cx + head_w / 2 + depth * 0.8, head_y - depth * 0.55),
                  (cx + head_w / 2 + depth * 0.8, head_y + head_h - depth * 0.55),
                  (cx + head_w / 2, head_y + head_h)], fill=skin_dark)
    draw.polygon([(cx - head_w / 2, head_y), (cx + head_w / 2, head_y),
                  (cx + head_w / 2 + depth * 0.8, head_y - depth * 0.55),
                  (cx - head_w / 2 + depth * 0.8, head_y - depth * 0.55)], fill=skin_lite)
    # face: eyes
    eye_y = head_y + head_h * 0.42
    eo = head_w * 0.19
    for side in (-1, 1):
        draw.rectangle([cx + side * eo - 3.4, eye_y - 3.4, cx + side * eo + 3.4, eye_y + 3.4], fill=(245, 245, 245))
        draw.rectangle([cx + side * eo - 1.8, eye_y - 1.8, cx + side * eo + 1.8, eye_y + 1.8], fill=(40, 40, 60))
    # cap / hair / crown
    if cap:
        draw.rectangle([cx - head_w / 2 - 1, head_y - 1, cx + head_w / 2 + 1, head_y + head_h * 0.30], fill=cap)
        draw.rectangle([cx - head_w * 0.30, head_y - head_h * 0.10, cx + head_w * 0.30, head_y + 1], fill=cap)
        rng = np.random.default_rng(7)
        if cfg.get("cap_noise"):
            for _ in range(50):
                px = cx - head_w / 2 + rng.random() * head_w
                py = head_y + rng.random() * head_h * 0.28
                draw.rectangle([px, py, px + 3, py + 3], fill=shade(cap, 0.7 + rng.random() * 0.6))
    elif hair:
        draw.rectangle([cx - head_w / 2 - 1, head_y - 1, cx + head_w / 2 + 1, head_y + head_h * 0.24], fill=hair)
        draw.rectangle([cx - head_w / 2 - 1, head_y + head_h * 0.1, cx - head_w / 2 + head_w * 0.22, head_y + head_h * 0.5], fill=hair)
        draw.rectangle([cx + head_w / 2 - head_w * 0.22, head_y + head_h * 0.1, cx + head_w / 2 + 1, head_y + head_h * 0.5], fill=hair)
    if crown:
        cw = head_w * 0.62
        cy0 = head_y - head_h * 0.02
        draw.rectangle([cx - cw / 2, cy0 - h * 0.065, cx + cw / 2, cy0], fill=(228, 188, 60))
        for i in range(3):
            px = cx - cw / 2 + (i + 0.5) * cw / 3
            draw.polygon([(px - cw * 0.09, cy0 - h * 0.065), (px + cw * 0.09, cy0 - h * 0.065), (px, cy0 - h * 0.115)], fill=(228, 188, 60))
    return (head_y, torso_y, hip_y, bottom_y)

def name_tag(draw, cx, y, text, size=30):
    fnt = font(size)
    tw = draw.textlength(text, font=fnt)
    text_outline(draw, (cx - tw / 2, y), text, fnt, fill=(255, 255, 255), outline=(20, 20, 20), ow=3)
