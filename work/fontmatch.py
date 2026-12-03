import cv2,numpy as np,glob,os
from PIL import Image,ImageDraw,ImageFont
cap=cv2.VideoCapture('/home/user/Misc/Benchmark/Recording 2026-11-28 072710.mp4');cap.set(cv2.CAP_PROP_POS_MSEC,3000);ok,im=cap.read();rgb=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)
text="players. But what would happen if 100 of"; x0,y0,x1,y1=390,935,1320,1005;obs=(rgb[y0:y1,x0:x1].min(2)>200).astype(np.uint8)
fonts=glob.glob('/home/user/Misc/work/fonts/ofl/*/*.ttf')+glob.glob('/usr/share/fonts/truetype/dejavu/*.ttf')
res=[]
for fp in fonts:
 for size in range(40,54):
  try:font=ImageFont.truetype(fp,size)
  except:continue
  for wt in ([300,400,500,700] if 'wght' in fp else [400]):
   if 'wght' in fp:
    try:font.set_variation_by_axes([wt,100])
    except:pass
   length=font.getlength(text);bb=font.getbbox(text)
   if abs(length-867)>20 or abs((bb[3]-bb[1])-46)>5:continue
   best=(0,None)
   for x in range(410,423):
    for y in range(952-bb[1]-2,952-bb[1]+3):
     img=Image.new('L',(x1-x0,y1-y0),0);ImageDraw.Draw(img).text((x-x0,y-y0),text,font=font,fill=255);m=(np.array(img)>128).astype(np.uint8)
     iou=(m&obs).sum()/max(1,(m|obs).sum())
     if iou>best[0]:best=(iou,(x,y,m.sum()))
   res.append((best[0],os.path.basename(fp),size,wt,length,bb,best[1]))
for r in sorted(res,reverse=True)[:25]:print(r)
