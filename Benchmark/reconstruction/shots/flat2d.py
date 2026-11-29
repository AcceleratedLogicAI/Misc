"""2D-composited segments: plank-wall wipe + flying arena map (746-916) and the Difficulty button (1248-1332).

Everything is drawn procedurally (numpy / OpenCV / PIL); no reference pixels are used.
"""
import math
import numpy as np
import cv2
from overlay import mcfont as F
from overlay import hud as H

W, H_ = 1920, 1080


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ plank wall
def plank_wall(seed=3, block=136, shift_x=0.0):
    """Oak-plank wall seen head-on, block size `block` px (16 texels per block)."""
    rng = np.random.default_rng(seed)
    nb_x, nb_y = W // block + 3, H_ // block + 3
    tex_h = nb_y * 16
    tex_w = nb_x * 16
    t = np.zeros((tex_h, tex_w, 3), np.float32)
    base = np.array([168, 112, 62], np.float32)
    dark = np.array([112, 72, 40], np.float32)
    for y in range(tex_h):
        band = y // 4
        off = (band * 7) % 16
        for x in range(tex_w):
            c = base * (1 + 0.07 * rng.normal()) * (1 + 0.04 * math.sin(band * 1.7))
            if y % 4 == 3 or ((x + off) % 16 == 0 and band % 2 == 0) or ((x + off) % 8 == 0 and band % 2 == 1):
                c = dark * (1 + 0.05 * rng.normal())
            t[y, x] = c
    img = cv2.resize(t, (tex_w * block // 16, tex_h * block // 16), interpolation=cv2.INTER_NEAREST)
    ox = int(shift_x) % block
    return np.clip(img[:H_, ox:ox + W], 0, 255)


# ------------------------------------------------------------------ parchment map
def _blobs(shape, n, rmin, rmax, rng, centers=None):
    m = np.zeros(shape, np.float32)
    h, w = shape
    for k in range(n):
        if centers is not None:
            cx, cy = centers[k]
        else:
            cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        for _ in range(12):
            r = rng.uniform(rmin, rmax)
            cv2.circle(m, (int(cx + rng.normal(0, rmax * 0.8)), int(cy + rng.normal(0, rmax * 0.5))), int(r), 1.0, -1)
    return m


def map_image(seed=7):
    """Top-down arena map (1500x900 RGBA, sRGB 0-255)."""
    rng = np.random.default_rng(seed)
    mw, mh = 1500, 900
    img = np.zeros((mh, mw, 3), np.float32)
    # forest: dark green speckle
    n = rng.random((mh // 6, mw // 6)).astype(np.float32)
    n = cv2.resize(n, (mw, mh), interpolation=cv2.INTER_NEAREST)
    fine = rng.random((mh, mw)).astype(np.float32)
    g = np.stack([40 + 30 * n + 20 * fine, 78 + 40 * n + 25 * fine, 22 + 18 * n + 10 * fine], -1)
    img[:] = g
    # snow regions (white with tree speckles)
    snow_c = [(200, 90), (520, 60), (1380, 80), (80, 300), (1180, 330), (1350, 600), (650, 720), (150, 780), (1080, 820), (1420, 820)]
    snow = _blobs((mh, mw), len(snow_c), 14, 38, rng, snow_c)
    snow = cv2.GaussianBlur(snow, (0, 0), 6)
    sn = (snow > 0.5).astype(np.float32) * (fine > 0.18)
    img = img * (1 - sn[..., None]) + np.array([232, 236, 236], np.float32) * sn[..., None]
    # lakes
    for (cx, cy, rx, ry) in [(1250, 330, 60, 25), (1430, 380, 30, 70), (1420, 760, 35, 60), (300, 760, 50, 20)]:
        cv2.ellipse(img, (cx, cy), (rx, ry), 20, 0, 360, (110, 160, 230), -1)
    # cornucopia plaza (centre)
    cx, cy = 760, 430
    cv2.ellipse(img, (cx, cy), (190, 120), 0, 0, 360, (88, 130, 60), -1)
    cv2.ellipse(img, (cx, cy), (110, 80), 0, 0, 360, (120, 116, 112), -1)
    for k in range(40):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 1)
        x, y = int(cx + 95 * r * math.cos(a)), int(cy + 65 * r * math.sin(a))
        cv2.rectangle(img, (x - 6, y - 6), (x + 6, y + 6), (70 + 30 * rng.random(), 55, 45), -1)
    # small structures
    for (x, y) in [(420, 450), (100, 420), (650, 640), (1100, 160)]:
        cv2.rectangle(img, (x - 22, y - 26), (x + 22, y + 26), (90, 90, 96), -1)
        cv2.rectangle(img, (x - 14, y - 18), (x + 14, y + 18), (60, 60, 66), -1)
    cv2.line(img, (442, 450), (570, 430), (200, 70, 50), 2)
    # parchment border (ragged)
    a = np.zeros((mh, mw), np.float32)
    border = 34
    pts_top = [(x, border // 2 + int(rng.integers(-8, 10))) for x in range(0, mw + 1, 30)]
    pts_bot = [(x, mh - border // 2 + int(rng.integers(-10, 8))) for x in range(mw, -1, -30)]
    poly = np.array(pts_top + [(mw - border // 2 + int(rng.integers(-8, 8)), y) for y in range(0, mh, 30)] + pts_bot +
                    [(border // 2 + int(rng.integers(-8, 8)), y) for y in range(mh, 0, -30)], np.int32)
    cv2.fillPoly(a, [poly], 1.0)
    inner = np.zeros((mh, mw), np.float32)
    ip = poly.copy().astype(np.float32)
    ip = (ip - [mw / 2, mh / 2]) * [(mw - 2 * border) / mw, (mh - 2 * border) / mh] + [mw / 2, mh / 2]
    cv2.fillPoly(inner, [ip.astype(np.int32)], 1.0)
    paper = np.array([214, 186, 140], np.float32) * (0.92 + 0.08 * fine[..., None])
    out = img * inner[..., None] + paper * (1 - inner[..., None])
    rgba = np.concatenate([out, a[..., None] * 255], -1)
    return rgba


LABELS = [("Home", 360, 210, 818), ("Castle", 1150, 180, 826), ("Cornucopia", 760, 330, 834), ("Tower", 690, 600, 842)]


def draw_label(c, text, x, y, scale=3, alpha=1.0):
    w = F.text_width(text, scale)
    H.blend_rect_over(c, x - w // 2 - 6, y - 4, x + w // 2 + 6, y + 9 * scale, (0.05, 0.05, 0.05), 0.85 * alpha)
    F.draw_text(c, x - w // 2, y - 2, text, (1, 1, 1), scale=scale, shadow=False, alpha=alpha)
    H.blend_rect_over(c, x - 4, y + 9 * scale, x + 4, y + 9 * scale + 18, (0.95, 0.95, 0.95), alpha)
    H.blend_rect_over(c, x - 4, y + 9 * scale + 18, x + 4, y + 9 * scale + 30, (0.1, 0.1, 0.1), alpha)


class MapSegment:
    start, end = 746, 916

    def __init__(self, prev_shot=None, next_shot=None):
        self.prev = prev_shot
        self.next = next_shot

    def prepare(self):
        self.bg = plank_wall()
        self.map = map_image()

    def map_frame(self, fi):
        img = self.bg.copy()
        if fi < 778:
            return img
        mw, mh = self.map.shape[1], self.map.shape[0]
        # final placement of the map (corners in screen space)
        fx0, fy0, fx1, fy1 = 196, 62, 1834, 980
        u = smooth((fi - 778) / 44.0)
        # fly-in: from the right, rotated, with a folded corner that opens
        ang = math.radians(-14 * (1 - u))
        sc = 0.75 + 0.25 * u
        cx = (fx0 + fx1) / 2 + 900 * (1 - u) ** 2 - 380 * (1 - u) * u * 0
        cy = (fy0 + fy1) / 2 + 40 * (1 - u)
        hw, hh = (fx1 - fx0) / 2 * sc, (fy1 - fy0) / 2 * sc
        corners = []
        for (sx, sy) in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            x, y = sx * hw, sy * hh
            corners.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
        src = np.float32([[0, 0], [mw, 0], [mw, mh], [0, mh]])
        M = cv2.getPerspectiveTransform(src, np.float32(corners))
        warped = cv2.warpPerspective(self.map, M, (W, H_), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        # folded top-right corner (paper back) while unfolding
        fold = 1 - smooth((fi - 790) / 30.0)
        if fold > 0.01:
            p1 = np.array(corners[1])
            p0 = np.array(corners[0])
            p2 = np.array(corners[2])
            a = p1 + (p0 - p1) * 0.33 * fold
            b = p1 + (p2 - p1) * 0.75 * fold
            tri = np.array([a, p1, b], np.float32)
            mask = np.zeros((H_, W), np.uint8)
            cv2.fillPoly(mask, [tri.astype(np.int32)], 1)
            warped[mask > 0, 3] = 0
            # reflected flap
            m = (a + b) / 2
            n = b - a
            n = np.array([-n[1], n[0]]) / (np.linalg.norm(n) + 1e-6)
            refl = p1 - 2 * np.dot(p1 - m, n) * n
            flap = np.array([a, refl, b], np.int32)
            fl = warped.copy() * 0
            cv2.fillPoly(fl, [flap], (222, 196, 150, 255))
            warped = np.where(fl[..., 3:4] > 0, fl, warped)
        # drop shadow
        sh = cv2.GaussianBlur(warped[..., 3], (0, 0), 14) / 255.0 * 0.45
        sh = np.roll(np.roll(sh, 14, 0), 10, 1)
        img = img * (1 - sh[..., None])
        a = warped[..., 3:4] / 255.0
        img = img * (1 - a) + warped[..., :3] * a
        # labels (pop in)
        c = H.canvas()
        any_l = False
        for (txt, mx, my, f0) in LABELS:
            if fi >= f0:
                al = smooth((fi - f0) / 5.0)
                p = M @ np.array([mx, my, 1.0])
                draw_label(c, txt, int(p[0] / p[2]), int(p[1] / p[2]) - 40, scale=3, alpha=al)
                any_l = True
        if any_l:
            la = c[..., 3:4]
            img = img * (1 - la) + c[..., :3] * 255 * la
        return img

    def render_frame(self, fi):
        if fi < 761:
            # plank wall slides down over the previous shot
            base = self.prev.render_frame(fi).astype(np.float32)
            u = smooth((fi - 746) / 15.0)
            off = int(-H_ + H_ * u)
            wall = self.bg
            out = base.copy()
            if off > -H_:
                out[:H_ + off] = wall[-off:] if off < 0 else wall
            return np.clip(out, 0, 255).astype(np.uint8)
        img = self.map_frame(fi)
        if fi >= 908:
            u = smooth((fi - 908) / 8.0)
            off = int(H_ * u)
            base = self.next.render_frame(fi).astype(np.float32)
            out = base.copy()
            if off < H_:
                out[:H_ - off] = img[off:]
            img = out
        return np.clip(img, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ Difficulty button
def difficulty_button(c, cx, cy, scale, hard=False, alpha=1.0):
    bw, bh = 1000 * scale, 212 * scale
    x0, y0 = cx - bw / 2, cy - bh / 2
    b = max(2, int(7 * scale))
    H.blend_rect_over(c, x0, y0, x0 + bw, y0 + bh, (0.0, 0.0, 0.0), alpha)
    H.blend_rect_over(c, x0 + b, y0 + b, x0 + bw - b, y0 + bh - b, (0.44, 0.44, 0.44), alpha)
    H.blend_rect_over(c, x0 + b, y0 + b, x0 + bw - b, y0 + 2.2 * b, (0.62, 0.62, 0.62), alpha)
    H.blend_rect_over(c, x0 + b, y0 + b, x0 + 2.2 * b, y0 + bh - b, (0.62, 0.62, 0.62), alpha)
    H.blend_rect_over(c, x0 + b, y0 + bh - 2.6 * b, x0 + bw - b, y0 + bh - b, (0.30, 0.30, 0.30), alpha)
    sc = max(1, int(round(10.5 * scale)))
    runs = [("Difficulty: ", (0.94, 0.94, 0.94)), ("Hardcore" if hard else "Easy", (0.92, 0.12, 0.12) if hard else (0.33, 1.0, 0.33))]
    txt = ''.join(t for t, _ in runs)
    w = F.text_width(txt, sc)
    F.draw_text(c, int(cx - w / 2), int(cy - 5.5 * sc), txt, runs, scale=sc, shadow=True, alpha=alpha)


class DifficultySegment:
    start, end = 1248, 1332

    def __init__(self, forest_shot, pov_shot):
        self.forest = forest_shot
        self.pov = pov_shot

    def prepare(self):
        pass

    def render_frame(self, fi):
        from overlay.youtube import cursor_layer, over
        src = self.forest if fi < 1294 else self.pov
        base = src.render_frame(fi)
        sig = 14.0 if fi < 1326 else 14.0 * (1 - smooth((fi - 1326) / 6.0))
        if sig > 0.3:
            base = cv2.GaussianBlur(base, (0, 0), sig)
        c = H.canvas()
        if fi < 1300:
            sc = 0.92 + 0.08 * smooth((fi - 1248) / 5.0)
            cx, cy = 960, 527
            if 1294 <= fi < 1300:
                sc = 0.92 + 0.12 * smooth((fi - 1294) / 6.0)
        else:
            sc = 1.04 + 0.08 * smooth((fi - 1300) / 26.0)
            cx, cy = 960, 527
        alpha = 1.0
        if fi >= 1326:
            k = smooth((fi - 1326) / 6.0)
            sc *= 1 - 0.85 * k
            alpha = 1 - k
        if alpha > 0.02:
            difficulty_button(c, cx, cy, sc, hard=fi >= 1294, alpha=alpha)
        out = over(base.copy(), H.to_rgba8(c))
        if fi < 1296:
            u = smooth((fi - 1262) / 30.0)
            x = 1500 + (1180 - 1500) * u
            y = 1032 + (560 - 1032) * u
            out = over(out, cursor_layer(x, y))
        return out
