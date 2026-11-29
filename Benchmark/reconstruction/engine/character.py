"""Blocky Minecraft-style character model built from oriented boxes.

Skins are 64x64 RGBA images in the standard Minecraft UV layout, painted procedurally
(see skins.py).  The model is posed with simple forward kinematics.
"""
import math
import numpy as np

PX = 1.0 / 16.0


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def box_faces_uv(u0, v0, w, h, d):
    """Standard Minecraft box unwrap -> dict face -> (u, v, fw, fh)."""
    return {
        'top': (u0 + d, v0, w, d),
        'bottom': (u0 + d + w, v0, w, d),
        'right': (u0, v0 + d, d, h),
        'front': (u0 + d, v0 + d, w, h),
        'left': (u0 + d + w, v0 + d, d, h),
        'back': (u0 + 2 * d + w, v0 + d, w, h),
    }


# part: (uv origin, size w,h,d in px)
PARTS = {
    'head': ((0, 0), (8, 8, 8)),
    'body': ((16, 16), (8, 12, 4)),
    'arm_r': ((40, 16), (4, 12, 4)),
    'arm_l': ((32, 48), (4, 12, 4)),
    'leg_r': ((0, 16), (4, 12, 4)),
    'leg_l': ((16, 48), (4, 12, 4)),
}
FACE_ORDER = ['left', 'right', 'top', 'bottom', 'front', 'back']  # +x,-x,+y,-y,+z,-z


class EntityBank:
    """Accumulates entity textures; boxes are produced per frame."""

    def __init__(self):
        self.tex = [np.ones((16, 16, 4), np.float32)]
        self.dims = [(16, 16)]
        self.skin_cache = {}

    def add_tex(self, t):
        h, w = t.shape[:2]
        pad = np.zeros((16, 16, 4), np.float32)
        pad[:h, :w] = t
        self.tex.append(pad)
        self.dims.append((w, h))
        return len(self.tex) - 1

    def register_skin(self, name, skin):
        """skin: 64x64x4 float array.  Returns dict part -> 6 tex ids."""
        ids = {}
        for p, ((u0, v0), (w, h, d)) in PARTS.items():
            uv = box_faces_uv(u0, v0, w, h, d)
            fl = []
            for f in FACE_ORDER:
                u, v, fw, fh = uv[f]
                fl.append(self.add_tex(skin[v:v + fh, u:u + fw]))
            ids[p] = fl
        self.skin_cache[name] = ids
        return ids

    def register_flat(self, t):
        return self.add_tex(t)

    def arrays(self):
        return np.stack(self.tex).astype(np.float32), np.array(self.dims, np.int64)


class Boxes:
    def __init__(self):
        self.c, self.r, self.h, self.f, self.col = [], [], [], [], []

    def add(self, centre, R, half, faces, col=(1, 1, 1)):
        self.c.append(np.asarray(centre, float))
        self.r.append(np.asarray(R, float).T.copy())  # rows = local axes in world
        self.h.append(np.asarray(half, float))
        self.f.append(list(faces))
        self.col.append(col)

    def extend(self, other):
        self.c += other.c
        self.r += other.r
        self.h += other.h
        self.f += other.f
        self.col += other.col

    def arrays(self):
        if not self.c:
            return (np.zeros((0, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3)),
                    np.zeros((0, 6), np.int64), np.zeros((0, 3), np.float32))
        return (np.array(self.c), np.array(self.r), np.array(self.h),
                np.array(self.f, np.int64), np.array(self.col, np.float32))


def player_boxes(skin_ids, pos, yaw=0.0, pose=None, scale=1.0, root_R=None, items=None):
    """Return Boxes for a posed player.

    pose keys (radians): head_yaw, head_pitch, body_pitch, arm_r=(pitch, roll),
    arm_l, leg_r, leg_l.  Positive pitch swings the limb forward.
    pos = feet position (world).  root_R optional extra rotation about the feet.
    items: list of (attach_part, Boxes-factory(R_part, pivot_world))
    """
    pose = pose or {}
    s = PX * scale
    Rroot = rot_y(yaw)
    if root_R is not None:
        Rroot = Rroot @ root_R
    pos = np.asarray(pos, float)

    def W(p):  # model px -> world
        return pos + Rroot @ (np.asarray(p, float) * s)

    out = Boxes()
    bp = pose.get('body_pitch', 0.0)
    Rb = Rroot @ rot_x(bp)
    hip = np.array([0, 12, 0.0])
    # body pivot at hips
    def B(p):
        return pos + Rroot @ (hip * s) + Rb @ ((np.asarray(p, float) - hip) * s)

    # body
    out.add(B([0, 18, 0]), Rb, np.array([4, 6, 2]) * s, skin_ids['body'])
    # head pivot at neck (0,24,0)
    Rh = Rb @ rot_y(pose.get('head_yaw', 0.0)) @ rot_x(-pose.get('head_pitch', 0.0))
    neck = B([0, 24, 0])
    out.add(neck + Rh @ (np.array([0, 4, 0]) * s), Rh, np.array([4, 4, 4]) * s, skin_ids['head'])
    parts_R = {}
    # arms: pivot at shoulder (±6, 22, 0); arm centre is 4px below pivot... arm spans y 12..24
    for side, sx in (('arm_r', -6), ('arm_l', 6)):
        a = pose.get(side, (0.0, 0.0))
        if not isinstance(a, (tuple, list)):
            a = (a, 0.0)
        Ra = Rb @ rot_z(-a[1] if sx < 0 else a[1]) @ rot_x(-a[0])
        piv = B([sx, 22, 0])
        out.add(piv + Ra @ (np.array([0, -4, 0]) * s), Ra, np.array([2, 6, 2]) * s, skin_ids[side])
        parts_R[side] = (Ra, piv)
    for side, sx in (('leg_r', -2), ('leg_l', 2)):
        a = pose.get(side, 0.0)
        if isinstance(a, (tuple, list)):
            a, roll = a
        else:
            roll = 0.0
        Rl = Rroot @ rot_z(-roll if sx < 0 else roll) @ rot_x(-a)
        piv = W([sx, 12, 0])
        out.add(piv + Rl @ (np.array([0, -6, 0]) * s), Rl, np.array([2, 6, 2]) * s, skin_ids[side])
        parts_R[side] = (Rl, piv)
    if items:
        for part, fac in items:
            Ra, piv = parts_R[part]
            out.extend(fac(Ra, piv, s))
    return out


def sword_factory(blade_tid, handle_tid, guard_tid, length=12, angle=0.0, col_blade=(1, 1, 1)):
    """Sword held in the hand: extends forward (+z of the arm frame at the hand)."""

    def fac(Ra, piv, s):
        b = Boxes()
        # hand is at 10px below pivot in arm frame
        hand = piv + Ra @ (np.array([0, -10, 0]) * s)
        # sword axis: arm's +z rotated by `angle` around arm x
        Rs = Ra @ rot_x(-math.pi / 2 + angle)
        # in Rs frame, +y points along the blade
        b.add(hand + Rs @ (np.array([0, 2, 0]) * s), Rs, np.array([0.6, 2.5, 0.6]) * s, [handle_tid] * 6)
        b.add(hand + Rs @ (np.array([0, 4.5, 0]) * s), Rs, np.array([2.2, 0.6, 0.7]) * s, [guard_tid] * 6)
        b.add(hand + Rs @ (np.array([0, 5 + length / 2, 0]) * s), Rs, np.array([0.9, length / 2, 0.45]) * s, [blade_tid] * 6, col_blade)
        return b

    return fac


def walk_pose(phase, amp=0.7, arm_amp=None, head_yaw=0.0, head_pitch=0.0):
    arm_amp = amp if arm_amp is None else arm_amp
    sw = math.sin(phase)
    return {
        'leg_r': amp * sw, 'leg_l': -amp * sw,
        'arm_r': (-arm_amp * sw, 0.05), 'arm_l': (arm_amp * sw, 0.05),
        'head_yaw': head_yaw, 'head_pitch': head_pitch,
    }
