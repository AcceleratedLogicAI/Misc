import numpy as np,cv2,json,os
import fit_scenes as F
from skimage.metrics import structural_similarity as ssim
from eval_baseline import segs,W,H
cap=cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4');fps=cap.get(cv2.CAP_PROP_FPS)
stats={};alla=[];alls=[]
for name,t0,t1 in segs:
 if name=='S13_gui':continue
 tr=json.load(open(f'tracks/{name}.json'))['frames'];ts=np.array([q['t'] for q in tr]);xs=np.array([q['x'] for q in tr]);base=np.array(json.load(open(f'fit1/{name}.json'))['x']);vals=[];sv=[]
 for f in range(int(t0*fps),min(int(np.ceil(t1*fps)),1807),3):
  t=f/fps;cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,fr=cap.read()
  if not ok:continue
  fr=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB);fr=cv2.resize(fr,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
  p=np.array([np.interp(t,ts,xs[:,j]) for j in range(25)])
  im=F.render(p,F.CFG[name],W,H)[0].astype(np.float32)/255
  st=F.render(base,F.CFG[name],W,H)[0].astype(np.float32)/255
  for arr,store in [(im,vals),(st,sv)]:
   mse=((arr-fr)**2).mean();ps=10*np.log10(1/max(mse,1e-10));ss=ssim(fr,arr,channel_axis=2,data_range=1.);store.append((mse,ps,ss))
 a=np.array(vals);b=np.array(sv);stats[name]={'mse':float(a[:,0].mean()),'psnr':float(a[:,1].mean()),'ssim':float(a[:,2].mean()),'static_mse':float(b[:,0].mean()),'static_ssim':float(b[:,2].mean())};alla.append(a);alls.append(b)
 print(name,'mse',round(a[:,0].mean(),4),'ssim',round(a[:,2].mean(),4),'static',round(b[:,0].mean(),4),round(b[:,2].mean(),4),flush=True)
a=np.concatenate(alla);b=np.concatenate(alls);print('ALL tracked',a[:,0].mean(),a[:,1].mean(),a[:,2].mean(),'static',b[:,0].mean(),b[:,1].mean(),b[:,2].mean())
json.dump(stats,open('track_stats.json','w'),indent=1)
