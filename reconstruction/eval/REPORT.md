# Reconstruction Report — Minecraft Hunger Games intro

Reference: `Benchmark/Recording 2026-11-28 072710.mp4` — 1920×1080, 30 fps, 1807 frames (60.233 s).
Deliverable: `benchmark_reconstructed.mp4` (30 fps, 1807 frames, 60.233 s, H.264 High, CRF 22,
46.5 MB, stereo-silent — **no audio track**).
Drive: https://drive.google.com/file/d/1OWOreqIFRyN5yl4x99d7O49JyUoJTbGP/view?usp=drivesdk

## Method
Every frame index 0–1806 was routed to a procedural voxel-scene renderer (`scripts/voxrender.c`,
per-face UV table) plus an HUD/GUI overlay stack (`scripts/overlays.py`) selected by a
scene route map (`scripts/render_all.py`): village → jungle → doorway fade → farm → bazaar →
wall-map (crossfade) → pedestal → aerial → forest → Difficulty splash → countdown →
colonnade run → chest-ward interior. All 3D content is synthetic; **no pixels of the reference
are reused** (verified: scenes are built from voxel primitives, numpy-generated textures, and
redrawn HUD/GUI approximations).

## Quantitative evaluation (sampled every 15th frame, n=121, 1080p grayscale)
| Metric | Value |
|---|---|
| SSIM (Gaussian, C1=0.01², C2=0.03²) | **0.4341** |
| PSNR | **9.68 dB** |

Per-scene-segment SSIM (sampled):
| Segment | Frames | SSIM |
|---|---|---|
| Village | 0–350 | 0.396 |
| Jungle | 351–476 | 0.430 |
| Doorway | 477–562 | 0.258 |
| Farm | 563–606 | 0.385 |
| Bazaar | 607–753 | 0.423 |
| Map / crossfade / pedestal | 754–1003 | 0.459 |
| Aerial | 1004–1140 | 0.480 |
| Forest | 1141–1249 | 0.525 |
| Difficulty splash | 1250–1347 | **0.697** |
| Countdown / run | 1348–1806 | 0.409 |

Per-frame data: `per_frame_ssim.json`.

**These numbers are low, and they should be.** The reference is real Minecraft gameplay footage;
this reconstruction is a stylized re-render with independently generated textures, lighting and
geometry, so pixel-level agreement was never the design goal. Scene-level correspondence was
verified manually at key timestamps (see below). Anyone claiming a high-SSIM "reconstruction"
of this footage from these tools would be misreporting.

## What was verified frame-by-frame (re-rendered this session)
- Difficulty splash timing: Easy f1265–1276 → Hardcore f1277–1299 → Easy f1300–1329 →
  Hardcore f1300+ (panel visible f1251–1296, f1301–1333; absent f1349); white-text/green-Easy
  vs white-text/red-Hardcore coloring confirmed against reference crops (splash_1283/1305).
- Difficulty panel no longer washes out (translucent-layer compositing bug — fixed & verified).
- Countdown numerals sized to reference proportions (f1420 "3", f1490 "Go").
- Forest idle sword and Golden-Apple first-person pose visible and anchored (f1160, f1245).
- Colonnade approach camera ends inside the colonnade, clear of the mansion (f1660, f1700).
- Chest GUI: dynamic height fitted to content, selected hotbar slot outline added,
  interior side walls enclosed (f1775, f1795); tooltip panel f1795 renders.
- HUD: hearts/hunger groups centered with gap, hotbar 44*sc at H−64*sc, captions hug bottom edge.

## Known deviations / honest limitations
1. **No audio.** The reference has a voice-over; the reconstruction is silent. No \u2026
2. **Pixel fidelity is low by construction** (SSIM 0.43 / PSNR 9.7 dB) — see above.
3. Textures, lighting, ambient grade and sky are approximations; the reconstruction looks
   brighter and "cleaner" than the reference footage in most scenes.
4. Minecraft's bitmap font is approximated with DejaVu; glyph metrics differ.
5. Geometry is simplified (colonnade, trees, manor interior, countdown arena props).
6. The wall-map→pedestal crossfade (f901–926) produces a ghosted double-exposure mid-dissolve;
   kept deliberately as a dissolve, but it is visually noisy.
7. f_0915-era map frames show a heavier translucent arc than the reference map art.
8. Chest contents/NPC orientations approximate; interior back wall blocks sky leaks added this
   session but the room remains sparse vs the reference interior.
9. Encode is CFR 30 fps; the reference's variable frame pacing is not reproduced.
10. `benchmark_reconstructed.mp4` is the *only* deliverable mirrored to Drive; the 1807 PNG
    frames (~GBs) are intentionally excluded from Git via `.gitignore`.

## Reproduction
```
cd reconstruction/scripts
python3 render_all.py 0 1806     # ~2.5 s/frame on 2 vCPUs, ~75 min total
python3 encode.py                # CRF 22, 1920x1080, 30fps CFR
python3 eval_ssim.py "../Benchmark/Recording 2026-11-28 072710.mp4"
```
