import av, numpy as np, cv2
c=av.open('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
out=[]
for i,f in enumerate(c.decode(video=0)):
    if i>=1330 and (i-1330)%10==0:
        a=f.to_ndarray(format='rgb24')
        t=a[730:960,0:700].copy()
        cv2.putText(t,str(i),(600,20),cv2.FONT_HERSHEY_SIMPLEX,0.7,(255,255,0),2)
        out.append(t)
np.save('chatcrops.npy',np.stack(out))
for b in range(0,len(out),8):
    g=out[b:b+8]
    while len(g)<8: g.append(np.zeros_like(out[0]))
    img=np.vstack([np.hstack(g[k:k+2]) for k in range(0,8,2)])
    cv2.imwrite(f'chat_{b:02d}.png',cv2.cvtColor(img,cv2.COLOR_RGB2BGR))
