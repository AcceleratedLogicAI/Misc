"""World construction helpers + shot/camera framework."""
import math
import numpy as np
from . import textures as T
from .textures import hexc
from .character import EntityBank, Boxes
from .raytracer import render, look_basis


class World:
    def __init__(self, sx, sy, sz):
        self.W = np.zeros((sx, sy, sz), np.uint8)
        self.lib = T.TexLib()

    def fill(self, x0, x1, y0, y1, z0, z1, b):
        """Inclusive-exclusive box fill (clipped)."""
        if isinstance(b, str):
            b = self.lib[b]
        sx, sy, sz = self.W.shape
        x0, x1 = max(0, int(x0)), min(sx, int(x1))
        y0, y1 = max(0, int(y0)), min(sy, int(y1))
        z0, z1 = max(0, int(z0)), min(sz, int(z1))
        if x0 < x1 and y0 < y1 and z0 < z1:
            self.W[x0:x1, y0:y1, z0:z1] = b

    def set(self, x, y, z, b):
        if isinstance(b, str):
            b = self.lib[b]
        sx, sy, sz = self.W.shape
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            self.W[int(x), int(y), int(z)] = b

    def get(self, x, y, z):
        sx, sy, sz = self.W.shape
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            return self.W[int(x), int(y), int(z)]
        return 0

    def sphere(self, cx, cy, cz, r, b, prob=1.0, rng=None, only_air=True):
        rng = rng or np.random.default_rng(0)
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            for y in range(int(cy - r - 1), int(cy + r + 2)):
                for z in range(int(cz - r - 1), int(cz + r + 2)):
                    if (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= r * r and rng.random() < prob:
                        if not only_air or self.get(x, y, z) == 0:
                            self.set(x, y, z, b)

    # -------------------------------------------------- vegetation
    def oak(self, x, y, z, h=5, log='oak_log', leaf='oak_leaves', r=2, rng=None, tiers=None):
        rng = rng or np.random.default_rng(x * 31 + z)
        for k in range(h):
            self.set(x, y + k, z, log)
        top = y + h
        tiers = tiers or [(top - 2, r), (top - 1, r), (top, r - 1), (top + 1, max(r - 2, 1))]
        for (ty, tr) in tiers:
            for dx in range(-tr, tr + 1):
                for dz in range(-tr, tr + 1):
                    if abs(dx) == tr and abs(dz) == tr and rng.random() < 0.6:
                        continue
                    if self.get(x + dx, ty, z + dz) == 0:
                        self.set(x + dx, ty, z + dz, leaf)

    def layered_tree(self, x, y, z, h, layers, log='oak_log', leaf='oak_leaves'):
        """Stylised cinematic tree: list of (dy, half_width, thickness)."""
        for k in range(h):
            self.set(x, y + k, z, log)
        for (dy, hw, th) in layers:
            for yy in range(y + dy, y + dy + th):
                self.fill(x - hw, x + hw + 1, yy, yy + 1, z - hw, z + hw + 1, leaf)

    def spruce(self, x, y, z, h=10, log='spruce_log', leaf='spruce_leaves', rng=None, rmax=3):
        rng = rng or np.random.default_rng(x * 17 + z * 7)
        for k in range(h):
            self.set(x, y + k, z, log)
        top = y + h
        yy = top
        self.set(x, top, z, leaf)
        self.set(x, top + 1, z, leaf)
        r = 0
        layer = 0
        while yy > y + 2:
            rr = min(rmax, 1 + (layer // 2))
            if layer % 2 == 1:
                rr = max(1, rr - 1)
            for dx in range(-rr, rr + 1):
                for dz in range(-rr, rr + 1):
                    if abs(dx) + abs(dz) <= rr + (1 if rr > 1 else 0) and not (dx == 0 and dz == 0):
                        if self.get(x + dx, yy, z + dz) == 0:
                            self.set(x + dx, yy, z + dz, leaf)
            yy -= 1
            layer += 1


class Camera:
    """Keyframed camera.  keys: list of (t, pos(3), target(3), fov_deg)."""

    def __init__(self, keys, ease='smooth'):
        self.keys = keys
        self.ease = ease

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            k = ks[0]
            return np.array(k[1], float), np.array(k[2], float), k[3]
        if t >= ks[-1][0]:
            k = ks[-1]
            return np.array(k[1], float), np.array(k[2], float), k[3]
        for a, b in zip(ks[:-1], ks[1:]):
            if a[0] <= t <= b[0]:
                u = (t - a[0]) / (b[0] - a[0])
                if self.ease == 'smooth':
                    u = u * u * (3 - 2 * u)
                elif callable(self.ease):
                    u = self.ease(u)
                p = np.array(a[1]) * (1 - u) + np.array(b[1]) * u
                q = np.array(a[2]) * (1 - u) + np.array(b[2]) * u
                f = a[3] * (1 - u) + b[3] * u
                return p, q, f


def render_view(world_arrays, ents, cam_pos, cam_target, fov_deg, w, h, env, roll=0.0, basis=None):
    W, KIND, FACETEX, TEX, TINT = world_arrays
    EC, ER, EH, EF, ECOL = ents.arrays() if isinstance(ents, Boxes) else ents
    ETEX, ED = env['etex']
    if basis is None:
        basis = look_basis(cam_pos, cam_target, roll=roll)
    tanfov = math.tan(math.radians(fov_deg) / 2)
    img, dep = render(W, KIND, FACETEX, TEX, TINT, EC, ER, EH, EF, ETEX, ED, ECOL,
                      np.asarray(cam_pos, np.float64), basis, tanfov, w, h,
                      env['sun'], env['light'], env['sky'], env['clouds'], env['cloud_params'],
                      env.get('maxdist', 300.0), env['fog'], env.get('shadows', 0.6), env.get('ao', 0.5))
    return img, dep


def make_env(sun_dir=(0.4, 0.6, 0.3), sun_col=(1.0, 0.95, 0.85), amb=(0.45, 0.5, 0.6),
             face=(1.0, 0.8, 0.65, 0.5), horizon='#cfe3f0', zenith='#5ba0e0', sky_exp=0.6, sun_glow=0.0,
             fog=(0.0, '#cfe3f0', 0.0), clouds=None, cloud_params=None, shadows=0.6, ao=0.5, maxdist=300.0):
    s = np.asarray(sun_dir, float)
    s = s / np.linalg.norm(s)
    hz = hexc(horizon) if isinstance(horizon, str) else np.asarray(horizon, np.float32)
    zn = hexc(zenith) if isinstance(zenith, str) else np.asarray(zenith, np.float32)
    fc = hexc(fog[1]) if isinstance(fog[1], str) else np.asarray(fog[1], np.float32)
    env = {
        'sun': s.astype(np.float64),
        'light': np.array(list(sun_col) + list(amb) + list(face), np.float64),
        'sky': np.array(list(hz) + list(zn) + list(s) + [sun_glow, sky_exp], np.float64),
        'fog': np.array([fog[0]] + list(fc) + [fog[2]], np.float64),
        'clouds': clouds if clouds is not None else np.zeros((4, 4), np.float64),
        'cloud_params': np.array(cloud_params if cloud_params is not None else [0] * 9, np.float64),
        'shadows': float(shadows), 'ao': float(ao), 'maxdist': float(maxdist),
    }
    return env


def blocky_clouds(n=64, density=0.45, seed=0, smooth=2):
    rng = np.random.default_rng(seed)
    a = rng.random((n // smooth, n // smooth))
    a = np.kron(a, np.ones((smooth, smooth)))
    # cheap blur for clumping
    b = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return (b > (1 - density) * 0.8 + 0.1).astype(np.float64)


def standard_blocks(world, pal=None):
    """Registers a standard set of procedural block textures; pal overrides colours."""
    p = {
        'grass_top': '#6aa84f', 'dirt': '#8a5a3c', 'stone': '#8a8a8a', 'cobble': '#7c7c7c',
        'oak_log': '#6b4f33', 'oak_log_dark': '#4a3624', 'oak_ring': '#b08a58', 'oak_planks': '#b08a58',
        'oak_planks_dark': '#7e6038', 'oak_leaves': '#4f8a2f', 'spruce_log': '#3e2c1b', 'spruce_log_dark': '#2a1d12',
        'spruce_leaves': '#2f5a2f', 'spruce_planks': '#6e4f30', 'spruce_planks_dark': '#4a3420',
        'sand': '#dbcf9a', 'gravel': '#857f7a', 'path': '#9a7a45', 'stone_bricks': '#7d7d7d', 'quartz': '#ebe6dd',
        'brick': '#9a4a3a', 'brick_mortar': '#a59a8f', 'tall_grass': '#6db544', 'water': '#3b62c9', 'white': '#f0f0f0',
        'terracotta': '#a35a3e', 'deepslate': '#4a4a52', 'blue_stone': '#4f5f86', 'moss': '#6a7d2f',
        'coarse_dirt': '#7a5a3e', 'snow': '#f2f6f8', 'wheat': '#d8b44a', 'glass_pane': '#c9e3ef', 'glass_frame': '#6b4f33',
        'smooth_stone': '#a7a7a7', 'andesite': '#8a8a8c', 'roof': '#4b3a33',
    }
    if pal:
        p.update(pal)
    L = world.lib
    c = lambda k: hexc(p[k])
    L.add_tex('grass_top', T.noise_tex(c('grass_top'), 0.10, 1, blotch=0.04))
    gs = T.noise_tex(c('dirt'), 0.10, 2)
    gs[:3, :, :3] = T.noise_tex(c('grass_top'), 0.1, 3)[:3, :, :3]
    rng = np.random.default_rng(4)
    for x in range(16):
        k = rng.integers(3, 6)
        gs[3:k, x, :3] = c('grass_top') * 0.9
    L.add_tex('grass_side', gs)
    L.add_tex('dirt', T.noise_tex(c('dirt'), 0.12, 5, blotch=0.05))
    L.add_tex('stone', T.noise_tex(c('stone'), 0.08, 6, blotch=0.06))
    L.add_tex('cobble', T.cobble(c('cobble'), 7))
    L.add_tex('oak_log', T.log_side(c('oak_log'), c('oak_log_dark'), 8))
    L.add_tex('oak_log_top', T.log_top(c('oak_ring'), c('oak_log'), 9))
    L.add_tex('oak_planks', T.planks(c('oak_planks'), c('oak_planks_dark'), 10))
    L.add_tex('oak_leaves', T.leaves(c('oak_leaves'), 11))
    L.add_tex('spruce_log', T.log_side(c('spruce_log'), c('spruce_log_dark'), 12))
    L.add_tex('spruce_log_top', T.log_top(c('spruce_planks'), c('spruce_log'), 13))
    L.add_tex('spruce_leaves', T.leaves(c('spruce_leaves'), 14, hole=0.22))
    L.add_tex('spruce_planks', T.planks(c('spruce_planks'), c('spruce_planks_dark'), 15))
    L.add_tex('sand', T.noise_tex(c('sand'), 0.05, 16))
    L.add_tex('gravel', T.palette_tex([c('gravel'), c('gravel') * 0.75, c('gravel') * 1.2], seed=17))
    L.add_tex('path', T.noise_tex(c('path'), 0.08, 18))
    L.add_tex('stone_bricks', T.stone_bricks(c('stone_bricks'), 19))
    L.add_tex('quartz', T.noise_tex(c('quartz'), 0.02, 20))
    L.add_tex('brick', T.bricks(c('brick'), c('brick_mortar'), 21))
    L.add_tex('tall_grass', T.cross_grass(c('tall_grass'), 22))
    L.add_tex('water', T.noise_tex(c('water'), 0.05, 23))
    L.add_tex('terracotta', T.noise_tex(c('terracotta'), 0.05, 24))
    L.add_tex('deepslate', T.noise_tex(c('deepslate'), 0.08, 25))
    L.add_tex('blue_stone', T.bricks(c('blue_stone'), c('blue_stone') * 0.7, 26, 8, 4))
    L.add_tex('moss', T.noise_tex(c('moss'), 0.15, 27, blotch=0.08))
    L.add_tex('coarse_dirt', T.palette_tex([c('coarse_dirt'), c('coarse_dirt') * 0.8, c('coarse_dirt') * 1.15], seed=28))
    L.add_tex('snow', T.noise_tex(c('snow'), 0.02, 29))
    L.add_tex('wheat', T.cross_grass(c('wheat'), 30, density=0.8, height=0.9))
    L.add_tex('glass', T.glass(c('glass_frame'), c('glass_pane')))
    L.add_tex('smooth_stone', T.noise_tex(c('smooth_stone'), 0.03, 31))
    L.add_tex('andesite', T.noise_tex(c('andesite'), 0.1, 32))
    L.add_tex('roof', T.planks(c('roof'), c('roof') * 0.7, 33))
    L.add_tex('white', T.noise_tex(c('white'), 0.02, 34))
    L.add_tex('flower_y', T.flower(c('tall_grass') * 0.8, hexc('#f2d02a')))
    L.add_tex('flower_r', T.flower(c('tall_grass') * 0.8, hexc('#d8302a')))

    L.add_block('grass', 1, 'grass_top', 'grass_side', 'dirt')
    for n in ['dirt', 'stone', 'cobble', 'sand', 'gravel', 'path', 'stone_bricks', 'quartz', 'brick', 'terracotta',
              'deepslate', 'blue_stone', 'moss', 'coarse_dirt', 'snow', 'glass', 'smooth_stone', 'andesite', 'roof',
              'white', 'oak_planks', 'spruce_planks', 'water']:
        L.add_block(n, 1, n)
    L.add_block('oak_log', 1, 'oak_log_top', 'oak_log', 'oak_log_top')
    L.add_block('spruce_log', 1, 'spruce_log_top', 'spruce_log', 'spruce_log_top')
    L.add_block('oak_leaves', 2, 'oak_leaves')
    L.add_block('spruce_leaves', 2, 'spruce_leaves')
    L.add_block('tall_grass', 3, 'tall_grass')
    L.add_block('wheat', 3, 'wheat')
    L.add_block('flower_y', 3, 'flower_y')
    L.add_block('flower_r', 3, 'flower_r')
    L.add_block('stone_slab', 4, 'smooth_stone')
    L.add_block('stone_brick_slab', 4, 'stone_bricks')
    return p


def add_color_block(world, name, color, var=0.06, seed=0, kind=1, blotch=0.0):
    t = T.noise_tex(hexc(color) if isinstance(color, str) else color, var, seed, blotch=blotch)
    world.lib.add_tex(name, t)
    return world.lib.add_block(name, kind, name)
