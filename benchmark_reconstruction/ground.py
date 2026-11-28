"""Independent perspective-mapped cobblestone shader for moving gameplay shots.

The camera ray for each lower-screen pixel intersects a mathematical ground
plane. A deterministic tile hash colors stone and mortar in world space, so
moving the camera advances bricks in perspective, unlike panning a still.
"""
from __future__ import annotations
import numpy as np

W,H=960,540
Y,X=np.mgrid[0:H,0:W].astype('float32')
DY=np.maximum(1,Y-198)
DEPTH=810/DY
WORLD_X=(X-480)*DEPTH/630


def _hash(x,z):
    v=np.sin(x*127.1+z*311.7)*43758.5453
    return v-np.floor(v)


def add_floor(img,t,intensity=.75):
    x=WORLD_X+(t-52.9)*.12
    z=DEPTH+(t-52.9)*1.22
    v=z/.62
    row=np.floor(v)
    u=x/.64+(row%2)*.5
    col=np.floor(u)
    frac_u=u-col;frac_v=v-row
    seed=_hash(col,row)
    # Morton-style multiscale random tiling from coordinate hashes.
    texture=_hash(np.floor(x*8),np.floor(z*8))
    mid=_hash(np.floor(x*3),np.floor(z*3))
    diffuse=np.clip(91+(seed-.5)*26+(texture-.5)*27+(mid-.5)*12,45,143)
    tile=(frac_u<.030)|(frac_v<.065)|(frac_u>.976)
    diffuse[tile]*=.74
    # Square sporadic cobblestones are individually lit near the far edge.
    alt=np.clip(diffuse+(seed-.5)*10,0,255)
    floor=np.empty_like(img,dtype='float32')
    floor[:,:,0]=np.clip(alt+7,0,255)
    floor[:,:,1]=np.clip(diffuse+2,0,255)
    floor[:,:,2]=np.clip(diffuse,0,255)
    # Avoid covering the foot of the columns on the right: this per-pixel
    # depth boundary follows the lower edge of the plaza's architecture.
    start=265+115*np.clip((X-330)/370,0,1)
    fade=np.clip((Y-start)/130,0,1)*intensity
    if t<53.65:fade*=np.clip((t-52.98)/.67,0,1)
    # Make larger areas of grass visible between stone paths when the viewpoint
    # bends outside the colonnade, using low-frequency coherent waves.
    if 55.3<t<56.35:
        grass=((X<300)&(Y>340))
        floor[:,:,0][grass]=50+(texture[grass]-.5)*19
        floor[:,:,1][grass]=111+(texture[grass]-.5)*22
        floor[:,:,2][grass]=59+(texture[grass]-.5)*19
    a=fade[:,:,None]
    return np.clip(img.astype('float32')*(1-a)+floor*a,0,255).astype('uint8')
