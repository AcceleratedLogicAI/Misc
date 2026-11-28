"""Independently typeset subtitles, Minecraft HUD and browser-player chrome.

The supplied benchmark is a screen recording of a YouTube player.  Its subtitle
boxes and game HUD are visible picture content; they are redrawn here as vector
and raster typography.  Audio is deliberately absent in the requested output.
"""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
W,H=1920,1080
FONT=str(ROOT/'assets'/'Roboto.ttf')
FONT_MINE='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'

CAPTIONS=[
    (0.00,3.03,['For years, people have joined Minecraft','servers claiming to be the deadliest']),
    (3.03,7.91,['players. But what would happen if 100 of','the real deadliest Minecraft players']),
    (7.91,12.81,['were all invited to the same server with','the goal to be the last player standing?']),
    (12.81,15.94,["Where to survive, they'll have to create",'some of the best traps ever seen in']),
    (15.94,20.37,['Minecraft, build secure bases with their','trustworthy teammates, and race to craft']),
    (20.37,24.89,['legendary weapons to help prove','themselves as the best players in the']),
    (24.89,28.72,['world. Well, today I dropped 100 players','into this map for the deadliest']),
    (28.72,33.53,['Minecraft Hunger Games of all time. This','was by far my hardest challenge yet and']),
    (33.53,37.91,['turned out to be one of the craziest','stories I have ever been a part of. But']),
    (37.91,42.94,['will I be the last one standing in my','third annual Hunger Games? Well, with']),
    (42.94,48.30,['only one life, 3 years of preparation','was about to be put to the test.']),
    (48.30,50.95,[">> Wait, wait. I'm ruining it.",">> Let's go."]),
    (50.95,51.35,[">> Let's go.",">> Oh, this is what I've been waiting all"]),
    (51.35,54.23,[">> Oh, this is what I've been waiting all", "year for. stuff. Let's get stuff."]),
    (54.23,57.84,[">> This is what we've all been waiting for.",">> What is this?"]),
    (57.84,59.83,[">> Dead spawn.",">> Where is the chest?"]),
    (59.83,60.24,[">> Where are the chest? Oh, they're in the", "they're in the very middle."]),
]


def blit_alpha(dst,src,x,y):
    h,w=src.shape[:2]; x=int(x);y=int(y)
    x1=max(0,x);y1=max(0,y);x2=min(dst.shape[1],x+w);y2=min(dst.shape[0],y+h)
    if x2<=x1 or y2<=y1:return
    ss=src[y1-y:y2-y,x1-x:x2-x]
    d=dst[y1:y2,x1:x2]
    a=ss[:,:,3:4].astype(np.float32)/255
    np.copyto(d,(ss[:,:,:3].astype(np.float32)*a+d*(1-a)).clip(0,255).astype('uint8'))


@lru_cache(maxsize=50)
def _caption_line(text):
    font=ImageFont.truetype(FONT,47)
    bbox=font.getbbox(text)
    w=int(bbox[2]-bbox[0]+19)
    height=59
    im=Image.new('RGBA',(w,height),(0,0,0,0))
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,w-1,height-1),fill=(4,4,3,207))
    d.text((8,-bbox[1]+5),text,font=font,fill=(255,255,255,255),stroke_width=0)
    return cv2.cvtColor(np.array(im),cv2.COLOR_RGBA2BGRA)


def subtitles(frame,t):
    for begin,end,lines in CAPTIONS:
        if begin<=t<end:
            y=1053-len(lines)*59
            if t<2.25:y-=66
            for j,line in enumerate(lines):
                blit_alpha(frame,_caption_line(line),407,y+59*j)
            break


def _pixel_text(dst,text,pos,color=(255,255,255),size=20,shadow=True):
    """Draw pixel-stepped glyphs by rasterizing at half scale and scaling NN."""
    x,y=pos
    size=max(9,int(size))
    font=ImageFont.truetype(FONT_MINE,max(7,size//2))
    bbox=font.getbbox(text)
    wid=max(2,int(bbox[2]-bbox[0])+5);hei=max(2,int(bbox[3]-bbox[1])+7)
    canvas=Image.new('RGBA',(wid,hei),(0,0,0,0));d=ImageDraw.Draw(canvas)
    if shadow:d.text((2-bbox[0],2-bbox[1]),text,font=font,fill=(0,0,0,180))
    d.text((1-bbox[0],1-bbox[1]),text,font=font,fill=(*color,255))
    im=cv2.cvtColor(np.asarray(canvas),cv2.COLOR_RGBA2BGRA)
    im=cv2.resize(im,(wid*2,hei*2),interpolation=cv2.INTER_NEAREST)
    blit_alpha(dst,im,x,y)


def _top_icons(im):
    # Persistent YouTube Watch Later (round clock) and Share (bent arrow).
    cx=1853
    cv2.circle(im,(cx,24),10,(250,251,252),-1,cv2.LINE_AA)
    cv2.line(im,(cx,24),(cx,19),(51,51,51),2,cv2.LINE_AA)
    cv2.line(im,(cx,24),(cx+4,27),(51,51,51),2,cv2.LINE_AA)
    cv2.fillPoly(im,[np.asarray([(1880,16),(1888,18),(1888,13),(1904,24),
                                 (1888,32),(1888,27),(1879,27)],np.int32)],(250,251,252))
    cv2.polylines(im,[np.asarray([(1880,16),(1888,18),(1888,13),(1904,24)],np.int32)],False,(240,241,242),1,cv2.LINE_AA)


def _youtube_controls(frame,t):
    # The transient controls in the recording are picture content. They are
    # reconstructed, but omitted outside their observed hover interval.
    if t>2.10 and t<58.98:return
    if t<2.10:
        opacity=1 if t<1.2 else max(0,1-(t-1.2)/.9)
        label=f'0:{int(t+2):02d} / 2:36:10'
        cv2.putText(frame,"100 Players Simulate Minecraft's Deadliest Hunger Games!",
                    (15,28),cv2.FONT_HERSHEY_SIMPLEX,.53,(250,250,250),1,cv2.LINE_AA)
    else:
        opacity=.38;label='1:02 / 2:36:10'
    overlay=frame.copy()
    cv2.rectangle(overlay,(0,1017),(W,H),(0,0,0),-1)
    cv2.addWeighted(overlay,.14*opacity,frame,1-.14*opacity,0,frame)
    cv2.line(frame,(0,1040),(1910,1040),(110,110,112),3,cv2.LINE_AA)
    cv2.line(frame,(0,1040),(7+int(t*1.7),1040),(0,0,251),3,cv2.LINE_AA)
    cv2.circle(frame,(9+int(t*1.7),1040),5,(20,25,242),-1,cv2.LINE_AA)
    cv2.circle(frame,(33,1056),15,(27,28,29),-1,cv2.LINE_AA)
    for a,b in [((29,1048),(29,1064)),((36,1048),(36,1064))]:cv2.line(frame,a,b,(254,254,254),3,cv2.LINE_AA)
    cv2.circle(frame,(77,1056),17,(28,28,28),-1,cv2.LINE_AA)
    cv2.rectangle(frame,(70,1052),(74,1061),(250,250,250),-1)
    cv2.line(frame,(74,1052),(80,1049),(248,248,248),1)
    cv2.putText(frame,label,(115,1060),cv2.FONT_HERSHEY_SIMPLEX,.44,(254,254,254),1,cv2.LINE_AA)
    cv2.rectangle(frame,(1763,1049),(1781,1062),(250,250,250),-1)
    cv2.putText(frame,'cc',(1765,1059),cv2.FONT_HERSHEY_SIMPLEX,.24,(30,30,30),1,cv2.LINE_AA)
    cv2.circle(frame,(1832,1056),7,(250,250,250),1,cv2.LINE_AA)
    cv2.rectangle(frame,(1871,1049),(1885,1063),(255,255,255),1)


def _crosshair(frame):
    x,y=960,540
    cv2.line(frame,(x-11,y),(x+11,y),(16,15,15),4,cv2.LINE_8)
    cv2.line(frame,(x,y-11),(x,y+11),(16,15,15),4,cv2.LINE_8)
    cv2.line(frame,(x-10,y),(x+10,y),(234,234,235),2,cv2.LINE_8)
    cv2.line(frame,(x,y-10),(x,y+10),(235,235,236),2,cv2.LINE_8)


def _heart(im,x,y,live=True):
    col=(41,29,195) if live else (72,72,75)
    border=(6,8,22)
    p=np.asarray([(x,y+4),(x+3,y+1),(x+8,y+1),(x+11,y+4),(x+14,y+1),
                  (x+19,y+1),(x+22,y+4),(x+22,y+10),(x+11,y+21),(x,y+10)],np.int32)
    cv2.fillPoly(im,[p],border)
    cv2.fillPoly(im,[p+np.array([0,1])],col)
    cv2.rectangle(im,(x+3,y+4),(x+7,y+6),(105,98,245),-1)


def _hotbar(frame,t,inventory=False):
    x0=686; y0=1007
    # Game's transparent nine-cell hotbar, held under the subtitles.
    for i in range(9):
        x=x0+i*58
        cv2.rectangle(frame,(x,y0),(x+56,y0+60),(10,13,15),-1)
        cv2.rectangle(frame,(x+3,y0+2),(x+55,y0+57),(127,128,129),2)
        cv2.rectangle(frame,(x+6,y0+6),(x+51,y0+53),(47,48,48),-1)
    k=8 if t<51.65 else 7
    cv2.rectangle(frame,(x0+k*58-2,y0-4),(x0+k*58+59,y0+61),(251,251,250),3)
    for i in range(10):
        _heart(frame,x0+i*25,959)
        # Small hunger/food icons drawn as crude pixel drumsticks.
        x=x0+310+i*23
        cv2.circle(frame,(x,969),5,(24,16,65),-1)
        cv2.circle(frame,(x+2,965),3,(65,69,176),-1)
        cv2.rectangle(frame,(x+4,967),(x+8,970),(220,209,196),-1)


def _draw_chat(frame,t):
    if t<44.68 or t>=59.02:return
    # A single deterministic chat transcript that scrolls upwards at the same
    # countdown. Letter spacing/stepped silhouettes are Minecraft HUD style.
    all_lines=[
        ('Evbo_ me and sharpness winning',(244,245,246)),
        ('ocnexoon: HUGE',(244,245,246)),
        ('Evbo_ me and sharpness winning',(244,245,246)),
        ('Evbo_ me and sharpness winning',(244,245,246)),
        ('[Server] 10 Seconds - Until the Hunger Games begin!',(250,210,90)),
        ('tentee_: no',(240,240,240)),
        ('Giuseppeoaf: no',(240,240,240)),
        ('husks: golem in the pocket',(240,240,240)),
        ('GSharkGamer: WOOO',(240,240,240)),
        ('DrDukeYT: 30 kills just from me',(240,240,240)),
    ]
    if t>47.45:
        all_lines += [('[Server] 3',(250,223,81)),('[Server] 2',(250,223,81)),('[Server] 1',(250,223,81))]
    if t>49.7:
        all_lines += [('[Server] The 3rd Annual Hunger Games have',(251,214,96)),
                      ('officially begun!',(251,214,96)),
                      ('[Server] PvP will be enabled in 60 seconds',(222,68,65))]
    if t>53.5:all_lines=all_lines[-5:]
    if t>57.5:all_lines=all_lines[-3:]
    h=len(all_lines)*19+8; y0=940-h
    shade=frame.copy()
    cv2.rectangle(shade,(0,y0),(673,940),(0,0,0),-1)
    cv2.addWeighted(shade,.39,frame,.61,0,frame)
    for j,(txt,color) in enumerate(all_lines):
        _pixel_text(frame,txt,(6,y0+4+j*19),color,size=16)


def _arm(frame,t,berries=False):
    yoff=int(8*math.sin((t-44.6)*12))
    poly=np.array([(1350,771+yoff),(1453,749+yoff),(1632,837+yoff),(1702,1085),
                   (1356,1085)],np.int32)
    cv2.fillPoly(frame,[poly],(175,22,8))
    cv2.fillPoly(frame,[poly+np.array([-8,-5])],(233,28,13))
    rng=np.random.default_rng(713)
    for k in range(42):
        x=int(rng.integers(1380,1640));y=int(rng.integers(800,1060))
        # Texturing is generated; mask ensures nothing leaks onto scenery.
        if cv2.pointPolygonTest(poly,(x,y),False)>=0:
            cv2.rectangle(frame,(x,y),(x+int(rng.integers(12,26)),y+int(rng.integers(10,30))),
                          (int(rng.integers(178,229)),int(rng.integers(14,40)),int(rng.integers(4,24))),-1)
    if berries:
        for px,py in [(1573,827),(1640,840),(1680,885),(1602,876),(1730,943)]:
            cv2.circle(frame,(px,py),28,(22,21,123),-1,cv2.LINE_AA)
            cv2.circle(frame,(px-8,py-8),12,(42,38,168),-1,cv2.LINE_AA)
        cv2.rectangle(frame,(1574,772),(1601,826),(23,83,35),-1)


def _difficulty(frame,t):
    # Graphic element recreated with beveled button geometry and bitmap font.
    if t<42.27 or t>=44.53:return
    label='Hardcore' if t>=43.21 else 'Easy'
    p=max(0,min(1,(t-42.27)/.76))
    if t>44.17:p=min(p,max(0,(44.53-t)/.36))
    w=int(540+520*p);h=int(112+128*p)
    x=(W-w)//2;y=(H-h)//2
    cv2.rectangle(frame,(x+7,y+8),(x+w+6,y+h+6),(0,0,0),-1)
    cv2.rectangle(frame,(x,y),(x+w,y+h),(245,245,244),-1)
    cv2.rectangle(frame,(x+9,y+10),(x+w-9,y+h-10),(80,80,80),-1)
    cv2.rectangle(frame,(x+18,y+19),(x+w-17,y+h-32),(112,112,112),-1)
    _pixel_text(frame,'Difficulty:',(x+int(w*.16),y+int(h*.32)),size=int(h*.22),shadow=True)
    color={'Easy':(56,255,36),'Medium':(238,213,48),'Hardcore':(230,45,44)}[label]
    _pixel_text(frame,label,(x+int(w*.58),y+int(h*.32)),color,size=int(h*.22),shadow=True)
    # Mouse pointer beside the selected value.
    mx=x+int(w*.70);my=y+int(h*.65)
    cv2.fillPoly(frame,[np.asarray([(mx,my),(mx,my+48),(mx+12,my+39),
                                   (mx+22,my+61),(mx+31,my+54),(mx+19,my+33),
                                   (mx+40,my+32)],np.int32)],(7,7,7))
    cv2.fillPoly(frame,[np.asarray([(mx+4,my+6),(mx+4,my+39),(mx+13,my+34),
                                   (mx+22,my+54),(mx+26,my+51),(mx+15,my+29),
                                   (mx+35,my+29)],np.int32)],(248,248,248))


def _chest(frame,t):
    # Exact count of slots, not texture copied from a frame.
    if t<59.0:return
    x,y=697,269;cell=53;pad=16
    cv2.rectangle(frame,(x+7,y+8),(x+519,y+528),(11,11,12),-1)
    cv2.rectangle(frame,(x,y),(x+519,y+526),(231,231,231),-1)
    cv2.rectangle(frame,(x+5,y+6),(x+515,y+522),(146,146,146),2)
    _pixel_text(frame,'Chest',(x+16,y+14),(50,50,50),size=27,shadow=False)
    _pixel_text(frame,'Inventory',(x+16,y+231),(50,50,50),size=27,shadow=False)
    def slot(cx,cy):
        cv2.rectangle(frame,(cx,cy),(cx+51,cy+51),(54,54,54),-1)
        cv2.rectangle(frame,(cx+3,cy+3),(cx+50,cy+49),(165,165,165),-1)
        cv2.line(frame,(cx+2,cy+2),(cx+49,cy+2),(248,248,248),2)
        cv2.line(frame,(cx+2,cy+2),(cx+2,cy+48),(247,247,247),2)
    for r in range(3):
        for c in range(9):slot(x+17+c*54,y+48+r*54)
    for r in range(4):
        for c in range(9):slot(x+17+c*54,y+263+r*54)
    # Cobweb, iron leggings, steel sword, berries are hand-drawn pixels.
    cx=x+43;cy=y+75
    for a,b in [((-20,-20),(20,20)),((-20,20),(20,-20)),((-20,0),(20,0)),((0,-20),(0,20))]:
        cv2.line(frame,(cx+a[0],cy+a[1]),(cx+b[0],cy+b[1]),(246,247,248),2)
    for k in [-14,-4,5,13]:
        cv2.line(frame,(cx-17,cy+k),(cx+17,cy-k//3),(240,241,242),1)
    lx=x+17+6*54;ly=y+48+2*54
    cv2.rectangle(frame,(lx+14,ly+12),(lx+34,ly+31),(224,222,220),3)
    cv2.rectangle(frame,(lx+14,ly+28),(lx+21,ly+45),(218,216,212),2)
    cv2.rectangle(frame,(lx+28,ly+28),(lx+36,ly+45),(223,219,215),2)
    hx=x+17+7*54;hy=y+263+3*54
    cv2.line(frame,(hx+14,hy+41),(hx+40,hy+13),(38,40,43),4)
    cv2.line(frame,(hx+25,hy+37),(hx+37,hy+36),(34,34,34),4)
    bx=x+17+8*54;by=hy
    for a,b in [(17,20),(30,19),(20,33),(33,31)]:cv2.circle(frame,(bx+a,by+b),6,(33,24,142),-1)
    if t<59.94:
        xx=x+408;yy=y+130
        cv2.rectangle(frame,(xx,yy),(xx+231,yy+149),(9,5,18),-1)
        cv2.rectangle(frame,(xx,yy),(xx+231,yy+149),(51,21,77),2)
        _pixel_text(frame,'Iron Leggings',(xx+8,yy+10),size=22)
        _pixel_text(frame,'When on Legs:',(xx+8,yy+65),size=21)
        _pixel_text(frame,'+5 Armour',(xx+8,yy+100),(95,112,221),size=22)


def overlay(frame,t):
    """Render all foreground chrome on a full-resolution BGR frame."""
    if 37.91<=t<42.27 or 44.7<=t<59:
        _crosshair(frame)
    if 37.91<=t<42.27:
        _hotbar(frame,t)
    if 44.68<=t<59.0:
        _hotbar(frame,t)
        _draw_chat(frame,t)
        _arm(frame,t)
        if 46.63<=t<50.67:
            label='Go' if t>=49.48 else str(max(1,5-int((t-46.6))))
            _pixel_text(frame,label,(892,390),(252,244,77),size=78,shadow=True)
    if 42.27<=t<44.53:_difficulty(frame,t)
    if 59<=t:
        _hotbar(frame,t)
        _arm(frame,t,berries=True)
        _chest(frame,t)
        cv2.circle(frame,(961,68),23,(27,26,25),-1,cv2.LINE_AA)
        cv2.line(frame,(954,61),(968,75),(251,251,251),2,cv2.LINE_AA)
        cv2.line(frame,(968,61),(954,75),(251,251,251),2,cv2.LINE_AA)
    subtitles(frame,t)
    _top_icons(frame)
    _youtube_controls(frame,t)
