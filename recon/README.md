# Procedural Reconstruction of `Benchmark/Recording 2026-11-28 072710.mp4`

Everything in this directory is an **independent reconstruction**. No frame of the
reference video is copied, re-encoded, traced, or used as a texture, background or
overlay. Reference frames were decoded only to *measure* the target (shot boundaries,
caption text and layout, HUD geometry, colour statistics, audio loudness) and to
*score* the result.

## Pipeline

| stage | file | what it does |
|---|---|---|
| texture synthesis | `blocks.py` | Procedural 16×16 block textures (grass, stone, cobble, oak planks, dark oak, wool, glass, water, leaves, sandstone, brick, netherrack, ...), mip chain, tile atlas. All pixels are generated from noise/patterns in code. |
| skins | `skins.py` | Six 64×64 skin sheets generated procedurally (head/body/arms/legs palettes), rendered as painterly "AI-video" style faces. |
| world building | `world.py` | Voxel `World` (200×200 footprint): terrain with fBm noise, plaza + street, stepped-gable timber houses, castle towers/curtain wall, gothic hall interior with torches and banners, forest, cave. Also `make_character()` (6-box rig with per-box face UVs). |
| renderer | `render.py` | Numba-JIT ray-marching voxel renderer: per-column DDA into a height-marched block grid, trilinear-mip texture sampling, per-vertex AO-ish shading, sky light + block light, sun shadow map, exponential fog, water, particles, entity boxes, bloom-ish postprocess. |
| shot director | `shots.py` | 13 shots that map 1:1 onto the reference's cut timeline (`SHOTS`, 1807 frames @30 fps = 60.23 s), camera moves, particles, map-screen, captions, chat lines. |
| overlay | `overlay.py` | YouTube player chrome, title, progress bar, caption box (same bbox/typography as reference), HUD (hotbar, hearts, hunger, xp, crosshair, held item banner), chat, toasts, countdown, crafting screen. Drawn with Pillow from code. |
| audio | `audio.py` | Procedural score: pad chords, plucked arpeggio, sub bass, shimmer, convolution reverb, loudness matched to the reference. |
| driver | `render_all.py` | `--preview f1,f2,...` renders stills, `--video out.mp4` streams frames into ffmpeg with the audio track. |
| evaluation | `evaluate.py` | Streams both videos, computes MSE / PSNR / SSIM / gradient-similarity per frame and per shot → `output/metrics.json`. |

## Reproduce

```bash
python -m venv .venv && .venv/bin/pip install numpy numba imageio imageio-ffmpeg pillow scipy
.venv/bin/python recon/audio.py                       # -> recon/analysis/audio/music.wav
RECON_SCALE=0.75 .venv/bin/python recon/render_all.py --video recon/output/benchmark_reconstructed.mp4
.venv/bin/python recon/evaluate.py                     # -> recon/output/metrics.json
```

`RECON_SCALE` sets the internal resolution (1.0 = native 1920×1080; 0.75 renders at
1440×810 and upscales with Lanczos at composite time).
