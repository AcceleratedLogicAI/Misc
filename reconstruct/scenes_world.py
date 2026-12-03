"""High-level scene implementations for the reconstruction (all procedural)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from helpers import (W, H, vgrad, radial_glow, speckle_region, font, text_outline,
                     draw_char, name_tag, spruce, oak)
import scenes_outdoor as so

# ---------------------------------------------------------------- sky/world shared
def outdoor_frame(frame, pan_x=0.0, pan_y=0.0, bright=1.0):
    """Base sky+ground numpy image (no buildings) with camera shift pan_x in px."""
    arr = np.zeros((H, W, 3), np.uint8)
    img = so.sky_base(arr, sun=True, bright=bright)
    so.clouds(img, frame)
    so.ground(img, top_y=560, base=tuple(int(v * bright) for v in (69, 119, 46)))
    return img

def paste_shift(img, shift_x, shift_y):
    """Shift the whole canvas by (shift_x, shift_y) with edge fill from self."""
    if abs(shift_x) > 0.5 or abs(shift_y) > 0.5:
        img = img.transform(img.size, Image.AFFINE, (1, 0, -shift_x, 0, 1, -shift_y),
                            resample=Image.BILINEAR, fillcolor=(0, 0, 0))
    return img

# ---------------------------------------------------------------- scene 01: village open
def scene_open(frame):
    t = frame
    cam = min(1.0, t / 210.0)                    # slow push-in
    zoom = 1.0 + 0.13 * t / 100.0 if t <= 100 else 1.13
    img = outdoor_frame(frame, bright=1.0)
    d = ImageDraw.Draw(img, "RGBA")
    pan = math.sin(frame * 0.011) * 40 + (t * 0.35)
    # distant castle
    so.castle(d, 960 - pan * 0.35 + 150, 620, s=0.72, bright=0.82)
    # houses
    so.house(d, 260 - pan * 0.7, 640, 150, 150, bright=0.9)
    so.house(d, 1660 - pan * 0.7, 655, 165, 160, bright=0.9)
    so.house(d, 620 - pan * 0.55, 690, 120, 120, bright=0.85)
    # spruce forest mid
    for i, (x, h) in enumerate([(90, 150), (420, 190), (760, 165), (1230, 180), (1520, 200), (1820, 160)]):
        spruce(d, x - pan * 0.8, 640 + (i % 3) * 30, h)
    # path
    so.cobble_path(img, 700, 1080, 130, 460, cx=int(960 - pan * 0.4))
    d = ImageDraw.Draw(img, "RGBA")
    # two characters facing each other
    bob = math.sin(frame * 0.09) * 2
    draw_char(d, 800 - pan * 0.15, 940 + bob, 300,
              dict(skin=(190, 150, 110), shirt=(52, 56, 74), pants=(44, 40, 38),
                   hair=(70, 120, 210), pose="idle"), frame=frame)
    draw_char(d, 1130 - pan * 0.15, 940 - bob, 300,
              dict(skin=(205, 165, 120), shirt=(150, 30, 30), pants=(120, 30, 30),
                   shirt_checker=True, pants_checker=True, cap=(170, 30, 30), pose="idle", flip=True),
              frame=frame)
    return img

# ---------------------------------------------------------------- scene 02: duel
def scene_duel(frame):
    f = frame - 100
    shake = math.sin(f * 0.55) * (3 + (2 if 30 < f < 60 else 0))
    img = outdoor_frame(frame, bright=1.02)
    d = ImageDraw.Draw(img, "RGBA")
    pan = f * 0.5
    so.house(d, 350 - pan * 0.5, 700, 200, 210, bright=0.95)
    so.house(d, 1560 - pan * 0.5, 720, 210, 220, bright=0.95)
    for i, (x, h) in enumerate([(180, 210), (620, 250), (1300, 235), (1760, 205)]):
        spruce(d, x - pan * 0.75, 660, h)
    so.cobble_path(img, 730, 1080, 150, 520, cx=960 + int(shake))
    d = ImageDraw.Draw(img, "RGBA")
    bounce = abs(math.sin(f * 0.16)) * 14
    # white astronaut (left), purple rogue (right)
    draw_char(d, 700 + shake, 950 - bounce * 0.4, 330,
              dict(skin=(232, 230, 224), shirt=(238, 238, 232), pants=(210, 210, 204),
                   pose="swing"), frame=frame)
    draw_char(d, 1240 + shake, 950 - (abs(math.cos(f * 0.16)) * 14), 330,
              dict(skin=(150, 105, 190), shirt=(108, 58, 168), pants=(74, 40, 120),
                   hair=(40, 26, 66), pose="swing"), frame=frame + 12)
    if 40 <= f <= 62:  # hit flash
        a = int(180 * (1 - abs(f - 51) / 11))
        d.ellipse([960 - 90, 640 - 90, 960 + 90, 640 + 90], fill=(255, 244, 180, a))
    return img

# ---------------------------------------------------------------- scene 03: mid-air tree fight
def scene_treefight(frame):
    f = frame - 351
    img = outdoor_frame(frame, bright=0.9)
    d = ImageDraw.Draw(img, "RGBA")
    pan = f * 0.35
    # dense spruce forest
    rng = np.random.default_rng(3)
    trees = []
    for i in range(26):
        x = int((i * 173 + rng.integers(-60, 60)) % 2100) - 60 - int(pan * 0.6) % 240
        h = int(rng.integers(260, 520))
        base = 780 + int(rng.integers(-40, 80))
        trees.append((base, x, h))
    for base, x, h in sorted(trees):
        spruce(d, x, base, h, tint=(30, 66, 40))
    d = ImageDraw.Draw(img, "RGBA")
    rot_bob = math.sin(f * 0.12) * 18
    # two fighters mid-air
    draw_char(d, 830 + math.sin(f * 0.2) * 30, 480 + rot_bob, 240,
              dict(skin=(205, 165, 120), shirt=(150, 30, 30), pants=(120, 30, 30),
                   shirt_checker=True, cap=(170, 30, 30), pose="fall"), frame=frame)
    draw_char(d, 1080 - math.sin(f * 0.2) * 30, 420 - rot_bob, 240,
              dict(skin=(150, 105, 190), shirt=(108, 58, 168), pants=(74, 40, 120),
                   hair=(40, 26, 66), pose="fall"), frame=frame + 5)
    # axe in air
    ax_x, ax_y = 960 + math.sin(f * 0.3) * 60, 380 + math.cos(f * 0.24) * 50
    d.line([(ax_x - 22, ax_y + 22), (ax_x + 22, ax_y - 22)], fill=(110, 74, 40), width=9)
    d.rectangle([ax_x + 10, ax_y - 34, ax_x + 40, ax_y - 10], fill=(180, 180, 188))
    # falling leaf particles
    rng = np.random.default_rng(1234)
    for i in range(46):
        px = (rng.random() * W + f * (0.6 + rng.random())) % W
        py = (rng.random() * H * 0.7 + f * (1.1 + rng.random() * 1.4)) % H
        s = int(rng.integers(4, 10))
        d.rectangle([px, py, px + s, py + s], fill=(60 + int(rng.random() * 40), 120 + int(rng.random() * 50), 50))
    return img

# ---------------------------------------------------------------- scene 04: doorway
def scene_doorway(frame):
    f = frame - 477
    zoom = 1.0 + min(0.22, f / 86 * 0.22)
    img = outdoor_frame(frame, bright=0.82)
    d = ImageDraw.Draw(img, "RGBA")
    pan = 0.0
    so.house(d, 960, 1000, 780 * zoom, 700 * zoom, bright=0.78, roof=(34, 32, 30))
    d = ImageDraw.Draw(img, "RGBA")
    # dark doorway interior
    dw, dh = 150 * zoom, 300 * zoom
    d.rectangle([960 - dw / 2, 1000 - dh, 960 + dw / 2, 1000], fill=(14, 12, 10))
    # red-cap figure silhouette in doorway
    draw_char(d, 960, 1000, 240 * zoom,
              dict(skin=(205, 165, 120), shirt=(150, 30, 30), pants=(120, 30, 30),
                   shift_checker=True, shirt_checker=True, cap=(170, 30, 30), pose="idle"),
              frame=frame)
    # warm light spill
    glow = radial_glow(W, H, 960, 985, 320, (255, 190, 90), 0.30)
    arr = np.asarray(img).astype(np.float32) + glow
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    return img

# ---------------------------------------------------------------- scene 05: crown fight
def scene_crownfight(frame):
    f = frame - 563
    img = outdoor_frame(frame, bright=0.95)
    d = ImageDraw.Draw(img, "RGBA")
    pan = math.sin(f * 0.05) * 26
    so.house(d, 330 - pan * 0.6, 690, 190, 200, bright=0.9)
    so.house(d, 1620 - pan * 0.6, 710, 230, 240, bright=0.9)
    so.castle(d, 960 - pan * 0.3, 640, s=0.5, bright=0.85)
    for i, (x, h) in enumerate([(150, 230), (700, 260), (1230, 245), (1780, 225)]):
        spruce(d, x - pan * 0.8, 655, h)
    so.cobble_path(img, 720, 1080, 140, 500, cx=960)
    d = ImageDraw.Draw(img, "RGBA")
    sway = math.sin(f * 0.14) * 26
    # crowned white king (left) vs purple rogue (right)
    draw_char(d, 800 + sway, 960, 320,
              dict(skin=(228, 226, 220), shirt=(226, 226, 219), pants=(196, 196, 190),
                   crown=True, pose="swing", hair=(222, 210, 150)), frame=frame)
    draw_char(d, 1120 + sway, 960, 320,
              dict(skin=(150, 105, 190), shirt=(108, 58, 168), pants=(74, 40, 120),
                   hair=(40, 26, 66), pose="swing"), frame=frame + 15)
    # swords
    d.line([(880 + sway, 770), (960 + sway + 30, 700)], fill=(200, 200, 210), width=7)
    d.line([(1040 + sway, 770), (958 + sway - 30, 705)], fill=(200, 200, 210), width=7)
    return img

# ---------------------------------------------------------------- scene 06: difficulty screen
def scene_difficulty(frame):
    f = frame - 655
    f = max(0, min(f, 44))
    base = outdoor_frame(frame, bright=0.35)
    arr = np.asarray(base).astype(np.float32) * 0.32
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    a = int(255 * min(1.0, f / 8.0))
    fnt = font(64)
    pre, post = "Difficulty: ", "Hardcore"
    w1 = d.textlength(pre, font=fnt); w2 = d.textlength(post, font=fnt)
    x0 = 960 - (w1 + w2) / 2
    text_outline(d, (x0, 430), pre, fnt, fill=(235, 235, 235, a), outline=(0, 0, 0, a), ow=4, anchor="lm")
    text_outline(d, (x0 + w1, 430), post, fnt, fill=(235, 60, 60, a), outline=(0, 0, 0, a), ow=4, anchor="lm")
    text_outline(d, (960, 530), "Cancel", font(40), fill=(190, 190, 190, a), outline=(0, 0, 0, a), ow=3, anchor="mm")
    return img

# ---------------------------------------------------------------- scene 07: sword pedestal
def scene_sword(frame):
    f = frame - 920
    img = outdoor_frame(frame, bright=1.05)
    d = ImageDraw.Draw(img, "RGBA")
    sway = math.sin(frame * 0.045) * 9
    pan = sway
    # big timbered house behind
    so.house(d, 700 - pan * 0.5, 560, 300, 300, bright=1.0)
    # colonnade walls both sides
    so.colonnade(d, -40 - pan * 0.7, 640, 620, 150, bright=0.97)
    so.colonnade(d, 1340 - pan * 0.7, 645, 640, 150, bright=0.97)
    # tall spruce trees flanking
    for x, h in [(180, 300), (430, 330), (1490, 320), (1750, 300)]:
        spruce(d, x - pan * 0.75, 640, h)
    so.cobble_path(img, 640, 1080, 260, 900, cx=int(960 - pan * 0.3))
    d = ImageDraw.Draw(img, "RGBA")
    # pedestal + red-checkered character standing on it
    so.pedestal(d, 960 - pan * 0.18, 1010, s=1.15)
    bob = math.sin(frame * 0.07) * 2.5
    draw_char(d, 960 - pan * 0.18, 1010 - 100 + bob, 268,
              dict(skin=(214, 178, 128), shirt=(28, 28, 34), pants=(150, 30, 30),
                   shirt_checker=False, pants_checker=True,
                   cap=(178, 34, 34), pose="idle"), frame=frame)
    # blue sleeves + checkered face band approximated by cap_noise on a re-draw - keep simple
    name_tag(d, 960 - pan * 0.18, 380 + bob, "Sword4000", size=34)
    return img

# ---------------------------------------------------------------- scene 08: cornucopia wide
def scene_cornucopia(frame):
    f = frame - 1004
    p = min(1.0, f / 106.0)
    img = outdoor_frame(frame, bright=1.12)
    d = ImageDraw.Draw(img, "RGBA")
    pan = -140 + p * 300          # camera tracks rightward over the plaza
    # grand castle center
    so.castle(d, 930 - pan * 0.4, 762, s=0.72, bright=1.18)
    # timbered houses flanking
    so.house(d, 180 - pan * 0.62, 665, 210, 220, bright=1.1)
    so.house(d, 1620 - pan * 0.62, 670, 240, 230, bright=1.1)
    so.house(d, 1330 - pan * 0.52, 645, 130, 140, bright=1.0)
    # forests
    for x, h in [(60, 260), (420, 300), (700, 270), (1180, 310), (1500, 280), (1860, 260)]:
        spruce(d, x - pan * 0.82, 665, h)
    # plaza floor: ellipse stone
    d.ellipse([560 - pan * 0.35, 700, 1360 - pan * 0.35, 1090], fill=(124, 124, 122))
    so.colonnade(d, -30 - pan * 0.6, 745, 520, 120, bright=1.1)
    so.colonnade(d, 1420 - pan * 0.6, 745, 520, 120, bright=1.1)
    d = ImageDraw.Draw(img, "RGBA")
    # tiny players on pedestals bottom corners
    for px, col in [(340, (40, 120, 150)), (1610, (90, 70, 60)), (1420, (90, 40, 130))]:
        so.pedestal(d, px - pan * 0.25, 1075, s=0.32)
        draw_char(d, px - pan * 0.25, 1075 - 28, 66,
                  dict(skin=(200, 165, 125), shirt=col, pants=(60, 50, 44), pose="idle"), frame=frame)
    return img

# ---------------------------------------------------------------- scene 11: fp run through plaza
def scene_plaza_fp(frame, run=False):
    f = frame - 1110
    bob_a = 7.5 if run else 4.0
    bob = math.sin(frame * (0.42 if run else 0.24)) * bob_a
    sway = math.sin(frame * 0.13) * 14
    img = outdoor_frame(frame, bright=1.05)
    d = ImageDraw.Draw(img, "RGBA")
    # big plaza ahead: castle far center
    so.castle(d, 960 - sway * 0.25, 470, s=0.52, bright=1.02)
    # buildings left & right (close)
    so.house(d, 120 - sway, 830, 360, 420, bright=1.02)
    so.house(d, 1820 - sway, 830, 380, 430, bright=1.02)
    so.house(d, 480 - sway * 0.7, 640, 190, 220, bright=0.95)
    so.house(d, 1430 - sway * 0.7, 640, 200, 230, bright=0.95)
    # awnings (blue) like market stalls
    for ax in (330, 1590):
        ax2 = ax - sway
        d.polygon([(ax2 - 120, 700), (ax2 + 120, 700), (ax2 + 90, 610), (ax2 - 90, 610)], fill=(36, 60, 160))
        d.rectangle([ax2 - 100, 700, ax2 - 88, 830], fill=(80, 60, 40))
        d.rectangle([ax2 + 88, 700, ax2 + 100, 830], fill=(80, 60, 40))
    # colonnade far end
    so.colonnade(d, 640 - sway * 0.4, 520 + bob * 0.3, 640, 90, bright=1.0)
    # cobble road
    so.cobble_path(img, 560 + bob * 0.4, 1080, 330, 1150, cx=int(960 - sway * 0.2))
    d = ImageDraw.Draw(img, "RGBA")
    # a few villagers standing around
    draw_char(d, 620 - sway * 0.5, 760 + bob * 0.3, 120,
              dict(skin=(200, 165, 125), shirt=(70, 90, 140), pants=(60, 52, 40), pose="idle"), frame=frame)
    draw_char(d, 1330 - sway * 0.5, 770 + bob * 0.3, 120,
              dict(skin=(205, 170, 128), shirt=(120, 60, 150), pants=(70, 50, 40), pose="idle"), frame=frame + 3)
    return img
