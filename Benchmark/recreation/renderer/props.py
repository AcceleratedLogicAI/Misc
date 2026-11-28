"""
props.py -- the scene library: palette, characters, trees, buildings, castle,
the FFA arena courtyard and the overhead world map.

Everything is built from axis-aligned cuboids fed to voxelcore.Scene.
Units are roughly "a player is 1.8 tall".
"""
import math
import random
import numpy as np
import voxelcore as vc
from voxelcore import (TX_SOLID, TX_PLANKS, TX_LOG, TX_LOGTOP, TX_STONE, TX_COBBLE,
                       TX_BRICKS, TX_LEAVES, TX_GRASS_TOP, TX_GRASS_SIDE, TX_DIRT,
                       TX_PATH, TX_TILE, TX_WOOL, TX_METAL, TX_SKIN, TX_THATCH,
                       TX_GOLD, TX_GLASS, TX_BEAM, TX_STONEBRICK, TX_BARS,
                       TX_ENDSTONE, TX_RUG, TX_WATER, TX_LAMP, TX_FABRIC)

# ---------------------------------------------------------------------------
#  palettes
# ---------------------------------------------------------------------------
P = {
    'oak':      (0.50, 0.36, 0.20),
    'oak_dark': (0.34, 0.23, 0.13),
    'plank':    (0.72, 0.52, 0.31),
    'plank_d':  (0.55, 0.38, 0.22),
    'log':      (0.42, 0.29, 0.16),
    'spruce':   (0.26, 0.20, 0.11),
    'leaf':     (0.24, 0.52, 0.16),
    'leaf2':    (0.18, 0.42, 0.12),
    'leaf3':    (0.32, 0.60, 0.18),
    'leafdry':  (0.55, 0.60, 0.24),
    'stone':    (0.66, 0.66, 0.66),
    'stone_d':  (0.50, 0.50, 0.52),
    'stone_l':  (0.80, 0.80, 0.79),
    'cobble':   (0.50, 0.50, 0.51),
    'brick':    (0.55, 0.34, 0.28),
    'plaster':  (0.86, 0.82, 0.70),
    'plaster2': (0.78, 0.74, 0.62),
    'thatch':   (0.58, 0.46, 0.22),
    'slate':    (0.30, 0.32, 0.38),
    'slate_l':  (0.42, 0.45, 0.52),
    'grass':    (0.30, 0.56, 0.16),
    'grass_d':  (0.24, 0.47, 0.13),
    'dirt':     (0.45, 0.32, 0.20),
    'path':     (0.62, 0.50, 0.33),
    'terracotta': (0.62, 0.44, 0.32),
    'tile':     (0.74, 0.72, 0.66),
    'tile_d':   (0.58, 0.57, 0.54),
    'gold':     (1.00, 0.80, 0.24),
    'water':    (0.22, 0.42, 0.78),
    'white':    (0.92, 0.92, 0.92),
    'black':    (0.09, 0.09, 0.11),
    'aqua':     (0.30, 0.72, 0.78),
    'red':      (0.68, 0.16, 0.14),
    'purple':   (0.32, 0.20, 0.62),
    'purple_l': (0.46, 0.30, 0.80),
    'blue':     (0.16, 0.26, 0.70),
    'navy':     (0.10, 0.14, 0.36),
    'green':    (0.22, 0.45, 0.20),
    'lime':     (0.55, 0.78, 0.18),
    'cyan':     (0.35, 0.85, 0.85),
    'pink':     (0.88, 0.55, 0.62),
    'orange':   (0.86, 0.45, 0.14),
}


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


# ---------------------------------------------------------------------------
#  skins: 8x8 pixel face textures -> characters are built from pixel cubes
# ---------------------------------------------------------------------------
def _hash2(x, y, s):
    h = (x * 374761393 + y * 668265263 + s * 1442695040) & 0x7FFFFFFF
    h = (h ^ (h >> 13)) * 1274126177
    h = (h ^ (h >> 16)) & 0x7FFFFFFF
    return h / 2147483647.0


def _hash3(x, y, z, s):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1442695040) & 0x7FFFFFFF
    h = (h ^ (h >> 13)) * 1274126177
    h = (h ^ (h >> 16)) & 0x7FFFFFFF
    return h / 2147483647.0


def face_pixels(skin, seed=0):
    """8x8 albedo grid for the front of the head"""
    style = skin.get('style', 'plain')
    base = skin['face']
    px = [[base for _ in range(8)] for _ in range(8)]
    eye = skin.get('eye', (0.08, 0.08, 0.10))
    grain = skin.get('grain', 0.05)
    for r in range(8):
        for c in range(8):
            f = 1.0 - grain + 2 * grain * _hash2(c, r, seed)
            px[r][c] = tuple(min(1.0, x * f) for x in base)
    if style == 'plain':
        for c in (2, 5):
            px[3][c] = eye
            px[2][c] = eye
        return px
    if style == 'steve':
        for c in (2, 5):
            px[3][c] = (0.10, 0.10, 0.12)
        for c in (1, 2, 3, 4, 5, 6):
            px[6][c] = skin.get('mouth', (0.42, 0.26, 0.20))
        px[6][1] = (0.55, 0.34, 0.26); px[6][6] = (0.55, 0.34, 0.26)
        for c in (1, 2, 5, 6):
            px[2][c] = skin.get('brow', mix(base, (0.2, 0.15, 0.1), 0.5))
        return px
    if style == 'herobrine':
        px[3][2] = (0.86, 0.90, 0.92); px[3][5] = (0.86, 0.90, 0.92)
        px[6][3] = (0.30, 0.20, 0.16); px[6][4] = (0.30, 0.20, 0.16)
        return px
    if style == 'demon':  # hooded red eyes
        for c in (2, 5):
            px[3][c] = (1.0, 0.12, 0.10)
        for c in (1, 6):
            px[3][c] = (0.55, 0.05, 0.05)
        px[4][2] = (0.7, 0.1, 0.08); px[4][5] = (0.7, 0.1, 0.08)
        return px
    if style == 'crown':  # smiling mouth + crown handled outside
        for c in (2, 5):
            px[3][c] = eye
        for c in (3, 4):
            px[6][c] = (0.35, 0.18, 0.14)
        return px
    if style == 'slit':   # angry slanted eyes
        px[3][2] = eye; px[2][2] = eye
        px[3][5] = eye; px[2][5] = eye
        return px
    if style == 'glow':   # emissive eyes
        px[3][2] = (1.0, 0.85, 0.3); px[3][5] = (1.0, 0.85, 0.3)
        return px
    if style == 'herobrine_eyes':
        px[3][2] = (0.9, 0.95, 1.0); px[3][5] = (0.9, 0.95, 1.0)
        return px
    if style == 'checker':
        for r in range(8):
            for c in range(8):
                if r in (4, 5) or c in (0, 7):
                    px[r][c] = (0.95, 0.80, 0.15) if (r + c) % 2 else (0.12, 0.10, 0.10)
        return px
    if style == 'pumpkin':
        for r in range(1, 7):
            px[r][0] = (0.30, 0.16, 0.05)
            px[r][7] = (0.30, 0.16, 0.05)
        for c in (2, 5):
            px[3][c] = (0.10, 0.06, 0.02); px[4][c] = (0.1, 0.06, 0.02)
        for c in (2, 3, 4, 5):
            px[6][c] = (0.12, 0.07, 0.03)
        return px
    if style == 'tv':  # TV head: dark screen with a glint
        for r in range(8):
            for c in range(8):
                px[r][c] = mix((0.06, 0.07, 0.12), (0.16, 0.20, 0.30), _hash2(c, r, 9))
        for c in range(1, 7):
            px[1][c] = (0.55, 0.62, 0.72)
        px[2][2] = (0.85, 0.90, 0.98); px[2][3] = (0.7, 0.8, 0.9)
        return px
    if style == 'star':  # star face (purple mage)
        for r in range(8):
            for c in range(8):
                d = math.hypot(c - 3.5, r - 3.5)
                px[r][c] = mix((0.35, 0.18, 0.68), (0.62, 0.36, 0.95), max(0.0, 1 - d / 4.2))
        for c in (2, 5):
            px[3][c] = (1.0, 0.95, 0.55); px[4][c] = (1.0, 0.95, 0.55)
        return px
    if style == 'elite':  # black band with white eyes
        for c in range(8):
            px[2][c] = (0.06, 0.06, 0.07); px[3][c] = (0.06, 0.06, 0.07)
        px[2][2] = (0.92, 0.94, 0.96); px[2][5] = (0.92, 0.94, 0.96)
        return px
    if style == 'hood':
        for r in range(0, 4):
            for c in range(8):
                if _hash2(c, r, 4) > 0.35:
                    px[r][c] = mix((0.10, 0.10, 0.12), (0.24, 0.22, 0.26), _hash2(c, r, 5))
        for c in (2, 5):
            px[3][c] = eye
        for c in (3, 4):
            px[6][c] = (0.35, 0.10, 0.10)
        return px
    return px


def add_pixel_face(sc, skinmap, origin, size, yaw, seed=0, emissive_eyes=False, flip=False,
                   front_pos=False):
    """Place the 8x8 face as flush cuboids on the head's front face, aligned
    with the cell grid.  origin = (x0, y0, z_of_front_plane)."""
    x0, y0, z0 = origin
    s = size
    step = s / 8.0
    front = z0
    if flip:
        skinmap = [list(reversed(row)) for row in skinmap]
    for r in range(8):
        for c in range(8):
            col = skinmap[r][c]
            cx0 = x0 + c * step
            cy1 = y0 + s - r * step
            cy0 = cy1 - step
            is_eye = emissive_eyes and ((r == 3 and c in (2, 5)) or (r == 2 and c in (2, 5)))
            if front_pos:
                p0 = (cx0, cy0, front); p1 = (cx0 + step, cy1, front + 0.012)
            else:
                p0 = (cx0, cy0, front - 0.012); p1 = (cx0 + step, cy1, front)
            if is_eye:
                sc.add_emissive(p0, p1, col, (col[0] * 0.6, col[1] * 0.6, col[2] * 0.6),
                                tex=TX_SOLID)
            else:
                sc.add(p0, p1, col, tex=TX_SOLID)


# ---------------------------------------------------------------------------
#  character builder
# ---------------------------------------------------------------------------
CHAR_PRESETS = {
    'scarlet':     dict(face=(0.92, 0.72, 0.56), style='steve', hair=(0.55, 0.10, 0.10)),
    'herobrine':   dict(face=(0.72, 0.55, 0.42), style='herobrine', hair=(0.20, 0.14, 0.10)),
    'demon_king':  dict(face=(0.16, 0.14, 0.16), style='demon', hair=(0.10, 0.08, 0.10)),
    'necromancer': dict(face=(0.24, 0.20, 0.22), style='slit', hair=(0.14, 0.12, 0.14)),
    'the_golem':   dict(face=(0.98, 0.97, 0.93), style='glow', hair=(0.95, 0.95, 0.92)),
    'monarch':     dict(face=(0.86, 0.66, 0.52), style='crown', hair=(0.80, 0.72, 0.50)),
    'techno':      dict(face=(0.95, 0.88, 0.82), style='plain', hair=(0.92, 0.88, 0.80)),
    'night':       dict(face=(0.20, 0.18, 0.22), style='hood', hair=(0.14, 0.12, 0.16)),
    'nike':        dict(face=(0.94, 0.94, 0.94), style='plain', hair=(0.96, 0.96, 0.96)),
    'phantom':     dict(face=(0.86, 0.84, 0.80), style='plain', hair=(0.90, 0.90, 0.88)),
    'checkers':    dict(face=(0.93, 0.79, 0.14), style='checker', hair=(0.12, 0.10, 0.10)),
    'jack':        dict(face=(0.86, 0.52, 0.16), style='pumpkin', hair=(0.20, 0.30, 0.10)),
    'tvhead':      dict(face=(0.80, 0.80, 0.84), style='tv', hair=(0.55, 0.57, 0.60)),
    'stargirl':    dict(face=(0.40, 0.22, 0.75), style='star', hair=(0.32, 0.18, 0.62)),
    'elite':       dict(face=(0.88, 0.88, 0.90), style='elite', hair=(0.10, 0.10, 0.12)),
    'purple_mage': dict(face=(0.42, 0.22, 0.80), style='plain', hair=(0.36, 0.18, 0.72)),
    'white_king':  dict(face=(0.72, 0.56, 0.44), style='plain', hair=(0.90, 0.90, 0.88)),
}


def add_pixel_face_x(sc, skinmap, origin, size, right_pos=True, emissive_eyes=False):
    """place the 8x8 face on a +/-X facing head face; origin = (x_front, y0, z0)"""
    x0, y0, z0 = origin
    s = size
    step = s / 8.0
    for r in range(8):
        for c in range(8):
            col = skinmap[r][c]
            cz0 = z0 + c * step
            cy1 = y0 + s - r * step
            cy0 = cy1 - step
            is_eye = emissive_eyes and ((r == 3 and c in (2, 5)) or (r == 2 and c in (2, 5)))
            if right_pos:
                p0 = (x0, cy0, cz0); p1 = (x0 + 0.012, cy1, cz0 + step)
            else:
                p0 = (x0 - 0.012, cy0, cz0); p1 = (x0, cy1, cz0 + step)
            if is_eye:
                sc.add_emissive(p0, p1, col, (col[0]*0.6, col[1]*0.6, col[2]*0.6), tex=TX_SOLID)
            else:
                sc.add(p0, p1, col, tex=TX_SOLID)


def build_character(sc, preset, pos, yaw, scale=1.0, robe=False, hood=False, crown=None,
                    cape=None, sword=None, shield=None, armor=None, seed=7, walk=0.0,
                    lean=0.0, legs_together=False, torso=None, hat=None, tall=False,
                    sc_extra=1.0, held=None, anim=None):
    """Minecraft-proportioned character facing -Z, rotated by yaw.
    pos = feet centre."""
    x, y, z = pos
    k = scale
    L = 0.25 * k             # limb width
    HEAD = 0.50 * k
    TORSO_H = 0.75 * k
    LEG = 0.75 * k
    depth = 0.25 * k
    pres = CHAR_PRESETS[preset]
    face = face_pixels(pres, seed)
    hair = pres['hair']
    face_alb = pres['face']
    torso_col = torso if torso else pres.get('torso', mix(hair, (0.05, 0.05, 0.07), 0.2))
    legcol = (0.18, 0.16, 0.22) if robe else legcol_of(preset)
    armcol = armor if armor else pres.get('torso', hair)
    cs, sn = math.cos(yaw), math.sin(yaw)

    def W(lx, ly, lz):
        return (x + lx * cs - lz * sn, y + ly, z + lx * sn + lz * cs)

    def box(lx0, ly0, lz0, lx1, ly1, lz1, col, tex=TX_SOLID, **kw):
        a = W(lx0, ly0, lz0)
        b = W(lx1, ly1, lz1)
        return sc.add((min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2])),
                      (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2])),
                      col, tex=tex, bevel=0.015 * k, **kw)

    hip = LEG
    spread = 0.012 if legs_together else 0.0
    sw = 0.0 if not anim else anim.get('swing', 0.0)
    ph = 0.0 if not anim else anim.get('phase', 0.0)
    dz_l = math.sin(ph) * sw * 0.34 * k
    dz_r = -dz_l
    arm_l = -dz_l * 0.9
    arm_r = -dz_r * 0.9
    # legs (swing fore/aft for a walk cycle)
    for side in (-1, 1):
        lx0 = (-spread - L) if side < 0 else spread
        off = dz_l if side < 0 else dz_r
        box(lx0, 0.0, -depth * 0.5 + off, lx0 + L, hip, depth * 0.5 + off, legcol, tex=TX_FABRIC)
        box(lx0, 0.0, -depth * 0.58 + off, lx0 + L, 0.10 * k, depth * 0.55 + off,
            mix(legcol, (0, 0, 0), 0.45), tex=TX_FABRIC)
    if robe:
        box(-0.30 * k, 0.05 * k, -0.16 * k, 0.30 * k, hip + 0.08 * k, 0.16 * k, torso_col,
            tex=TX_FABRIC)
    # torso
    box(-L, hip, -depth * 0.5, L, hip + TORSO_H, depth * 0.5, torso_col, tex=TX_FABRIC)
    # arms (with hands)
    for side in (-1, 1):
        ax0 = L if side > 0 else -2 * L
        aoff = arm_l if side < 0 else arm_r
        box(ax0, hip, -depth * 0.5 + aoff, ax0 + L, hip + TORSO_H, depth * 0.5 + aoff, armcol,
            tex=TX_FABRIC)
        box(ax0 + 0.005, hip - 0.075 * k, -depth * 0.46 + aoff, ax0 + L - 0.005,
            hip + 0.05 * k, depth * 0.46 + aoff, face_alb, tex=TX_SKIN)
    # head
    hy0 = hip + TORSO_H
    box(-HEAD * 0.5, hy0, -depth * 0.5, HEAD * 0.5, hy0 + HEAD, depth * 0.5, hair, tex=TX_SKIN)
    # hair cap (top + back sides)
    box(-HEAD * 0.5 - 0.004, hy0 + HEAD * 0.72, -depth * 0.5 - 0.004,
        HEAD * 0.5 + 0.004, hy0 + HEAD + 0.006, depth * 0.5 + 0.004,
        mix(hair, (0, 0, 0), 0.30), tex=TX_SOLID)
    # face plate: front is -Z in local space.  The head box is an AABB of the
    # rotated cube, so place the plate flush with that AABB.
    hw = HEAD * 0.5
    ex = abs(hw * cs) + abs(depth * 0.5 * sn)
    ez = abs(hw * sn) + abs(depth * 0.5 * cs)
    front_plus_z = cs < 0.0
    fw = 2 * ex
    em = pres.get('style') in ('demon', 'glow')
    if abs(sn) < 0.45:
        if front_plus_z:
            add_pixel_face(sc, face, (x - ex, hy0, z + ez), fw, yaw, seed=seed, flip=True,
                           emissive_eyes=em, front_pos=True)
        else:
            add_pixel_face(sc, face, (x - ex, hy0, z - ez), fw, yaw, seed=seed, emissive_eyes=em)
    elif abs(cs) < 0.45:
        if cs > 0:   # front points +X
            add_pixel_face_x(sc, face, (x + ex, hy0, z - ez), fw, right_pos=True, emissive_eyes=em)
        else:
            add_pixel_face_x(sc, face, (x - ex, hy0, z - ez), fw, right_pos=False, emissive_eyes=em)
    else:
        if front_plus_z:
            sc.add((x - ex, hy0, z + ez), (x + ex, hy0 + HEAD, z + ez + 0.012), face_alb, tex=TX_SKIN)
        else:
            sc.add((x - ex, hy0, z - ez - 0.012), (x + ex, hy0 + HEAD, z - ez), face_alb, tex=TX_SKIN)
    hz = depth * 0.5
    if hat:
        box(-HEAD * 0.5 - 0.10, hy0 + HEAD - 0.02, -hz - 0.10, HEAD * 0.5 + 0.10,
            hy0 + HEAD + 0.04, hz + 0.10, hat, tex=TX_FABRIC)
        box(-HEAD * 0.34, hy0 + HEAD + 0.04, -hz + 0.04, HEAD * 0.34, hy0 + HEAD + 0.30,
            hz - 0.04, mix(hat, (0, 0, 0), 0.25), tex=TX_FABRIC)
    if crown:
        box(-HEAD * 0.5 - 0.015, hy0 + HEAD, -hz - 0.015, HEAD * 0.5 + 0.015,
            hy0 + HEAD + 0.09 * k, hz + 0.015, P['gold'], tex=TX_GOLD, spec=0.3, rough=0.4)
        for i in range(4):
            cx0 = -HEAD * 0.5 - 0.015 + (HEAD + 0.03) * i / 4.0
            box(cx0 + 0.008, hy0 + HEAD + 0.09 * k, -hz - 0.015, cx0 + 0.055 * k,
                hy0 + HEAD + 0.20 * k, hz + 0.015, P['gold'], tex=TX_GOLD, spec=0.3)
    if cape:
        box(-L - 0.02, hip - 0.12, depth * 0.5, L + 0.02, hip + TORSO_H - 0.05,
            depth * 0.5 + 0.10, cape, tex=TX_FABRIC)
    if held == 'sword':
        hx = 2 * L + 0.07
        p0 = W(L + 0.06, hip + 0.05, -0.04)
        p1 = W(L + 0.14, hip + 0.9, 0.04)
        sc.add((min(p0[0], p1[0]), p0[1], min(p0[2], p1[2])),
               (max(p0[0], p1[0]), p1[1], max(p0[2], p1[2])), (0.82, 0.86, 0.9), tex=TX_METAL,
               spec=0.6, rough=0.3)
    return hip + TORSO_H + HEAD


def yaw_face(pos, target):
    """yaw so that a character at pos faces target"""
    dx = target[0] - pos[0]
    dz = target[2] - pos[2]
    return math.atan2(dx, -dz)


def legcol_of(preset):
    pres = CHAR_PRESETS.get(preset, {})
    return pres.get('legs', P['black'])



# ---------------------------------------------------------------------------
#  simple upright character (used at crowd distance)
# ---------------------------------------------------------------------------
def build_crowd_player(sc, pos, yaw, skin_col, legs_col, scale=1.0):
    x, y, z = pos
    sc_ = scale
    L = 0.44
    HEAD = 0.50
    hip = 0.74 * sc_
    depth = 0.30
    # legs
    sc.add((x - 0.24, y, z - depth * 0.5), (x - 0.02, y + hip, z + depth * 0.5),
           legs_col, tex=TX_FABRIC, bevel=0.02)
    sc.add((x + 0.02, y, z - depth * 0.5), (x + 0.24, y + hip, z + depth * 0.5),
           legs_col, tex=TX_FABRIC, bevel=0.02)
    # torso
    sc.add((x - 0.42, y + hip, z - depth * 0.5), (x + 0.42, y + hip + 0.74, z + depth * 0.5),
           skin_col, tex=TX_FABRIC, bevel=0.02)
    # arms
    sc.add((x - 0.60, y + hip + 0.02, z - depth * 0.5), (x - 0.44, y + hip + 0.72, z + depth * 0.5),
           skin_col, tex=TX_FABRIC, bevel=0.02)
    sc.add((x + 0.44, y + hip + 0.02, z - depth * 0.5), (x + 0.60, y + hip + 0.72, z + depth * 0.5),
           skin_col, tex=TX_FABRIC, bevel=0.02)
    # head
    hy = y + hip + 0.74
    sc.add((x - 0.25, hy, z - 0.25), (x + 0.25, hy + HEAD, z + 0.25), P['dirt'], tex=TX_SOLID, bevel=0.02)
    return hy + HEAD


# ---------------------------------------------------------------------------
#  nature
# ---------------------------------------------------------------------------
def build_oak(sc, pos, size=1.0, seed=1, lean=0.0):
    x, y, z = pos
    rnd = random.Random(seed)
    h = 5.2 * size
    tw = 0.55 * size
    sc.add((x - tw, y, z - tw), (x + tw, y + h, z + tw), P['log'], tex=TX_LOG, bevel=0.02,
           textop=TX_LOGTOP)
    # canopy: overlapping blobs
    blobs = []
    for i in range(6):
        a = i * 2 * math.pi / 6 + rnd.uniform(-0.4, 0.4)
        rr = rnd.uniform(0.6, 1.7) * size
        bx = x + math.cos(a) * rr
        bz = z + math.sin(a) * rr
        by = y + h * rnd.uniform(0.86, 1.08)
        r = rnd.uniform(1.15, 1.65) * size
        blobs.append((bx, by, bz, r))
    blobs.append((x, y + h * 1.00, z, 1.95 * size))
    for i, (bx, by, bz, r) in enumerate(blobs):
        col = P['leaf3'] if i % 3 == 0 else (P['leaf'] if i % 3 == 1 else P['leaf2'])
        sc.add((bx - r, by - r * 0.7, bz - r), (bx + r, by + r * 0.8, bz + r), col,
               tex=TX_LEAVES, bevel=0.0, noise=0.25)
    # hanging light
    if rnd.random() < 0.5:
        sc.add_emissive((x + 0.3, y + h * 0.55, z + 0.3), (x + 0.55, y + h * 0.55 + 0.25, z + 0.55),
                        (0.9, 0.85, 0.7), (0.5, 0.45, 0.3), tex=TX_LAMP)


def build_spruce(sc, pos, size=1.0, seed=1):
    x, y, z = pos
    h = 15.0 * size
    tw = 0.26 * size
    sc.add((x - tw, y, z - tw), (x + tw, y + h, z + tw), P['spruce'], tex=TX_LOG, bevel=0.02)
    rnd = random.Random(seed)
    tiers = 16
    for i in range(tiers):
        t = i / (tiers - 1.0)
        ty = y + h * (0.16 + 0.80 * t)
        r = (2.35 * (1.0 - t) ** 1.55 + 0.18) * size
        r *= 0.90 + 0.18 * rnd.random()
        col = mix(P['leaf2'], P['leaf3'], 0.10 + 0.60 * t)
        sc.add((x - r, ty, z - r), (x + r, ty + 0.55 * size, z + r), col, tex=TX_LEAVES,
               bevel=0.0, noise=0.20)


def build_bush(sc, pos, size=1.0, seed=3):
    x, y, z = pos
    r = 0.8 * size
    sc.add((x - r, y, z - r), (x + r, y + r * 1.4, z + r), P['leaf'], tex=TX_LEAVES, noise=0.3)


def build_grass_tuft(sc, pos, seed=1):
    x, y, z = pos
    rnd = random.Random(seed)
    for i in range(3):
        hgt = rnd.uniform(0.30, 0.62)
        ox = rnd.uniform(-0.16, 0.16)
        oz = rnd.uniform(-0.16, 0.16)
        w = rnd.uniform(0.03, 0.06)
        sc.add((x + ox - w, y, z + oz - w), (x + ox + w, y + hgt, z + oz + w),
               mix(P['leaf'], P['leaf3'], rnd.random()), tex=TX_LEAVES, bevel=0.0)


def build_flower(sc, pos, col, seed=1):
    x, y, z = pos
    sc.add((x - 0.02, y, z - 0.02), (x + 0.02, y + 0.34, z + 0.02), P['leaf2'])
    sc.add((x - 0.09, y + 0.34, z - 0.09), (x + 0.09, y + 0.50, z + 0.09), col, tex=TX_WOOL,
           bevel=0.02)


# ---------------------------------------------------------------------------
#  buildings
# ---------------------------------------------------------------------------
def build_house(sc, pos, w=7.0, d=6.0, h=4.2, yaw=0.0, roof='thatch', seed=1,
                trim=P['plank'], walls=P['plaster'], floor_y=0.0):
    """Timber-framed house: stone base, plaster walls, timber beams, gable roof."""
    x, y, z = pos
    rnd = random.Random(seed)
    cs, sn = math.cos(yaw), math.sin(yaw)

    def R(lx, lz):
        return (x + lx * cs - lz * sn, z + lx * sn + lz * cs)

    def addbox(lx0, ly0, lz0, lx1, ly1, lz1, col, tex=TX_SOLID, **kw):
        a = R(lx0, lz0); b = R(lx1, lz1)
        sc.add((min(a[0], b[0]), y + ly0, min(a[1], b[1])),
               (max(a[0], b[0]), y + ly1, max(a[1], b[1])), col, tex=tex, **kw)

    hw, hd = w * 0.5, d * 0.5
    # stone foundation
    addbox(-hw, 0, -hd, hw, 0.7, hd, P['stone'], tex=TX_STONEBRICK, bevel=0.03)
    # walls
    addbox(-hw + 0.05, 0.7, -hd + 0.05, hw - 0.05, h, hd - 0.05, walls, tex=TX_SOLID, bevel=0.02)
    # timber frame posts
    for lx in (-hw + 0.1, -hw * 0.35, hw * 0.35, hw - 0.1):
        addbox(lx - 0.12, 0.7, -hd - 0.01, lx + 0.12, h, -hd + 0.10, trim, tex=TX_PLANKS)
        addbox(lx - 0.12, 0.7, hd - 0.10, lx + 0.12, h, hd + 0.01, trim, tex=TX_PLANKS)
    addbox(-hw - 0.01, h - 0.22, -hd - 0.01, hw + 0.01, h, -hd + 0.10, trim, tex=TX_PLANKS)
    addbox(-hw - 0.01, h - 0.22, hd - 0.10, hw + 0.01, h, hd + 0.01, trim, tex=TX_PLANKS)
    addbox(-hw - 0.01, 2.2, -hd - 0.01, hw + 0.01, 2.36, -hd + 0.10, trim, tex=TX_PLANKS)
    # windows (glass + warm light)
    for wx in (-hw * 0.62, hw * 0.62):
        addbox(wx - 0.55, 2.6, -hd - 0.03, wx + 0.55, 3.5, -hd + 0.06,
               (0.55, 0.75, 0.85), tex=TX_GLASS, flag=1, rough=0.2, spec=0.8)
        addbox(wx - 0.55, 2.6, -hd + 0.06, wx + 0.55, 3.5, -hd + 0.10,
               (0.95, 0.75, 0.35), tex=TX_LAMP)
    # door
    addbox(-0.6, 0.7, -hd - 0.03, 0.6, 2.3, -hd + 0.08, P['oak_dark'], tex=TX_PLANKS)
    # gable roof
    roofcol = P['thatch'] if roof == 'thatch' else P['slate']
    rtex = TX_THATCH if roof == 'thatch' else TX_PLANKS
    steps = 4
    for i in range(steps):
        t = i / steps
        ry = h + t * 2.6
        ext = 0.55 * (1 - t) + 0.18
        addbox(-hw - 0.35, ry, -hd - ext, hw + 0.35, ry + 0.5, hd + ext,
               mix(roofcol, (0, 0, 0), t * 0.25), tex=rtex, bevel=0.02)
    # chimney
    cx = (-hw + 1.2) if rnd.random() < 0.5 else (hw - 1.2)
    addbox(cx - 0.5, h, hd * 0.25, cx + 0.5, h + 3.4, hd * 0.25 + 1.0, P['brick'], tex=TX_BRICKS)


def build_tower(sc, pos, r=1.7, h=9.0, seed=1, stone=True, roof=True):
    """square stone tower with crenellations + conical slate roof"""
    x, y, z = pos
    col = P['stone_l'] if stone else P['plaster']
    sc.add((x - r, y, z - r), (x + r, y + h, z + r), col, tex=TX_STONEBRICK, bevel=0.03)
    # stone bands
    sc.add((x - r - 0.06, y + h * 0.42, z - r - 0.06), (x + r + 0.06, y + h * 0.42 + 0.28, z + r + 0.06),
           P['stone'], tex=TX_STONEBRICK)
    sc.add((x - r - 0.06, y + h - 0.3, z - r - 0.06), (x + r + 0.06, y + h, z + r + 0.06),
           P['stone'], tex=TX_STONEBRICK)
    # arrow slits
    for i in range(3):
        wy = y + 1.8 + i * (h - 3.4) / 3.0
        for (sx, sz) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            if sx == 0:
                sc.add((x - 0.16, wy, z + sz * r - 0.04), (x + 0.16, wy + 0.7, z + sz * r + 0.04),
                       (0.08, 0.09, 0.11), tex=TX_SOLID)
            else:
                sc.add((x + sx * r - 0.04, wy, z - 0.16), (x + sx * r + 0.04, wy + 0.7, z + 0.16),
                       (0.08, 0.09, 0.11), tex=TX_SOLID)
    # crenellations along the perimeter
    n = max(4, int(r * 2 / 0.9))
    for i in range(n):
        t = -r + (i + 0.5) * (2 * r / n)
        for (px, pz, w, d) in ((x + t, z - r, 0.34, 0.34), (x + t, z + r, 0.34, 0.34),
                               (x - r, z + t, 0.34, 0.34), (x + r, z + t, 0.34, 0.34)):
            sc.add((px - w, y + h, pz - d), (px + w, y + h + 0.5, pz + d), col,
                   tex=TX_STONEBRICK, bevel=0.02)
    if roof:
        sc.add((x - r * 1.12, y + h + 0.5, z - r * 1.12), (x + r * 1.12, y + h + 0.85, z + r * 1.12),
               P['slate'], tex=TX_PLANKS, bevel=0.03)
        sc.add((x - r * 0.72, y + h + 0.85, z - r * 0.72), (x + r * 0.72, y + h + 1.9, z + r * 0.72),
               P['slate_l'], tex=TX_PLANKS, bevel=0.03)
        sc.add((x - r * 0.34, y + h + 1.9, z - r * 0.34), (x + r * 0.34, y + h + 3.1, z + r * 0.34),
               P['slate'], tex=TX_PLANKS, bevel=0.03)
        sc.add_emissive((x - 0.09, y + h + 3.1, z - 0.09), (x + 0.09, y + h + 3.6, z + 0.09),
                        P['gold'], (0.55, 0.42, 0.15))


def build_wall(sc, a, b, h=2.2, thick=0.55, col=None, tex=TX_STONEBRICK, crenel=True):
    """wall segment between two ground points"""
    col = col or P['stone']
    ax, az = a; bx, bz = b
    dx, dz = bx - ax, bz - az
    if abs(dx) > abs(dz):
        sc.add((min(ax, bx), 0, az - thick * 0.5), (max(ax, bx), h, az + thick * 0.5),
               col, tex=tex, bevel=0.02)
        if crenel:
            n = max(2, int(abs(dx) / 1.5))
            for i in range(n):
                t = (i + 0.3) / n
                cx = ax + dx * t
                sc.add((cx - 0.3, h, az - thick * 0.5), (cx + 0.3, h + 0.42, az + thick * 0.5),
                       col, tex=tex, bevel=0.02)
    else:
        sc.add((ax - thick * 0.5, 0, min(az, bz)), (ax + thick * 0.5, h, max(az, bz)),
               col, tex=tex, bevel=0.02)
        if crenel:
            n = max(2, int(abs(dz) / 1.5))
            for i in range(n):
                t = (i + 0.3) / n
                cz = az + dz * t
                sc.add((ax - thick * 0.5, h, cz - 0.3), (ax + thick * 0.5, h + 0.42, cz + 0.3),
                       col, tex=tex, bevel=0.02)


# ---------------------------------------------------------------------------
#  the hub castle (stone sprite castle: keep + 2 towers + curtain wall)
# ---------------------------------------------------------------------------
def build_castle(sc, pos, yaw=0.0):
    """the hub castle: tall keep with steep slate roof, symmetric wings,
    paired spires, curtain wall and a gatehouse -- the postcard silhouette."""
    x, y, z = pos
    # courtyard / plinth
    sc.add((x - 20, y, z - 20), (x + 20, y + 0.3, z + 20), P['stone'], tex=TX_STONEBRICK, pitch=0.6)
    sc.add((x - 16, y + 0.3, z - 16), (x + 16, y + 0.36, z + 16), P['tile'], tex=TX_TILE, pitch=0.5)
    # curtain wall + battlements
    for (a, b) in (((-20, -20), (20, -20)), ((20, -20), (20, 20)), ((20, 20), (-20, 20)),
                   ((-20, 20), (-20, -20))):
        build_wall(sc, (x + a[0], z + a[1]), (x + b[0], z + b[1]), h=5.0, thick=1.1,
                   col=P['stone'], crenel=True)
    # gatehouse (front)
    sc.add((x - 5.0, y, z + 18.9), (x + 5.0, y + 8.5, z + 21.0), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.04)
    sc.add((x - 1.9, y, z + 18.8), (x + 1.9, y + 5.2, z + 19.2), P['oak_dark'], tex=TX_PLANKS)
    for i in range(6):
        sc.add((x - 5.0 + i * 1.72, y + 8.5, z + 18.95), (x - 4.3 + i * 1.72, y + 9.3, z + 21.0),
               P['stone'], tex=TX_STONEBRICK, bevel=0.02)
    # flanking spires
    for sx in (-1, 1):
        build_tower(sc, (x + sx * 7.4, y, z + 19.0), r=2.1, h=13.5)
    # main keep: broad body with steep roof
    sc.add((x - 7.0, y + 0.3, z - 6.0), (x + 7.0, y + 16.0, z + 6.0), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.04)
    # corner quoins / buttresses
    for sx in (-1, 1):
        for sz in (-1, 1):
            sc.add((x + sx * 7.0 - 0.5, y + 0.3, z + sz * 6.0 - 0.5),
                   (x + sx * 7.0 + 0.5, y + 16.0, z + sz * 6.0 + 0.5), P['stone'],
                   tex=TX_STONEBRICK, bevel=0.03)
    # windows (two rows, warm lit)
    for row, wy in enumerate((6.8, 10.6)):
        for i in range(5):
            wx = x - 4.6 + i * 2.3
            sc.add((wx - 0.5, y + wy, z + 5.95), (wx + 0.5, y + wy + 1.9, z + 6.05),
                   (0.06, 0.07, 0.09), tex=TX_SOLID)
            sc.add((wx - 0.36, y + wy + 0.18, z + 6.0), (wx + 0.36, y + wy + 1.6, z + 6.06),
                   (0.95, 0.70, 0.32), tex=TX_LAMP, flag=2)
    # battlement + steep roof
    for i in range(7):
        sc.add((x - 7.2 + i * 2.4, y + 16.0, z + 5.5), (x - 6.6 + i * 2.4, y + 16.8, z + 6.4),
               P['stone'], tex=TX_STONEBRICK, bevel=0.02)
    sc.add((x - 7.6, y + 16.0, z - 6.6), (x + 7.6, y + 17.1, z + 6.6), P['slate'],
           tex=TX_PLANKS, bevel=0.03)
    sc.add((x - 5.4, y + 17.1, z - 4.8), (x + 5.4, y + 20.4, z + 4.8), P['slate_l'],
           tex=TX_PLANKS, bevel=0.03)
    sc.add((x - 3.0, y + 20.4, z - 2.8), (x + 3.0, y + 24.6, z + 2.8), P['slate'],
           tex=TX_PLANKS, bevel=0.03)
    sc.add((x - 1.0, y + 24.6, z - 1.0), (x + 1.0, y + 28.2, z + 1.0), P['slate_l'],
           tex=TX_PLANKS, bevel=0.03)
    # roof ridges + dormers
    for i in range(5):
        t = i / 4.0
        rw = 7.6 * (1 - t) + 1.2 * t
        sc.add((x - rw, y + 17.1 + t * 7.5, z - rw * 0.86),
               (x + rw, y + 17.35 + t * 7.5, z - rw * 0.80), P['slate_l'], tex=TX_PLANKS,
               bevel=0.01)
        sc.add((x - rw, y + 17.1 + t * 7.5, z + rw * 0.80),
               (x + rw, y + 17.35 + t * 7.5, z + rw * 0.86), P['slate_l'], tex=TX_PLANKS,
               bevel=0.01)
    for sx in (-1, 1):
        dx = x + sx * 4.4
        sc.add((dx - 0.7, y + 19.0, z - 5.4), (dx + 0.7, y + 20.4, z - 4.6), P['stone'],
               tex=TX_STONEBRICK, bevel=0.02)
        sc.add((dx - 0.5, y + 19.2, z - 4.65), (dx + 0.5, y + 20.1, z - 4.55),
               (0.95, 0.70, 0.32), tex=TX_LAMP, flag=2)
    sc.add_emissive((x - 0.10, y + 28.2, z - 0.10), (x + 0.10, y + 29.1, z + 0.10),
                    P['gold'], (0.9, 0.7, 0.25))
    # wings left & right (gabled halls)
    for sx in (-1, 1):
        wx = x + sx * 12.5
        sc.add((wx - 4.0, y + 0.3, z - 10.0), (wx + 4.0, y + 10.5, z + 3.0), P['plaster'],
               tex=TX_SOLID, bevel=0.03)
        # timber framing
        for zz in (-10.0, -6.5, -3.0, 0.5):
            sc.add((wx - 4.05, y + 0.3, z + zz), (wx + 4.05, y + 10.5, z + zz + 0.28),
                   P['spruce'], tex=TX_LOG)
        for wy in (3.4, 6.6, 9.6):
            sc.add((wx - 4.05, y + wy, z - 10.05), (wx + 4.05, y + wy + 0.26, z + 3.05),
                   P['spruce'], tex=TX_LOG)
        # windows
        for i in range(3):
            for row in (4.2, 7.4):
                sc.add((wx - 3.0 + i * 2.2, y + row, z + 2.95), (wx - 1.9 + i * 2.2, y + row + 1.5, z + 3.05),
                       (0.06, 0.07, 0.09), tex=TX_SOLID)
                sc.add((wx - 2.9 + i * 2.2, y + row + 0.15, z + 3.0), (wx - 2.0 + i * 2.2, y + row + 1.35, z + 3.06),
                       (0.95, 0.70, 0.32), tex=TX_LAMP, flag=2)
        # steep roof
        for i in range(4):
            t = i / 4.0
            sc.add((wx - 4.6, y + 10.5 + t * 2.2, z - 10.6 + t * 0.4),
                   (wx + 4.6, y + 11.0 + t * 2.2, z + 3.6 - t * 0.4), 
                   mix(P['slate'], P['slate_l'], t * 0.6), tex=TX_PLANKS, bevel=0.02)
        sc.add((wx - 2.6, y + 13.7, z - 9.6), (wx + 2.6, y + 15.6, z + 2.6), P['slate_l'],
               tex=TX_PLANKS, bevel=0.02)
        sc.add((wx - 1.0, y + 15.6, z - 8.4), (wx + 1.0, y + 17.4, z + 1.4), P['slate'],
               tex=TX_PLANKS, bevel=0.02)
        # thin spire
        build_tower(sc, (wx + sx * 1.0, y + 15.6, z + 2.0), r=0.85, h=2.2, roof=True)
    # banners on the keep
    for sx in (-1, 1):
        sc.add((x + sx * 5.2 - 0.75, y + 11.0, z + 6.1), (x + sx * 5.2 + 0.75, y + 14.6, z + 6.22),
               P['red'] if sx < 0 else P['blue'], tex=TX_WOOL, bevel=0.02)
        sc.add((x + sx * 5.2 - 0.22, y + 12.6, z + 6.22), (x + sx * 5.2 + 0.22, y + 13.4, z + 6.30),
               P['gold'], tex=TX_GOLD)
    # courtyard props: lamps, fountain, market
    for (lx, lz) in ((-8, 10), (8, 10), (-8, 2), (8, 2)):
        sc.add((x + lx - 0.10, y + 0.36, z + lz - 0.10), (x + lx + 0.10, y + 3.4, z + lz + 0.10),
               P['black'], tex=TX_METAL)
        sc.add_emissive((x + lx - 0.24, y + 3.4, z + lz - 0.24), (x + lx + 0.24, y + 3.9, z + lz + 0.24),
                        (1.0, 0.9, 0.6), (0.9, 0.7, 0.35))
    sc.add((x - 2.0, y + 0.36, z + 8.0), (x + 2.0, y + 1.2, z + 12.0), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.04)
    sc.add((x - 1.6, y + 1.2, z + 8.4), (x + 1.6, y + 1.35, z + 11.6), P['water'], tex=TX_WATER,
           rough=0.2, spec=0.7)


def build_town(sc, origin=(0, 0, 0), seed=11):
    """The village at the pre-game hub: houses around a plaza with a fountain."""
    ox, oy, oz = origin
    rnd = random.Random(seed)
    # plaza
    sc.add((ox - 9, oy, oz - 9), (ox + 9, oy + 0.2, oz + 9), P['path'], tex=TX_PATH, pitch=0.5)
    # fountain
    sc.add((ox - 2.0, oy, oz - 2.0), (ox + 2.0, oy + 0.9, oz + 2.0), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.04)
    sc.add((ox - 1.6, oy + 0.9, oz - 1.6), (ox + 1.6, oy + 1.1, oz + 1.6), P['water'],
           tex=TX_WATER, rough=0.2, spec=0.7)
    sc.add((ox - 0.3, oy + 1.1, oz - 0.3), (ox + 0.3, oy + 2.2, oz + 0.3), P['stone_l'],
           tex=TX_STONEBRICK)
    sc.add_emissive((ox - 0.5, oy + 2.2, oz - 0.5), (ox + 0.5, oy + 2.7, oz + 0.5),
                    (1, 0.9, 0.6), (0.8, 0.7, 0.4))
    # ring of houses
    specs = [
        ((-16, -12), 0.0, 7.0, 6.0, 4.6, 'thatch', P['plaster']),
        ((-17, 4), 0.0, 6.0, 7.0, 5.2, 'slate', P['plaster2']),
        ((14, -14), 0.0, 8.0, 6.5, 6.0, 'slate', P['plaster']),
        ((15, 3), 0.0, 6.5, 6.0, 4.2, 'thatch', P['plaster2']),
        ((-4, -18), 0.0, 9.0, 6.0, 4.8, 'thatch', P['plaster']),
        ((2, 16), 0.0, 8.0, 6.0, 5.0, 'slate', P['plaster2']),
    ]
    for i, (p, yw, w, d, h, roof, walls) in enumerate(specs):
        build_house(sc, (ox + p[0], oy, oz + p[1]), w=w, d=d, h=h, yaw=yw, roof=roof,
                    seed=seed + i, walls=walls)
    # trees
    for i in range(10):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(21, 30)
        px = ox + math.cos(a) * r
        pz = oz + math.sin(a) * r
        if rnd.random() < 0.5:
            build_oak(sc, (px, oy, pz), size=rnd.uniform(0.9, 1.3), seed=seed + i)
        else:
            build_spruce(sc, (px, oy, pz), size=rnd.uniform(0.8, 1.2), seed=seed + i)
    # lamps
    for (lx, lz) in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        sc.add((ox + lx - 0.08, oy, oz + lz - 0.08), (ox + lx + 0.08, oy + 2.8, oz + lz + 0.08),
               P['black'], tex=TX_METAL)
        sc.add_emissive((ox + lx - 0.22, oy + 2.8, oz + lz - 0.22),
                        (ox + lx + 0.22, oy + 3.3, oz + lz + 0.22),
                        (1.0, 0.9, 0.6), (1.6, 1.3, 0.7))


# ---------------------------------------------------------------------------
#  the forest meeting spot (dark trees, a bench / coffin)
# ---------------------------------------------------------------------------
def build_meeting_glade(sc, origin=(0, 0, 0), seed=5):
    ox, oy, oz = origin
    rnd = random.Random(seed)
    # mossy ground
    sc.add((ox - 16, oy, oz - 16), (ox + 16, oy + 0.18, oz + 16), P['grass_d'],
           tex=TX_GRASS_TOP, pitch=0.5)
    # dark trees ring (keep a lane open toward +Z for the camera)
    for i in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(8, 17)
        px, pz = ox + math.cos(a) * r, oz + math.sin(a) * r
        if pz > 5.0 and abs(px - ox) < 5.0:
            continue
        build_oak(sc, (px, oy, pz), size=rnd.uniform(1.1, 1.6), seed=seed + i)
    # the black altar with a purple cushion (centre of the circle)
    sc.add((ox - 1.3, oy, oz - 0.6), (ox + 1.3, oy + 0.5, oz + 0.8), P['black'], tex=TX_PLANKS,
           bevel=0.03, rough=0.4, spec=0.3)
    sc.add((ox - 1.0, oy + 0.5, oz - 0.35), (ox + 1.0, oy + 0.58, oz + 0.55), P['purple'],
           tex=TX_WOOL, bevel=0.02)
    # white coffin off to the side
    # (no props in the camera lane)
    for (px, pz) in ((-7.4, 3.4), (7.2, 4.2), (8.4, -3.0), (-8.2, -3.6)):
        build_bush(sc, (ox + px, oy, oz + pz), size=0.9, seed=seed)


# ---------------------------------------------------------------------------
#  the dungeon corridor (for the weapons shot)
# ---------------------------------------------------------------------------
def build_dungeon(sc, origin=(0, 0, 0), seed=9):
    ox, oy, oz = origin
    # floor
    sc.add((ox - 9, oy, oz - 9), (ox + 9, oy + 0.2, oz + 9), P['tile_d'], tex=TX_TILE, pitch=0.5)
    # back wall with big stone bricks + arched recess
    sc.add((ox - 9, oy, oz - 10), (ox + 9, oy + 9, oz - 9.2), P['stone_d'], tex=TX_STONEBRICK,
           bevel=0.04, noise=0.06, textop=TX_STONEBRICK)
    sc.add((ox - 3.0, oy + 0.2, oz - 9.26), (ox + 3.0, oy + 4.2, oz - 9.16), (0.22, 0.23, 0.28),
           tex=TX_STONEBRICK, bevel=0.03)
    sc.add((ox - 2.4, oy + 0.2, oz - 9.20), (ox + 2.4, oy + 3.6, oz - 9.10), (0.045, 0.045, 0.06),
           tex=TX_SOLID)
    for bx in (-2.4, -1.2, 0.0, 1.2, 2.4):
        sc.add((ox + bx - 0.07, oy + 0.2, oz - 9.12), (ox + bx + 0.07, oy + 3.6, oz - 9.04),
               P['slate'], tex=TX_METAL, spec=0.4)
    sc.add((ox - 9, oy, oz + 9.2), (ox + 9, oy + 9, oz + 10), P['stone_d'], tex=TX_STONEBRICK,
           bevel=0.04)
    sc.add((ox - 10, oy, oz - 9), (ox - 9.2, oy + 9, oz + 9), P['stone_d'], tex=TX_STONEBRICK,
           bevel=0.04)
    sc.add((ox + 9.2, oy, oz - 9), (ox + 10, oy + 9, oz + 9), P['stone_d'], tex=TX_STONEBRICK,
           bevel=0.04)
    # stair rise at the back
    for i in range(4):
        sc.add((ox - 6, oy, oz - 9.2 + i * 0.55), (ox + 1.5, oy + 0.45 + i * 0.42, oz - 8.6 + i * 0.55),
               P['stone_l'], tex=TX_STONEBRICK, bevel=0.03)
    # hanging banners (colour + gold trim) to break up the grey
    for (px, col) in ((-7.0, P['red']), (-4.4, P['purple']), (-1.8, P['red']),
                      (0.8, P['blue']), (3.4, P['purple']), (6.0, P['red'])):
        sc.add((ox + px - 1.0, oy + 4.6, oz - 9.15), (ox + px + 1.0, oy + 7.6, oz - 9.02), col,
               tex=TX_WOOL, bevel=0.02)
        sc.add((ox + px - 0.30, oy + 5.8, oz - 9.02), (ox + px + 0.30, oy + 6.6, oz - 8.96),
               P['gold'], tex=TX_GOLD)
    # a pile of gold by the chest
    for i in range(7):
        gx = ox + 5.2 + (i % 3) * 0.28
        gz = oz - 5.0 + (i // 3) * 0.30
        sc.add((gx - 0.14, oy + 0.2, gz - 0.14), (gx + 0.14, oy + 0.42 + (i % 2) * 0.1, gz + 0.14),
               P['gold'], tex=TX_GOLD, spec=0.7, rough=0.3)
    # wall torches spread along both side walls + a couple of hanging lanterns
    for (tx, ty, tz) in ((-8.5, 3.0, -7.5), (-8.5, 3.0, -3.0), (-8.5, 3.0, 1.5),
                         (8.5, 3.0, -7.5), (8.5, 3.0, -3.0), (8.5, 3.0, 1.5),
                         (-5.4, 4.6, 3.6), (3.8, 4.6, 3.6)):
        sc.add_emissive((ox + tx - 0.11, oy + ty, oz + tz - 0.11),
                        (ox + tx + 0.11, oy + ty + 0.44, oz + tz + 0.11),
                        (1.0, 0.72, 0.34), (1.35, 0.82, 0.34))
    # bright opening in the ceiling-back (light shaft)
    sc.add_emissive((ox + 2.8, oy + 7.2, oz - 9.05), (ox + 6.2, oy + 7.9, oz - 8.6),
                    (1.0, 0.93, 0.76), (1.05, 0.88, 0.62), tex=TX_LAMP)
    # pooled light on the floor beneath the shaft
    sc.add((ox + 2.6, oy + 0.2, oz - 5.4), (ox + 6.2, oy + 0.26, oz - 1.8), (0.72, 0.66, 0.48),
           tex=TX_TILE)
    # chest
    sc.add((ox + 3.1, oy, oz - 5.6), (ox + 4.7, oy + 0.90, oz - 4.0), P['oak'], tex=TX_PLANKS,
           bevel=0.03, spec=0.2, rough=0.5)
    sc.add((ox + 3.1, oy + 0.90, oz - 5.6), (ox + 4.7, oy + 0.99, oz - 4.0), (0.50, 0.36, 0.18),
           tex=TX_PLANKS, spec=0.3)
    sc.add_emissive((ox + 3.55, oy + 0.99, oz - 5.05), (ox + 4.25, oy + 1.22, oz - 4.6),
                    (1.0, 0.80, 0.45), (0.95, 0.62, 0.26))
    # barrels & crates
    sc.add((ox - 6.5, oy, oz - 1.0), (ox - 5.2, oy + 1.1, oz + 0.3), P['oak_dark'], tex=TX_PLANKS,
           bevel=0.03)
    sc.add((ox - 4.2, oy, oz - 1.2), (ox - 3.2, oy + 1.0, oz - 0.2), P['plank_d'], tex=TX_PLANKS,
           bevel=0.03)
    # torches
    for (tx, tz) in ((-8.6, -6), (-8.6, 4), (8.6, -5), (8.6, 2), (-8.6, -1)):
        sc.add_emissive((ox + tx - 0.12, oy + 3.2, oz + tz - 0.12),
                        (ox + tx + 0.12, oy + 3.7, oz + tz + 0.12),
                        (1.0, 0.7, 0.3), (1.6, 0.9, 0.35))


# ---------------------------------------------------------------------------
#  the FFA arena courtyard (spawn of the hunger games)
# ---------------------------------------------------------------------------
def build_arena(sc, origin=(0, 0, 0), seed=21):
    """Hunger-Games spawn courtyard: paved plaza, tiered centre podium, red
    carpet cross, arcaded stone walls with battlements, corner towers."""
    ox, oy, oz = origin
    rnd = random.Random(seed)
    # plaza paving
    sc.add((ox - 26, oy, oz - 26), (ox + 26, oy + 0.18, oz + 26), P['tile'], tex=TX_TILE, pitch=0.55)
    # grass verge outside the walls
    sc.add((ox - 70, oy - 0.6, oz - 70), (ox + 70, oy, oz + 70), P['grass'], tex=TX_GRASS_TOP,
           pitch=0.8)
    # tiered centre podium
    for i in range(3):
        s = 3.4 - i * 0.75
        sc.add((ox - s, oy, oz - s), (ox + s, oy + 0.32 + i * 0.30, oz + s), P['stone'],
               tex=TX_STONEBRICK, bevel=0.03)
    sc.add((ox - 1.6, oy + 0.92, oz - 1.6), (ox + 1.6, oy + 1.0, oz + 1.6), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.02)
    # carpet cross
    sc.add((ox - 1.0, oy + 0.185, oz - 24), (ox + 1.0, oy + 0.225, oz + 24), P['red'], tex=TX_RUG)
    sc.add((ox - 24, oy + 0.185, oz - 1.0), (ox + 24, oy + 0.225, oz + 1.0), P['red'], tex=TX_RUG)
    # arcaded perimeter: columns + entablature + battlements (continuous)
    R = 26.0
    for side in range(4):
        for i in range(-11, 12):
            t = i * 2.2
            if side == 0:
                px, pz, w, d = ox + t, oz - R, 0.55, 0.9
            elif side == 1:
                px, pz, w, d = ox + t, oz + R, 0.55, 0.9
            elif side == 2:
                px, pz, w, d = ox - R, oz + t, 0.9, 0.55
            else:
                px, pz, w, d = ox + R, oz + t, 0.9, 0.55
            sc.add((px - w, oy, pz - d), (px + w, oy + 5.4, pz + d), P['stone_l'],
                   tex=TX_STONEBRICK, bevel=0.03)
            # capital
            sc.add((px - w - 0.12, oy + 4.6, pz - d - 0.12), (px + w + 0.12, oy + 5.0, pz + d + 0.12),
                   P['stone'], tex=TX_STONEBRICK)
        # continuous entablature + battlements
        if side in (0, 1):
            zz = oz - R if side == 0 else oz + R
            sc.add((ox - 25.0, oy + 5.4, zz - 0.75), (ox + 25.0, oy + 6.2, zz + 0.75), P['stone'],
                   tex=TX_STONEBRICK, bevel=0.03)
            for i in range(25):
                bx = ox - 24 + i * 2.0
                sc.add((bx - 0.55, oy + 6.2, zz - 0.75), (bx + 0.55, oy + 7.0, zz + 0.75),
                       P['stone'], tex=TX_STONEBRICK, bevel=0.02)
        else:
            xx = ox - R if side == 2 else ox + R
            sc.add((xx - 0.75, oy + 5.4, oz - 25.0), (xx + 0.75, oy + 6.2, oz + 25.0), P['stone'],
                   tex=TX_STONEBRICK, bevel=0.03)
            for i in range(25):
                bz = oz - 24 + i * 2.0
                sc.add((xx - 0.75, oy + 6.2, bz - 0.55), (xx + 0.75, oy + 7.0, bz + 0.55),
                       P['stone'], tex=TX_STONEBRICK, bevel=0.02)
    # corner + mid towers
    for (tx, tz) in ((-26, -26), (26, -26), (-26, 26), (26, 26), (0, -26), (0, 26)):
        build_tower(sc, (ox + tx, oy, oz + tz), r=2.7, h=11.5)
    # gate arches (front + back)
    for sz in (-1, 1):
        sc.add((ox - 3.2, oy, oz + sz * 26.4), (ox + 3.2, oy + 8.2, oz + sz * 27.6), P['stone_l'],
               tex=TX_STONEBRICK, bevel=0.04)
        sc.add((ox - 1.5, oy, oz + sz * 26.2), (ox + 1.5, oy + 4.6, oz + sz * 26.45), P['black'],
               tex=TX_SOLID)
    # trees inside the courtyard corners
    for (px, pz, s) in ((-20.0, -20.0, 1.5), (20.0, -20.5, 1.55), (-20.5, 20.0, 1.45),
                         (20.0, 20.0, 1.4)):
        build_oak(sc, (ox + px, oy + 0.18, oz + pz), size=s, seed=int(abs(px * 13 + pz)))
    # flower beds + tufts around the podium
    for i in range(46):
        a = rnd.uniform(0, 6.28)
        r = rnd.uniform(4.0, 12.0)
        px = ox + math.cos(a) * r
        pz = oz + math.sin(a) * r
        if rnd.random() < 0.55:
            build_grass_tuft(sc, (px, oy + 0.18, pz), seed=i)
        else:
            build_flower(sc, (px, oy + 0.18, pz),
                         rnd.choice([P['red'], (0.92, 0.82, 0.3), P['pink'], (0.6, 0.5, 0.9)]), seed=i)
    # market clutter
    for (px, pz) in ((-13.5, -9.0), (-12.2, -8.2), (14.0, 9.4), (13.0, 10.2), (-14.0, 12.0)):
        sc.add((ox + px - 0.62, oy + 0.18, oz + pz - 0.62), (ox + px + 0.62, oy + 1.5, oz + pz + 0.62),
               P['oak'], tex=TX_PLANKS, bevel=0.03)
        sc.add((ox + px - 0.7, oy + 1.5, oz + pz - 0.7), (ox + px + 0.7, oy + 1.6, oz + pz + 0.7),
               P['gold'], tex=TX_GOLD)
    # banners on the walls
    for (px, pz, col) in ((-16, -25.2, P['red']), (16, -25.2, P['blue']),
                          (-25.2, 14, P['purple']), (25.2, -14, P['red'])):
        sc.add((ox + px - 0.8, oy + 3.4, oz + pz - 0.12), (ox + px + 0.8, oy + 6.4, oz + pz + 0.12),
               col, tex=TX_WOOL, bevel=0.02)
    # houses beyond the walls for depth
    build_house(sc, (ox - 40, oy, oz - 6), w=11, d=9, h=7.5, roof='slate', seed=seed,
                walls=P['plaster'], trim=P['spruce'])
    build_house(sc, (ox + 40, oy, oz - 12), w=10, d=9, h=8.0, roof='slate', seed=seed + 2,
                walls=P['plaster2'], trim=P['spruce'])
    for i in range(10):
        build_spruce(sc, (ox + rnd.uniform(-52, 52), oy, oz + rnd.uniform(30, 55)),
                     size=rnd.uniform(1.0, 1.5), seed=seed + i)


# ---------------------------------------------------------------------------
#  the overhead map (top-down, painted on a big flat plane)
# ---------------------------------------------------------------------------
def add_map_labels(sc, labels, ground_y, cx, cz):
    """labels: list of (text, x, z). We emit only the pole; text is composited."""
    for i, (text, px, pz) in enumerate(labels):
        sc.add((cx + px - 0.28, ground_y + 6.0, cz + pz - 0.28),
               (cx + px + 0.28, ground_y + 7.0, cz + pz + 0.28), P['stone_d'], tex=TX_SOLID)


def build_world_map(sc, origin=(0, 0, 0), seed=77):
    """240x240 top-down world.  Returns list of label anchors."""
    ox, oy, oz = origin
    rnd = random.Random(seed)
    SIZE = 96
    # ocean: deep teal, not the flat crayon blue
    sc.add((ox - SIZE, oy, oz - SIZE), (ox + SIZE, oy + 0.1, oz + SIZE), (0.13, 0.33, 0.52),
           tex=TX_WATER, pitch=0.18, rough=0.1, spec=0.75)
    # main grass island (rounded)
    sc.add((ox - 62, oy + 0.1, oz - 58), (ox + 60, oy + 0.18, oz + 56), P['grass'],
           tex=TX_GRASS_TOP, pitch=0.35)
    # biomes
    sc.add((ox - 60, oy + 0.18, oz - 56), (ox - 34, oy + 0.22, oz - 34), (0.78, 0.82, 0.86),
           tex=TX_WOOL)  # snow north-west
    sc.add((ox + 30, oy + 0.18, oz + 26), (ox + 58, oy + 0.22, oz + 54), (0.80, 0.84, 0.88),
           tex=TX_WOOL)  # snow south-east
    sc.add((ox - 12, oy + 0.2, oz - 38), (ox + 26, oy + 0.26, oz + 4), P['grass_d'],
           tex=TX_GRASS_TOP, pitch=0.4)
    # central "cornucopia" ring
    for i in range(26):
        a = i / 26.0 * 2 * math.pi
        sc.add((ox + math.cos(a) * 9.6 - 0.7, oy + 0.26, oz + math.sin(a) * 9.6 - 0.7),
               (ox + math.cos(a) * 9.6 + 0.7, oy + 0.5, oz + math.sin(a) * 9.6 + 0.7),
               P['stone'], tex=TX_STONEBRICK)
    sc.add((ox - 8.4, oy + 0.26, oz - 8.4), (ox + 8.4, oy + 0.34, oz + 8.4), P['stone_l'],
           tex=TX_ENDSTONE)
    # lakes / rivers
    for (lx, lz, r) in ((-40, 12, 6), (36, -6, 5), (4, 40, 7), (-26, 44, 5), (48, 34, 4)):
        sc.add((ox + lx - r, oy + 0.2, oz + lz - r * 0.7), (ox + lx + r, oy + 0.30, oz + lz + r * 0.7),
               (0.17, 0.40, 0.62), tex=TX_WATER, rough=0.15, spec=0.7)
    # mountain / cliff ridges
    ridges = [((2, -48), (22, -40)), ((-48, -8), (-36, 6)), ((18, 24), (40, 36)), ((-30, 26), (-18, 40))]
    for (a, b) in ridges:
        for i in range(8):
            t = i / 7.0
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            h = 1.2 + 1.6 * rnd.random()
            sc.add((ox + px - 2.6, oy + 0.2, oz + pz - 2.2),
                   (ox + px + 2.6, oy + 0.2 + h, oz + pz + 2.2),
                   mix(P['stone'], P['stone_l'], rnd.random()), tex=TX_STONEBRICK, bevel=0.02)
    # paths (roads)
    paths = [((0, 8), (0, 44)), ((0, -8), (0, -40)), ((8, 0), (44, 0)), ((-8, 0), (-44, 4)),
             ((-10, 10), (-34, 30))]
    for a, b in paths:
        steps = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])))
        for i in range(steps + 1):
            t = i / max(1, steps)
            px = a[0] + (b[0] - a[0]) * t
            pz = a[1] + (b[1] - a[1]) * t
            sc.add((ox + px - 1.1, oy + 0.19, oz + pz - 1.1), (ox + px + 1.1, oy + 0.26, oz + pz + 1.1),
                   P['path'], tex=TX_PATH, pitch=0.5)
    # the castle (top right)
    sc.add((ox + 26, oy + 0.2, oz - 34), (ox + 44, oy + 0.3, oz - 18), P['stone_l'],
           tex=TX_STONEBRICK)
    for (cx, cz) in ((28, -32), (36, -32), (42, -20), (28, -20)):
        sc.add((ox + cx - 1.4, oy + 0.3, oz + cz - 1.4), (ox + cx + 1.4, oy + 2.4, oz + cz + 1.4),
               P['stone'], tex=TX_STONEBRICK, bevel=0.03)
    sc.add((ox + 32, oy + 0.3, oz - 30), (ox + 38, oy + 3.6, oz - 24), P['stone'],
           tex=TX_STONEBRICK, bevel=0.03)
    # home (top left)
    sc.add((ox - 40, oy + 0.2, oz - 30), (ox - 30, oy + 0.32, oz - 20), P['path'], tex=TX_PATH)
    for (hx, hz) in ((-40, -30), (-34, -28), (-38, -22)):
        sc.add((ox + hx - 2.2, oy + 0.3, oz + hz - 1.8), (ox + hx + 2.2, oy + 1.6, oz + hz + 1.8),
               P['thatch'], tex=TX_THATCH, bevel=0.03)
        sc.add((ox + hx - 1.6, oy + 1.6, oz + hz - 1.2), (ox + hx + 1.6, oy + 2.4, oz + hz + 1.2),
               P['plank'], tex=TX_PLANKS, bevel=0.03)
    # tower (south centre)
    sc.add((ox - 2.4, oy + 0.2, oz + 40), (ox + 2.4, oy + 3.4, oz + 47), P['stone_l'],
           tex=TX_STONEBRICK, bevel=0.03)
    sc.add((ox - 1.4, oy + 3.4, oz + 41), (ox + 1.4, oy + 5.4, oz + 46), P['stone'],
           tex=TX_STONEBRICK, bevel=0.03)
    # scattered forest patches
    for i in range(160):
        px = rnd.uniform(-58, 58)
        pz = rnd.uniform(-54, 54)
        if abs(px) < 14 and abs(pz) < 14:
            continue
        if rnd.random() < 0.5:
            sc.add((ox + px - 0.9, oy + 0.22, oz + pz - 0.9), (ox + px + 0.9, oy + 0.5, oz + pz + 0.9),
                   P['leaf2'], tex=TX_LEAVES)
        else:
            sc.add((ox + px - 0.7, oy + 0.22, oz + pz - 0.7), (ox + px + 0.7, oy + 1.1, oz + pz + 0.7),
                   P['leaf'], tex=TX_LEAVES)
    # island beach rim
    for i in range(120):
        a = i / 120.0 * 2 * math.pi
        rx = 63 + 1.5 * math.sin(a * 7)
        rz = 59 + 1.5 * math.cos(a * 5)
        sc.add((ox + math.cos(a) * rx - 2.0, oy + 0.1, oz + math.sin(a) * rz - 2.0),
               (ox + math.cos(a) * rx + 2.0, oy + 0.2, oz + math.sin(a) * rz + 2.0),
               (0.80, 0.74, 0.52), tex=TX_DIRT)
    labels = [('Home', -35, -26), ('Castle', 34, -27), ('Cornucopia', 0, 0), ('Tower', 0, 44)]
    add_map_labels(sc, labels, oy, ox, oz)
    return [(t, ox + px, oy, oz + pz) for (t, px, pz) in labels]


# ---------------------------------------------------------------------------
#  crowd
# ---------------------------------------------------------------------------
def build_podium_crowd(sc, origin, positions, seed=3):
    rnd = random.Random(seed)
    cols = [P['black'], P['red'], P['blue'], P['purple'], P['white'], P['cyan'],
            (0.86, 0.45, 0.14), P['pink'], (0.2, 0.6, 0.3), P['gold']]
    ox, oy, oz = origin
    for (px, pz) in positions:
        c = rnd.choice(cols)
        lc = rnd.choice(cols)
        build_crowd_player(sc, (ox + px, oy, oz + pz), rnd.uniform(0, 6.28), c, lc,
                           scale=rnd.uniform(0.92, 1.08))

CHAR_PRESETS['scarlet'].update(torso=(0.13, 0.13, 0.16), legs=(0.13, 0.13, 0.16))
CHAR_PRESETS['herobrine'].update(torso=(0.24, 0.26, 0.32), legs=(0.20, 0.22, 0.30))
CHAR_PRESETS['demon_king'].update(torso=(0.10, 0.07, 0.09), legs=(0.10, 0.07, 0.09))
CHAR_PRESETS['necromancer'].update(torso=(0.12, 0.11, 0.14), legs=(0.12, 0.11, 0.14))
CHAR_PRESETS['the_golem'].update(torso=(0.96, 0.95, 0.91), legs=(0.96, 0.95, 0.91), face=(0.99, 0.98, 0.95))
CHAR_PRESETS['monarch'].update(torso=(0.94, 0.94, 0.90), legs=(0.90, 0.90, 0.86))
CHAR_PRESETS['techno'].update(torso=(0.72, 0.20, 0.20), legs=(0.20, 0.30, 0.16))
CHAR_PRESETS['night'].update(torso=(0.16, 0.14, 0.20), legs=(0.14, 0.12, 0.18))
CHAR_PRESETS['nike'].update(torso=(0.92, 0.92, 0.92), legs=(0.92, 0.92, 0.92))
CHAR_PRESETS['phantom'].update(torso=(0.84, 0.83, 0.80), legs=(0.20, 0.20, 0.22))
CHAR_PRESETS['checkers'].update(torso=(0.12, 0.10, 0.10), legs=(0.62, 0.12, 0.12))
CHAR_PRESETS['jack'].update(torso=(0.14, 0.12, 0.12), legs=(0.52, 0.26, 0.10))
CHAR_PRESETS['tvhead'].update(torso=(0.20, 0.20, 0.24), legs=(0.20, 0.20, 0.24))
CHAR_PRESETS['stargirl'].update(torso=(0.30, 0.18, 0.60), legs=(0.22, 0.12, 0.40))
CHAR_PRESETS['elite'].update(torso=(0.08, 0.08, 0.10), legs=(0.10, 0.10, 0.12))
CHAR_PRESETS['purple_mage'].update(torso=(0.30, 0.16, 0.62), legs=(0.22, 0.12, 0.44))
CHAR_PRESETS['white_king'].update(torso=(0.92, 0.90, 0.86), legs=(0.86, 0.86, 0.82))
