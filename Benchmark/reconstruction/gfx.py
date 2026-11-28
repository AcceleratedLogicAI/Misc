"""Core drawing helpers for the reconstruction renderer."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import voxels

W, H = 1920, 1080
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"

def font(sz, bold=False):
    return ImageFont.truetype(FONT_DIR + ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), sz)

def vgrad(w, h, top, bot, mid=None, mid_t=0.55):
    """Vertical gradient image (numpy)."""
    top = np.array(top, np.float32); bot = np.array(bot, np.float32)
    img = np.zeros((h, w, 3), np.float32)
    if mid is None:
        for y in range(h):
            t = y / max(h - 1, 1)
            img[y] = top * (1 - t) + bot * t
    else:
        mid = np.array(mid, np.float32)
        for y in range(h):
            t = y / max(h - 1, 1)
            if t < mid_t:
                u = t / mid_t
                img[y] = top * (1 - u) + mid * u
            else:
                u = (t - mid_t) / (1 - mid_t)
                img[y] = mid * (1 - u) + bot * u
    return np.clip(img, 0, 255).astype(np.uint8)

def add_sun_glow(img, cx, cy, radius, color=(255, 244, 214), strength=0.85):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    glow = np.exp(-d ** 2 * 2.2) * strength
    for c in range(3):
        img[:, :, c] = np.clip(img[:, :, c].astype(np.float32) + glow * color[c] * 0.55, 0, 255).astype(np.uint8)
    return img

def paper_texture_overlay(img, strength=6, seed=0):
    """Subtle film grain."""
    r = np.random.default_rng(seed)
    noise = r.normal(0, strength, img.shape[:2]).astype(np.float32)
    out = img.astype(np.float32) + noise[:, :, None]
    return np.clip(out, 0, 255).astype(np.uint8)

def ground_plane(img, tex_name, horizon, cam_h=1.6, focal=520.0, cam_x=0.0, tex_scale=1.0, brightness=1.0, smooth=False):
    """Perspective-project a tiled texture onto the lower half via remap."""
    h, w = img.shape[:2]
    tex = voxels.get(tex_name).astype(np.float32) * brightness
    th, tw = tex.shape[:2]
    ys = np.arange(h, dtype=np.float32)
    xs = np.arange(w, dtype=np.float32)
    # depth per row
    dy = ys - horizon
    depth = np.where(dy > 0.5, cam_h * focal / np.maximum(dy, 0.5), 1e9)
    # world-space coordinates
    world_x = (xs[None, :] - w / 2) * (depth[:, None] / focal) / tex_scale + cam_x
    map_y = np.mod(depth / tex_scale, th).astype(np.float32)
    map_y = np.repeat(map_y[:, None], w, axis=1)
    map_x = (world_x % tw).astype(np.float32)
    interp = cv2.INTER_LINEAR if smooth else cv2.INTER_NEAREST
    out = cv2.remap(tex, map_x, map_y, interp, borderMode=cv2.BORDER_WRAP)
    mask = dy > 0.5
    img[:, :, :3][mask] = out[mask]
    return img

def _shade_box_img(w, h, color, top=True, seed=0):
    """Render a single shaded voxel box (front face + top face) into an RGBA image."""
    pad = 6
    top_h = max(int(h * 0.22), 6)
    im = Image.new("RGBA", (w + 2*pad, h + top_h + 2*pad), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = np.array(color, np.float32)
    front = tuple((c * 0.82).astype(np.uint8))
    side = tuple((c * 0.62).astype(np.uint8))
    topc = tuple(np.clip(c * 1.18, 0, 255).astype(np.uint8))
    # front face
    dr.rectangle([pad, pad + top_h, pad + w, pad + top_h + h], fill=front)
    # subtle vertical shading
    grad = np.linspace(1.06, 0.78, h)[:, None, None]
    front_np = np.tile(c * 0.88, (h, w, 1)) * grad
    im.paste(Image.fromarray(np.clip(front_np,0,255).astype(np.uint8), "RGB"), (pad, pad + top_h))
    # top face (parallelogram)
    dx = int(w * 0.16)
    dr.polygon([(pad, pad + top_h), (pad + dx, pad), (pad + w + dx, pad), (pad + w, pad + top_h)], fill=topc)
    # right side face
    dr.polygon([(pad + w, pad + top_h), (pad + w + dx, pad), (pad + w + dx, pad + h), (pad + w, pad + top_h + h)], fill=side)
    # outline
    dr.rectangle([pad, pad + top_h, pad + w, pad + top_h + h], outline=tuple((c*0.4).astype(np.uint8)), width=2)
    return im

_box_cache = {}
def box(w, h, color, seed=0):
    key = (int(w), int(h), tuple(color), seed)
    if key not in _box_cache:
        _box_cache[key] = _shade_box_img(int(w), int(h), color, seed=seed)
    return _box_cache[key]

def paste(img: Image.Image, sprite: Image.Image, x, y, anchor="center-bottom"):
    sw, sh = sprite.size
    if anchor == "center-bottom":
        px, py = int(x - sw / 2), int(y - sh)
    elif anchor == "center":
        px, py = int(x - sw / 2), int(y - sh / 2)
    else:
        px, py = int(x), int(y)
    img.paste(sprite, (px, py), sprite)

def draw_box3d(dr: ImageDraw.Draw, rect, color, depth=14):
    """Draw a voxel-ish box given front rect [x0,y0,x1,y1] with a top/side extrusion."""
    x0, y0, x1, y1 = rect
    c = np.array(color, np.float32)
    front = tuple((c * 0.9).astype(np.uint8))
    topc = tuple(np.clip(c * 1.18, 0, 255).astype(np.uint8))
    side = tuple((c * 0.65).astype(np.uint8))
    d = depth
    dr.rectangle([x0, y0, x1, y1], fill=front)
    dr.polygon([(x0, y0), (x0 + d, y0 - d), (x1 + d, y0 - d), (x1, y0)], fill=topc)
    dr.polygon([(x1, y0), (x1 + d, y0 - d), (x1 + d, y1 - d), (x1, y1)], fill=side)
    dr.rectangle([x0, y0, x1, y1], outline=tuple((c*0.38).astype(np.uint8)), width=2)

def rounded_panel(img, xy0, xy1, radius=8, fill=(8, 8, 10), alpha=170, outline=None, ow=0):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    x0, y0 = xy0; x1, y1 = xy1
    dr.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=(*fill, alpha))
    if outline:
        dr.rounded_rectangle([x0, y0, x1, y1], radius=radius, outline=(*outline, 255), width=ow)
    img.alpha_composite(ov)
    return img

def text_px(dr, xy, text, size, fill, center=False, bold=True):
    f = font(size, bold)
    if center:
        bb = dr.textbbox((0, 0), text, font=f)
        xy = (xy[0] - (bb[2]-bb[0])/2, xy[1])
    dr.text(xy, text, font=f, fill=fill)

def pixel_text(text, size, fg, shadow=None):
    """Minecraft-style pixelated text rendered small then upscaled."""
    small = max(int(size / 3), 6)
    f = font(small, bold=True)
    tmp = Image.new("RGBA", (len(text) * small + 20, small + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    if shadow:
        d.text((2, 2), text, font=f, fill=shadow)
    d.text((0, 0), text, font=f, fill=fg)
    return tmp.resize((tmp.width * 3, tmp.height * 3), Image.NEAREST)
