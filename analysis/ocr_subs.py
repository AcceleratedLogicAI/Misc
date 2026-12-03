import cv2
from rapidocr_onnxruntime import RapidOCR
engine=RapidOCR()
cap=cv2.VideoCapture("Benchmark/Recording 2026-11-28 072710.mp4")
out=[]
for idx in range(0,1807,10):  # every 10 frames = 0.33s
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ret, fr = cap.read()
    if not ret: break
    # subtitle area: x 380-1550, y 880-1040 approx (bottom center)
    crop=fr[870:1050, 350:1600]
    # upscale 1.5x for OCR
    crop=cv2.resize(crop,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_CUBIC)
    result,_=engine(crop)
    texts=[]
    if result:
        # sort by y then x
        result_sorted=sorted(result, key=lambda r: (r[0][0][1], r[0][0][0]))
        for box, txt, conf in result_sorted:
            if conf>0.5:
                texts.append(txt.strip())
    line=" | ".join(texts)
    out.append((idx, round(idx/30,2), line))
    print(idx, round(idx/30,2), line)
import json
json.dump(out, open("analysis/subs_raw.json","w"), indent=1)
