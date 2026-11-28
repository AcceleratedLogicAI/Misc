"""Minimal ffmpeg encode helper (pipes raw RGB frames)."""
import subprocess
import imageio_ffmpeg


class Encoder:
    def __init__(self, path, w, h, fps=30, crf=17, preset='medium'):
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        self.p = subprocess.Popen([
            exe, '-y', '-hide_banner', '-loglevel', 'error',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(fps),
            '-i', '-',
            '-an',
            '-c:v', 'libx264', '-preset', preset, '-crf', str(crf),
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
            path], stdin=subprocess.PIPE)

    def write(self, img):
        self.p.stdin.write(img.astype('uint8').tobytes())

    def close(self):
        self.p.stdin.close()
        self.p.wait()
