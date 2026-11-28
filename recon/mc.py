"""Scene construction / animation toolkit for the reconstruction.

Builds textured convex quads (the renderer consumes them), plus helpers for
Minecraft-like voxel props, character rigs and cameras.  All geometry is
generated mathematically.
"""
import json
import math
import numpy as np

import atlas as atlas_mod

# quad flags (must match render.c)
F_ALPHATEST = 1
F_BLEND = 2
F_EMISSIVE = 4
F_TWOSIDED = 8
F_ADD = 16

QUAD_DTYPE = np.dtype([
    ('v', '<f4', (4, 3)),
    ('uv', '<f4', (4, 2)),
    ('shade', 'u1', (3,)),
    ('flags', 'u1'),
    ('alpha', 'u1'),
    ('pad', 'u1', (3,)),
])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


class Atlas:
    def __init__(self, path_raw='assets/atlas.raw'):
        self.a = atlas_mod.build(path_raw, 'assets/atlas.png')

    def __getitem__(self, name):
        return self.a.rects[name]

    def has(self, name):
        return name in self.a.rects

    def skin_rects(self, name):
        """Split a 64x64 skin cell into part rects."""
        x, y, w, h = self.a.rects['skin_' + name]
        def R(px, py, pw, ph):
            return (x + px, y + py, pw, ph)
        return {
            'head_front': R(0, 0, 8, 8), 'head_side': R(8, 0, 8, 8),
            'head_top': R(16, 0, 8, 8), 'head_back': R(24, 0, 8, 8),
            'body_front': R(0, 8, 8, 12), 'body_side': R(8, 8, 4, 12),
            'body_back': R(12, 8, 8, 12), 'body_top': R(0, 20, 8, 4),
            'arm_front': R(20, 8, 4, 12), 'arm_side': R(24, 8, 4, 12),
            'arm_back': R(28, 8, 4, 12), 'arm_top': R(32, 8, 4, 4),
            'leg_front': R(40, 8, 4, 12), 'leg_side': R(44, 8, 4, 12),
            'leg_back': R(48, 8, 4, 12), 'leg_top': R(52, 8, 4, 4),
        }


class Scene:
    """Accumulates frames of quads."""

    def __init__(self, atlas, width=1920, height=1080, super=2):
        self.A = atlas
        self.W, self.H, self.S = width, height, super
        self.frames = []
        self.q = []
        self.static = None
        self.cam = dict(px=0, py=1.6, pz=0, yaw=0, pitch=0, roll=0, fov=70, near=0.05)
        self.fog = dict(r=0.72, g=0.85, b=0.95, start=60, end=260)
        self.sky = dict(top=(0.42, 0.66, 0.92), bot=(0.72, 0.85, 0.96))
        self.exposure = 1.0
        self.light = np.array([-0.42, 0.82, 0.38])
        self.light = self.light / np.linalg.norm(self.light)
        self.ambient = 0.62
        self.diffuse = 0.55
        self.light_color = np.array([1.0, 0.98, 0.94])
        self.tint = np.array([1.0, 1.0, 1.0])

    # ---------------------------------------------------------------- frames
    def freeze(self):
        self.static = list(self.q)
        self.q = []

    def begin(self, **cam):
        self.q = list(self.static) if self.static is not None else []
        for k, v in cam.items():
            if k in self.cam:
                self.cam[k] = v
        return self

    def end(self):
        n = len(self.q)
        if n:
            arr = np.zeros(n, dtype=QUAD_DTYPE)
            for i, q in enumerate(self.q):
                v, uv, sh, fl, al = q
                if sh is None:
                    sh = np.array([230, 230, 230], np.uint8)
                arr[i]['v'] = v
                arr[i]['uv'] = uv
                arr[i]['shade'] = sh
                arr[i]['flags'] = fl
                arr[i]['alpha'] = al
        else:
            arr = np.zeros(0, dtype=QUAD_DTYPE)
        self.frames.append(dict(quads=arr,
                                cam=[self.cam[k] for k in ('px', 'py', 'pz', 'yaw', 'pitch', 'roll', 'fov', 'near')],
                                fog=[self.fog['r'], self.fog['g'], self.fog['b'], self.fog['start'], self.fog['end']],
                                sky=[*self.sky['top'], *self.sky['bot']],
                                exposure=self.exposure))

    # ---------------------------------------------------------------- quads
    def quad(self, p0, p1, p2, p3, rect, shade=None, flags=0, alpha=255, uvflip=False):
        """p0..p3 correspond to atlas rect corners TL,TR,BR,BL (image space)."""
        x, y, w, h = rect
        u0, v0 = x + 0.5, y + 0.5
        u1, v1 = x + w - 0.5, y + h - 0.5
        if uvflip:
            uv = np.array([[u1, v1], [u0, v1], [u0, v0], [u1, v0]], np.float32)
        else:
            uv = np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]], np.float32)
        self.q.append((np.array([p0, p1, p2, p3], np.float32), uv, shade, flags, alpha))

    def shade_for_normal(self, n, extra=1.0, tint=None):
        n = np.asarray(n, float)
        nl = np.linalg.norm(n)
        if nl < 1e-9:
            ndl = 1.0
        else:
            ndl = max(0.0, float(np.dot(n / nl, self.light)))
        base = self.ambient + self.diffuse * ndl
        col = self.light_color * base * extra * self.tint
        if tint is not None:
            col = col * np.asarray(tint, float)
        return np.clip(col * 255, 0, 255).astype(np.uint8)

    def box(self, c, s, tex, rot=None, extra=1.0, tint=None, flags=0, alpha=255,
            skip=(), faces=None, pivot=None):
        """Axis aligned (or rotated) box.

        c: center, s: full size (sx,sy,sz)
        tex: rect or dict with keys px,nx,py,ny,pz,nz (each rect or (rect,extra))
        """
        cx, cy, cz = c
        sx, sy, sz = s
        x0, x1 = cx - sx / 2, cx + sx / 2
        y0, y1 = cy - sy / 2, cy + sy / 2
        z0, z1 = cz - sz / 2, cz + sz / 2
        F = {
            'px': ([(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)], (1, 0, 0)),
            'nx': ([(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)], (-1, 0, 0)),
            'pz': ([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], (0, 0, 1)),
            'nz': ([(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)], (0, 0, -1)),
            'py': ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0)),
            'ny': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        }
        for key, (pts, nrm) in F.items():
            if key in skip:
                continue
            if faces and key in faces:
                spec = faces[key]
            else:
                spec = tex
            if isinstance(spec, dict):
                spec = spec.get(key, tex if not isinstance(tex, dict) else tex.get('all', spec))
            ex = extra
            if isinstance(spec, tuple) and len(spec) == 2 and isinstance(spec[0], tuple):
                spec, ex = spec
            sh = self.shade_for_normal(nrm, ex, tint)
            P = np.array(pts, float)
            if rot is not None:
                pv = np.array(pivot if pivot is not None else c, float)
                P = (P - pv) @ np.asarray(rot).T + pv
            self.quad(P[0], P[1], P[2], P[3], spec, sh, flags, alpha)

    def billboard(self, pos, w, h, rect, shade=None, flags=F_ALPHATEST, alpha=255, up=1.0):
        x, y, z = pos
        yaw = math.radians(self.cam['yaw'])
        rx, rz = math.cos(yaw), -math.sin(yaw)
        p0 = [x - rx * w / 2, y + h * up, z - rz * w / 2]
        p1 = [x + rx * w / 2, y + h * up, z + rz * w / 2]
        p2 = [x + rx * w / 2, y, z + rz * w / 2]
        p3 = [x - rx * w / 2, y, z - rz * w / 2]
        if shade is None:
            shade = np.array([235, 235, 235], np.uint8)
        self.quad(p0, p1, p2, p3, rect, shade, flags, alpha)

    # ---------------------------------------------------------------- write
    def write(self, path):
        with open(path, 'wb') as f:
            f.write(b'SCN2')
            f.write(np.array([self.W, self.H, len(self.frames), self.S], np.int32).tobytes())
            for fr in self.frames:
                f.write(np.int32(len(fr['quads'])).tobytes())
                f.write(np.array(fr['cam'], np.float32).tobytes())
                f.write(np.array(fr['fog'], np.float32).tobytes())
                f.write(np.array(fr['sky'], np.float32).tobytes())
                f.write(np.float32(fr['exposure']).tobytes())
                f.write(fr['quads'].tobytes())


# ====================================================================== props
def ground(scene, x0, x1, z0, z1, top='grass_top', side='dirt', y=0.0, depth=3,
           tint=None, blocksize=1.0, extra=1.0):
    """Tiled voxel ground with a visible dirt rim."""
    A = scene.A
    bs = blocksize
    nx = int(round((x1 - x0) / bs))
    nz = int(round((z1 - z0) / bs))
    for i in range(nx):
        for k in range(nz):
            cx = x0 + (i + 0.5) * bs
            cz = z0 + (k + 0.5) * bs
            # top face
            z1b, z0b = cz + bs / 2, cz - bs / 2
            x1b, x0b = cx + bs / 2, cx - bs / 2
            vs = [[x0b, y, z1b], [x1b, y, z1b], [x1b, y, z0b], [x0b, y, z0b]]
            sh = scene.shade_for_normal((0, 1, 0), extra, tint)
            # random uv offset for variety: shift texture by small amount
            rect = A[top]
            scene.quad(vs[0], vs[1], vs[2], vs[3], rect, sh)
            # side faces only for the outer rim
            if i == 0 or i == nx - 1 or k == 0 or k == nz - 1:
                for (d, pts) in (
                        ('nx', [[x0b, y, z0b], [x0b, y, z1b], [x0b, y - depth, z1b], [x0b, y - depth, z0b]]),
                        ('px', [[x1b, y, z1b], [x1b, y, z0b], [x1b, y - depth, z0b], [x1b, y - depth, z1b]]),
                        ('nz', [[x1b, y, z0b], [x0b, y, z0b], [x0b, y - depth, z0b], [x1b, y - depth, z0b]]),
                        ('pz', [[x0b, y, z1b], [x1b, y, z1b], [x1b, y - depth, z1b], [x0b, y - depth, z1b]])):
                    sh2 = scene.shade_for_normal({'px': (1, 0, 0), 'nx': (-1, 0, 0), 'pz': (0, 0, 1), 'nz': (0, 0, -1)}[d], extra, tint)
                    scene.quad(*[np.array(p, float) for p in pts], A[side], sh2)


def ground_far(scene, x0, x1, z0, z1, tex='grass_top', y=0.0, extra=1.0, tint=None):
    """One big quad (for distant terrain)."""
    sh = scene.shade_for_normal((0, 1, 0), extra, tint)
    scene.quad([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], scene.A[tex], sh)


def blocks_plane(scene, cx, cz, size, tex='planks', y=0.0, tint=None):
    A = scene.A
    n = int(size)
    for i in range(n):
        for k in range(n):
            x = cx - n / 2 + i + 0.5
            z = cz - n / 2 + k + 0.5
            sh = scene.shade_for_normal((0, 1, 0), 1.0, tint)
            scene.quad([x - .5, y, z + .5], [x + .5, y, z + .5], [x + .5, y, z - .5], [x - .5, y, z - .5],
                       A[tex], sh)


def tree(scene, x, z, y=0.0, height=5, kind='oak', scale=1.0, tint=None):
    A = scene.A
    trunk = 'log'
    leaf = {'oak': 'leaves_oak', 'dark': 'leaves_dark', 'spruce': 'leaves_spruce'}.get(kind, 'leaves_oak')
    r = 0.42 * scale
    scene.box([x, y + height * scale / 2, z], [2 * r, height * scale, 2 * r], A[trunk], tint=tint)
    if kind == 'spruce':
        th = height * scale
        lw = 2.4 * scale
        for i, (yy, w) in enumerate([(th * 0.45, 2.6), (th * 0.62, 2.1), (th * 0.78, 1.5), (th * 0.92, 0.9)]):
            scene.box([x, y + yy, z], [w * scale, 1.1 * scale, w * scale], A[leaf], flags=F_ALPHATEST, tint=tint)
    else:
        th = height * scale
        scene.box([x, y + th * 0.78, z], [3.4 * scale, 2.2 * scale, 3.4 * scale], A[leaf], flags=F_ALPHATEST, tint=tint)
        scene.box([x, y + th * 1.05, z], [2.4 * scale, 1.6 * scale, 2.4 * scale], A[leaf], flags=F_ALPHATEST, tint=tint)


def plant(scene, x, z, y=0.0, kind='grass_plant', h=0.8, w=0.9, tint=None):
    A = scene.A
    sh = np.array([215, 225, 210], np.uint8) if tint is None else np.clip(np.array(tint) * 210, 0, 255).astype(np.uint8)
    yaw = math.radians(scene.cam['yaw'])
    rx, rz = math.cos(yaw), -math.sin(yaw)
    scene.quad([x - rx * w / 2, y + h, z - rz * w / 2], [x + rx * w / 2, y + h, z + rz * w / 2],
               [x + rx * w / 2, y, z + rz * w / 2], [x - rx * w / 2, y, z - rz * w / 2],
               A[kind], sh, F_ALPHATEST)


def clouds(scene, y=95.0, count=14, spread=260, seed=0, shade=None):
    rng = np.random.default_rng(seed)
    rect = scene.A['white']
    sh = np.array([250, 250, 252], np.uint8) if shade is None else shade
    for _ in range(count):
        cx = rng.uniform(-spread, spread)
        cz = rng.uniform(-spread, spread)
        w = rng.uniform(30, 70)
        d = rng.uniform(20, 46)
        hgt = 4.0
        scene.box([cx, y, cz], [w, hgt, d], rect, extra=1.05, tint=(1, 1, 1))


def character(scene, skin, pos, yaw=0.0, scale=1.0, pose=None, tint=None, arms=True,
              head_turn=0.0, lean=0.0, flags=0, legs=True):
    """Draw a Minecraft-proportioned character rig.

    Units: 1 block = 16 skin pixels. Height 32px = 2 blocks.
    """
    A = scene.A
    R = A.skin_rects(skin)
    px, py, pz = pos
    u = scale / 16.0  # world units per skin pixel (scale=1 -> 2 blocks tall)
    pose = pose or {}
    Ry = rot_y(math.radians(yaw))
    Rx = rot_x(math.radians(lean))

    def place(local, extra_rot=None, pivot=None):
        p = np.array(local, float) * u
        if extra_rot is not None:
            pv = np.array(pivot, float) * u
            p = (p - pv) @ np.asarray(extra_rot).T + pv
        p = p @ Rx.T
        p = p @ Ry.T
        return [px + p[0], py + p[1], pz + p[2]]

    def addbox(center_local, size_px, faces, rotm=None, pivot=None, extra=1.0, skip=()):
        center = place(center_local, rotm, pivot)
        # build with rotated orientation: transform each face point
        sx, sy, sz = [v * u for v in size_px]
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        F = {
            'px': ([(hx, hy, hz), (hx, hy, -hz), (hx, -hy, -hz), (hx, -hy, hz)], (1, 0, 0)),
            'nx': ([(-hx, hy, -hz), (-hx, hy, hz), (-hx, -hy, hz), (-hx, -hy, -hz)], (-1, 0, 0)),
            'pz': ([(-hx, hy, hz), (hx, hy, hz), (hx, -hy, hz), (-hx, -hy, hz)], (0, 0, 1)),
            'nz': ([(hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, -hz), (hx, -hy, -hz)], (0, 0, -1)),
            'py': ([(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)], (0, 1, 0)),
            'ny': ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)], (0, -1, 0)),
        }
        for key, (pts, nrm) in F.items():
            if key in skip:
                continue
            P = np.array(pts, float)
            N = np.array(nrm, float)
            if rotm is not None:
                P = P @ np.asarray(rotm).T
                N = N @ np.asarray(rotm).T
            P = P @ Rx.T
            N = N @ Rx.T
            P = P @ Ry.T
            N = N @ Ry.T
            P = P + np.array(center, float)
            sh = scene.shade_for_normal(N, extra, tint)
            rect = faces.get(key) or faces.get('all') or faces.get('pz')
            scene.quad(P[0], P[1], P[2], P[3], rect, sh, flags)

    # body
    body_faces = {'px': R.get('body_side', R['body_front']), 'nx': R.get('body_side', R['body_front']),
                  'pz': R['body_front'], 'nz': R['body_back'], 'py': R.get('body_top', R['body_front']),
                  'ny': R['body_front']}
    addbox([0, 18, 0], [8, 12, 4], body_faces)
    # head
    head_yaw_m = rot_y(math.radians(head_turn))
    addbox([0, 28, 0], [8, 8, 8],
           {'all': R['head_side'], 'pz': R['head_front'], 'nz': R['head_back'],
            'py': R['head_top'], 'ny': R['head_top']},
           rotm=head_yaw_m, pivot=[0, 24, 0])
    # arms
    al = pose.get('arm_l', 0.0); ar = pose.get('arm_r', 0.0)
    asl = pose.get('arm_l_side', 0.0); asr = pose.get('arm_r_side', 0.0)
    if arms:
        arm_faces = {'all': R['arm_side'], 'pz': R['arm_front'], 'nz': R['arm_back'], 'py': R['arm_top']}
        ml = rot_z(asl) @ rot_x(al)
        mr = rot_z(-asr) @ rot_x(ar)
        addbox([-6, 18, 0], [4, 12, 4], arm_faces, rotm=ml, pivot=[-6, 24, 0])
        addbox([6, 18, 0], [4, 12, 4], arm_faces, rotm=mr, pivot=[6, 24, 0])
    if legs:
        leg_faces = {'all': R['leg_side'], 'pz': R['leg_front'], 'nz': R['leg_back'], 'py': R['leg_top']}
        ll = pose.get('leg_l', 0.0); lr = pose.get('leg_r', 0.0)
        addbox([-2, 6, 0], [4, 12, 4], leg_faces, rotm=rot_x(ll), pivot=[-2, 12, 0])
        addbox([2, 6, 0], [4, 12, 4], leg_faces, rotm=rot_x(lr), pivot=[2, 12, 0])
    return dict(x=px, y=py, z=pz, yaw=yaw)


def held_item(scene, skin, hand='r', item='sword_diamond', pos=None, yaw=0.0, scale=1.0,
              raise_=0.0, tint=None):
    """Draw an item sprite in a character's hand (as a flat quad, MC style)."""
    A = scene.A
    if pos is None:
        return
    px, py, pz = pos
    u = scale
    yawr = math.radians(yaw)
    rect = A[item]
    w, h = 0.65 * u, 0.65 * u
    dx, dz = math.cos(yawr), -math.sin(yawr)
    base = np.array([px, py, pz])
    ax = np.array([dx, 0, dz]) * w
    ay = np.array([0, 1, 0]) * h
    rot = rot_z(math.radians(-25 + raise_))
    quad = []
    for (a, b) in [(-1, 1), (1, 1), (1, -1), (-1, -1)]:
        v = base + ax * (a * .5) + ay * (b * .5)
        quad.append(v)
    P = np.array(quad)
    # rotate around hand centre
    P = (P - base) @ rot.T + base
    sh = np.array([225, 225, 225], np.uint8) if tint is None else np.clip(np.array(tint) * 225, 0, 255).astype(np.uint8)
    scene.quad(P[0], P[1], P[2], P[3], rect, sh, F_ALPHATEST)
