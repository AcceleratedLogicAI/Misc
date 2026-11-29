import av, sys, numpy as np
from PIL import Image
want=sorted(int(x) for x in sys.argv[1:])
c=av.open('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
import os; os.makedirs('full',exist_ok=True)
for i,f in enumerate(c.decode(video=0)):
    if i in want:
        f.to_image().save(f'full/{i:04d}.png')
    if i>=want[-1]: break
