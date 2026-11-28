#!/usr/bin/env python3
"""Scene builder + renderer driver for the reconstruction."""
import os, subprocess, tempfile, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = '/home/user/Misc/reconstruction'
TEXDIR = f'{ROOT}/assets/tex'
SKINDIR = f'{ROOT}/assets/skins'
RENDER_BIN = f'{ROOT}/scripts/voxrender'

_TEX = {}
def tex_id(name, kind='tex'):
    key = (kind, name)
    if key in _TEX: return _TEX[key]
    path = f'{TEXDIR if kind=="tex" else SKINDIR}/{name}.raw'
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    idx = len(_TEX)
    _TEX[key] = idx
    return idx

def tex_lines():
    lines = []
    for (kind, name), idx in _TEX.items():
        path = f'{TEXDIR if kind=="tex" else SKINDIR}/{name}.raw'
        lines.append(f'texture {idx} {path}')
    return lines

class Scene:
    def __init__(self):
        self.boxes = []
        self.cam = None           # (px,py,pz, tx,ty,tz, fov_deg, roll_rad)
        self.sun = (0.45, 0.75, 0.48, 0.95, 0.62)  # dir, intensity, ambient
        self.fog = (0.76, 0.88, 0.96, 0.0055)
        self.sky = (0.40, 0.70, 0.90, 0.74, 0.92, 0.98)
        self.clear_note = True

    def box(self, x, y, z, sx, sy, sz, t, ry=0.0, rx=0.0, rz=0.0, tint=1.0):
        """t = 6 texture ids or 1 id (all faces) or (top,side,bottom) style list [+x,-x,+y,-y,+z,-z]"""
        if isinstance(t, int):
            t = [t]*6
        assert len(t) == 6
        self.boxes.append((x, y, z, sx, sy, sz, rx, ry, rz, t, tint))

    def block(self, x, y, z, tex, ry=0.0, tint=1.0, h=1.0):
        """A Minecraft block at integer grid coords (x,z block corners)."""
        self.box(x+0.5, y+0.5*h, z+0.5, 1.0, h, 1.0, tex, ry=ry, tint=tint)

    def scene_text(self):
        lines = []
        lines.append(f'camera {" ".join(f"{v:.4f}" for v in self.cam)}')
        lines.append(f'sun {" ".join(f"{v:.4f}" for v in self.sun)}')
        lines.append(f'fog {" ".join(f"{v:.4f}" for v in self.fog)}')
        lines.append(f'sky {" ".join(f"{v:.4f}" for v in self.sky)}')
        lines += tex_lines()
        for (x,y,z,sx,sy,sz,rx,ry,rz,t,tint) in self.boxes:
            lines.append('box ' + ' '.join(f'{v:.3f}' for v in (x,y,z,sx,sy,sz,rx,ry,rz)) +
                         ' ' + ' '.join(str(i) for i in t) + f' {tint:.3f}')
        return '\n'.join(lines)

    def render_raw(self, width, height, out_rgb, depth_out=None):
        with tempfile.NamedTemporaryFile('w', suffix='.scene', delete=False) as f:
            f.write(self.scene_text())
            scene_path = f.name
        try:
            cmd = [RENDER_BIN, scene_path, out_rgb, str(width), str(height)]
            if depth_out:
                cmd.append(depth_out)
            else:
                depth_out = out_rgb.replace('.rgb', '.depth')
                cmd.append(depth_out)
            r = subprocess.run(cmd, capture_output=True, timeout=180)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode())
            return depth_out
        finally:
            os.unlink(scene_path)

def load_raw(path, w, h):
    a = np.fromfile(path, dtype=np.uint8).reshape(h, w, 3)
    return a.astype(np.float32)/255.0

# ---------- post-processing ----------
def bloom(img, thresh=0.72, radius=18, strength=0.55):
    from scipy.ndimage import gaussian_filter
    lum = img.mean(axis=2)
    mask = np.clip((lum - thresh)/(1.0-thresh+1e-6), 0, 1)[:,:,None]
    bright = img*mask
    blur = np.stack([gaussian_filter(bright[:,:,i], radius) for i in range(3)], axis=2)
    return np.clip(img + blur*strength, 0, 1)

def grade(img, sat=1.16, con=1.10, lift=0.0, gamma=1.0, warm=(1.06,1.0,0.92)):
    img = img * np.array(warm, dtype=np.float32)
    g = img.mean(axis=2, keepdims=True)
    img = np.clip(g + (img-g)*sat, 0, 1)
    img = np.clip((img-0.5)*con + 0.5 + lift, 0, 1)
    if gamma != 1.0:
        img = np.clip(img, 0, 1)**(1.0/gamma)
    return img

def vignette(img, strength=0.32):
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (x - w/2)/(w/2); ny = (y - h/2)/(h/2)
    d = np.sqrt(nx**2 + ny**2)
    m = 1 - strength*np.clip((d-0.55)/0.75, 0, 1)**1.7
    return img*m[:,:,None]

def grain(img, sigma=0.012, seed=0):
    rng = np.random.default_rng(seed)
    return np.clip(img + rng.normal(0, sigma, img.shape[:2])[:,:,None], 0, 1)
