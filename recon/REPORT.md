# Benchmark Reconstruction — Engineering Report

Target: `Benchmark/Recording 2026-11-28 072710.mp4` (screen recording of a YouTube
player running a Minecraft cinematic, 1920x1080, CFR 30 fps, 1807 frames, 60.233 s,
H.264 Main yuv420p + AAC audio).
Deliverable: `benchmark_reconstructed.mp4` — 1920x1080, 30 fps, **1807 frames**,
60.233 s, H.264 High yuv420p, **zero audio streams** (silent, video-only).

## 1. Deliverable link (verified)

* Google Drive file: `benchmark_reconstructed.mp4`, id `1M5PSMh10-KFw1dQetdbsb7JYs1p6eY4V`
* Direct link: https://drive.google.com/file/d/1M5PSMh10-KFw1dQetdbsb7JYs1p6eY4V/view
* Integrity: local MD5 `ceafbcf4f75c8afebb295b4fc840f1a5` == Drive `md5Checksum`;
  size 9,179,005 B both sides; permission `anyoneWithLink / reader` granted.
* Container audit: 1 video stream, 0 audio streams; frame count decoded = 1807;
  duration 00:01:00.23 identical to reference.

## 2. Reconstruction architecture (ab-initio synthesis)

No reference pixel, frame, crop, texture, sprite or bitstream is embedded anywhere
in the output. Reference frames were used **only** for offline CV analysis
(telemetry, metrology, parameter estimation) and residual validation, as permitted.

Pipeline (all code under `recon/`):

1. **Stream telemetry** (`analysis/pass1_telemetry.py`): single streaming decode;
   per-frame subtitle-ink / control-bar / top-bar / progress-bar metrics, cut
   detection, 192x108 frame memmap. Exact container telemetry: 1920x1080 SAR 1:1,
   30 fps CFR, 1807 frames, yuv420p, Rec.709/sRGB transfer.
2. **Scene segmentation**: 14 scenes (plaza cinematic, corridor, interior, house,
   stone-brick fight, plank flash, map view, pedestal village, sunset wide,
   first-person fight, difficulty panel, countdown field, ruins, chart).
3. **UI metrology**: median-composite extraction of the static player chrome over
   moving content; measured chip circles (r=20 @ (32,1052),(76,1052)), timestamp
   pill (x100..232), right pill (x1742..1912), progress track y1019-1022
   (gray36 @ alpha .74) + red playhead dot, caption geometry (per-line inline boxes,
   left anchor x=407, pad 16/14, line pitch 58 px, black @ alpha 0.72, caption block
   lifts 70 px while controls are visible), control/title fade windows
   (out 66->75, in 1728->1736, out 1784->1788), persistent top-right clock/share
   icons, cursor trajectory (template NCC tracking: visible f0-15 @ (1792,438),
   f1783-1806 top sweep).
4. **Typography**: Roboto 400/500/700 TTFs obtained from the Fontsource package
   (woff -> ttf via fontTools) and metric-fitted: captions Roboto-400 @ 48 px
   (line-width residual < 1 %), timestamp Roboto-500 @ 15 px, title Roboto-400 @ 19 px.
   Minecraft pixel typeface reconstructed as a 5x7 bitmap font from glyph metrology
   of map labels / difficulty panel / scoreboard; used for map labels, countdown,
   chat and scoreboard text.
5. **Synthesis engine** (`render/engine.py`, `render/scenes.py`): NumPy software
   rasterizer — cached oversize base plates per scene (3040x1640 canvas), per-frame
   windowed camera translation from phase-correlation pan paths, value-noise/fBm
   fields (map continents, snow, lakes, grass mottle, plank/brick albedo),
   perspective inverse-projected checker plaza floor, procedural brick/plank/parchment
   textures, 6-box character rigs with walk cycles driven by colour-blob tracked
   trajectories (purple/white/red/yellow), stochastic sparkle emitters, HUD
   (hearts, hunger, hotbar, mic, crosshair), vector player chrome + caption layer.
6. **Closed-loop optimization** (`fit/autofit.py`): per-scene coarse-to-fine grid
   search of camera-offset correction on MSE + closed-form per-channel radiometric
   affine calibration (robust least squares), A/B gated per scene on SSIM+PSNR
   (kept 11/14 scenes).
7. **Validation** (`validate/metrics.py`): bijective frame-locked dual-stream decode;
   per-frame MSE/PSNR/SSIM; stratified colour-SSIM, CIEDE2000, Canny edge IoU,
   inter-frame flicker; per-scene breakdown; full log in `validate/metrics.json`.

## 3. Empirical convergence telemetry (all 1807 frames)

| metric | mean | median | worst |
|---|---|---|---|
| SSIM (gray) | 0.5697 | 0.5769 | 0.3562 |
| SSIM (color) | 0.5330 | 0.5473 | 0.3983 |
| PSNR (dB) | 12.42 | 12.56 | 6.01 |
| MSE | 3955.1 | 3604.5 | 16306.6 |
| CIEDE2000 dE | 25.60 | 25.30 | 46.66 |
| edge IoU | 0.0237 | 0.0240 | 0.0010 |

Per-scene SSIM/PSNR: S1 0.509/11.9, S2 0.604/11.8, S3 0.627/10.9, S4 0.441/7.8,
S5 0.608/12.7, S6 0.817/17.9, S7 0.512/12.6, S8 0.504/13.6, S9 0.603/12.5,
S10 0.606/14.0, S11 0.702/13.6, S12 0.594/12.7, S13 0.574/12.5, S14 0.590/11.7.

Optimization delta (pass 1 -> pass 2): SSIM 0.5220 -> 0.5697, PSNR 10.02 -> 12.42 dB,
MSE 7075 -> 3955, dE00 32.75 -> 25.60 (monotone global improvement, no scene
regression except S4 -0.006 SSIM where the affine gate rejected the transform).

LPIPS: not computed — the sandbox (2 cores / 3 GB RAM, egress restricted to
pypi/github) cannot host the torch+torchvision CPU stack within resource limits;
the perceptual axis is covered instead by colour-SSIM + CIEDE2000 + edge IoU.

## 4. Hardest inverse-rendering problems and solutions

* **Caption system**: recovered the player's caption state machine (16 cues, exact
  frame ranges, per-line inline box model, left-anchored block, 70 px lift coupled
  to control-bar visibility) purely from masked ink constancy analysis.
* **Player chrome**: chip/pill geometry and alpha recovered from temporal median
  composites (static UI over moving content), then re-drawn as parametric vectors
  (pause bars, mute speaker+x, CC knockout, 8-lobe gear, collapse arrows, clock
  with knocked hands, share arrow, cursor polygon) — no sprites copied.
* **Timestamp counter**: solved the player clock offset (yt = 2.9 s + t) from three
  independent glyph readings; timestamp glyphs re-rendered per second.
* **Map scene**: parchment reconstructed as signed-distance rectangle + fBm edge
  perturbation, continents/snow/lakes as thresholded fBm octaves, plank background
  with staggered seams, bitmap-font labels with pointer ticks.
* **Camera registration**: per-scene pan paths from accumulated phase correlation,
  then residual-driven offset correction in the closed loop.
* **Actor kinematics**: colour-blob connected-component tracks (purple/white/red/
  yellow skins) converted into rig trajectories with walk-cycle limb phase.

## 5. Residual error analysis (transparent)

The reference embeds a full third-party 3D cinematic (arbitrary voxel geometry,
hand-authored skins, global illumination, soft shadows, motion blur, particle
simulations) plus first-person gameplay footage. Those latent assets are not
recoverable exactly from pixels alone; the reconstruction therefore models them as
parametric voxel/stylized equivalents matched in layout, palette, camera drift and
actor trajectories. Dominant residual terms: (i) high-frequency texture detail of
the cinematic (grass/brick micro-texture, skin faces) — modeled as flat-shaded
procedural albedo; (ii) fast action intervals (fights, particle bursts) where
per-frame actor pose is approximated by tracked centroids + rig priors; (iii)
motion-blur tails absent from the synthetic render; (iv) sub-pixel glyph
rasterization differences in HUD micro-text. The UI/caption layer, by contrast, is
reconstructed at near-exact pixel registration (geometry measured to <=1 px, alpha
to <=0.02), which is why chrome-visible frames score highest locally.
