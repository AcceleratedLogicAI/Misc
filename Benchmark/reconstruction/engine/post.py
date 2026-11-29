"""Post-processing: depth of field, bloom, colour grading, vignette, upscaling."""
import cv2
import numpy as np


def dof(img, depth, focus, strength, max_sigma=8.0, near_strength=None):
    """Layered depth-of-field.  Blur sigma ~ strength * |1/focus - 1/depth| (thin lens)."""
    if strength <= 0:
        return img
    near_strength = strength if near_strength is None else near_strength
    inv = 1.0 / np.maximum(depth, 1e-3)
    d = inv - 1.0 / focus
    coc = np.where(d < 0, -d * strength, d * near_strength)
    coc = np.clip(coc, 0, max_sigma)
    levels = [0.0, 1.0, 2.0, 3.5, 5.5, 8.0, 12.0]
    levels = [l for l in levels if l <= max_sigma + 1e-6]
    if levels[-1] < max_sigma:
        levels.append(max_sigma)
    stack = [img]
    for s in levels[1:]:
        stack.append(cv2.GaussianBlur(img, (0, 0), s))
    # blur the CoC map itself a little so that edges blend
    coc = cv2.GaussianBlur(coc.astype(np.float32), (0, 0), 2.0)
    out = np.zeros_like(img)
    lv = np.array(levels)
    idx = np.clip(np.searchsorted(lv, coc) - 1, 0, len(lv) - 2)
    lo = lv[idx]
    hi = lv[idx + 1]
    w = np.clip((coc - lo) / (hi - lo), 0, 1)[..., None]
    for k in range(len(lv) - 1):
        m = (idx == k)[..., None]
        if not m.any():
            continue
        out += np.where(m, stack[k] * (1 - w) + stack[k + 1] * w, 0)
    return out


def bloom(img, thresh=0.8, sigma=12.0, amount=0.25):
    b = np.clip(img - thresh, 0, None)
    b = cv2.GaussianBlur(b, (0, 0), sigma)
    return img + amount * b


def grade(img, exposure=1.0, contrast=1.0, saturation=1.0, gamma=1.0, lift=(0, 0, 0), gain=(1, 1, 1), pivot=0.45):
    x = img * exposure
    x = np.clip(x, 0, None) ** (1.0 / gamma) if gamma != 1.0 else x
    l = x.mean(axis=2, keepdims=True)
    x = l + (x - l) * saturation
    x = (x - pivot) * contrast + pivot
    x = x * np.asarray(gain, np.float32) + np.asarray(lift, np.float32)
    return x


def tonemap(img, white=1.6):
    """Soft shoulder that keeps mid-tones linear."""
    x = np.clip(img, 0, None)
    return np.where(x < 0.8, x, 0.8 + (white - 0.8) * (1 - np.exp(-(x - 0.8) / (white - 0.8))))


def vignette(img, amount=0.25, power=2.0):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.4142
    v = 1 - amount * r ** power
    return img * v[..., None]


def to_u8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def upscale(img_u8, w=1920, h=1080, soften=0.0):
    out = cv2.resize(img_u8, (w, h), interpolation=cv2.INTER_CUBIC)
    if soften > 0:
        out = cv2.GaussianBlur(out, (0, 0), soften)
    return out


def motion_blur(img, dx, dy, steps=6):
    """Directional blur in pixels (camera whip pans)."""
    if abs(dx) < 0.5 and abs(dy) < 0.5:
        return img
    acc = np.zeros_like(img, dtype=np.float32)
    for k in range(steps):
        f = (k / (steps - 1) - 0.5)
        M = np.float32([[1, 0, dx * f], [0, 1, dy * f]])
        acc += cv2.warpAffine(img.astype(np.float32), M, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)
    return acc / steps
