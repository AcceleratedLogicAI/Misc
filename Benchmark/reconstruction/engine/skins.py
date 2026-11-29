"""Procedural 64x64 skins painted in the standard Minecraft UV layout."""
import numpy as np
from .character import PARTS, box_faces_uv
from .textures import hexc


def new_skin():
    return np.zeros((64, 64, 4), np.float32)


def region(part, face):
    (u0, v0), (w, h, d) = PARTS[part]
    return box_faces_uv(u0, v0, w, h, d)[face]


def fill_part(skin, part, color, noise=0.04, seed=0, faces=None):
    r = np.random.default_rng(seed)
    c = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
    for f in faces or ['top', 'bottom', 'right', 'front', 'left', 'back']:
        u, v, w, h = region(part, f)
        skin[v:v + h, u:u + w, :3] = np.clip(c * (1 + noise * r.normal(size=(h, w, 1))), 0, 1)
        skin[v:v + h, u:u + w, 3] = 1


def paint(skin, part, face, x, y, w, h, color):
    """Paint rectangle in face-local pixel coords."""
    c = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
    u, v, fw, fh = region(part, face)
    skin[v + y:v + y + h, u + x:u + x + w, :3] = c
    skin[v + y:v + y + h, u + x:u + x + w, 3] = 1


def pattern_part(skin, part, fn, faces=None):
    """fn(face, w, h) -> (h,w,3) array."""
    for f in faces or ['top', 'bottom', 'right', 'front', 'left', 'back']:
        u, v, w, h = region(part, f)
        skin[v:v + h, u:u + w, :3] = fn(f, w, h)
        skin[v:v + h, u:u + w, 3] = 1


def checker_fn(c1, c2, cell=1):
    a, b = hexc(c1), hexc(c2)

    def fn(f, w, h):
        yy, xx = np.mgrid[0:h, 0:w]
        m = ((xx // cell + yy // cell) % 2 == 0)[..., None]
        return np.where(m, a, b)
    return fn


def face_simple(skin, eye='#ffffff', pupil='#000000', mouth=None, eye_y=4, wide=False):
    paint(skin, 'head', 'front', 1, eye_y, 2, 1, eye)
    paint(skin, 'head', 'front', 5, eye_y, 2, 1, eye)
    paint(skin, 'head', 'front', 2 if not wide else 1, eye_y, 1, 1, pupil)
    paint(skin, 'head', 'front', 5 if not wide else 6, eye_y, 1, 1, pupil)
    if mouth:
        paint(skin, 'head', 'front', 3, 6, 2, 1, mouth)


# ---------------------------------------------------------------- character library

def skin_suit():
    """Blue-haired guy in a black suit, white shirt, black tie (shot 1 left)."""
    s = new_skin()
    fill_part(s, 'head', '#6d8796', seed=1)
    pattern_part(s, 'head', lambda f, w, h: np.where((np.random.default_rng(3).random((h, w, 1)) < 0.5), hexc('#3d5f7a'), hexc('#8aa3b3')), faces=['top', 'back', 'left', 'right'])
    paint(s, 'head', 'front', 0, 0, 8, 3, '#4b6a82')
    paint(s, 'head', 'front', 0, 3, 8, 5, '#58b8c8')
    paint(s, 'head', 'front', 1, 4, 2, 2, '#1d2830')
    paint(s, 'head', 'front', 5, 4, 2, 2, '#e7f3f6')
    paint(s, 'head', 'front', 2, 7, 4, 1, '#2a3a46')
    for p in ('body', 'arm_r', 'arm_l'):
        fill_part(s, p, '#1b1a1d', seed=2)
    paint(s, 'body', 'front', 2, 0, 4, 12, '#e8e6e2')
    paint(s, 'body', 'front', 3, 1, 2, 8, '#141416')
    paint(s, 'body', 'front', 6, 2, 1, 1, '#b8202a')
    for p in ('arm_r', 'arm_l'):
        paint(s, p, 'bottom', 0, 0, 4, 4, '#e2e0dc')
        for f in ('front', 'back', 'left', 'right'):
            paint(s, p, f, 0, 11, 4, 1, '#e2e0dc')
    for p in ('leg_r', 'leg_l'):
        fill_part(s, p, '#1e1a1b', seed=4)
        for f in ('front', 'back', 'left', 'right'):
            paint(s, p, f, 0, 11, 4, 1, '#2c2a2b')
    return s


def skin_checker_clown():
    """Red-capped head, yellow/black checker face, blue arms, black checker body, red legs."""
    s = new_skin()
    fill_part(s, 'head', '#f2efe6', seed=5)
    for f in ('front', 'back', 'left', 'right'):
        paint(s, 'head', f, 0, 0, 8, 2, '#d0242c')
    paint(s, 'head', 'top', 0, 0, 8, 8, '#d0242c')
    paint(s, 'head', 'front', 2, 3, 1, 1, '#151515')
    paint(s, 'head', 'front', 5, 3, 1, 1, '#151515')
    pattern_part(s, 'head', lambda f, w, h: checker_fn('#f4d23c', '#1b1b1b')(f, w, h), faces=['bottom'])
    for f in ('front', 'left', 'right', 'back'):
        u, v, w, h = region('head', f)
        ck = checker_fn('#f4d23c', '#1b1b1b')(f, w, 3)
        s[v + 5:v + 8, u:u + w, :3] = ck
    pattern_part(s, 'body', checker_fn('#3b3b3d', '#2a2a2c'))
    for p in ('arm_r', 'arm_l'):
        fill_part(s, p, '#2433c9', seed=6)
    for p in ('leg_r', 'leg_l'):
        pattern_part(s, p, checker_fn('#e0262e', '#a3141c'))
    return s


def skin_solid(body, head=None, legs=None, arms=None, face=True, eye='#ffffff', pupil='#000000', mouth=None, seed=0):
    s = new_skin()
    head = head or body
    legs = legs or body
    arms = arms or body
    fill_part(s, 'head', head, seed=seed)
    fill_part(s, 'body', body, seed=seed + 1)
    fill_part(s, 'arm_r', arms, seed=seed + 2)
    fill_part(s, 'arm_l', arms, seed=seed + 3)
    fill_part(s, 'leg_r', legs, seed=seed + 4)
    fill_part(s, 'leg_l', legs, seed=seed + 5)
    if face:
        face_simple(s, eye, pupil, mouth)
    return s


def skin_purple_king(crown=False):
    s = skin_solid('#7a2fd8', head='#8c3ae6', face=False, seed=10)
    paint(s, 'head', 'front', 2, 3, 1, 2, '#1a0d2c')
    paint(s, 'head', 'front', 5, 3, 1, 2, '#1a0d2c')
    paint(s, 'head', 'front', 2, 6, 4, 1, '#1a0d2c')
    paint(s, 'head', 'front', 1, 6, 1, 1, '#1a0d2c')
    paint(s, 'head', 'front', 6, 6, 1, 1, '#1a0d2c')
    if crown:
        for f in ('front', 'back', 'left', 'right'):
            paint(s, 'head', f, 0, 0, 8, 1, '#f2c53d')
    return s


def skin_purple_suit(crown=False):
    """Purple head with dark navy suit (shot 5/6)."""
    s = skin_solid('#1d2140', head='#6a2bc4', arms='#1f2448', legs='#181b33', face=False, seed=20)
    paint(s, 'head', 'front', 1, 3, 2, 2, '#e8e4ff')
    paint(s, 'head', 'front', 5, 3, 2, 2, '#e8e4ff')
    paint(s, 'head', 'front', 2, 6, 4, 1, '#2a0e52')
    paint(s, 'body', 'front', 3, 0, 2, 5, '#cfd2e6')
    for p in ('arm_r', 'arm_l'):
        for f in ('front', 'back', 'left', 'right'):
            paint(s, p, f, 0, 10, 4, 2, '#6a2bc4')
    if crown:
        for f in ('front', 'back', 'left', 'right'):
            paint(s, 'head', f, 0, 0, 8, 1, '#f0c23a')
    return s


def skin_white_astronaut():
    s = skin_solid('#e9e9ec', face=False, seed=30)
    paint(s, 'head', 'front', 1, 2, 6, 4, '#2b2b30')
    paint(s, 'head', 'front', 2, 3, 3, 1, '#55555c')
    paint(s, 'body', 'front', 3, 3, 2, 2, '#9a9aa2')
    return s


def skin_red_hood():
    s = skin_solid('#151416', seed=40, face=False)
    paint(s, 'head', 'front', 1, 1, 6, 6, '#0d0c0e')
    paint(s, 'head', 'front', 2, 3, 1, 3, '#a8121a')
    paint(s, 'head', 'front', 1, 4, 1, 1, '#c8161f')
    paint(s, 'body', 'back', 1, 0, 6, 9, '#c01c22')
    paint(s, 'body', 'back', 2, 1, 4, 6, '#ee3a3a')
    paint(s, 'body', 'front', 2, 0, 4, 12, '#2a0b0e')
    for p in ('leg_r', 'leg_l'):
        for f in ('front', 'back', 'left', 'right'):
            paint(s, p, f, 0, 4, 4, 1, '#b8161d')
            paint(s, p, f, 0, 9, 4, 1, '#d7d7d7')
    for p in ('arm_r', 'arm_l'):
        for f in ('front', 'back', 'left', 'right'):
            paint(s, p, f, 1, 0, 1, 12, '#a8121a')
    return s


def skin_box_head():
    s = skin_solid('#18161a', head='#d98a7a', seed=50, face=False)
    paint(s, 'head', 'front', 1, 1, 6, 6, '#e8a493')
    paint(s, 'head', 'front', 2, 3, 1, 2, '#f7e9e2')
    paint(s, 'head', 'front', 5, 3, 1, 2, '#f7e9e2')
    paint(s, 'body', 'front', 1, 2, 6, 8, '#3a1418')
    paint(s, 'body', 'front', 2, 3, 1, 5, '#b8202a')
    return s


def skin_black_ninja():
    s = skin_solid('#151517', seed=60, face=False)
    paint(s, 'head', 'front', 1, 3, 2, 1, '#e8e8e8')
    paint(s, 'head', 'front', 5, 3, 2, 1, '#e8e8e8')
    paint(s, 'body', 'front', 3, 1, 2, 2, '#e0e0e0')
    return s


def skin_white_king():
    s = skin_solid('#ecebe6', head='#e6d2b2', seed=70, face=False)
    paint(s, 'head', 'front', 2, 4, 1, 1, '#2a1a10')
    paint(s, 'head', 'front', 5, 4, 1, 1, '#2a1a10')
    paint(s, 'head', 'front', 1, 6, 6, 2, '#c7a978')
    for f in ('front', 'back', 'left', 'right'):
        paint(s, 'head', f, 0, 0, 8, 2, '#f2c53d')
    paint(s, 'head', 'top', 0, 0, 8, 8, '#d9ae37')
    return s


def skin_blue_runner():
    s = skin_solid('#5a4fd0', head='#4c3fc4', arms='#6a62da', legs='#3f37a8', face=False, seed=80)
    paint(s, 'head', 'front', 1, 2, 6, 4, '#a7c4f3')
    paint(s, 'head', 'front', 2, 3, 1, 2, '#141436')
    paint(s, 'head', 'front', 5, 3, 1, 2, '#141436')
    return s


def skin_steve_like(shirt='#2aa7b5', pants='#3a3aa2', skin='#c69a7a', hair='#3b2617', seed=90):
    s = skin_solid(shirt, head=skin, arms=skin, legs=pants, face=False, seed=seed)
    for f in ('front', 'back', 'left', 'right'):
        paint(s, 'head', f, 0, 0, 8, 2, hair)
    paint(s, 'head', 'top', 0, 0, 8, 8, hair)
    paint(s, 'head', 'front', 1, 4, 2, 1, '#ffffff')
    paint(s, 'head', 'front', 5, 4, 2, 1, '#ffffff')
    paint(s, 'head', 'front', 2, 4, 1, 1, '#3c2f8c')
    paint(s, 'head', 'front', 5, 4, 1, 1, '#3c2f8c')
    for p in ('arm_r', 'arm_l'):
        for f in ('front', 'back', 'left', 'right', 'top'):
            paint(s, p, f, 0, 0, 4, 4, shirt)
    return s


def skin_diamond_armor():
    s = skin_solid('#5fd3d8', head='#61dce0', seed=100, face=False)
    rng = np.random.default_rng(5)
    for p in PARTS:
        for f in ('front', 'back', 'left', 'right', 'top'):
            u, v, w, h = region(p, f)
            m = rng.random((h, w)) < 0.35
            s[v:v + h, u:u + w, :3][m] = hexc('#a8f4f0')
            m2 = rng.random((h, w)) < 0.15
            s[v:v + h, u:u + w, :3][m2] = hexc('#2a9da6')
    paint(s, 'head', 'front', 1, 3, 6, 3, '#20444a')
    return s
