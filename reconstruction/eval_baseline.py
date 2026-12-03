import numpy as np, cv2, json, os
import fit_scenes as F
from skimage.metrics import structural_similarity as ssim
W,H=160,90
segs=[('S0_intro',0,1.1),('S1_mesa',1.1,11.7),('S2_green',11.7,15.9),('S3',15.9,17.1),('S4_fast',17.1,18.8),('S5',18.8,20.2),('S6_stone',20.2,26.),('S7_map',26.,33.5),('S8_sky',33.5,38.),('S9_dark',38.,43.),('S10_diff',43.,44.),('S11_lobby',44.,52.),('S12a',52.,54.9),('S12b',54.9,59.),('S13_gui',59.,60.234)]
imgs={}
for n in F.CFG:
 d=json.load(open(f'fit1/{n}.json')); p=np.array(d['x']); imgs[n]=F.render(p,F.CFG[n],W,H)[0]
os.makedirs('baseline',exist_ok=True)
for n,im in imgs.items(): cv2.imwrite(f'baseline/{n}.png',cv2.cvtColor(im,cv2.COLOR_RGB2BGR))
cap=cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
fps=cap.get(cv2.CAP_PROP_FPS); stats={}; allm=[]
for name,t0,t1 in segs:
 vals=[];idx=0
 for f in range(int(t0*fps),min(int(np.ceil(t1*fps)),int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))):
  if idx%3: idx+=1; continue
  idx+=1; cap.set(cv2.CAP_PROP_POS_FRAMES,f); ok,fr=cap.read()
  if not ok: continue
  fr=cv2.cvtColor(fr,cv2.COLOR_BGR2RGB); fr=cv2.resize(fr,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
  im=imgs.get(name,np.zeros_like(fr)).astype(np.float32)/255
  mse=((im-fr)**2).mean(); ps=10*np.log10(1/max(mse,1e-10)); ss=ssim(fr,im,channel_axis=2,data_range=1.)
  vals.append((mse,ps,ss))
 if vals:
  a=np.array(vals); stats[name]={'mse':float(a[:,0].mean()),'psnr':float(a[:,1].mean()),'ssim':float(a[:,2].mean()),'n':len(a)}; allm.append(a)
  print(name,'mse',round(a[:,0].mean(),4),'psnr',round(a[:,1].mean(),2),'ssim',round(a[:,2].mean(),4),'n',len(a),flush=True)
a=np.concatenate(allm); print('ALL mse',a[:,0].mean(),'psnr',a[:,1].mean(),'ssim',a[:,2].mean())
json.dump(stats,open('baseline_stats.json','w'),indent=1)
