import os, sys, math, json, glob
import numpy as np
import cv2
from PIL import Image, ImageFont, ImageDraw
from engine import World, PALETTE, AIR, GRASS, DIRT, STONE, SAND, SANDSTONE, WATER, WOOD, LEAVES, PLANKS, BRICK, GOLD, RED, WHITE, DARK, GLASS, TORCH, SKIN, SHIRT, PANTS, HAIR, BLACK, GREEN, BLUE, YELLOW, COBBLE, SNOW, BEDROCK, IRON, LAVA, CARPET, make_camera, project_point

W,H = 1920,1080
FPS = 30
NFRAMES = 1807
RW,RH = 1280,720   # internal 3D render resolution
FONT_ROBOTO = 'fonts/roboto-latin-400-normal.ttf'
FONT_MC = 'fonts/press-start-2p-latin-400-normal.ttf'
_font_cache = {}

def font(path, size):
    k=(path,size)
    if k not in _font_cache:
        _font_cache[k]=ImageFont.truetype(path,size)
    return _font_cache[k]

def text_rgba(text, path, size, color=(255,255,255), xscale=1.0, shadow=None, shadow_off=(2,2)):
    f=font(path,size)
    bbox=f.getbbox(text)
    w=max(1,int(math.ceil(f.getlength(text))))+12
    h=max(1,bbox[3]-bbox[1])+12
    im=Image.new('RGBA',(w,h),(0,0,0,0))
    d=ImageDraw.Draw(im)
    ox=4; oy=4-bbox[1]
    if shadow is not None:
        d.text((ox+shadow_off[0],oy+shadow_off[1]),text,font=f,fill=shadow)
    d.text((ox,oy),text,font=f,fill=color)
    if xscale!=1.0:
        im=im.resize((max(1,int(w*xscale)),h),Image.Resampling.LANCZOS)
    return np.array(im), (ox,oy,bbox, xscale)

def paste(img, rgba, x, y):
    h,w=rgba.shape[:2]
    if x>=W or y>=H or x+w<=0 or y+h<=0: return
    x0=max(0,x); y0=max(0,y); x1=min(W,x+w); y1=min(H,y+h)
    sub=rgba[y0-y:y1-y, x0-x:x1-x]
    alpha=sub[:,:,3:4].astype(np.float32)/255.0
    img[y0:y1,x0:x1]= (img[y0:y1,x0:x1].astype(np.float32)*(1-alpha)+sub[:,:,:3].astype(np.float32)*alpha).astype(np.uint8)

def mc_text(img, text, x, y, scale=2, color=(255,255,255), shadow=True, alpha=1.0):
    size=max(8,int(round(8*scale)))
    sh=(0,0,0,255) if shadow else None
    rgba,meta=text_rgba(text,FONT_MC,size,tuple(color)+(255,),xscale=0.75,shadow=sh,shadow_off=(max(1,scale//2),max(1,scale//2)))
    if alpha<1.0:
        rgba[:,:,3]=(rgba[:,:,3].astype(np.float32)*alpha).astype(np.uint8)
    paste(img,rgba,int(x),int(y))
    return rgba.shape[1], rgba.shape[0]

def roboto_text(img, text, x, y, size=48, color=(255,255,255), alpha=1.0):
    rgba,meta=text_rgba(text,FONT_ROBOTO,size,tuple(color)+(255,),xscale=1.0,shadow=None)
    if alpha<1.0: rgba[:,:,3]=(rgba[:,:,3].astype(np.float32)*alpha).astype(np.uint8)
    paste(img,rgba,int(x),int(y))

def rect_alpha(img, x0,y0,x1,y1, color=(8,8,8), alpha=0.75):
    x0=max(0,int(x0)); y0=max(0,int(y0)); x1=min(W,int(x1)); y1=min(H,int(y1))
    if x1<=x0 or y1<=y0: return
    img[y0:y1,x0:x1]=(img[y0:y1,x0:x1].astype(np.float32)*(1-alpha)+np.array(color,dtype=np.float32)*alpha).astype(np.uint8)

# ---------- captions ----------
CAPTIONS = [
    (0,63,"For years, people have joined Minecraft","servers claiming to be the deadliest"),
    (63,213,"players. But what would happen if 100 of","the real deadliest Minecraft players"),
    (213,363,"were all invited to the same server with","the goal to be the last player standing?"),
    (363,471,"Where to survive, they'll have to create","some of the best traps ever seen in"),
    (471,619,"Minecraft, build secure bases with their","trustworthy teammates, and race to craft"),
    (619,732,"legendary weapons to help prove","themselves as the best players in the"),
    (732,787,"themselves as the best players in the","world. Well, today I dropped 100 players"),
    (787,857,"world. Well, today I dropped 100 players","into this map for the deadliest"),
    (857,1013,"Minecraft Hunger Games of all time. This","was by far my hardest challenge yet and"),
    (1013,1136,"turned out to be one of the craziest","stories I have ever been a part of. But"),
    (1136,1280,"will I be the last one standing in my","third annual Hunger Games? Well, with"),
    (1280,1440,"only one life, 3 years of preparation","was about to be put to the test."),
    (1440,1534,">> Wait, wait. I'm ruining it.",">> Let's go."),
    (1534,1617,">> Oh, this is what I've been waiting all","year for. stuff. Let's get stuff."),
    (1617,1726,">> This is what we've all been waiting for.",">> What is this?"),
    (1726,1790,">> Dead spawn.",">> Where is the chest?"),
    (1790,1807,">> Where are the chest? Oh, they're in the","they're in the very middle."),
]

def controls_visible(i):
    if i<=71: return 1.0
    if i<=74: return max(0.0,1.0-(i-71)/4.0)
    if 1757<=i<=1783: return 1.0
    if 1784<=i<=1786: return max(0.0,1.0-(i-1783)/4.0)
    return 0.0

def draw_captions(img, i):
    cap=None
    for (a,b,l1,l2) in CAPTIONS:
        if a<=i<b: cap=(l1,l2); break
    if cap is None: return
    cv=controls_visible(i)
    yoff=-71*cv
    for li,line in enumerate(cap):
        line=line.strip()
        if not line: continue
        f=font(FONT_ROBOTO,48)
        ox=417; oy=943+58*li+yoff
        adv=f.getlength(line)
        x0=407; x1=ox+adv+15
        y0=oy-1; y1=oy+57
        rect_alpha(img,x0,y0,x1,y1,(8,8,8),0.75)
        # text_rgba places ink top at y+4; want ink top at oy+9
        roboto_text(img,line,ox,oy+9-4,48)

def draw_youtube_ui(img, i, time_str):
    cv_=controls_visible(i)
    if cv_<=0: return
    for y in range(120):
        a=(1-y/120)*0.55*cv_
        img[y]=(img[y].astype(np.float32)*(1-a)).astype(np.uint8)
    roboto_text(img,"100 Players Simulate Minecraft's Deadliest Hunger Games!",11,11,18,alpha=cv_)
    for y in range(980,1080):
        a=(y-980)/100*0.65*cv_
        img[y]=(img[y].astype(np.float32)*(1-a)).astype(np.uint8)
    rect_alpha(img,0,1076,W,1080,(40,40,40),0.5*cv_)
    rect_alpha(img,0,1076,int(W*0.013),1080,(220,30,30),0.9*cv_)
    roboto_text(img,time_str,127,1042,15,alpha=cv_)
    col=(235,235,235)
    tri=np.array([[24,1043],[24,1065],[48,1054]],np.int32)
    overlay=img.copy(); cv2.fillPoly(overlay,[tri],col); img[:]=(img.astype(np.float32)*(1-cv_)+overlay.astype(np.float32)*cv_).astype(np.uint8)
    cv2.rectangle(img,(58,1044),(62,1064),col,-1)
    tri2=np.array([[64,1044],[64,1064],[82,1054]],np.int32)
    cv2.fillPoly(img,[tri2],col)
    cv2.rectangle(img,(96,1050),(104,1060),col,-1)
    tri3=np.array([[104,1045],[104,1065],[118,1055]],np.int32)
    cv2.fillPoly(img,[tri3],col)
    roboto_text(img,"cC",1775,1043-3-4,15,alpha=cv_)
    cv2.circle(img,(1710,1053),9,col,2)
    cv2.circle(img,(1710,1053),3,col,-1)
    cv2.rectangle(img,(1830,1043),(1862,1063),col,2)
    cv2.rectangle(img,(1836,1049),(1856,1059),col,2)

# ---------- world builders ----------
def noise_field(seed, sx, sz, scale, octaves=2):
    rng=np.random.default_rng(seed)
    out=np.zeros((sx,sz),dtype=np.float32); amp=1.0; tot=0
    for o in range(octaves):
        sc=scale*(2**o)
        gw=max(2,sx//sc+2); gh=max(2,sz//sc+2)
        low=rng.random((gw,gh)).astype(np.float32)
        up=cv2.resize(low,(sz,sx),interpolation=cv2.INTER_CUBIC)
        out+=up*amp; tot+=amp; amp*=0.5
    return out/tot

def build_terrain(seed=1, biome='plains', sx=256, sz=256, base_h=10, amp=6):
    w=World(sx,64,sz)
    n=noise_field(seed,sx,sz,24,3)
    n2=noise_field(seed+1,sx,sz,8,2)
    h=base_h+amp*(n-0.5)+3*(n2-0.5)
    h=np.clip(h,2,55).astype(int)
    top = SAND if biome=='desert' else GRASS
    soil = SANDSTONE if biome=='desert' else DIRT
    for x in range(sx):
        for z in range(sz):
            hh=int(h[x,z])
            w.a[x,0:max(1,hh-4),z]=STONE if biome!='desert' else SANDSTONE
            w.a[x,max(1,hh-4):hh,z]=soil
            w.a[x,hh-1,z]=top
    return w,h

def add_cornucopia(w, cx, cz, y, mat=GOLD, r=7, h=6):
    for i in range(h):
        rr=max(1,int(r*(1-i/h)))
        ox=int(i*0.8)
        for dx in range(-rr,rr+1):
            for dz in range(-rr,rr+1):
                if dx*dx+dz*dz<=rr*rr:
                    w.set(cx+dx+ox,y+i,cz+dz,mat)
    w.box(cx-2,y,cz-2,cx+3,y+3,cz+3,AIR)

def add_castle(w, cx, cz, y, size=15, h=10, mat=COBBLE):
    x0=cx-size//2; z0=cz-size//2; x1=cx+size//2+1; z1=cz+size//2+1
    w.box(x0,y,z0,x1,y+h,z0+1,mat)
    w.box(x0,y,z1-1,x1,y+h,z1,mat)
    w.box(x0,y,z0,x0+1,y+h,z1,mat)
    w.box(x1-1,y,z0,x1,y+h,z1,mat)
    for x in range(x0,x1,2):
        w.box(x,y+h,z0,x+1,y+h+2,z0+1,mat); w.box(x,y+h,z1-1,x+1,y+h+2,z1,mat)
    for z in range(z0,z1,2):
        w.box(x0,y+h,z,x0+1,y+h+2,z+1,mat); w.box(x1-1,y+h,z,x1,y+h+2,z+1,mat)
    for (tx,tz) in [(x0,z0),(x1-4,z0),(x0,z1-4),(x1-4,z1-4)]:
        w.box(tx,y,tz,tx+4,y+h+4,tz+4,mat)
        for dx in range(0,4,2):
            w.box(tx+dx,y+h+4,tz,tx+dx+1,y+h+6,tz+1,mat)
            w.box(tx+dx,y+h+4,tz+3,tx+dx+1,y+h+6,tz+4,mat)
    w.box(cx-2,y,z0,cx+3,y+4,z0+1,DARK)
    w.box(cx-3,y,cz-3,cx+4,y+h+2,cz+4,BRICK)

def add_house(w, cx, cz, y, mat=PLANKS, roof=BRICK, wdt=7, dep=6, h=5):
    x0=cx-wdt//2; z0=cz-dep//2; x1=x0+wdt; z1=z0+dep
    w.box(x0,y,z0,x1,y+h,z1,mat)
    w.box(x0-1,y+h,z0-1,x1+1,y+h+1,z1+1,roof)
    w.box(x0-1,y+h+1,z0,x1+1,y+h+2,z1,roof)
    w.box(cx-1,y,z0,cx+2,y+3,z0+1,DARK)
    w.box(x0,y+2,cz-1,x0+1,y+4,cz+2,GLASS)
    w.box(x1-1,y+2,cz-1,x1,y+4,cz+2,GLASS)

def add_tower(w, cx, cz, y, h=16, r=3, mat=COBBLE):
    for dx in range(-r,r+1):
        for dz in range(-r,r+1):
            if dx*dx+dz*dz<=r*r+1:
                w.box(cx+dx,y,cz+dz,cx+dx+1,y+h,cz+dz+1,mat)
    for dx in range(-r-1,r+2):
        for dz in range(-r-1,r+2):
            if abs(dx)==r+1 or abs(dz)==r+1:
                w.box(cx+dx,y+h,cz+dz,cx+dx+1,y+h+2,cz+dz+1,mat)
    w.box(cx-1,y,cz-1,cx+2,y+3,cz+2,DARK)

def add_player(w, x, y, z, shirt=SHIRT, pants=PANTS, skin=SKIN, hair=HAIR, dirn=0):
    x=int(x); y=int(y); z=int(z)
    w.set(x,y,z,pants); w.set(x,y+1,z,shirt)
    w.set(x,y+2,z,skin); w.set(x,y+3,z,hair)
    if dirn==0:
        w.set(x-1,y+1,z,shirt); w.set(x+1,y+1,z,shirt)
        w.set(x-1,y,z,skin); w.set(x+1,y,z,skin)
    else:
        w.set(x,y+1,z-1,shirt); w.set(x,y+1,z+1,shirt)
        w.set(x,y,z-1,skin); w.set(x,y,z+1,skin)

def look_at(pos, target):
    dx=target[0]-pos[0]; dy=target[1]-pos[1]; dz=target[2]-pos[2]
    yaw=math.atan2(dx,dz); pitch=math.atan2(dy,math.hypot(dx,dz))
    return make_camera(pos,yaw,pitch,70)

# ---------- scene setup ----------
def build_scenes():
    S={}
    w,h=build_terrain(3,'desert',256,256,base_h=10,amp=4)
    add_cornucopia(w,128,128,int(h[128,128]),GOLD,8,7)
    add_tower(w,80,90,int(h[80,90]),14,3,SANDSTONE)
    add_castle(w,185,170,int(h[185,170]),19,10,SANDSTONE)
    add_house(w,60,180,int(h[60,180]),SANDSTONE,SANDSTONE)
    S['desert']=(w,h)
    w,h=build_terrain(7,'plains',256,256,base_h=8,amp=5)
    for x in range(256):
        for z in range(256):
            if h[x,z]<9:
                w.a[x,h[x,z]:10,z]=WATER
    add_tower(w,128,128,int(h[128,128]),18,4,COBBLE)
    S['lake']=(w,h)
    w,h=build_terrain(11,'plains',256,256,base_h=10,amp=5)
    add_house(w,128,128,int(h[128,128]))
    for (tx,tz) in [(60,60),(190,70),(70,190),(200,200),(40,140),(220,130)]:
        w.tree(tx,int(h[tx,tz]),tz,5)
    S['plains']=(w,h)
    w=World(96,40,96); h=np.zeros((96,96),int)
    w.box(0,0,0,96,1,96,STONE)
    w.box(0,1,0,96,12,2,BRICK); w.box(0,1,94,96,12,96,BRICK)
    w.box(0,1,0,2,12,96,BRICK); w.box(94,1,0,96,12,96,BRICK)
    w.box(0,12,0,96,14,96,DARK)
    for x in range(8,88,12):
        w.box(x,1,8,x+1,10,60,COBBLE)
        w.set(x,6,8,TORCH)
    w.box(40,1,40,56,2,56,CARPET)
    w.box(44,2,44,52,8,52,GOLD)
    S['interior']=(w,h)
    w,h=build_terrain(21,'plains',256,256,base_h=12,amp=8)
    add_castle(w,190,70,int(h[190,70]),21,12,COBBLE)
    add_house(w,70,80,int(h[70,80]))
    add_cornucopia(w,130,140,int(h[130,140]),GOLD,8,7)
    add_tower(w,135,200,int(h[135,200]),18,4,COBBLE)
    for (tx,tz) in [(30,40),(50,220),(220,40),(230,230),(100,30),(160,230),(30,150),(240,120)]:
        w.tree(tx,int(h[tx,tz]),tz,5)
    S['map']=(w,h)
    w,h=build_terrain(33,'plains',320,320,base_h=10,amp=4)
    for (tx,tz) in [(30,40),(45,55),(25,90),(50,120),(35,160),(55,200),(30,250),(60,280),(90,40),(100,280)]:
        w.tree(tx,int(h[tx,tz]),tz,6)
    add_house(w,160,160,int(h[160,160]))
    add_tower(w,240,80,int(h[240,80]),15,3,COBBLE)
    add_cornucopia(w,240,240,int(h[240,240]),GOLD,7,6)
    rng=np.random.default_rng(5)
    for k in range(24):
        px=int(rng.integers(90,290)); pz=int(rng.integers(60,300))
        add_player(w,px,int(h[px,pz]),pz,shirt=int(rng.integers(17,25)),pants=PANTS)
    S['arena']=(w,h)
    return S

# ---------- camera paths ----------
def cam_desert(i, h, shot):
    t=i/FPS
    if shot==0:
        u=t/11.7
        pos=(128+30*u, float(h[128,210])+6+2*u, 215-20*u)
        yaw=math.pi + 0.35*(u-0.5)
        pitch=-0.10-0.05*u
        return make_camera(pos,yaw,pitch,70)
    else:
        u=(t-11.7)/4.2
        pos=(70-15*u, float(h[70,170])+5, 175+10*u)
        yaw=math.pi*0.85+0.3*u
        pitch=-0.12
        return make_camera(pos,yaw,pitch,70)

def cam_lake(i,h):
    t=(i/FPS-15.9)/2.87
    t=max(0,min(1,t))
    pos=(60+80*t, 14+2*t, 200-60*t)
    return look_at(pos,(128,10,128))

def cam_plains(i,h,shot):
    t=i/FPS
    if shot==3:
        u=(t-18.77)/1.46
        pos=(190-30*u, float(h[190,80])+6, 80+20*u)
        return look_at(pos,(128,float(h[128,128])+3,128))
    else:
        u=(t-33.47)/4.56
        pos=(70+20*u, float(h[70,180])+5, 185-10*u)
        return look_at(pos,(150,float(h[150,140])+3,140))

def cam_interior(i,h):
    u=(i/FPS-20.23)/5.87
    u=max(0,min(1,u))
    pos=(20+55*u, 7, 70-20*u)
    return look_at(pos,(48+20*u,6,48))

def cam_map(i,h):
    u=(i/FPS-26.1)/7.37
    u=max(0,min(1,u))
    pos=(128, 110-20*u, 128+40*u)
    return look_at(pos,(128,0,128-30*u))

def cam_arena(i,h):
    t=i/FPS-38.03
    if t<2.0:
        u=t/2.0
        pos=(60+20*u, float(h[60,60])+2.6, 60+20*u)
        yaw=0.7+1.6*u
        pitch=-0.05+0.15*u
    elif t<6.0:
        u=(t-2.0)/4.0
        pos=(80, float(h[80,80])+2.6, 80)
        yaw=2.3-0.8*u
        pitch=0.10-0.12*u
    elif t<11.0:
        u=(t-6.0)/5.0
        pos=(80, float(h[80,80])+2.6, 80)
        yaw=1.5+0.15*math.sin(u*3)
        pitch=-0.02
    else:
        u=t-11.0
        px=min(319,int(80+u*6))
        pos=(80+u*6.0, float(h[px,80])+2.6, 80+u*2.0)
        yaw=1.5+0.5*math.sin(u*0.55)+0.2*math.sin(u*1.7)
        pitch=-0.03+0.05*math.sin(u*0.8)
    return make_camera(pos,yaw,pitch,70)

# ---------- overlay text in gameplay ----------
CHAT_LINES = [
    (44.3,46.0,"Eubo_Me and sharpness winning"),
    (44.5,46.5,"JustAlys: GOOD LUCK"),
    (44.7,48.0,"conexion: HuGE"),
    (44.9,50.0,"tentee_: \"ne\""),
    (45.1,52.0,"Giuseppecraftno"),
    (45.3,54.0,"huskss: golem in the pocket"),
    (45.7,56.0,"GSharkGaner: HOOO"),
    (46.1,58.0,"DrDukeYT: 30 kills Just from Me"),
]

def draw_game_overlays(img, i, h):
    t=i/FPS
    visible=[txt for (st,en,txt) in CHAT_LINES if st<=t<en]
    if t>=49.4:
        visible=visible[-4:]
    base_y=760
    for k,txt in enumerate(visible[-9:]):
        y=base_y+k*21
        mc_text(img,txt,8,y,scale=2,color=(235,235,235),shadow=True)
    if t>=49.4:
        y=base_y+len(visible[-9:])*21
        mc_text(img,"The 3rd Annual Hunger Games have",130,y,scale=2,color=(255,255,80),shadow=True)
        mc_text(img,"officially begun!",15,y+21,scale=2,color=(255,255,80),shadow=True)
        mc_text(img,"PvP will be enabled in 60 seconds",125,y+42,scale=2,color=(255,80,80),shadow=True)
    if 44.3<=t<48.8:
        mc_text(img,"10 Seconds - Until the Hunger Games begin!",105,840,scale=2,color=(255,255,255),shadow=True)
    if 46.4<=t<57.6:
        mc_text(img,"3",131,838,scale=8,color=(230,40,40),shadow=True)
    if 41.6<=t<44.4:
        if t<42.2: a=(t-41.6)/0.6
        elif t>43.9: a=(44.4-t)/0.5
        else: a=1.0
        a=max(0.0,min(1.0,a))
        mc_text(img,"Difficulty: Hardcore",536,480,scale=7,color=(255,255,255),shadow=True,alpha=a)
    if 41.0<=t<42.6:
        mc_text(img,"Golden Apple",860,880,scale=2,color=(255,210,60),shadow=True)
        mc_text(img,"MMMMMMMMMM",688,915,scale=2,color=(80,255,80),shadow=True)
    if 38.3<=t<39.2:
        mc_text(img,"CUIRXUT",937,290,scale=2,color=(255,255,255),shadow=True)
    if 39.2<=t<40.5:
        mc_text(img,"conexion",907,355,scale=2,color=(255,255,255),shadow=True)
    if 41.0<=t<42.5:
        mc_text(img,"conexion",1099,125,scale=2,color=(255,255,255),shadow=True)
    if 50.8<=t<53.0:
        mc_text(img,"chazaao",1348,410,scale=2,color=(255,255,255),shadow=True)

def draw_map_labels(img, i):
    t=i/FPS
    u=(t-26.1)/7.37
    dy=-20*u
    mc_text(img,"Castle",1285,259+dy,scale=3,color=(255,255,255),shadow=True)
    mc_text(img,"Home",466,307+dy,scale=3,color=(255,255,255),shadow=True)
    mc_text(img,"Cornucopia",866,478+dy,scale=3,color=(255,255,255),shadow=True)
    mc_text(img,"Tower",832,710+dy,scale=3,color=(255,255,255),shadow=True)

# ---------- chest GUI ----------
def draw_item_icon(img, cx, cy, kind, scale=3):
    s=scale
    if kind=='berries':
        cv2.circle(img,(cx,cy),6*s,(40,40,180),-1)
        cv2.circle(img,(cx-4*s,cy+2*s),4*s,(50,50,200),-1)
        cv2.circle(img,(cx+4*s,cy+3*s),4*s,(30,30,160),-1)
        cv2.ellipse(img,(cx,cy-6*s),(5*s,2*s),0,0,360,(60,160,60),-1)
    elif kind=='leggings':
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx+6*s,cy+6*s),(160,160,165),-1)
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx-1*s,cy+6*s),(120,120,125),-1)
        cv2.rectangle(img,(cx+1*s,cy-6*s),(cx+6*s,cy+6*s),(120,120,125),-1)
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx+6*s,cy-3*s),(200,200,205),-1)
    elif kind=='white':
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx+6*s,cy+6*s),(225,225,225),-1)
        cv2.rectangle(img,(cx-4*s,cy-4*s),(cx+4*s,cy+4*s),(180,180,180),-1)
    elif kind=='bright':
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx+6*s,cy+6*s),(205,205,205),-1)
        cv2.line(img,(cx-5*s,cy+5*s),(cx+5*s,cy-5*s),(120,120,120),2*s)
    else:
        cv2.rectangle(img,(cx-6*s,cy-6*s),(cx+6*s,cy+6*s),(90,90,95),-1)
        cv2.rectangle(img,(cx-4*s,cy-4*s),(cx+4*s,cy+4*s),(140,140,145),-1)

def draw_chest_gui(img, i):
    rect_alpha(img,0,0,W,H,(0,0,0),0.62)
    left=696; top=274
    x0=left; y0=top; x1=1222; y1=793
    cv2.rectangle(img,(x0,y0),(x1,y1),(197,197,197),-1)
    cv2.line(img,(x0,y0),(x1,y0),(255,255,255),3)
    cv2.line(img,(x0,y0),(x0,y1),(255,255,255),3)
    cv2.line(img,(x0,y1),(x1,y1),(85,85,85),3)
    cv2.line(img,(x1,y0),(x1,y1),(85,85,85),3)
    def slot(c,r,y0):
        x=717+c*54; y=y0+r*54
        cv2.rectangle(img,(x,y),(x+48,y+48),(138,138,138),-1)
        cv2.line(img,(x,y),(x+48,y),(85,85,85),3)
        cv2.line(img,(x,y),(x,y+48),(85,85,85),3)
        cv2.line(img,(x,y+48),(x+48,y+48),(255,255,255),3)
        cv2.line(img,(x+48,y),(x+48,y+48),(255,255,255),3)
    for r in range(3):
        for c in range(9): slot(c,r,325)
    for r in range(3):
        for c in range(9): slot(c,r,539)
    for c in range(9): slot(c,0,724)
    mc_text(img,"Chest",714,283,scale=3,color=(60,60,60),shadow=False)
    mc_text(img,"Inventory",715,501,scale=3,color=(60,60,60),shadow=False)
    draw_item_icon(img,717+0*54+27,325+0*54+27,'white')
    draw_item_icon(img,717+3*54+27,325+1*54+27,'bright')
    for c in range(9):
        draw_item_icon(img,717+c*54+27,539+2*54+27,'other')
    for c in [6,7]:
        draw_item_icon(img,717+c*54+27,724+27,'other')
    draw_item_icon(img,717+8*54+27,724+27,'berries')
    t=i/FPS
    if t>=59.9:
        x,y=1116,408
        rect_alpha(img,x-6,y-6,x+230,y+92,(16,0,16),0.92)
        cv2.rectangle(img,(x-6,y-6),(x+230,y+92),(60,0,120),2)
        mc_text(img,"Iron Leggings",x,y,scale=2,color=(255,255,255),shadow=True)
        mc_text(img,"When on Legs:",x,y+26,scale=2,color=(170,170,170),shadow=True)
        mc_text(img,"+5 Armor",x,y+48,scale=2,color=(80,80,255),shadow=True)
    elif t>=59.0:
        x,y=903,381
        rect_alpha(img,x-6,y-6,x+150,y+32,(16,0,16),0.92)
        cv2.rectangle(img,(x-6,y-6),(x+150,y+32),(60,0,120),2)
        mc_text(img,"Sweet Berries",x,y,scale=2,color=(255,255,255),shadow=True)
    if t>=59.6:
        mc_text(img,"Sweet Berries",852,886,scale=2,color=(255,255,255),shadow=True)
    mc_text(img,"InProper",1362,331,scale=3,color=(255,255,255),shadow=True)

# ---------- color grading ----------
_ref_stats=None
def load_ref_stats():
    global _ref_stats
    if _ref_stats is not None: return _ref_stats
    files=sorted(glob.glob('all/f*.png'))
    means=[]; stds=[]
    for f in files:
        im=cv2.imread(f)[:,:,::-1].astype(np.float32)
        means.append(im.mean((0,1))); stds.append(im.std((0,1)))
    means=np.array(means); stds=np.array(stds)
    ker=np.ones(31)/31
    for c in range(3):
        mp=np.pad(means[:,c],15,mode='edge')
        sp=np.pad(stds[:,c],15,mode='edge')
        means[:,c]=np.convolve(mp,ker,mode='valid')
        stds[:,c]=np.convolve(sp,ker,mode='valid')
    _ref_stats=(means,stds)
    return _ref_stats

def grade(img, i):
    means,stds=load_ref_stats()
    idx=min(i,len(means)-1)
    src=img.reshape(-1,3).astype(np.float32)
    sm=src.mean(0); ss=src.std(0)+1e-4
    tm=means[idx]; ts=stds[idx]
    ratio=np.clip(ts/ss,0.55,1.9)
    out=(src-sm)*ratio+tm
    return np.clip(out,0,255).reshape(img.shape).astype(np.uint8)

# ---------- optimized camera keys ----------
_CAM_KEYS=None
def cam_keys():
    global _CAM_KEYS
    if _CAM_KEYS is None:
        if os.path.exists('camera_keys.json'):
            data=json.load(open('camera_keys.json'))
            _CAM_KEYS={int(k):v for k,v in data.items()}
        else:
            _CAM_KEYS={}
    return _CAM_KEYS

def cam_from_keys(i, world):
    keys=cam_keys()
    if not keys: return None
    frames=sorted(k for k,v in keys.items() if v['world']==world)
    if not frames: return None
    if i<=frames[0]: k0=k1=frames[0]
    elif i>=frames[-1]: k0=k1=frames[-1]
    else:
        k0=max(f for f in frames if f<=i); k1=min(f for f in frames if f>=i)
    a=keys[k0]; b=keys[k1]
    u=0.0 if k1==k0 else (i-k0)/(k1-k0)
    u=u*u*(3-2*u)
    def L(k): return a[k]*(1-u)+b[k]*u
    return make_camera((L('x'),L('y'),L('z')),L('yaw'),L('pitch'),L('fov'))

# ---------- main render ----------
def render_frame(i, S):
    if i<351:
        w,h=S['desert']; cam=cam_from_keys(i,'desert') or cam_desert(i,h,0); scene='3d'
    elif i<477:
        w,h=S['desert']; cam=cam_from_keys(i,'desert') or cam_desert(i,h,1); scene='3d'
    elif i<563:
        w,h=S['lake']; cam=cam_from_keys(i,'lake') or cam_lake(i,h); scene='3d'
    elif i<607:
        w,h=S['plains']; cam=cam_from_keys(i,'plains') or cam_plains(i,h,3); scene='3d'
    elif i<783:
        w,h=S['interior']; cam=cam_from_keys(i,'interior') or cam_interior(i,h); scene='3d'
    elif i<1004:
        w,h=S['map']; cam=cam_from_keys(i,'map') or cam_map(i,h); scene='map'
    elif i<1141:
        w,h=S['plains']; cam=cam_from_keys(i,'plains') or cam_plains(i,h,5); scene='3d'
    elif i<1770:
        w,h=S['arena']; cam=cam_from_keys(i,'arena') or cam_arena(i,h); scene='arena'
    else:
        w,h=S['arena']; cam=cam_from_keys(1750,'arena') or cam_arena(1769,h); scene='chest'
    if scene=='chest':
        img,dep=w.render(cam,RW,RH,maxdist=160,sky_top=(120,160,220),sky_bot=(190,215,240),fog=0.012)
        img=cv2.resize(img,(W,H),interpolation=cv2.INTER_CUBIC)
        img=grade(img,i)
        draw_chest_gui(img,i)
    else:
        sky_top=(120,165,220); sky_bot=(195,215,240); fog=0.010
        if scene=='map': sky_top=(120,160,210); sky_bot=(190,210,235); fog=0.006
        img,dep=w.render(cam,RW,RH,maxdist=200,sky_top=sky_top,sky_bot=sky_bot,fog=fog)
        img=cv2.resize(img,(W,H),interpolation=cv2.INTER_CUBIC)
        img=grade(img,i)
        if scene=='map': draw_map_labels(img,i)
        if scene=='arena': draw_game_overlays(img,i,h)
    draw_captions(img,i)
    secs=int(round(i/FPS))+1
    time_str=f"0:{secs:02d}/2:36:10"
    draw_youtube_ui(img,i,time_str)
    return img

def main():
    os.makedirs('out/frames',exist_ok=True)
    S=build_scenes()
    sel=os.environ.get('FRAMES')
    if sel:
        idxs=[int(x) for x in sel.split(',')]
    else:
        idxs=range(NFRAMES)
    for i in idxs:
        img=render_frame(i,S)
        cv2.imwrite(f'out/frames/f{i:04d}.png',cv2.cvtColor(img,cv2.COLOR_RGB2BGR))
        if i%50==0: print('frame',i,flush=True)
    print('done')

if __name__=='__main__':
    main()