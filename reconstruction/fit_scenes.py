import numpy as np, cv2, json, os, sys, time
from voxelrender import *
from scipy.optimize import differential_evolution
X,Y,Z=192,72,192
CFG={
 'S0_intro':dict(pitch=-0.38,cam=15,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.53,.63,.60),hor=(.80,.82,.84)),
 'S1_mesa':dict(pitch=-0.27,cam=15,base=3,top=RED_SAND,under=RED_TERRACOTTA,bb=STONE,sky=(.33,.69,.77),hor=(.71,.82,.85)),
 'S2_green':dict(pitch=-0.12,cam=15,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.31,.67,.76),hor=(.69,.80,.83)),
 'S3':dict(pitch=-0.15,cam=12,base=3,top=RED_TERRACOTTA,under=DIRT,bb=STONE,sky=(.27,.20,.22),hor=(.47,.56,.80)),
 'S4_fast':dict(pitch=-0.42,cam=15,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.21,.72,.87),hor=(.55,.83,.93)),
 'S5':dict(pitch=-0.15,cam=12,base=3,top=STONE,under=STONE,bb=STONE,sky=(.09,.25,.35),hor=(.35,.40,.40)),
 'S6_stone':dict(pitch=-0.15,cam=12,base=3,top=STONE,under=STONE,bb=STONE,sky=(.19,.20,.21),hor=(.32,.25,.20)),
 'S7_map':dict(pitch=-0.20,cam=15,base=3,top=RED_SAND,under=RED_TERRACOTTA,bb=STONE,sky=(.75,.70,.55),hor=(.85,.80,.65)),
 'S8_sky':dict(pitch=-0.46,cam=15,base=4,top=GRASS,under=DIRT,bb=STONE,sky=(.48,.66,.97),hor=(.675,.796,.988)),
 'S9_dark':dict(pitch=-0.15,cam=12,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.09,.14,.09),hor=(.16,.22,.18)),
 'S10_diff':dict(pitch=-0.22,cam=10,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.424,.561,.851),hor=(.494,.635,.875)),
 'S11_lobby':dict(pitch=-0.20,cam=15,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.475,.631,.973),hor=(.675,.784,.973)),
 'S12a':dict(pitch=-0.15,cam=15,base=3,top=GRASS,under=DIRT,bb=STONE,sky=(.47,.63,.97),hor=(.66,.77,.97)),
 'S12b':dict(pitch=-0.05,cam=8,base=3,top=STONE,under=DIRT,bb=STONE,sky=(.22,.22,.22),hor=(.32,.28,.24)),
}
# Names for which a sky/terrain edge constraint was used previously.
SKY_CONSTRAINT={'S0_intro','S1_mesa','S2_green','S4_fast','S8_sky','S10_diff','S11_lobby','S12_start'}

def make_world(p,top=GRASS,under=DIRT,base_block=STONE):
    base,a1,f1,p1,a2,f2,p2,a3,f3=p[6:15]; xs=np.arange(X); zs=np.arange(Z); xx,zz=np.meshgrid(xs,zs,indexing='ij')
    h=base+a1*np.sin(f1*xx+p1)+a2*np.cos(f2*zz+p2)+a3*np.sin(f3*(xx+zz)); h=np.clip(h,1,Y-12).astype(np.int32)
    vox=np.zeros((X,Y,Z),np.uint8); yy=np.arange(Y)[None,:,None]; hh=h[:,None,:]
    vox=np.where(yy<hh-3,base_block,vox); vox=np.where((yy>=hh-3)&(yy<hh-1),under,vox); vox=np.where(yy==hh-1,top,vox)
    return vox

def terrain_h(p,x,z):
    base,a1,f1,p1,a2,f2,p2,a3,f3=p[6:15]
    return min(Y-12,max(1,base+a1*np.sin(f1*x+p1)+a2*np.cos(f2*z+p2)+a3*np.sin(f3*(x+z))))
def tint_textures(gt,ut,bt):
    tex=TEXTURES.astype(np.float32).copy(); tex[GRASS]*=gt; tex[LEAVES]*=gt
    tex[DIRT]*=ut; tex[SAND]*=ut; tex[RED_SAND]*=ut; tex[TERRACOTTA]*=ut; tex[RED_TERRACOTTA]*=ut; tex[ORANGE_TERRACOTTA]*=ut
    tex[STONE]*=bt; tex[COBBLESTONE]*=bt; tex[STONE_BRICKS]*=bt
    return np.clip(tex,0,255).astype(np.uint8)
def render(p,cfg,w=80,h=45,clouds=None):
    vox=make_world(p,cfg['top'],cfg['under'],cfg['bb'])
    if clouds:
        for x0,x1,y0,y1,z0,z1 in clouds: vox[x0:x1,y0:y1,z0:z1]=CLOUD
    gt=p[15:18]; ut=gt*np.array([134/94,96/140,67/54]); bt=gt*np.array([128/94,128/140,128/54]); tex=tint_textures(gt,ut,bt)
    cam=np.array([p[0],p[1],p[2]])
    return render_world(vox,tex,cam,p[3],p[4],p[5],w,h,np.clip(p[18:21],0,1),np.clip(p[22:25],0,1),np.array([.4,.8,.3]),max_dist=250.,fog_strength=p[21])
def target_for(name,w=80,h=45):
    im=cv2.imread(f'/home/user/Misc/work/shot_targets/{name}_median.png'); im=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    return im.astype(np.float32)/255.
def cloudlike_mask(name,w=80,h=45):
    im=cv2.imread(f'/home/user/Misc/work/shot_targets/{name}_median.png'); im=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA); hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV)
    m=((hsv[:,:,2]>.68*255)&(hsv[:,:,1]<.40*255)&(im.min(2)>.58)).astype(np.float32); m[int(h*.58):]=0; m[:3]=0
    return m
def mask_for(name,w=80,h=45):
    m=np.ones((h,w),np.float32); m[:3]=0; m[int(h*.80):]=0
    if 'lobby' in name or 'start' in name: m[int(h*.60):int(h*.85),:int(w*.28)]=0
    return m
def sky_target_mask(name,cfg,w,h):
    if name not in SKY_CONSTRAINT: return None
    im=cv2.imread(f'/home/user/Misc/work/shot_targets/{name}_median.png'); im=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255.
    a=np.array(cfg['sky']); b=np.array(cfg['hor']); d=b-a; t=np.clip(((im-a)*d).sum(2)/(d*d).sum(),0,1); dist=np.sqrt(((im-(a+t[:,:,None]*d))**2).sum(2))
    m=(dist<.055).astype(np.float32); m[int(h*.68):]=0; m[:3]=0; return m
SKY_MASK=[None]
def objective(p,target,mask,cfg):
    try: img,depth=render(p,cfg,target.shape[1],target.shape[0]); img=img.astype(np.float32)/255.
    except Exception: return 10.
    d=(img-target)**2; w=mask[:,:,None]; mse=(d*w).sum()/(w.sum()*3)
    gx=np.abs(np.diff(img,axis=1)-np.diff(target,axis=1)).mean(2); gy=np.abs(np.diff(img,axis=0)-np.diff(target,axis=0)).mean(2)
    gm=(gx*mask[:,:-1]).sum()/mask[:,:-1].sum()*.5+(gy*mask[:-1]).sum()/mask[:-1].sum()*.5
    val=mse+.35*gm
    if SKY_MASK[0] is not None:
        sm=(depth>=249.9).astype(np.float32); val+=3.*np.abs(sm-SKY_MASK[0]).mean()
    return val
BOUNDS=[(0,192),(1,35),(0,192),(0,6.283),(-.55,.75),(.75,1.35),(2,24),(0,9),(.015,.12),(0,6.283),(0,7),(.015,.12),(0,6.283),(0,5),(.02,.2),(.55,1.5),(.55,1.5),(.55,1.5),(.15,1.),(.15,1.),(.2,1.),(0.,.08),(.15,1.),(.15,1.),(.2,1.)]
def fit(name,maxiter=35,popsize=6):
    cfg=CFG[name]; target=target_for(name); cm=cloudlike_mask(name); mask=mask_for(name)*(1-cm); SKY_MASK[0]=sky_target_mask(name,cfg,target.shape[1],target.shape[0])
    bounds=[list(b) for b in BOUNDS]; bounds[0]=(24,168); bounds[2]=(24,168); bounds[1]=(cfg['cam']-.01,cfg['cam']+.01); bounds[4]=(cfg['pitch']-.005,cfg['pitch']+.005); bounds[5]=(.995,1.005); bounds[6]=(cfg['base']-.01,cfg['base']+.01); bounds[7]=(1.49,1.51); bounds[10]=(1.49,1.51); bounds[13]=(.49,.51)
    for j in range(3): bounds[18+j]=(cfg['sky'][j]-.004,cfg['sky'][j]+.004); bounds[22+j]=(cfg['hor'][j]-.004,cfg['hor'][j]+.004)
    x0=np.zeros(25); x0[0]=96; x0[1]=cfg['cam']; x0[2]=96; x0[3]=.5; x0[4]=cfg['pitch']; x0[5]=1.; x0[6]=cfg['base']; x0[7]=1.5; x0[8]=.06; x0[9]=1.5; x0[10]=1.5; x0[11]=.05; x0[12]=.5; x0[13]=.5; x0[14]=.1; x0[15:18]=1.; x0[18:21]=cfg['sky']; x0[21]=.03; x0[22:25]=cfg['hor']
    old=f'fit1/{name}.json'
    if os.path.exists(old):
        q=np.array(json.load(open(old))['x'])
        for i in [0,2,3,8,9,11,12,14,15,16,17,21]: x0[i]=q[i]
    x0=np.array([np.clip(v,b[0]+1e-6,b[1]-1e-6) for v,b in zip(x0,bounds)])
    t=time.time(); res=differential_evolution(objective,bounds,args=(target,mask,cfg),popsize=popsize,maxiter=maxiter,seed=5,tol=.0015,polish=False,workers=1,updating='immediate',x0=x0)
    # color refinement using terrain pixels at higher resolution
    p=res.x.copy(); target2=target_for(name,160,90); cm2=cloudlike_mask(name,160,90); sky2=sky_target_mask(name,cfg,160,90)
    for _ in range(5):
        im,dep=render(p,cfg,160,90); m=mask_for(name,160,90)*(1-cm2)
        if sky2 is not None: m=m*(1-sky2)
        m=m*(dep<249).astype(np.float32)
        if m.sum()<100: break
        mt=(target2*m[:,:,None]).sum((0,1))/m.sum(); mr=(im.astype(np.float32)/255*m[:,:,None]).sum((0,1))/m.sum(); ratio=np.clip(mt/np.maximum(mr,1e-3),.85,1.18); p[15:18]=np.clip(p[15:18]*ratio,.35,1.8)
    im=render(p,cfg,160,90)[0]; os.makedirs('fit1',exist_ok=True); cv2.imwrite(f'fit1/{name}.png',cv2.cvtColor(im,cv2.COLOR_RGB2BGR))
    json.dump({'x':p.tolist(),'fun':float(res.fun),'top':int(cfg['top']),'under':int(cfg['under']),'base':int(cfg['bb'])},open(f'fit1/{name}.json','w'),indent=1)
    print(name,'fun',round(res.fun,5),'time',round(time.time()-t,1),flush=True)
if __name__=='__main__':
    names=sys.argv[1:] or list(CFG)
    for n in names:
        if os.path.exists(f'fit1/{n}.json'): continue
        fit(n)
