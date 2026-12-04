import sys, time, os
sys.path.insert(0, "recon")
import numpy as np
from worldio import World, Frame, render_frames
import textures as T

# --- world ---
W, H, D = 96, 48, 96
w = World(W, H, D)
grass_top = T.grass_top(); grass_side = T.grass_side(); dirt = T.dirt()
t_grass = w.add_type(grass_top, grass_side, dirt)
t_stone = w.add_type(T.stone())
t_planks = w.add_type(T.planks((160, 120, 76)))
t_leaves = w.add_type(T.leaves((60, 130, 50)))
t_log = w.add_type(T.log_top((120, 90, 55), (170, 140, 95)), T.log_side((100, 75, 45), (160, 130, 90)))
t_water = w.add_type(T.water())
t_path = w.add_type(T.path_top(), T.path_top(), T.path_top())

# terrain: flat ground y=0..8 (grass top at y=8)
w.fill(0, 0, 0, W-1, 8, D-1, t_grass)
# a stone structure
w.box(30, 9, 40, 14, 8, 3, t_stone)
w.box(30, 17, 40, 14, 1, 3, t_planks)
# a tree
w.box(60, 9, 30, 3, 8, 3, t_log)
w.box(57, 17, 27, 9, 5, 9, t_leaves)
# water pond
w.fill(10, 8, 60, 30, 8, 80, t_water)
w.fill(10, 7, 60, 30, 7, 80, t_stone)

# skin
skin = T.make_skin((30, 30, 34), face=dict(skin=(220, 180, 150), eye_l=(60, 60, 200), mouth=(120, 60, 60)), hair=(40, 40, 48), seed=5)
skin_i = w.add_skin(skin)
# item sword
sword_i = w.add_item(T.item_sword())
w.write("recon/out/smoke_world.bin")

# --- frame ---
f = Frame("recon/out/smoke_000.png", 960, 540)
# camera at (16, 14, 10) looking toward +z-ish (yaw ~30 deg), pitch -10
f.add_cam(16.5, 14.0, 10.0, 35.0, -8.0, 55.0)
f.sun = (0.45, 0.75, 0.3, 1.05, 0.98, 0.9, 1.1)
f.sky = (0.28, 0.58, 0.85, 0.72, 0.87, 0.95, 0.42, 0.5, 0.58)
f.fog = (0.78, 0.88, 0.95, 0.004)
f.shade = (1.0, 0.5, 0.68, 0.84)
f.shadow = (1, 1, 2, 0.06, 0.9)
# clouds
cl = np.zeros((64, 64), np.uint8)
cl[10:20, 5:25] = 255; cl[30:38, 35:60] = 255
w2 = None
# need cloud in world: rewrite world with cloud
w.set_cloud(cl)
w.write("recon/out/smoke_world.bin")
f.cloud = (120.0, 0.004, 0.0, 0.0, 1.0, 1.0, 1.0, 0.9)
# character: boxes at (45, 9, 55) facing camera
import math
px, py, pz = 45.5, 9.0, 55.0
yaw = 200.0
def char_boxes(px, py, pz, yaw, skin_i):
    # Minecraft proportions: legs 12px(0.75), body 12px tall(0.75), head 8px(0.5); widths: legs/body 4px(0.25), arms 4px
    boxes = []
    # pivot at feet center
    def add(lc, half, uv, yaw_off=0, pitch=0):
        boxes.append(dict(pivot=(px, py, pz), yaw=yaw+yaw_off, pitch=pitch,
                          lc=lc, half=half, skin=skin_i, uv=uv))
    head_uv = [(8,0,8,8),(16,0,8,8),(0,8,8,8),(8,8,8,8),(16,8,8,8),(24,8,8,8)]
    body_uv = [(20,0,8,4),(28,0,8,4),(16,4,4,12),(20,4,8,12),(28,4,4,12),(32,4,8,12)]
    rarm_uv = [(44,0,8,4),(52,0,8,4),(40,4,4,12),(44,4,4,12),(48,4,4,12),(52,4,4,12)]
    rleg_uv = [(4,0,8,4),(12,0,8,4),(0,4,4,12),(4,4,4,12),(8,4,4,12),(12,4,4,12)]
    add((0, 1.5, 0), (0.125, 0.75, 0.125), rleg_uv)          # left leg (same uv ok)
    add((0, 1.5, 0), (0.125, 0.75, 0.125), rleg_uv)
    add((0, 2.25, 0), (0.25, 0.75, 0.125), body_uv)
    add((0, 3.375, 0), (0.25, 0.25, 0.25), head_uv)
    add((0, 2.25, 0), (0.125, 0.75, 0.125), rarm_uv)
    add((0, 2.25, 0), (0.125, 0.75, 0.125), rarm_uv)
    return boxes
for b in char_boxes(px, py, pz, yaw, skin_i):
    f.boxes.append(b)
# fix leg/arm offsets (left/right): redo properly
f.boxes = []
s = math.sin(math.radians(yaw)); c = math.cos(math.radians(yaw))
def off(dx, dz):  # local (x right, z forward) to world
    return (px + dx*c + dz*s, pz - dx*s + dz*c)
lx, lz = off(-0.125, 0); rx, rz = off(0.125, 0)
f.boxes.append(dict(pivot=(lx, py, lz), yaw=yaw, lc=(0,1.5,0), half=(0.125,0.75,0.125), skin=skin_i,
                    uv=[(4,0,8,4),(12,0,8,4),(0,4,4,12),(4,4,4,12),(8,4,4,12),(12,4,4,12)]))
f.boxes.append(dict(pivot=(rx, py, rz), yaw=yaw, lc=(0,1.5,0), half=(0.125,0.75,0.125), skin=skin_i,
                    uv=[(4,0,8,4),(12,0,8,4),(0,4,4,12),(4,4,4,12),(8,4,4,12),(12,4,4,12)]))
f.boxes.append(dict(pivot=(px, py, pz), yaw=yaw, lc=(0,2.25,0), half=(0.25,0.75,0.125), skin=skin_i,
                    uv=[(20,0,8,4),(28,0,8,4),(16,4,4,12),(20,4,8,12),(28,4,4,12),(32,4,8,12)]))
f.boxes.append(dict(pivot=(px, py, pz), yaw=yaw, lc=(0,3.375,0), half=(0.25,0.25,0.25), skin=skin_i,
                    uv=[(8,0,8,8),(16,0,8,8),(0,8,8,8),(8,8,8,8),(16,8,8,8),(24,8,8,8)]))
lax, laz = off(-0.375, 0); rax, raz = off(0.375, 0)
f.boxes.append(dict(pivot=(lax, py+3.0, laz), yaw=yaw, lc=(0,-0.375,0), half=(0.125,0.375,0.125), skin=skin_i, pitch=-30,
                    uv=[(44,0,8,4),(52,0,8,4),(40,4,4,12),(44,4,4,12),(48,4,4,12),(52,4,4,12)]))
f.boxes.append(dict(pivot=(rax, py+3.0, raz), yaw=yaw, lc=(0,-0.375,0), half=(0.125,0.375,0.125), skin=skin_i, pitch=40,
                    uv=[(44,0,8,4),(52,0,8,4),(40,4,4,12),(44,4,4,12),(48,4,4,12),(52,4,4,12)]))
# sword quad in right hand
hx, hz = off(0.5, 0.3)
f.quads.append(dict(c=(hx, py+2.6, hz), u=(0.35,0,0), v=(0,0.35,0), item=sword_i, tint=(1,1,1)))

t0=time.time()
rc = render_frames("recon/out/smoke_world.bin", [f], "recon/out", workers=1, engine="recon/engine/voxrender")
print("rc", rc, "time", time.time()-t0)
print(os.path.exists("recon/out/smoke_000.png"))
