"""A small from-scratch voxel raytracer used to rebuild Minecraft-like imagery.

The world is a dense uint8 voxel grid.  Rays are traced with a vectorised DDA
(Digital Differential Analyser) implemented in numba, textured with a
procedurally generated 16x16 texture atlas, shaded with per-face lighting plus
corner ambient occlusion, and mixed towards a sky gradient that also carries a
procedural blocky cloud layer.

Blocky characters / props are drawn as analytic axis aligned boxes on top of the
voxel render, z-tested against the voxel depth buffer.
"""
import numpy as np
from numba import njit, prange

import textures as texmod

S = 16


# ----------------------------------------------------------------------------
# block palette
# ----------------------------------------------------------------------------
class Palette:
    def __init__(self):
        self.atlas, self.index = texmod.build_atlas()
        self.top = np.zeros(1, np.int32)
        self.side = np.zeros(1, np.int32)
        self.bot = np.zeros(1, np.int32)
        self.tint = np.ones((1, 3), np.float32)
        self.emis = np.zeros(1, np.float32)
        self.count = 1

    def add(self, top, side=None, bot=None, tint=(1, 1, 1), emissive=0.0):
        side = side or top
        bot = bot or side
        self.top = np.append(self.top, self.index[top]).astype(np.int32)
        self.side = np.append(self.side, self.index[side]).astype(np.int32)
        self.bot = np.append(self.bot, self.index[bot]).astype(np.int32)
        self.tint = np.vstack([self.tint, np.array([tint], np.float32)])
        self.emis = np.append(self.emis, emissive).astype(np.float32)
        self.count += 1
        return self.count - 1


def make_palette():
    p = Palette()
    p.add("grass_top", "grass_side", "dirt")                    # 1
    p.add("dirt")                                              # 2
    p.add("stone")                                             # 3
    p.add("cobble")                                            # 4
    p.add("stone_brick")                                       # 5
    p.add("bricks")                                            # 6
    p.add("planks")                                            # 7
    p.add("log_side", "log_side", "log_top")                   # 8
    p.add("leaves")                                            # 9
    p.add("water")                                             # 10
    p.add("sand")                                              # 11
    p.add("path")                                              # 12
    p.add("roof")                                              # 13
    p.add("plaster")                                           # 14
    p.add("glass")                                             # 15
    p.add("gold")                                              # 16
    p.add("glow", emissive=1.0)                                # 17
    p.add("teal")                                              # 18
    p.add("terracotta")                                        # 19
    p.add("wheat")                                             # 20
    p.add("dark_wood")                                         # 21
    p.add("leaves_dark")                                       # 22
    p.add("roof_blue")                                         # 23
    p.add("roof_red")                                          # 24
    p.add("quartz")                                            # 25
    p.add("snow")                                              # 26
    p.add("netherrack")                                        # 27
    p.add("obsidian")                                          # 28
    p.add("coarse_dirt")                                       # 29
    p.add("leaves", tint=(0.72, 1.05, 0.62))                    # 30 bright leaves
    return p


# ----------------------------------------------------------------------------
# world
# ----------------------------------------------------------------------------
class World:
    def __init__(self, sx, sy, sz, palette):
        self.blocks = np.zeros((sx, sy, sz), np.uint8)
        self.pal = palette
        self.sx, self.sy, self.sz = sx, sy, sz

    def set(self, x, y, z, b):
        if 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz:
            self.blocks[x, y, z] = b

    def box(self, x0, y0, z0, x1, y1, z1, b):
        self.blocks[max(x0, 0):min(x1, self.sx),
                    max(y0, 0):min(y1, self.sy),
                    max(z0, 0):min(z1, self.sz)] = b

    def hollow_box(self, x0, y0, z0, x1, y1, z1, b):
        for x in range(x0, x1):
            for y in range(y0, y1):
                for z in range(z0, z1):
                    if x in (x0, x1 - 1) or y in (y0, y1 - 1) or z in (z0, z1 - 1):
                        self.set(x, y, z, b)


# ----------------------------------------------------------------------------
# camera
# ----------------------------------------------------------------------------
class Camera:
    def __init__(self, pos, yaw, pitch, fov=70.0, roll=0.0):
        self.pos = np.array(pos, np.float32)
        self.yaw = yaw
        self.pitch = pitch
        self.fov = fov
        self.roll = roll

    def basis(self):
        cy, sy = np.cos(np.radians(self.yaw)), np.sin(np.radians(self.yaw))
        cp, sp = np.cos(np.radians(self.pitch)), np.sin(np.radians(self.pitch))
        f = np.array([sy * cp, sp, -cy * cp], np.float32)
        r = np.array([cy, 0.0, sy], np.float32)
        u = np.cross(r, f).astype(np.float32)
        if self.roll:
            cr, sr = np.cos(np.radians(self.roll)), np.sin(np.radians(self.roll))
            r, u = (r * cr + u * sr).astype(np.float32), (u * cr - r * sr).astype(np.float32)
        return f, r, u


# ----------------------------------------------------------------------------
# numba kernels
# ----------------------------------------------------------------------------
@njit(cache=True, inline='always')
def _sky(dx, dy, dz, sky_top, sky_hor, sky_ground, cloud, cloud_scale, cloud_y, oy):
    if dy > 0.0:
        t = dy ** 0.45
        r = sky_hor[0] + (sky_top[0] - sky_hor[0]) * t
        g = sky_hor[1] + (sky_top[1] - sky_hor[1]) * t
        b = sky_hor[2] + (sky_top[2] - sky_hor[2]) * t
        if dy > 0.02 and cloud.shape[0] > 0:
            tt = (cloud_y - oy) / dy
            if tt > 0:
                px = dx * tt
                pz = dz * tt
                ix = int(np.floor(px / cloud_scale)) % cloud.shape[0]
                iz = int(np.floor(pz / cloud_scale)) % cloud.shape[1]
                c = cloud[ix, iz]
                if c > 0.02:
                    a = min(c * 1.6, 1.0)
                    r = r + (0.97 - r) * a
                    g = g + (0.985 - g) * a
                    b = b + (1.0 - b) * a
    else:
        t = min(-dy * 3.0, 1.0)
        r = sky_hor[0] * (1 - t) + sky_ground[0] * t
        g = sky_hor[1] * (1 - t) + sky_ground[1] * t
        b = sky_hor[2] * (1 - t) + sky_ground[2] * t
    return r, g, b


@njit(parallel=True, fastmath=True, cache=True)
def raycast(blocks, btop, bside, bbot, btint, bemi, atlas,
            W, H, ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz,
            tanf, sky_top, sky_hor, sky_ground, cloud, cloud_scale, cloud_y,
            fog_start, fog_end, fog_col, sunx, suny, sunz, sky_tint,
            out, depth):
    nx, ny, nz = blocks.shape
    aspect = W / H
    for j in prange(H):
        py = 1.0 - (j + 0.5) / H * 2.0
        for i in range(W):
            px = (i + 0.5) / W * 2.0 - 1.0
            dx = fx + rx * px * tanf * aspect + ux * py * tanf
            dy = fy + ry * px * tanf * aspect + uy * py * tanf
            dz = fz + rz * px * tanf * aspect + uz * py * tanf
            ln = np.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= ln
            dy /= ln
            dz /= ln

            bx = int(np.floor(ox))
            by = int(np.floor(oy))
            bz = int(np.floor(oz))
            stepx = 1 if dx > 0 else -1
            stepy = 1 if dy > 0 else -1
            stepz = 1 if dz > 0 else -1
            idx = 1e30 if dx == 0 else abs(1.0 / dx)
            idy = 1e30 if dy == 0 else abs(1.0 / dy)
            idz = 1e30 if dz == 0 else abs(1.0 / dz)
            tmx = (bx + (1 if dx > 0 else 0) - ox) * (1.0 / dx) if dx != 0 else 1e30
            tmy = (by + (1 if dy > 0 else 0) - oy) * (1.0 / dy) if dy != 0 else 1e30
            tmz = (bz + (1 if dz > 0 else 0) - oz) * (1.0 / dz) if dz != 0 else 1e30
            t = 0.0
            face = -1
            b = 0
            while t < fog_end:
                if tmx < tmy and tmx < tmz:
                    bx += stepx
                    t = tmx
                    tmx += idx
                    face = 0
                elif tmy < tmz:
                    by += stepy
                    t = tmy
                    tmy += idy
                    face = 1
                else:
                    bz += stepz
                    t = tmz
                    tmz += idz
                    face = 2
                if bx < 0 or by < 0 or bz < 0 or bx >= nx or by >= ny or bz >= nz:
                    if t > fog_end:
                        break
                    continue
                b = blocks[bx, by, bz]
                if b != 0:
                    break
                b = 0

            if b == 0:
                r, g, bl = _sky(dx, dy, dz, sky_top, sky_hor, sky_ground, cloud,
                                cloud_scale, cloud_y, oy)
                out[j, i, 0] = r
                out[j, i, 1] = g
                out[j, i, 2] = bl
                depth[j, i] = 1e30
                continue

            hx = ox + dx * t
            hy = oy + dy * t
            hz = oz + dz * t
            sgn = 1.0
            if face == 0:
                uu = hz - np.floor(hz)
                vv = 1.0 - (hy - np.floor(hy))
                sgn = 1.0 if dx < 0 else -1.0
                tid = bside[b]
                shade = 0.74 if dx < 0 else 0.62
            elif face == 1:
                uu = hx - np.floor(hx)
                vv = hz - np.floor(hz) if dy < 0 else 1.0 - (hz - np.floor(hz))
                sgn = 1.0 if dy < 0 else -1.0
                tid = btop[b] if dy < 0 else bbot[b]
                shade = 1.0 if dy < 0 else 0.52
            else:
                uu = (hx - np.floor(hx)) if dz > 0 else 1.0 - (hx - np.floor(hx))
                vv = 1.0 - (hy - np.floor(hy))
                sgn = 1.0 if dz > 0 else -1.0
                tid = bside[b]
                shade = 0.86 if dz < 0 else 0.70

            # ambient occlusion from the 3 blocks around the hit corner
            occ = 0
            if face == 0:
                s1 = 1 if (hy - np.floor(hy)) > 0.5 else -1
                s2 = 1 if (hz - np.floor(hz)) > 0.5 else -1
                c0 = bx + (1 if dx > 0 else -1)
                if 0 <= c0 < nx:
                    if 0 <= by + s1 < ny and blocks[c0, by + s1, bz] != 0:
                        occ += 1
                    if 0 <= bz + s2 < nz and blocks[c0, by, bz + s2] != 0:
                        occ += 1
                    if (0 <= by + s1 < ny and 0 <= bz + s2 < nz
                            and blocks[c0, by + s1, bz + s2] != 0):
                        occ += 1
            elif face == 1:
                s1 = 1 if (hx - np.floor(hx)) > 0.5 else -1
                s2 = 1 if (hz - np.floor(hz)) > 0.5 else -1
                c0 = by + (1 if dy > 0 else -1)
                if 0 <= c0 < ny:
                    if 0 <= bx + s1 < nx and blocks[bx + s1, c0, bz] != 0:
                        occ += 1
                    if 0 <= bz + s2 < nz and blocks[bx, c0, bz + s2] != 0:
                        occ += 1
                    if (0 <= bx + s1 < nx and 0 <= bz + s2 < nz
                            and blocks[bx + s1, c0, bz + s2] != 0):
                        occ += 1
            else:
                s1 = 1 if (hx - np.floor(hx)) > 0.5 else -1
                s2 = 1 if (hy - np.floor(hy)) > 0.5 else -1
                c0 = bz + (1 if dz > 0 else -1)
                if 0 <= c0 < nz:
                    if 0 <= bx + s1 < nx and blocks[bx + s1, by, c0] != 0:
                        occ += 1
                    if 0 <= by + s2 < ny and blocks[bx, by + s2, c0] != 0:
                        occ += 1
                    if (0 <= bx + s1 < nx and 0 <= by + s2 < ny
                            and blocks[bx + s1, by + s2, c0] != 0):
                        occ += 1
            ao = 1.0 - 0.16 * occ

            tx = int(uu * 16.0)
            ty = int(vv * 16.0)
            if tx > 15:
                tx = 15
            if ty > 15:
                ty = 15
            if tx < 0:
                tx = 0
            if ty < 0:
                ty = 0

            h = (bx * 73856093) ^ (by * 19349663) ^ (bz * 83492791)
            hv = 1.0 + ((h & 255) / 255.0 - 0.5) * 0.10
            r = atlas[tid, ty, tx, 0] * btint[b, 0] * hv
            g = atlas[tid, ty, tx, 1] * btint[b, 1] * hv
            bl = atlas[tid, ty, tx, 2] * btint[b, 2] * hv

            # cheap directional sun response
            if face == 1 and dy < 0:
                sun = 1.0 + 0.06 * suny
            elif face == 0:
                sun = 1.0 + 0.10 * abs(sunx) * (1 if dx > 0 else -1) * (1 if sunx > 0 else -1)
            else:
                sun = 1.0 + 0.08 * abs(sunz)
            k = shade * ao * sun
            r *= k
            g *= k
            bl *= k
            r *= sky_tint[0]
            g *= sky_tint[1]
            bl *= sky_tint[2]

            em = bemi[b]
            if em > 0:
                r = atlas[tid, ty, tx, 0]
                g = atlas[tid, ty, tx, 1]
                bl = atlas[tid, ty, tx, 2]

            if t > fog_start:
                fg = min((t - fog_start) / (fog_end - fog_start), 1.0)
                fg = fg * fg * (3 - 2 * fg)
                r = r * (1 - fg) + fog_col[0] * fg
                g = g * (1 - fg) + fog_col[1] * fg
                bl = bl * (1 - fg) + fog_col[2] * fg

            out[j, i, 0] = r
            out[j, i, 1] = g
            out[j, i, 2] = bl
            depth[j, i] = t


def cloud_map(seed=7, n=64):
    """Coarse blocky cloud coverage map (1 cell ~ 10-20 blocks)."""
    r = np.random.default_rng(seed)
    a = r.random((n, n)).astype(np.float32)
    for _ in range(2):
        a = (a * 4 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1)
             + np.roll(a, -1, 1)) / 8.0
    a = (a - a.min()) / (a.max() - a.min() + 1e-6)
    a = np.clip((a - 0.66) / 0.13, 0.0, 1.0)
    # quantise to 4x4 blocks for the chunky Minecraft look
    a = np.repeat(np.repeat(a[::4, ::4], 4, 0), 4, 1)
    return a.astype(np.float32)


def make_sky_clouds():
    return cloud_map()


# ----------------------------------------------------------------------------
# box objects (characters, props)
# ----------------------------------------------------------------------------
class Box:
    __slots__ = ("lo", "hi", "tex", "tint", "emis")

    def __init__(self, lo, hi, tex, tint=(1, 1, 1), emis=0.0):
        """tex: 6 textures in order [+x,-x,+y,-y,+z,-z] (16x16x3 arrays)."""
        self.lo = np.array(lo, np.float32)
        self.hi = np.array(hi, np.float32)
        self.tex = tex
        self.tint = np.array(tint, np.float32)
        self.emis = emis


def _sample(tex, u, v):
    tx = np.clip((u * 16).astype(np.int32), 0, 15)
    ty = np.clip((v * 16).astype(np.int32), 0, 15)
    return tex[ty, tx]


FACE_SHADE = np.array([0.74, 0.62, 1.0, 0.52, 0.86, 0.70], np.float32)


def draw_boxes(out, depth, boxes, cam, W, H, fog_start, fog_end, fog_col, sky_tint):
    f, r, u = cam.basis()
    tanf = np.tan(np.radians(cam.fov) * 0.5)
    aspect = W / H
    o = cam.pos
    # order far -> near is not needed because we z-test
    for box in boxes:
        corners = np.array([[box.lo[0] if i & 1 == 0 else box.hi[0],
                             box.lo[1] if i & 2 == 0 else box.hi[1],
                             box.lo[2] if i & 4 == 0 else box.hi[2]] for i in range(8)], np.float32)
        rel = corners - o
        cx = rel @ r
        cy = rel @ u
        cz = rel @ f
        if cz.max() <= 0.02:
            continue
        sx = (cx / np.maximum(cz, 1e-4)) / (tanf * aspect)
        sy = (cy / np.maximum(cz, 1e-4)) / tanf
        px = (sx * 0.5 + 0.5) * W
        py = (0.5 - sy * 0.5) * H
        x0 = int(np.clip(np.floor(px.min()), 0, W - 1))
        x1 = int(np.clip(np.ceil(px.max()), 0, W - 1))
        y0 = int(np.clip(np.floor(py.min()), 0, H - 1))
        y1 = int(np.clip(np.ceil(py.max()), 0, H - 1))
        if x1 <= x0 or y1 <= y0:
            continue
        xs = np.arange(x0, x1 + 1)
        ys = np.arange(y0, y1 + 1)
        ndx = ((xs + 0.5) / W * 2 - 1)[None, :]
        ndy = (1 - (ys + 0.5) / H * 2)[:, None]
        dx = (f[0] + r[0] * ndx * tanf * aspect + u[0] * ndy * tanf) + np.zeros((len(ys), len(xs)), np.float32)
        dy = (f[1] + r[1] * ndx * tanf * aspect + u[1] * ndy * tanf) + np.zeros((len(ys), len(xs)), np.float32)
        dz = (f[2] + r[2] * ndx * tanf * aspect + u[2] * ndy * tanf) + np.zeros((len(ys), len(xs)), np.float32)
        ln = np.sqrt(dx * dx + dy * dy + dz * dz)
        dx, dy, dz = dx / ln, dy / ln, dz / ln
        inv = 1.0 / np.where(np.abs(dx) < 1e-9, 1e-9, dx)
        with np.errstate(divide="ignore", invalid="ignore"):
            t1 = (box.lo[0] - o[0]) * inv
            t2 = (box.hi[0] - o[0]) * inv
            tmin = np.minimum(t1, t2)
            tmax = np.maximum(t1, t2)
            face = np.where(inv > 0, 0, 1)
            inv = 1.0 / np.where(np.abs(dy) < 1e-9, 1e-9, dy)
            t1 = (box.lo[1] - o[1]) * inv
            t2 = (box.hi[1] - o[1]) * inv
            a = np.minimum(t1, t2)
            hit_face = np.where(inv > 0, 3, 2)
        m = a > tmin
        tmin = np.where(m, a, tmin)
        face = np.where(m, hit_face, face)
        tmax = np.where(m, np.minimum(tmax, np.maximum(t1, t2)), np.minimum(tmax, np.maximum(t1, t2)))
        inv = 1.0 / np.where(np.abs(dz) < 1e-9, 1e-9, dz)
        t1 = (box.lo[2] - o[2]) * inv
        t2 = (box.hi[2] - o[2]) * inv
        a = np.minimum(t1, t2)
        hit_face = np.where(inv > 0, 5, 4)
        m = a > tmin
        tmin = np.where(m, a, tmin)
        face = np.where(m, hit_face, face)
        tmax = np.minimum(tmax, np.maximum(t1, t2))
        ok = (tmax > 0) & (tmin < tmax) & (tmin > 0.02)
        if not ok.any():
            continue
        dsub = depth[y0:y1 + 1, x0:x1 + 1]
        ok &= tmin < dsub
        if not ok.any():
            continue
        hx = o[0] + dx * tmin
        hy = o[1] + dy * tmin
        hz = o[2] + dz * tmin
        uu = np.where((face == 0) | (face == 1), hz - np.floor(hz),
                      np.where(face == 4, 1 - (hx - np.floor(hx)), hx - np.floor(hx)))
        vv = np.where((face == 2) | (face == 3), hz - np.floor(hz), 1 - (hy - np.floor(hy)))
        col = np.zeros(hx.shape + (3,), np.float32)
        for fi in range(6):
            mm = ok & (face == fi)
            if not mm.any():
                continue
            c = _sample(box.tex[fi], uu[mm], vv[mm])
            col[mm] = c
        shade = FACE_SHADE[np.clip(face, 0, 5)]
        col *= (shade[..., None] * sky_tint[None, None, :])
        col *= box.tint[None, None, :]
        fg = np.clip((tmin - fog_start) / (fog_end - fog_start), 0, 1) ** 2
        col = col * (1 - fg[..., None]) + np.array(fog_col, np.float32)[None, None, :] * fg[..., None]
        out[y0:y1 + 1, x0:x1 + 1] = np.where(ok[..., None], col, out[y0:y1 + 1, x0:x1 + 1])
        dsub[ok] = tmin[ok]


# ----------------------------------------------------------------------------
# top level render
# ----------------------------------------------------------------------------
class Scene:
    def __init__(self, world, sky_top, sky_hor, sky_ground, fog_start, fog_end,
                 cloud_scale=10.0, cloud_y=120.0, sky_tint=(1, 1, 1), clouds=True,
                 sun=(0.4, 0.8, 0.3)):
        self.world = world
        self.sky_top = np.array(sky_top, np.float32)
        self.sky_hor = np.array(sky_hor, np.float32)
        self.sky_ground = np.array(sky_ground, np.float32)
        self.fog_start = fog_start
        self.fog_end = fog_end
        self.cloud_scale = cloud_scale
        self.cloud_y = cloud_y
        self.sky_tint = np.array(sky_tint, np.float32)
        self.sun = np.array(sun, np.float32)
        self.cloud = make_sky_clouds() if clouds else np.zeros((0, 0), np.float32)
        self.boxes = []

    def add(self, box):
        self.boxes.append(box)

    def render(self, cam, W, H):
        out = np.zeros((H, W, 3), np.float32)
        depth = np.full((H, W), 1e30, np.float32)
        p = self.world.pal
        f, r, u = cam.basis()
        tanf = np.tan(np.radians(cam.fov) * 0.5)
        raycast(self.world.blocks, p.top, p.side, p.bot, p.tint, p.emis, p.atlas,
                W, H, cam.pos[0], cam.pos[1], cam.pos[2],
                f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2],
                tanf, self.sky_top, self.sky_hor, self.sky_ground,
                self.cloud, self.cloud_scale, self.cloud_y,
                self.fog_start, self.fog_end, self.sky_hor,
                self.sun[0], self.sun[1], self.sun[2],
                self.sky_tint, out, depth)
        if self.boxes:
            draw_boxes(out, depth, self.boxes, cam, W, H,
                       self.fog_start, self.fog_end, self.sky_hor, self.sky_tint)
        return np.clip(out, 0, 1)
