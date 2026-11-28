# Reconstruction report — `benchmark_reconstructed.mp4`

**Deliverable:** `recon/benchmark_reconstructed.mp4` — 1920×1080, 16:9, 30 fps,
60.233 s (1807 frames), H.264 (crf 17), **no audio track** (as requested).
87,423,609 bytes, md5 `fdee525d7436080927802c1de08c71d0`.

Reference: `Benchmark/Recording 2026-11-28 072710.mp4` (1920×1080, 30 fps,
60.233 s, with AAC audio) — read-only; never modified.

## Method

Nothing from the reference is reused. Every pixel is generated:

1. **Procedural texture atlas** (`atlas.py`) — a 1024×1024 RGBA atlas of
   Minecraft-style blocks (planks, logs, leaves, stone, stone bricks, cobble,
   terracotta, clay brick, quartz, glass, windows, sand, gravel, water, ores,
   chests, crops) painted from noise + palette rules, plus a 512×512 island map
   used on the wall-map shot, and 12 procedural player skins (knight, purple
   king, clown, demon, enderman, trader, cyan, shadow …).
2. **Software rasterizer** (`renderer/render.c`, 321 lines of C) — reads a binary
   scene (SCN2) and writes raw RGB24. Z-buffer, perspective-correct texturing
   with mip-less bilinear sampling, alpha test / alpha blend / additive passes
   (leaves, water, glass, beacon beam, clouds), distance fog, sky gradient,
   per-vertex diffuse shading, exposure, and 2× supersampling (3840×2160 →
   1920×1080 box downsample).
3. **Scene construction** (`mc.py`, `shots*.py`) — ~1800 lines that build 13 sets
   out of boxes/quads: village plaza with terracotta brick pavement, timber
   houses, castle towers, hedgerows, spruce/broadleaf forests, wheat field,
   cobble courtyard, framed wall map, aerial village with keep and spires, a
   stone colonnade plaza, and a cave with a chest GUI. Characters are a 6-part
   blocky rig (head/torso/arms/legs) with walk/arm-swing poses and held items.
   Static geometry is built once per shot and cached (`Scene.freeze`), animated
   parts (characters, clouds, camera) are re-emitted per frame.
4. **HUD & UI** (`hud.py`, `overlay.py`, `captions.py`) — all drawn with PIL:
   chat block (9 fixed lines, `[Broadcast]` highlights), hearts, hunger, XP bar,
   9-slot hotbar with selection frame, crosshair, nametag, green "Go" splash,
   item tooltip, chest GUI (3×9 + 3×9 + hotbar), mic badge, burned-in captions
   (Roboto Bold 48 px, 178-alpha plate), and the YouTube chrome (title,
   scrubber with red playhead, timecode pill) that appears only at the very
   start and the very end.
5. **Post & encode** (`post.py`, `pipeline.py`, `ffmpeg_io.py`) — bloom,
   saturation 1.05, contrast, vignette; encoded with libx264 crf 17 via the
   bundled ffmpeg.

## Quantitative similarity (measured, not estimated)

| metric | value |
|---|---|
| SSIM, all 1807 frames @ 480×270 (8×8 window) | **0.186** mean / 0.165 median |
| SSIM, 61 frames sampled @ full 1920×1080 (16×16 window) | **0.247** mean / 0.210 median |
| PSNR, all frames @ 480×270 | **10.40 dB** |
| PSNR, full-res sample | **10.10 dB** |
| full-res SSIM range | 0.159 – 0.458 |

Per-shot SSIM (480×270):

| frames | shot | SSIM |
|---|---|---|
| 0–351 | village plaza | 0.124 |
| 351–477 | forest path / castle wall | 0.123 |
| 477–514 | doorway close-up | 0.173 |
| 514–563 | timber house, wheat | 0.156 |
| 563–607 | courtyard | 0.206 |
| 607–783 | archway, knight vs enderman | 0.261 |
| 783–1004 | wall map interior | 0.213 |
| 1004–1136 | aerial village | 0.314 |
| 1136–1194 | forest gameplay | 0.183 |
| 1194–1534 | gameplay montage | 0.171 |
| 1534–1558 | grass field, "Go" | 0.276 |
| 1558–1770 | stone colonnade | 0.141 |
| 1770–1807 | cave + chest GUI | 0.404 |

Reproduce with `python3 tools/evaluate.py` and `python3 tools/evaluate_hires.py`
(raw per-frame numbers in `out/metrics.csv`, `out/metrics.json`,
`out/metrics_hires.json`).

## Hardest elements

* **Terrain-scale variety.** The reference is real Minecraft terrain with
  heightfields, custom trees and a hand-built village; my sets are literal box
  assemblies on a flat plane, so ground silhouettes and roof lines rarely
  coincide.
* **Character animation.** The reference is actual gameplay footage (running,
  mining, fighting, third-person camera); my rigs only approximate poses with
  per-frame sine offsets, so limbs, held items and shadows differ.
* **Aerial shot (1004–1136).** Fitting a whole village with keep, spires and 40+
  conifers into one frustum while keeping the reference's framing was the single
  most expensive camera solve; it is also the best-scoring wide shot (0.31).
* **Wall map.** The reference map is a rendered Minecraft world map (island,
  rivers, snow, labels "Cornucopia / Castle / Tower / Home"); mine is a
  procedural island with matching palette and label boxes, but its coastlines
  cannot match.
* **Fonts/UI.** Roboto is the correct family for captions; the in-game text uses
  a Minecraft-style TTF, but glyph metrics differ slightly from the game's
  bitmap font, so chat lines end a few pixels off.

## Known discrepancies

1. Shot 1 (0–11.7 s) — plaza layout, character placement and sky/leaf colours
   differ; horizon sits lower than the reference.
2. Shot 12 (colonnade) — columns are lighter and the archway geometry is
   simplified; the reference has a busier background.
3. Wall-map shot — camera is closer than the reference, so the map fills the
   frame instead of sitting in a wall with visible planks around it.
4. Hotbar item icons are omitted (the icon atlas hook is stubbed), so slots are
   empty apart from the selection frame.
5. Overall tone is brighter and more saturated than the reference; a per-shot
   colour-match was calibrated (`tools/calibrate.py`, `out/grade.json`) but
   measured slightly *worse* on SSIM, so it is disabled by default
   (`GRADE_DAMP=0`).
