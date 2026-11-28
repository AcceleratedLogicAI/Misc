"""Post-processing to emulate the reference's soft, bloomy, saturated look."""
import numpy as np
from PIL import Image, ImageFilter


def gauss(arr, r):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32) / 255.0


def post(img, bloom=0.22, bloom_thr=0.74, sat=1.05, contrast=1.02,
         lift=0.0, vignette=0.06, sharpen=0.0, warm=(1.0, 1.0, 1.0)):
    a = img.astype(np.float32) / 255.0
    # bloom (quarter-res)
    small = a[::4, ::4]
    lum = small.max(axis=2, keepdims=True)
    bright = small * np.clip((lum - bloom_thr) / max(1e-3, 1 - bloom_thr), 0, 1)
    b = gauss(bright, 10)
    b = np.asarray(Image.fromarray(np.clip(b * 255, 0, 255).astype(np.uint8))
                   .resize((a.shape[1], a.shape[0]), Image.BILINEAR)).astype(np.float32) / 255.0
    out = a + b * bloom
    # grading
    out = (out - 0.5) * contrast + 0.5 + lift
    mean = out.mean(axis=2, keepdims=True)
    out = mean + (out - mean) * sat
    out = out * np.array(warm, np.float32)
    if sharpen > 0:
        blur = np.asarray(Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255.0
        out = out + (out - blur) * sharpen
    if vignette > 0:
        h, w = out.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.41
        v = 1.0 - vignette * np.clip(r, 0, 1) ** 2
        out = out * v[..., None]
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
