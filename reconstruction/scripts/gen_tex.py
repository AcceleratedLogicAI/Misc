#!/usr/bin/env python3
"""Procedural Minecraft-style 16x16 textures."""
import numpy as np, os, sys
from PIL import Image

OUT = '/home/user/Misc/reconstruction/assets/tex'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1337)

TEX = 16
def base(fill):
    a = np.zeros((TEX,TEX,3), np.uint8); a[:] = fill; return a

def noise(a, lo, hi):
    n = rng.integers(lo, hi+1, a.shape[:2]).astype(np.int16)
    return np.clip(a.astype(np.int16) + n[:,:,None] - (lo+hi)//2, 0, 255).astype(np.uint8)

def save(name, arr):
    arr.tofile(f'{OUT}/{name}.raw')  # raw RGB bytes, 16*16*3
    Image.fromarray(arr).save(f'{OUT}/{name}.png')
    return name

def grass_top():
    a = np.zeros((16,16,3), np.uint8)
    a[:] = (110, 168, 64)
    for _ in range(170):
        x,y = rng.integers(0,16,2); s = rng.integers(-38, 38)
        a[y,x] = np.clip(a[y,x].astype(np.int16)+s,0,255)
    for _ in range(18):
        x,y = rng.integers(0,16,2)
        a[y,x] = (140, 190, 70) if rng.random() < 0.5 else (70, 130, 48)
    return a

def grass_side():
    a = base((134, 96, 67))  # dirt
    a = noise(a, -8, 8)
    top = np.zeros((16,16), bool); top[:4,:] = True
    # jagged grass fringe
    fringe = rng.integers(3, 6, 16)
    for x in range(16):
        top[:fringe[x], x] = True
    ga = np.zeros((16,16,3), np.uint8); ga[:] = (96,176,60)
    ga = noise(ga, -15, 15)
    a[top] = ga[top]
    return a

def dirt():
    return noise(base((134,96,67)), -12, 12)

def stone():
    return noise(base((128,128,128)), -10, 10)

def cobblestone():
    a = np.zeros((16,16,3), np.uint8); a[:] = (110,110,110)
    # draw a few rounded stones
    stones = [(1,1,5,4),(8,0,6,5),(0,7,4,5),(6,6,6,6),(13,6,3,6),(1,12,6,4),(8,12,7,4)]
    for (x,y,w,h) in stones:
        shade = rng.integers(120, 165)
        for yy in range(y, min(16,y+h)):
            for xx in range(x, min(16,x+w)):
                d = abs(xx-(x+w/2))/ (w/2) + abs(yy-(y+h/2))/(h/2)
                v = shade - int(30*d)
                a[yy,xx] = (v,v,v)
    return a

def mossy_cobble():
    a = cobblestone()
    ga = np.zeros((16,16,3), np.uint8); ga[:]=(96,150,60)
    m = rng.random((16,16)) < 0.25
    a[m] = (a[m].astype(np.int16)*0.5 + ga[m]*0.5).astype(np.uint8)
    return a

def stone_bricks():
    a = np.zeros((16,16,3), np.uint8); a[:] = (120,120,120)
    a = noise(a, -8, 8)
    # mortar lines
    for y in (7, 15): a[y,:] = (80,80,80)
    off = 4
    a[0:8, 7] = (80,80,80); a[0:8,15] = (80,80,80)
    a[8:16, 3] = (80,80,80); a[8:16,11] = (80,80,80)
    return a

def cut_sandstone():
    a = np.zeros((16,16,3), np.uint8); a[:] = (216, 203, 155)
    a = noise(a, -6, 6)
    for y in (7, 15): a[y,:] = (178,166,120)
    a[0:8, 7] = (178,166,120); a[8:16, 3] = (178,166,120); a[8:16, 12] = (178,166,120)
    return a

def quartz_block():
    return noise(base((236, 233, 226)), -4, 4)

def bricks():
    a = np.zeros((16,16,3), np.uint8); a[:] = (150, 97, 83)
    a = noise(a, -8, 8)
    for y in (3, 7, 11, 15): a[y,:] = (188, 175, 160)
    a[0:4, 7] = (188,175,160); a[0:4, 15] = (188,175,160)
    a[4:8, 3] = (188,175,160); a[4:8, 11] = (188,175,160)
    a[8:12, 7] = (188,175,160); a[8:12, 15] = (188,175,160)
    a[12:16, 3] = (188,175,160); a[12:16, 11] = (188,175,160)
    return a

def planks():
    a = np.zeros((16,16,3), np.uint8); a[:] = (162, 130, 78)
    a = noise(a, -12, 12)
    for y in (3, 7, 11, 15): a[y,:] = (110, 88, 52)
    return a

def log_side():
    a = np.zeros((16,16,3), np.uint8); a[:] = (102, 81, 50)
    for x in range(0,16,4):
        w = rng.integers(2,4)
        a[:, x:x+w] = np.clip(a[:, x:x+w].astype(np.int16) + rng.integers(-15,15),0,255)
    a = noise(a, -6, 6)
    return a

def log_top():
    a = np.zeros((16,16,3), np.uint8)
    cx, cy = 8, 8
    for y in range(16):
        for x in range(16):
            d = max(abs(x-cx), abs(y-cy))
            if d % 3 == 0: a[y,x] = (110, 88, 52)
            elif d % 3 == 1: a[y,x] = (162, 130, 78)
            else: a[y,x] = (102, 81, 50)
    return a

def spruce_log_side():
    a = np.zeros((16,16,3), np.uint8); a[:] = (58, 42, 24)
    for x in range(0,16,3):
        a[:, x] = np.clip(a[:, x].astype(np.int16) + rng.integers(-10,10),0,255)
    return noise(a, -5, 5)

def leaves():
    a = np.zeros((16,16,3), np.uint8)
    a[:] = (56, 144, 56)
    m = rng.random((16,16)) < 0.22
    a[m] = (30, 90, 30)
    m2 = rng.random((16,16)) < 0.15
    a[m2] = (86, 180, 76)
    return a

def spruce_leaves():
    a = np.zeros((16,16,3), np.uint8); a[:] = (46, 101, 54)
    cells = rng.random((8,8))
    for cy in range(8):
        for cx in range(8):
            v = cells[cy,cx]
            col = (28, 66, 36) if v < 0.3 else ((62, 122, 68) if v > 0.82 else (46, 101, 54))
            a[cy*2:cy*2+2, cx*2:cx*2+2] = col
    return a

def tall_grass():
    a = base((0,0,0))
    for _ in range(60):
        x = rng.integers(0,16); h = rng.integers(6,16)
        shade = rng.integers(70, 150)
        a[16-h:, x] = (shade//2, shade, 40)
    return a

def flower_yellow():
    a = base((0,0,0))
    a[10:,7:9] = (60,120,40)
    a[4:8,6:11] = (250, 210, 60)
    a[5:7,7:9] = (240, 160, 30)
    return a

def flower_red():
    a = base((0,0,0))
    a[10:,7:9] = (60,120,40)
    a[4:8,6:11] = (210, 40, 40)
    a[5:7,7:9] = (240, 220, 80)
    return a

def sand_path():
    return noise(base((215, 201, 140)), -10, 10)

def gravel_dirt():
    return noise(base((136, 120, 110)), -18, 18)

def snow():
    return noise(base((245, 250, 252)), -4, 4)

def gold_block():
    return noise(base((250, 210, 60)), -8, 8)

def iron_sword():
    a = base((0,0,0))
    # diagonal blade
    for i in range(9):
        x = 2+i; y = 13-i
        a[y,x] = (232,232,236)
        if i<6: a[y,x+1 if x+1<16 else x] = (190,190,200)
    # guard
    a[4,10] = (120, 96, 60); a[5,11] = (120,96,60); a[3,9] = (120,96,60)
    # handle
    a[2,12] = (90, 66, 40); a[1,13] = (90, 66, 40); a[0,14] = (70, 50, 30)
    a[13,0] = (232,232,236)
    return a

def stone_pedestal():
    return stone_bricks()

def hay():
    a = np.zeros((16,16,3), np.uint8); a[:] = (200, 175, 60)
    a = noise(a, -15, 15)
    for y in (0, 7, 15): a[y,:] = (150, 128, 40)
    return a

def conveyor_stone():  # gray with lines
    a = stone()
    for y in range(0,16,4): a[y,:] = np.clip(a[y,:].astype(np.int16)-18,0,255)
    return a

# ---- GUI textures (chest screen drawn with rects in overlay step instead) ----


def tiles():
    a = np.zeros((16,16,3), np.uint8); a[:] = (206, 196, 178)
    a = noise(a, -8, 8)
    for y in (7, 15): a[y,:] = (150, 142, 128)
    for x in (7, 15): a[:,x] = (150, 142, 128)
    return a

def teal_stone():
    a = np.zeros((16,16,3), np.uint8); a[:] = (56, 102, 98)
    a = noise(a, -9, 9)
    for y in (7, 15): a[y,:] = (36, 70, 66)
    a[0:8, 7] = (36,70,66); a[8:16, 3] = (36,70,66); a[8:16, 12] = (36,70,66)
    return a

def sandstone_bricks():
    a = np.zeros((16,16,3), np.uint8); a[:] = (206, 186, 132)
    a = noise(a, -7, 7)
    for y in (7, 15): a[y,:] = (160, 142, 96)
    a[0:8, 7] = (160,142,96); a[8:16, 3] = (160,142,96); a[8:16, 12] = (160,142,96)
    return a

def write_all():
    texes = {
        'grass_top': grass_top(), 'grass_side': grass_side(), 'dirt': dirt(),
        'stone': stone(), 'cobblestone': cobblestone(), 'mossy_cobble': mossy_cobble(),
        'stone_bricks': stone_bricks(), 'cut_sandstone': cut_sandstone(),
        'quartz_block': quartz_block(), 'bricks': bricks(),
        'planks': planks(), 'log_side': log_side(), 'log_top': log_top(),
        'spruce_log_side': spruce_log_side(), 'leaves': leaves(), 'spruce_leaves': spruce_leaves(),
        'tall_grass': tall_grass(), 'flower_yellow': flower_yellow(), 'flower_red': flower_red(),
        'sand_path': sand_path(), 'gravel': gravel_dirt(), 'snow': snow(),
        'hay': hay(), 'conveyor_stone': conveyor_stone(),
        'gold_block': gold_block(), 'iron_sword': iron_sword(),
        'tiles': tiles(), 'teal_stone': teal_stone(), 'sandstone_bricks': sandstone_bricks(),
        'tall_grass': tall_grass(), 'flower_yellow': flower_yellow(), 'flower_red': flower_red(),
        'log_top_s': log_top(),
    }
    for k,v in texes.items(): save(k, v)
    print('wrote', len(texes), 'textures to', OUT)

if __name__ == '__main__':
    write_all()

# appended: timber_wall (v2)
def timber_wall():
    """Cream plaster with dark timber frame (Tudor style)."""
    a = np.zeros((16,16,3), np.uint8)
    a[:] = (226, 214, 188)
    noise(a, -9, 9)
    a = noise(a, 6, 12) if False else a
    # plaster noise
    n = rng.integers(-12, 12, (16,16)).astype(np.int16)
    a = np.clip(a.astype(np.int16) + n[:,:,None], 0, 255).astype(np.uint8)
    d = (74, 52, 36)
    a[0:2,:] = d; a[14:16,:] = d; a[:,0:2] = d; a[:,14:16] = d   # frame border
    a[7:9,:] = d                                                  # mid rail
    a[:,7:9] = d                                                  # mid post
    return a

def write_extra():
    save('timber_wall', timber_wall())
    print('timber_wall written')

if __name__ == '__main__' and '--extra' in sys.argv:
    write_extra()
