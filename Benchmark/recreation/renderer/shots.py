"""
shots.py -- the eight photographic setups of the film + gameplay views.

Each shot exposes:
    build(t) -> (Scene, cam)      # cam = dict(eye, target, fov, up)
    overlay(t, pil, W, H, ctx)    # 2D layer on top of the render
"""
import math
import os
import random
import numpy as np
import voxelcore as vc
import props
import overlay as ov
from voxelcore import TX_SOLID
from props import P, build_character, build_oak, build_spruce, build_house, build_tower, \
    build_wall, build_castle, build_town, build_arena, build_dungeon, build_world_map, \
    build_crowd_player, build_grass_tuft, build_flower, build_bush


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def orbit(center, radius, height, a0, a1, t, look_at=None, ease_=True):
    tt = ease(t) if ease_ else t
    a = lerp(a0, a1, tt)
    eye = (center[0] + math.sin(a) * radius, height, center[2] + math.cos(a) * radius)
    tgt = look_at or center
    return eye, tgt


def sword_prop(sc, char_pos, yaw, hand_side=1, blade='iron', angle=-0.5, s=1.0, swing=0.0):
    """blocky voxel sword built from small cubes radiating from the hand"""
    x, y, z = char_pos
    cs, sn = math.cos(yaw), math.sin(yaw)
    L = 0.25
    # hand position: to the character's side, slightly forward
    hx = x + (L * 1.6) * cs * hand_side - (-0.24) * sn
    hz = z + (L * 1.6) * sn * hand_side + (-0.24) * cs
    hy = y + 0.70
    # blade axis: forward & up
    fx, fz = -sn, -cs
    d = np.array([fx * 0.94 + cs * hand_side * 0.30, 0.62 + swing, fz * 0.94 + sn * hand_side * 0.30])
    d /= np.linalg.norm(d)
    tang = np.array([-d[2], 0, d[0]])
    tl = np.linalg.norm(tang)
    tang = tang / tl if tl > 1e-6 else np.array([1.0, 0, 0])
    up = np.cross(d, tang)

    def cube(center, size, col, emis=None, tex=TX_SOLID, spec=0.4):
        c = np.array(center, float)
        h = size * 0.5
        p0 = c - h
        p1 = c + h
        if emis:
            sc.add_emissive(tuple(p0), tuple(p1), col, emis, tex=tex, bevel=0.004)
        else:
            sc.add(tuple(p0), tuple(p1), col, tex=tex, bevel=0.004, spec=spec, rough=0.4)

    base = np.array([hx, hy, hz])
    # grip
    for i in range(2):
        cube(base + d * (i * 0.09 - 0.10), 0.09 * s, (0.30, 0.20, 0.12))
    # crossguard
    for i in (-1, 1):
        cube(base + tang * (i * 0.10) + d * 0.06, 0.10 * s, (0.68, 0.53, 0.26), spec=0.6)
    cube(base + d * 0.06, 0.09 * s, (0.74, 0.58, 0.30), spec=0.6)
    # blade
    if blade == 'iron':
        col = (0.84, 0.88, 0.93); emis = None
    elif blade == 'diamond':
        col = (0.40, 0.86, 0.90); emis = (0.03, 0.13, 0.15)
    else:
        col = (0.26, 0.20, 0.26); emis = (0.10, 0.02, 0.03)
    n = 7
    for i in range(n):
        t = 0.14 + i * 0.125
        w = 0.105 - i * 0.004
        # flat blade: wide along tangent, thin along up
        c = base + d * t
        p0 = c - tang * (w) - up * (0.035) - d * 0.062
        p1 = c + tang * (w) + up * (0.035) + d * 0.062
        if emis:
            sc.add_emissive(tuple(p0), tuple(p1), col, emis, tex=TX_SOLID, bevel=0.003)
        else:
            sc.add(tuple(p0), tuple(p1), col, tex=TX_SOLID, bevel=0.003, spec=0.75, rough=0.3)


# ---------------------------------------------------------------------------
#  helpers to compose groups
# ---------------------------------------------------------------------------
def crowd_of_players(sc, n=14, seed=4, radius=(3.0, 8.0), center=(0, 0, 0), scale=1.0,
                     facing_center=True, ring=(0.0, 6.28)):
    rnd = random.Random(seed)
    presets = ['scarlet', 'herobrine', 'demon_king', 'necromancer', 'the_golem', 'monarch',
               'techno', 'night', 'nike', 'phantom', 'checkers', 'jack', 'tvhead', 'stargirl',
               'elite', 'purple_mage', 'white_king']
    out = []
    for i in range(n):
        a = lerp(ring[0], ring[1], (i + 0.5) / n) + rnd.uniform(-0.08, 0.08)
        r = rnd.uniform(*radius)
        px = center[0] + math.sin(a) * r
        pz = center[2] + math.cos(a) * r
        preset = presets[i % len(presets)]
        yaw = 0.0
        if facing_center:
            yaw = math.atan2(center[0] - px, center[2] - pz) + math.pi
        h = props.build_character(sc, preset, (px, center[1], pz), yaw,
                                  scale=scale * rnd.uniform(0.95, 1.05), seed=i)
        out.append((preset, (px, center[1], pz), yaw, h))
    return out


# ===========================================================================
#  0. the glade  (0.0 - 5.5)
# ===========================================================================
glade_cache = {}


def shot_glade(t):
    if 'sc' not in glade_cache:
        sc = vc.Scene(step=2.0)
        sc.sky = (0.26, 0.38, 0.60)
        sc.fog = (0.24, 0.33, 0.44)
        sc.fogd = 70.0
        sc.sun = (0.62, 0.60, 0.50)
        sc.sun_dir = vc.norm((0.55, 0.66, 0.42))
        sc.amb = 0.26
        sc.gnd = (0.12, 0.14, 0.11)
        props.build_meeting_glade(sc, (0, 0, 0), seed=5)
        # the gathered "deadliest players"
        cast = [
            ('demon_king', (-4.6, 0, -0.4), 0.0),
            ('necromancer', (-2.6, 0, 1.6), 0.0),
            ('elite', (0.2, 0, 2.3), 0.0),
            ('night', (3.0, 0, 1.6), 0.0),
            ('checkers', (5.0, 0, -0.6), 0.0),
            ('scarlet', (1.05, 0, -0.7), 0.0),
            ('herobrine', (-3.4, 0, -3.0), 0.0),
            ('the_golem', (3.2, 0, -2.6), 0.0),
        ]
        cam_anchor = (0.0, 0.0, 9.0)
        for i, (preset, pos, _) in enumerate(cast):
            yaw = props.yaw_face(pos, cam_anchor) + (i % 3 - 1) * 0.06
            props.build_character(sc, preset, pos, yaw, scale=1.0, seed=i)
            if preset in ('demon_king', 'necromancer'):
                sword_prop(sc, pos, yaw, hand_side=1, blade='netherite')
            if preset == 'the_golem':
                props.build_character(sc, preset, pos, yaw, scale=1.06, seed=i)
        # trees framing the shot (kept well back so canopies stay overhead)
        for i, (px, pz, s) in enumerate([(-15, -9, 1.7), (15, -11, 1.8), (-16, 4, 1.5),
                                          (17, 2, 1.6), (-2.5, -13.5, 1.9), (-9, 12, 1.5),
                                          (10, 13, 1.6)]):
            build_oak(sc, (px, 0, pz), size=s, seed=30 + i)
        sc.build()
        glade_cache['sc'] = sc
    sc = glade_cache['sc']
    u = t / 5.5
    eye = (1.15 + 0.30 * u, 2.05 + 0.05 * u, 9.2 - 0.6 * u)
    tgt = (0.85, 1.30, 0.6)
    return sc, dict(eye=eye, target=tgt, fov=42)


# ===========================================================================
#  1. arena orbit  (5.5 - 11.5)
# ===========================================================================
arena_cache = {}


def _build_arena_scene():
    sc = vc.Scene(step=2.0)
    sc.sky = (0.30, 0.50, 0.86)
    sc.fog = (0.56, 0.70, 0.90)
    sc.fogd = 230.0
    sc.sun = (1.02, 0.94, 0.78)
    sc.sun_dir = vc.norm((0.42, 0.84, 0.36))
    sc.amb = 0.17
    sc.gnd = (0.10, 0.12, 0.08)
    props.build_arena(sc, (0, 0, 0))
    # oaks in the courtyard corners for that lush look
    for (px, pz, s) in [(-9.5, -8.0, 1.25), (9.0, -9.5, 1.35), (-10.5, 8.5, 1.15)]:
        build_oak(sc, (px, 0.1, pz), size=s, seed=int(abs(px * 7 + pz)))
    # characters in two arcs
    cast = [
        ('purple_mage', (-2.6, 5.0), 0.30),
        ('scarlet', (0.4, 5.6), 0.05),
        ('checkers', (3.0, 5.0), -0.32),
        ('demon_king', (-5.0, 2.6), 0.9),
        ('the_golem', (-3.4, 1.6), 1.9),
        ('monarch', (3.4, 1.8), -1.9),
        ('herobrine', (5.4, 3.4), -0.8),
        ('night', (-6.2, 5.6), 0.6),
        ('nike', (6.0, 6.2), -0.4),
        ('stargirl', (-1.2, 7.4), 0.12),
        ('tvhead', (4.0, 7.6), -0.15),
        ('necromancer', (-6.6, -1.4), 1.5),
        ('jack', (6.8, -1.2), -1.6),
        ('elite', (0.6, -2.6), 2.9),
        ('phantom', (-3.2, -3.2), 2.3),
    ]
    for i, (preset, pos, yaw) in enumerate(cast):
        yaw = props.yaw_face((pos[0], 0, pos[1]), (pos[0] * 2.4, 0, pos[1] * 2.4)) + 0.10
        props.build_character(sc, preset, (pos[0], 0.28, pos[1]), yaw, scale=1.0, seed=i,
                              anim=dict(phase=(i * 1.7) % 6.28, swing=0.25))
    # swords on a couple of them
    sword_prop(sc, (-5.6, 0.28, 0.6), 1.0, blade='netherite', angle=0.2)
    sword_prop(sc, (3.2, 0.28, -0.2), -2.1, blade='diamond', angle=0.2)
    # clutter: grass tufts, crates, market stalls
    rnd = random.Random(8)
    for i in range(40):
        px = rnd.uniform(-13, 13)
        pz = rnd.uniform(-13, 13)
        if abs(px) < 3 and abs(pz) < 3:
            continue
        if rnd.random() < 0.6:
            build_grass_tuft(sc, (px, 0.18, pz), seed=i)
        else:
            build_flower(sc, (px, 0.18, pz), rnd.choice([P['red'], (0.9, 0.8, 0.3), P['pink']]), seed=i)
    for (px, pz) in [(-11.5, 5.4), (-10.4, 5.0), (11.8, -5.6)]:
        sc.add((px - 0.55, 0.18, pz - 0.55), (px + 0.55, 1.25, pz + 0.55), P['oak'], tex=props.TX_PLANKS,
               bevel=0.03)
        sc.add((px - 0.62, 1.25, pz - 0.62), (px + 0.62, 1.34, pz + 0.62), P['gold'], tex=props.TX_GOLD)
    # banner poles
    for (px, pz, col) in [(-12.6, -12.6, P['red']), (12.6, -12.6, P['blue'])]:
        sc.add((px - 0.09, 0.2, pz - 0.09), (px + 0.09, 6.2, pz + 0.09), P['black'], tex=props.TX_METAL)
        sc.add((px + 0.1, 4.6, pz - 0.03), (px + 1.5, 6.1, pz + 0.03), col, tex=props.TX_WOOL)
    sc.build()
    return sc


def shot_arena(t):
    if 'sc' not in arena_cache:
        arena_cache['sc'] = _build_arena_scene()
    sc = arena_cache['sc']
    u = t / 6.0
    a0 = math.radians(-24)
    a1 = math.radians(26)
    a = lerp(a0, a1, ease(u))
    r = lerp(11.0, 8.2, ease(u))
    eye = (math.sin(a) * r, lerp(2.35, 2.0, ease(u)), math.cos(a) * r)
    tgt = (math.sin(a) * 2.0, 1.55, math.cos(a) * 2.0)
    return sc, dict(eye=eye, target=tgt, fov=44)


# ===========================================================================
#  2. battle alley  (11.5 - 16.5)
# ===========================================================================
alley_cache = {}


def _build_alley():
    sc = vc.Scene(step=2.0)
    sc.sky = (0.28, 0.46, 0.80)
    sc.fog = (0.46, 0.60, 0.82)
    sc.fogd = 150.0
    sc.sun = (0.94, 0.88, 0.72)
    sc.sun_dir = vc.norm((-0.35, 0.86, 0.38))
    sc.amb = 0.19
    sc.gnd = (0.10, 0.09, 0.08)
    # alley floor
    # warm cobbled street
    sc.add((-7, 0, -14), (7, 0.2, 12), (0.62, 0.56, 0.46), tex=props.TX_COBBLE, pitch=0.42)
    # right-side stone facade with windows and a balcony
    sc.add((7, 0.2, -14), (18, 12.5, 12), P['plaster'], tex=props.TX_SOLID, bevel=0.03)
    sc.add((6.95, 3.0, -10), (7.05, 4.6, -7.0), (0.10, 0.12, 0.16), tex=props.TX_SOLID)
    sc.add((6.95, 3.0, -3.0), (7.05, 4.6, 0.0), (0.10, 0.12, 0.16), tex=props.TX_SOLID)
    sc.add((6.9, 3.0, 4.0), (7.0, 4.6, 7.0), (0.95, 0.72, 0.32), tex=props.TX_LAMP)
    # timber banding
    for zz in (-12, -6, 0, 6, 11):
        sc.add((6.9, 0.2, zz - 0.25), (7.1, 12.5, zz + 0.25), P['spruce'], tex=props.TX_LOG)
    sc.add((6.9, 5.2, -14), (7.1, 5.7, 12), P['spruce'], tex=props.TX_LOG)
    # balcony
    sc.add((5.4, 5.7, 6.0), (7.2, 6.0, 10.6), P['oak_dark'], tex=props.TX_PLANKS)
    for i in range(6):
        sc.add((5.4, 6.0, 6.0 + i * 0.9), (5.55, 6.9, 6.15 + i * 0.9), P['oak_dark'], tex=props.TX_PLANKS)
    sc.add((5.35, 6.85, 6.0), (7.2, 7.05, 10.6), P['oak_dark'], tex=props.TX_PLANKS)
    for (px, pz) in ((5.9, 6.6), (6.8, 6.7), (6.2, 9.9)):
        sc.add((px - 0.22, 7.05, pz - 0.22), (px + 0.22, 7.6, pz + 0.22), P['leaf'], tex=props.TX_LEAVES)
    # left side: timber houses with flower boxes + shutters
    for (z0, z1, tint) in ((-14, -4.0, P['plaster2']), (-4.0, 5.0, P['plaster']),
                           (5.0, 12, P['plaster2'])):
        sc.add((-16, 0.2, z0), (-7, 9.0, z1), tint, tex=props.TX_SOLID, bevel=0.03)
        for zz in (z0 + 0.4, z1 - 0.4):
            sc.add((-7.06, 0.2, zz - 0.28), (-6.90, 9.0, zz + 0.28), P['spruce'], tex=props.TX_LOG)
        # windows with shutters
        for k in range(2):
            wz = z0 + (z1 - z0) * (0.30 + 0.42 * k)
            sc.add((-7.02, 3.2, wz - 1.1), (-6.86, 5.0, wz + 1.1), (0.13, 0.17, 0.24),
                   tex=props.TX_SOLID)
            sc.add((-7.04, 3.05, wz - 1.42), (-6.88, 5.15, wz - 1.10), P['red'],
                   tex=props.TX_WOOL)
            sc.add((-7.04, 3.05, wz + 1.10), (-6.88, 5.15, wz + 1.42), P['red'],
                   tex=props.TX_WOOL)
            sc.add((-7.02, 2.52, wz - 1.35), (-6.64, 2.92, wz + 1.35), P['oak_dark'],
                   tex=props.TX_PLANKS)
            sc.add((-7.06, 2.92, wz - 1.25), (-6.66, 3.30, wz + 1.25), P['leaf'],
                   tex=props.TX_LEAVES, noise=0.2)
            for f in (-0.7, 0.0, 0.7):
                sc.add((-7.10, 3.26, wz + f - 0.13), (-6.78, 3.60, wz + f + 0.13),
                       P['gold'] if f == 0 else P['red'], tex=props.TX_WOOL)
    # street-corner wall closing the far end, set back past the back wall line
    sc.add((-7.2, 0.2, -17.6), (7.4, 8.0, -16.8), (0.74, 0.68, 0.58), tex=props.TX_SOLID,
           bevel=0.04)
    for bx in range(-6, 7, 2):
        sc.add((bx, 0.2, -16.8), (bx + 0.5, 8.0, -16.6), P['spruce'], tex=props.TX_LOG)
    for zz in (-9, -2, 5):
        sc.add((-7.05, 0.2, zz), (-6.9, 4.4, zz + 2.6), (0.09, 0.10, 0.13), tex=props.TX_SOLID)
        sc.add((-7.1, 4.4, zz), (-6.9, 4.9, zz + 2.6), P['stone_l'], tex=props.TX_STONEBRICK)
    # back wall + battlement (stone)
    sc.add((-7, 0.2, -16), (18, 8.5, -14), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04)
    for i in range(16):
        sc.add((-7 + i * 1.55, 8.5, -15.4), (-6.4 + i * 1.55, 9.2, -14.2), P['stone'],
               tex=props.TX_STONEBRICK, bevel=0.02)
    # distant castle towers above the alley
    build_tower(sc, (11.0, 0.2, -24.0), r=2.4, h=16.0)
    build_tower(sc, (18.0, 0.2, -20.0), r=2.0, h=11.0)
    build_tower(sc, (-14.0, 0.2, -22.0), r=2.2, h=13.0)
    # hedge planters
    for pz in (-4.5, 1.5, 8.0):
        sc.add((6.0, 0.2, pz - 1.0), (6.9, 0.95, pz + 1.0), P['oak_dark'], tex=props.TX_PLANKS, bevel=0.02)
        sc.add((6.05, 0.95, pz - 0.92), (6.85, 1.5, pz + 0.92), P['leaf'], tex=props.TX_LEAVES, noise=0.2)
    # fighters
    cast = [
        ('purple_mage', (0.6, 1.0), -2.5),
        ('monarch', (-2.4, -2.6), 1.1),
        ('night', (-4.4, 3.6), 0.6),
        ('checkers', (3.6, 4.2), -0.6),
        ('the_golem', (-5.2, -6.0), 1.4),
    ]
    for i, (preset, pos, yaw) in enumerate(cast):
        props.build_character(sc, preset, (pos[0], 0.2, pos[1]), yaw, scale=1.0, seed=i)
    sword_prop(sc, (0.6, 0.2, 1.0), -2.5, blade='diamond', angle=0.1)
    sword_prop(sc, (-2.4, 0.2, -2.6), 1.1, blade='iron', angle=-0.25)
    sword_prop(sc, (-4.4, 0.2, 3.6), 0.6, blade='netherite', angle=0.0)
    # loot strewn on the floor
    for i, (px, pz, col) in enumerate([(-0.8, -3.6, P['white']), (-0.2, -3.2, P['red']),
                                       (0.6, -3.9, P['blue']), (-5.6, 1.2, P['gold'])]):
        sc.add((px - 0.42, 0.2, pz - 0.30), (px + 0.42, 0.52, pz + 0.30), col, tex=props.TX_WOOL,
               bevel=0.02)
    sc.build()
    return sc


def shot_alley(t):
    if os.environ.get('FRESH'):
        alley_cache.clear()
    if 'sc' not in alley_cache:
        alley_cache['sc'] = _build_alley()
    sc = alley_cache['sc']
    u = t / 5.0
    eye = (lerp(2.1, 1.1, ease(u)), lerp(2.35, 2.15, ease(u)), lerp(9.4, 6.2, ease(u)))
    tgt = (lerp(-3.6, -2.4, ease(u)), 1.65, lerp(-7.0, -8.5, ease(u)))
    return sc, dict(eye=eye, target=tgt, fov=58)


# ===========================================================================
#  3. weapons corridor  (16.5 - 21.0)
# ===========================================================================
corridor_cache = {}


def _build_corridor():
    sc = vc.Scene(step=2.0)
    sc.sky = (0.16, 0.19, 0.25)
    sc.fog = (0.15, 0.16, 0.20)
    sc.fogd = 55.0
    sc.sun = (0.80, 0.74, 0.60)
    sc.sun_dir = vc.norm((0.30, 0.90, 0.32))
    sc.amb = 0.20
    sc.gnd = (0.10, 0.08, 0.06)
    props.build_dungeon(sc, (0, 0, 0))
    # duelists
    y1 = props.yaw_face((-2.1, 0, -1.2), (1.9, 0, -1.6))
    y2 = props.yaw_face((1.9, 0, -1.6), (-2.1, 0, -1.2))
    props.build_character(sc, 'monarch', (-2.1, 0.2, -1.2), y1 + 0.5, scale=1.0, crown=True, seed=3)
    props.build_character(sc, 'purple_mage', (1.9, 0.2, -1.6), y2 - 0.5, scale=1.0, seed=4)
    sword_prop(sc, (-2.1, 0.2, -1.2), y1 + 0.5, blade='iron', angle=-0.05)
    sword_prop(sc, (1.9, 0.2, -1.6), y2 - 0.5, blade='diamond', angle=-0.05)
    y3 = props.yaw_face((-5.4, 0, 3.0), (0, 0, 2))
    props.build_character(sc, 'night', (-5.4, 0.2, 3.0), y3, scale=1.0, seed=9)
    sword_prop(sc, (-5.4, 0.2, 3.0), y3, blade='netherite', angle=0.15)
    sc.build()
    return sc


def shot_corridor(t):
    if 'sc' not in corridor_cache:
        corridor_cache['sc'] = _build_corridor()
    sc = corridor_cache['sc']
    u = t / 4.5
    eye = (lerp(-0.3, 0.35, ease(u)), lerp(2.05, 2.15, ease(u)), lerp(8.6, 6.1, ease(u)))
    tgt = (0.55, 1.30, -2.0)
    return sc, dict(eye=eye, target=tgt, fov=48)


# ===========================================================================
#  4. villain close-up  (21.0 - 25.0)
# ===========================================================================
close_cache = {}


def _build_close():
    sc = vc.Scene(step=1.6)
    sc.sky = (0.20, 0.22, 0.28)
    sc.fog = (0.17, 0.18, 0.22)
    sc.fogd = 60.0
    sc.sun = (0.72, 0.64, 0.50)
    sc.sun_dir = vc.norm((-0.30, 0.80, 0.52))
    sc.amb = 0.16
    sc.gnd = (0.08, 0.07, 0.06)
    # dark alley behind, warm light from the right
    sc.add((-9, 0, -10), (9, 0.2, 8), P['tile_d'], tex=props.TX_TILE, pitch=0.5)
    sc.add((-9, 0.2, -10), (9, 9.0, -8), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04, noise=0.05)
    sc.add((-9.2, 0.2, -9), (-8.4, 9.0, 6), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04)
    sc.add((8.4, 0.2, -9), (9.2, 9.0, 6), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04)
    sc.add_emissive((8.3, 3.4, -3.0), (8.45, 5.2, 1.0), (1.0, 0.86, 0.55), (1.1, 0.75, 0.35))
    # crates & barrels behind
    for i, (px, pz) in enumerate([(-2.4, -3.2), (-3.2, -2.2), (2.6, -3.6), (3.4, -2.6)]):
        sc.add((px - 0.6, 0.2, pz - 0.6), (px + 0.6, 1.4, pz + 0.6), P['oak'], tex=props.TX_PLANKS,
               bevel=0.03)
    # subjects
    yc = props.yaw_face((0.15, 0, 0.0), (0.35, 0, 4.2)) - 0.14
    props.build_character(sc, 'purple_mage', (0.15, 0.2, 0.0), yc, scale=1.0, seed=5)
    ym = props.yaw_face((-1.9, 0, -1.0), (0.6, 0, 2.0))
    props.build_character(sc, 'monarch', (-1.9, 0.2, -1.0), ym, scale=1.0, crown=True, seed=6,
                          cape=P['red'])
    sword_prop(sc, (0.15, 0.2, 0.0), yc, hand_side=1, blade='netherite', angle=0.25)
    # gold crown light on the right wall
    sc.build()
    return sc


def shot_close(t):
    if 'sc' not in close_cache:
        close_cache['sc'] = _build_close()
    sc = close_cache['sc']
    u = t / 4.0
    eye = (lerp(0.15, 0.55, ease(u)), lerp(1.92, 2.02, ease(u)), lerp(4.6, 3.7, ease(u)))
    tgt = (0.10, 1.62, 0.0)
    return sc, dict(eye=eye, target=tgt, fov=34)


# ===========================================================================
#  5. world map  (25.0 - 30.0)
# ===========================================================================
map_cache = {}


def _build_map():
    """The world map: a framed map sheet lying flat on an oak table."""
    sc = vc.Scene(step=3.0)
    sc.sky = (0.10, 0.09, 0.08)
    sc.fog = (0.10, 0.09, 0.08)
    sc.fogd = 900.0
    sc.sun = (1.16, 1.06, 0.86)
    sc.sun_dir = vc.norm((-0.25, 0.94, 0.24))
    sc.amb = 0.54
    sc.gnd = (0.06, 0.05, 0.04)
    labels = props.build_world_map(sc, (0, 0, 0))
    # table top (oak planks) with a plank border around the map
    sc.add((-230, -4.0, -230), (230, -0.9, 230), (0.44, 0.31, 0.16), tex=props.TX_PLANKS,
           pitch=0.55, bevel=0.02)
    # raised dark border of the map sheet
    for (x0, z0, x1, z1) in ((-118, -118, 118, -108), (-118, 108, 118, 118),
                             (-118, -108, -108, 108), (108, -108, 118, 108)):
        sc.add((x0, -0.88, z0), (x1, 0.75, z1), (0.78, 0.72, 0.56), tex=props.TX_PLANKS,
               pitch=0.7, bevel=0.03)
    sc.build()
    return sc, labels


def shot_map(t):
    if 'sc' not in map_cache:
        sc, labels = _build_map()
        map_cache['sc'] = sc
        map_cache['labels'] = labels
    sc = map_cache['sc']
    u = t / 5.0
    # slow tilt down over the map sheet, like a map pinned to a wall
    # slow zoom: pull back over the whole sheet, then settle on the island
    zoom = ease(min(1.0, u * 1.15))
    eye = (lerp(-30, -18, zoom), lerp(520, 452, zoom), lerp(272, 240, zoom))
    tgt = (2.0, -4.0, 4.0)
    return sc, dict(eye=eye, target=tgt, fov=32)


def map_overlay(t, pil, W, H, ctx):
    """labels composited using the depth buffer"""
    labels = map_cache.get('labels') or []
    depth = getattr(ctx['scene'], 'depth', None)
    if depth is None or not labels:
        return pil
    cam = ctx['cam']
    eye = np.array(cam['eye'], float)
    _, f, r, u = vc.look_at(eye, cam['target'])
    fpx = (W * 0.5) / math.tan(math.radians(cam['fov']) * 0.5)
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(pil)
    fs = int(H * 0.0245)
    fnt = ov.font(fs, bold=True)
    for (text, lx, ly, lz) in labels:
        p = np.array([lx, ly + 7.6, lz]) - eye
        cam_pts = np.array([p @ f, p @ r, p @ u])
        if cam_pts[0] <= 0.1:
            continue
        sx = W * 0.5 + (cam_pts[1] / cam_pts[0]) * fpx
        sy = H * 0.5 - (cam_pts[2] / cam_pts[0]) * fpx
        if not (0 <= sx < W and 0 <= sy < H):
            continue
        ix, iy = int(sx), int(sy)
        if depth[iy, ix] < cam_pts[0] - 0.8:
            continue
        tw = d.textlength(text, font=fnt)
        bx0, by0 = int(sx - tw / 2 - fs * 0.35), int(sy - fs * 1.15)
        bw, bh = int(tw + fs * 0.7), int(fs * 1.45)
        bx0 = max(0, min(W - bw, bx0)); by0 = max(0, min(H - bh, by0))
        box = Image.new('RGBA', (bw, bh), (0, 0, 0, 190))
        pil.paste(Image.alpha_composite(pil.crop((bx0, by0, bx0 + bw, by0 + bh)).convert('RGBA'),
                                        box).convert('RGB'), (bx0, by0))
        # pole
        d.rectangle([sx - fs * 0.07, sy - fs * 0.15, sx + fs * 0.07, sy + fs * 0.30],
                    fill=(228, 228, 228))
        d.text((bx0 + fs * 0.35 + 1, by0 + fs * 0.18), text, font=fnt, fill=(0, 0, 0))
        d.text((bx0 + fs * 0.35, by0 + fs * 0.16), text, font=fnt, fill=(255, 255, 255))
    return pil


# ===========================================================================
#  6. castle establishing shot  (30.0 - 35.5)
# ===========================================================================
castle_cache = {}


def _build_castle():
    sc = vc.Scene(step=2.6)
    sc.sky = (0.30, 0.50, 0.88)
    sc.fog = (0.56, 0.70, 0.90)
    sc.fogd = 320.0
    sc.sun = (1.02, 0.96, 0.80)
    sc.sun_dir = vc.norm((0.52, 0.76, 0.40))
    sc.amb = 0.17
    sc.gnd = (0.10, 0.11, 0.08)
    # ground
    sc.add((-120, -1.0, -120), (120, 0.0, 120), P['grass'], tex=props.TX_GRASS_TOP, pitch=0.8)
    props.build_castle(sc, (0, 0, 0))
    # road to the gate
    for i in range(40):
        zz = 14 + i * 1.6
        sc.add((-2.6, 0.0, zz), (2.6, 0.06, zz + 1.5), P['path'], tex=props.TX_PATH, pitch=0.5)
    # crowd of players at the gate
    rnd = random.Random(12)
    cols = [P['black'], P['red'], P['blue'], P['purple'], P['white'], P['cyan'], P['gold'],
            P['pink'], P['green'], P['navy']]
    for i in range(30):
        a = rnd.uniform(-1.05, 1.05)
        r = rnd.uniform(15.5, 23.0)
        px = math.sin(a) * r
        pz = math.cos(a) * r
        build_crowd_player(sc, (px, 0.0, pz), math.atan2(-px, -pz), rnd.choice(cols),
                           rnd.choice(cols), scale=0.95)
    # spruce forest framing: dense belt in front of the castle, road kept clear
    for i in range(44):
        px = rnd.uniform(-62, 62)
        pz = rnd.uniform(20, 74)
        if abs(px) < 7.0 and pz > 18:          # keep the road + camera lane clear
            continue
        build_spruce(sc, (px, 0.0, pz), size=rnd.uniform(1.1, 1.9), seed=i)
    # a tight silhouette row right behind the camera to darken the frame edge
    for i in range(14):
        px = rnd.uniform(-34, 34)
        pz = rnd.uniform(66, 82)
        if abs(px) < 8.0:
            continue
        build_spruce(sc, (px, 0.0, pz), size=rnd.uniform(1.3, 2.0), seed=300 + i)
    for i in range(10):
        px = rnd.uniform(-60, 60)
        pz = rnd.uniform(-60, -24)
        build_oak(sc, (px, 0.0, pz), size=rnd.uniform(1.0, 1.6), seed=100 + i)
    sc.build()
    return sc


def shot_castle(t):
    if 'sc' not in castle_cache:
        castle_cache['sc'] = _build_castle()
    sc = castle_cache['sc']
    u = t / 5.5
    eye = (lerp(-26.0, -10.0, ease(u)), lerp(6.0, 9.2, ease(u)), lerp(88.0, 74.0, ease(u)))
    tgt = (lerp(-3.0, 0.0, ease(u)), lerp(13.5, 15.0, ease(u)), 0.0)
    return sc, dict(eye=eye, target=tgt, fov=38)


# ===========================================================================
#  7. podium hero shot  (35.5 - 38.5)
# ===========================================================================
podium_cache = {}


def _build_podium():
    sc = vc.Scene(step=2.0)
    sc.sky = (0.630, 0.504, 0.364)          # sunset-ish warm sky
    sc.fog = (0.644, 0.532, 0.406)
    sc.fogd = 180.0
    sc.sun = (1.05, 0.72, 0.42)
    sc.sun_dir = vc.norm((-0.55, 0.62, 0.55))
    sc.amb = 0.279
    sc.add((-60, -1.0, -60), (60, 0.0, 60), P['grass_d'], tex=props.TX_GRASS_TOP, pitch=0.8)
    # podium
    sc.add((-2.6, 0.0, -2.6), (2.6, 0.35, 2.6), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04)
    sc.add((-2.0, 0.35, -2.0), (2.0, 0.62, 2.0), P['stone_l'], tex=props.TX_STONEBRICK, bevel=0.04)
    sc.add((-1.5, 0.62, -1.5), (1.5, 0.85, 1.5), P['stone'], tex=props.TX_STONEBRICK, bevel=0.04)
    # the hero
    hero_yaw = math.pi + 0.22
    props.build_character(sc, 'techno', (0.0, 0.85, 0.0), hero_yaw, scale=1.15, seed=2,
                          torso=None)
    sword_prop(sc, (0.0, 0.85, 0.0), hero_yaw, hand_side=1, blade='netherite', angle=0.05)
    # the castle silhouette behind
    props.build_castle(sc, (0, 0, -62))
    # crowd silhouettes: full little characters, front sector kept clear
    rnd = random.Random(5)
    cols = [P['black'], P['navy'], P['purple'], P['red'], P['cyan'], P['white']]
    for i in range(30):
        a = rnd.uniform(0.85, 2 * math.pi - 0.85)
        r = rnd.uniform(8.5, 18.0)
        px = math.sin(a) * r
        pz = math.cos(a) * r
        yaw = math.atan2(-px, -pz)
        build_crowd_player(sc, (px, 0.0, pz), yaw, rnd.choice(cols), rnd.choice(cols),
                           scale=0.95)
    for i in range(7):
        a2 = rnd.uniform(2.3, 4.0)
        r2 = rnd.uniform(4.6, 6.4)
        px, pz = math.sin(a2) * r2, math.cos(a2) * r2
        build_crowd_player(sc, (px, 0.0, pz), math.atan2(-px, -pz),
                           mixc(rnd.choice(cols), (0.1, 0.1, 0.1), 0.3),
                           mixc(rnd.choice(cols), (0.1, 0.1, 0.1), 0.3), scale=0.9)
    sc.build()
    return sc


def mixc(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def shot_podium(t):
    if 'sc' not in podium_cache:
        podium_cache['sc'] = _build_podium()
    sc = podium_cache['sc']
    u = t / 3.0
    a = lerp(0.10, 0.42, ease(u))
    eye = (math.sin(a) * 8.2, lerp(1.35, 1.60, ease(u)), math.cos(a) * 8.2)
    tgt = (0.0, 1.85, 0.0)
    return sc, dict(eye=eye, target=tgt, fov=42)


# ===========================================================================
#  gameplay views (38.5 - 60)
# ===========================================================================
gp_cache = {}


def _build_gameplay():
    sc = vc.Scene(step=2.0)
    sc.sky = (0.30, 0.50, 0.88)
    sc.fog = (0.56, 0.70, 0.90)
    sc.fogd = 260.0
    sc.sun = (1.00, 0.94, 0.78)
    sc.sun_dir = vc.norm((0.40, 0.82, 0.42))
    sc.amb = 0.18
    sc.gnd = (0.10, 0.11, 0.08)
    props.build_arena(sc, (0, 0, 0))
    # inside the courtyard: trees + players running
    for (px, pz, s) in [(-11.0, -11.0, 1.35), (11.5, -10.5, 1.45), (-12.0, 11.0, 1.25)]:
        build_oak(sc, (px, 0.1, pz), size=s, seed=int(abs(px * 11 + pz * 3)))
    rnd = random.Random(21)
    presets = ['scarlet', 'herobrine', 'demon_king', 'necromancer', 'the_golem', 'monarch',
               'techno', 'night', 'nike', 'phantom', 'checkers', 'jack', 'tvhead', 'stargirl']
    spots = [(-5.0, -7.5), (4.2, -8.6), (-8.4, 2.0), (7.8, 0.4), (0.4, -11.5), (-3.4, 7.4),
             (9.4, -3.4), (-9.8, -7.0), (2.4, 8.8), (11.4, 5.4), (-11.4, 8.6), (12.4, -8.4),
             (-2.5, -12.8), (5.5, -12.2), (-6.4, 3.2), (3.6, 5.2)]
    for i, (px, pz) in enumerate(spots):
        yaw = rnd.uniform(0, 6.28)
        if abs(px) < 2.2 and -13.0 < pz < 2.0:
            continue      # keep the first-person lane empty
        props.build_character(sc, presets[i % len(presets)], (px, 0.28, pz), yaw, scale=1.0,
                              seed=i, anim=dict(phase=rnd.uniform(0, 6.28),
                                                swing=rnd.uniform(0.4, 0.9)))
    # chest in a niche
    sc.add((6.2, 0.18, -9.4), (7.6, 1.02, -8.0), (0.46, 0.31, 0.16), tex=props.TX_PLANKS, bevel=0.03)
    sc.add((6.17, 1.02, -9.43), (7.63, 1.13, -7.97), (0.52, 0.38, 0.19), tex=props.TX_PLANKS,
           bevel=0.02)
    for zz in (-9.35, -8.65):
        sc.add((6.14, 0.30, zz - 0.045), (7.66, 1.10, zz + 0.045), (0.62, 0.62, 0.64),
               tex=props.TX_METAL, spec=0.6, rough=0.4)
    sc.add((6.86, 0.62, -8.03), (6.94, 0.86, -7.99), P['gold'], tex=props.TX_GOLD, spec=0.6)
    sc.build()
    return sc


def shot_hardcore(t):
    """title-card establishing shot (42.35 - 46.2): slow push over the spawn plaza"""
    if 'sc' not in gp_cache:
        gp_cache['sc'] = _build_gameplay()
    sc = gp_cache['sc']
    u = (t - 42.35) / 3.85
    eye = (lerp(-14.5, -13.2, ease(u)), lerp(5.4, 5.0, ease(u)), lerp(9.0, 7.4, ease(u)))
    tgt = (lerp(1.0, 0.4, ease(u)), 1.2, lerp(-5.0, -5.6, ease(u)))
    return sc, dict(eye=eye, target=tgt, fov=52)


def shot_gameplay_1(t):
    """walk forward out of the spawn ring (38.5 - 46)"""
    if 'sc' not in gp_cache:
        gp_cache['sc'] = _build_gameplay()
    sc = gp_cache['sc']
    u = (t - 38.5) / 7.5
    z = lerp(11.5, 1.0, ease(u * 1.05))
    eye = (math.sin(u * 1.9) * 1.1, 2.05 + math.sin(t * 6.8) * 0.035, z)
    yaw = lerp(0.06, -0.22, ease(u)) + math.sin(t * 1.3) * 0.05
    tgt = (eye[0] + math.sin(yaw) * 6, 1.72 + math.sin(t * 3.3) * 0.10, z - math.cos(yaw) * 6)
    return sc, dict(eye=eye, target=tgt, fov=66)


def shot_gameplay_2(t):
    """run across the plaza (46 - 52.5)"""
    if 'sc' not in gp_cache:
        gp_cache['sc'] = _build_gameplay()
    sc = gp_cache['sc']
    u = (t - 46.0) / 6.5
    z = lerp(1.0, -7.5, ease(u))
    eye = (lerp(-1.6, 3.4, ease(u)), 2.0 + math.sin(t * 9.0) * 0.055, z)
    yaw = lerp(-0.42, 0.30, ease(u)) + math.sin(t * 1.1) * 0.06
    tgt = (eye[0] + math.sin(yaw) * 6, 1.70 + math.sin(t * 2.7) * 0.05, z - math.cos(yaw) * 6)
    return sc, dict(eye=eye, target=tgt, fov=68)


def shot_gameplay_3(t):
    """open the chest (52.5 - 56.5)"""
    if 'sc' not in gp_cache:
        gp_cache['sc'] = _build_gameplay()
    sc = gp_cache['sc']
    u = (t - 52.5) / 4.0
    eye = (lerp(6.35, 6.55, ease(u)), lerp(2.35, 2.15, ease(u)), lerp(-4.05, -4.35, ease(u)))
    tgt = (6.9, 0.72, -8.8)
    return sc, dict(eye=eye, target=tgt, fov=72)


def shot_gameplay_4(t):
    """look up: another player looms (56.5 - 60)"""
    if 'sc' not in gp_cache:
        gp_cache['sc'] = _build_gameplay()
    sc = gp_cache['sc']
    u = (t - 56.5) / 3.5
    eye = (lerp(6.9, 6.2, ease(u)), 1.72, lerp(-6.6, -5.4, ease(u)))
    tgt = (lerp(3.0, 1.0, ease(u)), 1.95, -12.0)
    return sc, dict(eye=eye, target=tgt, fov=70)
