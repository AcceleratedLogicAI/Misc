"""Estimate global camera motion of a shot vs reference frame via ECC affine."""
import numpy as np, cv2, os, sys, json
REF = ".cache/benchmark/frames"

def load(i, gray=True):
    im = cv2.imread(os.path.join(REF, f"f{i+1:05d}.jpg"), cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
    return im

def estimate(ref_idx, idxs, motion=cv2.MOTION_AFFINE, crit=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT, 200, 1e-6)):
    ref = load(ref_idx).astype(np.float32)
    ref = cv2.resize(ref, (480, 270)).astype(np.float32)
    out = []
    for i in idxs:
        img = load(i).astype(np.float32)
        img = cv2.resize(img, (480, 270)).astype(np.float32)
        warp = np.eye(2, 3, dtype=np.float32)
        try:
            cc, warp = cv2.findTransformECC(ref, img, warp, motion, crit, None, 5)
        except cv2.error:
            out.append((i, None)); continue
        out.append((i, warp.tolist(), float(cc)))
    return out

if __name__ == "__main__":
    ref_idx = int(sys.argv[1]); a = int(sys.argv[2]); b = int(sys.argv[3]); step = int(sys.argv[4])
    res = estimate(ref_idx, list(range(a, b+1, step)))
    for r in res:
        if len(r) == 2:
            print(r[0], "FAIL"); continue
        i, w, cc = r
        # translation in full-res px (x*4, y*4), rotation from matrix
        tx, ty = w[0][2]*4, w[1][2]*4
        rot = np.degrees(np.arctan2(w[1][0], w[0][0]))
        sx = np.hypot(w[0][0], w[1][0]); sy = np.hypot(w[0][1], w[1][1])
        print(f"f{i:5d} t={i/30:6.2f}s  tx={tx:8.1f} ty={ty:8.1f} rot={rot:6.2f}deg sx={sx:.3f} sy={sy:.3f} cc={cc:.3f}")
