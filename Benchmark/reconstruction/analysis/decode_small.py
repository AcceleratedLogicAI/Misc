import av, numpy as np
c=av.open('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
fr=[]
for f in c.decode(video=0):
    a=f.to_ndarray(format='rgb24', width=192, height=108)
    fr.append(a)
fr=np.stack(fr); print(fr.shape)
np.save('/home/user/Misc/.cache/small.npy',fr)
