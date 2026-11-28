#!/usr/bin/env python3
"""Procedural Minecraft character skins (16x16 faces/torsos as PNGs)."""
import numpy as np, os
from PIL import Image, ImageDraw

OUT = '/home/user/Misc/reconstruction/assets/skins'
os.makedirs(OUT, exist_ok=True)
S = 16

def img(fill=(0,0,0,0)):
    im = Image.new('RGB', (S,S), fill); return im

def save(name, im):
    im.save(f'{OUT}/{name}.png'); im2 = im.convert('RGB'); im2.tobytes() and None
    np.asarray(im2).tofile(f'{OUT}/{name}.raw')

def grad(im, top, bot):
    d = ImageDraw.Draw(im)
    for y in range(S):
        t = y/(S-1)
        c = tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3))
        d.line([(0,y),(S,y)], fill=c)

def noise_img(im, amt=8, seed=0):
    rng = np.random.default_rng(seed)
    a = np.asarray(im).astype(np.int16) + rng.integers(-amt, amt+1, (S,S,1))
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))

# ---------- ZACK: dark suit, pale teal face, black/blue hair ----------
def zack_face():
    im = img((20,24,34)); d = ImageDraw.Draw(im)
    # face lower: teal-blue gradient
    for y in range(5,16):
        t = (y-5)/10
        c = (int(70+30*t), int(150+40*t), int(165+30*t))
        d.line([(0,y),(S,y)], fill=c)
    # hair top
    d.rectangle([0,0,15,6], fill=(16,20,30))
    d.rectangle([0,6,15,7], fill=(40,50,66))
    # hair strands
    for x,h in [(2,9),(5,8),(9,10),(12,8)]:
        d.line([(x,5),(x,h)], fill=(22,28,40), width=1)
    # eyes: dark vertical sunglasses-like
    d.rectangle([3,9,6,11], fill=(8,10,14)); d.rectangle([9,9,12,11], fill=(8,10,14))
    return im

def zack_hair_top():
    im = img((16,20,30)); d = ImageDraw.Draw(im)
    d.rectangle([0,0,15,15], fill=(14,18,28))
    for i in range(0,16,3): d.line([(i,0),(i+1,15)], fill=(24,30,44))
    return im

def zack_torso():
    im = img((18,18,22)); d = ImageDraw.Draw(im)
    # black suit with white shirt triangle + black tie
    d.polygon([(6,0),(9,0),(7.5,9)], fill=(235,235,235))
    d.rectangle([7,2,8,10], fill=(10,10,12))
    # red flower lapel
    d.ellipse([10,3,12,5], fill=(180,30,40))
    # subtle shading
    return noise_img(im, 4, 1)

def zack_limb():
    im = img((18,18,22)); d = ImageDraw.Draw(im)
    d.rectangle([0,13,15,15], fill=(230,230,230))  # white cuff
    return noise_img(im, 4, 2)

def zack_leg():
    return noise_img(img((18,18,22)), 4, 3)

# ---------- REDCAP ("Sword4000"): red cap, checkered mouth, blue torso, red plaid legs ----------
def redcap_face():
    im = img((240,240,240)); d = ImageDraw.Draw(im)
    # top: red cap
    d.rectangle([0,0,15,5], fill=(200,32,32))
    d.rectangle([0,5,15,6], fill=(150,20,20))
    # white panel middle
    d.rectangle([0,6,15,9], fill=(245,245,245))
    # eyes
    d.rectangle([3,7,5,8], fill=(20,20,20)); d.rectangle([10,7,12,8], fill=(20,20,20))
    # yellow-black checkered band
    for y in range(10,16):
        for x in range(16):
            on = ((x+y*2)//2 + x//2) % 2 == 0
            im.putpixel((x,y), (30,30,30) if on else (240,220,60))
    return im

def redcap_top():
    im = img((200,32,32)); d = ImageDraw.Draw(im)
    d.ellipse([4,4,11,11], fill=(180,25,25))
    return im

def redcap_torso():
    im = img((40,40,190)); d = ImageDraw.Draw(im)
    d.rectangle([0,0,15,15], fill=(45,45,195))
    return noise_img(im, 6, 4)

def redcap_leg():
    im = img((200,30,30)); d = ImageDraw.Draw(im)
    # buffalo plaid: dark grid
    for y in range(0,16,4): d.rectangle([0,y,15,y+1], fill=(120,15,15))
    for x in range(0,16,4): d.rectangle([x,0,x+1,15], fill=(120,15,15))
    return im

# ---------- WHITEHOOD: white hoodie, black visor face ----------
def whitehood_face():
    im = img((245,245,245)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2,4,13,12], 3, fill=(12,12,14))
    return im

def whitehood_top():
    im = img((245,245,245)); d = ImageDraw.Draw(im)
    d.rectangle([0,0,15,15], fill=(240,240,240))
    return noise_img(im, 3, 5)

def whitehood_torso():
    im = img((245,245,245)); d = ImageDraw.Draw(im)
    d.line([(6,2),(6,10)], fill=(20,20,20), width=1)
    d.line([(9,2),(9,10)], fill=(20,20,20), width=1)
    d.rectangle([6,10,9,12], fill=(20,20,20))
    return noise_img(im, 3, 6)

def whitehood_limb():
    return noise_img(img((245,245,245)), 3, 7)

def whitehood_leg():
    return noise_img(img((240,240,240)), 3, 8)

# ---------- PKING: purple king, gold crown, navy suit, red tie ----------
def pking_face():
    im = img((120,60,200)); d = ImageDraw.Draw(im)
    grad(im, (150,80,225), (95,40,180))
    # angular black eyes
    d.polygon([(3,6),(6,6),(7,8),(3,8)], fill=(15,10,25))
    d.polygon([(12,6),(9,6),(8,8),(12,8)], fill=(15,10,25))
    d.rectangle([7,10,8,11], fill=(15,10,25))  # nose
    d.line([(4,13),(11,13)], fill=(15,10,25), width=1)  # mouth
    # crown band bottom edge? crown drawn as separate box
    return im

def pking_crown():
    im = img((240,200,60)); d = ImageDraw.Draw(im)
    d.rectangle([0,10,15,15], fill=(220,175,45))
    for x in (1,4,8,12):
        d.rectangle([x,2,x+1,10], fill=(250,215,80))
    return im

def pking_torso():
    im = img((28,28,52)); d = ImageDraw.Draw(im)
    d.polygon([(5,0),(10,0),(8,5),(7,5)], fill=(240,240,240))  # white collar
    d.rectangle([7,3,8,12], fill=(170,25,35))  # red tie
    d.rectangle([7,8,8,9], fill=(28,28,52))
    d.rectangle([4,9,5,10], fill=(10,10,20)); d.rectangle([10,9,11,10], fill=(10,10,20))  # buttons
    return noise_img(im, 4, 9)

def pking_limb():
    im = img((28,28,52)); d = ImageDraw.Draw(im)
    d.rectangle([0,11,15,13], fill=(235,235,245))
    d.rectangle([0,13,15,15], fill=(130,70,210))
    return noise_img(im, 4, 10)

def pking_leg():
    im = img((28,28,52)); d = ImageDraw.Draw(im)
    d.rectangle([0,12,15,15], fill=(15,15,30))  # shoes
    d.rectangle([0,14,15,15], fill=(230,230,235))  # white soles
    return noise_img(im, 4, 11)

# ---------- BLACKRED: black with red eyes, red stripes ----------
def blackred_face():
    im = img((10,10,12)); d = ImageDraw.Draw(im)
    d.rectangle([3,6,6,8], fill=(230,30,40)); d.rectangle([9,6,12,8], fill=(230,30,40))
    d.line([(7,10),(7,12)], fill=(60,15,20))
    # red hood fringe
    d.rectangle([0,0,15,3], fill=(20,12,14))
    return im

def blackred_torso():
    im = img((14,14,16)); d = ImageDraw.Draw(im)
    d.rectangle([0,11,15,12], fill=(220,220,225))  # white belt line
    return noise_img(im, 4, 12)

def blackred_leg():
    im = img((14,14,16)); d = ImageDraw.Draw(im)
    d.line([(4,0),(4,15)], fill=(150,20,30), width=2)
    d.line([(11,0),(11,15)], fill=(150,20,30), width=2)
    d.rectangle([0,12,15,15], fill=(10,10,10))
    return im

def blackred_limb():
    im = img((14,14,16)); d = ImageDraw.Draw(im)
    d.rectangle([0,13,15,15], fill=(200,200,205))
    return im

# ---------- PUMPKIN: orange pumpkin head ----------
def pumpkin_face():
    im = img((200,110,30)); d = ImageDraw.Draw(im)
    for x in range(0,16,3):
        d.line([(x,0),(x,15)], fill=(150,80,20))
    d.rectangle([3,5,6,8], fill=(250,220,80)); d.rectangle([9,5,12,8], fill=(250,220,80))  # glowing eyes
    d.line([(5,11),(10,11)], fill=(250,220,80), width=1)
    return im

def pumpkin_torso():
    return noise_img(img((35,32,30)), 4, 13)

# ---------- ZEBRA: striped shirt, yellow/black hat ----------
def zebra_face():
    im = img((210,180,140)); d = ImageDraw.Draw(im)
    d.rectangle([0,0,15,4], fill=(230,200,40))
    d.rectangle([0,2,15,3], fill=(20,20,20))
    d.rectangle([3,8,6,10], fill=(20,20,20)); d.rectangle([9,8,12,10], fill=(20,20,20))
    return im

def zebra_torso():
    im = img((230,230,230)); d = ImageDraw.Draw(im)
    for y in range(0,16,4): d.rectangle([0,y,15,y+1], fill=(25,25,25))
    return im

def zebra_leg():
    return noise_img(img((40,55,60)), 5, 14)

# ---------- SNAKE RUNNER (S2): purple/blue stripes, skull face, red bowtie ----------
def snake_face():
    im = img((40,40,80)); d = ImageDraw.Draw(im)
    grad(im, (70,60,150), (30,28,70))
    # white skull mask
    d.rounded_rectangle([2,4,13,12], 2, fill=(235,235,240))
    d.rectangle([4,6,6,9], fill=(10,10,15)); d.rectangle([9,6,11,9], fill=(10,10,15))  # dark eyes
    d.rectangle([5,7,6,8], fill=(220,40,60)); d.rectangle([9,7,10,8], fill=(220,40,60))  # red pupils
    return im

def snake_torso():
    im = img((90,80,180)); d = ImageDraw.Draw(im)
    d.rectangle([5,3,10,7], fill=(200,40,60))  # red bowtie
    for y in range(9,16,3): d.rectangle([0,y,15,y], fill=(60,52,130))
    return noise_img(im, 5, 15)

def snake_limb():
    im = img((90,80,180)); d = ImageDraw.Draw(im)
    for y in range(0,16,4): d.rectangle([0,y,15,y+1], fill=(60,52,130))
    return im

def snake_leg():
    im = img((80,70,165)); d = ImageDraw.Draw(im)
    for y in range(0,16,3): d.rectangle([0,y,15,y+1], fill=(45,40,100))
    return im

# ---------- WHITE KING: white robe, gold crown, brown beard ----------
def wking_face():
    im = img((190,140,100)); d = ImageDraw.Draw(im)
    # beard
    d.rectangle([0,9,15,15], fill=(90,60,35))
    d.rectangle([3,5,6,7], fill=(20,20,20)); d.rectangle([9,5,12,7], fill=(20,20,20))
    return noise_img(im, 5, 16)

def wking_torso():
    im = img((240,240,238)); d = ImageDraw.Draw(im)
    d.rectangle([0,10,15,15], fill=(230,230,225))
    return noise_img(im, 4, 17)

# ---------- DIAMOND ARMOR (enemy in gameplay) ----------
def diamond_face():
    im = img((70,220,215)); d = ImageDraw.Draw(im)
    grad(im, (110,240,230), (30,170,165))
    d.rectangle([3,6,6,9], fill=(10,60,60)); d.rectangle([9,6,12,9], fill=(10,60,60))
    d.rectangle([0,0,15,2], fill=(180,40,40))  # red band helmet
    return im

def diamond_torso():
    im = img((70,220,215)); grad(im, (110,240,230), (40,180,175)); return noise_img(im, 8, 18)

def diamond_limb():
    return diamond_torso().copy()

# ---------- generic tinted gameplay players ----------
def gen_tinted(name, body, leg, seed=0):
    im = img(body); d = ImageDraw.Draw(im)
    d.rectangle([3,5,6,7], fill=(15,15,15)); d.rectangle([9,5,12,7], fill=(15,15,15))
    save(name+'_face', im)
    save(name+'_torso', noise_img(img(body), 8, seed))
    save(name+'_leg', noise_img(img(leg), 8, seed+1))
    save(name+'_limb', noise_img(img(body), 8, seed+2))
    save(name+'_top', img(body))
    save(name+'_bottom', img((30,30,30)))
    save(name+'_side', noise_img(img(body), 8, seed+3))
    save(name+'_back', noise_img(img(body), 8, seed+4))

def write_all():
    chars = {
        'zack': [zack_face(), zack_hair_top(), zack_torso(), zack_limb(), zack_leg()],
        'redcap': [redcap_face(), redcap_top(), redcap_torso(), redcap_torso(), redcap_leg()],
        'whitehood': [whitehood_face(), whitehood_top(), whitehood_torso(), whitehood_limb(), whitehood_leg()],
        'pking': [pking_face(), pking_crown(), pking_torso(), pking_limb(), pking_leg()],
        'blackred': [blackred_face(), None, blackred_torso(), blackred_limb(), blackred_leg()],
        'pumpkin': [pumpkin_face(), None, pumpkin_torso(), pumpkin_torso(), pumpkin_torso()],
        'zebra': [zebra_face(), None, zebra_torso(), zebra_torso(), zebra_leg()],
        'snake': [snake_face(), None, snake_torso(), snake_limb(), snake_leg()],
        'wking': [wking_face(), None, wking_torso(), wking_torso(), wking_torso()],
        'diamond': [diamond_face(), None, diamond_torso(), diamond_limb(), diamond_torso()],
    }
    for name, parts in chars.items():
        face, top, torso, limb, leg = parts
        save(f'{name}_face', face)
        save(f'{name}_side', face)          # head sides = faceish (cheeks), fine for distance
        save(f'{name}_back', noise_img(img((40,40,46)), 4, hash(name)%1000) if top is None else noise_img(img((60,60,66)), 4, hash(name)%1000))
        save(f'{name}_top', top if top is not None else noise_img(img((face.getpixel((8,0)) if face else (80,80,80))), 4, 21))
        save(f'{name}_bottom', img((25,25,28)))
        save(f'{name}_torso', torso)
        save(f'{name}_limb', limb)
        save(f'{name}_leg', leg)
    # generic crowd players
    gen_tinted('teal', (60,200,190), (40,120,120), 31)
    gen_tinted('green', (80,190,80), (50,60,120), 32)
    gen_tinted('orange', (235,130,40), (60,60,80), 33)
    gen_tinted('pink', (240,120,170), (90,60,120), 34)
    gen_tinted('cyan', (80,190,230), (60,80,160), 35)
    gen_tinted('yellow', (235,220,80), (120,80,40), 36)
    print('skins written')

if __name__ == '__main__':
    write_all()
