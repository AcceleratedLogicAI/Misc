import numpy as np, importlib.util, faulthandler, sys
faulthandler.enable()
spec=importlib.util.spec_from_file_location("vc","voxelcore.py")
vc=importlib.util.module_from_spec(spec); spec.loader.exec_module(vc)
print("loaded", flush=True)
boxes=np.zeros((1,48)); boxes[0,0:3]=[0,0,0]; boxes[0,3:6]=[1,1,1]; boxes[0,26]=0
head=np.array([0],dtype=np.int64); nxt=np.array([-1],dtype=np.int64); grid=np.array([0],dtype=np.int64)
best=np.zeros(3)
print("calling", flush=True)
try:
    vc._hit_boxes(0.5,0.5,-5, 0,0,1, 0, grid, head, nxt, boxes, best)
    print("ok", best, flush=True)
except Exception as e:
    print("err", e)
