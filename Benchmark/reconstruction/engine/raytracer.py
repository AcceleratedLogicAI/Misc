"""
Voxel + oriented-box ray tracer (numba JIT, CPU, multi-threaded).

World model
-----------
* W[x, y, z]  uint8 block ids (y is up). 0 = air.
* KIND[id]    0 air, 1 opaque cube, 2 cutout cube (alpha tested, e.g. leaves),
              3 cross-plant (two diagonal alpha-tested quads), 4 slab (lower half)
* FACETEX[id, 3]  texture index for (top, side, bottom)
* TEX[n, 16, 16, 4] float32 RGBA textures (procedurally generated)
* TINT[id, 3] multiplier for the block albedo

Entities are oriented boxes (character limbs, items...):
* EC[m,3] centre, ER[m,3,3] rows = local axes (world), EH[m,3] half extents
* EF[m,6] face texture index into ETEX (faces +x,-x,+y,-y,+z,-z), -1 = flat colour
* ETEX[k,16,16,4], ED[k,2] the used (w,h) of every entity texture
* ECOL[m,3] colour multiplier

Output: linear-ish RGB float image and depth buffer.
"""
import numpy as np
from numba import njit, prange
import math


@njit(cache=True, fastmath=True)
def _sky(dx, dy, dz, sky, clouds, cloud_params, cam):
    # sky = [hor_r,hor_g,hor_b, zen_r,zen_g,zen_b, sun_x,sun_y,sun_z, sun_glow, exp]
    t = dy
    if t < 0.0:
        t = 0.0
    t = t ** sky[10]
    r = sky[0] * (1 - t) + sky[3] * t
    g = sky[1] * (1 - t) + sky[4] * t
    b = sky[2] * (1 - t) + sky[5] * t
    # sun glow
    sd = dx * sky[6] + dy * sky[7] + dz * sky[8]
    if sd > 0.0:
        gl = sky[9] * sd ** 8
        r += gl
        g += gl * 0.9
        b += gl * 0.7
    # blocky clouds on a plane
    # cloud_params = [height, cell, offx, offz, opacity, cr, cg, cb, shade]
    if cloud_params[4] > 0.0 and dy > 0.01:
        tt = (cloud_params[0] - cam[1]) / dy
        if tt > 0.0:
            px = cam[0] + dx * tt + cloud_params[2]
            pz = cam[2] + dz * tt + cloud_params[3]
            cs = cloud_params[1]
            ix = int(math.floor(px / cs)) % clouds.shape[0]
            iz = int(math.floor(pz / cs)) % clouds.shape[1]
            c = clouds[ix, iz]
            if c > 0.0:
                fade = 1.0 - math.exp(-dy * 12.0)
                a = cloud_params[4] * c * fade
                # simple shading: underside darker near cell edges
                fx = px / cs - math.floor(px / cs)
                fz = pz / cs - math.floor(pz / cs)
                e = min(min(fx, 1 - fx), min(fz, 1 - fz))
                sh = 1.0 - cloud_params[8] * (1.0 - min(e * 6.0, 1.0))
                r = r * (1 - a) + cloud_params[5] * sh * a
                g = g * (1 - a) + cloud_params[6] * sh * a
                b = b * (1 - a) + cloud_params[7] * sh * a
    return r, g, b


@njit(cache=True, fastmath=True)
def _solid(W, KIND, x, y, z):
    if x < 0 or y < 0 or z < 0 or x >= W.shape[0] or y >= W.shape[1] or z >= W.shape[2]:
        return 0
    k = KIND[W[x, y, z]]
    if k == 1:
        return 1
    return 0


@njit(cache=True, fastmath=True)
def _ao_corner(s1, s2, c):
    if s1 == 1 and s2 == 1:
        return 0
    return 3 - (s1 + s2 + c)


@njit(cache=True, fastmath=True)
def _face_ao(W, KIND, cx, cy, cz, axis, sgn, u, v):
    # neighbour layer
    nx, ny, nz = cx, cy, cz
    if axis == 0:
        nx += sgn
    elif axis == 1:
        ny += sgn
    else:
        nz += sgn
    # tangent axes a (u) and b (v) in world
    if axis == 0:
        ax, bx = 2, 1
    elif axis == 1:
        ax, bx = 0, 2
    else:
        ax, bx = 0, 1
    o = np.zeros(3, np.int64)
    vals = np.zeros(4)
    k = 0
    for sb in (-1, 1):
        for sa in (-1, 1):
            o[:] = 0
            o[ax] = sa
            s1 = _solid(W, KIND, nx + o[0], ny + o[1], nz + o[2])
            o[:] = 0
            o[bx] = sb
            s2 = _solid(W, KIND, nx + o[0], ny + o[1], nz + o[2])
            o[:] = 0
            o[ax] = sa
            o[bx] = sb
            c = _solid(W, KIND, nx + o[0], ny + o[1], nz + o[2])
            vals[k] = _ao_corner(s1, s2, c) / 3.0
            k += 1
    # vals: (a-,b-),(a+,b-),(a-,b+),(a+,b+)
    top = vals[0] * (1 - u) + vals[1] * u
    bot = vals[2] * (1 - u) + vals[3] * u
    return top * (1 - v) + bot * v


@njit(cache=True, fastmath=True)
def _ent_hit(ox, oy, oz, dx, dy, dz, EC, ER, EH, tmax):
    best = tmax
    bi = -1
    bf = 0
    bu = 0.0
    bv = 0.0
    for i in range(EC.shape[0]):
        # to local
        rx = ox - EC[i, 0]
        ry = oy - EC[i, 1]
        rz = oz - EC[i, 2]
        lo = np.empty(3)
        ld = np.empty(3)
        for a in range(3):
            lo[a] = rx * ER[i, a, 0] + ry * ER[i, a, 1] + rz * ER[i, a, 2]
            ld[a] = dx * ER[i, a, 0] + dy * ER[i, a, 1] + dz * ER[i, a, 2]
        t0 = -1e30
        t1 = 1e30
        fa = 0
        ok = True
        for a in range(3):
            h = EH[i, a]
            if abs(ld[a]) < 1e-9:
                if lo[a] < -h or lo[a] > h:
                    ok = False
                    break
            else:
                ta = (-h - lo[a]) / ld[a]
                tb = (h - lo[a]) / ld[a]
                if ta > tb:
                    ta, tb = tb, ta
                if ta > t0:
                    t0 = ta
                    fa = a
                if tb < t1:
                    t1 = tb
        if not ok or t0 > t1 or t1 < 1e-4:
            continue
        if t0 < 1e-4:
            continue
        if t0 < best:
            best = t0
            bi = i
            # face id
            s = 0 if ld[fa] < 0 else 1  # entering from + side if dir negative
            bf = fa * 2 + s
            # local hit pos in [-h,h] -> uv
            px = lo[0] + ld[0] * t0
            py = lo[1] + ld[1] * t0
            pz = lo[2] + ld[2] * t0
            hx, hy, hz = EH[i, 0], EH[i, 1], EH[i, 2]
            if fa == 0:
                bu = (pz / hz + 1) * 0.5
                if s == 0:
                    bu = 1 - bu
                bv = 1 - (py / hy + 1) * 0.5
            elif fa == 1:
                bu = (px / hx + 1) * 0.5
                bv = (pz / hz + 1) * 0.5
                if s == 1:
                    bv = 1 - bv
            else:
                bu = (px / hx + 1) * 0.5
                if s == 1:
                    bu = 1 - bu
                bv = 1 - (py / hy + 1) * 0.5
    return best, bi, bf, bu, bv


@njit(cache=True, fastmath=True)
def _sample(TEX, ti, u, v, w, h):
    iu = int(u * w)
    iv = int(v * h)
    if iu < 0:
        iu = 0
    if iv < 0:
        iv = 0
    if iu >= w:
        iu = w - 1
    if iv >= h:
        iv = h - 1
    return TEX[ti, iv, iu, 0], TEX[ti, iv, iu, 1], TEX[ti, iv, iu, 2], TEX[ti, iv, iu, 3]


@njit(cache=True, fastmath=True)
def _trace(W, KIND, FACETEX, TEX, TINT, ox, oy, oz, dx, dy, dz, tmax, want_shadow_only):
    """DDA voxel traversal. Returns (t, block, axis, sign, u, v, cx, cy, cz) ; block=0 => miss."""
    sx, sy, sz = W.shape[0], W.shape[1], W.shape[2]
    # clip ray to grid AABB
    t0 = 0.0
    t1 = tmax
    o = (ox, oy, oz)
    d = (dx, dy, dz)
    s = (sx, sy, sz)
    for a in range(3):
        if abs(d[a]) < 1e-12:
            if o[a] < 0 or o[a] > s[a]:
                return 1e30, 0, 0, 0, 0.0, 0.0, 0, 0, 0
        else:
            ta = (0 - o[a]) / d[a]
            tb = (s[a] - o[a]) / d[a]
            if ta > tb:
                ta, tb = tb, ta
            if ta > t0:
                t0 = ta
            if tb < t1:
                t1 = tb
    if t0 > t1:
        return 1e30, 0, 0, 0, 0.0, 0.0, 0, 0, 0
    t = t0 + 1e-5
    px = ox + dx * t
    py = oy + dy * t
    pz = oz + dz * t
    ix = int(math.floor(px))
    iy = int(math.floor(py))
    iz = int(math.floor(pz))
    if ix >= sx:
        ix = sx - 1
    if iy >= sy:
        iy = sy - 1
    if iz >= sz:
        iz = sz - 1
    if ix < 0:
        ix = 0
    if iy < 0:
        iy = 0
    if iz < 0:
        iz = 0
    stx = 1 if dx > 0 else -1
    sty = 1 if dy > 0 else -1
    stz = 1 if dz > 0 else -1
    tdx = abs(1.0 / dx) if abs(dx) > 1e-12 else 1e30
    tdy = abs(1.0 / dy) if abs(dy) > 1e-12 else 1e30
    tdz = abs(1.0 / dz) if abs(dz) > 1e-12 else 1e30
    if abs(dx) > 1e-12:
        tmx = ((ix + (1 if dx > 0 else 0)) - ox) / dx
    else:
        tmx = 1e30
    if abs(dy) > 1e-12:
        tmy = ((iy + (1 if dy > 0 else 0)) - oy) / dy
    else:
        tmy = 1e30
    if abs(dz) > 1e-12:
        tmz = ((iz + (1 if dz > 0 else 0)) - oz) / dz
    else:
        tmz = 1e30
    # entry face
    axis = 0
    tc = t0
    if t0 > 0:
        # which slab produced t0
        best = -1.0
        for a in range(3):
            if abs(d[a]) > 1e-12:
                ta = (0 - o[a]) / d[a]
                tb = (s[a] - o[a]) / d[a]
                if ta > tb:
                    ta, tb = tb, ta
                if ta > best:
                    best = ta
                    axis = a
    else:
        # inside: choose dominant
        axis = 1
    for it in range(4096):
        b = W[ix, iy, iz]
        if b != 0:
            k = KIND[b]
            # hit point / uv
            hx = ox + dx * tc
            hy = oy + dy * tc
            hz = oz + dz * tc
            fx = hx - ix
            fy = hy - iy
            fz = hz - iz
            if axis == 0:
                sg = -stx
                u = 1 - fz if sg > 0 else fz
                v = 1 - fy
            elif axis == 1:
                sg = -sty
                u = fx
                v = fz
            else:
                sg = -stz
                u = fx if sg > 0 else 1 - fx
                v = 1 - fy
            if k == 1:
                return tc, b, axis, sg, u, v, ix, iy, iz
            elif k == 2:
                fi = 1
                if axis == 1:
                    fi = 0 if sg > 0 else 2
                ti = FACETEX[b, fi]
                r, g, bb, al = _sample(TEX, ti, u, v, 16, 16)
                if al > 0.5:
                    return tc, b, axis, sg, u, v, ix, iy, iz
            elif k == 4:
                # lower slab: box y in [iy, iy+0.5]
                if fy <= 0.5001:
                    return tc, b, axis, sg, u, v, ix, iy, iz
                # traverse inside the cell to find the top face y=iy+0.5
                if dy < 0:
                    tt = (iy + 0.5 - oy) / dy
                    hx2 = ox + dx * tt - ix
                    hz2 = oz + dz * tt - iz
                    if 0 <= hx2 <= 1 and 0 <= hz2 <= 1:
                        return tt, b, 1, 1, hx2, hz2, ix, iy, iz
            elif k == 3:
                # cross plant: planes x-z=0 and x+z=1 inside cell (local coords)
                # plane 1: (fx - fz) = 0 ; plane2: fx + fz = 1
                lx = ox - ix
                lz = oz - iz
                ly = oy - iy
                bestt = 1e30
                bu = 0.0
                bv = 0.0
                den = dx - dz
                if abs(den) > 1e-9:
                    tt = -(lx - lz) / den
                    if tt > 0:
                        qx = lx + dx * tt
                        qy = ly + dy * tt
                        if 0 <= qx <= 1 and 0 <= qy <= 1:
                            r, g, bb, al = _sample(TEX, FACETEX[b, 1], qx, 1 - qy, 16, 16)
                            if al > 0.5 and tt < bestt:
                                bestt = tt
                                bu = qx
                                bv = 1 - qy
                den = dx + dz
                if abs(den) > 1e-9:
                    tt = (1 - lx - lz) / den
                    if tt > 0:
                        qx = lx + dx * tt
                        qy = ly + dy * tt
                        if 0 <= qx <= 1 and 0 <= qy <= 1:
                            r, g, bb, al = _sample(TEX, FACETEX[b, 1], qx, 1 - qy, 16, 16)
                            if al > 0.5 and tt < bestt:
                                bestt = tt
                                bu = qx
                                bv = 1 - qy
                if bestt < 1e29:
                    return bestt, b, 3, 1, bu, bv, ix, iy, iz
        # step
        if tmx < tmy:
            if tmx < tmz:
                ix += stx
                tc = tmx
                tmx += tdx
                axis = 0
            else:
                iz += stz
                tc = tmz
                tmz += tdz
                axis = 2
        else:
            if tmy < tmz:
                iy += sty
                tc = tmy
                tmy += tdy
                axis = 1
            else:
                iz += stz
                tc = tmz
                tmz += tdz
                axis = 2
        if tc > t1 or ix < 0 or iy < 0 or iz < 0 or ix >= sx or iy >= sy or iz >= sz:
            break
    return 1e30, 0, 0, 0, 0.0, 0.0, 0, 0, 0


@njit(parallel=True, cache=True, fastmath=True)
def render(W, KIND, FACETEX, TEX, TINT,
           EC, ER, EH, EF, ETEX, ED, ECOL,
           cam, basis, tanfov, width, height,
           sun, light, sky, clouds, cloud_params, maxdist, fog,
           shadows, use_ao):
    """
    light = [sun_r,sun_g,sun_b, amb_r,amb_g,amb_b, top,side_x,side_z,bottom]
    fog   = [density, r,g,b, start]
    """
    img = np.zeros((height, width, 3), np.float32)
    dep = np.zeros((height, width), np.float32)
    aspect = width / height
    for j in prange(height):
        for i in range(width):
            sxn = ((i + 0.5) / width * 2 - 1) * tanfov * aspect
            syn = (1 - (j + 0.5) / height * 2) * tanfov
            dx = basis[0, 0] * sxn + basis[1, 0] * syn + basis[2, 0]
            dy = basis[0, 1] * sxn + basis[1, 1] * syn + basis[2, 1]
            dz = basis[0, 2] * sxn + basis[1, 2] * syn + basis[2, 2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= n
            dy /= n
            dz /= n
            ox, oy, oz = cam[0], cam[1], cam[2]
            te, ei, ef, eu, ev = _ent_hit(ox, oy, oz, dx, dy, dz, EC, ER, EH, maxdist)
            t, b, axis, sg, u, v, cx, cy, cz = _trace(W, KIND, FACETEX, TEX, TINT, ox, oy, oz, dx, dy, dz, min(maxdist, te), False)
            if b == 0 and ei < 0:
                r, g, bb = _sky(dx, dy, dz, sky, clouds, cloud_params, cam)
                img[j, i, 0] = r
                img[j, i, 1] = g
                img[j, i, 2] = bb
                dep[j, i] = 1e4
                continue
            nx = 0.0
            ny = 0.0
            nz = 0.0
            if b != 0 and t <= te:
                hitt = t
                k = KIND[b]
                if axis == 3:
                    ti = FACETEX[b, 1]
                    ny = 1.0  # plants lit like tops (soft)
                    face_l = light[6] * 0.9
                else:
                    if axis == 1:
                        ti = FACETEX[b, 0] if sg > 0 else FACETEX[b, 2]
                        face_l = light[6] if sg > 0 else light[9]
                        ny = float(sg)
                    elif axis == 0:
                        ti = FACETEX[b, 1]
                        face_l = light[7]
                        nx = float(sg)
                    else:
                        ti = FACETEX[b, 1]
                        face_l = light[8]
                        nz = float(sg)
                r, g, bb, al = _sample(TEX, ti, u, v, 16, 16)
                r *= TINT[b, 0]
                g *= TINT[b, 1]
                bb *= TINT[b, 2]
                ao = 1.0
                if use_ao > 0 and axis < 3:
                    a = _face_ao(W, KIND, cx, cy, cz, axis, sg, u if not (axis == 0 and sg < 0) else u, v)
                    ao = 1.0 - use_ao * (1.0 - a)
            else:
                hitt = te
                ti = EF[ei, ef]
                fa = ef // 2
                s = 1.0 if ef % 2 == 0 else -1.0
                nx = ER[ei, fa, 0] * s
                ny = ER[ei, fa, 1] * s
                nz = ER[ei, fa, 2] * s
                if ti >= 0:
                    r, g, bb, al = _sample(ETEX, ti, eu, ev, ED[ti, 0], ED[ti, 1])
                else:
                    r, g, bb = 1.0, 1.0, 1.0
                r *= ECOL[ei, 0]
                g *= ECOL[ei, 1]
                bb *= ECOL[ei, 2]
                face_l = light[6] * max(ny, 0.0) + light[9] * max(-ny, 0.0) + (light[7] * abs(nx) + light[8] * abs(nz))
                ao = 1.0
            hx = ox + dx * hitt
            hy = oy + dy * hitt
            hz = oz + dz * hitt
            # sun
            ndl = nx * sun[0] + ny * sun[1] + nz * sun[2]
            if axis == 3 and b != 0 and t <= te:
                ndl = 0.6 * sun[1] + 0.3
            sh = 1.0
            if ndl > 0 and shadows > 0:
                sox = hx + nx * 1e-3 + sun[0] * 1e-3
                soy = hy + ny * 1e-3 + sun[1] * 1e-3
                soz = hz + nz * 1e-3 + sun[2] * 1e-3
                if axis == 3:
                    soy += 0.02
                ts, bs, a2, s2, u2, v2, c2x, c2y, c2z = _trace(W, KIND, FACETEX, TEX, TINT, sox, soy, soz, sun[0], sun[1], sun[2], 96.0, True)
                if bs != 0:
                    sh = 1.0 - shadows
                else:
                    tse, eis, efs, eus, evs = _ent_hit(sox, soy, soz, sun[0], sun[1], sun[2], EC, ER, EH, 96.0)
                    if eis >= 0:
                        sh = 1.0 - shadows
            if ndl < 0:
                ndl = 0.0
            lr = (light[3] * face_l * ao + light[0] * ndl * sh)
            lg = (light[4] * face_l * ao + light[1] * ndl * sh)
            lb = (light[5] * face_l * ao + light[2] * ndl * sh)
            r *= lr
            g *= lg
            bb *= lb
            # fog
            fd = hitt - fog[4]
            if fd > 0 and fog[0] > 0:
                f = 1.0 - math.exp(-fog[0] * fd)
                r = r * (1 - f) + fog[1] * f
                g = g * (1 - f) + fog[2] * f
                bb = bb * (1 - f) + fog[3] * f
            img[j, i, 0] = r
            img[j, i, 1] = g
            img[j, i, 2] = bb
            dep[j, i] = hitt
    return img, dep


def look_basis(pos, target=None, yaw=None, pitch=None, roll=0.0):
    """Returns 3x3 basis rows: right, up, forward."""
    pos = np.asarray(pos, float)
    if target is not None:
        f = np.asarray(target, float) - pos
        f /= np.linalg.norm(f)
    else:
        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)
        f = np.array([sy * cp, sp, cy * cp])
    up = np.array([0.0, 1.0, 0.0])
    r = np.cross(up, f)
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r)
    u = np.cross(f, r)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = r * c + u * s, -r * s + u * c
    # right-handed with x to the right on screen: screen-right = -r for this convention
    return np.stack([-r, u, f]).astype(np.float64)
