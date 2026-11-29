"""Proportional Minecraft-style bitmap font.

Glyph bitmaps come from the open-source Monocraft font sources (OFL licence, see
assets/fonts/MONOCRAFT_LICENSE.txt); glyphs are trimmed to their ink width to obtain the
proportional spacing of the classic Minecraft font (advance = ink width + 1 px).
"""
import json
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_G = None


def glyphs():
    global _G
    if _G is None:
        data = json.load(open(os.path.join(HERE, '..', 'assets', 'fonts', 'monocraft_characters.json')))
        _G = {}
        for d in data:
            ch = d.get('character')
            px = d.get('pixels')
            if not ch or px is None or len(ch) != 1:
                continue
            a = np.array(px, np.uint8)
            if a.ndim != 2:
                continue
            desc = d.get('descent', 0) or 0
            _G[ch] = (a, desc)
    return _G


GLYPH_H = 12   # canvas rows: baseline at row 9 (7 rows above + 2 descent + margin)
BASE = 8


def glyph(ch):
    g = glyphs()
    if ch == ' ':
        return np.zeros((GLYPH_H, 3), np.uint8)
    if ch not in g:
        ch = '?'
    a, desc = g[ch]
    h, w = a.shape
    cols = np.where(a.any(axis=0))[0]
    if len(cols):
        a = a[:, cols[0]:cols[-1] + 1]
    out = np.zeros((GLYPH_H, a.shape[1]), np.uint8)
    top = BASE - h + 1 + desc
    top = max(0, min(GLYPH_H - h, top))
    out[top:top + h] = a
    return out


def text_mask(text, bold=False):
    cols = []
    for ch in text:
        g = glyph(ch)
        if bold:
            g2 = np.zeros((GLYPH_H, g.shape[1] + 1), np.uint8)
            g2[:, :-1] |= g
            g2[:, 1:] |= g
            g = g2
        cols.append(g)
        cols.append(np.zeros((GLYPH_H, 1), np.uint8))
    if not cols:
        return np.zeros((GLYPH_H, 1), np.uint8)
    return np.concatenate(cols, axis=1)


def text_width(text, scale=1, bold=False):
    return text_mask(text, bold).shape[1] * scale


def draw_text(canvas, x, y, text, color, scale=2, shadow=True, alpha=1.0, bold=False, outline=None):
    """Draw onto float RGBA canvas (H,W,4) in [0,1].  (x,y) = top-left of the glyph box.
    color may be a single colour or a list of (substring, colour) runs."""
    runs = color if isinstance(color, list) else [(text, color)]
    cx = x
    for (t, col) in runs:
        m = text_mask(t, bold)
        m = np.kron(m, np.ones((scale, scale), np.uint8)).astype(bool)
        col = np.asarray(col, np.float32)
        if outline is not None:
            oc = np.asarray(outline, np.float32)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                _blit(canvas, cx + dx * scale, y + dy * scale, m, oc, alpha)
        if shadow:
            _blit(canvas, cx + scale, y + scale, m, col * 0.25, alpha)
        _blit(canvas, cx, y, m, col, alpha)
        cx += m.shape[1]
    return cx


def _blit(canvas, x, y, m, col, alpha):
    H, W = canvas.shape[:2]
    h, w = m.shape
    x0, y0 = int(x), int(y)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb:
        return
    mm = m[ya - y0:yb - y0, xa - x0:xb - x0]
    reg = canvas[ya:yb, xa:xb]
    reg[mm, :3] = reg[mm, :3] * (1 - alpha) + col[:3] * alpha
    reg[mm, 3] = np.maximum(reg[mm, 3], alpha) if alpha < 1 else 1.0
