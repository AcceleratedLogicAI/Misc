# Independent reconstruction — `benchmark_reconstructed.mp4`

This directory contains everything needed to reproduce the reconstructed video.

## Deliverable
`benchmark_reconstructed.mp4` — 1920x1080, 30 fps, 60.23 s, H.264 (yuv420p), **no audio track**.
Generated entirely from code in this folder; no frame, pixel, texture or audio of the
reference video is reused. The reference (`../Benchmark/Recording 2026-11-28 072710.mp4`)
was only read for analysis and validation and was never modified.

## Files
| file | purpose |
|---|---|
| `engine2.py` | Procedural voxel renderer: 16x16 block textures generated from value noise, numba DDA ray-caster with per-face UV texturing, ambient occlusion, procedural sky/clouds, fog, cuboid character renderer with procedurally generated player skins, depth-of-field / bloom / colour post-processing. |
| `recon2.py` | Shot list, scene builders (`build_plaza`, `build_forest`, `build_house`, `build_room`, `build_castle_map`, `build_map_image`), camera paths, captions, YouTube chrome, Minecraft HUD (hotbar, hearts, hunger, XP, chat, boss bar, countdown), chest GUI, ffmpeg encoding. |
| `evaluate.py` | Whole-video metrics against the reference: SSIM, PSNR, MSE, colour-histogram correlation per frame, per-shot summaries, difference heat-map sheet. |
| `engine.py`, `recon.py` | Earlier prototype renderer (kept for provenance). |
| `refhd/`, `all/`, `out2/` | Reference frames (analysis only) and rendered check frames. |

## Reproduce
```bash
python3 recon2.py --frames 0,600,1300          # render individual check frames
python3 recon2.py --out benchmark_reconstructed.mp4   # full video (1807 frames)
python3 evaluate.py benchmark_reconstructed.mp4       # metrics -> eval/metrics.json
```

## Method summary
1. **Analysis** — shot-cut detection on frame differences (cuts at frames 351, 477, 563,
   607, 1004, 1141, 1770), OCR of captions / HUD text, measurement of caption boxes,
   YouTube chrome and title-bar geometry, per-pixel colour statistics per frame.
2. **Geometry** — every block, tree, building, character and item is authored in code as
   voxel data (16x16 procedural textures) and rendered with a custom ray-caster at
   1280x720 internally, upsampled to 1080p.
3. **Characters** — a 6-cuboid player model with per-part procedural skins (face, eyes,
   shirt trim, trousers, hair colours), perspective-correct texture warping and
   depth-tested compositing.
4. **Post** — depth-based bokeh (matching the reference's strong depth of field), bloom on
   bright emissive blocks, global colour matching to the reference's per-frame mean/std,
   Lanczos upscale.
5. **UI layer** — captions with measured line boxes, YouTube title/time/CC/progress chrome
   with the same fade timings, Minecraft HUD, chest GUI.

## Known limitations
The reference is a screen recording of a hand-built Minecraft world with custom player
skins, shader lighting and thousands of individually placed blocks. This reconstruction is
an independent procedural re-creation: it matches the shot structure, camera motion,
timing, overlay layout and colour statistics, but individual blocks, skins, foliage and
architectural details are newly generated and therefore do not correspond one-to-one.
