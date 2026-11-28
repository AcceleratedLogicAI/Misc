"""
voxelcore.py -- a from-scratch software raytracer for voxel scenes.

  * every primitive is an axis-aligned box (cuboid) living in a flat float64 array
  * a uniform grid of `step`-sized cells holds per-cell linked lists of *edges*
    (an edge = "box i is present in cell c"), so big boxes can span many cells
  * rays are traced with a 3D DDA; each cell tests its linked list with a
    branchless slab test
  * huge boxes fall back to a global list tested once per ray
  * shading: sun with dithered area-light soft shadows, hemisphere ambient,
    procedural 16px texel patterns snapped in world space, bevel edges,
    specular, emissive, fog and a filmic tone curve
  * numba-jitted, rows rendered in parallel
"""
import math
import numpy as np
from numba import njit, prange

# ---------------------------------------------------------------------------
#  box layout
# ---------------------------------------------------------------------------
S = 48
B0X, B0Y, B0Z = 0, 1, 2
B1X, B1Y, B1Z = 3, 4, 5
ALB, ALG, ALBB = 6, 7, 8
EMR, EMG, EMB = 9, 10, 11
TEX = 12
AXIS = 13
I0, I1 = 14, 15
SPEED = 18
ROUGH = 20
SPEC = 21
PINV = 22
BEV = 23
NOISE = 24
XFORM = 26
FLAG = 29
T1, T2 = 30, 31
LOCALID = 32
TEXTOP, TEXBOT = 33, 34
FOGM = 35
SHADE = 36       # extra darkening (ambient occlusion fakes)
ROTC = 37        # cos(yaw) for local boxes
ROTS = 38        # sin(yaw) for local boxes

# ---------------------------------------------------------------------------
#  texture ids
# ---------------------------------------------------------------------------
TX_SOLID = 0
TX_PLANKS = 1
TX_LOG = 2
TX_LOGTOP = 3
TX_STONE = 4
TX_COBBLE = 5
TX_BRICKS = 6
TX_LEAVES = 7
TX_GRASS_TOP = 8
TX_GRASS_SIDE = 9
TX_DIRT = 10
TX_PATH = 11
TX_TILE = 12
TX_WOOL = 13
TX_METAL = 14
TX_SKIN = 15
TX_THATCH = 16
TX_GOLD = 17
TX_GLASS = 18
TX_BEAM = 19
TX_STONEBRICK = 20
TX_BARS = 22
TX_ENDSTONE = 23
TX_RUG = 24
TX_WATER = 25
TX_LAMP = 27
TX_FABRIC = 28
TX_OBSIDIAN = 29
TX_CRIMSON = 30
TX_SNOW = 31
TX_GRANITE = 32


def _s2l(c):
    c = min(1.0, max(0.0, c))
    return c ** 2.2


def norm(v):
    v = np.asarray(v, dtype=np.float64)
    return v / (np.linalg.norm(v) + 1e-12)


def look_at(eye, target, up=(0, 1, 0)):
    f = norm(np.asarray(target, float) - np.asarray(eye, float))
    r = norm(np.cross(f, up))
    u = np.cross(r, f)
    return (np.asarray(eye, float).copy(), f, r, u)


# ---------------------------------------------------------------------------
#  hashes / noise
# ---------------------------------------------------------------------------
@njit(cache=True, inline='always')
def _hash3(x, y, z, seed):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695040) & 0x7FFFFFFF
    h = (h ^ (h >> 13)) * 1274126177
    h = (h ^ (h >> 16)) & 0x7FFFFFFF
    return h


@njit(cache=True, inline='always')
def _h01(x, y, z, seed):
    return _hash3(x, y, z, seed) / 2147483647.0


@njit(cache=True, inline='always')
def _vnoise(x, y, z, seed):
    xi = math.floor(x); yi = math.floor(y); zi = math.floor(z)
    xf = x - xi; yf = y - yi; zf = z - zi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    w = zf * zf * (3.0 - 2.0 * zf)
    xi = int(xi); yi = int(yi); zi = int(zi)
    c000 = _h01(xi, yi, zi, seed);         c100 = _h01(xi + 1, yi, zi, seed)
    c010 = _h01(xi, yi + 1, zi, seed);     c110 = _h01(xi + 1, yi + 1, zi, seed)
    c001 = _h01(xi, yi, zi + 1, seed);     c101 = _h01(xi + 1, yi, zi + 1, seed)
    c011 = _h01(xi, yi + 1, zi + 1, seed); c111 = _h01(xi + 1, yi + 1, zi + 1, seed)
    x00 = c000 + (c100 - c000) * u; x10 = c010 + (c110 - c010) * u
    x01 = c001 + (c101 - c001) * u; x11 = c011 + (c111 - c011) * u
    y0 = x00 + (x10 - x00) * v;     y1 = x01 + (x11 - x01) * v
    return y0 + (y1 - y0) * w


# ---------------------------------------------------------------------------
#  texel patterns (16x16 art -> multiplier around 1.0)
# ---------------------------------------------------------------------------
@njit(cache=True, inline='always')
def _pat(tex, u, v, seed, t1, t2):
    iu = int(math.floor(u)) & 15
    iv = int(math.floor(v)) & 15
    if tex == TX_SOLID:
        return 0.95 + 0.08 * _h01(iu, iv, 7, seed)
    elif tex == TX_PLANKS:
        row = iv >> 2
        cu = (iu + ((row * 5) & 15)) & 15
        m = 0.90 + 0.12 * _h01(row, cu >> 1, 3, seed)
        if (iv & 3) == 3:
            m *= 0.74
        if cu == 0:
            m *= 0.82
        return m
    elif tex == TX_LOG:
        return 0.84 + 0.18 * (0.5 + 0.5 * math.cos((iu + 0.9 * _h01(iv, 2, 1, seed)) * 1.45))
    elif tex == TX_LOGTOP:
        d = math.hypot(iu - 7.5, iv - 7.5)
        return 0.78 + 0.24 * (0.5 + 0.5 * math.cos(d * 2.0))
    elif tex == TX_STONE:
        return 0.86 + 0.16 * _h01(iu >> 1, iv >> 1, 11, seed) + 0.06 * _h01(iu, iv, 3, seed)
    elif tex == TX_STONEBRICK:
        row = iv >> 2
        cu = (iu + ((row * 8) & 15)) & 15
        if (cu & 7) == 0 or (iv & 3) == 3:
            return 0.66
        return 0.88 + 0.14 * _h01(iu >> 1, row, 9, seed) + 0.05 * _h01(iu, iv, 1, seed)
    elif tex == TX_COBBLE:
        cx = iu >> 2; cy = iv >> 2
        h = _h01(cx, cy, 5, seed)
        if (iu & 3) == 0 or (iv & 3) == 0:
            return 0.62 + 0.10 * h
        return 0.80 + 0.32 * h + 0.05 * _h01(iu, iv, 2, seed)
    elif tex == TX_BRICKS:
        row = iv >> 2
        cu = (iu + ((row * 4) & 15)) & 15
        if (iv & 3) == 3 or (cu & 7) == 0:
            return 0.68
        return 0.88 + 0.14 * _h01(iu >> 1, row, 9, seed) + 0.05 * _h01(iu, iv, 1, seed)
    elif tex == TX_LEAVES:
        n = _h01(iu, iv, 21, seed)
        return 0.50 + 0.80 * n * n + 0.10 * _h01(iu >> 1, iv >> 1, 4, seed)
    elif tex == TX_GRASS_TOP:
        return 0.82 + 0.26 * _h01(iu, iv, 13, seed) + 0.10 * _h01(iu >> 2, iv >> 2, 6, seed)
    elif tex == TX_GRASS_SIDE:
        lip = 4 + (_hash3(iu, 0, 0, seed) & 2)
        if iv >= 16 - lip:
            return 0.82 + 0.26 * _h01(iu, iv, 13, seed)
        return 0.86 + 0.20 * _h01(iu, iv, 12, seed)
    elif tex == TX_DIRT or tex == TX_PATH:
        return 0.84 + 0.22 * _h01(iu, iv, 15, seed) + 0.08 * _h01(iu >> 1, iv >> 1, 8, seed)
    elif tex == TX_TILE:
        if ((iu + iv) & 7) == 0 or (iv & 7) == 0:
            return 0.74
        return 0.90 + 0.12 * _h01(iu >> 1, iv >> 1, 2, seed)
    elif tex == TX_WOOL:
        return 0.84 + 0.18 * _h01(iu >> 1, iv >> 1, 1, seed) + 0.10 * _h01(iu, iv, 2, seed)
    elif tex == TX_METAL:
        return 0.80 + 0.30 * _h01(iu, iv >> 2, 3, seed) + 0.05 * _h01(iu, iv, 4, seed)
    elif tex == TX_SKIN:
        return 0.95 + 0.06 * _h01(iu, iv, 7, seed)
    elif tex == TX_THATCH:
        row = iv >> 1
        cu = (iu + ((row * 3) & 15)) & 15
        return 0.74 + 0.30 * _h01(cu >> 1, row, 6, seed) + 0.08 * _h01(iu, iv, 4, seed)
    elif tex == TX_GOLD:
        return 0.86 + 0.24 * _h01(iu, iv, 5, seed) + 0.10 * _h01(iu >> 1, iv >> 1, 8, seed)
    elif tex == TX_BEAM:
        st = 0.5 + 0.5 * math.cos((u - v) * t1 * 0.55)
        return 0.40 + 0.95 * st * st
    elif tex == TX_BARS:
        if (iu & 3) == 0 or (iv & 3) == 0:
            return 1.0
        return 0.0
    elif tex == TX_ENDSTONE:
        return 0.82 + 0.22 * _h01(iu, iv, 17, seed)
    elif tex == TX_RUG:
        return 0.90 + 0.10 * _h01(iu >> 1, iv >> 1, 18, seed)
    elif tex == TX_WATER:
        return 0.92 + 0.12 * _h01(iu, iv, 22, seed)
    elif tex == TX_LAMP:
        return 0.92 + 0.10 * _h01(iu, iv, 20, seed)
    elif tex == TX_FABRIC:
        return 0.88 + 0.14 * _h01(iu >> 1, iv, 23, seed) + 0.06 * _h01(iu, iv, 24, seed)
    elif tex == TX_OBSIDIAN:
        return 0.55 + 0.30 * _h01(iu >> 1, iv >> 1, 26, seed) + 0.30 * _h01(iu, iv, 27, seed)
    elif tex == TX_CRIMSON:
        n = _h01(iu, iv, 28, seed)
        return 0.35 + 0.85 * n * n
    elif tex == TX_SNOW:
        return 0.95 + 0.05 * _h01(iu, iv, 29, seed)
    elif tex == TX_GRANITE:
        return 0.80 + 0.22 * _h01(iu, iv, 30, seed) + 0.10 * _h01(iu >> 1, iv >> 1, 31, seed)
    return 1.0


@njit(cache=True, inline='always')
def _safe(v, lo, hi):
    if v < lo:
        return lo
    if v > hi:
        return hi
    return v


# ---------------------------------------------------------------------------
#  ray / box
# ---------------------------------------------------------------------------

@njit(cache=True, inline='always')
def _local_ray(ox, oy, oz, dx, dy, dz, c, s, px, py, pz):
    rx = ox - px; ry = oy - py; rz = oz - pz
    lox = c * rx - s * rz
    loy = ry
    loz = s * rx + c * rz
    ldx = c * dx - s * dz
    ldy = dy
    ldz = s * dx + c * dz
    return lox, loy, loz, ldx, ldy, ldz


@njit(cache=True, inline='always')
def _slab(ox, oy, oz, dx, dy, dz, invx, invy, invz, x0, y0, z0, x1, y1, z1, best):
    t0x = (x0 - ox) * invx; t1x = (x1 - ox) * invx
    if t0x > t1x:
        a = t0x; t0x = t1x; t1x = a
    t0y = (y0 - oy) * invy; t1y = (y1 - oy) * invy
    if t0y > t1y:
        a = t0y; t0y = t1y; t1y = a
    t0z = (z0 - oz) * invz; t1z = (z1 - oz) * invz
    if t0z > t1z:
        a = t0z; t0z = t1z; t1z = a
    tn = t0x
    ax = 0
    if t0y > tn:
        tn = t0y; ax = 1
    if t0z > tn:
        tn = t0z; ax = 2
    tf = t1x
    if t1y < tf: tf = t1y
    if t1z < tf: tf = t1z
    if (tn < tf) and (tn > 0.0) and (tn < best[0]):
        best[0] = tn
        best[2] = ax
        return True
    return False


@njit(cache=True)
def _hit_obj(ox, oy, oz, dx, dy, dz, invx, invy, invz, q, boxes, best):
    if boxes[q + XFORM] > 0.5:
        c = boxes[q + ROTC]; s = boxes[q + ROTS]
        lox = c * (ox - boxes[q + B0X]) - s * (oz - boxes[q + B0Z])
        loy = oy - boxes[q + B0Y]
        loz = s * (ox - boxes[q + B0X]) + c * (oz - boxes[q + B0Z])
        ldx = c * dx - s * dz
        ldy = dy
        ldz = s * dx + c * dz
        ilx = 1.0 / (ldx if abs(ldx) > 1e-9 else 1e-9)
        ily = 1.0 / (ldy if abs(ldy) > 1e-9 else 1e-9)
        ilz = 1.0 / (ldz if abs(ldz) > 1e-9 else 1e-9)
        return _slab(lox, loy, loz, ldx, ldy, ldz, ilx, ily, ilz,
                     0.0, 0.0, 0.0,
                     boxes[q + B1X], boxes[q + B1Y], boxes[q + B1Z], best)
    return _slab(ox, oy, oz, dx, dy, dz, invx, invy, invz,
                 boxes[q + B0X], boxes[q + B0Y], boxes[q + B0Z],
                 boxes[q + B1X], boxes[q + B1Y], boxes[q + B1Z], best)


@njit(cache=True)
def _hit_edges(ox, oy, oz, dx, dy, dz, invx, invy, invz, cell, head, ebox, enext, boxes, best):
    e = head[cell]
    while e >= 0:
        b = ebox[e]
        q = b * S
        if _hit_obj(ox, oy, oz, dx, dy, dz, invx, invy, invz, q, boxes, best):
            best[1] = b
        e = enext[e]


@njit(cache=True)
def _hit_global(ox, oy, oz, dx, dy, dz, invx, invy, invz, ghead, gnxt, boxes, best):
    b = ghead
    while b >= 0:
        q = b * S
        if _hit_obj(ox, oy, oz, dx, dy, dz, invx, invy, invz, q, boxes, best):
            best[1] = b
        b = gnxt[b]


@njit(cache=True)
def _occluded(px, py, pz, invx, invy, invz, q, boxes, maxdist):
    if boxes[q + XFORM] > 0.5:
        c = boxes[q + ROTC]; s = boxes[q + ROTS]
        lox = c * (px - boxes[q + B0X]) - s * (pz - boxes[q + B0Z])
        loy = py - boxes[q + B0Y]
        loz = s * (px - boxes[q + B0X]) + c * (pz - boxes[q + B0Z])
        ldx = c * (1.0 / invx) - s * (1.0 / invz) if False else 0.0
        x0 = 0.0; y0 = 0.0; z0 = 0.0
        x1 = boxes[q + B1X]; y1 = boxes[q + B1Y]; z1 = boxes[q + B1Z]
    else:
        lox = px; loy = py; loz = pz
        x0 = boxes[q + B0X]; y0 = boxes[q + B0Y]; z0 = boxes[q + B0Z]
        x1 = boxes[q + B1X]; y1 = boxes[q + B1Y]; z1 = boxes[q + B1Z]
    u0x = (x0 - lox) * invx; u1x = (x1 - lox) * invx
    if u0x > u1x:
        a = u0x; u0x = u1x; u1x = a
    u0y = (y0 - loy) * invy; u1y = (y1 - loy) * invy
    if u0y > u1y:
        a = u0y; u0y = u1y; u1y = a
    u0z = (z0 - loz) * invz; u1z = (z1 - loz) * invz
    if u0z > u1z:
        a = u0z; u0z = u1z; u1z = a
    uu = u0x
    if u0y > uu: uu = u0y
    if u0z > uu: uu = u0z
    vv = u1x
    if u1y < vv: vv = u1y
    if u1z < vv: vv = u1z
    return uu < vv and vv > 0.002 and uu < maxdist


@njit(cache=True)
def _shadow(px, py, pz, nx, ny, nz, lx, ly, lz, head, ebox, enext, boxes, ghead, gnxt,
            ncell, cminx, cminy, cminz, step, maxdist):
    if lx * nx + ly * ny + lz * nz < 0.03:
        return 0.0
    invx = 1.0 / (lx if abs(lx) > 1e-9 else 1e-9)
    invy = 1.0 / (ly if abs(ly) > 1e-9 else 1e-9)
    invz = 1.0 / (lz if abs(lz) > 1e-9 else 1e-9)
    # globals
    b = ghead
    while b >= 0:
        q = b * S
        if _occluded(px, py, pz, invx, invy, invz, q, boxes, maxdist):
            fl = int(boxes[q + FLAG])
            if fl != 1 and fl != 3:
                return 0.0
        b = gnxt[b]
    # clip to grid
    limx = cminx + ncell * step
    limy = cminy + ncell * step
    limz = cminz + ncell * step
    tx1 = (cminx - px) * invx; tx2 = (limx - px) * invx
    if tx1 > tx2:
        a = tx1; tx1 = tx2; tx2 = a
    ty1 = (cminy - py) * invy; ty2 = (limy - py) * invy
    if ty1 > ty2:
        a = ty1; ty1 = ty2; ty2 = a
    tz1 = (cminz - pz) * invz; tz2 = (limz - pz) * invz
    if tz1 > tz2:
        a = tz1; tz1 = tz2; tz2 = a
    tn = tx1
    if ty1 > tn: tn = ty1
    if tz1 > tn: tn = tz1
    tf = tx2
    if ty2 < tf: tf = ty2
    if tz2 < tf: tf = tz2
    if tn < 0.002:
        tn = 0.002
    if tf > maxdist:
        tf = maxdist
    if tn >= tf:
        return 1.0
    sx0 = px + lx * tn; sy0 = py + ly * tn; sz0 = pz + lz * tn
    ix = int((sx0 - cminx) / step)
    iy = int((sy0 - cminy) / step)
    iz = int((sz0 - cminz) / step)
    if ix < 0: ix = 0
    if iy < 0: iy = 0
    if iz < 0: iz = 0
    if ix >= ncell: ix = ncell - 1
    if iy >= ncell: iy = ncell - 1
    if iz >= ncell: iz = ncell - 1
    sgx = 1 if lx > 0 else -1
    sgy = 1 if ly > 0 else -1
    sgz = 1 if lz > 0 else -1
    tdx = abs(step * invx); tdy = abs(step * invy); tdz = abs(step * invz)
    tmx = (cminx + (ix + (1 if sgx > 0 else 0)) * step - px) * invx
    tmy = (cminy + (iy + (1 if sgy > 0 else 0)) * step - py) * invy
    tmz = (cminz + (iz + (1 if sgz > 0 else 0)) * step - pz) * invz
    for _ in range(220):
        cell = (iz * ncell + iy) * ncell + ix
        e = head[cell]
        while e >= 0:
            b = ebox[e]
            q = b * S
            if _occluded(px, py, pz, invx, invy, invz, q, boxes, maxdist):
                fl = int(boxes[q + FLAG])
                if fl != 1 and fl != 3:
                    return 0.0
            e = enext[e]
        if tmx < tmy:
            if tmx < tmz:
                ix += sgx; t = tmx; tmx += tdx
            else:
                iz += sgz; t = tmz; tmz += tdz
        else:
            if tmy < tmz:
                iy += sgy; t = tmy; tmy += tdy
            else:
                iz += sgz; t = tmz; tmz += tdz
        if t > tf:
            break
        if ix < 0 or iy < 0 or iz < 0 or ix >= ncell or iy >= ncell or iz >= ncell:
            break
    return 1.0


# ---------------------------------------------------------------------------
#  shading
# ---------------------------------------------------------------------------
@njit(cache=True, inline='always')
def _tone(x):
    a = 0.92
    return (x * (a * x + 0.30)) / (x * (a * x + 0.34) + 0.2)


@njit(cache=True)
def _trace(ox, oy, oz, dx, dy, dz, boxes, head, ebox, enext, ghead, gnxt,
           ncell, cminx, cminy, cminz, step, best):
    invx = 1.0 / (dx if abs(dx) > 1e-9 else 1e-9)
    invy = 1.0 / (dy if abs(dy) > 1e-9 else 1e-9)
    invz = 1.0 / (dz if abs(dz) > 1e-9 else 1e-9)
    if ghead >= 0:
        _hit_global(ox, oy, oz, dx, dy, dz, invx, invy, invz, ghead, gnxt, boxes, best)
    limx = cminx + ncell * step
    limy = cminy + ncell * step
    limz = cminz + ncell * step
    tx1 = (cminx - ox) * invx; tx2 = (limx - ox) * invx
    if tx1 > tx2:
        a = tx1; tx1 = tx2; tx2 = a
    ty1 = (cminy - oy) * invy; ty2 = (limy - oy) * invy
    if ty1 > ty2:
        a = ty1; ty1 = ty2; ty2 = a
    tz1 = (cminz - oz) * invz; tz2 = (limz - oz) * invz
    if tz1 > tz2:
        a = tz1; tz1 = tz2; tz2 = a
    tn = tx1
    if ty1 > tn: tn = ty1
    if tz1 > tn: tn = tz1
    tf = tx2
    if ty2 < tf: tf = ty2
    if tz2 < tf: tf = tz2
    if tn < 0.0:
        tn = 0.0
    if tn >= tf:
        return
    sx0 = ox + dx * (tn + 1e-4)
    sy0 = oy + dy * (tn + 1e-4)
    sz0 = oz + dz * (tn + 1e-4)
    ix = int((sx0 - cminx) / step)
    iy = int((sy0 - cminy) / step)
    iz = int((sz0 - cminz) / step)
    if ix < 0: ix = 0
    if iy < 0: iy = 0
    if iz < 0: iz = 0
    if ix >= ncell: ix = ncell - 1
    if iy >= ncell: iy = ncell - 1
    if iz >= ncell: iz = ncell - 1
    sgx = 1 if dx > 0 else -1
    sgy = 1 if dy > 0 else -1
    sgz = 1 if dz > 0 else -1
    tdx = abs(step * invx); tdy = abs(step * invy); tdz = abs(step * invz)
    tmx = (cminx + (ix + (1 if sgx > 0 else 0)) * step - ox) * invx
    tmy = (cminy + (iy + (1 if sgy > 0 else 0)) * step - oy) * invy
    tmz = (cminz + (iz + (1 if sgz > 0 else 0)) * step - oz) * invz
    tcell = tn
    for _ in range(900):
        cell = (iz * ncell + iy) * ncell + ix
        if head[cell] >= 0:
            _hit_edges(ox, oy, oz, dx, dy, dz, invx, invy, invz, cell, head, ebox, enext, boxes, best)
        if tmx < tmy:
            if tmx < tmz:
                if tmx > best[0]:
                    break
                ix += sgx; tcell = tmx; tmx += tdx
            else:
                if tmz > best[0]:
                    break
                iz += sgz; tcell = tmz; tmz += tdz
        else:
            if tmy < tmz:
                if tmy > best[0]:
                    break
                iy += sgy; tcell = tmy; tmy += tdy
            else:
                if tmz > best[0]:
                    break
                iz += sgz; tcell = tmz; tmz += tdz
        if ix < 0 or iy < 0 or iz < 0 or ix >= ncell or iy >= ncell or iz >= ncell:
            break


@njit(cache=True)
def _shade(ox, oy, oz, dx, dy, dz, boxes, head, ebox, enext, ghead, gnxt,
           ncell, cminx, cminy, cminz, step,
           lx, ly, lz, skyr, skyg, skyb, gndr, gndg, gndb, sunr, sung, sunb,
           fogr, fogg, fogb, fogd, frame, exposure, amb, depth, best):
    best[0] = 1e30
    best[1] = -1.0
    best[2] = 0.0
    _trace(ox, oy, oz, dx, dy, dz, boxes, head, ebox, enext, ghead, gnxt,
           ncell, cminx, cminy, cminz, step, best)
    if best[1] < 0.0:
        depth[0] = 1e9
        up = _safe(0.5 + 0.5 * dy, 0.0, 1.0)
        t2 = up * up * (3.0 - 2.0 * up)
        rr = skyr * t2 + fogr * (1 - t2)
        gg = skyg * t2 + fogg * (1 - t2)
        bb = skyb * t2 + fogb * (1 - t2)
        if dy > 0.02:
            tcl = (72.0 - oy) / dy
            if tcl > 0.0:
                cx = ox + dx * tcl
                cz = oz + dz * tcl
                # blocky cumulus: coarse 10-unit cells with soft edges
                n = _vnoise(cx * 0.028, 0.7, cz * 0.028, 91)
                n2 = _vnoise(cx * 0.075, 3.1, cz * 0.075, 37)
                c = n * 0.72 + n2 * 0.28
                cov = _safe((c - 0.56) * 6.0, 0.0, 1.0)
                fade = _safe(1.0 - tcl / 520.0, 0.0, 1.0)
                if cov > 0.0:
                    # light from the sun side, shading underneath
                    lit = 0.72 + 0.30 * _safe(n2 * 1.6 - 0.3, 0.0, 1.0)
                    cr2 = 1.55 * lit
                    cg2 = 1.52 * lit
                    cb2 = 1.50 * lit
                    a = cov * fade
                    rr = rr * (1 - a) + cr2 * a
                    gg = gg * (1 - a) + cg2 * a
                    bb = bb * (1 - a) + cb2 * a
        return (rr, gg, bb)
    bq = int(best[1]) * S
    t = best[0]
    depth[0] = t
    ax = int(best[2])
    px = ox + dx * t
    py = oy + dy * t
    pz = oz + dz * t
    local = boxes[bq + XFORM] > 0.5
    if local:
        c = boxes[bq + ROTC]; s = boxes[bq + ROTS]
        lpx = c * (px - boxes[bq + B0X]) - s * (pz - boxes[bq + B0Z])
        lpy = py - boxes[bq + B0Y]
        lpz = s * (px - boxes[bq + B0X]) + c * (pz - boxes[bq + B0Z])
        bx0 = 0.0; by0 = 0.0; bz0 = 0.0
    else:
        lpx = px; lpy = py; lpz = pz
        bx0 = boxes[bq + B0X]; by0 = boxes[bq + B0Y]; bz0 = boxes[bq + B0Z]
    bx1 = boxes[bq + B1X]; by1 = boxes[bq + B1Y]; bz1 = boxes[bq + B1Z]
    nx = 0.0; ny = 0.0; nz = 0.0
    if ax == 0:
        nx = -1.0 if dx > 0 else 1.0
    elif ax == 1:
        ny = -1.0 if dy > 0 else 1.0
    else:
        nz = -1.0 if dz > 0 else 1.0
    if local:
        c = boxes[bq + ROTC]; s = boxes[bq + ROTS]
        wnx = c * nx + s * nz
        wnz = -s * nx + c * nz
        nx = wnx; nz = wnz
    # bevel darkening near edges
    bev = boxes[bq + BEV]
    shade_bev = 1.0
    if bev > 0.0:
        if ax == 0:
            e0 = lpy - by0; e1 = by1 - lpy; e2 = lpz - bz0; e3 = bz1 - lpz
        elif ax == 1:
            e0 = lpx - bx0; e1 = bx1 - lpx; e2 = lpz - bz0; e3 = bz1 - lpz
        else:
            e0 = lpx - bx0; e1 = bx1 - lpx; e2 = lpy - by0; e3 = by1 - lpy
        m = e0
        if e1 < m: m = e1
        if e2 < m: m = e2
        if e3 < m: m = e3
        if m < bev:
            shade_bev = 0.40 + 0.60 * (m / bev)
    # texel coords (mirrored world grid)
    if ax == 0:
        u = lpz - bz0
        v = lpy - by0
    elif ax == 1:
        u = lpx - bx0
        v = lpz - bz0
    else:
        u = lpx - bx0
        v = lpy - by0
    tex = int(boxes[bq + TEX])
    if ax == 1:
        if ny > 0 and boxes[bq + TEXTOP] >= 0:
            tex = int(boxes[bq + TEXTOP])
        elif ny < 0 and boxes[bq + TEXBOT] >= 0:
            tex = int(boxes[bq + TEXBOT])
    if tex == TX_BEAM:
        axx = int(boxes[bq + AXIS])
        if axx == 0:
            along = lpx
        elif axx == 1:
            along = lpy
        else:
            along = lpz
        u = along - boxes[bq + I0] + frame * boxes[bq + SPEED]
    pinv = boxes[bq + PINV]
    eu = u * pinv
    ev = v * pinv
    su = abs(eu - 2.0 * math.floor(eu * 0.5))
    sv = abs(ev - 2.0 * math.floor(ev * 0.5))
    if su > 1.0:
        su = 2.0 - su
    if sv > 1.0:
        sv = 2.0 - sv
    seed = int(boxes[bq + LOCALID])
    m = _pat(tex, su * 16.0, sv * 16.0, seed, boxes[bq + T1], boxes[bq + T2])
    ns = boxes[bq + NOISE]
    if ns > 0.0:
        m *= 0.80 + ns * _vnoise(px * 1.7, py * 1.7, pz * 1.7, 31)
    m *= boxes[bq + SHADE]
    r = boxes[bq + ALB] * m * shade_bev
    g = boxes[bq + ALG] * m * shade_bev
    b = boxes[bq + ALBB] * m * shade_bev
    fl = int(boxes[bq + FLAG])
    if fl == 2:
        return (r * 1.2, g * 1.2, b * 1.2)
    sh = 1.0
    if _shadow(px + nx * 0.003, py + ny * 0.003, pz + nz * 0.003, nx, ny, nz,
               lx, ly, lz, head, ebox, enext, boxes, ghead, gnxt,
               ncell, cminx, cminy, cminz, step, 140.0) > 0.0:
        dv = 0.05
        acc = 1.0
        acc += _shadow(px + nx * 0.003, py + ny * 0.003, pz + nz * 0.003, nx, ny, nz,
                       lx + dv, ly, lz, head, ebox, enext, boxes, ghead, gnxt,
                       ncell, cminx, cminy, cminz, step, 140.0)
        acc += _shadow(px + nx * 0.003, py + ny * 0.003, pz + nz * 0.003, nx, ny, nz,
                       lx - dv * 0.5, ly + dv, lz, head, ebox, enext, boxes, ghead, gnxt,
                       ncell, cminx, cminy, cminz, step, 140.0)
        acc += _shadow(px + nx * 0.003, py + ny * 0.003, pz + nz * 0.003, nx, ny, nz,
                       lx, ly + dv * 0.6, lz - dv * 0.8, head, ebox, enext, boxes, ghead, gnxt,
                       ncell, cminx, cminy, cminz, step, 140.0)
        sh = acc * 0.25
    ndl = nx * lx + ny * ly + nz * lz
    dv2 = _safe(ndl * 0.5 + 0.5, 0.0, 1.0)
    diff = dv2 * dv2 * sh
    hemi = _safe(0.5 + 0.5 * ny, 0.0, 1.0)
    ar = gndr + (skyr - gndr) * hemi
    ag = gndg + (skyg - gndg) * hemi
    ab = gndb + (skyb - gndb) * hemi
    cr = r * (sunr * diff + ar * amb)
    cg = g * (sung * diff + ag * amb)
    cb = b * (sunb * diff + ab * amb)
    spec = boxes[bq + SPEC]
    if spec > 0.0 and diff > 0.0:
        hx = lx - dx; hy = ly - dy; hz = lz - dz
        hl = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-9
        hx /= hl; hy /= hl; hz /= hl
        ndh = nx * hx + ny * hy + nz * hz
        if ndh > 0.0:
            p = 4.0 + (1.0 - boxes[bq + ROUGH]) * 160.0
            s = (ndh ** p) * spec * diff
            cr += sunr * s
            cg += sung * s
            cb += sunb * s
    er = boxes[bq + EMR]; eg = boxes[bq + EMG]; eb = boxes[bq + EMB]
    if er > 0.0 or eg > 0.0 or eb > 0.0:
        cr += er; cg += eg; cb += eb
    fd = fogd * boxes[bq + FOGM]
    f = 1.0 - math.exp(-t / fd)
    f = f * f * (3.0 - 2.0 * f)
    cr = cr + (fogr - cr) * f
    cg = cg + (fogg - cg) * f
    cb = cb + (fogb - cb) * f
    return (_tone(cr * exposure), _tone(cg * exposure), _tone(cb * exposure))


@njit(parallel=True, cache=True)
def render_rows(y0, y1, W, H, ox, oy, oz, fwd, rgt, upv, fpx,
                boxes, head, ebox, enext, ghead, gnxt, ncell, cminx, cminy, cminz, step,
                lx, ly, lz, skyr, skyg, skyb, gndr, gndg, gndb, sunr, sung, sunb,
                fogr, fogg, fogb, fogd, frame, exposure, amb, out, dbuf):
    for yy in prange(y0, y1):
        best = np.empty(3)
        dep = np.empty(1)
        ndc_y = -((yy + 0.5) - H * 0.5) / fpx
        for xx in range(W):
            ndc_x = ((xx + 0.5) - W * 0.5) / fpx
            dx = fwd[0] + rgt[0] * ndc_x + upv[0] * ndc_y
            dy = fwd[1] + rgt[1] * ndc_x + upv[1] * ndc_y
            dz = fwd[2] + rgt[2] * ndc_x + upv[2] * ndc_y
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            dx /= l; dy /= l; dz /= l
            r, g, b = _shade(ox, oy, oz, dx, dy, dz, boxes, head, ebox, enext, ghead, gnxt,
                             ncell, cminx, cminy, cminz, step, lx, ly, lz,
                             skyr, skyg, skyb, gndr, gndg, gndb, sunr, sung, sunb,
                             fogr, fogg, fogb, fogd, frame, exposure, amb, dep, best)
            dbuf[yy, xx] = dep[0]
            out[yy, xx, 0] = r
            out[yy, xx, 1] = g
            out[yy, xx, 2] = b


# ---------------------------------------------------------------------------
#  scene
# ---------------------------------------------------------------------------
class Scene:
    def __init__(self, step=4.0):
        self.boxes = []
        self.step = step
        self.fog = (0.52, 0.64, 0.82)
        self.fogd = 320.0
        self.sky = (0.30, 0.46, 0.72)
        self.gnd = (0.11, 0.12, 0.10)
        self.sun = (0.68, 0.65, 0.58)
        self.sun_dir = norm((0.45, 0.80, 0.40))
        self.amb = 0.30
        self.exposure = 1.0

    def add(self, p0, p1, albedo, tex=TX_SOLID, axis=2, i0=0.0, i1=0.0, speed=0.0,
            rough=0.85, spec=0.0, pitch=1.0, bevel=0.0, noise=0.0, local=False, flag=0,
            t1=0.0, t2=0.0, localid=0, textop=-1, texbot=-1, fogm=1.0, shade=1.0, yaw=None):
        row = np.zeros(S)
        row[B0X] = p0[0]; row[B0Y] = p0[1]; row[B0Z] = p0[2]
        row[B1X] = p1[0]; row[B1Y] = p1[1]; row[B1Z] = p1[2]
        # palette entries are authored in sRGB; render in linear light
        row[ALB] = _s2l(albedo[0]); row[ALG] = _s2l(albedo[1]); row[ALBB] = _s2l(albedo[2])
        row[TEX] = tex
        row[AXIS] = axis
        row[I0] = i0; row[I1] = i1
        row[SPEED] = speed
        row[ROUGH] = rough
        row[SPEC] = spec
        row[PINV] = pitch
        row[BEV] = bevel
        row[NOISE] = noise
        row[XFORM] = 1.0 if local else 0.0
        row[FLAG] = flag
        row[T1] = t1; row[T2] = t2
        row[LOCALID] = localid if localid else len(self.boxes)
        row[TEXTOP] = float(textop)
        row[TEXBOT] = float(texbot)
        row[FOGM] = fogm
        row[SHADE] = shade
        if yaw is not None:
            row[ROTC] = math.cos(yaw)
            row[ROTS] = math.sin(yaw)
        self.boxes.append(row)
        return len(self.boxes) - 1

    def add_emissive(self, p0, p1, albedo, color, tex=TX_SOLID, **kw):
        i = self.add(p0, p1, albedo, tex=tex, **kw)
        self.boxes[i][EMR] = color[0]; self.boxes[i][EMG] = color[1]; self.boxes[i][EMB] = color[2]
        return i

    def add_glass(self, p0, p1, albedo, **kw):
        return self.add(p0, p1, albedo, flag=1, tex=TX_GLASS, rough=0.3, spec=0.8, **kw)

    def build(self):
        boxes = np.array(self.boxes, dtype=np.float64) if self.boxes else np.zeros((0, S))
        n = len(boxes)
        lo = boxes[:, 0:3].min(axis=0)
        hi = boxes[:, 3:6].max(axis=0)
        step = float(self.step)
        ncell = int(math.ceil(max(hi - lo) / step)) + 2
        cmin = lo - step
        c0 = np.floor((boxes[:, 0:3] - cmin) / step).astype(np.int64)
        c1 = np.floor((boxes[:, 3:6] - cmin) / step).astype(np.int64)
        np.clip(c0, 0, ncell - 1, out=c0)
        np.clip(c1, 0, ncell - 1, out=c1)
        head = np.full(ncell * ncell * ncell, -1, dtype=np.int64)
        counts = (c1[:, 0] - c0[:, 0] + 1) * (c1[:, 1] - c0[:, 1] + 1) * (c1[:, 2] - c0[:, 2] + 1)
        is_global = counts > 64
        ebox = []; enext = []
        # globals
        ghead = -1
        gnxt = np.full(n, -1, dtype=np.int64)
        for i in range(n - 1, -1, -1):
            if is_global[i]:
                gnxt[i] = ghead
                ghead = i
        # per-cell edges
        for i in range(n):
            if is_global[i]:
                continue
            if counts[i] == 1:
                c = (c1[i, 2] * ncell + c1[i, 1]) * ncell + c1[i, 0]
                c = (c0[i, 2] * ncell + c0[i, 1]) * ncell + c0[i, 0]
                ebox.append(i); enext.append(head[c]); head[c] = len(ebox) - 1
            else:
                for k in range(c0[i, 2], c1[i, 2] + 1):
                    for j in range(c0[i, 1], c1[i, 1] + 1):
                        for ii in range(c0[i, 0], c1[i, 0] + 1):
                            c = (k * ncell + j) * ncell + ii
                            ebox.append(i); enext.append(head[c]); head[c] = len(ebox) - 1
        self.boxes_arr = boxes
        self.head = head
        self.ebox = np.array(ebox, dtype=np.int64)
        self.enext = np.array(enext, dtype=np.int64)
        self.ghead = ghead
        self.gnxt = gnxt
        self.ncell = ncell
        self.cmin = cmin
        return boxes

    def set_sun(self, d):
        self.sun_dir = norm(d)

    def render(self, eye, target, W, H, fov_deg=60.0, up=(0, 1, 0), frame=0.0, out=None,
               rows=None, want_depth=False, sun_mult=1.0):
        boxes = np.ascontiguousarray(self.boxes_arr.reshape(-1))
        eye, f, r, u = look_at(eye, target, up)
        fpx = (W * 0.5) / math.tan(math.radians(fov_deg) * 0.5)
        if out is None:
            out = np.zeros((H, W, 3))
        dbuf = np.zeros((H, W))
        sun = self.sun_dir
        y0, y1 = (0, H) if rows is None else rows
        render_rows(y0, y1, W, H, eye[0], eye[1], eye[2], f, r, u, fpx,
                    boxes, self.head, self.ebox, self.enext, self.ghead, self.gnxt,
                    self.ncell, self.cmin[0], self.cmin[1], self.cmin[2], self.step,
                    sun[0], sun[1], sun[2],
                    self.sky[0], self.sky[1], self.sky[2],
                    self.gnd[0], self.gnd[1], self.gnd[2],
                    self.sun[0] * sun_mult, self.sun[1] * sun_mult, self.sun[2] * sun_mult,
                    self.fog[0], self.fog[1], self.fog[2], self.fogd,
                    frame, self.exposure, self.amb, out, dbuf)
        if want_depth:
            self.depth = dbuf
        return out
