import cv2,json,numpy as np,time
from rapidocr_onnxruntime import RapidOCR
ocr=RapidOCR()
cap=cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4')
res=[];t=0
while t<60.24:
 cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,im=cap.read()
 if not ok: t+=.5; continue
 # crop text-rich regions but run full at reduced width for speed
 small=cv2.resize(im,(1280,720))
 out,el=ocr(small)
 items=[]
 if out:
  for box,text,score in out:
   box=(np.array(box)*1.5).tolist(); items.append({'box':box,'text':text,'score':float(score)})
 res.append({'t':round(t,2),'items':items})
 print(t,' | '.join(x['text'] for x in items),flush=True)
 t+=.5
json.dump(res,open('/home/user/Misc/work/ocr.json','w'),indent=1)
