import json, subprocess, sys
import numpy as np, imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
W,H,FPS = 1920,1080,30
SEG = [("art",0.0,12.1),("art",12.1,15.9),("art",15.9,18.77),("art",18.77,20.23),
       ("game",20.23,24.6),("map",24.6,28.57),("game",28.57,33.47),("soft",33.47,37.87),
       ("blur",37.87,42.87),("blur",42.87,48.0),("soft",48.0,51.0),("game",51.0,59.0),
       ("night",59.0,60.3)]
g = {k:np.array(v["gain"],np.float32) for k,v in json.load(open(sys.argv[3])).items()}
src, dst = sys.argv[1], sys.argv[2]
dec = subprocess.Popen([FF,"-v","error","-i",src,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc = subprocess.Popen([FF,"-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
                        "-an","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p",
                        "-movflags","+faststart",dst],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
fsz=W*H*3; i=0
while True:
    b=dec.stdout.read(fsz)
    if len(b)<fsz: break
    t=i/FPS
    k=next((k for k,a,c in SEG if a<=t<c), SEG[-1][0])
    img=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)*g[k]
    enc.stdin.write(np.clip(img,0,255).astype(np.uint8).tobytes()); i+=1
enc.stdin.close(); dec.kill(); enc.wait(); print("frames",i)
