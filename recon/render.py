"""Voxel (Minecraft-like) raycasting renderer.

Pure numpy/numba software renderer:
  * 2.5D accelerated traversal (2D column DDA + vertical slab march)
  * procedural texture atlas with mip filtering
  * sun visibility shadow map + face shading + neighbour AO
  * sky gradient, sun glow, procedural blocky clouds
  * transparent media (water / glass)
  * analytic textured entity boxes (blocky characters)
  * post: bloom, warm grade, vignette
"""
import math
import numpy as np
from numba import njit, prange

from blocks import TILE, ATLAS_TILES, ATLAS_PX

AMB_TINT = (0.93, 0.97, 1.10)
SUN_TINT = (1.10, 1.02, 0.88)
TORCH_TINT = (1.25, 0.95, 0.60)


# ---------------------------------------------------------------------------
# texture sampling
# ---------------------------------------------------------------------------
@njit(cache=True, inline='always')
def _wrapf(v):
    return v - math.floor(v)


@njit(cache=True, inline='always')
def sample_tile(mip, tile, u, v, level):
    tiles = ATLAS_TILES >> level if level < 5 else 1
    if tiles < 1:
        tiles = 1
    tsz = (ATLAS_PX >> level) / tiles
    tx = (tile % tiles) * tsz
    ty = (tile // tiles) * tsz
    fx = _wrapf(u) * tsz - 0.5
    fy = _wrapf(v) * tsz - 0.5
    # nearest sample (crisp minecraft texels)
    x0 = int(math.floor(fx + 0.5)) % tsz
    y0 = int(math.floor(fy + 0.5)) % tsz
    px = int(tx + x0); py = int(ty + y0)
    h = mip.shape[0] - 1
    w = mip.shape[1] - 1
    if px < 0:
        px = 0
    if px > w:
        px = w
    if py < 0:
        py = 0
    if py > h:
        py = h
    return mip[py, px]


@njit(cache=True)
def sample_tex(tiles, u, v, level, m0, m1, m2, m3, m4):
    if level <= 0:
        return sample_tile(m0, tiles, u, v, 0)
    elif level == 1:
        return sample_tile(m1, tiles, u, v, 1)
    elif level == 2:
        return sample_tile(m2, tiles, u, v, 2)
    elif level == 3:
        return sample_tile(m3, tiles, u, v, 3)
    else:
        return sample_tile(m4, tiles, u, v, 4)


@njit(cache=True, inline='always')
def sample_cloud(cl, u, v):
    """Bilinear sample of the cloud density field (wraps)."""
    h = cl.shape[0]; w = cl.shape[1]
    fx = _wrapf(u) * w - 0.5
    fy = _wrapf(v) * h - 0.5
    x0 = int(math.floor(fx)); y0 = int(math.floor(fy))
    ax = fx - x0; ay = fy - y0
    x1 = (x0 + 1) % w; y1 = (y0 + 1) % h
    x0 = x0 % w; y0 = y0 % h
    c0 = cl[y0, x0] * (1 - ax) + cl[y0, x1] * ax
    c1 = cl[y1, x0] * (1 - ax) + cl[y1, x1] * ax
    return c0 * (1 - ay) + c1 * ay


# ---------------------------------------------------------------------------
# main kernel
# ---------------------------------------------------------------------------
@njit(cache=True, parallel=True)
def render_kernel(blocks, colmax, solid, face_tex, light_emit, tex_alpha,
                  shadowmap, blocklight, cam_pos, cam_fwd, cam_right, cam_up, tan_half_fov,
                  width, height, aspect,
                  sky_top, sky_horizon, sun_dir, sun_color, amb_color,
                  fog_color, fog_density, cloud_alt, cl,
                  cloud_scale, cloud_cover,
                  box_c, box_h, box_tex, ent_bbox, ent_off,
                  exposure, saturation, m0, m1, m2, m3, m4, bloom_amt):
    nx, ny, nz = blocks.shape
    bg = np.zeros((height, width, 3), np.float32)

    for py in prange(height):
        ndc_y = (1.0 - 2.0 * (py + 0.5) / height) * tan_half_fov
        for px in range(width):
            ndc_x = (2.0 * (px + 0.5) / width - 1.0) * tan_half_fov * aspect
            dx = cam_fwd[0] + cam_right[0] * ndc_x + cam_up[0] * ndc_y
            dy = cam_fwd[1] + cam_right[1] * ndc_x + cam_up[1] * ndc_y
            dz = cam_fwd[2] + cam_right[2] * ndc_x + cam_up[2] * ndc_y
            inv = 1.0 / math.sqrt(dx * dx + dy * dy + dz * dz)
            dx *= inv; dy *= inv; dz *= inv

            ox = cam_pos[0]; oy = cam_pos[1]; oz = cam_pos[2]

            col = np.zeros(3, np.float32)
            alpha_acc = 1.0
            hitdist = 1e30

            # ---------------- 2D column DDA ----------------
            bx = int(math.floor(ox)); bz = int(math.floor(oz))
            stepx = 1 if dx > 0 else -1
            stepz = 1 if dz > 0 else -1
            tdx = abs(1.0 / dx) if abs(dx) > 1e-12 else 1e30
            tdz = abs(1.0 / dz) if abs(dz) > 1e-12 else 1e30
            if dx > 0:
                tmx = ((bx + 1) - ox) * tdx
            else:
                tmx = (ox - bx) * tdx
            if dz > 0:
                tmz = ((bz + 1) - oz) * tdz
            else:
                tmz = (oz - bz) * tdz
            ty_ = abs(1.0 / dy) if abs(dy) > 1e-12 else 1e30
            # world exit distance
            t_exit = 1e30
            if abs(dx) > 1e-12:
                t_exit = min(t_exit, max((0.0 - ox) / dx, (nx - ox) / dx))
            if abs(dy) > 1e-12:
                t_exit = min(t_exit, max((0.0 - oy) / dy, (ny - oy) / dy))
            if abs(dz) > 1e-12:
                t_exit = min(t_exit, max((0.0 - oz) / dz, (nz - oz) / dz))

            tcol = 0.0
            guard = 0
            while guard < 512 and tcol < t_exit:
                guard += 1
                tnext = tmx if tmx < tmz else tmz
                if bx >= 0 and bx < nx and bz >= 0 and bz < nz:
                    cm = colmax[bx, bz]
                    if cm > 0:
                        ta = tcol
                        tb = tnext
                        if tb > t_exit:
                            tb = t_exit
                        ya = oy + dy * ta
                        yb = oy + dy * tb
                        lo = ya if ya < yb else yb
                        hi = yb if ya < yb else ya
                        if hi >= 0.0 and lo <= cm and abs(dy) > 1e-6:
                            # vertical march inside this column
                            t0 = tcol
                            ystart = oy + dy * t0
                            yy = int(math.floor(ystart))
                            yend = int(math.floor(min(hi, cm - 1.0)))
                            ybeg = int(math.floor(max(lo, 0.0)))
                            if ybeg < 0:
                                ybeg = 0
                            if yend > ny - 1:
                                yend = ny - 1
                            ystep = 1 if dy > 0 else -1
                            if dy > 1e-12:
                                if yy < ybeg:
                                    yy = ybeg
                            elif dy < -1e-12:
                                if yy > yend:
                                    yy = yend
                            else:
                                yy = int(math.floor(oy))
                                yend = yy
                                ybeg = yy
                            guardv = 0
                            while guardv < 96:
                                guardv += 1
                                if ystep > 0:
                                    if yy > yend:
                                        break
                                else:
                                    if yy < ybeg:
                                        break
                                if 0 <= yy < ny:
                                    b = blocks[bx, yy, bz]
                                    if b != 0:
                                        if dy > 1e-12:
                                            th = (yy - oy) / dy
                                            face = 3
                                        elif dy < -1e-12:
                                            th = ((yy + 1) - oy) / dy
                                            face = 2
                                        else:
                                            th = tcol
                                            face = 3
                                        if th < tcol:
                                            th = tcol
                                        if th > tnext:
                                            th = tnext
                                        _shade(b, face, bx, yy, bz, th, ox, oy, oz, dx, dy, dz,
                                               blocks, solid, face_tex, tex_alpha, light_emit,
                                               shadowmap, blocklight, sun_dir, sun_color, amb_color, fog_color,
                                               fog_density, col, alpha_acc, m0, m1, m2, m3, m4)
                                        hitdist = th
                                        break
                                yy += ystep
                            if hitdist < 1e29:
                                break
                # advance one column
                if tmx < tmz:
                    tcol = tmx
                    bx += stepx
                    tmx += tdx
                else:
                    tcol = tmz
                    bz += stepz
                    tmz += tdz

            # ---------------- side faces (x/z) ----------------
            # The column march above only finds vertical (y) faces.  Side faces
            # are resolved with a coarse voxel walk when the vertical march found
            # nothing but the column contains blocks near the ray height.
            if hitdist > 1e29:
                t = _side_walk(blocks, colmax, solid, bx, bz, ox, oy, oz, dx, dy, dz,
                               nx, ny, nz, face_tex, tex_alpha, light_emit, shadowmap, blocklight,
                               sun_dir, sun_color, amb_color, fog_color, fog_density,
                               col, alpha_acc, m0, m1, m2, m3, m4)
                if t < 1e29:
                    hitdist = t

            if hitdist > 1e29:
                # sky
                g = 0.5 + 0.5 * dy
                if g < 0.0:
                    g = 0.0
                if g > 1.0:
                    g = 1.0
                g = np.float32(g ** 0.62)
                skyc = sky_horizon + (sky_top - sky_horizon) * g
                sd = dx * sun_dir[0] + dy * sun_dir[1] + dz * sun_dir[2]
                if sd > 0.0:
                    w_ = np.float32(sd ** 8 * 0.55)
                    skyc = skyc + sun_color * w_
                    if sd > 0.99965:
                        skyc = skyc + np.array([0.9, 0.85, 0.7], np.float32)
                if dy > 0.004:
                    tcl = (cloud_alt - oy) / dy
                    if tcl > 0:
                        cx = ox + dx * tcl
                        cz = oz + dz * tcl
                        den = sample_cloud(cl, cx * cloud_scale, cz * cloud_scale)
                        cov = (den - (1.0 - cloud_cover)) * 2.4
                        if cov > 0:
                            if cov > 1:
                                cov = 1.0
                            cfade = np.float32(math.exp(-tcl * 0.0022))
                            ice = np.float32(1.0 - cov * cfade * 0.95)
                            cce = np.float32(cov * cfade * 0.95)
                            ccol = np.array([1.02, 1.02, 1.04], np.float32) * np.float32(0.80 + 0.20 * min(1.0, dy * 3.0))
                            skyc = skyc * ice + ccol * cce
                col = (col + skyc * np.float32(alpha_acc)).astype(np.float32)

            # ---------------- entities ----------------
            best = hitdist
            ecol = np.zeros(3, np.float32)
            ehit = False
            nent = ent_off.shape[0] - 1
            for e in range(nent):
                if px < ent_bbox[e, 0] or px > ent_bbox[e, 1] or py < ent_bbox[e, 2] or py > ent_bbox[e, 3]:
                    continue
                for bi in range(ent_off[e], ent_off[e + 1]):
                    cx = box_c[bi, 0]; cy = box_c[bi, 1]; cz = box_c[bi, 2]
                    hx0 = box_h[bi, 0]; hy0 = box_h[bi, 1]; hz0 = box_h[bi, 2]
                    tmin = -1e30; tmax = 1e30
                    ok = True
                    if abs(dx) < 1e-10:
                        if ox < cx - hx0 or ox > cx + hx0:
                            ok = False
                    else:
                        t1 = (cx - hx0 - ox) / dx
                        t2 = (cx + hx0 - ox) / dx
                        if t1 > t2:
                            tt = t1; t1 = t2; t2 = tt
                        tmin = t1 if t1 > tmin else tmin
                        tmax = t2 if t2 < tmax else tmax
                    if ok and abs(dy) < 1e-10:
                        if oy < cy - hy0 or oy > cy + hy0:
                            ok = False
                    elif ok:
                        t1 = (cy - hy0 - oy) / dy
                        t2 = (cy + hy0 - oy) / dy
                        if t1 > t2:
                            tt = t1; t1 = t2; t2 = tt
                        if t1 > tmin:
                            tmin = t1
                        if t2 < tmax:
                            tmax = t2
                    if ok and abs(dz) < 1e-10:
                        if oz < cz - hz0 or oz > cz + hz0:
                            ok = False
                    elif ok:
                        t1 = (cz - hz0 - oz) / dz
                        t2 = (cz + hz0 - oz) / dz
                        if t1 > t2:
                            tt = t1; t1 = t2; t2 = tt
                        if t1 > tmin:
                            tmin = t1
                        if t2 < tmax:
                            tmax = t2
                    if not ok or tmax < tmin or tmax < 0:
                        continue
                    thit = tmin if tmin > 0 else tmax
                    if thit < best:
                        qx = ox + dx * thit; qy = oy + dy * thit; qz = oz + dz * thit
                        lx = (qx - (cx - hx0)) / (2 * hx0)
                        ly = (qy - (cy - hy0)) / (2 * hy0)
                        lz = (qz - (cz - hz0)) / (2 * hz0)
                        # face index: 0:+X 1:-X 2:+Y 3:-Y 4:+Z 5:-Z
                        if lx < 0.03:
                            fi = 1; uu = lz; vv = 1.0 - ly
                        elif lx > 0.97:
                            fi = 0; uu = 1.0 - lz; vv = 1.0 - ly
                        elif ly < 0.03:
                            fi = 3; uu = lx; vv = lz
                        elif ly > 0.97:
                            fi = 2; uu = lx; vv = 1.0 - lz
                        elif lz < 0.03:
                            fi = 5; uu = lx; vv = 1.0 - ly
                        else:
                            fi = 4; uu = 1.0 - lx; vv = 1.0 - ly
                        tex = sample_tex(box_tex[bi, fi], uu, vv, 0, m0, m1, m2, m3, m4).astype(np.float32)
                        sh = np.float32(0.62)
                        if fi == 2:
                            sh = np.float32(1.0)
                        elif fi in (0, 1):
                            sh = np.float32(0.80)
                        elif fi in (4, 5):
                            sh = np.float32(0.90)
                        lv = amb_color * np.float32(0.62) + sun_color * (sh * np.float32(0.55))
                        ecol = tex * lv
                        fa = np.float32(1.0 - math.exp(-fog_density * thit))
                        ecol = (ecol * np.float32(1.0 - fa) + fog_color * fa).astype(np.float32)
                        best = thit
                        ehit = True
            if ehit:
                col = ecol

            # grade
            col = col * np.float32(exposure)
            lum = np.float32(0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2])
            for ci in range(3):
                v = lum + (col[ci] - lum) * saturation
                v = v / (1.0 + 0.20 * v)
                v = v * 1.10
                if v < 0:
                    v = 0.0
                if v > 1:
                    v = 1.0
                bg[py, px, ci] = v
    return bg


@njit(cache=True)
def _shade(b, face, bx, by, bz, t, ox, oy, oz, dx, dy, dz,
           blocks, solid, face_tex, tex_alpha, light_emit,
           shadowmap, blocklight, sun_dir, sun_color, amb_color, fog_color,
           fog_density, col, alpha_acc, m0, m1, m2, m3, m4):
    if not (t > 0.0) or t > 1e6:
        t = 1e6
    hx = ox + dx * t; hy = oy + dy * t; hz = oz + dz * t
    fr = hx - math.floor(hx)
    fu = hy - math.floor(hy)
    fv = hz - math.floor(hz)
    if face == 2 or face == 3:
        uu = fr; vv = fv
    elif face == 0 or face == 1:
        uu = fv; vv = 1.0 - fu
    else:
        uu = fr; vv = 1.0 - fu
    level = 0
    lf = math.log2(max(t / 55.0, 1.0))
    level = int(lf)
    if level > 4:
        level = 4
    if level < 0:
        level = 0
    tex = sample_tex(face_tex[b, face], uu, vv, level, m0, m1, m2, m3, m4).astype(np.float32)
    if light_emit[b] > 0.0:
        for ci in range(3):
            col[ci] = tex[ci] * light_emit[b]
        return
    if face == 0:
        nxn, nyn, nzn = 1.0, 0.0, 0.0
    elif face == 1:
        nxn, nyn, nzn = -1.0, 0.0, 0.0
    elif face == 2:
        nxn, nyn, nzn = 0.0, 1.0, 0.0
    elif face == 3:
        nxn, nyn, nzn = 0.0, -1.0, 0.0
    elif face == 4:
        nxn, nyn, nzn = 0.0, 0.0, 1.0
    else:
        nxn, nyn, nzn = 0.0, 0.0, -1.0
    ndl = nxn * sun_dir[0] + nyn * sun_dir[1] + nzn * sun_dir[2]
    if ndl < 0.0:
        ndl = 0.0
    # shadow map (bilinear)
    sm = 1.0
    if sun_dir[1] > 0.02:
        ix = int(hx); iz = int(hz)
        ax = hx - ix; az = hz - iz
        i0 = min(max(ix, 0), shadowmap.shape[0] - 1)
        i1 = min(max(ix + 1, 0), shadowmap.shape[0] - 1)
        j0 = min(max(iz, 0), shadowmap.shape[1] - 1)
        j1 = min(max(iz + 1, 0), shadowmap.shape[1] - 1)
        sm = ((shadowmap[i0, j0] * (1 - ax) + shadowmap[i1, j0] * ax) * (1 - az)
              + (shadowmap[i0, j1] * (1 - ax) + shadowmap[i1, j1] * ax) * az)
    shadow = sm
    # minecraft-like face shading
    if face == 2:
        fs = 1.0
    elif face == 3:
        fs = 0.52
    elif face in (4, 5):
        fs = 0.82
    else:
        fs = 0.68
    # ambient occlusion from neighbouring blocks
    ao = 1.0
    if face in (0, 1):
        occ = 0
        ox_ = bx + (1 if face == 0 else -1)
        for a in (-1, 1):
            for c in (-1, 1):
                if 0 <= ox_ < blocks.shape[0] and 0 <= by + a < blocks.shape[1] and 0 <= bz + c < blocks.shape[2]:
                    if solid[blocks[ox_, by + a, bz + c]] == 1:
                        occ += 1
        ao = 1.0 - 0.055 * occ
    elif face in (4, 5):
        occ = 0
        oz_ = bz + (1 if face == 4 else -1)
        for a in (-1, 1):
            for c in (-1, 1):
                if 0 <= bx + a < blocks.shape[0] and 0 <= by + c < blocks.shape[1] and 0 <= oz_ < blocks.shape[2]:
                    if solid[blocks[bx + a, by + c, oz_]] == 1:
                        occ += 1
        ao = 1.0 - 0.055 * occ
    elif face == 2:
        occ = 0
        for a in (-1, 1):
            for c in (-1, 1):
                if 0 <= bx + a < blocks.shape[0] and 0 <= by + 1 < blocks.shape[1] and 0 <= bz + c < blocks.shape[2]:
                    if solid[blocks[bx + a, by + 1, bz + c]] == 1:
                        occ += 1
        ao = 1.0 - 0.04 * occ
    amb = np.float32(fs * ao * (0.52 + 0.20 * sm))
    lit = np.float32(fs * ao * 0.66 * ndl * sm)
    # torch light from the precomputed block-light field
    bl = np.float32(0.0)
    if blocklight.shape[0] > 1:
        ex = bx + int(round(nxn))
        ey = by + int(round(nyn))
        ez = bz + int(round(nzn))
        if 0 <= ex < blocklight.shape[0] and 0 <= ey < blocklight.shape[1] and 0 <= ez < blocklight.shape[2]:
            bl = blocklight[ex, ey, ez]
    for ci in range(3):
        col[ci] = tex[ci] * (amb * AMB_TINT[ci] + lit * SUN_TINT[ci]) + tex[ci] * bl * TORCH_TINT[ci]
    fa = np.float32(1.0 - math.exp(-fog_density * t))
    for ci in range(3):
        col[ci] = col[ci] * (1.0 - fa) + fog_color[ci] * fa
    opaq = tex_alpha[b]
    if opaq < 0.999:
        for ci in range(3):
            col[ci] = col[ci] * opaq


@njit(cache=True)
def _side_walk(blocks, colmax, solid, bxx, bzz, ox, oy, oz, dx, dy, dz,
               nx, ny, nz, face_tex, tex_alpha, light_emit, shadowmap, blocklight,
               sun_dir, sun_color, amb_color, fog_color, fog_density,
               col, alpha_acc, m0, m1, m2, m3, m4):
    """Resolve hits on vertical (x/z) faces with a voxel DDA.

    Only invoked when the vertical column march found nothing; limited to a
    short range so the average cost stays low.
    """
    bx = int(math.floor(ox)); by = int(math.floor(oy)); bz = int(math.floor(oz))
    stepx = 1 if dx > 0 else -1
    stepy = 1 if dy > 0 else -1
    stepz = 1 if dz > 0 else -1
    tdx = abs(1.0 / dx) if abs(dx) > 1e-12 else 1e30
    tdy = abs(1.0 / dy) if abs(dy) > 1e-12 else 1e30
    tdz = abs(1.0 / dz) if abs(dz) > 1e-12 else 1e30
    tmx = ((bx + 1) - ox) * tdx if dx > 0 else (ox - bx) * tdx
    tmy = ((by + 1) - oy) * tdy if dy > 0 else (oy - by) * tdy
    tmz = ((bz + 1) - oz) * tdz if dz > 0 else (oz - bz) * tdz
    t = 0.0
    for it in range(160):
        if tmx < tmy:
            if tmx < tmz:
                t = tmx; bx += stepx; tmx += tdx; face = 1 if stepx > 0 else 0
            else:
                t = tmz; bz += stepz; tmz += tdz; face = 5 if stepz > 0 else 4
        else:
            if tmy < tmz:
                t = tmy; by += stepy; tmy += tdy; face = 3 if stepy > 0 else 2
            else:
                t = tmz; bz += stepz; tmz += tdz; face = 5 if stepz > 0 else 4
        if bx < -2 or bx > nx + 2 or bz < -2 or bz > nz + 2 or by < -2 or by > ny + 2:
            break
        if bx < 0 or bx >= nx or bz < 0 or bz >= nz or by < 0 or by >= ny:
            continue
        b = blocks[bx, by, bz]
        if b == 0:
            continue
        if colmax[bx, bz] < by:
            continue
        _shade(b, face, bx, by, bz, t, ox, oy, oz, dx, dy, dz,
               blocks, solid, face_tex, tex_alpha, light_emit,
               shadowmap, blocklight, sun_dir, sun_color, amb_color, fog_color,
               fog_density, col, alpha_acc, m0, m1, m2, m3, m4)
        return t
    return 1e30


# ---------------------------------------------------------------------------
# host side
# ---------------------------------------------------------------------------
class Scene:
    def __init__(self, blocks, face_tex, solid, tex_alpha, light_emit,
                 sun_dir=(0.35, 0.85, 0.4), sun_color=(1.0, 0.96, 0.88),
                 amb_color=(0.42, 0.47, 0.58), sky_top=(0.28, 0.5, 0.92),
                 sky_horizon=(0.72, 0.85, 0.99), fog_color=(0.72, 0.85, 0.99),
                 fog_density=0.004, cloud_alt=120.0, cloud_cover=0.45,
                 exposure=1.0, saturation=1.05, bloom=0.0, vignette=0.0,
                 mips=None, cloud_scale=0.02, seed=7):
        self.mips = mips
        self.blocks = blocks.astype(np.uint8)
        self.face_tex = face_tex.astype(np.int32)
        self.solid = solid.astype(np.int32)
        self.tex_alpha = tex_alpha.astype(np.float32)
        self.light_emit = light_emit.astype(np.float32)
        s = np.array(sun_dir, np.float64); s /= np.linalg.norm(s)
        self.sun_dir = s
        self.sun_color = np.array(sun_color, np.float32)
        self.amb_color = np.array(amb_color, np.float32)
        self.sky_top = np.array(sky_top, np.float32)
        self.sky_horizon = np.array(sky_horizon, np.float32)
        self.fog_color = np.array(fog_color, np.float32)
        self.fog_density = fog_density
        self.cloud_alt = cloud_alt
        self.cloud_cover = cloud_cover
        self.exposure = exposure
        self.saturation = saturation
        self.bloom = bloom
        self.vignette = vignette
        self.cloud_scale = cloud_scale
        self.colmax = self._column_height()
        self.cloud = self._cloud_field(seed)
        self.shadowmap = self._build_shadowmap()
        self.blocklight = self._build_blocklight()

    def _column_height(self):
        occ = (self.solid[self.blocks] == 1)
        nx, ny, nz = self.blocks.shape
        has = occ.any(axis=1)
        arg = np.argmax(occ[:, ::-1, :], axis=1)
        return np.where(has, ny - arg, 0).astype(np.int16)

    def _cloud_field(self, seed):
        rng = np.random.default_rng(seed)
        size = 96
        base = rng.random((size, size)).astype(np.float32)
        # smooth it a few times to get puffy blobs
        f = base.copy()
        for _ in range(3):
            f = (np.roll(f, 1, 0) + np.roll(f, -1, 0) + np.roll(f, 1, 1) +
                 np.roll(f, -1, 1) + f * 2.0) / 6.0
        f = (f - f.min()) / (f.max() - f.min() + 1e-6)
        return f.astype(np.float32)

    def _build_blocklight(self):
        """Fake torch light propagation: 1 - dist/9 from emissive blocks."""
        from scipy.ndimage import distance_transform_edt
        emit = self.light_emit[self.blocks] > 0
        if not emit.any():
            return np.zeros((1, 1, 1), np.float32)
        dist = distance_transform_edt(~emit, sampling=(1.0, 1.0, 1.0))
        return np.clip(1.0 - dist / 9.0, 0.0, 1.0).astype(np.float32)

    def _build_shadowmap(self):
        nx, ny, nz = self.blocks.shape
        occ = (self.solid[self.blocks] == 1)
        if not occ.any():
            return np.ones((nx, nz), np.float32)
        hmap = self.colmax.astype(np.int32)
        d = self.sun_dir
        X, Z = np.meshgrid(np.arange(nx), np.arange(nz), indexing='ij')
        blocked = np.zeros((nx, nz), np.float32)
        for off in [(-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]:
            hit = np.zeros((nx, nz), bool)
            active = (hmap > 0) & ~hit
            for k in range(2, 140, 2):
                xi = X + int(round(d[0] * k)) + off[0]
                zi = Z + int(round(d[2] * k)) + off[1]
                yi = hmap + int(round(d[1] * k))
                inb = (xi >= 0) & (xi < nx) & (zi >= 0) & (zi < nz) & (yi < ny) & active
                if not inb.any():
                    break
                xc = np.clip(xi, 0, nx - 1); zc = np.clip(zi, 0, nz - 1)
                above = hmap[xc, zc] > yi
                hit |= inb & above
                active = inb & ~hit
            blocked += hit.astype(np.float32) / 9.0
        sm = 1.0 - blocked
        k = np.array([1, 2, 3, 4, 3, 2, 1], np.float32); k /= k.sum()
        for _ in range(2):
            sm = np.apply_along_axis(lambda r: np.convolve(r, k, mode='same'), 1, sm)
            sm = np.apply_along_axis(lambda r: np.convolve(r, k, mode='same'), 0, sm)
        return np.clip(sm, 0, 1).astype(np.float32)


class Entity:
    def __init__(self, boxes):
        self.boxes = boxes

    def packed(self):
        n = len(self.boxes)
        c = np.zeros((n, 3), np.float64)
        h = np.zeros((n, 3), np.float64)
        t = np.zeros((n, 6), np.int32)
        for i, b in enumerate(self.boxes):
            c[i] = b['c']; h[i] = b['h']; t[i] = b['tex']
        return c, h, t

    def screen_bbox(self, cam, W, H):
        pts = []
        for b in self.boxes:
            c = np.array(b['c'], np.float64); h = np.array(b['h'], np.float64)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        pts.append(c + h * np.array([sx, sy, sz]))
        pts = np.array(pts)
        rel = pts - cam.pos
        f = cam.fwd; r = cam.right; u = cam.up
        z = np.maximum(rel @ f, 0.05)
        tanv = cam.tan_half_fov
        x = (rel @ r) / (z * tanv * cam.aspect)
        y = (rel @ u) / (z * tanv)
        px = (x + 1.0) * 0.5 * W
        py = (1.0 - y) * 0.5 * H
        return np.array([px.min() - 3, px.max() + 3, py.min() - 3, py.max() + 3])


class Camera:
    def __init__(self, pos, target, fov_deg=70.0, roll=0.0, aspect=16.0 / 9.0):
        self.pos = np.array(pos, np.float64)
        t = np.array(target, np.float64)
        self.fwd = t - self.pos
        self.fwd /= np.linalg.norm(self.fwd)
        up0 = np.array([0.0, 1.0, 0.0])
        r = np.cross(self.fwd, up0)
        if np.linalg.norm(r) < 1e-6:
            r = np.array([1.0, 0.0, 0.0])
        r /= np.linalg.norm(r)
        u = np.cross(r, self.fwd)
        if roll:
            ca, sa = math.cos(roll), math.sin(roll)
            r, u = ca * r + sa * u, -sa * r + ca * u
        self.right = r
        self.up = u
        self.fov = fov_deg
        self.tan_half_fov = math.tan(math.radians(fov_deg) * 0.5)
        self.aspect = aspect


def render(scene, cam, W=1920, H=1080, entities=()):
    if entities:
        cs, hs, ts = [], [], []
        bbs = []
        offs = [0]
        for e in entities:
            c, h, tt = e.packed()
            cs.append(c); hs.append(h); ts.append(tt)
            bbs.append(e.screen_bbox(cam, W, H))
            offs.append(offs[-1] + len(c))
        box_c = np.concatenate(cs); box_h = np.concatenate(hs); box_t = np.concatenate(ts)
        ent_bbox = np.array(bbs, np.float64)
        ent_off = np.array(offs, np.int32)
    else:
        box_c = np.zeros((0, 3)); box_h = np.zeros((0, 3)); box_t = np.zeros((0, 6), np.int32)
        ent_bbox = np.zeros((0, 4)); ent_off = np.zeros((1,), np.int32)

    img = render_kernel(
        scene.blocks, scene.colmax, scene.solid, scene.face_tex, scene.light_emit,
        scene.tex_alpha, scene.shadowmap, scene.blocklight,
        cam.pos, cam.fwd, cam.right, cam.up, cam.tan_half_fov, W, H, cam.aspect,
        scene.sky_top, scene.sky_horizon, scene.sun_dir, scene.sun_color, scene.amb_color,
        scene.fog_color, np.float32(scene.fog_density), np.float32(scene.cloud_alt), scene.cloud,
        np.float32(scene.cloud_scale), np.float32(scene.cloud_cover),
        box_c, box_h, box_t, ent_bbox, ent_off,
        np.float32(scene.exposure), np.float32(scene.saturation),
        scene.mips[0], scene.mips[1], scene.mips[2], scene.mips[3], scene.mips[4],
        np.float32(scene.bloom))
    img = postprocess(img, scene.bloom, scene.vignette)
    return img


def postprocess(img, bloom=0.0, vignette=0.0):
    out = img
    if bloom > 0:
        from scipy.ndimage import gaussian_filter
        lum = out.max(axis=2)
        bright = np.clip(lum - 0.68, 0, None)
        b = bright[:, :, None] * out
        b = gaussian_filter(b, sigma=(7, 7, 0), mode='nearest')
        b2 = gaussian_filter(b, sigma=(22, 22, 0), mode='nearest')
        out = out + bloom * (0.65 * b + 0.45 * b2)
    if vignette > 0:
        h, w = out.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / 1.41
        v = 1.0 - vignette * (r ** 2.2)
        out = out * v[:, :, None]
    return np.clip(out, 0, 1)


def to_uint8(img):
    img = np.nan_to_num(img, nan=0.0, posinf=1.0, neginf=0.0)
    return (np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8)
