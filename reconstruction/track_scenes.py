import numpy as np, cv2, json, os, sys, time
import fit_scenes as F
from scipy.optimize import minimize, differential_evolution
W,H=80,45
SEGS={'S0_intro':(0,1.1),'S1_mesa':(1.1,11.7),'S2_green':(11.7,15.9),'S3':(15.9,17.1),'S4_fast':(17.1,18.8),'S5':(18.8,20.2),'S6_stone':(20.2,26.),'S7_map':(26.,33.5),'S8_sky':(33.5,38.),'S9_dark':(38.,43.),'S10_diff':(43.,44.),'S11_lobby':(44.,52.),'S12a':(52.,54.9),'S12b':(54.9,59.)}
BOUNDS=np.array([(0,192),(3,40),(0,192),(0,6.283),(-.8,.55)])
def frame_at(cap,t):
 cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,im=cap.read()
 if not ok:return None
 im=cv2.cvtColor(im,cv2.COLOR_BGR2RGB);im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA);return im.astype(np.float32)/255
def obj5(q,base,cfg,target,mask):
 p=base.copy();p[:5]=q;p[5]=1.0
 try:im=F.render(p,cfg,W,H)[0].astype(np.float32)/255
 except Exception:return 5.
 d=(im-target)**2; mse=(d*mask[:,:,None]).sum()/(mask.sum()*3)
 gx=np.abs(np.diff(im,axis=1)-np.diff(target,axis=1)).mean(2);gy=np.abs(np.diff(im,axis=0)-np.diff(target,axis=0)).mean(2)
 gm=(gx*mask[:,:-1]).sum()/mask[:,:-1].sum()*.5+(gy*mask[:-1]).sum()/mask[:-1].sum()*.5
 return mse+.25*gm
def track(name,step=.5):
 cfg=F.CFG[name]; d=json.load(open(f'fit1/{name}.json')); base=np.array(d['x']);base[5]=1.
 cap=cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4');t0,t1=SEGS[name]
 ts=np.arange(t0,t1-1e-3,step); out=[]; prev=base[:5].copy()
 for k,t in enumerate(ts):
  target=frame_at(cap,float(t))
  if target is None:continue
  hsv=cv2.cvtColor((target*255).astype(np.uint8),cv2.COLOR_RGB2HSV); cm=((hsv[:,:,2]>.68*255)&(hsv[:,:,1]<.40*255)&(target.min(2)>.58)).astype(np.float32);cm[int(H*.58):]=0;cm[:3]=0
  mask=F.mask_for(name,W,H)*(1-cm)
  if k==0:
   res=differential_evolution(obj5,BOUNDS,args=(base,cfg,target,mask),popsize=5,maxiter=20,seed=2,polish=False,tol=.003,workers=1,x0=prev)
   q=res.x
  else:
   res=minimize(obj5,prev,args=(base,cfg,target,mask),method='Powell',bounds=BOUNDS,options={'maxiter':8,'xtol':.02,'ftol':.002})
   q=res.x
  prev=q.copy(); p=base.copy();p[:5]=q
  out.append({'t':float(t),'x':p.tolist(),'fun':float(res.fun)})
  print(name,round(float(t),2),round(float(res.fun),4),np.round(q,2),flush=True)
 os.makedirs('tracks',exist_ok=True);json.dump({'name':name,'step':step,'frames':out},open(f'tracks/{name}.json','w'),indent=1)
if __name__=='__main__':
 names=sys.argv[1:] or list(SEGS)
 for n in names:
  if os.path.exists(f'tracks/{n}.json'):continue
  track(n)
