import cv2, numpy as np, sys
times = [float(x) for x in sys.argv[1:]] or [0, 3, 8, 13.5, 16.5, 17.8, 19.5, 21.5, 25, 27.5, 29.5, 31.5, 34.5, 37, 39.5, 42.2, 43.8, 45, 47, 50.8, 52.2, 54.5, 57, 59.3, 60.1]
R = cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
C = cv2.VideoCapture('/home/user/Misc/reconstruction2/out/benchmark_reconstructed.mp4')
tw = 640; th = tw*1080//1920
sheet = np.full((len(times)*th, 2*tw+8, 3), 30, np.uint8)
for i, t in enumerate(times):
    f = int(t*30)
    R.set(cv2.CAP_PROP_POS_FRAMES, f); ok, r = R.read()
    C.set(cv2.CAP_PROP_POS_FRAMES, f); ok2, c = C.read()
    r = cv2.resize(r, (tw, th), interpolation=cv2.INTER_AREA)
    c = cv2.resize(c, (tw, th), interpolation=cv2.INTER_AREA)
    y = i*th
    sheet[y:y+th, 0:tw] = r
    sheet[y:y+th, tw+8:2*tw+8] = c
    cv2.putText(sheet, f'{t:.1f}s', (8, y+24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
sheet = cv2.cvtColor(sheet, cv2.COLOR_BGR2RGB)
from PIL import Image
Image.fromarray(sheet).save('/home/user/Misc/reconstruction2/out/contact_sheet.png')
print('sheet saved', sheet.shape)
