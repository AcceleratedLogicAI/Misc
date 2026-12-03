"""Scene authoring framework: procedural voxel worlds, box characters and
keyframed cameras for the independent reconstruction of the benchmark video.
"""
import numpy as np

W, H, D = 192, 72, 192
GY = 24            # ground: solid blocks occupy y <= GY

ENT_BASE = 100     # material ids >= ENT_BASE are entity colours


def smooth(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * (3 - 2 * a)


def lerp(a, b, k):
    return a + (b - a) * k


def hash2(x, z):
    h = (int(x) * 0x9E3779B1 + int(z) * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x2545F491) & 0xFFFFFFFF
    h ^= h >> 13
    h &= 0xFFFFFFFF
    return h / 0xFFFFFFFF


class MatBank:
    """Extends the base material table with per-scene entity colours."""

    def __init__(self):
        import engine.voxel as V
        self.base_r = list(V.MAT_R)
        self.base_g = list(V.MAT_G)
        self.base_b = list(V.MAT_B)
        self.base_p = list(V.MAT_P)
        self.ids = {}
        self.next = len(self.base_r)

    def color(self, key, rgb, pat=1):
        if key in self.ids:
            return self.ids[key]
        i = self.next
        self.next += 1
        self.ids[key] = i
        r, g, b = (c / 255.0 for c in rgb)
        self.base_r.append(r)
        self.base_g.append(g)
        self.base_b.append(b)
        self.base_p.append(pat)
        return i

    def arrays(self):
        return (np.array(self.base_r, np.float32), np.array(self.base_g, np.float32),
                np.array(self.base_b, np.float32), np.array(self.base_p, np.int32))


class World:
    def __init__(self):
        self.g = np.zeros((W, H, D), np.uint8)

    def box(self, x0, y0, z0, x1, y1, z1, m):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        x0 = max(0, x0); y0 = max(0, y0); z0 = max(0, z0)
        x1 = min(W - 1, x1); y1 = min(H - 1, y1); z1 = min(D - 1, z1)
        if x0 > x1 or y0 > y1 or z0 > z1:
            return
        self.g[x0:x1 + 1, y0:y1 + 1, z0:z1 + 1] = m

    def ground(self, mat=21, mat2=None, thresh=0.62):
        for x in range(W):
            for z in range(D):
                n = hash2(x, z)
                m = mat
                if mat2 is not None and n > thresh:
                    m = mat2
                self.g[x, 0:GY + 1, z] = m

    def disc(self, cx, cz, r, m, y0, y1):
        for x in range(cx - r - 1, cx + r + 2):
            for z in range(cz - r - 1, cz + r + 2):
                if (x - cx) ** 2 + (z - cz) ** 2 <= r * r:
                    self.box(x, y0, z, x, y1, z, m)

    def tree(self, x, z, h=6, leafm=6, r=3, trunkm=5, htrunk=5):
        self.box(x, GY + 1, z, x + 1, GY + htrunk, z + 1, trunkm)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for dy in range(0, r * 2):
                    d2 = dx * dx + dz * dz + (dy - r) ** 2 * 1.3
                    if d2 <= r * r + 1.5:
                        xx, zz, yy = x + dx, z + dz, GY + htrunk - 1 + dy
                        if self.g[xx, yy, zz] == 0:
                            self.g[xx, yy, zz] = leafm

    def house(self, x0, z0, w, d, h, wall=10, roof=8, door=30, win=18):
        self.box(x0, GY + 1, z0, x0 + w - 1, GY + h, z0 + d - 1, wall)
        self.box(x0 + 1, GY + 1, z0 + 1, x0 + w - 2, GY + h, z0 + d - 2, 0)
        for i in range(0, (w // 2) + 2):
            y = GY + h + i
            xx0, xx1 = x0 + i, x0 + w - 1 - i
            if xx0 > xx1:
                break
            self.box(xx0, y, z0 - 1, xx1, y, z0 + d, roof)
        self.box(x0 + w // 2 - 1, GY + 1, z0, x0 + w // 2, GY + 3, z0, door)
        for wx in (x0 + 2, x0 + w - 3):
            self.box(wx, GY + 3, z0, wx, GY + 4, z0, win)


class Char:
    """Box humanoid.  Materials: (skin, shirt, pants, hair, accent, sword)."""

    def __init__(self, mats):
        self.m = mats

    def write(self, g, pos, yaw=0.0, phase=0.0, swing=0.0, arms_up=0.0):
        px, py, pz = pos
        ca, sa = np.cos(yaw), np.sin(yaw)
        skin, shirt, pants, hair, accent, sword = self.m
        Y = int(round(py))

        def rbox(cx, cz, hx, hz, m, y0, y1):
            corners = []
            for lx in (cx - hx, cx + hx):
                for lz in (cz - hz, cz + hz):
                    corners.append((px + lx * ca + lz * sa,
                                    pz - lx * sa + lz * ca))
            xs = [c[0] for c in corners]
            zs = [c[1] for c in corners]
            x0 = int(np.floor(min(xs) + 1e-6))
            x1 = int(np.floor(max(xs) - 1e-6)) + 1
            z0 = int(np.floor(min(zs) + 1e-6))
            z1 = int(np.floor(max(zs) - 1e-6)) + 1
            x0 = max(0, min(W, x0)); x1 = max(0, min(W, x1))
            z0 = max(0, min(D, z0)); z1 = max(0, min(D, z1))
            y0 = max(0, min(H, Y + y0)); y1 = max(0, min(H, Y + y1))
            if x0 < x1 and y0 < y1 and z0 < z1:
                g[x0:x1, y0:y1, z0:z1] = m

        ls = 0.35 * np.sin(phase) if phase else 0.0
        rs = -ls
        if swing:
            ls = rs = -0.45 * swing
        # legs (band 0), torso (band 1), head (band 2)
        rbox(-0.14, ls * 0.22, 0.12, 0.12, pants, 0, 1)
        rbox(0.14, rs * 0.22, 0.12, 0.12, pants, 0, 1)
        rbox(0, 0, 0.24, 0.13, shirt, 1, 2)
        rbox(0, 0, 0.21, 0.21, skin, 2, 3)
        if hair:
            rbox(0, -0.03, 0.22, 0.22, hair, 3, 4)
        if accent:
            rbox(0, 0, 0.19, 0.19, accent, 3, 4)
        if arms_up or swing:
            rbox(-0.32, rs * 0.28, 0.09, 0.11, shirt, 1, 2)
            rbox(0.32, ls * 0.28, 0.09, 0.11, shirt, 1, 2)
        if sword and (swing or arms_up):
            a = max(swing, arms_up)
            rbox(0.34, 0.3 * a + 0.1, 0.05, 0.05, sword, 2 + int(a * 2),
                 2 + int(a * 2) + 2)


class CamTrack:
    """Keyframed camera: list of (t, x, y, z, yaw_deg, pitch_deg)."""

    def __init__(self, keys):
        self.keys = keys

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            k = ks[0]
            return np.array(k[1:4], float), np.deg2rad(k[4]), np.deg2rad(k[5])
        if t >= ks[-1][0]:
            k = ks[-1]
            return np.array(k[1:4], float), np.deg2rad(k[4]), np.deg2rad(k[5])
        for i in range(len(ks) - 1):
            if ks[i][0] <= t <= ks[i + 1][0]:
                k0, k1 = ks[i], ks[i + 1]
                u = smooth((t - k0[0]) / (k1[0] - k0[0]))
                pos = lerp(np.array(k0[1:4], float), np.array(k1[1:4], float), u)
                yaw = lerp(k0[4], k1[4], u)
                pitch = lerp(k0[5], k1[5], u)
                return pos, np.deg2rad(yaw), np.deg2rad(pitch)
        raise RuntimeError


def render(world_grid, ent_grid, cam, mats, params, out):
    from engine.voxel import render_view
    pos, yaw, pitch = cam
    fwd, right, up = cam_from_yaw_pitch(yaw, pitch)
    render_view(ent_grid, W, H, D, pos, fwd, right, up,
                np.tan(np.deg2rad(params['fov'] / 2)), 1920 / 1080, out,
                params['max_dist'], params['fog_start'], params['fog_end'],
                np.array(params['sky_top'], np.float32),
                np.array(params['sky_hor'], np.float32),
                np.array([0.3, 0.9, 0.3], np.float32),
                params['clouds'], params['cloud_scale'],
                params['ambient'],
                np.array(params['light_dir'], np.float32),
                mats[0], mats[1], mats[2], mats[3])
    ex = params.get('exposure', 1.0)
    if ex != 1.0:
        out *= ex
    return out


def cam_from_yaw_pitch(yaw, pitch):
    fwd = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch),
                    np.cos(yaw) * np.cos(pitch)])
    right = np.array([np.cos(yaw), 0.0, -np.sin(yaw)])
    up = np.cross(fwd, right)
    return fwd, right, up