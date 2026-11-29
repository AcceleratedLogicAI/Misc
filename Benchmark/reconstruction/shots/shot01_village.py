"""Shot 1 (frames 0-350): cinematic village square, players gather and fight."""
import math
import numpy as np
from engine.shotbase import ShotBase, screen_to_ground, screen_dir_yaw
from engine.world import World, standard_blocks, make_env, blocky_clouds, add_color_block, Camera
from engine.character import player_boxes, sword_factory, walk_pose, Boxes, rot_x, rot_z, rot_y
from engine import skins as S
from engine import post as P
from engine import textures as T
from engine.textures import hexc

CX = 64.0  # camera x


def lerp(a, b, u):
    return a + (b - a) * u


def track(keys, f):
    """keys: list of (frame, value(s)) -> linear interpolation."""
    if f <= keys[0][0]:
        return np.asarray(keys[0][1], float)
    for (f0, v0), (f1, v1) in zip(keys[:-1], keys[1:]):
        if f0 <= f <= f1:
            u = (f - f0) / max(f1 - f0, 1e-9)
            u = u * u * (3 - 2 * u)
            return np.asarray(v0, float) * (1 - u) + np.asarray(v1, float) * u
    return np.asarray(keys[-1][1], float)


class Shot(ShotBase):
    start, end = 0, 351

    def build(self):
        w = World(160, 64, 200)
        self.world = w
        pal = {
            'grass_top': '#86c23a', 'tall_grass': '#9ccc3c', 'oak_leaves': '#6d8f3a', 'oak_log': '#6a4632',
            'oak_log_dark': '#4c3022', 'stone_bricks': '#c0a597', 'cobble': '#b39a8c', 'blue_stone': '#4a5a8a',
            'brick': '#a04a36', 'oak_planks': '#8e5536', 'oak_planks_dark': '#5e3522', 'quartz': '#e9d9cc',
            'moss': '#7d9a2c',
        }
        standard_blocks(w, pal)
        L = w.lib
        # ground tiles (cinematic: big flat tiles of grass + orange dirt)
        L.add_tex('dirt_o', T.palette_tex([hexc('#c8562a'), hexc('#a8432a'), hexc('#d86a32'), hexc('#8e3a2c')], [0.35, 0.3, 0.2, 0.15], seed=41, cluster=2))
        L.add_block('dirt_o', 1, 'dirt_o')
        L.add_tex('grass_flat', T.noise_tex(hexc('#7fbf35'), 0.05, 42))
        L.add_block('grass_flat', 1, 'grass_flat')
        L.add_tex('dirt_r', T.palette_tex([hexc('#9a4a3c'), hexc('#7e3a30'), hexc('#b0604a')], seed=43, cluster=2))
        L.add_block('dirt_r', 1, 'dirt_r')
        add_color_block(w, 'bush1', '#7e9a2a', 0.12, 44, blotch=0.06)
        add_color_block(w, 'bush2', '#5c7f2a', 0.12, 45, blotch=0.06)
        add_color_block(w, 'bush3', '#3f6a2e', 0.10, 46, blotch=0.06)
        add_color_block(w, 'canopy1', '#7a9440', 0.06, 47)
        add_color_block(w, 'canopy2', '#556f2c', 0.06, 48)
        add_color_block(w, 'canopy3', '#9aa64a', 0.06, 49)
        add_color_block(w, 'castle', '#d8c3b4', 0.04, 50)
        add_color_block(w, 'castle_win', '#b0705a', 0.04, 51)
        add_color_block(w, 'tower', '#e3c9b6', 0.04, 52)
        add_color_block(w, 'darkwood', '#3a2420', 0.06, 53)
        add_color_block(w, 'red_tile', '#a8503a', 0.08, 54)
        add_color_block(w, 'pale_tree', '#e0dca0', 0.08, 55, kind=1)
        add_color_block(w, 'blue_stone2', '#3a4a7a', 0.10, 56)
        L.add_tex('gravel_block', T.palette_tex([hexc('#c9b6a6'), hexc('#9c8274'), hexc('#7c6458')], [0.45, 0.35, 0.2], seed=57, cluster=2))
        L.add_block('gravel_block', 1, 'gravel_block')

        rng = np.random.default_rng(11)
        # ground y 0..2 (top surface y=2)
        G = 2
        for x in range(0, 160, 2):
            for z in range(0, 200, 2):
                r = rng.random()
                b = 'grass_flat' if r < 0.45 else ('dirt_o' if r < 0.85 else 'dirt_r')
                w.fill(x, x + 2, 0, G, z, z + 2, b)
        # low wall / bushes row behind players
        zw = 22
        for x in range(30, 120):
            h = 1 + int(rng.random() < 0.25)
            b = ['bush1', 'bush2', 'bush3', 'gravel_block', 'blue_stone2'][rng.choice(5, p=[0.3, 0.25, 0.15, 0.2, 0.1])]
            w.fill(x, x + 1, G, G + h, zw, zw + 2, b)
        # occasional tall grass
        for _ in range(70):
            x, z = rng.integers(30, 120), rng.integers(18, 40)
            if w.get(x, G, z) == 0 and not (56 < x < 72 and 14 < z < 22):
                w.set(x, G, z, 'tall_grass')
        # stylised trees (layered canopies)
        def tree(x, z, h, scale=1.0, kinds=('canopy1', 'canopy2')):
            layers = [(h - 6, max(1, round(3 * scale)), 2), (h - 4, max(1, round(4 * scale)), 2), (h - 2, max(1, round(3 * scale)), 2), (h, max(1, round(2 * scale)), 2), (h + 2, max(1, round(1 * scale)), 2)]
            for (dy, hw, th) in layers:
                b = kinds[(dy // 2) % len(kinds)]
                w.fill(x - hw, x + hw + 1, G + dy, G + dy + th, z - hw, z + hw + 1, b)
            w.fill(x, x + 1, G, G + h, z, z + 1, 'oak_log')
        tree(67, 40, 30, 0.8)
        tree(74, 44, 15, 0.8, ('canopy1', 'canopy3'))
        tree(80, 40, 12, 0.7)
        tree(90, 48, 13, 0.9, ('canopy2', 'canopy1'))
        tree(99, 44, 10, 0.8)
        tree(60, 50, 18, 0.8, ('canopy3', 'canopy1'))
        tree(84, 62, 22, 1.0, ('canopy1', 'canopy3'))
        tree(108, 56, 15, 0.9)
        tree(118, 50, 13, 0.9, ('canopy2', 'canopy1'))
        tree(77, 70, 20, 0.9)
        # building on the right of frame (x < CX)
        bz0 = 25
        w.fill(40, 62, G, G + 34, bz0, bz0 + 14, 'stone_bricks')      # tower body
        w.fill(57, 62, G, G + 34, bz0 - 1, bz0, 'quartz')             # lit corner
        w.fill(53, 57, G, G + 40, bz0 - 2, bz0, 'darkwood')           # dark column
        w.fill(48, 53, G, G + 40, bz0 - 1, bz0, 'blue_stone')         # blue wall
        w.fill(46, 48, G, G + 40, bz0 - 2, bz0, 'darkwood')
        w.fill(52, 62, G + 13, G + 14, bz0 - 3, bz0, 'oak_planks')    # balcony floor
        w.fill(52, 62, G + 14, G + 15, bz0 - 3, bz0 - 2, 'darkwood')  # railing
        w.fill(55, 62, G + 17, G + 18, bz0 - 2, bz0, 'oak_planks')
        w.fill(40, 47, G + 15, G + 17, bz0 - 3, bz0 - 1, 'brick')     # flower box
        for xx in range(41, 47, 2):
            w.set(xx, G + 17, bz0 - 2, 'oak_leaves'); w.set(xx, G + 18, bz0 - 2, 'oak_leaves')
        w.fill(40, 46, G, G + 13, bz0 - 1, bz0, 'darkwood')           # dark doorway
        w.fill(40, 46, G + 12, G + 13, bz0 - 3, bz0 - 1, 'oak_planks')
        # shift the facade 7 blocks further right in frame (towards -x)
        reg = w.W[38:63, G:, 18:42].copy()
        w.W[31:63, G:, 18:42] = 0
        dst = w.W[31:56, G:, 18:42]
        w.W[31:56, G:, 18:42] = np.where(reg > 0, reg, dst)
        # stone blocks right foreground
        w.fill(54, 57, G, G + 2, 14, 17, 'gravel_block')
        w.fill(53, 56, G, G + 1, 16, 19, 'gravel_block')
        # distant castle towers (left of frame, far)
        for (x, z, h, r) in [(112, 150, 40, 4), (96, 165, 46, 4), (124, 170, 30, 6)]:
            w.fill(x - r, x + r, G, G + h, z - r, z + r, 'castle')
            w.fill(x - r - 1, x + r + 1, G + h, G + h + 2, z - r - 1, z + r + 1, 'castle')
            for k in range(3):
                w.fill(x - 1, x + 1, G + h - 8 - 9 * k, G + h - 5 - 9 * k, z - r - 1, z - r, 'castle_win')
        w.fill(80, 140, G, G + 18, 150, 175, 'castle')
        w.fill(80, 140, G + 18, G + 22, 150, 175, 'red_tile')
        for (x, z) in [(104, 120), (98, 128), (118, 126), (90, 110)]:
            w.fill(x - 3, x + 4, G + 8, G + 18, z - 3, z + 4, 'pale_tree')
            w.fill(x, x + 1, G, G + 8, z, z + 1, 'oak_log')

        clouds = blocky_clouds(64, 0.42, seed=3, smooth=2)
        self.env = make_env(sun_dir=(0.55, 0.5, -0.45), sun_col=(1.15, 0.92, 0.70), amb=(0.62, 0.62, 0.70),
                            face=(1.0, 0.85, 0.75, 0.55), horizon='#c8d8d8', zenith='#3f9ccc', sky_exp=0.55,
                            fog=(0.012, '#d7c9b8', 12.0), clouds=clouds,
                            cloud_params=[95, 9.0, 10, 0, 0.95, 0.93, 0.94, 0.98, 0.15], shadows=0.55, ao=0.55)
        # skins
        b = self.bank
        self.sk = {
            'suit': b.register_skin('suit', S.skin_suit()),
            'clown': b.register_skin('clown', S.skin_checker_clown()),
            'purple': b.register_skin('purple', S.skin_purple_king(True)),
            'white': b.register_skin('white', S.skin_white_astronaut()),
            'hood': b.register_skin('hood', S.skin_red_hood()),
            'box': b.register_skin('box', S.skin_box_head()),
            'ninja': b.register_skin('ninja', S.skin_black_ninja()),
            'pink': b.register_skin('pink', S.skin_solid('#f0b8c0', head='#f4c6cc', face=True, eye='#7a2a3a', seed=7)),
        }
        self.blade = b.register_flat(T.noise_tex(hexc('#9a9a9e'), 0.15, 60))
        self.handle = b.register_flat(T.noise_tex(hexc('#5a3a22'), 0.1, 61))
        self.gold = b.register_flat(T.noise_tex(hexc('#c9a03a'), 0.1, 62))

    def camera(self, t, fi):
        # slow push-in / drift
        u = fi / 350.0
        pos = (CX + 0.0 - 0.4 * u, 3.35 + 0.05 * u, 11.3 + 0.6 * u)
        tgt = (CX - 0.6 - 0.3 * u, 3.6, 30.0)
        return pos, tgt, 40.0

    def place(self, fi, sx, sy, gy=2.0):
        pos, tgt, fov = self.camera(0, fi)
        p = screen_to_ground(pos, tgt, fov, sx, sy, gy)
        yaw0 = screen_dir_yaw(pos, tgt, fov, sx)
        return p, yaw0

    def entities(self, t, fi):
        B = Boxes()
        sk = self.sk
        sw = lambda L=11: sword_factory(self.blade, self.handle, self.handle, length=L)

        def put(name, keys, yaw_keys, pose, items=None, gy=2.0, lift=0.0, root_R=None, hidden=False):
            v = track(keys, fi)
            p, y0 = self.place(fi, v[0], v[1], gy)
            yo = float(track(yaw_keys, fi))
            B.extend(player_boxes(sk[name], (p[0], p[1] + lift, p[2]), yaw=y0 + yo, pose=pose, items=items, root_R=root_R))

        # suit guy walks toward camera, drifts left and leaves
        if fi < 95:
            put('suit', [(0, (0.405, 0.76)), (45, (0.37, 0.775)), (75, (0.22, 0.80)), (95, (0.05, 0.84))],
                [(0, 0.15), (45, 0.5), (95, 0.9)], walk_pose(fi * 0.17, 0.5))
        # clown on the right walking toward camera, leaves right
        if fi < 110:
            put('clown', [(0, (0.745, 0.76)), (60, (0.72, 0.755)), (80, (0.72, 0.75)), (110, (0.98, 0.80))],
                [(0, -0.2), (60, -0.2), (90, -1.2)], walk_pose(fi * 0.19 + 1, 0.5))
        # purple (crowned) jumps in from the left, settles centre-right, fights
        if fi >= 38:
            air = max(0.0, math.sin(min(max((fi - 38) / 22.0, 0), 1) * math.pi)) * 1.2
            pose = walk_pose(fi * 0.28, 0.8) if fi < 90 else walk_pose(fi * 0.06, 0.12)
            if 180 <= fi < 300:
                pose['arm_r'] = (1.1 + 0.7 * math.sin(fi * 0.35), 0.0)
            put('purple', [(38, (0.14, 0.86)), (60, (0.50, 0.72)), (80, (0.60, 0.705)), (95, (0.62, 0.70)), (230, (0.61, 0.70)), (300, (0.57, 0.71)), (351, (0.60, 0.71))],
                [(38, -1.2), (80, -0.6), (180, -0.7), (230, 0.9), (300, 0.6)], pose, items=[('arm_r', sw())], lift=air)
        # white astronaut: walks in from left, crouches centre, hurt (pink) and dies ~262
        if fi >= 50:
            if fi < 262:
                pose = walk_pose(fi * 0.22, 0.6) if fi < 88 else {'leg_r': 0.6, 'leg_l': -0.35, 'arm_r': (1.2 + 0.2 * math.sin(fi * 0.2), 0.15), 'arm_l': (0.5, 0.6), 'body_pitch': 0.3}
                name = 'pink' if 248 <= fi < 262 else 'white'
                put(name, [(50, (0.14, 0.78)), (75, (0.36, 0.72)), (90, (0.41, 0.72)), (262, (0.42, 0.725))],
                    [(50, -1.1), (90, -0.5), (262, -0.6)], pose, items=[('arm_r', sw(9))])
            else:
                Rr = rot_z(math.pi / 2)
                put('white', [(262, (0.47, 0.73)), (351, (0.47, 0.73))], [(262, 1.6)], {'arm_r': (0.3, 0), 'arm_l': (0.2, 0)}, root_R=Rr, lift=0.25)
        # red hood: enters left foreground ~145, stands facing the fight
        if fi >= 142:
            pose = walk_pose(fi * 0.2, 0.35) if fi < 168 else {'arm_r': (0.35 + 0.15 * math.sin(fi * 0.05), 0.2), 'arm_l': (0.1, 0.12)}
            if fi > 282:
                pose['arm_r'] = (1.45, -0.25)
            put('hood', [(142, (-0.08, 0.92)), (168, (0.11, 0.885)), (351, (0.115, 0.885))],
                [(142, 2.6), (351, 2.7)], pose, items=[('arm_r', sw(12))])
        # box head on the right stone block
        if fi >= 158:
            pose = {'arm_r': (1.25 + 0.15 * math.sin(fi * 0.1), 0.0), 'arm_l': (0.2, 0.0)}
            put('box', [(158, (1.05, 0.66)), (180, (0.84, 0.655)), (351, (0.835, 0.655))], [(158, -2.2), (351, -2.4)],
                pose, items=[('arm_r', sw(12))], gy=2.5)
        # black ninja behind the purple one
        if fi >= 185:
            pose = walk_pose(fi * 0.2, 0.45)
            put('ninja', [(185, (0.80, 0.63)), (210, (0.70, 0.655)), (300, (0.66, 0.66)), (351, (0.64, 0.665))],
                [(185, -0.8), (300, -0.4)], pose, items=[('arm_r', sw(9))])
        return B

    def postfx(self, img, dep, t, fi):
        img = P.dof(img, dep, focus=8.0, strength=10.0, max_sigma=3.5, near_strength=6.0)
        img = P.bloom(img, 0.75, 14, 0.35)
        img = P.grade(img, exposure=1.0, contrast=1.08, saturation=1.25)
        img = P.tonemap(img, 1.25)
        img = P.vignette(img, 0.18)
        return img
