"""Procedural map on a timber table, assembled entirely from generated geometry.

Neither the forest raster nor any map region is obtained from source-video pixels.
"""
from __future__ import annotations
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

BASE=Path(__file__).resolve().parent
W,H=960,540


def mix(a,b,k):return (a*(1-k)+b*k).astype(np.uint8)


def _wood():
    rng=np.random.default_rng(717)
    img=np.zeros((H,W,3),dtype=np.uint8)
    # Interleaved horizontal plank courses with independently generated block grain.
    for row in range(0,H,48):
        col=(62+int(rng.integers(-9,10)),107+int(rng.integers(-11,12)),153+int(rng.integers(-13,14)))
        cv2.rectangle(img,(0,row),(W,row+46),col,-1)
        cv2.line(img,(0,row+46),(W,row+46),(56,89,121),4)
        cv2.line(img,(0,row+2),(W,row+2),(109,158,200),2)
        x=-20
        while x<W:
            size=int(rng.integers(22,65));x+=size
            cv2.rectangle(img,(x,row+int(rng.integers(4,30))),(x+int(rng.integers(10,60)),row+int(rng.integers(31,46))),
                (int(col[0]*rng.uniform(.87,1.12)),int(col[1]*rng.uniform(.87,1.12)),int(col[2]*rng.uniform(.87,1.12))),-1)
        for j in range(6):
            y=row+int(rng.integers(5,43))
            cv2.line(img,(0,y),(W,y),tuple(int(v*rng.uniform(.85,1.1)) for v in col),int(rng.integers(1,4)))
    return img


def _biome_field(mw,mh):
    rng=np.random.default_rng(342)
    # Coherent altitude/noise fields select hand-placed mountain and river biomes.
    small=rng.random((30,57)).astype(np.float32)
    smooth=cv2.resize(small,(mw,mh),interpolation=cv2.INTER_CUBIC)
    noise=rng.normal(0,1,(mh,mw)).astype(np.float32)
    coarse=cv2.resize(rng.random((mh//4,mw//4)).astype(np.float32),(mw,mh),interpolation=cv2.INTER_NEAREST)
    Y,X=np.mgrid[:mh,:mw].astype(np.float32)
    green=np.empty((mh,mw,3),dtype=np.uint8)
    v=np.clip((smooth-.5)*34+(coarse-.5)*19+noise*5,-34,35)
    green[:,:,0]=np.clip(42+v*.57,0,255)
    green[:,:,1]=np.clip(103+v,0,255)
    green[:,:,2]=np.clip(51+v*.70,0,255)
    # Snow patches are irregular shapes, mainly along the edges and southern band.
    mountain=np.zeros((mh,mw),dtype=np.float32)
    for x0,y0,rx,ry in [(.19,.07,.19,.12),(.50,.04,.10,.08),(.90,.04,.14,.13),
                         (.02,.69,.11,.17),(.16,.94,.13,.19),(.42,.95,.19,.15),
                         (.55,.82,.16,.15),(.88,.60,.15,.22),(1.00,.84,.10,.17)]:
        dx=(X/mw-x0)/rx;dy=(Y/mh-y0)/ry
        blob=1.0-dx*dx-dy*dy
        mountain=np.maximum(mountain,blob)
    snow=mountain+cv2.resize(rng.normal(0,1,(mh//3,mw//3)).astype('float32'),(mw,mh),interpolation=cv2.INTER_NEAREST)*.15 > .48
    snowv=rng.normal(0,11,(mh,mw))
    green[:,:,0][snow]=np.clip(212+snowv[snow],0,255)
    green[:,:,1][snow]=np.clip(221+snowv[snow],0,255)
    green[:,:,2][snow]=np.clip(222+snowv[snow],0,255)
    # Dense tiny canopy marks, rocky outcrops and meadow trails.
    tree=(rng.random((mh,mw))<.10)&(~snow)
    green[:,:,0][tree]=np.clip(green[:,:,0][tree]*.72,0,255)
    green[:,:,1][tree]=np.clip(green[:,:,1][tree]*.77,0,255)
    green[:,:,2][tree]=np.clip(green[:,:,2][tree]*.63,0,255)
    xx,yy=mw*.87,mh*.59
    lake=(((X-xx)/(mw*.055))**2+((Y-yy)/(mh*.055))**2)<1
    green[lake]=(171,149,72)
    lake2=(((X-mw*.06)/(mw*.075))**2+((Y-mh*.90)/(mh*.035))**2)<1
    green[lake2]=(179,150,63)
    return green


def _ring(image,cx,cy,r):
    # Map-view aerial towers, paving and roofs rather than an embedded photograph.
    rng=np.random.default_rng(219)
    for k in range(45):
        a=2*np.pi*k/45
        x=int(cx+np.cos(a)*r);y=int(cy+np.sin(a)*r*.74)
        cv2.rectangle(image,(x-2,y-2),(x+3,y+2),(104,98,89),-1)
        cv2.rectangle(image,(x-1,y-1),(x+1,y+1),(148,143,130),-1)
    cv2.ellipse(image,(cx,cy),(r//3,r//4),0,0,360,(67,101,78),-1)
    for k in range(75):
        x=int(rng.normal(cx,r*.33));y=int(rng.normal(cy,r*.24))
        if 0<=y<image.shape[0] and 0<=x<image.shape[1]:
            cv2.rectangle(image,(x,y),(x+int(rng.integers(2,7)),y+int(rng.integers(2,5))),
                     tuple(int(v) for v in rng.choice([[68,76,73],[103,91,71],[134,113,79],[60,84,93]])),-1)
    cv2.rectangle(image,(cx-5,cy-5),(cx+5,cy+4),(70,67,67),-1)
    cv2.rectangle(image,(cx-2,cy-2),(cx+2,cy+1),(56,122,139),-1)


def _base_map():
    m=np.zeros((H,W,3),np.uint8)
    wood=_wood(); m[:]=wood
    x0,y0,x1,y1=92,33,866,492
    cv2.rectangle(m,(x0+7,y0+10),(x1+8,y1+9),(39,59,82),-1)
    # Jagged papyrus perimeter. Algorithmic jagged geometry avoids rectangular digital look.
    rng=np.random.default_rng(181)
    poly=[(x0,y0+10)]
    x=x0
    while x<x1:
        poly.extend([(x,y0+int(rng.integers(1,11))), (min(x+int(rng.integers(7,18)),x1),y0+int(rng.integers(1,11)))])
        x+=int(rng.integers(18,31))
    poly.extend([(x1,y0+10),(x1,y1-8)])
    x=x1
    while x>x0:
        poly.append((x,y1-int(rng.integers(0,12))));x-=int(rng.integers(14,27))
    poly.extend([(x0,y1-6)])
    cv2.fillPoly(m,[np.asarray(poly,np.int32)],(181,204,224))
    cv2.rectangle(m,(x0+12,y0+12),(x1-12,y1-14),(167,188,207),-1)
    cv2.rectangle(m,(x0+18,y0+18),(x1-18,y1-20),(214,222,220),-1)
    # Pixel-detailed procedural biomes, not any recorded map content.
    image=_biome_field(x1-x0-46,y1-y0-47)
    _ring(image,int(image.shape[1]*.50),int(image.shape[0]*.52),int(image.shape[1]*.084))
    for x,y,size in [(.045,.54,14),(.28,.58,17),(.46,.88,17),(.76,.21,15)]:
        xx=int(image.shape[1]*x);yy=int(image.shape[0]*y)
        cv2.circle(image,(xx,yy),size,(70,79,78),-1)
        cv2.rectangle(image,(xx-size//3,yy-size//3),(xx+size//3,yy+size//4),(125,117,103),-1)
    m[y0+22:y1-25,x0+23:x1-23]=image
    # Blurred printed-edge transition with paper scallops.
    cv2.rectangle(m,(x0+20,y0+20),(x1-20,y1-23),(162,181,174),2)
    for pos in np.arange(x0+24,x1-24,11):
        yy=y0+int(rng.integers(19,29));cv2.rectangle(m,(int(pos),yy),(int(pos+8),yy+5),(185,200,203),-1)
        yy=y1-int(rng.integers(22,31));cv2.rectangle(m,(int(pos),yy),(int(pos+6),yy+4),(184,198,201),-1)
    return m


def _add_label(img,text,xy):
    # Downsampled hand-set typography mimics the blocky labels in an aerial map.
    font=cv2.FONT_HERSHEY_SIMPLEX
    size=cv2.getTextSize(text,font,.59,1)[0]
    x,y=xy
    cv2.rectangle(img,(x-3,y-size[1]-5),(x+size[0]+5,y+6),(6,9,8),-1)
    cv2.putText(img,text,(x,y),font,.59,(226,231,233),1,cv2.LINE_AA)
    cv2.rectangle(img,(x+size[0]//2-3,y+5),(x+size[0]//2+3,y+23),(12,12,11),-1)
    cv2.rectangle(img,(x+size[0]//2-1,y+7),(x+size[0]//2+1,y+18),(255,255,255),-1)


BACKGROUND=_base_map()


def draw_map(t):
    """t is video time; the triangular opening of the paper is animated."""
    out=BACKGROUND.copy()
    progress=np.clip((t-26.05)/.69,0,1)
    if progress<.98:
        # A hinged sheet swings away, revealing the aerial map beneath.
        x0,y0=102,56;x1,y1=856,475
        farx=int(x0+(x1-x0)*progress)
        sheet=np.array([[x0,y0],[farx,y0],[int(200+(1-progress)*410),y1],[x0,y1]],np.int32)
        cv2.fillPoly(out,[sheet],(188,211,232))
        # The lead fold casts a subtle line of shadow.
        cv2.line(out,(farx,y0),(int(200+(1-progress)*410),y1),(128,158,181),4)
    if progress>.78:
        for text,pos in [('Home',(232,152)),('Castle',(644,132)),('Cornucopia',(423,251)),('Tower',(409,361))]:
            _add_label(out,text,pos)
    return out
