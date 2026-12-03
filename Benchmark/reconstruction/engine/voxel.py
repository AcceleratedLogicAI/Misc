"""Core voxel world raycasting engine (numba JIT).

The reference video is a Minecraft-style rendered animation.  This module
implements an independent software renderer for it: an axis-aligned voxel
world stored as a 3D material grid, traversed with an Amanatides & Woo DDA
per pixel, with per-texel procedural textures, per-face shading, distance
fog and a procedural sky with clouds.

No data from the original video is used at render time; the world grids are
procedurally authored in ``scenes.py``.
"""
import numpy as np
from numba import njit, prange, set_num_threads

# ---------------------------------------------------------------- materials
# material id -> (r, g, b) base colour, pattern id, transparency
# patterns: 0 flat, 1 noisy (grass/stone/dirt), 2 planks (horizontal),
#           3 log (vertical), 4 leaves (noisy, darker), 5 checker (cloth),
#           6 bricks, 7 smooth
MATERIALS = {
    0: (0.0, 0.0, 0.0, 0, 0),          # air
    1: (0.44, 0.62, 0.30, 1, 0),       # grass top
    2: (0.52, 0.36, 0.24, 1, 0),       # dirt / reddish path
    3: (0.47, 0.47, 0.47, 1, 0),       # stone
    4: (0.36, 0.36, 0.38, 1, 0),       # cobble
    5: (0.32, 0.22, 0.12, 3, 0),       # oak log
    6: (0.24, 0.42, 0.16, 4, 0),       # oak leaves
    7: (0.62, 0.50, 0.32, 2, 0),       # oak planks
    8: (0.28, 0.20, 0.12, 2, 0),       # dark planks (spruce)
    9: (0.80, 0.74, 0.58, 1, 0),       # sand
    10: (0.90, 0.92, 0.95, 0, 0),      # white / quartz
    11: (0.55, 0.13, 0.13, 1, 0),      # red wool / brick-ish
    12: (0.13, 0.13, 0.16, 1, 0),      # black wool
    13: (0.92, 0.92, 0.92, 0, 0),      # white wool
    14: (0.48, 0.10, 0.48, 1, 0),      # purple wool
    15: (0.16, 0.16, 0.55, 1, 0),      # blue wool
    16: (0.75, 0.75, 0.78, 6, 0),      # brick / stone brick
    17: (0.98, 0.84, 0.30, 0, 0),      # gold
    18: (0.20, 0.55, 0.85, 0, 0),      # water-ish blue
    19: (0.10, 0.10, 0.10, 0, 0),      # void black
    20: (0.55, 0.55, 0.55, 0, 0),      # grey metal
    21: (0.30, 0.60, 0.30, 1, 0),      # dark grass / bush
    22: (0.66, 0.44, 0.26, 2, 0),      # light plank
    23: (0.85, 0.85, 0.85, 0, 0),      # snow white
    24: (0.10, 0.30, 0.60, 1, 0),      # deep blue
    25: (0.80, 0.30, 0.30, 0, 0),      # red
    26: (0.30, 0.30, 0.32, 0, 0),      # slate
    27: (0.90, 0.70, 0.20, 0, 0),      # lantern / glow
    28: (0.15, 0.45, 0.20, 4, 0),      # dark leaves (jungle)
    29: (0.60, 0.60, 0.62, 0, 0),      # light stone
    30: (0.35, 0.25, 0.15, 0, 0),      # dark wood
    31: (0.67, 0.36, 0.24, 1, 0),      # orange path
    32: (0.76, 0.68, 0.40, 1, 0),      # sand yellow
    33: (0.72, 0.52, 0.30, 6, 0),      # tan brick
    34: (0.55, 0.55, 0.57, 0, 0),      # light stone brick
    35: (0.25, 0.17, 0.10, 2, 0),      # dark roof
    36: (0.72, 0.60, 0.40, 2, 0),      # tan wall
    37: (0.20, 0.45, 0.16, 4, 0),      # bright leaf
    38: (0.85, 0.15, 0.15, 0, 0),      # red hat
    39: (0.25, 0.35, 0.85, 0, 0),      # blue shirt
}

# face shading multipliers (Minecraft-like): top, +x, -x, +z, -z, bottom
FACE_SHADE = np.array([1.00, 0.86, 0.86, 0.72, 0.72, 0.55], np.float32)


MAT_R = np.array([m[0] for m in MATERIALS.values()], np.float32)
MAT_G = np.array([m[1] for m in MATERIALS.values()], np.float32)
MAT_B = np.array([m[2] for m in MATERIALS.values()], np.float32)
MAT_P = np.array([m[3] for m in MATERIALS.values()], np.int32)


@njit(inline='always', fastmath=True)
def hash3(x, y, z):
    h = x * 374761393 + y * 668265263 + z * 2147483647
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0x7FFFFFFF) / 0x7FFFFFFF


@njit(fastmath=True)
def tex_color(mat_id, bx, by, bz, fx, fy, fz, nx, ny, nz,
              MAT_R, MAT_G, MAT_B, MAT_P, amp):
    """Procedural per-texel colour for a voxel face hit."""
    r = MAT_R[mat_id]
    g = MAT_G[mat_id]
    b = MAT_B[mat_id]
    pat = MAT_P[mat_id]
    # texel coordinate in 0..16
    if nx != 0.0:
        u, v = fy, fz
    elif ny != 0.0:
        u, v = fx, fz
    else:
        u, v = fx, fy
    tx = int(u * 16.0)
    ty = int(v * 16.0)
    tx = min(max(tx, 0), 15)
    ty = min(max(ty, 0), 15)
    n_fine = hash3(bx * 16 + tx, by * 16 + ty, bz * 16 + (mat_id % 7))
    n_macro = hash3(bx * 4 + tx // 4, by * 4 + ty // 4, bz * 4 + 3)
    n = 0.45 * n_fine + 0.55 * n_macro
    if pat == 1:      # noisy
        j = 0.78 + 0.44 * n
    elif pat == 2:    # planks: horizontal boards
        board = ty // 4
        edge = (ty % 4 == 0)
        j = 0.86 + 0.24 * hash3(bx * 16 + tx, by * 4 + board, bz * 16 + 5)
        if edge:
            j *= 0.72
    elif pat == 3:    # log: vertical stripes
        j = 0.80 + 0.30 * hash3(bx * 16 + tx, by * 16 + ty, bz * 8)
        if tx % 5 == 0:
            j *= 0.80
    elif pat == 4:    # leaves: clumpy noise
        j = 0.80 + 0.45 * n
        if n < 0.10:
            j *= 0.62
    elif pat == 5:    # checker cloth
        c = ((tx // 4) + (ty // 4)) % 2
        j = 0.90 + 0.16 * n + (0.10 if c else -0.05)
    elif pat == 6:    # bricks
        row = ty // 4
        off = 8 if (row % 2) else 0
        mortar = (ty % 4 == 0) or ((tx + off) % 8 == 0)
        j = 0.85 + 0.25 * hash3(bx * 16 + tx, by * 16 + ty, bz * 16)
        if mortar:
            j *= 0.68
    else:             # smooth / flat
        j = 0.94 + 0.10 * n
    j = 1.0 + (j - 1.0) * amp
    return r * j, g * j, b * j


@njit(parallel=True, fastmath=True, cache=True)
def render_view(grid, W, H, D, cam_pos, cam_fwd, cam_right, cam_up,
                tan_fov, aspect, out, max_dist, fog_start, fog_end,
                sky_top, sky_horizon, sun_dir, clouds, cloud_scale,
                ambient, light_dir, MAT_R, MAT_G, MAT_B, MAT_P):
    """Raycast `grid` and write RGB floats (0..1) into `out` (H,W,3)."""
    set_num_threads(2)
    Hh, Ww = out.shape[0], out.shape[1]
    for py in prange(Hh):
        for px in range(Ww):
            # camera ray
            sx = (2.0 * px / Ww - 1.0) * tan_fov * aspect
            sy = (1.0 - 2.0 * py / Hh) * tan_fov
            dx = cam_fwd[0] + cam_right[0] * sx + cam_up[0] * sy
            dy = cam_fwd[1] + cam_right[1] * sx + cam_up[1] * sy
            dz = cam_fwd[2] + cam_right[2] * sx + cam_up[2] * sy
            inv = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
            dx *= inv
            dy *= inv
            dz *= inv
            ox, oy, oz = cam_pos[0], cam_pos[1], cam_pos[2]
            # DDA init
            map_x = int(ox)
            map_y = int(oy)
            map_z = int(oz)
            delta_x = 1.0 / abs(dx) if dx != 0.0 else 1e30
            delta_y = 1.0 / abs(dy) if dy != 0.0 else 1e30
            delta_z = 1.0 / abs(dz) if dz != 0.0 else 1e30
            step_x = 1 if dx > 0 else (-1 if dx < 0 else 0)
            step_y = 1 if dy > 0 else (-1 if dy < 0 else 0)
            step_z = 1 if dz > 0 else (-1 if dz < 0 else 0)
            if step_x != 0:
                side_x = (map_x + (1 if step_x > 0 else 0) - ox) / abs(dx)
            else:
                side_x = 1e30
            if step_y != 0:
                side_y = (map_y + (1 if step_y > 0 else 0) - oy) / abs(dy)
            else:
                side_y = 1e30
            if step_z != 0:
                side_z = (map_z + (1 if step_z > 0 else 0) - oz) / abs(dz)
            else:
                side_z = 1e30
            hit = 0
            mat = 0
            nx = 0.0
            ny = 0.0
            nz = 0.0
            t = 0.0
            dist = max_dist
            for _ in range(400):
                if side_x < side_y:
                    if side_x < side_z:
                        map_x += step_x
                        t = side_x
                        side_x += delta_x
                        nx = -float(step_x)
                        ny = 0.0
                        nz = 0.0
                    else:
                        map_z += step_z
                        t = side_z
                        side_z += delta_z
                        nx = 0.0
                        ny = 0.0
                        nz = -float(step_z)
                else:
                    if side_y < side_z:
                        map_y += step_y
                        t = side_y
                        side_y += delta_y
                        nx = 0.0
                        ny = -float(step_y)
                        nz = 0.0
                    else:
                        map_z += step_z
                        t = side_z
                        side_z += delta_z
                        nx = 0.0
                        ny = 0.0
                        nz = -float(step_z)
                if t > max_dist:
                    break
                if 0 <= map_x < W and 0 <= map_y < H and 0 <= map_z < D:
                    m = grid[map_x, map_y, map_z]
                    if m != 0:
                        hit = 1
                        mat = m
                        dist = t
                        break
            if hit == 1:
                fx = ox + dx * dist - map_x
                fy = oy + dy * dist - map_y
                fz = oz + dz * dist - map_z
                # clamp to face
                if nx > 0.0:
                    fx = 0.999
                if nx < 0.0:
                    fx = 0.001
                if ny > 0.0:
                    fy = 0.999
                if ny < 0.0:
                    fy = 0.001
                if nz > 0.0:
                    fz = 0.999
                if nz < 0.0:
                    fz = 0.001
                align = abs(nx * dx + ny * dy + nz * dz)
                amp = (align - 0.12) / 0.45
                if amp < 0.0:
                    amp = 0.0
                if amp > 1.0:
                    amp = 1.0
                cr, cg, cb = tex_color(mat, map_x, map_y, map_z, fx, fy, fz,
                                       nx, ny, nz, MAT_R, MAT_G, MAT_B, MAT_P,
                                       amp)
                # face shading
                if ny > 0.5:
                    sh = 1.00
                elif ny < -0.5:
                    sh = 0.55
                elif nx != 0.0:
                    sh = 0.80
                else:
                    sh = 0.68
                # simple sun contribution
                sd = abs(nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2])
                sh = sh * (0.72 + 0.45 * sd) * ambient + 0.06
                cr *= sh
                cg *= sh
                cb *= sh
                # fog
                f = (dist - fog_start) / (fog_end - fog_start)
                if f < 0.0:
                    f = 0.0
                if f > 1.0:
                    f = 1.0
                f = f * f * (3.0 - 2.0 * f)
                cr = cr * (1.0 - f) + sky_horizon[0] * f
                cg = cg * (1.0 - f) + sky_horizon[1] * f
                cb = cb * (1.0 - f) + sky_horizon[2] * f
                out[py, px, 0] = cr
                out[py, px, 1] = cg
                out[py, px, 2] = cb
            else:
                # sky
                invy = 1.0 / abs(dy) if dy != 0.0 else 1e30
                if dy > 0.001:
                    h = dy
                    tt = (64.0 - oy) * invy  # cloud plane height
                    cx = ox + dx * tt
                    cz = oz + dz * tt
                    cu = int(cx * cloud_scale)
                    cv = int(cz * cloud_scale)
                    c = hash3(cu, 7, cv)
                    c2 = hash3(cu // 2 + 17, 7, cv // 2 + 3)
                    c3 = hash3(cu // 4, 7, cv // 4)
                    cloud_a = 0.0
                    if c > 0.63 and (c2 > 0.52 or c3 > 0.66):
                        cloud_a = 0.9
                    gcol = 0.55 + 0.45 * min(h * 2.2, 1.0)
                    sr = sky_horizon[0] + (sky_top[0] - sky_horizon[0]) * (1.0 - gcol)
                    sg = sky_horizon[1] + (sky_top[1] - sky_horizon[1]) * (1.0 - gcol)
                    sb = sky_horizon[2] + (sky_top[2] - sky_horizon[2]) * (1.0 - gcol)
                    if clouds > 0.0:
                        sr = sr * (1 - cloud_a * clouds) + 0.95 * cloud_a * clouds
                        sg = sg * (1 - cloud_a * clouds) + 0.96 * cloud_a * clouds
                        sb = sb * (1 - cloud_a * clouds) + 0.98 * cloud_a * clouds
                    out[py, px, 0] = sr
                    out[py, px, 1] = sg
                    out[py, px, 2] = sb
                else:
                    out[py, px, 0] = sky_horizon[0]
                    out[py, px, 1] = sky_horizon[1]
                    out[py, px, 2] = sky_horizon[2]
    return out