"""Voxel worlds + blocky characters used by the reconstruction shots.

Everything is generated procedurally: terrain (value noise), trees, houses,
castle walls, towers, arches, props and the character rigs.
"""
import numpy as np

from blocks import TEX_INDEX, build_atlas, clouds
from skins import all_character_tiles, character_tiles, CHARACTERS
import render as R

# ---------------------------------------------------------------------------
# atlas with block + skin tiles
# ---------------------------------------------------------------------------
EXTRA = all_character_tiles() + [("clouds", clouds)]
ATLAS, MIPS = build_atlas(EXTRA)


def T(name):
    return TEX_INDEX[name]


# ---------------------------------------------------------------------------
# block table
# ---------------------------------------------------------------------------
BLOCK_SPECS = []  # (name, {face: texname}, solid, alpha, emit)


def _add(name, tex, solid=1, alpha=1.0, emit=0.0, faces=None):
    """tex: base texture name; faces: optional dict axis->tex name"""
    f = [tex] * 6
    if faces:
        for k, v in faces.items():
            f[k] = v
    BLOCK_SPECS.append((name, f, solid, alpha, emit))


_add('air', None, 0, 1.0, 0.0)
_add('grass', 'grass_side', faces={2: 'grass_top', 3: 'dirt'})
_add('dirt', 'dirt')
_add('stone', 'stone')
_add('cobble', 'cobblestone')
_add('stonebrick', 'stone_bricks')
_add('mossy', 'mossy_stone_bricks')
_add('oak_planks', 'oak_planks')
_add('spruce_planks', 'spruce_planks')
_add('dark_planks', 'dark_oak_planks')
_add('oak_log', 'oak_log', faces={2: 'oak_log_top', 3: 'oak_log_top'})
_add('spruce_log', 'spruce_log', faces={2: 'spruce_log_top', 3: 'spruce_log_top'})
_add('oak_leaves', 'oak_leaves')
_add('spruce_leaves', 'spruce_leaves')
_add('azalea', 'azalea')
_add('water', 'water', solid=0, alpha=0.82)
_add('snow', 'snow', faces={0: 'snow_side', 1: 'snow_side', 4: 'snow_side', 5: 'snow_side'})
_add('brick', 'brick')
_add('sand', 'sand')
_add('sandstone', 'sandstone')
_add('gravel', 'gravel')
_add('glass', 'glass', solid=0, alpha=0.92)
_add('path', 'dirt_path')
_add('darkstone', 'dark_stone')
_add('gold', 'gold_block')
_add('iron', 'iron_block')
_add('glowstone', 'glowstone', emit=0.85)
_add('hay', 'hay')
_add('quartz', 'quartz')
_add('wool_white', 'wool_white')
_add('wool_red', 'wool_red')
_add('wool_blue', 'wool_blue')
_add('wool_black', 'wool_black')
_add('wool_yellow', 'wool_yellow')
_add('wool_green', 'wool_green')
_add('terracotta', 'terracotta')

BID = {name: i for i, (name, *_rest) in enumerate(BLOCK_SPECS)}

NB = len(BLOCK_SPECS)
FACE_TEX = np.zeros((NB, 6), np.int32)
SOLID = np.zeros(NB, np.int32)
TEX_ALPHA = np.ones(NB, np.float32)
LIGHT_EMIT = np.zeros(NB, np.float32)
for i, (name, faces, solid, alpha, emit) in enumerate(BLOCK_SPECS):
    SOLID[i] = solid
    TEX_ALPHA[i] = alpha
    LIGHT_EMIT[i] = emit
    if name == 'air':
        continue
    for k in range(6):
        tname = faces[k]
        FACE_TEX[i, k] = T(tname)

# ---------------------------------------------------------------------------
# value noise
# ---------------------------------------------------------------------------


def value_noise(shape, freq, seed):
    rng = np.random.default_rng(seed)
    gh = int(freq) + 2
    gw = int(freq) + 2
    g = rng.random((gh, gw))
    ys = np.linspace(0, freq, shape[0], endpoint=False)
    xs = np.linspace(0, freq, shape[1], endpoint=False)
    y0 = ys.astype(int); x0 = xs.astype(int)
    fy = ys - y0; fx = xs - x0
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    v00 = g[np.ix_(y0, x0)]
    v01 = g[np.ix_(y0, x0 + 1)]
    v10 = g[np.ix_(y0 + 1, x0)]
    v11 = g[np.ix_(y0 + 1, x0 + 1)]
    a = v00 * (1 - fx)[None, :] + v01 * fx[None, :]
    b = v10 * (1 - fx)[None, :] + v11 * fx[None, :]
    return a * (1 - fy)[:, None] + b * fy[:, None]


def fbm(shape, seed, f0=3.0, octaves=4, gain=0.5):
    out = np.zeros(shape, np.float32)
    amp = 1.0
    tot = 0.0
    f = f0
    for o in range(octaves):
        out += amp * value_noise(shape, f, seed + o * 131)
        tot += amp
        amp *= gain
        f *= 2.0
    return out / tot


class World:
    def __init__(self, sx=160, sy=80, sz=160, sea=0):
        self.blocks = np.zeros((sx, sy, sz), np.uint8)
        self.sx, self.sy, self.sz = sx, sy, sz

    def set(self, x, y, z, b):
        if 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz:
            self.blocks[x, y, z] = BID[b] if isinstance(b, str) else b

    def get(self, x, y, z):
        if 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz:
            return int(self.blocks[x, y, z])
        return 0

    def box(self, x0, y0, z0, x1, y1, z1, b, hollow=False):
        for x in range(int(x0), int(x1) + 1):
            for y in range(int(y0), int(y1) + 1):
                for z in range(int(z0), int(z1) + 1):
                    if hollow and (x0 < x < x1 and y0 < y < y1 and z0 < z < z1):
                        continue
                    self.set(x, y, z, b)

    # ---------------- terrain ----------------
    def terrain(self, seed=1, base=18, amp=10, water_level=12, hilly=True):
        h = fbm((self.sx, self.sz), seed, f0=3.0, octaves=4)
        if hilly:
            h2 = fbm((self.sx, self.sz), seed + 77, f0=1.4, octaves=2)
            h = h * 0.65 + h2 * 0.35
        heights = (base + (h - 0.5) * 2 * amp).astype(int)
        self.heights = heights
        for x in range(self.sx):
            for z in range(self.sz):
                hh = int(heights[x, z])
                for y in range(0, hh):
                    if y == hh - 1:
                        b = 'grass' if hh >= water_level else 'sand'
                    elif y > hh - 4:
                        b = 'dirt'
                    else:
                        b = 'stone'
                    self.blocks[x, y, z] = BID[b]
                for y in range(hh, water_level):
                    self.blocks[x, y, z] = BID['water']
        return heights

    def flatten(self, cx, cz, radius, level, b='grass', falloff=6):
        for x in range(max(0, cx - radius - falloff), min(self.sx, cx + radius + falloff)):
            for z in range(max(0, cz - radius - falloff), min(self.sz, cz + radius + falloff)):
                d = max(abs(x - cx), abs(z - cz))
                if d <= radius:
                    t = 1.0
                elif d <= radius + falloff:
                    t = 1.0 - (d - radius) / falloff
                else:
                    continue
                hh = self.heights[x, z]
                target = int(round(level * t + hh * (1 - t)))
                for y in range(min(hh, target), max(hh, target)):
                    self.blocks[x, y, z] = 0
                for y in range(0, target):
                    if y == target - 1:
                        self.blocks[x, y, z] = BID[b]
                    elif y > target - 4:
                        self.blocks[x, y, z] = BID['dirt']
                    else:
                        self.blocks[x, y, z] = BID['stone']
                for y in range(target, 40):
                    self.blocks[x, y, z] = 0
                self.heights[x, z] = target

    # ---------------- vegetation ----------------
    def tree(self, x, z, kind='oak', height=6, radius=2, seed=0):
        y0 = int(self.heights[x, z]) if hasattr(self, 'heights') else 20
        if kind == 'spruce':
            for i in range(height):
                self.set(x, y0 + i, z, 'spruce_log')
            # conical layers
            layers = [(0, 1), (1, 2), (2, 2), (3, 3), (4, 3), (5, 2), (6, 1)]
            for i, (dy, r) in enumerate(layers):
                yy = y0 + max(1, height - 7) + i
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if abs(dx) + abs(dz) <= r + 1 and not (dx == 0 and dz == 0):
                            if self.get(x + dx, yy, z + dz) == 0 or True:
                                self.set(x + dx, yy, z + dz, 'spruce_leaves')
            self.set(x, y0 + height, z, 'spruce_leaves')
            self.set(x, y0 + height + 1, z, 'spruce_leaves')
        elif kind == 'big_spruce':
            for i in range(height):
                self.set(x, y0 + i, z, 'spruce_log')
            for i in range(0, height):
                yy = y0 + i
                if i < 2:
                    continue
                r = 1 + int((i - 2) * 0.55)
                if i > height - 4:
                    r = max(1, 2 - (i - (height - 4)))
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if dx * dx + dz * dz <= r * r + 1:
                            if not (dx == 0 and dz == 0):
                                self.set(x + dx, yy, z + dz, 'spruce_leaves')
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    self.set(x + dx, y0 + height, z + dz, 'spruce_leaves')
        else:
            for i in range(height):
                self.set(x, y0 + i, z, 'oak_log')
            for dy in range(-radius - 1, radius + 2):
                for dx in range(-radius - 1, radius + 2):
                    for dz in range(-radius - 1, radius + 2):
                        d = dx * dx + dz * dz + dy * dy * 1.6
                        if d <= (radius + 0.7) ** 2:
                            yy = y0 + height - 1 + dy
                            if self.get(x + dx, yy, z + dz) == 0:
                                self.set(x + dx, yy, z + dz, 'oak_leaves')

    def tall_grass(self, density=0.1, seed=5):
        rng = np.random.default_rng(seed)
        for x in range(self.sx):
            for z in range(self.sz):
                if rng.random() < density:
                    hh = int(self.heights[x, z])
                    if self.get(x, hh, z) == BID['grass'] and self.get(x, hh + 1, z) == 0:
                        self.set(x, hh + 1, z, 'azalea')

    # ---------------- structures ----------------
    def house(self, x0, z0, w, d, base_y, wall='oak_planks', wall2='stonebrick',
              roof='spruce_planks', floors=1, log='oak_log', windows=True):
        y0 = base_y
        hgt = 4 * floors
        # foundation
        for x in range(x0 - 1, x0 + w + 1):
            for z in range(z0 - 1, z0 + d + 1):
                self.set(x, y0 - 1, z, wall2)
        for f in range(floors):
            yy0 = y0 + f * 4
            # walls
            for x in range(x0, x0 + w):
                for z in range(z0, z0 + d):
                    edge = x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1)
                    if edge:
                        for y in range(yy0, yy0 + 4):
                            b = wall if (y - yy0) >= 1 else wall2
                            self.set(x, y, z, b)
            # corner posts + sill beam
            for y in range(yy0, yy0 + 4):
                for (cx, cz) in [(x0, z0), (x0 + w - 1, z0), (x0, z0 + d - 1), (x0 + w - 1, z0 + d - 1)]:
                    self.set(cx, y, cz, log)
            for x in range(x0, x0 + w):
                self.set(x, yy0, z0, log)
                self.set(x, yy0, z0 + d - 1, log)
            for z in range(z0, z0 + d):
                self.set(x0, yy0, z, log)
                self.set(x0 + w - 1, yy0, z, log)
            # windows on all 4 walls
            if windows:
                for z in range(z0 + 2, z0 + d - 2, 3):
                    self.set(x0, yy0 + 2, z, 'glass')
                    self.set(x0, yy0 + 3, z, 'glass')
                    self.set(x0 + w - 1, yy0 + 2, z, 'glass')
                    self.set(x0 + w - 1, yy0 + 3, z, 'glass')
                for x in range(x0 + 2, x0 + w - 2, 3):
                    self.set(x, yy0 + 2, z0, 'glass')
                    self.set(x, yy0 + 3, z0, 'glass')
                    self.set(x, yy0 + 2, z0 + d - 1, 'glass')
                    self.set(x, yy0 + 3, z0 + d - 1, 'glass')
            # interior glow
            if f == 0:
                self.set(x0 + w // 2, y0 + 3, z0 + d // 2, 'glowstone')
        # stepped gable roof along x
        yy = y0 + hgt
        for x in range(x0 - 1, x0 + w + 1):
            for z in range(z0 - 1, z0 + d + 1):
                self.set(x, yy, z, roof)
        steps = max(2, (w + 2) // 3)
        for i in range(1, steps + 1):
            yy = y0 + hgt + i
            inset = int(round(i * (w / 2.0) / steps))
            for x in range(x0 - 1 + inset, x0 + w + 1 - inset):
                for z in range(z0 - 1, z0 + d + 1):
                    self.set(x, yy, z, roof)
        # ridge
        for z in range(z0 - 2, z0 + d + 2):
            self.set(x0 + w // 2, y0 + hgt + steps, z, log)
        # door
        dx = x0 + w // 2
        for y in (1, 2):
            self.set(dx, y0 + y, z0 + d - 1, 0)
            self.set(dx + 1, y0 + y, z0 + d - 1, 0)
        self.set(dx - 1, y0 + 3, z0 + d - 1, log)
        self.set(dx + 2, y0 + 3, z0 + d - 1, log)

    def tower(self, cx, cz, r, y0, h, block='stonebrick'):
        for y in range(y0, y0 + h):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    d = dx * dx + dz * dz
                    if d <= r * r + 0.5:
                        if d >= (r - 1) * (r - 1):
                            self.set(cx + dx, y, cz + dz, block)
        # battlements
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                d = dx * dx + dz * dz
                if (r - 1) ** 2 <= d <= r * r + 0.5:
                    if (dx + dz) % 2 == 0:
                        self.set(cx + dx, y0 + h, cz + dz, block)
        for y in range(y0 + 4, y0 + h - 2, 5):
            self.set(cx, y, cz - r, 'darkstone')
            self.set(cx, y, cz + r, 'darkstone')

    def wall(self, x0, z0, x1, z1, y0, h=5, block='stonebrick', thick=1):
        n = max(abs(x1 - x0), abs(z1 - z0)) + 1
        for i in range(n):
            t = i / max(1, n - 1)
            x = int(round(x0 + (x1 - x0) * t))
            z = int(round(z0 + (z1 - z0) * t))
            for tt in range(thick):
                for y in range(y0, y0 + h):
                    self.set(x + (tt if abs(x1 - x0) < abs(z1 - z0) else 0), y,
                             z + (tt if abs(x1 - x0) >= abs(z1 - z0) else 0), block)
                if i % 3 == 0:
                    self.set(x, y0 + h, z, block)

    def pave(self, x0, z0, x1, z1, y, b='stonebrick'):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                self.set(x, y, z, b)
                for yy in range(y + 1, y + 6):
                    if self.get(x, yy, z) not in (BID['glass'],):
                        if self.get(x, yy, z) != 0:
                            break
                        self.blocks[x, yy, z] = 0

    def lantern(self, x, y, z):
        self.set(x, y, z, 'glowstone')


# ---------------------------------------------------------------------------
# characters
# ---------------------------------------------------------------------------

def _tt(name):
    return T(name)


def make_character(name, pos, yaw=0.0, scale=1.0, pose='stand', leg_swing=0.0, arm_swing=0.0):
    """Build an Entity for a character standing at pos (feet), facing yaw.

    yaw: 0 -> facing -Z, positive rotates toward +X.
    """
    hf = _tt(f'sk_{name}_head_f')
    hs = _tt(f'sk_{name}_head_s')
    ht = _tt(f'sk_{name}_head_t')
    bf = _tt(f'sk_{name}_body_f')
    bs = _tt(f'sk_{name}_body_s')
    ar = _tt(f'sk_{name}_arm')
    lg = _tt(f'sk_{name}_leg')

    s = scale
    cy = np.cos(yaw); sy = np.sin(yaw)

    def xf(local):
        x, y, z = local
        # rotate around Y (facing -Z at yaw 0)
        wx = x * cy + z * sy
        wz = -x * sy + z * cy
        return np.array([pos[0] + wx * s, pos[1] + y * s, pos[2] + wz * s])

    boxes = []

    def add(center_local, half, tex6):
        boxes.append(dict(c=xf(center_local), h=np.array(half, np.float64) * s, tex=np.array(tex6, np.int32)))

    # legs
    lsw = leg_swing
    add([-0.125, 0.375 - abs(lsw) * 0.02, lsw * 0.12], [0.125, 0.375, 0.125],
        [lg, lg, lg, lg, lg, lg])
    add([0.125, 0.375 - abs(lsw) * 0.02, -lsw * 0.12], [0.125, 0.375, 0.125],
        [lg, lg, lg, lg, lg, lg])
    # body
    add([0.0, 1.125, 0.0], [0.25, 0.375, 0.125], [bs, bs, bf, bs, bf, bs])
    # arms
    asw = arm_swing
    add([-0.375, 1.11, asw * 0.16], [0.125, 0.375, 0.125], [ar, ar, ar, ar, ar, ar])
    add([0.375, 1.11, -asw * 0.16], [0.125, 0.375, 0.125], [ar, ar, ar, ar, ar, ar])
    # head
    add([0.0, 1.75, 0.0], [0.25, 0.25, 0.25], [hs, hs, ht, ht, hf, hs])
    return R.Entity(boxes)


def make_character_armored(name, pos, yaw=0.0, scale=1.0, sword=True):
    e = make_character(name, pos, yaw, scale)
    return e


# ---------------------------------------------------------------------------
# scene environments
# ---------------------------------------------------------------------------

def build_env(world, **kw):
    env = dict(
        sun_dir=(0.45, 0.8, 0.3),
        sun_color=(0.95, 0.90, 0.80),
        amb_color=(0.42, 0.46, 0.58),
        sky_top=(0.30, 0.53, 0.94),
        sky_horizon=(0.74, 0.86, 0.99),
        fog_color=(0.74, 0.86, 0.99),
        fog_density=0.0035,
        cloud_alt=110.0,
        cloud_cover=0.5,
        exposure=1.0,
        saturation=1.04,
        bloom=0.22,
        vignette=0.14,
        mips=MIPS,
        cloud_scale=0.0022,
        seed=7,
    )
    env.update(kw)
    return R.Scene(world.blocks, FACE_TEX, SOLID, TEX_ALPHA, LIGHT_EMIT, **env)
