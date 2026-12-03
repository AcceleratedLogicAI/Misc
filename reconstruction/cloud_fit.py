import numpy as np, cv2, json, os
import fit_scenes as F
from voxelrender import CLOUD
from skimage.metrics import structural_similarity as ssim

def cloud_mask(name,w=160,h=90):
    im=cv2.imread(f'/home/user/Misc/work/shot_targets/{name}_median.png'); im=cv2.cvtColor(im,cv2.COLOR_BGR2RGB); im=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
    hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV); m=((hsv[:,:,2]>.70*255)&(hsv[:,:,1]<.40*255)&(im.min(2)>.60)).astype(np.float32); m[int(h*.58):]=0; m[:3]=0
    return m,im

def project_boxes(p,cfg,cm,cy,cell):
    h,w=cm.shape; fov=p[5]; fx=np.tan(fov*.5); aspect=w/h; yaw,pitch=p[3],p[4]
    cyaw,syaw=np.cos(yaw),np.sin(yaw); cp,sp=np.cos(pitch),np.sin(pitch)
    fwd=np.array([syaw*cp,sp,cyaw*cp]); right=np.array([cyaw,0.,-syaw]); up=np.array([-syaw*sp,cp,-cyaw*sp])
    occ=np.zeros((F.X//cell,F.Z//cell),bool)
    ys,xs=np.where(cm>0)
    for yy,xx in zip(ys,xs):
        ndc_y=(1-2*(yy+.5)/h)*fx; ndc_x=(2*(xx+.5)/w-1)*fx*aspect; d=fwd+right*ndc_x+up*ndc_y; d=d/np.linalg.norm(d)
        if d[1]>=-.01: continue
        t=(cy-p[1])/d[1]
        if t<0 or t>300: continue
        x=p[0]+d[0]*t; z=p[2]+d[2]*t; ix=int(x//cell); iz=int(z//cell)
        if 0<=ix<occ.shape[0] and 0<=iz<occ.shape[1]: occ[ix,iz]=True
    boxes=[]
    for ix in range(occ.shape[0]):
        zs=np.where(occ[ix])[0]
        if not len(zs): continue
        starts=zs[np.r_[True,np.diff(zs)>1]]; ends=zs[np.r_[np.diff(zs)>1,True]]
        for a,b in zip(starts,ends): boxes.append((ix*cell,(ix+1)*cell,cy,cy+1,a*cell,(b+1)*cell))
    return boxes

def render_cloud(p,cfg,boxes,rgb,w=160,h=90):
    old=F.TEXTURES[CLOUD].copy(); F.TEXTURES[CLOUD]=(np.array(rgb)*255).astype(np.uint8)
    im=F.render(p,cfg,w,h,boxes)[0]; F.TEXTURES[CLOUD]=old
    return im

def main():
    report={}
    for name,cfg in F.CFG.items():
        fn=f'fit1/{name}.json'
        if not os.path.exists(fn): continue
        data=json.load(open(fn)); p=np.array(data['x']); target=F.target_for(name,160,90); cm,im=cloud_mask(name); mask=F.mask_for(name,160,90)
        base=F.render(p,cfg,160,90)[0].astype(np.float32)/255
        bm=((base-target)**2*mask[:,:,None]).sum()/(mask.sum()*3)
        best=(bm,None)
        if cm.mean()>.0005:
            rgb=np.median(im[cm>0],axis=0)/255.
            for cy in [20,25,30,35]:
                for cell in [4,8,12]:
                    boxes=project_boxes(p,cfg,cm,cy,cell)
                    if not boxes: continue
                    out=render_cloud(p,cfg,boxes,rgb).astype(np.float32)/255
                    mse=((out-target)**2*mask[:,:,None]).sum()/(mask.sum()*3)
                    if mse<best[0]: best=(mse,dict(cloud_y=int(cy),cell=int(cell),boxes=[list(map(int,b)) for b in boxes],rgb=rgb.tolist()))
        report[name]={'clouds':best[1] is not None,'mse':float(best[0]),'base':float(bm),'best':best[1]}
        print(name,report[name]['clouds'],round(bm,4),'->',round(best[0],4), None if best[1] is None else (best[1]['cloud_y'],best[1]['cell'],len(best[1]['boxes'])),flush=True)
    json.dump(report,open('cloud_report.json','w'),indent=1)
if __name__=='__main__': main()
