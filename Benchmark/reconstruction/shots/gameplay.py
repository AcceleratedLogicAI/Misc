"""Gameplay shots in the Hunger Games arena (Minecraft Java look, no DOF)."""
import math
import numpy as np
from engine.shotbase import ShotBase
from engine.character import Boxes, player_boxes, rot_x, rot_y, rot_z, walk_pose
from engine import skins as S
from engine import post as P
from engine import textures as T
from engine.textures import hexc
from engine.world import Camera
from engine.raytracer import look_basis
from . import hgworld as HW

_CACHE = {}


def get_world():
    if 'w' not in _CACHE:
        _CACHE['w'] = HW.build()
    return _CACHE['w']


C, G = HW.C, HW.G


def yawpitch_target(pos, yaw, pitch):
    """Minecraft-style yaw (deg, 0 = +z, 90 = -x) / pitch (deg, + = down) -> look target."""
    y = math.radians(yaw)
    p = math.radians(pitch)
    d = np.array([-math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)])
    return np.asarray(pos) + d


def interp_keys(keys, f):
    """keys: list of (frame, [values...]) with smoothstep interpolation."""
    if f <= keys[0][0]:
        return np.array(keys[0][1], float)
    for (f0, v0), (f1, v1) in zip(keys[:-1], keys[1:]):
        if f0 <= f <= f1:
            u = (f - f0) / max(1e-9, f1 - f0)
            u = u * u * (3 - 2 * u)
            return np.array(v0, float) * (1 - u) + np.array(v1, float) * u
    return np.array(keys[-1][1], float)


class GameplayShot(ShotBase):
    render_w = 960
    render_h = 540
    fov = 70.0
    hand = False

    def build(self):
        w, env, peds = get_world()
        self.world = w
        self.env = dict(env)
        self.peds = peds
        b = self.bank
        self.sk = {
            'clown': b.register_skin('clown', S.skin_checker_clown()),
            'steve1': b.register_skin('steve1', S.skin_steve_like('#2aa7b5', '#3a3aa2', seed=1)),
            'steve2': b.register_skin('steve2', S.skin_steve_like('#b5302a', '#2a2a2a', '#d7a888', '#d8c050', seed=2)),
            'steve3': b.register_skin('steve3', S.skin_steve_like('#333333', '#222244', '#c49070', '#111111', seed=3)),
            'steve4': b.register_skin('steve4', S.skin_steve_like('#6a2ab5', '#2a2a6a', '#e0b090', '#7a4a2a', seed=4)),
            'ninja': b.register_skin('ninja', S.skin_black_ninja()),
        }
        hand = np.zeros((16, 16, 4), np.float32)
        hand[..., :3] = T.checker(hexc('#1a2fd8'), hexc('#1428b0'), 4)[..., :3]
        hand[..., 3] = 1
        self.hand_tex = b.register_flat(hand)

    def pedestal_players(self, B, skip=None, t=0.0):
        names = ['steve1', 'steve2', 'steve3', 'steve4', 'ninja', 'clown']
        for k, (x, y, z, a) in enumerate(self.peds):
            if skip is not None and k == skip:
                continue
            yaw = math.atan2(C - x, C - z)
            B.extend(player_boxes(self.sk[names[k % len(names)]], (x, y, z), yaw=yaw,
                                  pose={'head_yaw': 0.3 * math.sin(t * 0.7 + k), 'arm_r': (0.05, 0.05), 'arm_l': (0.05, 0.05)}))

    def hand_boxes(self, pos, basis, swing=0.0, bob=0.0):
        """First-person right arm: a long box in camera space, lower right of the view."""
        B = Boxes()
        r, u, f = basis[0], basis[1], basis[2]
        # camera-space placement (right, up, forward)
        cx, cy, cz = 0.50 + 0.02 * math.sin(bob), -0.50 - 0.03 * abs(math.cos(bob)) - 0.25 * swing, 0.78
        centre = np.asarray(pos) + r * cx + u * cy + f * cz
        # arm axis: points forward-up-left in camera space
        ax = np.array([-0.30, 0.95, 0.55])
        ax /= np.linalg.norm(ax)
        A = r * ax[0] + u * ax[1] + f * ax[2]
        X = r * 0.95 + u * 0.3
        X = X - A * np.dot(X, A)
        X /= np.linalg.norm(X)
        Y = np.cross(A, X)
        R = np.stack([X, A, Y], axis=1)  # columns: local x, y(=arm length), z
        B.add(centre, R, np.array([0.12, 0.30, 0.12]), [self.hand_tex] * 6)
        return B

    def postfx(self, img, dep, t, fi):
        img = P.grade(img, exposure=1.0, contrast=1.0, saturation=1.0)
        img = np.clip(img, 0, 1)
        return img

    def nametag(self, img, fi, text, wpos, k=9.0):
        from overlay import hud as Hh
        from overlay.youtube import over
        pos, tgt, fov = self.camera(0, fi)[:3]
        b = look_basis(pos, tgt)
        p = np.asarray(wpos, float) - pos
        z = p @ b[2]
        if z > 0.3:
            tf = math.tan(math.radians(fov) / 2)
            sx = 0.5 + (p @ b[0]) / (z * tf * 16 / 9) / 2
            sy = 0.5 - (p @ b[1]) / (z * tf) / 2
            c = Hh.canvas()
            sc = max(2, int(round(k / z)))
            Hh.nametag(c, text, int(sx * 1920), int(sy * 1080), scale=sc, alpha=1.0)
            img = over(img, Hh.to_rgba8(c))
        return img


class Shot08(GameplayShot):
    """Statue: player 'Sword4000' on a pedestal, plaza behind (908-1003)."""
    start, end = 900, 1004
    fov = 62.0

    def camera(self, t, fi):
        x, y, z, a = self.peds[18]
        self._ped = (x, y, z, a)
        # camera outside the pedestal ring looking inwards past the statue
        d = np.array([C - x, 0, C - z])
        d /= np.linalg.norm(d)
        side = np.array([-d[2], 0, d[0]])
        u = (fi - 900) / 104.0
        pos = np.array([x, y, z]) - d * (5.0 - 0.4 * u) + side * (0.6 + 0.1 * u) + np.array([0, 0.6, 0])
        tgt = np.array([x, y, z]) + d * 12 + np.array([0, 3.2, 0]) + side * 0.3
        return pos, tgt, self.fov

    def entities(self, t, fi):
        B = Boxes()
        x, y, z, a = self.peds[18]
        yaw = math.atan2(x - C, z - C)  # facing outward (towards camera)
        B.extend(player_boxes(self.sk['clown'], (x, y, z), yaw=yaw, pose={'arm_r': (0.0, 0.0), 'arm_l': (0.0, 0.0)}))
        return B


def _shot08_render(self, fi):
    img = GameplayShot.render_frame(self, fi)
    x, y, z, a = self.peds[18]
    return self.nametag(img, fi, "Sword4000", (x, y + 2.3, z), k=14.0)


Shot08.render_frame = _shot08_render


class Shot09(GameplayShot):
    """Wide establishing view of the arena (1004-1137), ends with a whip pan."""
    start, end = 1004, 1141
    fov = 70.0

    def postfx(self, img, dep, t, fi):
        img = super().postfx(img, dep, t, fi)
        if fi >= 1136:
            img = P.motion_blur(img, 60.0 * (fi - 1135), 0.0, steps=10)
        return img

    def camera(self, t, fi):
        u = (fi - 1004) / 138.0
        a = math.radians(115 + 2.0 * u + (0.0 if fi < 1136 else 6.0 * (fi - 1135) ** 2))
        pos = np.array([C + 58 * math.cos(a), G + 8, C + 58 * math.sin(a)])
        tgt = np.array([C, G + 9.0, C])
        return pos, tgt, self.fov

    def entities(self, t, fi):
        B = Boxes()
        self.pedestal_players(B, t=t)
        return B


class Shot12(GameplayShot):
    """First person on the start pedestal: countdown (1294-1530)."""
    start, end = 1294, 1531
    fov = 72.0
    PED = 8

    def cam_state(self, fi):
        x, y, z, a = self.peds[self.PED]
        yaw0 = math.degrees(math.atan2(-(C - x), (C - z)))
        keys = [(1294, [-8, 2]), (1330, [-3, 3]), (1380, [2, 4]), (1420, [0, 5]), (1470, [-4, 4]), (1500, [2, 6]), (1531, [6, 8])]
        dy, pt = interp_keys(keys, fi)
        pos = np.array([x, y + 1.62, z])

        return pos, yaw0 + dy, pt

    def camera(self, t, fi):
        pos, yaw, pitch = self.cam_state(fi)
        return pos, yawpitch_target(pos, yaw, pitch), self.fov

    def entities(self, t, fi):
        B = Boxes()
        self.pedestal_players(B, skip=self.PED, t=t)
        pos, tgt, fov = self.camera(t, fi)
        B.extend(self.hand_boxes(pos, look_basis(pos, tgt)))
        return B


class Shot13(GameplayShot):
    """Running into the plaza (1531-1769)."""
    start, end = 1531, 1770
    fov = 74.0

    def path(self, fi):
        x, y, z, a = self.peds[Shot12.PED]
        d = np.array([C - x, C - z])
        d /= np.linalg.norm(d)
        side = np.array([-d[1], d[0]])
        p0 = np.array([x, z])
        # distance along the radial path / sideways offset / yaw offset / pitch
        keys = [(1531, [2, 0, 6, 8]), (1558, [6, 0.3, 4, 10]), (1590, [9.5, 0.8, -6, 14]), (1620, [12.0, 1.0, 10, 16]),
                (1645, [14.5, 0.5, -25, 12]), (1670, [17.0, -1.5, -40, 6]), (1700, [20, -4.0, -55, 4]),
                (1730, [22.5, -6.5, -65, 18]), (1769, [24.5, -8.0, -70, 14])]
        s, o, dy, pt = interp_keys(keys, fi)
        p = p0 + d * s + side * o
        yaw0 = math.degrees(math.atan2(-d[0], d[1]))
        bob = fi * 0.55
        eye = HW.G + 1.62 + 0.05 * abs(math.sin(bob))
        if s > 9.0:
            eye += 0.0
        return np.array([p[0], eye, p[1]]), yaw0 + dy, pt, bob

    def camera(self, t, fi):
        pos, yaw, pitch, bob = self.path(fi)
        return pos, yawpitch_target(pos, yaw, pitch), self.fov

    def entities(self, t, fi):
        B = Boxes()
        self.pedestal_players(B, skip=Shot12.PED, t=t)
        pos, yaw, pitch, bob = self.path(fi)
        tgt = yawpitch_target(pos, yaw, pitch)
        B.extend(self.hand_boxes(pos, look_basis(pos, tgt), bob=bob))
        return B


class Shot14(GameplayShot):
    """Chest opened inside the village building (1770-1806); world darkened by the GUI."""
    start, end = 1770, 1807
    fov = 74.0

    def camera(self, t, fi):
        pos = np.array([C - 7.5, G + 1.62, C + 11.5])
        tgt = yawpitch_target(pos, 160 + 2 * math.sin(fi * 0.05), 8)
        return pos, tgt, self.fov

    def entities(self, t, fi):
        B = Boxes()
        pos, tgt, fov = self.camera(t, fi)
        B.extend(self.hand_boxes(pos, look_basis(pos, tgt)))
        return B


class Shot10(GameplayShot):
    """Dark spruce forest: 'conexion' in diamond armour, orbiting camera (1141-1247)."""
    start, end = 1141, 1248
    fov = 70.0

    def build(self):
        super().build()
        self.sk['dia'] = self.bank.register_skin('dia', S.skin_diamond_armor())
        self.dsw = self.bank.register_flat(T.noise_tex(hexc('#4ae0d8'), 0.12, 63))
        self.hnd = self.bank.register_flat(T.noise_tex(hexc('#5a3a22'), 0.1, 61))
        e = dict(self.env)
        L = e['light'].copy()
        L[3:6] = (0.55, 0.64, 0.56)
        e['light'] = L
        f = e['fog'].copy()
        f[0] = 0.03
        f[1:4] = (0.16, 0.26, 0.22)
        f[4] = 4.0
        e['fog'] = f
        self.env = e
        # player position: in the forest north-east of the plaza
        self.ppos = None

    def find_spot(self):
        if self.ppos is None:
            Wd = self.world.W
            best = None
            for r in range(58, 80, 2):
                for k in range(36):
                    a = 2 * math.pi * k / 36
                    x, z = int(C + r * math.cos(a)), int(C + r * math.sin(a))
                    # count trunks around
                    reg = Wd[x - 6:x + 7, G:G + 3, z - 6:z + 7]
                    trunks = int((reg == self.world.lib['spruce_log']).sum())
                    free = Wd[x - 1:x + 2, G:G + 3, z - 1:z + 2].max() == 0 or Wd[x - 1:x + 2, G:G + 3, z - 1:z + 2].max() == self.world.lib['tall_grass']
                    if free and (best is None or trunks > best[0]):
                        best = (trunks, x, z)
            self.ppos = (best[1] + 0.5, best[2] + 0.5)
        return self.ppos

    def camera(self, t, fi):
        px, pz = self.find_spot()
        a = 0.6 + (fi - 1141) * 0.012
        r = 2.6 - 0.5 * (fi - 1141) / 107
        pos = np.array([px + r * math.cos(a), G + 2.6, pz + r * math.sin(a)])
        tgt = np.array([px, G + 1.3, pz])
        return pos, tgt, self.fov

    def entities(self, t, fi):
        B = Boxes()
        px, pz = self.find_spot()
        pos, tgt, fov = self.camera(t, fi)
        yaw = math.atan2(pos[0] - px, pos[2] - pz) + 0.5 * math.sin(fi * 0.05)
        pose = walk_pose(fi * 0.15, 0.25)
        pose['arm_r'] = (0.9 + 0.5 * max(0, math.sin(fi * 0.3)), 0.1)
        from engine.character import sword_factory
        B.extend(player_boxes(self.sk['dia'], (px, G, pz), yaw=yaw, pose=pose, items=[('arm_r', sword_factory(self.dsw, self.hnd, self.hnd, 11))]))
        return B

    def postfx(self, img, dep, t, fi):
        img = P.grade(img, exposure=0.95, contrast=1.05, saturation=1.05)
        return np.clip(img, 0, 1)

    def render_frame(self, fi):
        img = super().render_frame(fi)
        px, pz = self.find_spot()
        return self.nametag(img, fi, "conexion", (px, G + 2.25, pz))
