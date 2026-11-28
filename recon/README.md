# Minecraft "100 Players" trailer — independent reconstruction

Everything in this folder is generated from scratch: procedural textures, a
custom software rasterizer, box-built geometry, PIL-drawn UI.  No frame of the
reference recording is reused, traced, embedded or re-encoded; the reference is
only read to measure geometry/timing and to score the result.

## Pipeline

```
atlas.py      procedural 1024² RGBA texture atlas (+ 512² island map) -> assets/atlas.{raw,png}
mc.py         scene toolkit: Atlas/Scene, box/quad/billboard, ground, trees,
              plants, clouds, blocky character rig, held items, SCN2 writer
renderer/render.c   software rasterizer (C): z-buffer, perspective-correct
              texturing, alpha test/blend/add, fog, sky gradient, exposure,
              2x/3x supersampling, writes raw RGB24 to stdout
shots.py      shared scene helpers + shot 1 / shot 5 + the SHOTS timeline table
shots_part2.py  shots 2,3,4,6,7,8        shots_part3.py  shots 9-13
hud.py        Minecraft HUD: chat, hearts, hunger, XP, hotbar, crosshair,
              nametag, "Go" splash, tooltip, chest GUI   (PIL)
overlay.py    compositing hook: 3D frame -> HUD -> burned-in caption -> YT chrome
captions.py   caption text/ranges, 48 px Roboto Bold, 178 alpha plate
post.py       bloom, saturation, contrast, vignette
ffmpeg_io.py  libx264 encoder wrapper (crf 17)
pipeline.py   build scene -> rasterize+composite -> encode
tools/preview.py     render a few frames and dump ref/reconstruction pairs + SSIM
tools/calibrate.py   per-shot colour statistics vs the reference
tools/evaluate.py    full-video SSIM/PSNR against the reference
```

## Build

```
python3 atlas.py                                  # procedural atlas
gcc -O2 -o renderer/render renderer/render.c -lm  # rasterizer
python3 pipeline.py build                         # out/scene.bin (~870 MB, 1807 frames)
python3 pipeline.py video                         # -> benchmark_reconstructed.mp4
python3 tools/evaluate.py                         # -> out/metrics.csv / metrics.json
```

Timeline (30 fps, 1807 frames = 60.233 s):

| start | shot | content |
|---|---|---|
| 0 | shot1 | village plaza establishing shot |
| 351 | shot2 | forest path, castle wall, purple knight |
| 477 | shot3 | doorway close-up, clown skin |
| 514 | shot4 | wide timber house + wheat field |
| 563 | shot5 | courtyard, house closer |
| 607 | shot6 | cobble courtyard, armour stand, knight vs enderman |
| 783 | shot7 | framed wall map, warm interior |
| 1004 | shot8 | aerial village with keep |
| 1136 | shot9 | third-person gameplay in forest |
| 1194 | shot10 | gameplay montage (Difficulty: Easy / Hardcore cards) |
| 1534 | shot11 | grass field, "Go", clown + shadow |
| 1558 | shot12 | stone colonnade plaza, "Go" overlay |
| 1770 | shot13 | dark cave, chest GUI |
