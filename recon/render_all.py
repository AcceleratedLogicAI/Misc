"""render_all.py - render every scene fully, then compose+overlay all frames"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline as P

t0 = time.time()
order = ["s01", "s02", "s03", "s04", "s05", "s06", "s07", "s08",
         "s09", "s10", "s11", "s12", "s13", "s14"]
for name in order:
    t1 = time.time()
    rc = P.render_scene(name, workers=2)
    print(f"[{time.time()-t0:6.0f}s] {name} rc={rc} ({time.time()-t1:.0f}s)", flush=True)

print("render done, composing...", flush=True)
P.make_final(range(P.NFRAMES))
print(f"[{time.time()-t0:6.0f}s] ALL DONE", flush=True)
