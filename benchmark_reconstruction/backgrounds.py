"""Scene layout, color grading and independent 2-D environmental animation.

Each environment plate in assets/ is a *newly synthesized* image from a written
scene description.  Not one asset contains pixels extracted from the reference.
All transforms, ground patches and extra scenery below are reconstruction code.
"""
from __future__ import annotations
from pathlib import Path
import cv2
import numpy as np
import math

ROOT=Path(__file__).resolve().parent
W,H=960,540


def clamp(x,a,b):return max(a,min(b,x))
def lerp(a,b,t):return a+(b-a)*t


def remap_x(im,src,dst):
    xx=np.interp(np.arange(W,dtype=np.float32)/W,dst,src)*W
    gx=np.broadcast_to(xx[None,:],(H,W)).astype(np.float32)
    gy=np.broadcast_to(np.arange(H,dtype=np.float32)[:,None],(H,W)).copy()
    return cv2.remap(im,gx,gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)


def grass_patch(img,coords,seed=15,opacity=.82,base=(56,142,124)):
    """Lambert-shaded polygons of irregular grass/dirt over a stone soil plane."""
    rng=np.random.default_rng(seed)
    poly=np.array(coords,dtype=np.int32)
    mask=np.zeros((H,W),np.uint8)
    cv2.fillPoly(mask,[poly],255)
    y0,y1=clamp(np.min(poly[:,1]),0,H),clamp(np.max(poly[:,1])+1,0,H)
    x0,x1=clamp(np.min(poly[:,0]),0,W),clamp(np.max(poly[:,0])+1,0,W)
    if y1<=y0 or x1<=x0:return
    noise=rng.normal(0,4,(int(y1-y0),int(x1-x0))).astype(np.float32)
    rgb=np.array(base,dtype=np.float32)
    region=img[y0:y1,x0:x1].astype(np.float32)
    color=(rgb[None,None,:]+noise[:,:,None]*np.array([.8,1.,.85])[None,None,:])
    a=mask[y0:y1,x0:x1,None].astype(np.float32)/255*opacity
    img[y0:y1,x0:x1]=np.clip(region*(1-a)+color*a,0,255).astype(np.uint8)
    # Bright bevel along the back-facing edge; subtle blocky striations.
    cv2.polylines(img,[poly],True,(70,158,142),1,cv2.LINE_AA)


def _grade(im,gain=(1,1,1),bias=(0,0,0),blur=0):
    src=im.astype(np.float32)
    src=src*np.array(gain,dtype=np.float32)+np.array(bias,dtype=np.float32)
    im=np.clip(src,0,255).astype(np.uint8)
    if blur: im=cv2.GaussianBlur(im,(0,0),blur)
    return im


def _village(im):
    # Original has large discontinuous chartreuse squares of grassy soil in
    # the foreground; the synthesized base plate has too much orange stone.
    for i,p in enumerate([
        [(-3,347),(155,343),(226,382),(157,418),(-10,404)],
        [(233,365),(426,346),(466,378),(367,402),(231,399)],
        [(591,371),(796,356),(829,395),(658,422),(546,412)],
        [(354,438),(522,423),(610,455),(470,473),(286,470)],
        [(667,496),(949,466),(976,516),(824,541),(619,540)],
        [(-10,516),(213,474),(292,503),(233,541),(-10,541)]
    ]):grass_patch(im,p,seed=41+i,opacity=.91,base=(67+i*2,149+i,115+i*2))
    # Little foreground tufts amid the green squares.
    rng=np.random.default_rng(47)
    for k in range(115):
        x=int(rng.integers(0,W));y=int(rng.integers(360,H))
        if (im[y,x,1]>im[y,x,2]*.89) and (im[y,x,1]>im[y,x,0]*1.4):
            y-=int(rng.integers(2,8))
            c=(int(rng.integers(36,75)),int(rng.integers(131,182)),int(rng.integers(113,168)))
            cv2.line(im,(x,y+5),(x+int(rng.integers(-3,4)),y-1),c,1,cv2.LINE_AA)
    return im


def grade_forest_path(im):
    # The warm original path is less saturated and substantially cooler in
    # shadow than the raw synthesized environmental plate.
    f=im.astype(np.float32)
    Y,X=np.mgrid[:H,:W]
    # Feather every color mask. Hard region boundaries introduce horizontal
    # seams that do not exist in either the environment or reference.
    def soft(x):
        x=np.clip(x,0,1).astype('float32')
        return x*x*(3-2*x)
    low=soft((Y-260)/80)
    f[:,:,0]=f[:,:,0]*(1+.30*low)+20*low
    f[:,:,1]*=(1-.25*low)
    f[:,:,2]*=(1-.26*low)
    right=soft((X-690)/80)*soft((340-Y)/80)
    f[:,:,0]+=36*right
    f[:,:,1]+=25*right
    far=soft((590-X)/80)*soft((320-Y)/80)
    f[:,:,0]+=10*far
    f[:,:,1]+=4*far
    return np.clip(f,0,255).astype('uint8')


def grade_village_regions(im):
    """Match the cool overcast sky and darker shaded earth of the first set."""
    height,width=im.shape[:2]
    Y,X=np.mgrid[:height,:width]
    f=im.astype(np.float32)
    sky=(Y<256)&(X<647)&(f[:,:,0]>158)&(f[:,:,1]>130)&(f[:,:,2]<152)
    f[:,:,0][sky]-=23
    f[:,:,1][sky]-=6
    f[:,:,2][sky]+=47
    brown=(Y>=345)&(f[:,:,2]>f[:,:,1]+23)&(f[:,:,1]>f[:,:,0]+5)
    f[:,:,0][brown]=f[:,:,0][brown]*1.18+2
    f[:,:,1][brown]*=.77
    f[:,:,2][brown]*=.87
    green=(Y>=345)&(f[:,:,1]>f[:,:,2]+10)&(f[:,:,1]>f[:,:,0]+15)
    f[:,:,0][green]*=.80
    f[:,:,1][green]*=.85
    f[:,:,2][green]*=.80
    wall=(X>620)&(Y<320)&(f[:,:,0]<100)&(f[:,:,1]<100)&(f[:,:,2]<100)
    f[:,:,0][wall]+=12
    f[:,:,1][wall]+=12
    f[:,:,2][wall]+=13
    return np.clip(f,0,255).astype(np.uint8)


def pan_zoom(src,dx=0,dy=0,z=1):
    # The camera transform is subpixel and deterministic, not an image of a
    # source frame; the slight drifts reproduce virtual camera motion.
    M=np.array([[z,0,(1-z)*W*.5+dx],[0,z,(1-z)*H*.5+dy]],np.float32)
    return cv2.warpAffine(src,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)


class Backgrounds:
    def __init__(self):
        plates={}
        for name in ['cinematic_village','forest_path','house_close','house_wide',
                     'street_arch','spawn_village','castle_panorama','courtyard_close',
                     'courtyard_inside','forest_fight']:
            source=cv2.imread(str(ROOT/'assets'/f'{name}.png'),cv2.IMREAD_COLOR)
            if source is None:raise FileNotFoundError(name)
            plates[name]=cv2.resize(source,(W,H),interpolation=cv2.INTER_AREA)
        village=remap_x(plates['cinematic_village'],
                        [0,.282,.596,1],[0,.400,.590,1])
        self.village=grade_village_regions(_village(_grade(village,(1.03,.94,.96),(0,0,0),.55)))
        from .facade import add_facade
        self.village=add_facade(self.village,.75)
        # Synthetic depth-of-field: soften the distant castle/woodland, but
        # preserve foreground tree, building and character-sized surroundings.
        near=cv2.GaussianBlur(self.village,(0,0),2.5)
        far=cv2.GaussianBlur(self.village,(0,0),8.0)
        yy,xx=np.mgrid[:H,:W]
        far_weight=((xx<550)&(yy<360)&~((xx>270)&(xx<475)&(yy<315))).astype('float32')
        far_weight=cv2.GaussianBlur(far_weight,(0,0),15)[:,:,None]
        self.village=np.clip(near*(1-far_weight)+far*far_weight,0,255).astype('uint8')
        self.forest_path=grade_forest_path(cv2.GaussianBlur(_grade(plates['forest_path'],(1.03,1.01,.95),(0,0,0),.55),(0,0),1.8))
        # Align the doorway more closely without resampling recorded material.
        house=remap_x(plates['house_close'],[0,.39,.70,1],[0,.50,.81,1])
        from .facade import add_house_entry
        self.house_close=add_house_entry(_grade(house,(1.05,1.03,1.02),(-1,0,0),.45),.9)
        self.house_close=cv2.GaussianBlur(self.house_close,(0,0),2.5)
        self.house_wide=cv2.GaussianBlur(_grade(plates['house_wide'],(1.03,.97,.95),(0,0,0),.40),(0,0),1.8)
        self.street=cv2.GaussianBlur(_grade(plates['street_arch'],(1.14,1.14,1.12),(-1,0,1),.45),(0,0),2.3)
        self.spawn=cv2.GaussianBlur(_grade(plates['spawn_village'],(.98,1.10,1.08),(0,0,0),.20),(0,0),1.3)
        self.castle=cv2.GaussianBlur(_grade(plates['castle_panorama'],(1.05,1.03,1.01),(0,0,0),.35),(0,0),1.5)
        self.courtyard=cv2.GaussianBlur(_grade(plates['courtyard_close'],(1.01,1.04,1.03),(0,0,0),.25),(0,0),1.3)
        self.inside=cv2.GaussianBlur(_grade(plates['courtyard_inside'],(1.02,1.04,1.04),(0,0,0),.3),(0,0),1.5)
        self.fight=cv2.GaussianBlur(_grade(plates['forest_fight'],(1.20,1.13,1.15),(0,9,2),.20),(0,0),2.0)

    def get(self,t):
        if t<11.70:
            zoom=1.07 if t<1.13 else 1.06-.06*clamp((t-1.13)/1.10,0,1)
            dx=11 if t<1.1 else lerp(11,0,clamp((t-1.1)/1.3,0,1))
            return pan_zoom(self.village,dx,0,zoom)
        if t<15.90:
            return pan_zoom(self.forest_path,
                     dx=lerp(51,67,(t-11.7)/4.2),dy=lerp(-23,-36,(t-11.7)/4.2),z=1.29)
        if t<17.17:
            return pan_zoom(self.house_close,dx=1,dy=2,z=1.06)
        if t<18.78:
            return pan_zoom(self.house_wide,dx=lerp(-5,5,(t-17.17)/1.61),dy=3,z=1.04)
        if t<20.27:
            # Alternate side of the same brick street; cyan light on the right.
            im=pan_zoom(self.street,dx=-42,dy=5,z=1.15)
            tint=np.zeros_like(im);tint[:]=(112,77,25)
            cv2.addWeighted(im,.86,tint,.14,0,im)
            return im
        if t<26.10:
            f=clamp((t-24.6)/1.50,0,1)
            return pan_zoom(self.street,dx=lerp(3,-19,f),dy=lerp(0,5,f),z=lerp(1.02,1.17,f))
        if t<30.14:
            from .map_scene import draw_map
            return draw_map(t)
        if t<33.50:
            return pan_zoom(self.spawn,dx=lerp(-8,7,(t-30.14)/3.36),dy=-18,z=1.06)
        if t<37.93:
            return pan_zoom(self.castle,dx=lerp(-8,6,(t-33.50)/4.43),dy=5,z=1.01)
        if t<42.27:
            a=(t-37.93)
            jx=8*math.sin(a*9)+4*math.sin(a*31)
            jy=4*math.sin(a*10)+3*math.sin(a*22)
            z=1.12+.05*math.sin(a*4)
            return pan_zoom(self.fight,jx,jy,z)
        if t<44.42:
            # The difficulty overlay starts over a blurred forest fight, then
            # dissolves over a blurred grassy spawn field at ~43 seconds.
            src=self.fight if t<43.02 else self.spawn
            src=pan_zoom(src,0,0,1.12 if t<43.02 else 1.04)
            if t<43.02:
                cv2.circle(src,(520,298),34,(176,205,207),-1)
                cv2.circle(src,(615,443),34,(20,177,246),-1)
            cv2.fillPoly(src,[np.array([(680,386),(734,378),(817,416),(857,540),(683,540)],np.int32)],(174,24,16))
            return cv2.GaussianBlur(src,(0,0),10.8)
        if t<44.70:
            return pan_zoom(self.spawn,dx=-8,dy=-7,z=1.04)
        if t<51.97:
            d=t-44.70
            if d<4.75:
                dx=lerp(27,-24,d/4.75)
                z=lerp(1.00,1.28,d/4.75)
                return pan_zoom(self.spawn,dx,0,z)
            # walk toward the town wall
            return pan_zoom(self.courtyard,dx=lerp(-22,17,(d-4.75)/2.52),dy=lerp(7,-6,(d-4.75)/2.52),z=1.00+.06*(d-4.75))
        if t<59.0:
            d=t-51.97
            if d<1.04:
                return pan_zoom(self.courtyard,dx=lerp(12,-52,d/1.04),dy=lerp(-6,-18,d/1.04),z=lerp(1.07,1.34,d/1.04))
            # After ~53s the viewpoint is already inside the paved stone plaza.
            s=d-1.04
            base=pan_zoom(self.inside,dx=lerp(32,-34,s/5.99)+3*math.sin(s*8),
                          dy=lerp(3,-8,s/5.99)+2*math.sin(s*13),z=lerp(1.07,1.28,s/5.99))
            from .ground import add_floor
            return add_floor(base,t,intensity=.55)
        im=pan_zoom(self.inside,dx=-12,dy=-4,z=1.23)
        return np.clip(im.astype('float32')*.35,0,255).astype('uint8')
