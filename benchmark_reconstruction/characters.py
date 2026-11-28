"""Independently constructed and animated square-headed voxel puppets.

Coordinates for the rig are model-space pixels (nominal height 250).  The head,
torso, arms and legs are separate box-like solids.  No frame, skin or audio from
the reference recording is incorporated into these assets.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cv2
import numpy as np

CANVAS_W, CANVAS_H = 212, 285
C = (CANVAS_W // 2, 274)  # local origin at ground under the character


def _col(rgb, a=255):
    return int(rgb[2]), int(rgb[1]), int(rgb[0]), a


def _rgb(hexstr):
    h = hexstr.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _scale(color, amount):
    return tuple(max(0, min(255, int(c * amount))) for c in color)


def _rect(im, x1, y1, x2, y2, color):
    # Coordinates local to ground, in nominal pixels.
    cv2.rectangle(im, (int(round(x1+C[0])),int(round(y1+C[1]))),
                  (int(round(x2+C[0])),int(round(y2+C[1]))), _col(color), -1)


def _poly(im, pts, color):
    p=np.asarray([(int(round(x+C[0])),int(round(y+C[1]))) for x,y in pts],np.int32)
    cv2.fillConvexPoly(im,p,_col(color),cv2.LINE_AA)


def _line(im,p1,p2,color,w=1):
    cv2.line(im,(int(p1[0]+C[0]),int(p1[1]+C[1])),
             (int(p2[0]+C[0]),int(p2[1]+C[1])),_col(color),w,cv2.LINE_AA)


def _limb(im,x0,y0,x1,y1,width,color,edge_color=None,top=None):
    vx=x1-x0; vy=y1-y0; length=max(1,math.hypot(vx,vy))
    nx=-vy/length*width/2; ny=vx/length*width/2
    pts=[(x0+nx,y0+ny),(x0-nx,y0-ny),(x1-nx,y1-ny),(x1+nx,y1+ny)]
    _poly(im,pts,color)
    side = edge_color or _scale(color,.69)
    shift = 5
    _poly(im,[pts[1],pts[2],(pts[2][0]-shift,pts[2][1]-4),(pts[1][0]-shift,pts[1][1]-4)],side)
    if top is not None:
        _poly(im,[pts[0],pts[1],(pts[1][0]-shift,pts[1][1]-4),
                  (pts[0][0]-shift,pts[0][1]-4)],top)
    return pts


SKINS={
    'tux': dict(head='#9eaaaf', hair='#1a2634', face='#5dbac1', body='#161618', arms='#171616', legs='#171314', accent='#f1eae9', eyes='#242733'),
    'santa': dict(head='#eee9e0', hair='#bc0920', face='#fbf5e1', body='#383538', arms='#1226d3', legs='#b7020b', accent='#efc42e', eyes='#23212b'),
    'purple': dict(head='#9c06d5', hair='#c92cdb', face='#ad06df', body='#8212bb', arms='#8812c4', legs='#9420ce', accent='#ead24b', eyes='#301038'),
    'robot': dict(head='#f1f1f5', hair='#d7d8e2', face='#e5e8ec', body='#f1f2f6', arms='#f5f5f8', legs='#f5f6fa', accent='#222b38', eyes='#1a2136'),
    'blackred': dict(head='#101010', hair='#171319', face='#16151c', body='#171112', arms='#0e0d10', legs='#161116', accent='#a8272a', eyes='#c92a3c'),
    'black': dict(head='#202025', hair='#151219', face='#eee7dd', body='#161314', arms='#181619', legs='#19191c', accent='#d12434', eyes='#242225'),
    'warrior': dict(head='#e6c69a', hair='#d0ad26', face='#e8ceb0', body='#242a33', arms='#302b36', legs='#26343c', accent='#e8c238', eyes='#252435'),
    'pink': dict(head='#d9998a', hair='#f1b6a7', face='#edac97', body='#1a2028', arms='#20202b', legs='#151923', accent='#e24564', eyes='#e9dbcf'),
    'bluehood': dict(head='#271aa2', hair='#2719af', face='#e2dbdb', body='#5949bc', arms='#5542b5', legs='#4232a8', accent='#f3c3d5', eyes='#a3214d'),
    'pig': dict(head='#a468d1', hair='#4638bb', face='#aa77dc', body='#171b36', arms='#181935', legs='#17182d', accent='#fff7f5', eyes='#202031'),
    'kingwhite': dict(head='#c3936d', hair='#f6ce44', face='#b17e58', body='#eeeeee', arms='#efeff3', legs='#f0f1f5', accent='#eac43c', eyes='#342c25'),
    'armored': dict(head='#52ced4', hair='#34e2eb', face='#795a50', body='#40d0da', arms='#39c8d8', legs='#32bcd1', accent='#8cf3ed', eyes='#161723'),
    'default': dict(head='#c2a589', hair='#403132', face='#d2b39b', body='#353438', arms='#363039', legs='#24232b', accent='#eee5d7', eyes='#1e1e24'),
}


def sword(im, origin, angle=-35, length=88, metal='#d1d0c5', grip='#4c3022'):
    """Block-silhouette, shaded pixel edge and crossguard of a voxel sword."""
    direction=np.asarray((math.cos(math.radians(angle)),math.sin(math.radians(angle))))
    normal=np.asarray((-direction[1],direction[0]))
    o=np.asarray(origin,float)
    def p(d,w):return tuple(o+direction*d+normal*w)
    metal=_rgb(metal);grip=_rgb(grip)
    _poly(im,[p(-25,-5),p(-25,5),p(0,5),p(0,-5)],grip)
    _poly(im,[p(-2,-22),p(5,-22),p(7,22),p(0,22)],_rgb('#55515d'))
    _poly(im,[p(6,-8),p(10,-8),p(length-14,-7),p(length,0),p(length-14,7),p(7,8)],_scale(metal,.65))
    _poly(im,[p(9,-6),p(length-13,-5),p(length-5,0),p(10,0)],_scale(metal,1.16))
    # hand guard and handle grip
    for i in range(4):
        _line(im,p(-18+i*5,-5),p(-18+i*5,5),_scale(grip,1.3 if i%2 else .8),2)


def _head(im,kind, faceaway=False, profile=0):
    s={k:_rgb(v) for k,v in SKINS[kind].items()}
    hair=s['hair'];face=s['face'];accent=s['accent'];eyes=s['eyes']
    x1,x2=-36,36;y1,y2=-247,-174
    _rect(im,x1-5,y1-4,x2-4,y1+7,_scale(hair,1.08))
    _poly(im,[(x1-5,y1-4),(x1,y1),(x1,y2),(x1-5,y2-5)],_scale(hair,.55))
    _rect(im,x1,y1,x2,y2,s['head'])
    _rect(im,x2-7,y1,x2,y2-8,_scale(hair,.62))
    if faceaway:
        _rect(im,x1+6,y1+7,x2-7,y2-5,_scale(hair,.74))
        if kind=='robot':_rect(im,x1+12,y1+33,x1+24,y1+38,_rgb('#181922'))
        if kind=='blackred':
            _rect(im,-14,-225,12,-215,_rgb('#741416'))
    elif kind=='tux':
        _rect(im,-30,-224,21,-176,s['face']); _rect(im,-32,-247,32,-211,_rgb('#798d9a'))
        _rect(im,11,-243,37,-181,_rgb('#1c3144'))
        _rect(im,-13,-213,-1,-193,_rgb('#1a2531'));_rect(im,13,-211,24,-194,_rgb('#212334'))
        _rect(im,-26,-186,18,-178,_rgb('#57c1c4'))
        _rect(im,-35,-202,-28,-187,_rgb('#91a5ae'))
    elif kind=='santa':
        _rect(im,-36,-248,35,-229,_rgb('#ba0b21'))
        _rect(im,-39,-238,35,-227,_rgb('#fbf8ed'))
        _rect(im,-26,-216,-17,-207,eyes);_rect(im,5,-216,14,-207,eyes)
        for j in range(3):
            for i in range(9):
                _rect(im,-34+i*8,-203+j*9,-26+i*8,-195+j*9,
                      _rgb('#1c1a20') if (i+j)%2 else _rgb('#f7d547'))
    elif kind=='purple':
        _rect(im,-35,-249,36,-236,_rgb('#8f0bc2'))
        for i in range(5):
            _rect(im,-35+i*15,-252-(i%2)*4,-27+i*15,-239,accent)
        _rect(im,-16,-219,-10,-213,eyes);_rect(im,13,-219,20,-213,eyes)
        _rect(im,-16,-197,20,-191,eyes);_rect(im,-16,-201,-10,-194,eyes)
        _rect(im,15,-200,21,-194,eyes)
    elif kind=='robot':
        _rect(im,-31,-227,26,-184,_rgb('#e4e9f3'))
        _rect(im,-24,-226,27,-184,_rgb('#28334d'))
        _rect(im,-20,-223,24,-195,_rgb('#132139'))
        _rect(im,-15,-221,11,-216,_rgb('#738595'))
        _rect(im,-17,-188,-2,-182,_rgb('#121521'))
    elif kind=='bluehood':
        _rect(im,-37,-245,36,-181,_rgb('#211ba8'))
        _rect(im,-30,-233,23,-183,_rgb('#f1e5ea'))
        _rect(im,-24,-226,-12,-204,_rgb('#e697ae'))
        _rect(im,1,-227,14,-204,_rgb('#d24c76'))
        _rect(im,-23,-231,-9,-218,eyes);_rect(im,0,-232,15,-219,eyes)
        _rect(im,-2,-202,7,-191,_rgb('#292137'))
        _rect(im,22,-236,30,-188,_rgb('#1e1584'))
        _rect(im,27,-233,36,-191,_rgb('#3858db'))
    elif kind=='pig':
        _rect(im,-30,-239,30,-188,_rgb('#a86ad4'))
        _rect(im,-27,-237,-17,-217,_rgb('#292335'))
        _rect(im,3,-236,14,-219,_rgb('#282236'))
        _rect(im,-5,-211,8,-204,_rgb('#8061ba'))
        _rect(im,-36,-236,-29,-194,_rgb('#33214d'))
        _rect(im,30,-235,38,-191,_rgb('#303148'))
        _rect(im,-28,-253,28,-246,_rgb('#f5e885'))
        for x in [-28,-11,9,24]:_rect(im,x,-264,x+12,-248,_rgb('#fbe386'))
    elif kind=='warrior':
        _rect(im,-33,-247,34,-237,_rgb('#eddb46'))
        _rect(im,-30,-240,30,-232,_rgb('#ebe2b5'))
        _rect(im,-17,-219,-6,-207,eyes);_rect(im,11,-217,20,-207,eyes)
        _rect(im,-21,-193,18,-188,_rgb('#43362b'))
    elif kind=='kingwhite':
        _rect(im,-35,-239,32,-189,s['face'])
        _rect(im,-34,-252,32,-240,_rgb('#f8e16f'))
        for x in [-35,-16,2,22]:_rect(im,x,-264,x+11,-244,_rgb('#fce36f'))
        _rect(im,-13,-223,-5,-215,eyes);_rect(im,9,-224,17,-216,eyes)
        _rect(im,-18,-195,17,-188,_rgb('#46332c'))
    elif kind=='armored':
        _rect(im,-34,-248,34,-204,_rgb('#5eebee'))
        _rect(im,-29,-203,29,-178,_rgb('#6a5550'))
        _rect(im,-32,-226,-23,-204,_rgb('#adfcf8'))
        _rect(im,21,-226,32,-204,_rgb('#3abbd9'))
        _rect(im,-16,-204,-6,-198,_rgb('#181720'))
        _rect(im,6,-204,14,-198,_rgb('#181720'))
    elif kind=='blackred':
        _rect(im,-28,-222,-5,-210,_rgb('#6a0b10'))
        _rect(im,8,-227,26,-218,_rgb('#b22628'))
    elif kind=='black':
        _rect(im,-17,-214,-6,-203,eyes);_rect(im,10,-214,22,-203,eyes)
        _rect(im,-25,-243,28,-228,_rgb('#202021'))
    else:
        _rect(im,-32,-237,33,-224,hair)
        _rect(im,-15,-216,-5,-209,eyes);_rect(im,12,-216,22,-209,eyes)
        _rect(im,-9,-192,14,-187,_rgb('#53362e'))
    _line(im,(x1,y2),(x2,y2),_scale(hair,.55),2)


def _torso(im,kind):
    s={k:_rgb(v) for k,v in SKINS[kind].items()}
    _rect(im,-33,-171,33,-73,s['body'])
    _poly(im,[(-39,-175),(-33,-171),(33,-171),(39,-175)],_scale(s['body'],1.16))
    _poly(im,[(33,-171),(39,-175),(39,-80),(33,-73)],_scale(s['body'],.63))
    if kind in ('tux','black','pig','default'):
        _rect(im,-13,-169,12,-90,_rgb('#f5ede8'))
        _poly(im,[(-10,-169),(-1,-157),(-6,-122),(-12,-103)],_rgb('#181619'))
        _poly(im,[(7,-169),(17,-154),(12,-127),(8,-111)],_rgb('#29222b'))
        _rect(im,-4,-163,5,-115,_rgb('#191319') if kind=='tux' else _rgb('#bf2633'))
        if kind=='tux':
            _rect(im,-5,-159,5,-99,_rgb('#17141a'))
            _rect(im,20,-169,32,-158,_rgb('#a72b3a'))
        if kind=='pig':
            _rect(im,1,-155,8,-132,_rgb('#cb2642'))
            _rect(im,-30,-78,30,-73,_rgb('#0e101d'))
    elif kind=='santa':
        for j in range(8):
            for i in range(8):
                v=.8 if (i+j)%2 else 1.03
                _rect(im,-32+i*8,-170+j*11,-24+i*8,-160+j*11,_scale(s['body'],v))
    elif kind=='purple':
        _rect(im,-32,-169,32,-162,_rgb('#ac10ca'))
        _rect(im,5,-153,17,-147,_rgb('#9310c8'))
    elif kind=='robot':
        _rect(im,-13,-152,14,-144,_rgb('#1f2633'))
        _rect(im,-21,-112,21,-108,_rgb('#dfe1e8'))
    elif kind=='warrior':
        for i in range(5):_rect(im,-32,-165+i*19,32,-160+i*19,_rgb('#969daf'))
        _rect(im,-23,-170,25,-160,_rgb('#d7ced5'))
    elif kind=='pink':
        _rect(im,-29,-166,29,-90,_rgb('#283038'))
        _rect(im,-26,-153,-16,-140,_rgb('#9e343a'))
    elif kind=='bluehood':
        _rect(im,-27,-170,28,-151,_rgb('#37249c'))
        _rect(im,-13,-160,12,-105,_rgb('#8c7ee1'))
        _rect(im,-13,-124,12,-114,_rgb('#aa97e5'))
        _rect(im,-33,-81,32,-73,_rgb('#362592'))
    elif kind=='kingwhite':
        _rect(im,-31,-170,32,-90,_rgb('#efeded'))
        _rect(im,-15,-152,14,-146,_rgb('#fffffc'))
    elif kind=='armored':
        _rect(im,-25,-158,25,-87,_rgb('#40d2db'))
        _rect(im,-26,-159,12,-153,_rgb('#a9f7fc'))
        _rect(im,-13,-127,13,-115,_rgb('#5fe6e5'))
    elif kind=='blackred':
        _rect(im,-18,-162,18,-110,_rgb('#8c1b20'))
        _rect(im,-13,-157,12,-117,_rgb('#aa2327'))
        _rect(im,-2,-144,5,-122,_rgb('#e43c43'))


def puppet_image(kind='default',phase=0,back=False,attack=0,pose='stand',weapon=None,body_yaw=0):
    """Draw a new independently animated puppet at a canonical resolution.

    phase, attack and pose are control parameters, not sampled video pixels.
    """
    if kind not in SKINS: kind='default'
    im=np.zeros((CANVAS_H,CANVAS_W,4),dtype=np.uint8)
    skin={k:_rgb(v) for k,v in SKINS[kind].items()}
    swing=math.sin(phase*2*math.pi)
    stride=18*swing if pose in ('walk','run') else (5*swing if pose=='idle' else 0)
    left_lift=max(0,-swing)*13 if pose=='run' else 0
    right_lift=max(0,swing)*13 if pose=='run' else 0
    if pose=='jump':left_lift=right_lift=14
    if pose=='fall':stride=34
    # Hinged rectangular legs, back before front.
    if kind=='santa':
        legleft=_rgb('#b40010');legright=_rgb('#c00b14')
    else:legleft=skin['legs'];legright=_scale(skin['legs'],.95)
    p1=_limb(im,-17,-75,-18+stride, -4-left_lift,30,legleft)
    p2=_limb(im,17,-75,17-stride, -4-right_lift,30,legright)
    _rect(im,-30,-81,31,-69,skin['body'])
    # Back arm drawn beneath body.
    arm=skin['arms'];hand=skin['face'] if kind not in ('robot','purple','santa','bluehood','pig','armored') else arm
    leftx=-45-8*swing if pose in ('walk','run') else -43
    lefty=-78+max(0,swing)*20 if pose=='run' else -76
    _limb(im,-42,-160,leftx,lefty,27,arm)
    if kind not in ('robot','bluehood','purple','santa','armored'):
        _rect(im,leftx-12,lefty-6,leftx+9,lefty+6,hand)
    _torso(im,kind)
    # Head and a short neck; head follows the body.
    _rect(im,-22,-180,22,-165,skin['body'])
    _head(im,kind,faceaway=back)
    rightx=43+9*swing if pose in ('walk','run') else 43
    righty=-79+max(0,-swing)*18 if pose=='run' else -82
    if attack:
        rightx=65;righty=-145-42*attack
    _limb(im,42,-161,rightx,righty,28,_scale(arm,1.05))
    if kind not in ('robot','bluehood','purple','santa','armored','pig'):
        _rect(im,rightx-11,righty-4,rightx+10,righty+8,hand)
    if kind=='santa':
        for x1,x2 in [(-56,-32),(32,56)]:
            _rect(im,x1,-89,x2,-84,_rgb('#1720ae'))
    if weapon:
        if weapon in ('diamond','enchanted'):
            color='#52d9df' if weapon=='diamond' else '#dfc8ee'
        elif weapon=='gold':color='#f6de46'
        else:color='#d6d7db'
        angle=-32 if attack==0 else -42-54*attack
        sword(im,(rightx+6,righty+3),angle,80,metal=color)
    return im


def person(frame,kind,x,feet,scale=1,phase=0,back=False,attack=0,
           pose='stand',weapon=None,tilt=0,shadow=True,opacity=1):
    """Alpha composite a generated square-headed articulated character.

    Coordinates x/feet and scaling refer to the 960x540 working canvas.
    """
    height=int(280*scale)
    if height<4:return
    if shadow:
        sw=int(47*scale);sh=int(9*scale)
        if sw>0 and sh>0:
            dark=frame.copy()
            cv2.ellipse(dark,(int(x),int(feet+sh*.25)),(sw,sh),0,0,360,(12,30,23),-1,cv2.LINE_AA)
            cv2.addWeighted(dark,.21,frame,.79,0,frame)
    art=puppet_image(kind,phase,back,attack,pose,weapon)
    # First apply scale and rotation about foot. Border alpha remains transparent.
    if abs(tilt)>0.1:
        center=(C[0],C[1])
        M=cv2.getRotationMatrix2D(center,tilt,1)
        art=cv2.warpAffine(art,M,(CANVAS_W,CANVAS_H),flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    if scale!=1:
        art=cv2.resize(art,(max(1,int(CANVAS_W*scale)),max(1,int(CANVAS_H*scale))),interpolation=cv2.INTER_AREA if scale<1 else cv2.INTER_LINEAR)
    ah,aw=art.shape[:2]
    dx=int(x-aw/2);dy=int(feet-C[1]*scale)
    x1=max(0,dx);y1=max(0,dy);x2=min(frame.shape[1],dx+aw);y2=min(frame.shape[0],dy+ah)
    if x1>=x2 or y1>=y2:return
    src=art[y1-dy:y2-dy,x1-dx:x2-dx]
    a=src[:,:,3:4].astype(np.float32)/255.0*opacity
    # avoid a full-frame intermediate allocation
    dst=frame[y1:y2,x1:x2]
    np.copyto(dst,np.clip(src[:,:,:3].astype(np.float32)*a+dst.astype(np.float32)*(1-a),0,255).astype(np.uint8))
