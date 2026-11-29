import av, numpy as np
c=av.open('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
out=[]
for f in c.decode(video=0):
    a=f.to_ndarray(format='rgb24', width=960, height=540)
    out.append(a[420:536,190:650].copy())
np.save('capcrop.npy',np.stack(out))
