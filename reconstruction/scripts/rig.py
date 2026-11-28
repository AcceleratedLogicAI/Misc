#!/usr/bin/env python3
"""Character rig: blocky Minecraft humanoids built from boxes."""
import math
import numpy as np
import vox

# part sizes (units, 1 unit = 1 block)
HEAD = 0.5
BODY_W, BODY_H, BODY_D = 0.5, 0.75, 0.25
LIMB = 0.25
LEG_H = 0.75
ARM_H = 0.75

def _rx(a): 
    c,s = math.cos(a), math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def _ry(a):
    c,s = math.cos(a), math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def _rz(a):
    c,s = math.cos(a), math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])

def _euler_mul(rx_, ry_, rz_):
    """match renderer order: apply X, then Y, then Z"""
    return _rz(rz_) @ _ry(ry_) @ _rx(rx_)

class CharDef:
    def __init__(self, name, crown=False):
        self.name = name
        self.tex = {k: vox.tex_id(f'{name}_{k}', 'skins') for k in
                    ['face','side','back','top','bottom','torso','limb','leg']}
        self.crown = crown

_CHARS = {}
def char_def(name, crown=False):
    if name not in _CHARS:
        _CHARS[name] = CharDef(name, crown)
    return _CHARS[name]

def _rot_vec(M, v):
    return M @ np.array(v, dtype=float)

def add_character(scene: vox.Scene, root, yaw_deg, cname, pose=None, scale=1.0, tint=1.0):
    """root = (x, y_feet, z). yaw in degrees. pose dict may include:
    legL, legR, armL, armR (swing rad, +forward), armLz, armRz (lateral raise),
    headRx, headRy, torsoRx, torsoRz, rootDy, lean (whole-body rz), scale."""
    pose = pose or {}
    cd = char_def(cname, crown=pose.get('crown', False))
    T = cd.tex
    s = scale
    yw = math.radians(yaw_deg)
    R = _ry(yw)
    rx_, ry_, rz_ = root[0], root[1] + pose.get('rootDy', 0.0)*s, root[2]

    torsoRx = pose.get('torsoRx', 0.0)
    torsoRz = pose.get('torsoRz', 0.0)
    lean = pose.get('lean', 0.0)
    Rlean = _rz(lean)
    # upper-body pivot at hip height
    hip = np.array([0.0, 0.75*s, 0.0])
    Rupper = _euler_mul(torsoRx, 0.0, torsoRz)

    def place(part_pos, size, rot, textures, tint_=tint):
        # place box centered at part_pos (world) with rotation rot=(rx,ry,rz) world-ish
        x, y, z = part_pos
        scene.box(x, y, z, size[0]*s, size[1]*s, size[2]*s, textures,
                  rx=math.degrees(rot[0]), ry=math.degrees(rot[1]), rz=math.degrees(rot[2]), tint=tint_)

    def local_to_world(p):
        return R @ (p*s) + np.array([rx_, ry_, rz_])

    def part_euler(local_rx, local_ry, local_rz, parent_rx=0.0, parent_rz=0.0):
        # compose: world yaw then parent pitch then local
        return (local_rx + parent_rx, yw + local_ry, local_rz + parent_rz)

    # ---- legs ----
    for side, key in ((-1, 'legL'), (1, 'legR')):
        swing = pose.get(key, 0.0)
        pivot = np.array([side*0.125, 0.75, 0.0])
        off = np.array([0.0, -LEG_H/2, 0.0])
        c_off = _rx(swing) @ off
        wp = local_to_world(pivot + c_off)
        ex, ey, ez = part_euler(swing, 0, 0)
        place(wp, (LIMB, LEG_H, LIMB), (ex, ey, ez), [T['leg']]*6)

    # ---- torso ----
    torso_pivot = hip
    torso_center_local = torso_pivot + Rupper @ np.array([0, BODY_H/2, 0])
    tc = local_to_world(torso_center_local)
    # renderer face order: +x, -x, +y, -y, +z, -z
    tex_torso = [T['limb'], T['limb'], T['torso'], T.get('bottom', T['limb']), T['torso'], T['torso']]
    ex, ey, ez = part_euler(torsoRx, 0, torsoRz)
    place(tc, (BODY_W, BODY_H, BODY_D), (ex, ey, ez), tex_torso)

    def upper_point(p):
        return local_to_world(torso_pivot + Rupper @ p)

    # ---- head ----
    head_local = torso_pivot + Rupper @ np.array([0, BODY_H + HEAD/2 - 0.02, 0])
    head_world = local_to_world(head_local)
    hrx = pose.get('headRx', 0.0); hry = pose.get('headRy', 0.0)
    # renderer face order: +x, -x, +y, -y, +z, -z
    tex_head = [T['side'], T['side'], T['top'], T['bottom'], T['face'], T['back']]
    ex, ey, ez = part_euler(torsoRx + hrx, hry, torsoRz)
    place(head_world, (HEAD, HEAD, HEAD), (ex, ey, ez), tex_head)

    # ---- crown (optional) ----
    if pose.get('crown', False):
        crown_local = torso_pivot + Rupper @ np.array([0, BODY_H + HEAD - 0.02 + 0.055, 0])
        cw = local_to_world(crown_local)
        gold = vox.tex_id('gold_block', 'tex')
        ex, ey, ez = part_euler(torsoRx + hrx, hry, torsoRz)
        scene.box(cw[0], cw[1], cw[2], HEAD*1.02*s, 0.11*s, HEAD*1.02*s, [gold]*6,
                  rx=math.degrees(ex), ry=math.degrees(ey), rz=math.degrees(ez), tint=1.15)

    # ---- arms ----
    for side, key in ((-1, 'armL'), (1, 'armR')):
        swing = pose.get(key, 0.0)
        lat = pose.get('armLz' if side < 0 else 'armRz', 0.0)
        shoulder = torso_pivot + Rupper @ np.array([side*(BODY_W/2 + LIMB/2 - 0.02), BODY_H - 0.06, 0])
        Ra = Rupper @ _euler_mul(swing, 0.0, side*lat)
        off = Ra @ np.array([0.0, -ARM_H/2 + 0.05, 0.0])
        wp = local_to_world(shoulder + off)
        ex, ey, ez = part_euler(torsoRx + swing, 0.0, torsoRz + side*lat)
        tex_arm = [T['limb']]*6
        place(wp, (LIMB, ARM_H, LIMB), (ex, ey, ez), tex_arm)
        # hand position for sword attach
        if (side > 0 and pose.get('swordR')) or (side < 0 and pose.get('swordL')):
            tip_local = shoulder + Ra @ np.array([0.0, -ARM_H + 0.28, 0.0])
            tip = local_to_world(tip_local)
            _add_sword(scene, tip, ex, ey, ez, side, pose.get('sword_tex', 'iron_sword'))

def _add_sword(scene, hand, rx, ry, rz_, side, sword_tex):
    """Build a 3D blocky sword centered near `hand` (world coords).
    rx,ry,rz_ are the world-space euler (radians) of the arm."""
    import math
    # sword axis: along arm direction, tilted forward
    swing = rx
    R = _euler_mul(swing + 0.85, 0.0, rz_)  # tilt blade forward
    d = R @ np.array([0.0, 1.0, 0.0])
    d = d/np.linalg.norm(d)
    def t6(name, tint=1.0):
        i = vox.tex_id(name, 'tex'); return [i]*6
    quartz = vox.tex_id('quartz_block', 'tex'); planks = vox.tex_id('planks', 'tex'); conveyor = vox.tex_id('conveyor_stone', 'tex')
    ex, ey, ez = math.degrees(swing + 0.85), math.degrees(ry), math.degrees(rz_)
    def part(offset, sx, sy, sz, tex, tint):
        p = hand + d*offset
        scene.box(p[0], p[1], p[2], sx, sy, sz, [tex]*6, rx=ex, ry=ey, rz=ez, tint=tint)
    glow = (sword_tex == 'legendary')
    blade = quartz if not glow else conveyor
    bt = 1.9 if not glow else 2.6   # bright -> bloom
    part(-0.16, 0.07, 0.22, 0.07, planks, 0.6)   # grip
    part(0.02, 0.30, 0.06, 0.09, planks, 0.8)    # guard
    part(0.38, 0.16, 0.62, 0.045, blade, bt)     # blade
    if glow:
        # teal core stripe
        p = hand + d*0.38
        scene.box(p[0], p[1], p[2], 0.06, 0.6, 0.05, [conveyor]*6, rx=ex, ry=ey, rz=ez, tint=3.0)
