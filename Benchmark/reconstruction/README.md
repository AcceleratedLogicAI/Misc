# Benchmark reconstruction

A from-scratch procedural rebuild of `Benchmark/Recording 2026-11-28 072710.mp4`: a 60 s YouTube-player
recording of a Minecraft "Hunger Games" intro, at 1920x1080, 30 fps, 1807 frames.

**No pixels from the reference go into the output.** The reference was used only to measure things
(timings, positions, colours, captions) and to score the result. Every frame is rendered by a custom
voxel ray tracer and then composited with procedurally drawn 2D overlays. Per the user's request, the
output has **no audio track**.

## Layout

| path | purpose |
|---|---|
| `render.py` | Main entry point. Renders all 1807 frames and pipes them to ffmpeg (libx264, yuv420p, CRF 17, no audio). |
| `engine/` | Numba-JIT CPU voxel ray tracer (`raytracer.py`) and supporting code: textures, worlds, a Minecraft-style posable player model, skins, post effects (DOF, bloom, grading, motion blur). |
| `shots/shot01_village.py` | Frames 0–350: stylised village plaza and the fight. |
| `shots/stylized.py` | Frames 351–745: path and lightning, porch, Japanese house, teal arch, duel. |
| `shots/flat2d.py` | Frames 746–915: plank-wall wipe and the flying parchment map. Frames 1248–1331: the "Difficulty: Easy → Hardcore" button. |
| `shots/hgworld.py`, `shots/gameplay.py` | The Hunger Games arena (village, colonnade, pedestals, spruce forest) and the vanilla-look gameplay shots: statue, wide shot, dark forest, countdown POV, run into the plaza, chest. |
| `overlay/youtube.py` | YouTube player chrome: roll-up captions in Roboto, title, control bar, icons, cursor, exit button. |
| `overlay/hud.py`, `overlay/mcfont.py` | Minecraft HUD (hotbar, hearts, hunger, crosshair, voice-chat mic, chat, titles, chest GUI, item icons) and the Minecraft bitmap font. |
| `overlay/timeline.py` | Measured per-frame timeline: caption text and scroll frames, controls show/hide, chat lines and fades, countdown titles, chest contents. |
| `assets/fonts/` | Roboto (Apache 2.0) and Monocraft glyph data (OFL). |
| `analysis/` | Scripts used to measure the reference: frame decode, cut detection, caption fitting, chat timeline. |
| `eval/evaluate.py` | Compares every frame against the reference (MSE, PSNR, SSIM, histogram correlation) and writes `eval/results/`. |
| `eval/test_*.py` | Side-by-side visual check tools used during the refine loop. |

## Reproduce

```bash
pip install numpy numba opencv-python-headless pillow imageio-ffmpeg av scipy
cd Benchmark/reconstruction
python3 render.py --out output/benchmark_reconstructed.mp4      # ~1 h on 2 CPU cores
python3 eval/evaluate.py "../Recording 2026-11-28 072710.mp4" output/benchmark_reconstructed.mp4
```

The render is deterministic: every random generator uses a fixed seed.
