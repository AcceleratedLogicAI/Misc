"""Procedural 16x16 'skin' tiles for the blocky characters.

Each character gets its own set of tiles (head front/side/top, body
front/side, arm, leg) drawn from a small spec dictionary.  Nothing is loaded
from disk: every pixel is generated here.
"""
import numpy as np

T = 16


def _c(v):
    return np.array(v, np.float32)


def _noise(seed, amp=6.0):
    return np.random.default_rng(seed).normal(0, amp, (T, T, 1)).astype(np.float32)


def _fill(color, seed, amp=5.0):
    return np.clip(_c(color)[None, None, :] + _noise(seed, amp), 0, 255)


def _shade_edges(img, k=0.86):
    img[0, :] *= k
    img[-1, :] *= k
    return img


def head_front(spec, seed):
    """Head front: skin, hair on top rows, eyes, mouth."""
    img = _fill(spec.get('skin', (226, 190, 160)), seed, 4)
    hair = spec.get('hair')
    hat = spec.get('hat')
    if hair:
        rows = spec.get('hair_rows', 4)
        img[:rows] = _c(hair)[None, None, :] + _noise(seed + 1, 3)[:rows]
        # side burns
        img[:rows + 2, 0:2] = _c(hair)
        img[:rows + 2, -2:] = _c(hair)
    if hat:
        img[0:spec.get('hat_rows', 3), :] = _c(hat)[None, None, :] + _noise(seed + 2, 3)[:spec.get('hat_rows', 3)]
    ey = spec.get('eye_y', 7)
    ex = spec.get('eye_x', (3, 9))
    eyec = spec.get('eye', (30, 30, 40))
    ew = spec.get('eye_w', 2)
    for x0 in ex:
        img[ey:ey + 2, x0:x0 + ew] = _c(eyec)
        if spec.get('eye_glow'):
            img[ey:ey + 2, x0:x0 + ew] = _c(eyec)
    if spec.get('brow'):
        img[ey - 1, 2:6] = _c(spec['brow'])
        img[ey - 1, 10:14] = _c(spec['brow'])
    my = spec.get('mouth_y', 11)
    if spec.get('mouth', True):
        img[my, 5:11] = _c(spec.get('mouth_c', (120, 70, 65)))
    if spec.get('mask'):
        img[6:14, :] = _c(spec['mask'])[None, None, :] + _noise(seed + 5, 4)[6:14]
    if spec.get('pattern') == 'checker':
        pal = spec.get('checker', [(30, 30, 30), (230, 200, 70)])
        for y in range(6, 15):
            for x in range(T):
                img[y, x] = _c(pal[((x // 2) + (y // 2)) % 2])
    if spec.get('beard'):
        img[12:, :] = _c(spec['beard'])[None, None, :] + _noise(seed + 6, 4)[12:]
    return np.clip(_shade_edges(img), 0, 255)


def head_side(spec, seed):
    img = _fill(spec.get('skin', (226, 190, 160)), seed, 4)
    hair = spec.get('hair')
    if hair:
        rows = spec.get('hair_rows', 4)
        img[:rows + 2] = _c(hair)[None, None, :] + _noise(seed + 1, 3)[:rows + 2]
    if spec.get('hat'):
        img[0:spec.get('hat_rows', 3), :] = _c(spec['hat'])
    if spec.get('mask'):
        img[6:14, :] = _c(spec['mask'])
    if spec.get('ear'):
        img[7:10, 6:10] = _c(spec['ear'])
    if spec.get('pattern') == 'checker':
        pal = spec.get('checker', [(30, 30, 30), (230, 200, 70)])
        for y in range(6, 15):
            for x in range(T):
                img[y, x] = _c(pal[((x // 2) + (y // 2)) % 2])
    return np.clip(_shade_edges(img), 0, 255)


def head_top(spec, seed):
    col = spec.get('hat') or spec.get('hair') or spec.get('skin', (226, 190, 160))
    img = _fill(col, seed, 4)
    if spec.get('hat_top'):
        img[:, :] = _c(spec['hat_top'])
    if spec.get('crown'):
        img[2:12, 2:14] = _c(spec['crown'])
        for x in range(2, 14, 4):
            img[0:2, x] = _c(spec['crown'])
    return np.clip(_shade_edges(img), 0, 255)


def body_front(spec, seed):
    img = _fill(spec.get('cloth', (60, 60, 70)), seed, 5)
    if spec.get('cloth2'):
        img[0:3, :] = _c(spec['cloth2'])
        img[0:3, :] += _noise(seed + 1, 4)[0:3]
    if spec.get('stripe'):
        img[3:6, :] = _c(spec['stripe'])
    if spec.get('tie'):
        img[2:12, 7:9] = _c(spec['tie'])
    if spec.get('belt'):
        img[10:12, :] = _c(spec['belt'])
    if spec.get('emblem'):
        img[4:8, 5:11] = _c(spec['emblem'])
    if spec.get('apron'):
        img[6:16, 3:13] = _c(spec['apron'])
    return np.clip(_shade_edges(img), 0, 255)


def body_side(spec, seed):
    img = _fill(spec.get('cloth', (60, 60, 70)), seed, 5)
    if spec.get('cloth2'):
        img[0:3, :] = _c(spec['cloth2'])
    if spec.get('belt'):
        img[10:12, :] = _c(spec['belt'])
    return np.clip(_shade_edges(img), 0, 255)


def arm_tex(spec, seed):
    img = _fill(spec.get('sleeve', spec.get('cloth', (60, 60, 70))), seed, 5)
    if spec.get('sleeve2'):
        img[0:4, :] = _c(spec['sleeve2'])
    img[11:16, :] = _c(spec.get('hand', spec.get('skin', (226, 190, 160)))) + _noise(seed + 2, 4)[11:16]
    return np.clip(_shade_edges(img), 0, 255)


def leg_tex(spec, seed):
    img = _fill(spec.get('pants', (48, 48, 58)), seed, 5)
    if spec.get('pattern') == 'checker_leg':
        pal = spec.get('checker_leg', [(180, 40, 40), (30, 30, 30)])
        for y in range(T):
            for x in range(T):
                img[y, x] = _c(pal[((x // 2) + (y // 2)) % 2])
    img[12:16, :] = _c(spec.get('shoes', spec.get('pants', (48, 48, 58)))) + _noise(seed + 3, 4)[12:16]
    return np.clip(_shade_edges(img), 0, 255)


# ---------------------------------------------------------------------------
# character roster (loosely following the reference video cast)
# ---------------------------------------------------------------------------
CHARACTERS = {
    'shadow': dict(skin=(92, 148, 178), eye=(20, 20, 28), eye_y=6, eye_x=(3, 9),
                   hair=(26, 34, 46), hair_rows=3, cloth=(28, 28, 32),
                   sleeve=(30, 30, 34), pants=(22, 22, 26), tie=(170, 40, 50),
                   mouth_c=(40, 60, 80), mouth=True, hat=None),
    'checker': dict(skin=(238, 236, 230), hat=(198, 46, 40), hat_rows=3,
                    hair=(30, 30, 30), hair_rows=2, pattern='checker',
                    checker=[(36, 32, 24), (236, 210, 80)],
                    cloth=(58, 66, 170), cloth2=(150, 150, 160),
                    sleeve=(40, 46, 140), pants=(180, 40, 40),
                    pattern_leg='checker_leg',
                    checker_leg=[(186, 44, 40), (30, 30, 30)],
                    shoes=(40, 40, 40), mouth=True, mouth_y=12),
    'wizard': dict(skin=(44, 36, 78), eye=(220, 60, 80), eye_y=6, eye_x=(3, 8),
                   eye_glow=True, hair=(30, 24, 60), hair_rows=2,
                   cloth=(44, 34, 92), cloth2=(78, 60, 160), stripe=(210, 180, 70),
                   sleeve=(40, 30, 84), pants=(30, 24, 62), crown=(226, 200, 90),
                   hat=(60, 44, 120), hat_rows=1, hat_top=(226, 200, 90),
                   mouth_c=(150, 40, 60), mouth=True),
    'robot': dict(skin=(226, 232, 238), eye=(40, 90, 140), eye_y=6, eye_x=(3, 9),
                  hair=(226, 232, 238), hair_rows=1, cloth=(236, 238, 242),
                  cloth2=(200, 206, 214), sleeve=(240, 242, 246),
                  pants=(225, 230, 236), mouth_c=(150, 160, 175),
                  stripe=(180, 190, 200)),
    'knight': dict(skin=(36, 34, 42), eye=(240, 60, 50), eye_y=6, eye_x=(3, 9),
                   eye_glow=True, hair=(20, 20, 24), hair_rows=2,
                   cloth=(32, 30, 36), cloth2=(180, 140, 60),
                   sleeve=(30, 28, 34), pants=(26, 24, 30),
                   stripe=(210, 168, 72), emblem=(226, 60, 50), belt=(210, 168, 72),
                   mask=None, mouth=False),
    'king': dict(skin=(232, 202, 172), eye=(40, 40, 60), eye_y=6, eye_x=(3, 9),
                 hair=(240, 226, 140), hair_rows=3, cloth=(240, 238, 232),
                 cloth2=(226, 200, 96), stripe=(226, 200, 96),
                 sleeve=(238, 236, 228), pants=(236, 232, 224),
                 crown=(248, 216, 96), hat=(240, 226, 140), hat_rows=2,
                 beard=(240, 226, 140), mouth_c=(150, 100, 90)),
    'conexion': dict(skin=(120, 226, 236), eye=(20, 60, 80), eye_y=6, eye_x=(3, 9),
                     hair=(60, 190, 210), hair_rows=3, cloth=(90, 200, 220),
                     cloth2=(60, 170, 200), sleeve=(80, 190, 215),
                     pants=(50, 150, 180), stripe=(200, 250, 255)),
    'blueknight': dict(skin=(70, 120, 220), eye=(180, 240, 255), eye_y=6,
                       eye_x=(3, 9), eye_glow=True, hair=(40, 70, 160),
                       hair_rows=2, cloth=(46, 70, 160), cloth2=(120, 180, 240),
                       sleeve=(42, 66, 150), pants=(36, 56, 130),
                       stripe=(190, 230, 255), belt=(200, 220, 250)),
    'pink': dict(skin=(242, 200, 206), eye=(60, 40, 50), eye_y=6, eye_x=(3, 9),
                 hair=(210, 140, 160), hair_rows=3, cloth=(232, 220, 226),
                 cloth2=(200, 150, 170), sleeve=(236, 224, 230),
                 pants=(70, 60, 70), mouth_c=(180, 110, 120)),
    'gold': dict(skin=(214, 176, 120), eye=(40, 30, 20), eye_y=6, eye_x=(3, 9),
                 hair=(40, 30, 20), hair_rows=3, cloth=(60, 50, 40),
                 cloth2=(212, 170, 70), sleeve=(58, 48, 38),
                 pants=(48, 40, 32), stripe=(212, 170, 70)),
}


def character_tiles(name):
    """Return list of (tile_name, 16x16 array) for one character."""
    spec = CHARACTERS[name]
    fns = [
        (f'sk_{name}_head_f', lambda s: head_front(spec, s)),
        (f'sk_{name}_head_s', lambda s: head_side(spec, s)),
        (f'sk_{name}_head_t', lambda s: head_top(spec, s)),
        (f'sk_{name}_body_f', lambda s: body_front(spec, s)),
        (f'sk_{name}_body_s', lambda s: body_side(spec, s)),
        (f'sk_{name}_arm', lambda s: arm_tex(spec, s)),
        (f'sk_{name}_leg', lambda s: leg_tex(spec, s)),
    ]
    return fns


def all_character_tiles():
    out = []
    for name in CHARACTERS:
        out.extend(character_tiles(name))
    return out
