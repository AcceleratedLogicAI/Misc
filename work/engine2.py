"""Procedural Minecraft-style voxel renderer (independent reconstruction).

Contains:
  * procedural 16x16 block texture generation
  * numba DDA voxel raycaster with per-face texturing, AO, sky/clouds, fog
  * cuboid character renderer with procedural skins (perspective correct)
  * post-processing: depth of field, bloom, colour grading
"""
import math
import numpy as np
import cv2
from numba import njit, prange

# ---------------------------------------------------------------- materials
MAT_NAMES = [
    'air', 'grass', 'dirt', 'stone', 'sand', 'sandstone', 'water', 'log',
    'leaves', 'planks', 'brick', 'gold', 'red', 'white', 'dark', 'glass',
    'emissive', 'skin', 'shirt', 'pants', 'hair', 'black', 'cobble', 'snow',
    'bedrock', 'iron', 'lava', 'carpet', 'quartz', 'blue', 'green', 'orange',
    'purple', 'spruce', 'birch', 'moss', 'gravel', 'flower', 'chest',
    'darkstone', 'white_wool', 'red_wool', 'blue_wool', 'yellow',
]
M = {n: i for i, n in enumerate(MAT_NAMES)}
NMAT = len(MAT_NAMES)

AIR = M['air']
GRASS = M['grass']; DIRT = M['dirt']; STONE = M['stone']; SAND = M['sand']
SANDSTONE = M['sandstone']; WATER = M['water']; LOG = M['log']; LEAVES = M['leaves']
PLANKS = M['planks']; BRICK = M['brick']; GOLD = M['gold']; RED = M['red']
WHITE = M['white']; DARK = M['dark']; GLASS = M['glass']; EMISSIVE = M['emissive']
SKIN = M['skin']; SHIRT = M['shirt']; PANTS = M['pants']; HAIR = M['hair']
BLACK = M['black']; COBBLE = M['cobble']; SNOW = M['snow']; BEDROCK = M['bedrock']
IRON = M['iron']; LAVA = M['lava']; CARPET = M['carpet']; QUARTZ = M['quartz']
BLUE = M['blue']; GREEN = M['green']; ORANGE = M['orange']; PURPLE = M['purple']
SPRUCE = M['spruce']; BIRCH = M['birch']; MOSS = M['moss']; GRAVEL = M['gravel']
FLOWER = M['flower']; CHEST = M['chest']; DARKSTONE = M['darkstone']
WHITE_WOOL = M['white_wool']; RED_WOOL = M['red_wool']; BLUE_WOOL = M['blue_wool']
YELLOW = M['yellow']

BASE = {
    'air': (0, 0, 0), 'grass': (108, 176, 66), 'dirt': (150, 110, 72),
    'stone': (125, 125, 125), 'sand': (219, 207, 163), 'sandstone': (216, 203, 155),
    'water': (52, 116, 200), 'log': (104, 80, 49), 'leaves': (60, 140, 45),
    'planks': (176, 143, 88), 'brick': (150, 70, 55), 'gold': (240, 200, 60),
    'red': (170, 40, 35), 'white': (232, 228, 220), 'dark': (60, 60, 66),
    'glass': (200, 220, 235), 'emissive': (140, 240, 255), 'skin': (200, 160, 120),
    'shirt': (60, 120, 200), 'pants': (50, 60, 140), 'hair': (60, 40, 25),
    'black': (28, 28, 30), 'cobble': (122, 122, 122), 'snow': (242, 248, 250),
    'bedrock': (60, 60, 60), 'iron': (200, 200, 205), 'lava': (240, 120, 30),
    'carpet': (150, 40, 40), 'quartz': (230, 226, 216), 'blue': (50, 90, 200),
    'green': (60, 160, 60), 'orange': (220, 130, 40), 'purple': (140, 60, 200),
    'spruce': (78, 58, 38), 'birch': (216, 212, 200), 'moss': (90, 130, 60),
    'gravel': (152, 146, 138), 'flower': (220, 200, 60), 'chest': (150, 110, 55),
    'darkstone': (52, 50, 55), 'white_wool': (235, 235, 235),
    'red_wool': (170, 50, 45), 'blue_wool': (60, 70, 170), 'yellow': (235, 200, 60),
}


def _hash2(x, y, s):
    n = (x * 374761393 + y * 668265263 + s * 2147483647) & 0x7fffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _value_noise(size, cells, seed):
    g = np.array([[_hash2(i, j, seed) for j in range(cells + 1)] for i in range(cells + 1)])
    out = np.zeros((size, size), np.float32)
    for y in range(size):
        for x in range(size):
            fx = x / size * cells; fy = y / size * cells
            i0 = int(fx); j0 = int(fy); tx = fx - i0; ty = fy - j0
            tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
            a = g[i0, j0] * (1 - tx) + g[i0 + 1, j0] * tx
            b = g[i0, j0 + 1] * (1 - tx) + g[i0 + 1, j0 + 1] * tx
            out[y, x] = a * (1 - ty) + b * ty
    return out


def _noise16(seed, amp=14.0, cells=8):
    return (_value_noise(16, cells, seed) - 0.5) * 2 * amp


def _shade(rgb, n, base=None):
    b = np.array(base if base is not None else rgb, np.float32)
    return np.clip(b[None, None, :] + n[:, :, None], 0, 255)


def build_textures():
    tex = np.zeros((NMAT, 3, 16, 16, 3), np.float32)
    for k, name in enumerate(MAT_NAMES):
        b = np.array(BASE[name], np.float32)
        n = _noise16(hash(name) & 0xFFFF, 10)
        n2 = _noise16((hash(name) + 7) & 0xFFFF, 6, 4)
        side = _shade(b, n)
        tex[k, 1] = side
        tex[k, 0] = side.copy()
        tex[k, 2] = side.copy()

    def put(name, face, arr):
        tex[M[name], face] = np.clip(arr, 0, 255)

    y, x = np.mgrid[0:16, 0:16]
    # grass: top bright noisy green, side dirt with green rim
    gt = _shade(np.array([106, 174, 64], np.float32), _noise16(11, 20, 8))
    put('grass', 0, gt)
    dirt = _shade(np.array([150, 110, 72], np.float32), _noise16(12, 14, 8))
    gs = dirt.copy()
    rim = (4 + (np.sin(np.arange(16) * 1.7) * 0.9 + np.array([_hash2(v, 3, 9) for v in range(16)]) * 1.6)).astype(int)
    for xx in range(16):
        for yy in range(16):
            if yy < rim[xx]:
                            gs[yy, xx] = gt[max(0, min(15, yy + 6)), xx]
    put('grass', 1, gs)
    put('grass', 2, dirt)
    # dirt / sand / sandstone
    put('dirt', 0, dirt); put('dirt', 1, dirt); put('dirt', 2, dirt)
    sand = _shade(np.array([219, 207, 163], np.float32), _noise16(21, 10, 8))
    put('sand', 0, sand); put('sand', 1, sand)
    put('sand', 2, sand)
    ss = _shade(np.array([214, 200, 150], np.float32), _noise16(22, 9, 8))
    for yy in [0, 15]:
        ss[yy] = np.clip(ss[yy] + 12, 0, 255)
    put('sandstone', 0, np.clip(sand * 1.02, 0, 255)); put('sandstone', 1, ss); put('sandstone', 2, ss * 0.95)
    # stone / cobble / gravel / mossy
    st = _shade(np.array([126, 126, 126], np.float32), _noise16(31, 16, 8))
    for i in range(6):
        cx = int(_hash2(i, 1, 3) * 15); cy = int(_hash2(i, 2, 3) * 15)
        st[max(0, cy - 1):cy + 1, cx:min(16, cx + 4)] *= 0.88
    put('stone', 0, st); put('stone', 1, st); put('stone', 2, st)
    cb = np.zeros((16, 16, 3), np.float32)
    for by in range(4):
        for bx in range(4):
            v = 0.82 + _hash2(bx, by, 55) * 0.36
            col = np.array([120, 120, 120], np.float32) * v + _noise16(5, 8, 4)[:, :, None][by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
            cb[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] = col
    for yy in range(16):
        for xx in range(16):
            if yy % 4 == 0 or xx % 4 == 0:
                cb[yy, xx] *= 0.62
    put('cobble', 0, cb); put('cobble', 1, cb); put('cobble', 2, cb)
    gv = _shade(np.array([140, 136, 132], np.float32), _noise16(41, 20, 10))
    put('gravel', 0, gv); put('gravel', 1, gv); put('gravel', 2, gv)
    ms = cb.copy() * np.array([0.75, 1.0, 0.7], np.float32)
    put('moss', 1, ms)
    # wood
    lg = _shade(np.array([104, 80, 49], np.float32), _noise16(51, 8, 8))
    for xx in range(16):
        f = 0.9 + 0.2 * _hash2(xx, 0, 61)
        lg[:, xx] *= f
    put('log', 1, lg); put('log', 2, lg)
    rings = np.zeros((16, 16, 3), np.float32)
    for yy in range(16):
        for xx in range(16):
            d = math.hypot(xx - 7.5, yy - 7.5)
            rings[yy, xx] = np.array([150, 120, 78], np.float32) * (0.86 + 0.16 * (int(d) % 2))
    put('log', 0, rings)
    sp = lg * np.array([0.85, 0.8, 0.8], np.float32)
    put('spruce', 1, sp); put('spruce', 2, sp)
    put('spruce', 0, rings * np.array([0.9, 0.85, 0.85], np.float32))
    bh = _shade(np.array([216, 212, 200], np.float32), _noise16(71, 16, 10))
    for i in range(5):
        xx = int(_hash2(i, 4, 7) * 15)
        bh[:, xx] *= 0.75
    put('birch', 1, bh); put('birch', 2, bh)
    pl = _shade(np.array([176, 143, 88], np.float32), _noise16(81, 7, 10))
    for yy in range(16):
        if yy % 5 == 0:
            pl[yy] *= 0.72
    put('planks', 0, pl); put('planks', 1, pl); put('planks', 2, pl)
    # leaves (clumpy, darker holes)
    lv = _shade(np.array([60, 140, 45], np.float32), _noise16(91, 22, 6))
    lvm = _hash2(1, 2, 3)
    put('leaves', 0, lv); put('leaves', 1, lv * 0.94); put('leaves', 2, lv * 0.9)
    lv2 = _shade(np.array([44, 110, 38], np.float32), _noise16(92, 20, 6))
    put('dark', 1, _shade(np.array([60, 60, 66], np.float32), _noise16(93, 10, 8)))
    # brick
    br = np.zeros((16, 16, 3), np.float32)
    for yy in range(16):
        for xx in range(16):
            row = yy // 4
            off = 3 if row % 2 else 0
            if yy % 4 == 0 or (xx + off) % 8 == 0:
                br[yy, xx] = np.array([160, 150, 140], np.float32)
            else:
                br[yy, xx] = np.array([150, 70, 55], np.float32) * (0.88 + 0.2 * _hash2(xx // 8, row, 33))
    put('brick', 1, br); put('brick', 2, br); put('brick', 0, br)
    # quartz / white
    qz = _shade(np.array([230, 226, 216], np.float32), _noise16(101, 7, 8))
    put('quartz', 0, qz); put('quartz', 1, qz); put('quartz', 2, qz)
    ww = _shade(np.array([235, 235, 235], np.float32), _noise16(102, 6, 8))
    put('white_wool', 0, ww); put('white_wool', 1, ww); put('white_wool', 2, ww)
    # coloured blocks
    for nm in ['red', 'blue', 'green', 'orange', 'purple', 'yellow', 'red_wool',
               'blue_wool', 'carpet', 'black', 'dark', 'darkstone']:
        b = np.array(BASE[nm], np.float32)
        arr = _shade(b, _noise16(hash(nm) & 0xFFFF, 10, 8))
        put(nm, 0, arr); put(nm, 1, arr); put(nm, 2, arr)
    # gold / iron / diamond-ish
    for nm in ['gold', 'iron']:
        b = np.array(BASE[nm], np.float32)
        arr = _shade(b, _noise16(hash(nm) & 0xFFFF, 12, 6))
        for yy in range(16):
            for xx in range(16):
                if (xx + yy) % 8 == 0:
                    arr[yy, xx] = np.clip(arr[yy, xx] * 0.8 + 40, 0, 255)
        put(nm, 0, arr); put(nm, 1, arr); put(nm, 2, arr)
    # snow
    sn = _shade(np.array([242, 248, 250], np.float32), _noise16(111, 6, 8))
    put('snow', 0, sn); put('snow', 1, sn); put('snow', 2, sn)
    # water
    wt = np.zeros((16, 16, 3), np.float32)
    for yy in range(16):
        for xx in range(16):
            w = 0.5 + 0.35 * math.sin((xx + yy * 0.7) * 1.1) + 0.15 * _hash2(xx, yy, 5)
            wt[yy, xx] = np.array([46, 104, 190], np.float32) * (0.8 + 0.3 * w)
    put('water', 0, wt); put('water', 1, wt * 0.9); put('water', 2, wt * 0.9)
    # lava / emissive
    for nm, c in [('lava', (240, 120, 30)), ('emissive', (150, 245, 255))]:
        arr = _shade(np.array(c, np.float32), _noise16(hash(nm) & 0xFFFF, 30, 4))
        put(nm, 0, arr); put(nm, 1, arr); put(nm, 2, arr)
    # chest front
    ch = _shade(np.array([150, 110, 55], np.float32), _noise16(121, 8, 8))
    for yy in range(16):
        for xx in range(16):
            if yy in (0, 1, 5, 6, 15) or xx in (0, 15):
                ch[yy, xx] = np.array([96, 66, 32], np.float32)
    ch[7:9, 7:9] = np.array([60, 60, 62], np.float32)
    put('chest', 1, ch); put('chest', 2, ch)
    put('chest', 0, _shade(np.array([160, 118, 60], np.float32), _noise16(122, 8, 8)))
    return tex


# ---------------------------------------------------------------- raycaster
@njit(cache=True, inline='always')
def _h2(x, y):
    n = (x * 374761393 + y * 668265263) & 0x7fffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@njit(cache=True)
def _vnoise(x, y, cells, seed):
    fx = x * cells; fy = y * cells
    i0 = int(math.floor(fx)); j0 = int(math.floor(fy))
    tx = fx - i0; ty = fy - j0
    tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
    a = _h2(i0 * 31 + seed, j0 * 17)
    b = _h2((i0 + 1) * 31 + seed, j0 * 17)
    c = _h2(i0 * 31 + seed, (j0 + 1) * 17)
    d = _h2((i0 + 1) * 31 + seed, (j0 + 1) * 17)
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


@njit(parallel=True, cache=True)
def render_kernel(vox, tex, W, H, cam, yaw, pitch, fov, maxdist,
                  sky_top, sky_bot, fog_k, sun, cloud_amt, exposure):
    img = np.zeros((H, W, 3), dtype=np.float32)
    depth = np.zeros((H, W), dtype=np.float32)
    X, Y, Z = vox.shape
    aspect = W / H
    f = math.tan(fov * 0.5 * math.pi / 180.0)
    cy = math.cos(yaw); sy = math.sin(yaw)
    cp = math.cos(pitch); sp = math.sin(pitch)
    fw0 = sy * cp; fw1 = sp; fw2 = cy * cp
    rt0 = cy; rt1 = 0.0; rt2 = -sy
    up0 = -sy * sp; up1 = cp; up2 = -cy * sp
    for py in prange(H):
        ndc_y = (1.0 - 2.0 * (py + 0.5) / H) * f
        for px in range(W):
            ndc_x = (2.0 * (px + 0.5) / W - 1.0) * f * aspect
            dx = fw0 + rt0 * ndc_x + up0 * ndc_y
            dy = fw1 + rt1 * ndc_x + up1 * ndc_y
            dz = fw2 + rt2 * ndc_x + up2 * ndc_y
            ln = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= ln; dy /= ln; dz /= ln
            ox = cam[0]; oy = cam[1]; oz = cam[2]
            ix = int(math.floor(ox)); iy = int(math.floor(oy)); iz = int(math.floor(oz))
            stepx = 1 if dx > 0 else -1
            stepy = 1 if dy > 0 else -1
            stepz = 1 if dz > 0 else -1
            tdx = abs(1.0 / dx) if abs(dx) > 1e-9 else 1e12
            tdy = abs(1.0 / dy) if abs(dy) > 1e-9 else 1e12
            tdz = abs(1.0 / dz) if abs(dz) > 1e-9 else 1e12
            tmaxx = (((ix + 1 if stepx > 0 else ix) - ox) / dx) if abs(dx) > 1e-9 else 1e12
            tmaxy = (((iy + 1 if stepy > 0 else iy) - oy) / dy) if abs(dy) > 1e-9 else 1e12
            tmaxz = (((iz + 1 if stepz > 0 else iz) - oz) / dz) if abs(dz) > 1e-9 else 1e12
            if tmaxx < 0: tmaxx = 0.0
            if tmaxy < 0: tmaxy = 0.0
            if tmaxz < 0: tmaxz = 0.0
            t = 0.0; face = 0; mat = 0; hit = False
            for _ in range(400):
                if tmaxx < tmaxy and tmaxx < tmaxz:
                    ix += stepx; t = tmaxx; tmaxx += tdx; face = 0
                elif tmaxy < tmaxz:
                    iy += stepy; t = tmaxy; tmaxy += tdy; face = 1
                else:
                    iz += stepz; t = tmaxz; tmaxz += tdz; face = 2
                if t > maxdist:
                    break
                if ix < 0 or iz < 0 or ix >= X or iz >= Z:
                    continue
                if iy < 0:
                    break
                if iy >= Y:
                    continue
                m = vox[ix, iy, iz]
                if m != 0:
                    mat = m; hit = True
                    break
            # ------- sky
            sky_t = max(0.0, min(1.0, dy * 0.6 + 0.42))
            sr = sky_bot[0] * (1 - sky_t) + sky_top[0] * sky_t
            sg = sky_bot[1] * (1 - sky_t) + sky_top[1] * sky_t
            sb = sky_bot[2] * (1 - sky_t) + sky_top[2] * sky_t
            sd = dx * sun[0] + dy * sun[1] + dz * sun[2]
            if sd > 0.0:
                g = sd ** 90 * 0.55 + sd ** 10 * 0.10
                sr += 255 * g; sg += 246 * g; sb += 210 * g
            if not hit:
                if dy > 0.02 and cloud_amt > 0.0:
                    tt = (128.0 - oy) / dy
                    if tt > 0 and tt < 900:
                        cxp = ox + dx * tt
                        czp = oz + dz * tt
                        cxq = math.floor(cxp * 0.09) / 0.09
                        czq = math.floor(czp * 0.09) / 0.09
                        n = _vnoise(cxq * 0.006, czq * 0.006, 5.0, 7)
                        n = n * 0.72 + _vnoise(cxp * 0.021, czp * 0.021, 4.0, 21) * 0.28
                        cov = max(0.0, min(1.0, (n - 0.585) * 9.0)) * cloud_amt
                        if cov > 0.0:
                            fade = max(0.0, 1.0 - tt / 700.0)
                            cov *= fade
                            cl = 252.0
                            sr = sr * (1 - cov * 0.92) + cl * cov * 0.92
                            sg = sg * (1 - cov * 0.92) + cl * cov * 0.92
                            sb = sb * (1 - cov * 0.92) + (cl + 4) * cov * 0.92
                img[py, px, 0] = sr * exposure
                img[py, px, 1] = sg * exposure
                img[py, px, 2] = sb * exposure
                depth[py, px] = 0.0
                continue
            depth[py, px] = t
            # local hit coords on face
            hx = ox + dx * t; hy = oy + dy * t; hz = oz + dz * t
            u = 0.0; v = 0.0
            if face == 1:
                u = hx - math.floor(hx); v = hz - math.floor(hz)
            elif face == 0:
                u = hz - math.floor(hz); v = hy - math.floor(hy)
            else:
                u = hx - math.floor(hx); v = hy - math.floor(hy)
            txs = int(u * 16.0)
            tys = int((1.0 - v) * 16.0)
            if txs < 0: txs = 0
            if txs > 15: txs = 15
            if tys < 0: tys = 0
            if tys > 15: tys = 15
            tc = 0 if face == 1 else (1 if face == 0 else 2)
            r = tex[mat, tc, tys, txs, 0]
            g = tex[mat, tc, tys, txs, 1]
            b = tex[mat, tc, tys, txs, 2]
            # face shading
            if face == 1:
                sh = 1.0 if stepy < 0 else 0.52
            elif face == 0:
                sh = 0.80
            else:
                sh = 0.66
            # ambient occlusion from two neighbours around the hit point
            ao = 1.0
            if face == 1:
                nx = ix; nz = iz
                if iy - 1 >= 0 or stepy > 0:
                    pass
                ax = ix + stepx
                az = iz + stepz
                if 0 <= ax < X and 0 <= iy < Y and 0 <= az < Z and vox[ax, iy, az] != 0:
                    ao -= 0.12
                if 0 <= ix < X and 0 <= iy < Y and 0 <= az < Z and vox[ix, iy, az] != 0:
                    ao -= 0.10
                if 0 <= ax < X and 0 <= iy < Y and 0 <= iz < Z and vox[ax, iy, iz] != 0:
                    ao -= 0.10
            elif face == 0:
                if 0 <= ix < X and 0 <= iy < Y and 0 <= iz + stepz < Z and vox[ix, iy, min(Z - 1, max(0, iz + stepz))] != 0:
                    ao -= 0.10
            else:
                if 0 <= ix + stepx < X and 0 <= iy < Y and 0 <= iz < Z and vox[min(X - 1, max(0, ix + stepx)), iy, iz] != 0:
                    ao -= 0.10
            sh *= ao
            # slight per-block variation
            var = 0.88 + 0.24 * _h2(ix * 7 + iy * 13, iz * 17 + iy * 29)
            sh = sh * var
            r = r * sh * 1.07; g = g * sh * 1.00; b = b * sh * 0.88
            if mat == WATER:
                r = r * 0.55 + sr * 0.25; g = g * 0.6 + sg * 0.25; b = b * 0.7 + sb * 0.25
            if mat == EMISSIVE:
                r *= 1.5; g *= 1.45; b *= 1.4
            fog = 1.0 - math.exp(-t * fog_k)
            if fog > 1.0: fog = 1.0
            if fog < 0.0: fog = 0.0
            r = r * (1 - fog) + sr * fog
            g = g * (1 - fog) + sg * fog
            b = b * (1 - fog) + sb * fog
            img[py, px, 0] = r * exposure
            img[py, px, 1] = g * exposure
            img[py, px, 2] = b * exposure
    return img, depth


# ---------------------------------------------------------------- worlds
class World:
    def __init__(self, sx=160, sy=64, sz=160):
        self.a = np.zeros((sx, sy, sz), np.uint8)

    def set(self, x, y, z, m):
        if 0 <= x < self.a.shape[0] and 0 <= y < self.a.shape[1] and 0 <= z < self.a.shape[2]:
            self.a[int(x), int(y), int(z)] = m

    def box(self, x0, y0, z0, x1, y1, z1, m):
        X, Y, Z = self.a.shape
        self.a[max(0, int(x0)):min(X, int(x1)), max(0, int(y0)):min(Y, int(y1)),
               max(0, int(z0)):min(Z, int(z1))] = m

    def ground(self, heightfn, top=GRASS, soil=DIRT, sub=STONE, depth=4):
        X, Y, Z = self.a.shape
        for x in range(X):
            for z in range(Z):
                hh = int(heightfn(x, z))
                if hh <= 0:
                    continue
                hh = min(Y - 1, hh)
                self.a[x, 0:max(1, hh - depth), z] = sub
                self.a[x, max(1, hh - depth):hh, z] = soil
                self.a[x, max(0, hh - 1), z] = top

    def tree(self, x, y, z, h=6, leaf=LEAVES, trunk=LOG, r=2):
        self.box(x, y, z, x + 1, y + h, z + 1, trunk)
        self.box(x - r, y + h - 2, z - r, x + r + 1, y + h, z + r + 1, leaf)
        self.box(x - r + 1, y + h, z - r + 1, x + r, y + h + 1, z + r, leaf)
        self.box(x - 1, y + h + 1, z - 1, x + 2, y + h + 2, z + 2, leaf)

    def render(self, cam, W=1280, H=720, maxdist=220, sky_top=(120, 170, 225),
               sky_bot=(196, 220, 240), fog=0.008, sun=(0.35, 0.75, 0.35),
               cloud=1.0, exposure=1.0):
        pos, yaw, pitch, fov = cam
        return render_kernel(self.a, _TEX, W, H, np.array(pos, np.float32), float(yaw),
                             float(pitch), float(fov), float(maxdist),
                             np.array(sky_top, np.float32), np.array(sky_bot, np.float32),
                             float(fog), np.array(sun, np.float32), float(cloud), float(exposure))


_TEX = build_textures()


def make_camera(pos, yaw, pitch, fov=70.0):
    return (np.array(pos, np.float32), float(yaw), float(pitch), float(fov))


def look_at(pos, target, fov=70.0):
    dx = target[0] - pos[0]; dy = target[1] - pos[1]; dz = target[2] - pos[2]
    return make_camera(pos, math.atan2(dx, dz), math.atan2(dy, math.hypot(dx, dz)), fov)


# ---------------------------------------------------------------- characters
PLAYER_SKIN_CACHE = {}


def player_skin(seed=0, style='casual'):
    """Return dict of face -> (h,w,3) float textures for a player model."""
    if seed in PLAYER_SKIN_CACHE:
        return PLAYER_SKIN_CACHE[seed]
    rng = np.random.default_rng(seed)
    pal = [(200, 160, 120), (240, 220, 200), (150, 110, 80), (110, 80, 60),
           (220, 180, 150), (180, 140, 110), (245, 225, 205), (255, 255, 255)]
    shirt = [(60, 120, 200), (200, 40, 40), (40, 40, 45), (240, 240, 240),
             (130, 60, 200), (40, 160, 80), (240, 190, 60), (30, 30, 120),
             (170, 170, 180), (90, 50, 30)]
    pants = [(50, 60, 140), (40, 40, 45), (90, 70, 50), (25, 25, 30),
             (70, 80, 160), (140, 130, 120), (30, 60, 120)]
    skin = np.array(pal[rng.integers(len(pal))], np.float32)
    sh = np.array(shirt[rng.integers(len(shirt))], np.float32)
    pn = np.array(pants[rng.integers(len(pants))], np.float32)
    hr = np.array([(50, 35, 20), (30, 30, 30), (200, 180, 120), (120, 70, 40),
                   (240, 240, 240), (20, 20, 20)][rng.integers(6)], np.float32)

    def noisy(w, h, c, amp=6):
        a = np.clip(np.array(c, np.float32)[None, None, :] + rng.normal(0, amp, (h, w, 1)), 0, 255)
        return a

    def eyes(w, h, base):
        f = base.copy()
        ey = int(h * 0.42); ex = int(w * 0.26); ew = max(1, w // 8)
        ecol = np.array([235, 235, 235], np.float32)
        icol = np.array([60, 90, 160], np.float32) if rng.random() < 0.6 else np.array([90, 60, 40], np.float32)
        f[ey:ey + max(1, h // 8), ex:ex + ew] = ecol
        f[ey:ey + max(1, h // 8), w - ex - ew:w - ex] = ecol
        f[ey + max(1, h // 8) // 2:ey + max(1, h // 8), ex:ex + ew] = icol
        f[ey + max(1, h // 8) // 2:ey + max(1, h // 8), w - ex - ew:w - ex] = icol
        mx = int(w * 0.38); my = int(h * 0.72)
        f[my:my + max(1, h // 12), mx:w - mx] = np.array([120, 70, 60], np.float32)
        return f

    face = eyes(8, 8, noisy(8, 8, skin))
    head = {
        'front': face,
        'back': noisy(8, 8, hr * 0.9),
        'left': noisy(8, 8, hr * 0.85),
        'right': noisy(8, 8, hr * 0.85),
        'top': noisy(8, 8, hr),
        'bottom': noisy(8, 8, skin * 0.9),
    }
    body = noisy(8, 12, sh, 8)
    body[8:12, 1:7] = pn  # belt / lower
    torso = {'front': body, 'back': body.copy(), 'left': noisy(4, 12, sh, 6),
             'right': noisy(4, 12, sh, 6), 'top': noisy(8, 4, sh, 5),
             'bottom': noisy(8, 4, pn, 5)}
    arm = {'front': noisy(4, 12, skin if rng.random() < 0.4 else sh, 6),
           'back': noisy(4, 12, sh, 6), 'left': noisy(4, 12, sh, 6),
           'right': noisy(4, 12, sh, 6), 'top': noisy(4, 4, sh, 5),
           'bottom': noisy(4, 4, skin, 5)}
    leg = {'front': noisy(4, 12, pn, 6), 'back': noisy(4, 12, pn, 6),
           'left': noisy(4, 12, pn, 6), 'right': noisy(4, 12, pn, 6),
           'top': noisy(4, 4, pn, 5), 'bottom': noisy(4, 4, np.array([60, 60, 60], np.float32), 4)}
    out = {'head': head, 'torso': torso, 'arm': arm, 'leg': leg}
    PLAYER_SKIN_CACHE[seed] = out
    return out


# cuboid: (ox,oy,oz, sx,sy,sz) in model space; y up, x right, z forward; model origin at feet centre
PLAYER_PARTS = {
    'head':  (-0.25, 1.50, -0.25, 0.5, 0.5, 0.5),
    'torso': (-0.25, 0.75, -0.125, 0.5, 0.75, 0.25),
    'armL':  (-0.375, 0.75, -0.125, 0.125, 0.75, 0.25),
    'armR':  (0.25, 0.75, -0.125, 0.125, 0.75, 0.25),
    'legL':  (-0.25, 0.0, -0.125, 0.25, 0.75, 0.25),
    'legR':  (0.0, 0.0, -0.125, 0.25, 0.75, 0.25),
}


def _rot_y(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)


def draw_players(img, depth, cam, players, W, H, light=1.0):
    pos, yaw, pitch, fov = cam
    f = math.tan(fov * 0.5 * math.pi / 180.0)
    aspect = W / H
    cyw, syw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    fwd = np.array([syw * cp, sp, cyw * cp], np.float32)
    right = np.array([cyw, 0, -syw], np.float32)
    up = np.array([-syw * sp, cp, -cyw * sp], np.float32)
    campos = np.array(pos, np.float32)
    for pl in players:
        base = np.array(pl['pos'], np.float32)
        pyaw = pl.get('yaw', 0.0)
        R = _rot_y(pyaw)
        skin = pl.get('skin') or player_skin(pl.get('seed', 0))
        scale = pl.get('scale', 1.0)
        for part, (ox, oy, oz, sx, sy, sz) in PLAYER_PARTS.items():
            if part.startswith('arm'):
                tex = skin['arm']
                dims = (sx, sy, sz)
            elif part.startswith('leg'):
                tex = skin['leg']
                dims = (sx, sy, sz)
            elif part == 'head':
                tex = skin['head']
                dims = (sx, sy, sz)
            else:
                tex = skin['torso']
                dims = (sx, sy, sz)
            # local part origin -> world (rotate around feet centre then offset)
            lc = np.array([ox + sx / 2, oy, oz + sz / 2], np.float32)
            wc = base + R @ (lc * scale)
            hx, hy, hz = sx * scale / 2, sy * scale / 2, sz * scale / 2
            # 8 corners in local part space
            corners = []
            for dx in (-hx, hx):
                for dy in (0, sy * scale):
                    for dz in (-hz, hz):
                        p = np.array([dx, dy, dz], np.float32)
                        corners.append(base + R @ (np.array([ox * scale + (dx / scale) * scale,
                                                             oy * scale + dy,
                                                             oz * scale + (dz / scale) * scale], np.float32)))
            # rebuild corners properly: part spans [ox,ox+sx]x[oy,oy+sy]x[oz,oz+sz] scaled
            corners = []
            for fx in (0, 1):
                for fy in (0, 1):
                    for fz in (0, 1):
                        lp = np.array([(ox + fx * sx) * scale, (oy + fy * sy) * scale,
                                       (oz + fz * sz) * scale], np.float32)
                        corners.append(base + R @ lp)
            corners = [c - campos for c in corners]
            _draw_cuboid(img, depth, corners, tex, fwd, right, up, f, aspect, W, H, light)
    return img


def _project(p, fwd, right, up, f, aspect, W, H):
    z = float(p @ fwd)
    if z < 0.05:
        return None
    x = float(p @ right); y = float(p @ up)
    dist = float(np.sqrt(p @ p))
    return (W * 0.5 + (x / (z * f * aspect)) * W * 0.5,
            H * 0.5 - (y / (z * f)) * H * 0.5, dist)


def _draw_cuboid(img, depth, corners, tex, fwd, right, up, f, aspect, W, H, light):
    # corners order: (fx,fy,fz) -> index fx*4+fy*2+fz
    idx = lambda a, b, c: a * 4 + b * 2 + c
    faces = [
        (idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0), 'left', 0.72),
        (idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1), 'right', 0.72),
        (idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0), 'back', 0.80),
        (idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1), 'front', 0.95),
        (idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0), 'top', 1.0),
        (idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1), 'bottom', 0.55),
    ]
    for a, b, c, d, fname, shade in faces:
        pts3 = [corners[a], corners[b], corners[c], corners[d]]
        proj = [_project(p, fwd, right, up, f, aspect, W, H) for p in pts3]
        if any(p is None for p in proj):
            continue
        quad = np.array([[p[0], p[1]] for p in proj], np.float32)
        if cv2.contourArea(quad) < 1.0:
            continue
        # backface cull via winding
        area = ((quad[1, 0] - quad[0, 0]) * (quad[2, 1] - quad[0, 1]) -
                (quad[2, 0] - quad[0, 0]) * (quad[1, 1] - quad[0, 1]))
        if area >= -0.0:
            continue
        # centre depth
        zs = np.array([p[2] for p in proj], np.float32)
        x0 = max(0, int(math.floor(quad[:, 0].min()))); x1 = min(W, int(math.ceil(quad[:, 0].max())) + 1)
        y0 = max(0, int(math.floor(quad[:, 1].min()))); y1 = min(H, int(math.ceil(quad[:, 1].max())) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        # homography from texture space (u,v) to screen quad
        t = tex[fname]
        th, tw = t.shape[:2]
        src = np.array([[0, 0], [tw, 0], [tw, th], [0, th]], np.float32)
        Hmat = cv2.getPerspectiveTransform(src, quad)
        wu = tw; wv = th
        warped = cv2.warpPerspective(t, Hmat, (W, H), flags=cv2.INTER_LINEAR,
                                     borderMode=cv2.BORDER_REPLICATE)
        # mask via polygon
        mask = np.zeros((H, W), np.uint8)
        cv2.fillPoly(mask, [quad.astype(np.int32)], 255)
        # depth plane: 1/z linear in screen space; fit from 3 corners
        A = np.array([[quad[i, 0], quad[i, 1], 1.0] for i in range(3)], np.float64)
        b = 1.0 / np.array([zs[i] for i in range(3)], np.float64)
        try:
            coef = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            continue
        ys, xs = np.nonzero(mask[y0:y1, x0:x1])
        if len(xs) == 0:
            continue
        gx = xs + x0; gy = ys + y0
        invz = coef[0] * gx + coef[1] * gy + coef[2]
        invz = np.maximum(invz, 1e-6)
        zval = 1.0 / invz
        sub_depth = depth[y0:y1, x0:x1]
        keep = (ys < sub_depth.shape[0]) & (xs < sub_depth.shape[1])
        sel = zval < np.where(sub_depth[ys, xs] > 0, sub_depth[ys, xs], 1e9)
        if not sel.any():
            continue
        cols = warped[gy[sel], gx[sel]].astype(np.float32) * shade * light
        img[gy[sel], gx[sel]] = cols
        depth[gy[sel], gx[sel]] = zval[sel]


# ---------------------------------------------------------------- post
def apply_dof(img, depth, focus, strength=1.0, max_sigma=9.0, near_amount=0.35):
    depth_small = depth
    z = np.where(depth_small > 0, depth_small, 500.0)
    far = np.clip((z - focus) / max(focus, 1.0), 0, None)
    near = np.clip((focus * 0.35 - z) / max(focus * 0.35, 1.0), 0, None) * near_amount
    coc = np.clip((far + near) * 0.9 * strength, 0, 1)
    out = img.astype(np.float32)
    for sg, wgt in ((1.6, 0.5), (4.0, 0.75), (9.0, 2.0)):
        blur = cv2.GaussianBlur(out, (0, 0), sg)
        a = np.clip((coc * max_sigma - sg * 0.35) / 1.6, 0, 1)[:, :, None] * (wgt / 2.0)
        a = np.clip(a, 0, 1)
        out = out * (1 - a) + blur * a
    return np.clip(out, 0, 255).astype(np.uint8)


def apply_bloom(img, thresh=196, sigma=16, amount=0.42):
    f = img.astype(np.float32)
    lum = f.mean(2)
    bright = np.clip(lum - thresh, 0, None)[:, :, None] * (f / np.maximum(lum, 1)[:, :, None])
    b = cv2.GaussianBlur(bright, (0, 0), sigma)
    return np.clip(f + b * amount, 0, 255).astype(np.uint8)


def apply_grade(img, i, means, stds, strength=1.0):
    idx = min(i, len(means) - 1)
    src = img.reshape(-1, 3).astype(np.float32)
    sm = src.mean(0); ss = src.std(0) + 1e-4
    tm = means[idx]; ts = stds[idx]
    ratio = np.clip(ts / np.maximum(ss, 1e-3), 0.7, 1.45)
    out = (src - sm) * (1 + (ratio - 1) * strength) + tm
    return np.clip(out, 0, 255).reshape(img.shape).astype(np.uint8)
