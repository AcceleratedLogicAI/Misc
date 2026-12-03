import numpy as np
import math
from numba import njit, prange

# Material IDs
AIR=0; GRASS=1; DIRT=2; STONE=3; SAND=4; SANDSTONE=5; WATER=6; WOOD=7; LEAVES=8
PLANKS=9; BRICK=10; GOLD=11; RED=12; WHITE=13; DARK=14; GLASS=15; TORCH=16
SKIN=17; SHIRT=18; PANTS=19; HAIR=20; BLACK=21; GREEN=22; BLUE=23; YELLOW=24
COBBLE=25; SNOW=26; BEDROCK=27; IRON=28; LAVA=29; CARPET=30

# Base RGB colors (linear-ish, 0-255)
PALETTE = np.array([
    [0,0,0],        # air
    [96,158,52],    # grass
    [134,96,67],    # dirt
    [128,128,128],  # stone
    [219,207,163],  # sand
    [212,194,143],  # sandstone
    [52,116,200],   # water
    [104,80,49],    # wood
    [58,138,44],    # leaves
    [170,138,84],   # planks
    [150,70,55],    # brick
    [240,200,60],   # gold
    [180,40,35],    # red
    [230,230,230],  # white
    [45,45,48],     # dark
    [170,215,230],  # glass
    [250,200,90],   # torch
    [200,160,120],  # skin
    [60,120,200],   # shirt
    [50,60,140],    # pants
    [60,40,25],     # hair
    [20,20,20],     # black
    [60,160,60],    # green
    [50,90,200],    # blue
    [230,200,50],   # yellow
    [110,110,110],  # cobble
    [240,250,250],  # snow
    [50,50,50],     # bedrock
    [200,200,205],  # iron
    [240,120,30],   # lava
    [160,40,40],    # carpet
], dtype=np.float32)

@njit(cache=True)
def _hash3(x,y,z):
    n = (x*374761393 + y*668265263 + z*2147483647) & 0x7fffffff
    n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 255) / 255.0

@njit(parallel=True, cache=True)
def render_kernel(voxels, palette, W, H, cam, yaw, pitch, fov, maxdist, sky_top, sky_bot, fog_strength, sun_dir):
    img = np.zeros((H,W,3), dtype=np.uint8)
    depth = np.full((H,W), maxdist, dtype=np.float32)
    X,Y,Z = voxels.shape
    aspect = W/H
    f = math.tan(fov*0.5*math.pi/180.0)
    cy = math.cos(yaw); sy = math.sin(yaw); cp = math.cos(pitch); sp = math.sin(pitch)
    # forward vector
    fwd = np.array([sy*cp, sp, cy*cp])
    right = np.array([cy, 0.0, -sy])
    up = np.array([-sy*sp, cp, -cy*sp])
    for py in prange(H):
        ndc_y = (1.0 - 2.0*(py+0.5)/H) * f
        for px in range(W):
            ndc_x = (2.0*(px+0.5)/W - 1.0) * f * aspect
            d = fwd + right*ndc_x + up*ndc_y
            norm = math.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])
            d = d / norm
            ox,oy,oz = cam[0],cam[1],cam[2]
            dx,dy,dz = d[0],d[1],d[2]
            # DDA
            ix = int(math.floor(ox)); iy=int(math.floor(oy)); iz=int(math.floor(oz))
            stepx = 1 if dx>0 else -1; stepy = 1 if dy>0 else -1; stepz = 1 if dz>0 else -1
            tdx = abs(1.0/dx) if abs(dx)>1e-8 else 1e12
            tdy = abs(1.0/dy) if abs(dy)>1e-8 else 1e12
            tdz = abs(1.0/dz) if abs(dz)>1e-8 else 1e12
            if abs(dx)>1e-8:
                tmaxx = ((ix+1 if stepx>0 else ix) - ox) / dx
                if tmaxx < 0: tmaxx = -tmaxx
            else: tmaxx = 1e12
            if abs(dy)>1e-8:
                tmaxy = ((iy+1 if stepy>0 else iy) - oy) / dy
                if tmaxy < 0: tmaxy = -tmaxy
            else: tmaxy = 1e12
            if abs(dz)>1e-8:
                tmaxz = ((iz+1 if stepz>0 else iz) - oz) / dz
                if tmaxz < 0: tmaxz = -tmaxz
            else: tmaxz = 1e12
            t=0.0; face=0; mat=0
            hit=False
            for _ in range(512):
                if tmaxx < tmaxy and tmaxx < tmaxz:
                    ix += stepx; t = tmaxx; tmaxx += tdx; face=0
                elif tmaxy < tmaxz:
                    iy += stepy; t = tmaxy; tmaxy += tdy; face=1
                else:
                    iz += stepz; t = tmaxz; tmaxz += tdz; face=2
                if t > maxdist: break
                if ix<0 or iy<0 or iz<0 or ix>=X or iy>=Y or iz>=Z:
                    # outside world: treat as air, but stop below/above
                    if iy<0: break
                    if iy>=Y:
                        continue
                    continue
                m = voxels[ix,iy,iz]
                if m != AIR:
                    mat = m; hit=True; break
            # sky color
            sky_t = max(0.0, min(1.0, d[1]*0.5+0.5))
            sky = sky_bot*(1.0-sky_t) + sky_top*sky_t
            # sun glow
            sund = max(0.0, d[0]*sun_dir[0]+d[1]*sun_dir[1]+d[2]*sun_dir[2])
            sun = sund**64 * 0.6 + sund**8 * 0.12
            sky = sky + sun*np.array([255.0,240.0,200.0])
            if not hit:
                img[py,px,0]=min(255,max(0,sky[0])); img[py,px,1]=min(255,max(0,sky[1])); img[py,px,2]=min(255,max(0,sky[2]))
                continue
            depth[py,px]=t
            base = palette[mat]
            # variation
            h = _hash3(ix,iy,iz)
            var = 0.86 + 0.28*h
            # face shading
            if face==1:
                shade = 1.0 if stepy<0 else 0.55
            elif face==0:
                shade = 0.82
            else:
                shade = 0.70
            # simple directional light
            col = base * var * shade
            # water transparency-ish: blend with sky
            if mat == WATER:
                col = col*0.8 + sky*0.2
            # fog
            fog = 1.0 - math.exp(-t*fog_strength)
            fog = min(1.0, max(0.0, fog))
            col = col*(1.0-fog) + sky*fog
            img[py,px,0]=min(255,max(0,col[0])); img[py,px,1]=min(255,max(0,col[1])); img[py,px,2]=min(255,max(0,col[2]))
    return img, depth

def make_camera(pos, yaw, pitch, fov=70.0):
    return (np.array(pos,dtype=np.float32), float(yaw), float(pitch), float(fov))

def project_point(p, cam, W, H):
    pos,yaw,pitch,fov = cam
    cy=math.cos(yaw); sy=math.sin(yaw); cp=math.cos(pitch); sp=math.sin(pitch)
    fwd=np.array([sy*cp, sp, cy*cp]); right=np.array([cy,0,-sy]); up=np.array([-sy*sp,cp,-cy*sp])
    rel=np.array(p,dtype=float)-pos
    x=rel@right; y=rel@up; z=rel@fwd
    if z<=0.05: return None
    f=math.tan(fov*0.5*math.pi/180.0); aspect=W/H
    ndc_x=x/(z*f*aspect); ndc_y=y/(z*f)
    return ((ndc_x*0.5+0.5)*W, (0.5-ndc_y*0.5)*H, z)

class World:
    def __init__(self, sx=256, sy=80, sz=256):
        self.a=np.zeros((sx,sy,sz),dtype=np.uint8)
    def set(self,x,y,z,m):
        if 0<=x<self.a.shape[0] and 0<=y<self.a.shape[1] and 0<=z<self.a.shape[2]: self.a[x,y,z]=m
    def box(self,x0,y0,z0,x1,y1,z1,m):
        self.a[max(0,x0):x1,max(0,y0):y1,max(0,z0):z1]=m
    def heightmap(self, heights, mat=GRASS, base=DIRT, stone_h=4):
        X,Y,Z=self.a.shape
        for x in range(X):
            for z in range(Z):
                h=int(heights[x,z])
                if h>0:
                    self.a[x,0:max(1,h-stone_h),z]=base
                    self.a[x,max(1,h-stone_h):h,z]=mat
    def tree(self,x,y,z,h=5):
        self.box(x,y,z,x+1,y+h,z+1,WOOD)
        self.box(x-2,y+h-2,z-2,x+3,y+h+1,z+3,LEAVES)
        self.box(x-1,y+h+1,z-1,x+2,y+h+3,z+2,LEAVES)
    def render(self, cam, W=960,H=540, maxdist=180, sky_top=(110,160,220), sky_bot=(190,215,240), fog=0.012, sun=(0.4,0.8,0.3)):
        pos,yaw,pitch,fov=cam
        return render_kernel(self.a, PALETTE, W,H,pos,yaw,pitch,fov,maxdist,
                             np.array(sky_top,dtype=np.float32),np.array(sky_bot,dtype=np.float32),
                             fog, np.array(sun,dtype=np.float32))