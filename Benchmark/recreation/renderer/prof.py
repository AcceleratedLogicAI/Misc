import math, time
import numpy as np
from PIL import Image
import voxelcore as vc
import props

sc = vc.Scene(step=2.5)
props.build_town(sc, (0,0,0))
props.build_character(sc, 'checkers', (2.2, 1.3, 3.5), 0.35, scale=1.6)
sc.build()
W,H=160,90
for i in range(3):
    t0=time.time()
    sc.render((0,3.2,14),(0,2.6,0),W,H)
    print("pass",i,"%.2fs"%(time.time()-t0))
# profile: time _shadow count by hacking a variant? measure shading-only via tiny image
import cProfile, pstats
pr=cProfile.Profile(); pr.enable()
sc.render((0,3.2,14),(0,2.6,0),W,H)
pr.disable()
st=pstats.Stats(pr); st.sort_stats('cumulative'); st.print_stats(8)
