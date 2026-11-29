# Reconstruction report: `benchmark_reconstructed.mp4`

**Google Drive (direct link):** https://drive.google.com/file/d/1MwNuKcgiuDKlTlsSIRnZAd-LLxlbTQ6y/view?usp=drivesdk

**Upload check:** I read the file back with the Drive API. Name `benchmark_reconstructed.mp4`,
`video/mp4`, 91,397,357 bytes. The MD5 is `ea709b3ad69213e125ace64db18df225`, the same as the local
render. The earlier iteration‑1 upload was moved to the Drive trash.

## Output specification

| | Reference | Reconstruction |
|---|---|---|
| Resolution | 1920x1080 | 1920x1080 |
| Frame rate | 30 fps | 30 fps |
| Frames / duration | 1807 / 60.23 s | 1807 / 60.23 s |
| Video codec | H.264 | H.264 (libx264, CRF 17, yuv420p) |
| Audio | AAC | **none** (as you asked) |

The reference file was never modified. None of its pixels were copied, re‑encoded, traced, or used as
textures or backgrounds. I used it only to measure timings, positions, colours, caption text and
camera framing, and to score the result.

## Technologies

- **Python 3 + Numba.** A custom CPU voxel ray tracer (`engine/raytracer.py`). It supports textured
  blocks, cross‑plant sprites, slabs, oriented‑box entities (posable Minecraft‑style players with
  procedural skins and swords), sun shadows, AO, fog, sky gradient and a blocky cloud layer. It
  renders at 960x540 and is upscaled to 1080p. There was no GPU or OpenGL in the sandbox.
- **NumPy / OpenCV.** Post effects: depth‑of‑field, bloom, grading, tonemap, vignette, motion blur for
  the whip pan, lightning flash. Also the 2D segments: the plank‑wall wipe, the perspective‑warped
  procedural parchment map, and the Difficulty button.
- **Pillow + Roboto (Apache‑2.0).** YouTube player chrome: roll‑up captions, title, control bar,
  progress dot, icons, cursor, exit button.
- **Monocraft glyph data (OFL).** A proportional Minecraft bitmap font for the HUD, chat, titles,
  name tags, the chest GUI and the button text.
- **ffmpeg (imageio‑ffmpeg) and PyAV.** Encoding and decoding.
- **Evaluation.** `eval/evaluate.py` scores all 1807 frames for MSE, PSNR, SSIM, colour‑histogram
  correlation and mean luma difference.

## Pipeline (compare and refine)

1. **Analysis.** Decoded the reference, ran cut detection and contact sheets, and measured the
   caption text and scroll frames. Fitted the caption font size and position with normalised
   cross‑correlation (`analysis/fit_captions2.py`). Built the chat timeline (lines, colours, fade
   frames), the countdown title timing (3/2/1/Go), the controls show/hide frames and the chest
   contents. All of this is stored as data in `overlay/timeline.py`.
2. **Building each shot.** I built every scene and refined it against side‑by‑side checks of
   reference frames (`eval/test_shot*.py`, `eval/test_overlay.py`): about 15 rounds for the shots and
   4 for the overlays.
3. **Full render, iteration 1.** Scored it over the whole video (`eval/results_iter1/`).
4. **Correction.** Iteration 1 showed large exposure and colour‑balance errors in some segments. For
   example, the opening shot had a mean RGB of 161/139/105 against the reference's 106/96/80. I fitted
   one RGB gain per segment (3 numbers each, from mean colour ratios) and applied it to the 3D layer.
5. **Full render, iteration 2.** Re‑scored it (`eval/results/`). This is the uploaded version.

## Similarity scores (measured, not estimated)

Measured on all 1807 frames, scaled to 480x270. SSIM is on luma with a Gaussian window; PSNR and MSE
are on RGB, 0–255.

| Metric (mean over all frames) | Iteration 1 | **Iteration 2 (delivered)** |
|---|---|---|
| SSIM | 0.284 | **0.303** (median 0.271) |
| PSNR | 10.93 dB | **11.76 dB** (median 11.39) |
| MSE | 5960 | **4714** |
| Colour‑histogram correlation | 0.433 | **0.509** |
| Mean abs. luma difference | 52.4 | **45.8** |

Per segment, iteration 2:

| Frames | Segment | SSIM | PSNR (dB) | MSE | Hist. corr. |
|---|---|---|---|---|---|
| 0–350 | village plaza (stylised) | 0.247 | 10.53 | 5755 | 0.473 |
| 351–476 | path / lightning | 0.353 | 12.42 | 3748 | 0.181 |
| 477–512 | porch | 0.237 | 6.91 | 13251 | 0.651 |
| 513–562 | house dolly | 0.219 | 8.74 | 8724 | 0.409 |
| 563–606 | teal arch | 0.306 | 11.29 | 4845 | 0.400 |
| 607–745 | duel | 0.233 | 10.62 | 5649 | 0.263 |
| 746–915 | plank wipe + map | 0.229 | 13.36 | 3220 | 0.636 |
| 916–1003 | statue | 0.251 | 12.95 | 3298 | 0.646 |
| 1004–1140 | arena wide | 0.353 | 12.10 | 4045 | 0.530 |
| 1141–1247 | dark forest | 0.409 | 13.84 | 2730 | 0.554 |
| 1248–1331 | difficulty button | 0.549 | 12.71 | 3833 | 0.444 |
| 1332–1530 | countdown POV | 0.278 | 10.89 | 5304 | 0.565 |
| 1531–1769 | run into plaza | 0.299 | 11.93 | 4280 | 0.634 |
| 1770–1806 | chest GUI | 0.691 | 18.98 | 838 | 0.960 |

**What these numbers mean.** This is an independent re‑creation, not a copy, so pixel metrics stay
low. Every block, character, tree and camera position differs a little from the original, and a
shift of a few pixels already ruins pixel‑aligned SSIM and PSNR. The highest scores are in segments
mostly made of the UI, which follows the measured layouts: the chest GUI (SSIM 0.69) and the
Difficulty button (0.55). The heavily art‑directed AI‑render montage (frames 0–745) scores lowest.
The porch segment got worse in iteration 2: its mean colour now matches, but brightening a scene
whose structure doesn't match raised the MSE. The overall score still improved.

## What matches well

- Timing and editing structure: the 14 segments sit at the measured cut frames, including the plank
  wipe down (746), map fly‑in (~778), slide up (908), whip pan (1136–1140), button click to
  Hardcore (1294) and chest open (1770).
- Captions: all 19 caption states with their exact text, roll‑up scroll frames, and the box moving
  between bottom 984 and 1054 px as the controls show and hide.
- YouTube chrome: the control bar is visible for frames 0–66 and 1757–1790, the time readout follows
  the video time (0:02 to 1:01), and the icons, exit button and cursor are drawn.
- Minecraft UI: hotbar, hearts, hunger, voice‑chat mic, chat lines with colours and per‑line fade,
  the countdown titles 3/2/1/Go at the measured frames, the chest GUI with the cobweb, sword, leggings
  and berries layout, and the name tags (Sword4000, conexion, InProper).

## Hardest elements

1. **The stylised AI‑render montage (0–745).** Its painterly lighting, dense set dressing and
   strongly art‑directed characters are far from what a blocky ray tracer produces. Matching its
   composition took the most iterations, and it is still the weakest part.
2. **Performance with no GPU.** I had to write and Numba‑JIT a ray tracer that could render 1807
   frames on 2 CPU cores in about 50–65 minutes per full pass.
3. **Typography.** Fitting the caption font size, line pitch and box geometry to the YouTube
   renderer, and getting proportional Minecraft glyph spacing.
4. **The chat timeline.** About 18 chat lines, each with its own appear and fade frame, scroll‑out at
   the 10‑line limit, and coloured broadcast prefixes.

## Remaining limitations

- The 3D content is an approximation. Building layouts, tree shapes, character skins and camera
  paths are hand‑matched, not exact. The castle backdrop, cumulus clouds and half‑timbered facade in
  shot 1 are simplified.
- Several small animated details are left out: the golden apple in hand during the forest shot (only
  its name label is drawn), sword swing arcs, the hit‑flash particles and the hover‑slot cursor.
- Colour correction is a single gain per segment, not per frame or per region.
- The porch and house segments are well off in structure (PSNR 6.9 dB and 8.7 dB).
- No audio, by request.

## Reproducibility

Everything needed is in `Benchmark/reconstruction/`; see `README.md`. `python3 render.py`
regenerates the video deterministically, since all random generators are seeded. Then
`python3 eval/evaluate.py <ref> <recon>` regenerates the scores. The MP4 is not committed to git
(`output/*.mp4` is git‑ignored) because the Drive upload is the deliverable.
