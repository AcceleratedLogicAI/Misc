# Independently reconstructed Benchmark video

`../benchmark_reconstructed.mp4` is a **silent**, complete reconstruction of `../Benchmark/Recording 2026-11-28 072710.mp4`: 1920 × 1080 pixels, 30 fps, 1,807 frames, 60.233 seconds, H.264/yuv420p. It is not a copy or re-encoding of the recording. The ten environment plates in `assets/` were independently generated for this reconstruction; people, façades, map, scenery treatments, gameplay overlays, captions, and the moving ground shader are drawn or animated by the Python source here. The bundled Roboto font is used under the license in `assets/Roboto_LICENSE.txt`. No reference frame, reference audio, or portion of either is used by the render pipeline, and the original recording is never modified.

## Reproduce

From the repository root, on Python 3.11 or later:

```sh
python3 -m pip install -r benchmark_reconstruction/requirements.txt
python3 -m benchmark_reconstruction.render --output benchmark_reconstructed.mp4 --crf 18
```

`imageio-ffmpeg` supplies a bundled FFmpeg executable; the system `ffmpeg` command is not required. The renderer creates a deterministic, silent video without reading the reference file. Use `--still 16.5 --output /tmp/reconstruction-still.png` to inspect an original independently rendered still. The optional `--first 0 --last 120` flags render a frame range; the default renders all 1,807 frames. The full render has SHA-256 `2cbaaa5d4194d2f3a9ef5287a80a4587e80871704898d7e64d1695418cb499aa` in the environment used to produce this deliverable.

## Evaluation (reference pixels are read for analysis only)

```sh
python3 -m benchmark_reconstruction.evaluate \
  --reference 'Benchmark/Recording 2026-11-28 072710.mp4' \
  --candidate benchmark_reconstructed.mp4 \
  --output benchmark_reconstruction/evaluation.json --step 1
```

The stored `evaluation.json` records the frame-aligned comparison over **all 1,807 frames**, downsampled to 480 × 270: mean SSIM **0.2804**, mean PSNR **12.21 dB**, mean absolute error **43.84/255**, temporal motion-energy Pearson correlation **0.322**. These are low-to-moderate similarity scores, not a close visual match. Scene order, overall duration, major character beats, subtitles, menus, and UI are represented; procedural characters and generated settings remain visibly different, and camera movements in the source often cannot be recreated accurately from independently generated still environments. The renderer never uses `evaluation.json` or the reference video as an input.
