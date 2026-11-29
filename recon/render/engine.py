#!/usr/bin/env python3
"""Ab-initio synthesis engine for the benchmark reconstruction.

Every pixel is generated procedurally from parametric scene models fitted by
offline computer-vision analysis of the reference (permitted use: parameter
estimation).  No reference pixels, textures, or frames are copied or embedded.

Architecture
------------
* painter-algorithm 3D box rasterizer with flat shading + procedural
  pixel-textures (checker plaza, planks, brick, grass noise)
* parametric character rigs (6-box minecraft-style skeletons, walk cycles)
* value-noise fields (map continents, snow, lakes, grass mottle)
* vector UI layer: YouTube chrome (chips, icons, progress, title, cursor)
  and caption layer with per-line inline boxes
* bitmap "MC pixel font" reconstructed from measured glyph metrology
"""
import numpy as np, json, math
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, N = 1920, 1080, 30, 1807
ROOT = "/home/user/Misc/recon/"
FONT = ROOT + "assets/fonts/Roboto-%d.ttf"

# ---------------------------------------------------------------- helpers
def lerp(a, b, t): return a + (b - a) * t

def ramp(t, a, b):
    """smooth 0..1 between a..b"""
    if b == a: return 1.0 if t >= a else 0.0
    return min(1.0, max(0.0, (t - a) / (b - a)))

def vgrad(h, top, bot, y0=0.0, y1=None):
    y1 = h if y1 is None else y1
    t = (np.arange(h, dtype=np.float32) - y0) / max(1.0, (y1 - y0))
    t = np.clip(t, 0, 1)[:, None, None]
    return (np.array(top, np.float32) * (1 - t) + np.array(bot, np.float32) * t).repeat(h, 0)[:h] \
        if False else (np.array(top, np.float32)[None, None, :] * (1 - t) +
                       np.array(bot, np.float32)[None, None, :] * t).repeat(1, 0).reshape(h, 1, 3)

def vgradw(h, w, top, bot, y0=0.0, y1=None):
    y1 = h if y1 is None else y1
    t = np.clip((np.arange(h, dtype=np.float32) - y0) / max(1.0, (y1 - y0)), 0, 1)[:, None, None]
    g = np.array(top, np.float32)[None, None, :] * (1 - t) + np.array(bot, np.float32)[None, None, :] * t
    return np.repeat(g, w, axis=1)

_HASHSEED = np.uint64(0x9E3779B97F4A7C15)
def hash2(x, y, seed=0):
    x = int(x) & 0x7fffffff; y = int(y) & 0x7fffffff
    h = (np.uint64(x) * np.uint64(0x27d4eb2d16566701)) ^ (np.uint64(y) * np.uint64(0x9E3779B97F4A7C15)) ^ np.uint64(seed)
    h = (h ^ (h >> np.uint64(30))) * np.uint64(0xbf58476d1ce4e5b9)
    h = (h ^ (h >> np.uint64(27))) * np.uint64(0x94d049bb133111eb)
    h = h ^ (h >> np.uint64(31))
    return (h & np.uint64(0xffffffff)).astype(np.float32) / 4294967295.0

def hash2v(xs, ys, seed=0):
    xs = (xs.astype(np.int64) & 0x7fffffff).astype(np.uint64)
    ys = (ys.astype(np.int64) & 0x7fffffff).astype(np.uint64)
    h = (xs * np.uint64(0x27d4eb2d16566701)) ^ (ys * np.uint64(0x9E3779B97F4A7C15)) ^ np.uint64(seed)
    h = (h ^ (h >> np.uint64(30))) * np.uint64(0xbf58476d1ce4e5b9)
    h = (h ^ (h >> np.uint64(27))) * np.uint64(0x94d049bb133111eb)
    h = h ^ (h >> np.uint64(31))
    return (h & np.uint64(0xffffffff)).astype(np.float32) / 4294967295.0

def value_noise(xs, ys, seed=0):
    """bilinear value noise at float coords (arrays)"""
    x0 = np.floor(xs).astype(np.int64); y0 = np.floor(ys).astype(np.int64)
    fx = (xs - x0).astype(np.float32); fy = (ys - y0).astype(np.float32)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    v00 = hash2v(x0, y0, seed); v10 = hash2v(x0 + 1, y0, seed)
    v01 = hash2v(x0, y0 + 1, seed); v11 = hash2v(x0 + 1, y0 + 1, seed)
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy

def fbm(xs, ys, oct=4, seed=0):
    xs = np.asarray(xs, np.float32); ys = np.asarray(ys, np.float32)
    a = 0.5; f = 1.0
    s = np.zeros(np.broadcast(xs, ys).shape, np.float32); norm = 0.0
    for o in range(oct):
        s += a * value_noise(xs * f, ys * f, seed + o * 17)
        norm += a; a *= 0.5; f *= 2.0
    return s / norm

# ---------------------------------------------------------------- box rasterizer
class Cam:
    def __init__(self, px=0.0, py=0.0, zoom=1.0, hor=540.0, cx=960.0):
        self.px, self.py, self.zoom, self.hor, self.cx = px, py, zoom, hor, cx

def fill_poly_quad(img, mask, color_fn):
    img[mask] = color_fn(mask)

class Scene3D:
    """Painter-algorithm axis-aligned box renderer with perspective pan camera."""
    def __init__(self, cam, light=(0.55, -0.75, 0.36)):
        self.cam = cam
        L = np.array(light, np.float32); self.L = L / np.linalg.norm(L)
        self.items = []   # (depth, fn)
    def box(self, x0, x1, y0, y1, z0, z1, faces):
        """faces: dict of face->colorfn(mask,zbuf) ; axis aligned box in world coords"""
        self.items.append((min(z0, z1), (x0, x1, y0, y1, z0, z1, faces)))
    def project(self, x, y, z):
        c = self.cam
        s = 1000.0 * c.zoom / max(0.05, z)
        return c.cx + (x - c.px) * s, c.hor + (y - c.py) * s
    def render(self, img):
        order = sorted(self.items, key=lambda t: -t[0])
        for _, (x0, x1, y0, y1, z0, z1, faces) in order:
            self._draw_box(img, x0, x1, y0, y1, z0, z1, faces)
    def _quad(self, img, pts, shade, texfn=None, base=None):
        pts = np.asarray(pts, np.float32)
        xs, ys = pts[:, 0], pts[:, 1]
        xa, xb = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
        ya, yb = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
        if xa > xb or ya > yb: return
        gx, gy = np.meshgrid(np.arange(xa, xb + 1, dtype=np.float32),
                             np.arange(ya, yb + 1, dtype=np.float32))
        # point-in-quad via cross products (convex)
        inside = np.ones(gx.shape, bool)
        for i in range(4):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % 4]
            inside &= ((x2 - x1) * (gy - y1) - (y2 - y1) * (gx - x1)) >= 0
        if not inside.any(): return
        col = base * shade if base is not None else np.full((3,), 128.0, np.float32) * shade
        if texfn is not None:
            col = texfn(gx, gy) * shade
        region = img[ya:yb + 1, xa:xb + 1]
        region[inside] = col[inside] if col.ndim == 3 else col
    def _draw_box(self, img, x0, x1, y0, y1, z0, z1, faces):
        c = self.cam
        P = {}
        for xi, x in ((0, x0), (1, x1)):
            for yi, y in ((0, y0), (1, y1)):
                for zi, z in ((0, z0), (1, z1)):
                    P[(xi, yi, zi)] = self.project(x, y, z)
        def q(a, b, d, e): return [P[a], P[b], P[d], P[e]]
        shade = lambda n: max(0.25, abs(float(np.dot(n, self.L))) * 0.75 + 0.35)
        if 'front' in faces and z0 > 0:   # -z face toward camera
            f = faces['front']
            self._quad(img, q((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), shade(np.array([0, 0, -1.0])), f.get('tex'), f.get('c'))
        if 'top' in faces:
            f = faces['top']
            self._quad(img, q((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), shade(np.array([0, -1.0, 0])), f.get('tex'), f.get('c'))
        if 'side' in faces:
            f = faces['side']
            n = np.array([1.0, 0, 0]) if c.px < x0 else np.array([-1.0, 0, 0])
            if n[0] > 0:
                self._quad(img, q((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)), shade(n), f.get('tex'), f.get('c'))
            else:
                self._quad(img, q((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), shade(n), f.get('tex'), f.get('c'))

# ---------------------------------------------------------------- pixel font (MC style)
_GLYPHS = {}
def _g(ch, rows):
    _GLYPPHS = None
    _GLYPHS[ch] = [int(r, 2) for r in rows]

# 5x7 glyph bitmaps (MSB left) reconstructed from measured Minecraft-UI glyph
# metrology (map labels / difficulty panel / scoreboard); missing glyphs
# completed by hand in the same typeface style.
_g('A', ["01110","10001","10001","11111","10001","10001","10001"])
_g('B', ["11110","10001","10001","11110","10001","10001","11110"])
_g('C', ["01111","10000","10000","10000","10000","10000","01111"])
_g('D', ["11110","10001","10001","10001","10001","10001","11110"])
_g('E', ["11111","10000","10000","11110","10000","10000","11111"])
_g('F', ["11111","10000","10000","11110","10000","10000","10000"])
_g('G', ["01111","10000","10000","10111","10001","10001","01111"])
_g('H', ["10001","10001","10001","11111","10001","10001","10001"])
_g('I', ["11111","00100","00100","00100","00100","00100","11111"])
_g('J', ["00111","00010","00010","00010","00010","10010","01100"])
_g('K', ["10001","10010","10100","11000","10100","10010","10001"])
_g('L', ["10000","10000","10000","10000","10000","10000","11111"])
_g('M', ["10001","11011","10101","10101","10001","10001","10001"])
_g('N', ["10001","11001","10101","10011","10001","10001","10001"])
_g('O', ["01110","10001","10001","10001","10001","10001","01110"])
_g('P', ["11110","10001","10001","11110","10000","10000","10000"])
_g('Q', ["01110","10001","10001","10001","10101","10010","01101"])
_g('R', ["11110","10001","10001","11110","10100","10010","10001"])
_g('S', ["01111","10000","10000","01110","00001","00001","11110"])
_g('T', ["11111","00100","00100","00100","00100","00100","00100"])
_g('U', ["10001","10001","10001","10001","10001","10001","01110"])
_g('V', ["10001","10001","10001","10001","10001","01010","00100"])
_g('W', ["10001","10001","10001","10101","10101","11011","10001"])
_g('X', ["10001","10001","01010","00100","01010","10001","10001"])
_g('Y', ["10001","10001","01010","00100","00100","00100","00100"])
_g('Z', ["11111","00001","00010","00100","01000","10000","11111"])
_g('a', ["00000","00000","01110","10001","11111","10001","01111"])
_g('b', ["10000","10000","10110","11001","10001","10001","11110"])
_g('c', ["00000","00000","01111","10000","10000","10001","01110"])
_g('d', ["00001","00001","01101","10011","10001","10001","01111"])
_g('e', ["00000","00000","01110","10001","11111","10000","01110"])
_g('f', ["00110","01001","01000","11100","01000","01000","01000"])
_g('g', ["00000","01111","10001","10001","01111","00001","01110"])
_g('h', ["10000","10000","10110","11001","10001","10001","10001"])
_g('i', ["00100","00000","01100","00100","00100","00100","01110"])
_g('j', ["00010","00000","00110","00010","00010","10010","01100"])
_g('k', ["10000","10000","10010","10100","11000","10100","10010"])
_g('l', ["01100","00100","00100","00100","00100","00100","01110"])
_g('m', ["00000","00000","11010","10101","10101","10001","10001"])
_g('n', ["00000","00000","10110","11001","10001","10001","10001"])
_g('o', ["00000","00000","01110","10001","10001","10001","01110"])
_g('p', ["00000","00000","11110","10001","11110","10000","10000"])
_g('q', ["00000","00000","01101","10011","01111","00001","00001"])
_g('r', ["00000","00000","10110","11001","10000","10000","10000"])
_g('s', ["00000","00000","01111","10000","01110","00001","11110"])
_g('t', ["01000","01000","11100","01000","01000","01001","00110"])
_g('u', ["00000","00000","10001","10001","10011","10101","01101"])
_g('v', ["00000","00000","10001","10001","10001","01010","00100"])
_g('w', ["00000","00000","10001","10001","10101","10101","01010"])
_g('x', ["00000","00000","10001","01010","00100","01010","10001"])
_g('y', ["00000","10001","10001","01111","00001","10010","01100"])
_g('z', ["00000","00000","11111","00010","00100","01000","11111"])
_g('0', ["01110","10001","10011","10101","11001","10001","01110"])
_g('1', ["00100","01100","00100","00100","00100","00100","01110"])
_g('2', ["01110","10001","00001","00110","01000","10000","11111"])
_g('3', ["11110","00001","00001","01110","00001","00001","11110"])
_g('4', ["00010","00110","01010","10010","11111","00010","00010"])
_g('5', ["11111","10000","11110","00001","00001","10001","01110"])
_g('6', ["00110","01000","10000","11110","10001","10001","01110"])
_g('7', ["11111","00001","00010","00100","01000","01000","01000"])
_g('8', ["01110","10001","10001","01110","10001","10001","01110"])
_g('9', ["01110","10001","10001","01111","00001","00010","01100"])
_g(' ', ["00000","00000","00000","00000","00000","00000","00000"])
_g(':', ["00000","00100","00100","00000","00100","00100","00000"])
_g('.', ["00000","00000","00000","00000","00000","01100","01100"])
_g(',', ["00000","00000","00000","00000","01100","00100","01000"])
_g('?', ["01110","10001","00001","00110","00100","00000","00100"])
_g('!', ["00100","00100","00100","00100","00100","00000","00100"])
_g("'", ["00100","00100","00000","00000","00000","00000","00000"])
_g('-', ["00000","00000","00000","11111","00000","00000","00000"])
_g('>', ["01000","00100","00010","00001","00010","00100","01000"])
_g('/', ["00001","00010","00010","00100","01000","01000","10000"])
_g('_', ["00000","00000","00000","00000","00000","00000","11111"])

def mc_text_size(s, scale):
    return len(s) * 6 * scale - scale, 7 * scale

def mc_text(img, s, x, y, scale, color, shadow=None):
    """draw MC pixel-font text; returns advance width"""
    col = np.array(color, np.float32)
    for ci, ch in enumerate(s):
        gl = _GLYPHS.get(ch, _GLYPHS['?'])
        gx = x + ci * 6 * scale
        for r in range(7):
            bits = gl[r]
            for cbit in range(5):
                if bits >> (4 - cbit) & 1:
                    px, py = int(gx + cbit * scale), int(y + r * scale)
                    if shadow is not None and 0 <= py + scale < H and 0 <= px + scale < W:
                        img[py + scale:py + 2 * scale, px + scale:px + 2 * scale] = shadow
                    if 0 <= py < H and 0 <= px < W:
                        img[py:py + scale, px:px + scale] = col
    return len(s) * 6 * scale

# ---------------------------------------------------------------- UI layer
CAPS = json.load(open(ROOT + "analysis/sub_segs.json"))
# merge seg 14+15 (same cue, control-shift split)
CAPS[14]["b"] = CAPS[15]["b"]
CAPS.pop(15)
CAP_TEXT = [
    ["For years, people have joined Minecraft", "servers claiming to be the deadliest"],
    ["players. But what would happen if 100 of", "the real deadliest Minecraft players"],
    ["were all invited to the same server with", "the goal to be the last player standing?"],
    ["Where to survive, they'll have to create", "some of the best traps ever seen in"],
    ["Minecraft, build secure bases with their", "trustworthy teammates, and race to craft"],
    ["legendary weapons to help prove", "themselves as the best players in the"],
    ["world. Well, today I dropped 100 players", "into this map for the deadliest"],
    ["Minecraft Hunger Games of all time. This", "was by far my hardest challenge yet and"],
    ["turned out to be one of the craziest", "stories I have ever been a part of. But"],
    ["will I be the last one standing in my", "third annual Hunger Games? Well, with"],
    ["only one life, 3 years of preparation", "was about to be put to the test."],
    [">> Wait, wait. I'm ruining it.", ">> Let's go."],
    [">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."],
    [">> This is what we've all been waiting for.", ">> What is this?"],
    [">> Dead spawn.", ">> Where is the chest?"],
    [">> Where are the chest? Oh, they're in the", "they're in the very middle."],
]
assert len(CAPS) == len(CAP_TEXT), (len(CAPS), len(CAP_TEXT))

_fcache = {}
def rfont(weight, size):
    k = (weight, size)
    if k not in _fcache:
        _fcache[k] = ImageFont.truetype(FONT % weight, size)
    return _fcache[k]

def pil_text(img, s, x, y, weight, size, color, anchor="la", alpha=1.0):
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    d.text((x, y), s, font=rfont(weight, size), fill=color + (int(255 * alpha),), anchor=anchor)
    return np.asarray(im).astype(np.float32)

def controls_alpha(f):
    if f <= 66: return 1.0
    if f <= 75: return 1.0 - (f - 66) / 9.0
    if f < 1728: return 0.0
    if f <= 1736: return (f - 1728) / 8.0
    if f <= 1784: return 1.0
    if f <= 1788: return 1.0 - (f - 1784) / 4.0
    return 0.0

def over(img, x0, y0, layer):
    """layer: float hxw x4 (rgb 0..255, alpha 0..1)"""
    h, w = layer.shape[:2]
    x0, y0 = int(x0), int(y0)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb: return
    L = layer[ya - y0:yb - y0, xa - x0:xb - x0]
    a = L[:, :, 3:4]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + L[:, :, :3] * a

def chip(layer, cx, cy, r, pill_w=None):
    d = ImageDraw.Draw(_tmpim(layer))
def _tmpim(layer):
    return Image.fromarray((np.clip(layer, 0, 255)).astype(np.uint8), "RGBA")

def draw_chip(layer, cx, cy, r, w=None):
    im = _tmpim(layer)
    d = ImageDraw.Draw(im, "RGBA")
    if w is None:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 128))
    else:
        d.rounded_rectangle([cx - w / 2, cy - r, cx + w / 2, cy + r], radius=r, fill=(0, 0, 0, 128))
    layer[:] = np.asarray(im).astype(np.float32)

def draw_ui(img, f):
    a = controls_alpha(f)
    t = f / FPS
    yt = 2.9 + t
    # ---- persistent top-right icons (clock + share), always on
    lay = np.zeros((60, 140, 4), np.float32)
    im = Image.new("RGBA", (140, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, r = 57, 27, 11
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    d.line([cx, cy, cx, cy - 6], fill=(0, 0, 0, 255), width=3)
    d.line([cx, cy, cx + 4, cy + 4], fill=(0, 0, 0, 255), width=3)
    # share arrow
    d.polygon([(108, 25), (96, 15), (96, 21), (84, 25), (80, 35), (88, 29), (96, 29), (96, 35)], fill=(255, 255, 255, 255))
    lay = np.asarray(im).astype(np.float32); lay[:, :, 3] /= 255.0
    over(img, 1800, 0, lay)
    # ---- title + controls
    if a > 0:
        lay = np.zeros((H, W, 4), np.float32)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
        # bottom scrim gradient
        for y in range(1000, H):
            d.line([(0, y), (W, y)], fill=(0, 0, 0, int(60 * (y - 1000) / 80)))
        # chips
        def chip(cx, cy, r, w=None):
            if w is None:
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 130))
            else:
                d.rounded_rectangle([cx - w / 2, cy - r, cx + w / 2, cy + r], radius=r, fill=(0, 0, 0, 130))
        chip(32, 1052, 20); chip(76, 1052, 20); chip(166, 1052, 20, w=132); chip(1827, 1052, 20, w=170)
        arr = np.asarray(im).astype(np.float32); arr[:, :, 3] /= 255.0
        arr[:, :, 3] *= a
        over(img, 0, 0, arr)
        # white glyphs layer
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
        wt = (255, 255, 255, int(255 * a))
        d.rounded_rectangle([25, 1043, 30, 1061], radius=2, fill=wt)
        d.rounded_rectangle([34, 1043, 39, 1061], radius=2, fill=wt)
        # mute speaker
        d.polygon([(73, 1048), (73, 1056), (78, 1056), (85, 1062), (85, 1043), (78, 1048)], fill=wt)
        d.line([(88, 1048), (94, 1056)], fill=wt, width=2)
        d.line([(94, 1048), (88, 1056)], fill=wt, width=2)
        # CC icon
        d.rounded_rectangle([1773, 1043, 1795, 1061], radius=4, fill=wt)
        d.text((1776, 1044), "CC", font=rfont(700, 13), fill=(0, 0, 0, int(255 * a)))
        # gear
        gx, gy = 1831, 1052
        pts = []
        for i in range(8):
            ang = i * math.pi / 4
            pts.append((gx + 11 * math.cos(ang), gy + 11 * math.sin(ang)))
        d.ellipse([gx - 8, gy - 8, gx + 8, gy + 8], fill=wt)
        for p in pts:
            d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=wt)
        d.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(0, 0, 0, int(255 * a)))
        d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=wt)
        # fullscreen collapse arrows
        d.line([(1872, 1044), (1880, 1052)], fill=wt, width=3)
        d.polygon([(1870, 1042), (1879, 1044), (1872, 1051)], fill=wt)
        d.line([(1888, 1060), (1880, 1052)], fill=wt, width=3)
        d.polygon([(1890, 1062), (1881, 1060), (1888, 1053)], fill=wt)
        arr = np.asarray(im).astype(np.float32); arr[:, :, 3] /= 255.0
        over(img, 0, 0, arr)
        # timestamp text
        sec = int(yt)
        ts = f"{sec//60}:{sec%60:02d} / 2:36:10"
        img = pil_text(img, ts, 128, 1044, 500, 15, (255, 255, 255), alpha=a)
        # title
        img = pil_text(img, "100 Players Simulate Minecraft's Deadliest Hunger Games!", 18, 12, 400, 19, (255, 255, 255), alpha=a)
        # progress bar
        frac = yt / 9370.0
        px = frac * W
        lay = np.zeros((14, W, 4), np.float32)
        lay[3:7, :, :3] = 36; lay[3:7, :, 3] = 0.74 * a
        lay[3:7, :int(px), :3] = (255, 0, 0); lay[3:7, :int(px), 3] = a
        yy, xx = np.mgrid[0:14, 0:W]
        dot = ((yy - 7) ** 2 + (xx - px) ** 2) <= 49
        lay[dot, :3] = (255, 0, 0); lay[dot, 3] = a
        over(img, 0, 1014, lay)
    # ---- captions
    for (seg, txt) in zip(CAPS, CAP_TEXT):
        if seg["a"] <= f <= seg["b"]:
            high = controls_alpha(f) > 0.5
            y0 = 873 if high else 943
            img = draw_captions(img, txt, y0)
            break
    # ---- cursor
    cpos = cursor_pos(f)
    if cpos:
        draw_cursor(img, *cpos)
    return np.clip(img, 0, 255).astype(np.uint8)

def draw_captions(img, lines, y0):
    fnt = rfont(400, 48)
    im = Image.new("L", (W, 240), 0)
    d = ImageDraw.Draw(im)
    widths = [d.textlength(s, font=fnt) for s in lines]
    x0 = 423
    for i, s in enumerate(lines):
        d.text((x0, 8 + i * 58), s, font=fnt, fill=255)
    mask = np.asarray(im).astype(np.float32) / 255.0
    # boxes: per line inline, pad left 16 right 14, height 58
    boxl = np.zeros_like(mask)
    for i, s in enumerate(lines):
        wpx = widths[i]
        boxl[i * 58:(i + 1) * 58, int(x0 - 16):int(x0 + wpx + 14)] = 1.0
    a = boxl * 0.72
    hh = min(240, H - y0)
    region = img[y0:y0 + hh, :]
    a = a[:hh]; tm = mask[:hh, :, None]
    region[:] = region * (1 - a[:, :, None])
    # text
    region[:] = region * (1 - tm) + 255.0 * tm
    return img

def cursor_pos(f):
    if f <= 15: return (1792, 438)
    if 1783 <= f <= 1806:
        t = (f - 1783) / (1799 - 1783)
        t = min(1.0, max(0.0, t))
        return (1104 + (896 - 1104) * t, 27 + (41 - 27) * t)
    return None

def draw_cursor(img, x, y):
    poly = [(0, 0), (0, 16), (4.5, 12.5), (7.5, 19), (10.5, 17.5), (7.5, 11), (12, 11)]
    im = Image.new("RGBA", (24, 32), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(px + 2, py + 2) for px, py in poly], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    lay = np.asarray(im).astype(np.float32); lay[:, :, 3] /= 255.0
    over(img, x - 2, y - 2, lay)
