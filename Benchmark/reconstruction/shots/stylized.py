"""Stylised ("cinematic render") shots of the intro montage, frames 351-746."""
import math
import numpy as np
from engine.shotbase import ShotBase, screen_to_ground, screen_dir_yaw
from engine.world import World, standard_blocks, make_env, blocky_clouds, add_color_block
from engine.character import player_boxes, sword_factory, walk_pose, Boxes, rot_x, rot_y, rot_z
from engine import skins as S
from engine import post as P
from engine import textures as T
from engine.textures import hexc
from .shot01_village import track

G = 2
PAL = {
    'grass_top': '#86c23a', 'tall_grass': '#a8cc3c', 'oak_leaves': '#6d9a32', 'oak_log': '#7a5232',
    'oak_log_dark': '#553522', 'stone_bricks': '#a49a96', 'cobble': '#8e8a88', 'blue_stone': '#4a5a8a',
    'brick': '#b0603e', 'brick_mortar': '#c8a080', 'oak_planks': '#9a6238', 'oak_planks_dark': '#6a3e24',
    'quartz': '#efe6dc', 'path': '#d9b064', 'wheat': '#e2b84a', 'roof': '#4a3c3a', 'smooth_stone': '#cfc6bc',
    'spruce_planks': '#5e3c26', 'spruce_planks_dark': '#3e2618', 'sand': '#e0c48a',
}


class Stylized(ShotBase):
    fov = 40.0

    def common(self, w):
        standard_blocks(w, PAL)
        L = w.lib
        for i, (n, c, v) in enumerate([('canopy1', '#7aa034', 0.08), ('canopy2', '#567a2a', 0.08), ('canopy3', '#9ab040', 0.08),
                                       ('darkwood', '#3a2420', 0.06), ('castle', '#9aa0b4', 0.05), ('castle_roof', '#4c5a86', 0.06),
                                       ('teal', '#2f7f86', 0.08), ('teal_dark', '#1f5a62', 0.08), ('sandstone', '#d8b884', 0.05),
                                       ('paper', '#f4efe4', 0.02), ('slate', '#3e3a40', 0.06), ('gold_block', '#e8c040', 0.05),
                                       ('void', '#140c0a', 0.02), ('hay', '#d8a840', 0.10), ('chest', '#a8702e', 0.06)]):
            add_color_block(w, n, c, v, 200 + i)
        L.add_tex('cobweb', T.noise_tex(hexc('#f0f0f0'), 0.05, 230, alpha=0.35))
        L.add_block('cobweb', 3, 'cobweb')
        b = self.bank
        self.sk = {
            'suit': b.register_skin('suit', S.skin_suit()),
            'clown': b.register_skin('clown', S.skin_checker_clown()),
            'purple': b.register_skin('purple', S.skin_purple_king(False)),
            'purple_c': b.register_skin('purple_c', S.skin_purple_king(True)),
            'psuit': b.register_skin('psuit', S.skin_purple_suit(False)),
            'psuit_c': b.register_skin('psuit_c', S.skin_purple_suit(True)),
            'white_k': b.register_skin('white_k', S.skin_white_king()),
            'runner': b.register_skin('runner', S.skin_blue_runner()),
            'ninja': b.register_skin('ninja', S.skin_black_ninja()),
            'girl': b.register_skin('girl', S.skin_solid('#c03a5a', head='#e8b090', legs='#402a40', face=True, seed=9)),
        }
        self.blade = b.register_flat(T.noise_tex(hexc('#b0b0b6'), 0.12, 60))
        self.handle = b.register_flat(T.noise_tex(hexc('#5a3a22'), 0.1, 61))
        self.dia = b.register_flat(T.noise_tex(hexc('#4ae0d8'), 0.12, 63))
        self.axe = b.register_flat(T.noise_tex(hexc('#8a8a90'), 0.1, 64))

    def sword(self, L=11, diamond=False):
        return sword_factory(self.dia if diamond else self.blade, self.handle, self.handle, length=L)

    def tree(self, w, x, z, h, scale=1.0, kinds=('canopy1', 'canopy2'), base=G):
        layers = [(h - 6, max(1, round(3 * scale))), (h - 4, max(1, round(4 * scale))), (h - 2, max(1, round(3 * scale))),
                  (h, max(1, round(2 * scale))), (h + 2, max(1, round(1 * scale)))]
        for (dy, hw) in layers:
            b = kinds[(dy // 2) % len(kinds)]
            w.fill(x - hw, x + hw + 1, base + dy, base + dy + 2, z - hw, z + hw + 1, b)
        w.fill(x, x + 1, base, base + h, z, z + 1, 'oak_log')

    def env_sunny(self, fog_col='#e0d4c0', fog=0.010, horizon='#d0e0e0', zenith='#3f9ccc', clouds=True):
        cl = blocky_clouds(64, 0.42, seed=3, smooth=2) if clouds else None
        return make_env(sun_dir=(0.55, 0.55, -0.45), sun_col=(1.15, 0.92, 0.70), amb=(0.62, 0.62, 0.70),
                        face=(1.0, 0.85, 0.75, 0.55), horizon=horizon, zenith=zenith, sky_exp=0.55,
                        fog=(fog, fog_col, 12.0), clouds=cl,
                        cloud_params=[95, 9.0, 10, 0, 0.95, 0.93, 0.94, 0.98, 0.15] if clouds else None, shadows=0.55, ao=0.55)

    def place(self, fi, sx, sy, gy=G):
        pos, tgt, fov = self.camera(0, fi)[:3]
        p = screen_to_ground(pos, tgt, fov, sx, sy, gy)
        return p, screen_dir_yaw(pos, tgt, fov, sx)

    def put(self, B, fi, name, keys, yaw_keys, pose, items=None, gy=G, lift=0.0, root_R=None):
        v = track(keys, fi)
        p, y0 = self.place(fi, v[0], v[1], gy)
        yo = float(track(yaw_keys, fi))
        B.extend(player_boxes(self.sk[name], (p[0], p[1] + lift, p[2]), yaw=y0 + yo, pose=pose, items=items, root_R=root_R))

    def put_w(self, B, fi, name, keys, yaw_keys, pose, items=None, lift=0.0, root_R=None):
        v = track(keys, fi)
        pos = self.camera(0, fi)[0]
        y0 = math.atan2(pos[0] - v[0], pos[2] - v[1])
        yo = float(track(yaw_keys, fi))
        B.extend(player_boxes(self.sk[name], (v[0], G + lift, v[1]), yaw=y0 + yo, pose=pose, items=items, root_R=root_R))

    def postfx(self, img, dep, t, fi):
        img = P.dof(img, dep, focus=self.focus(fi), strength=10.0, max_sigma=3.5, near_strength=6.0)
        img = P.bloom(img, 0.75, 14, 0.35)
        img = P.grade(img, exposure=1.0, contrast=1.08, saturation=1.25)
        img = P.tonemap(img, 1.25)
        img = P.vignette(img, 0.18)
        return img

    def focus(self, fi):
        return 10.0


# ---------------------------------------------------------------------------------------------
class Path(Stylized):
    """351-476: sunny dirt path towards castle walls, a runner sprints at the camera; lightning."""
    start, end = 351, 477

    def build(self):
        w = World(128, 64, 140)
        self.world = w
        self.common(w)
        rng = np.random.default_rng(21)
        w.fill(0, 128, 0, G, 0, 140, 'grass')
        for x in range(0, 128, 2):
            for z in range(0, 140, 2):
                if rng.random() < 0.25:
                    w.fill(x, x + 2, G - 1, G, z, z + 2, 'canopy3')
        # path
        for z in range(0, 120):
            hw = 3 + int(z > 40)
            cx = 64 + int(round(2 * math.sin(z / 25)))
            w.fill(cx - hw, cx + hw, G - 1, G, z, z + 1, 'path')
        # vegetation along the path
        for _ in range(500):
            x, z = rng.integers(30, 100), rng.integers(4, 80)
            if abs(x - 64) > 4 and w.get(x, G, z) == 0:
                w.set(x, G, z, ['tall_grass', 'tall_grass', 'flower_y', 'wheat'][rng.integers(4)])
        # big log right foreground (screen right = smaller x)
        w.fill(56, 60, G, G + 26, 10, 14, 'oak_log')
        self.tree(w, 77, 18, 10, 1.2, ('canopy1', 'canopy3'))
        self.tree(w, 72, 32, 9, 1.0)
        self.tree(w, 84, 30, 12, 1.2, ('canopy2', 'canopy1'))
        self.tree(w, 50, 34, 10, 1.0, ('canopy3', 'canopy1'))
        self.tree(w, 46, 22, 13, 1.1)
        self.tree(w, 92, 48, 11, 1.0)
        for k in range(10):
            self.tree(w, int(rng.integers(30, 100)), int(rng.integers(45, 80)), int(rng.integers(8, 13)), 0.9,
                      ('canopy1', 'canopy2') if k % 2 else ('canopy3', 'canopy1'))
        # castle walls far away with towers
        w.fill(20, 110, G, G + 14, 96, 102, 'castle')
        for x in range(20, 110, 3):
            w.fill(x, x + 2, G + 14, G + 16, 96, 98, 'castle')
        for (x, h) in [(36, 24), (52, 20), (76, 22), (96, 26)]:
            w.fill(x - 3, x + 4, G, G + h, 94, 101, 'castle')
            for k in range(6):
                r = max(0, 4 - k)
                w.fill(x - r, x + r + 1, G + h + k, G + h + k + 1, 97 - r, 98 + r, 'castle_roof')
        w.fill(61, 67, G, G + 8, 95, 96, 'void')  # gate
        self.env = self.env_sunny()

    def camera(self, t, fi):
        u = (fi - 351) / 125.0
        pos = (64.3, 3.3, 3.0 + 1.5 * u)
        tgt = (63.8, 5.6, 60.0)
        return pos, tgt, 40.0

    def focus(self, fi):
        return float(track([(351, 25.0), (400, 14.0), (470, 5.0)], fi))

    def entities(self, t, fi):
        B = Boxes()
        ph = fi * 0.45
        # runner from the far end of the path to the camera
        self.put(B, fi, 'psuit', [(351, (0.50, 0.66)), (400, (0.50, 0.72)), (440, (0.52, 0.84)), (476, (0.52, 1.02))],
                 [(351, 0.0)], walk_pose(ph, 0.95), items=[('arm_r', self.sword(10))])
        # two small figures far behind
        self.put(B, fi, 'ninja', [(351, (0.47, 0.635)), (476, (0.44, 0.67))], [(351, 0.0)], walk_pose(ph + 1, 0.9))
        self.put(B, fi, 'runner', [(351, (0.55, 0.63)), (476, (0.58, 0.66))], [(351, 0.2)], walk_pose(ph + 2, 0.9))
        return B

    def postfx(self, img, dep, t, fi):
        img = super().postfx(img, dep, t, fi)
        if 446 <= fi <= 468:
            k = (fi - 446)
            flash = [0.9, 0.5, 0.2, 0.7, 0.35, 0.15][k % 6] * (1 - k / 26)
            img = np.clip(img * (1 + flash) + flash * 0.35, 0, 1)
            if k % 6 < 3:
                h, w = img.shape[:2]
                rng = np.random.default_rng(fi // 6)
                x = w * 0.62
                for y in range(0, int(h * 0.62), 3):
                    x += rng.normal(0, 3.5)
                    xi = int(x)
                    img[y:y + 3, max(0, xi - 2):xi + 2] = (0.95, 0.95, 1.0)
        return img


# ---------------------------------------------------------------------------------------------
class Porch(Stylized):
    """477-512: wooden porch with paper windows and a chest; the clown walks out of the door."""
    start, end = 477, 513

    def build(self):
        w = World(128, 48, 64)
        self.world = w
        self.common(w)
        w.fill(0, 128, 0, G, 0, 64, 'grass')
        w.fill(50, 80, G - 1, G, 0, 16, 'oak_planks')
        zf = 14
        w.fill(48, 82, G, G + 12, zf, zf + 1, 'spruce_planks')
        w.fill(62, 66, G, G + 5, zf, zf + 1, 'void')
        w.fill(60, 62, G, G + 12, zf - 1, zf, 'darkwood')
        w.fill(66, 68, G, G + 12, zf - 1, zf, 'darkwood')
        for x0 in (54, 69):
            w.fill(x0, x0 + 5, G + 1, G + 7, zf - 1, zf, 'paper')
            w.fill(x0 + 2, x0 + 3, G + 1, G + 7, zf - 1, zf, 'darkwood')
            w.fill(x0, x0 + 5, G + 4, G + 5, zf - 1, zf, 'darkwood')
        w.fill(48, 82, G + 7, G + 8, zf - 2, zf, 'darkwood')
        w.fill(48, 82, G + 12, G + 13, 0, zf + 1, 'spruce_planks')
        w.fill(72, 74, G, G + 12, 4, 6, 'oak_log')
        w.fill(54, 56, G, G + 12, 4, 6, 'oak_log')
        w.fill(69, 71, G, G + 1, 8, 10, 'chest')
        w.fill(56, 60, G, G + 1, 6, 7, 'oak_planks')
        self.env = self.env_sunny(clouds=False)

    def camera(self, t, fi):
        u = (fi - 477) / 35.0
        pos = (64.2, 4.3, 4.5 + 0.6 * u)
        tgt = (64.0, 3.9, 14.0)
        return pos, tgt, 50.0

    def focus(self, fi):
        return 6.0

    def entities(self, t, fi):
        B = Boxes()
        self.put_w(B, fi, 'clown', [(477, (64.0, 9.6)), (512, (63.7, 8.2))], [(477, 0.0)], walk_pose(fi * 0.2, 0.55))
        return B


# ---------------------------------------------------------------------------------------------
class House(Stylized):
    """513-562: dolly out from a Japanese-style house over a wheat garden (cobweb in foreground)."""
    start, end = 513, 563

    def build(self):
        w = World(128, 48, 80)
        self.world = w
        self.common(w)
        rng = np.random.default_rng(31)
        w.fill(0, 128, 0, G, 0, 80, 'grass')
        hx0, hx1, hz0, hz1 = 48, 82, 30, 44
        w.fill(hx0, hx1, G, G + 1, hz0 - 2, hz1, 'oak_planks')
        w.fill(hx0, hx1, G + 1, G + 8, hz0, hz1, 'paper')
        for x in range(hx0, hx1 + 1, 4):
            w.fill(x, x + 1, G + 1, G + 8, hz0 - 1, hz0, 'darkwood')
        w.fill(hx0, hx1, G + 4, G + 5, hz0 - 1, hz0, 'darkwood')
        w.fill(hx0, hx1, G + 8, G + 9, hz0 - 1, hz1, 'darkwood')
        w.fill(62, 67, G + 1, G + 6, hz0 - 1, hz0, 'void')
        for k in range(5):
            w.fill(hx0 - 3 + k, hx1 + 3 - k, G + 9 + k, G + 10 + k, hz0 - 3 + k, hz1 + 3 - k, 'slate')
        w.fill(hx0 + 6, hx1 - 6, G + 14, G + 18, hz0 + 4, hz1 - 4, 'paper')
        for k in range(4):
            w.fill(hx0 + 3 + k, hx1 - 3 - k, G + 18 + k, G + 19 + k, hz0 + 2 + k, hz1 - 2 - k, 'slate')
        for z in range(8, 26):
            for x in range(40, 90):
                if rng.random() < 0.8 and abs(x - 64) > 1:
                    w.set(x, G, z, 'wheat' if rng.random() < 0.7 else 'tall_grass')
        w.fill(63, 66, G - 1, G, 0, 30, 'path')
        for (x, z, h, s) in [(36, 30, 12, 1.2), (92, 32, 13, 1.3), (30, 44, 14, 1.2), (98, 46, 12, 1.1), (86, 18, 8, 0.9)]:
            self.tree(w, x, z, h, s, ('canopy1', 'canopy3'))
        for y in range(G + 1, G + 6):
            for z in range(13, 16):
                if rng.random() < 0.6:
                    w.set(60, y, z, 'cobweb')
        self.env = self.env_sunny()

    def camera(self, t, fi):
        u = (fi - 513) / 50.0
        uu = u * u * (3 - 2 * u)
        pos = (57.0 + 7.0 * uu, 4.5 + 3.5 * uu, 15.0 - 17.0 * uu)
        tgt = (69.0 - 5.0 * uu, 7.5 - 1.0 * uu, 36.0)
        return pos, tgt, 44.0

    def focus(self, fi):
        return float(track([(513, 12.0), (563, 26.0)], fi))

    def entities(self, t, fi):
        B = Boxes()
        z = 27.0 - 4.0 * (fi - 513) / 50.0
        B.extend(player_boxes(self.sk['clown'], (63.5, G, z), yaw=math.pi, pose=walk_pose(fi * 0.2, 0.45)))
        return B


# ---------------------------------------------------------------------------------------------
class Arch(Stylized):
    """563-606: teal arch, slime-faced runner with a diamond sword, floating sword."""
    start, end = 563, 607

    def build(self):
        w = World(128, 48, 64)
        self.world = w
        self.common(w)
        w.fill(0, 128, 0, G, 0, 64, 'smooth_stone')
        w.fill(70, 76, G, G + 16, 0, 40, 'teal')
        for y in range(G, G + 16, 3):
            w.fill(70, 71, y, y + 1, 0, 40, 'teal_dark')
        w.fill(70, 71, G, G + 9, 12, 18, 'void')
        w.fill(40, 76, G, G + 16, 40, 42, 'stone_bricks')
        w.fill(56, 62, G, G + 9, 40, 42, 'void')
        w.fill(48, 52, G, G + 16, 10, 30, 'teal')
        w.fill(59, 61, G, G + 2, 5, 7, 'stone_bricks')
        self.tree(w, 60, 50, 12, 1.0)
        self.env = self.env_sunny(clouds=True)

    def camera(self, t, fi):
        u = (fi - 563) / 44.0
        pos = (63.5, 3.4, 2.0 + 1.0 * u)
        tgt = (64.5, 4.8, 30.0)
        return pos, tgt, 44.0

    def focus(self, fi):
        return float(track([(563, 14.0), (606, 6.0)], fi))

    def entities(self, t, fi):
        B = Boxes()
        self.put(B, fi, 'runner', [(563, (0.44, 0.92)), (606, (0.36, 1.12))], [(563, -0.3)], walk_pose(fi * 0.4, 0.9),
                 items=[('arm_r', self.sword(11, True))])
        self.put(B, fi, 'girl', [(563, (0.12, 0.62)), (606, (0.10, 0.62))], [(563, 0.4)], walk_pose(fi * 0.2, 0.3))
        # floating diamond sword (slowly bobbing / spinning)
        pos, tgt, fov = self.camera(t, fi)
        p = screen_to_ground(pos, tgt, fov, 0.47, 0.25, 5.2)
        Rs = rot_y(fi * 0.05) @ rot_z(0.6)
        s = 1 / 16 * 2.2
        B.add(p, Rs, np.array([0.9, 6.0, 0.45]) * s * 1.6, [self.dia] * 6)
        B.add(p - Rs @ np.array([0, 7.2, 0]) * s * 1.6, Rs, np.array([2.5, 0.6, 0.6]) * s * 1.6, [self.handle] * 6)
        return B


# ---------------------------------------------------------------------------------------------
class Duel(Stylized):
    """607-745: brick archway, white king vs purple; the purple one wins and is crowned."""
    start, end = 607, 746

    def build(self):
        w = World(128, 48, 64)
        self.world = w
        self.common(w)
        w.fill(0, 128, 0, G, 0, 64, 'smooth_stone')
        for x in range(30, 100, 2):
            for z in range(0, 40, 2):
                if (x + z) % 4 == 0:
                    w.fill(x, x + 2, G - 1, G, z, z + 2, 'sandstone')
        zw = 14
        w.fill(30, 100, G, G + 16, zw, zw + 3, 'brick')
        w.fill(60, 67, G + 1, G + 7, zw, zw + 3, 'void')
        w.fill(30, 100, G, G + 1, zw - 1, zw, 'sandstone')
        for k in range(4):
            w.fill(57 + k, 70 - k, G + 9 + k, G + 10 + k, zw - 1, zw, 'sandstone')
        w.fill(70, 76, G, G + 4, zw - 4, zw, 'sandstone')
        for k in range(4):
            w.fill(70, 76, G + k, G + k + 1, zw - 4 - k, zw - 3 - k, 'sandstone')
        w.fill(46, 52, G, G + 5, zw - 3, zw, 'sandstone')
        w.fill(40, 46, G, G + 16, zw - 6, zw, 'teal')
        w.fill(80, 86, G, G + 16, zw - 6, zw, 'brick')
        self.env = self.env_sunny(clouds=True)

    def camera(self, t, fi):
        u = (fi - 607) / 139.0
        pos = (64.0 - 0.3 * u, 4.2, 2.0 + 0.4 * u)
        tgt = (63.8, 3.5, 12.0)
        return pos, tgt, 44.0

    def focus(self, fi):
        return 9.0

    def entities(self, t, fi):
        B = Boxes()
        fight = 615 <= fi < 705
        swing = 1.2 + 0.9 * math.sin(fi * 0.45) if fight else 0.3
        # white king (left): dies at 700
        if fi < 700:
            pose = walk_pose(fi * 0.25, 0.35) if not fight else {'arm_r': (swing, 0.1), 'arm_l': (0.4, 0.2), 'leg_r': 0.3, 'leg_l': -0.3}
            self.put_w(B, fi, 'white_k', [(607, (65.6, 6.3)), (650, (65.2, 6.3)), (700, (64.8, 6.2))], [(607, -1.1)], pose,
                     items=[('arm_r', self.sword(11))])
        elif fi < 726:
            self.put_w(B, fi, 'white_k', [(700, (65.0, 6.0)), (726, (65.1, 6.0))], [(700, -1.6)], {'arm_r': (0.2, 0)},
                     root_R=rot_z(math.pi / 2 * min(1, (fi - 700) / 8)), lift=0.25)
        # purple (right)
        crowned = fi >= 718
        pose = {'arm_r': (2.2 - swing * 0.8, 0.0), 'arm_l': (0.3, 0.1), 'leg_r': -0.3, 'leg_l': 0.4} if fight else walk_pose(fi * 0.15, 0.2)
        self.put_w(B, fi, 'psuit_c' if crowned else 'psuit', [(607, (62.6, 6.3)), (650, (63.1, 6.3)), (700, (63.4, 6.2)), (720, (63.4, 5.8)), (746, (63.4, 5.6))],
                 [(607, 1.2), (700, 1.0), (720, 0.0)], pose, items=[('arm_r', self.sword(11))])
        return B
