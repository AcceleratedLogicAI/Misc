import numpy as np
from numba import njit, prange
AIR=0; GRASS=1; DIRT=2; STONE=3; SAND=4; RED_SAND=5; TERRACOTTA=6; RED_TERRACOTTA=7; ORANGE_TERRACOTTA=8
OAK_LOG=9; OAK_PLANKS=10; LEAVES=11; STONE_BRICKS=12; COBBLESTONE=13; WATER=14; GLASS=15; GLOWSTONE=16
BRICKS=17; CLAY=18; SNOW=19; OBSIDIAN=20; CHEST=21; CRAFTING=22; FURNACE=23; IRON_BLOCK=24; GOLD_BLOCK=25
DIAMOND_BLOCK=26; TNT=27; BOOKSHELF=28; MOSSY_COBBLE=29; DARK_OAK_LOG=30; DARK_OAK_PLANKS=31
WHITE_WOOL=32; GRAY_WOOL=33; BLACK_WOOL=34; RED_WOOL=35; BLUE_WOOL=36; GREEN_WOOL=37; YELLOW_WOOL=38
LIME_WOOL=39; PURPLE_WOOL=40; PINK_WOOL=41; CYAN_WOOL=42; LIGHT_BLUE_WOOL=43; BROWN_WOOL=44; CLOUD=45
TEX_SIZE=16

def _noise_tex(rng,base,vary,style='noise'):
    base=np.array(base,dtype=np.float32)
    if style=='noise':
        tex=base+rng.integers(-vary,vary+1,size=(TEX_SIZE,TEX_SIZE,1))
    elif style=='speckle':
        tex=base+rng.integers(-vary,vary+1,size=(TEX_SIZE,TEX_SIZE,1))
        mask=rng.random((TEX_SIZE,TEX_SIZE,1))<0.15
        tex=np.where(mask,base-vary*1.5,tex)
    elif style=='bricks':
        tex=base+rng.integers(-vary,vary+1,size=(TEX_SIZE,TEX_SIZE,1))
        mortar=np.array([160,160,160],np.float32)
        tex[0:2,:]=mortar; tex[8:10,:]=mortar; tex[:,0:2]=mortar
        tex[2:8,4:6]=mortar; tex[10:16,12:14]=mortar; tex[2:8,12:14]=mortar; tex[10:16,4:6]=mortar
    elif style=='planks':
        tex=base+rng.integers(-vary,vary+1,size=(TEX_SIZE,TEX_SIZE,1))
        for y in [0,4,8,12]: tex[y:y+1,:]=base*0.65
        tex[4:8,8:9]=base*0.7; tex[12:16,4:5]=base*0.7
    elif style=='log':
        tex=base+rng.integers(-vary,vary+1,size=(TEX_SIZE,TEX_SIZE,1)); tex[:,::4]=base*0.7
    return np.clip(tex,0,255).astype(np.uint8)

def build_textures():
    rng=np.random.default_rng(12345)
    tex=np.zeros((64,TEX_SIZE,TEX_SIZE,3),np.uint8)
    def put(i,a): tex[i]=a
    put(GRASS,_noise_tex(rng,[94,140,54],22)); put(DIRT,_noise_tex(rng,[134,96,67],20)); put(STONE,_noise_tex(rng,[128,128,128],16))
    put(SAND,_noise_tex(rng,[219,207,163],12)); put(RED_SAND,_noise_tex(rng,[190,100,50],16))
    put(TERRACOTTA,_noise_tex(rng,[150,90,60],12)); put(RED_TERRACOTTA,_noise_tex(rng,[140,60,45],12)); put(ORANGE_TERRACOTTA,_noise_tex(rng,[160,85,40],12))
    put(OAK_LOG,_noise_tex(rng,[105,85,50],12,'log')); put(OAK_PLANKS,_noise_tex(rng,[170,140,90],10,'planks'))
    put(LEAVES,_noise_tex(rng,[55,110,35],28,'speckle')); put(STONE_BRICKS,_noise_tex(rng,[120,120,120],10,'bricks'))
    put(COBBLESTONE,_noise_tex(rng,[110,110,110],24,'speckle')); put(WATER,_noise_tex(rng,[50,100,200],8))
    put(GLASS,_noise_tex(rng,[200,230,240],4)); put(GLOWSTONE,_noise_tex(rng,[240,210,130],18,'speckle'))
    put(BRICKS,_noise_tex(rng,[150,70,55],12,'bricks')); put(CLAY,_noise_tex(rng,[160,165,175],10)); put(SNOW,_noise_tex(rng,[240,245,250],5))
    put(OBSIDIAN,_noise_tex(rng,[25,18,40],8,'speckle')); put(CHEST,_noise_tex(rng,[150,105,45],10,'planks'))
    put(CRAFTING,_noise_tex(rng,[160,120,70],10,'planks')); put(FURNACE,_noise_tex(rng,[100,100,100],10,'bricks'))
    put(IRON_BLOCK,_noise_tex(rng,[220,220,220],6)); put(GOLD_BLOCK,_noise_tex(rng,[240,210,60],8)); put(DIAMOND_BLOCK,_noise_tex(rng,[90,220,215],10))
    put(TNT,_noise_tex(rng,[200,50,40],12)); put(BOOKSHELF,_noise_tex(rng,[140,100,60],14,'planks')); put(MOSSY_COBBLE,_noise_tex(rng,[90,115,80],22,'speckle'))
    put(DARK_OAK_LOG,_noise_tex(rng,[60,45,25],10,'log')); put(DARK_OAK_PLANKS,_noise_tex(rng,[90,65,40],10,'planks'))
    for bid,col in [(WHITE_WOOL,[230,230,230]),(GRAY_WOOL,[110,110,110]),(BLACK_WOOL,[30,30,30]),(RED_WOOL,[160,40,35]),(BLUE_WOOL,[45,55,160]),(GREEN_WOOL,[60,130,50]),(YELLOW_WOOL,[220,200,60]),(LIME_WOOL,[120,200,60]),(PURPLE_WOOL,[110,50,160]),(PINK_WOOL,[230,140,170]),(CYAN_WOOL,[50,140,150]),(LIGHT_BLUE_WOOL,[110,160,220]),(BROWN_WOOL,[100,70,45])]: put(bid,_noise_tex(rng,col,8))
    put(CLOUD,_noise_tex(rng,[238,244,252],4))
    return tex
TEXTURES=build_textures()

@njit(cache=True)
def _sky(dx,dy,dz,sky_top,sky_horizon,sun_dir,sky_norm):
    r=max(0.0,min(1.0,dy*sky_norm)); t=1.0-(1.0-r)**4
    return ((sky_horizon[0]*(1-t)+sky_top[0]*t)*255,(sky_horizon[1]*(1-t)+sky_top[1]*t)*255,(sky_horizon[2]*(1-t)+sky_top[2]*t)*255)

@njit(cache=True,parallel=True)
def render_world(voxels,textures,cam_pos,yaw,pitch,fov,width,height,sky_top,sky_horizon,sun_dir,max_dist=180.0,fog_strength=1.0):
    out=np.zeros((height,width,3),np.uint8); depth=np.full((height,width),max_dist,np.float32)
    X,Y,Z=voxels.shape; fx=np.tan(fov*0.5); sky_norm=1.0/max(0.05,np.sin(pitch+fov*0.5)); aspect=width/height
    cy=np.cos(yaw); sy=np.sin(yaw); cp=np.cos(pitch); sp=np.sin(pitch)
    fwd=np.array([sy*cp,sp,cy*cp]); right=np.array([cy,0.0,-sy]); up=np.array([-sy*sp,cp,-cy*sp])
    for j in prange(height):
        ndc_y=(1.0-2.0*(j+0.5)/height)*fx
        for i in range(width):
            ndc_x=(2.0*(i+0.5)/width-1.0)*fx*aspect
            d=fwd+right*ndc_x+up*ndc_y; norm=np.sqrt(d[0]**2+d[1]**2+d[2]**2); dx,dy,dz=d[0]/norm,d[1]/norm,d[2]/norm
            ox,oy,oz=cam_pos[0],cam_pos[1],cam_pos[2]
            ix=int(np.floor(ox)); iy=int(np.floor(oy)); iz=int(np.floor(oz))
            stepx=1 if dx>0 else -1; stepy=1 if dy>0 else -1; stepz=1 if dz>0 else -1
            tdx=abs(1.0/dx) if abs(dx)>1e-8 else 1e12; tdy=abs(1.0/dy) if abs(dy)>1e-8 else 1e12; tdz=abs(1.0/dz) if abs(dz)>1e-8 else 1e12
            if abs(dx)>1e-8: tmx=((ix+1 if stepx>0 else ix)-ox)/dx
            else: tmx=1e12
            if abs(dy)>1e-8: tmy=((iy+1 if stepy>0 else iy)-oy)/dy
            else: tmy=1e12
            if abs(dz)>1e-8: tmz=((iz+1 if stepz>0 else iz)-oz)/dz
            else: tmz=1e12
            t=0.0; hit=0; bid=0; axis=0
            for _ in range(256):
                if tmx<tmy and tmx<tmz: ix+=stepx; t=tmx; tmx+=tdx; axis=0
                elif tmy<tmz: iy+=stepy; t=tmy; tmy+=tdy; axis=1
                else: iz+=stepz; t=tmz; tmz+=tdz; axis=2
                if t>max_dist: break
                if ix<0 or iy<0 or iz<0 or ix>=X or iy>=Y or iz>=Z: continue
                b=voxels[ix,iy,iz]
                if b!=0: hit=1; bid=b; break
            if hit:
                hx=ox+dx*t; hy=oy+dy*t; hz=oz+dz*t
                if axis==0:
                    u=hz-np.floor(hz); v=hy-np.floor(hy)
                    if stepx>0: u=1.0-u
                    shade=0.78
                elif axis==1:
                    u=hx-np.floor(hx); v=hz-np.floor(hz); shade=1.0 if stepy>0 else 0.5
                else:
                    u=hx-np.floor(hx); v=hy-np.floor(hy)
                    if stepz<0: u=1.0-u
                    shade=0.88
                tx=int(u*16)%16; ty=int((1.0-v)*16)%16; col=textures[bid,ty,tx]
                r=col[0]*shade; g=col[1]*shade; b=col[2]*shade
                fog=min(0.85,1.0-np.exp(-t*0.02*fog_strength)); sr,sg,sb=_sky(dx,dy,dz,sky_top,sky_horizon,sun_dir,sky_norm)
                r=r*(1-fog)+sr*fog; g=g*(1-fog)+sg*fog; b=b*(1-fog)+sb*fog
                out[j,i,0]=min(255,max(0,r)); out[j,i,1]=min(255,max(0,g)); out[j,i,2]=min(255,max(0,b)); depth[j,i]=t
            else:
                r,g,b=_sky(dx,dy,dz,sky_top,sky_horizon,sun_dir,sky_norm)
                out[j,i,0]=min(255,max(0,r)); out[j,i,1]=min(255,max(0,g)); out[j,i,2]=min(255,max(0,b))
    return out,depth
