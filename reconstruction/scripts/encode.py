import os, subprocess
import imageio_ffmpeg
FRAMES = '/home/user/Misc/reconstruction/output/frames'
OUT = '/home/user/Misc/benchmark_reconstructed.mp4'
files = [f for f in os.listdir(FRAMES) if f.endswith('.png')]
print('frames:', len(files))
ff = imageio_ffmpeg.get_ffmpeg_exe()
cmd = [ff, '-y', '-framerate', '30',
       '-i', os.path.join(FRAMES, 'f_%04d.png'),
       '-vf', 'format=yuv420p',
       '-c:v', 'libx264', '-profile:v', 'high', '-crf', '22', '-preset', 'slow',
       '-fps_mode', 'cfr', OUT]
print(' '.join(cmd))
subprocess.run(cmd, check=True)
print('written', OUT, round(os.path.getsize(OUT)/1e6, 2), 'MB')
