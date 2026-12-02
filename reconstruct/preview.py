import sys, numpy as np
from PIL import Image
import overlay as ov, build

ov.load_fonts(); build.init_skins()
segs = build.build_segments()
times = [float(x) for x in sys.argv[1:]]
cache = {}
for t in times:
    f = int(round(t*30))
    seg = build.seg_at(segs, t)
    key = id(seg)
    if key not in cache:
        cache[key] = seg["scene"]()
    sc = cache[key]
    img = build.render_frame(sc, seg["cam"](f, seg["t0"]*30, seg["t1"]*30), seg, t, f)
    Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save(f"out/prev_{t:05.2f}.png")
    print('ok', t)
